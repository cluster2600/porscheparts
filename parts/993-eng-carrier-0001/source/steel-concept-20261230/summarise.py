#!/usr/bin/env python3
"""Tables of the steel concept study, written from the collected runs.

    summarise.py --work DIR    reads the private run area, writes results/ and RESULTS.md
    summarise.py --check       rebuilds the summary and the page from results/ and compares

No number in RESULTS.md is typed by hand. Two blocks need the stress fields of the finest
meshes, which stay outside Git: combined_stations (the stresses of the combined load cases,
and the reading of the section at the middle of an arm used by the independent checks) and
reach_scan (how far the zone left out around a fold line moves the quoted stresses). --check
takes those two blocks from the committed summary and rebuilds everything else from
results/runs.json.
"""
from __future__ import annotations

import argparse
import hashlib
import itertools
import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
RESULTS = HERE / "results"
CRITERIA = "parts/993-eng-carrier-0001/evidence/acceptance-criteria.json"
UNIT = ("FY", "FZ", "FX", "MZ")
COMPONENT = {"FY": "FY_N", "FZ": "FZ_N", "FX": "FX_N", "MZ": "MZ_Nmm"}
UNIT_TEXT = {"FY": "1 kN down", "FZ": "1 kN front to back", "FX": "1 kN along the bar", "MZ": "1 kN·m about the crank direction"}
BOUNDS = ("nominal", "max")
REACHES = (2.0, 2.5, 3.0)       # sheet thicknesses left out either side of a fold line; the model uses 2.5
MOVES = 0.02                    # a value that changes by more than this over those reaches depends on where the zone ends


def sig(x, digits: int = 5):
    if x is None or (isinstance(x, float) and not math.isfinite(x)):
        return None
    return float(f"{x:.{digits}g}")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def optional(path: Path):
    return load(path) if path.exists() else None


def hash_if_there(path: Path):
    return sha256(path) if path.exists() else None


def text_of(data, compact: bool = False) -> str:
    if compact:
        return json.dumps(data, separators=(",", ":"), ensure_ascii=False) + "\n"
    return json.dumps(data, indent=1, ensure_ascii=False) + "\n"


def ok_run(runs: dict, name: str):
    record = runs.get(name)
    return record["run"] if record and record["status"] == "ok" else None


# --- checks against closed forms -------------------------------------------------------------

def benchmark_rows(bench: dict, crit: dict) -> list[dict]:
    rows = []
    for entry in bench["strip"]:
        worst = max(abs(c["ratio"] - 1) for c in entry["cases"].values())
        rows.append({"check": "strip as a beam, four load cases", "size_mm": entry["size_mm"], "nodes": entry["nodes"],
                     "deviation": sig(worst), "limit": crit["strip_ratio_within"], "ok": worst <= crit["strip_ratio_within"]})
    for entry in bench["channel"]:
        c = entry["cases"]
        for label, value, limit in (
                ("channel twisted, warping held (Vlasov)", abs(c["twist_under_torque_rad"]["ratio"] - 1), crit["channel_torsion_within"]),
                ("channel, twist under a force in the web plane", abs(c["twist_force_in_web_plane_rad"]["ratio"] - 1), crit["channel_offset_twist_within"]),
                ("channel, twist under a force through the shear centre", abs(c["twist_through_shear_centre_rad"]["relative_to_scale"]),
                 crit["channel_twist_through_shear_centre_at_most"]),
                ("channel, deflection under that force", abs(c["deflection_through_shear_centre_mm"]["ratio"] - 1), None)):
            rows.append({"check": label, "size_mm": entry["size_mm"], "nodes": entry["nodes"], "deviation": sig(value),
                         "limit": limit, "ok": None if limit is None else value <= limit})
    return rows


# --- convergence ------------------------------------------------------------------------------

def convergence(runs: dict, plan: dict) -> dict:
    sizes = sorted(plan["sizes_mm"], reverse=True)
    crit = plan["criteria"]["convergence"]
    out = {}
    for variant in plan["variants"]:
        rs = [ok_run(runs, f"{variant}/h{s:g}/roller") for s in sizes]
        entry = {"sizes_mm": sizes, "complete": all(rs), "nodes": [r["nodes"] if r else None for r in rs],
                 "mass_kg": sig(rs[-1]["mass_kg"]["total"], 4) if rs[-1] else None, "cases": {}}
        if not all(rs):
            out[variant] = entry
            continue
        coarse, fine = rs[-2], rs[-1]
        for case in UNIT:
            comp = [r["cases"][case]["compliance"] for r in rs]
            changes = [abs(b - a) / abs(b) for a, b in zip(comp[:-1], comp[1:])]
            stations = {}
            for name, at in fine["cases"][case]["stress"]["stations"].items():
                s4 = coarse["cases"][case]["stress"]["stations"][name]["von_mises_off_fold_MPa"]
                s2 = at["von_mises_off_fold_MPa"]
                change = abs(s2 - s4) / s2 if s2 and s4 is not None else None
                stations[name] = {"coarse_MPa": sig(s4), "fine_MPa": sig(s2), "change": sig(change, 3),
                                  "converged": change is not None and change < crit["station_stress_change_below"],
                                  "at_flat_mm": at.get("off_fold_at_flat_mm"),
                                  "edge_nodes": at.get("nodes_off_fold_on_edges")}
            p4 = coarse["cases"][case]["stress"]["field_peak_off_fold"]
            p2 = fine["cases"][case]["stress"]["field_peak_off_fold"]
            entry["cases"][case] = {
                "compliance": [sig(c, 6) for c in comp], "compliance_change": [sig(c, 3) for c in changes],
                "compliance_converged": all(c < crit["compliance_change_below"] for c in changes),
                "stations": stations,
                "field_peak": {"coarse_MPa": sig(p4["von_mises_MPa"]), "fine_MPa": sig(p2["von_mises_MPa"]),
                               "change": sig(abs(p2["von_mises_MPa"] - p4["von_mises_MPa"]) / p2["von_mises_MPa"], 3),
                               "at_flat_mm": [round(v, 1) for v in p2["at_flat_mm"]]},
                "equilibrium_worst": sig(max(max(r["cases"][case]["equilibrium"]["relative_force"],
                                                 r["cases"][case]["equilibrium"]["relative_moment"]) for r in rs), 3)}
        out[variant] = entry
    return out


# --- load cases -------------------------------------------------------------------------------

def sign_sets(case: dict):
    flips = [c for c in UNIT if c in case.get("run_both_signs_of", [])]
    for signs in itertools.product((1, -1), repeat=len(flips)):
        yield dict(zip(flips, signs))


def fields_of(np, work: Path, runs: dict, plan: dict):
    """The stress fields of the finest mesh of each variant, with what is needed to read them."""
    finest = min(plan["sizes_mm"])
    for variant in plan["variants"]:
        name = f"{variant}/h{finest:g}/roller"
        record, path = runs.get(name), work / name / "fields.npz"
        if not record or record["status"] != "ok" or not path.exists():
            yield variant, None
            continue
        p = record["parameters"]
        data = np.load(path)
        yield variant, {"record": record, "p": p, "thickness": {"web": p["t"], "flange": p["t"], "back": p["back_t"]},
                        "xyz": data["xyz"], "fields": {c: data[f"S_{c}"] for c in UNIT}, "path": path}


def case_states(np, f: dict, case: dict, bound: str) -> list:
    """The stress states of one load case at one load level: one for each combination of signs."""
    unit = {c: f["record"]["run"]["cases"][c]["load"]["value"] for c in UNIT}
    states = []
    for signs in sign_sets(case):
        total = np.zeros_like(f["fields"]["FY"])
        for c in UNIT:
            value = case.get(COMPONENT[c], {}).get(bound, 0.0) * signs.get(c, 1)
            if value:
                total = total + (value / unit[c]) * f["fields"][c]
        states.append(total)
    return states


def station_peaks(stress_report, f: dict, states: list) -> tuple[dict, dict]:
    """Largest stress at each station and in the field, outside the left-out zones, over some stress states."""
    worst: dict[str, float] = {}
    peak = None
    for report in stress_report({"xyz": f["xyz"], "steps": [{"STRESS": s} for s in states]}, f["p"], f["thickness"]):
        for station, at in report["stations"].items():
            if at["von_mises_off_fold_MPa"] is not None:
                worst[station] = max(worst.get(station, 0.0), at["von_mises_off_fold_MPa"])
        here = report["field_peak_off_fold"]
        if peak is None or here["von_mises_MPa"] > peak["von_mises_MPa"]:
            peak = here
    return worst, peak


def combined_cases(np, stress_report, f: dict, loads: dict) -> dict:
    cases = {}
    for case in loads["cases"]:
        entry = {}
        for bound in BOUNDS:
            states = case_states(np, f, case, bound)
            worst, peak = station_peaks(stress_report, f, states)
            entry[bound] = {"stations_MPa": {k: sig(v) for k, v in worst.items()}, "sign_combinations": len(states),
                            "field_peak_off_fold": {"von_mises_MPa": sig(peak["von_mises_MPa"]),
                                                    "at_flat_mm": [round(v, 1) for v in peak["at_flat_mm"]]}}
        cases[case["name"]] = entry
    return cases


def combine_from_fields(work: Path, runs: dict, plan: dict, loads: dict) -> dict:
    """Largest von Mises stress at each named station, away from folds, for each combined load case."""
    import numpy as np
    from carrier_model import stress_report

    out = {}
    for variant, f in fields_of(np, work, runs, plan):
        out[variant] = f and {"fields_sha256": sha256(f["path"]), "cases": combined_cases(np, stress_report, f, loads),
                              "arm_mid_axial_MPa": flange_stress(np, f["xyz"], f["fields"]["FY"], f["p"])}
    return out


def reach_scan(work: Path, runs: dict, plan: dict, loads: dict, criteria: dict, conv: dict) -> dict:
    """The quoted stresses again, with a narrower and a wider zone left out around the fold lines.

    The plan says "away from fold lines". How far is a choice of the model, 2.5 sheet thicknesses.
    Where the stress still rises towards a fold, the largest value outside the zone sits at its
    edge and moves with that choice. The fields of the finest meshes are read again with the model's
    own functions; only the reach handed to its fold-line rule differs. At the model's reach the
    station values of the runs have to come back, or the fields are not those of the runs.
    Which stations count as converged is taken from the model's reach: the coarser fields are not kept.
    """
    import numpy as np
    import carrier_model

    rule, model_reach = carrier_model.on_fold_line, carrier_model.FOLD_REACH
    if list(REACHES) != sorted(REACHES) or REACHES[len(REACHES) // 2] != model_reach:
        raise SystemExit("the reaches of the scan must rise, with the reach of the model in the middle")
    out = {"reaches_in_thicknesses": list(REACHES), "model_reach_in_thicknesses": model_reach,
           "convergence_from": "the model's reach", "variants": {}}
    combined = {reach: {} for reach in REACHES}
    gap = 0.0
    try:
        for variant, f in fields_of(np, work, runs, plan):
            if f is None or not conv[variant]["complete"]:
                out["variants"][variant] = None
                continue
            unit = {c: {"stations_MPa": {}, "field_peak_MPa": []} for c in UNIT}
            for reach in REACHES:
                carrier_model.on_fold_line = lambda x, y, zeta, p, t, reach=reach: rule(x, y, zeta, p, t, reach)
                for c in UNIT:
                    recorded = f["record"]["run"]["cases"][c]["stress"]["stations"]
                    worst, peak = station_peaks(carrier_model.stress_report, f, [f["fields"][c]])
                    for station in recorded:
                        unit[c]["stations_MPa"].setdefault(station, []).append(sig(worst.get(station)))
                        if reach == model_reach and recorded[station]["von_mises_off_fold_MPa"]:
                            gap = max(gap, abs(worst.get(station, 0.0) / recorded[station]["von_mises_off_fold_MPa"] - 1))
                    unit[c]["field_peak_MPa"].append(sig(peak["von_mises_MPa"]))
                combined[reach][variant] = {"cases": combined_cases(np, carrier_model.stress_report, f, loads)}
            out["variants"][variant] = {"zone_mm": [sig(reach * f["p"]["t"]) for reach in REACHES],
                                        "back_plate_mm": f["p"]["back_t"] if f["p"]["closed_back"] else None,
                                        "unit": unit, "cases": {}}
    finally:
        carrier_model.on_fold_line = rule
    if gap > 1e-6:
        raise SystemExit(f"the stored fields do not return the station values of the runs: largest gap {gap:.3g}")
    out["fields_return_the_runs_within"] = sig(gap, 3)
    verdicts = {reach: load_cases(runs, plan, loads, criteria, conv, combined[reach])["variants"] for reach in REACHES}
    out["verdicts_compared"], out["verdicts_that_change"] = 0, []
    for variant, block in out["variants"].items():
        if not block:
            continue
        for case in loads["cases"]:
            row = {}
            for bound in BOUNDS:
                entries = [verdicts[reach][variant]["cases"][case["name"]][bound] for reach in REACHES]
                values = [(e.get("largest_converged") or {}).get("von_mises_MPa") for e in entries]
                row[bound] = {"largest_converged_MPa": values,
                              "field_peak_MPa": [(e.get("field_peak_off_fold") or {}).get("von_mises_MPa") for e in entries]}
                if "verdict" in entries[0]:
                    row[bound]["verdict"] = [e["verdict"] for e in entries]
                    out["verdicts_compared"] += 1
                    if len(set(row[bound]["verdict"])) > 1:
                        out["verdicts_that_change"].append({"variant": variant, "case": case["name"], "bound": bound,
                                                            "limit_MPa": entries[0]["limit_MPa"]})
            block["cases"][case["name"]] = row
    return out


def flange_stress(np, xyz, stress, p: dict) -> dict:
    """Stress along the arm in the folded edges at the middle of each arm, under the down load.

    Mean and extreme over the nodes of each edge deeper than 2.5 thicknesses, in a strip of 4 mm
    either side of the station. Compared with beam theory in the independent checks.
    """
    from carrier_model import centreline, edge_y, station_table, unbow

    flat = unbow(xyz, p)
    x, y, zeta = flat[:, 0], flat[:, 1], flat[:, 2]
    station = station_table(p)["arm_mid"]
    t, b, tb = p["t"], p["flange"], p["back_t"]
    lever = y - 0.5 * (edge_y(x, p, 1) + edge_y(x, p, -1))
    height = float(edge_y(station, p, 1) - edge_y(station, p, -1))

    def along(values, coordinate, low, high, bins):
        """Integral of the bin means along one coordinate: not misled by uneven node density."""
        cuts = np.linspace(low, high, bins + 1)
        total = 0.0
        for a, c in zip(cuts[:-1], cuts[1:]):
            chosen = (coordinate >= a) & (coordinate <= c)
            if chosen.any():
                total += float(values[chosen].mean()) * (c - a)
        return total

    means, extremes, near_fold, near_free, moments = [], [], [], [], []
    for sign in (-1, 1):
        slope = float(centreline(np.array([sign * station]), p)[1][0])
        ax, az = 1.0 / math.hypot(1.0, slope), slope / math.hypot(1.0, slope)
        axial = ax * ax * stress[:, 0] + az * az * stress[:, 2] + 2 * ax * az * stress[:, 5]
        strip = (np.abs(x - sign * station) <= 4.0) & np.isfinite(axial)
        web = strip & (np.abs(zeta) <= t / 2 + 1e-6)
        moment = t * along((axial * lever)[web], lever[web], -height / 2, height / 2, 12)
        for side in (-1, 1):
            edge = strip & (np.abs(y - edge_y(x, p, side)) <= t / 2 + 1e-6) & (zeta < -t / 2 - 1e-6)
            depth = -zeta[edge]
            moment += t * along((axial * lever)[edge], depth, t / 2, b, 8)
            deep = depth >= 2.5 * t
            means.append(float(axial[edge][deep].mean()))
            extremes.append(float(np.abs(axial[edge][deep]).max()))
            near_fold.append(float(axial[edge][(depth >= t / 2) & (depth <= 8.0)].mean()))
            near_free.append(float(axial[edge][depth >= b - 8.0].mean()))
        if p["closed_back"] and station >= p["back_from"]:
            back = strip & (np.abs(zeta + b) <= tb / 2 + 1e-6) & (np.abs(lever) <= height / 2 - t / 2)
            moment += tb * along((axial * lever)[back], lever[back], -height / 2 + t / 2, height / 2 - t / 2, 12)
        moments.append(moment)

    def size(values):
        return sig(sum(abs(v) for v in values) / len(values))

    return {"station_mm": sig(station), "edge_mean_MPa": size(means), "edge_largest_MPa": sig(max(extremes)),
            "edge_near_fold_MPa": size(near_fold), "edge_near_free_edge_MPa": size(near_free),
            "section_moment_Nmm": size(moments)}


def load_cases(runs: dict, plan: dict, loads: dict, criteria: dict, conv: dict, combined: dict) -> dict:
    finest = min(plan["sizes_mm"])
    static = criteria["criteria"]["allowable_static_stress_mpa"]["value"]
    yield_mpa = criteria["material_placeholder"]["yield_mpa"]["value"]
    travel = criteria["criteria"]["max_displacement_mm"]["value"]
    limits = {"service": static, "abuse": yield_mpa}
    out = {"limits_MPa": limits, "displacement_limit_mm": travel, "variants": {}}
    for variant in plan["variants"]:
        run = ok_run(runs, f"{variant}/h{finest:g}/roller")
        if not run or not conv[variant]["complete"]:
            out["variants"][variant] = None
            continue
        unit = {c: run["cases"][c]["load"]["value"] for c in UNIT}
        rows = {}
        for case in loads["cases"]:
            tier = case["tier"]
            row = {"tier": tier}
            for bound in BOUNDS:
                value = {c: case.get(COMPONENT[c], {}).get(bound, 0.0) for c in UNIT}
                active = [c for c in UNIT if value[c]]
                travel_mm = 0.0
                for signs in sign_sets(case):
                    u = [sum(value[c] * signs.get(c, 1) / unit[c] * run["cases"][c]["bracket_u_mm"][k] for c in active)
                         for k in range(3)]
                    travel_mm = max(travel_mm, math.sqrt(sum(v * v for v in u)))
                travel_ok = all(conv[variant]["cases"][c]["compliance_converged"] for c in active)
                entry = {"loads": {COMPONENT[c]: value[c] for c in active}, "bracket_travel_mm": sig(travel_mm, 4),
                         "travel_converged": travel_ok}
                if tier == "service":
                    entry["travel_verdict"] = ("not compared" if not travel_ok else
                                               "below" if travel_mm <= travel else "above")
                source = (combined.get(variant) or {}).get("cases", {}).get(case["name"], {}).get(bound)
                if source:
                    stations = source["stations_MPa"]
                    good = {s: v for s, v in stations.items()
                            if all(conv[variant]["cases"][c]["stations"][s]["converged"] for c in active)}
                    entry["stations_MPa"] = stations
                    entry["field_peak_off_fold"] = source.get("field_peak_off_fold")
                    entry["stations_not_converged"] = sorted(set(stations) - set(good))
                    if good:
                        where = max(good, key=good.get)
                        entry["largest_converged"] = {"station": where, "von_mises_MPa": good[where]}
                    limit = limits.get(tier)
                    if limit is not None:
                        entry["limit_MPa"] = limit
                        entry["verdict"] = ("not compared" if not good else
                                            "below" if good[max(good, key=good.get)] <= limit else "above")
                row[bound] = entry
            rows[case["name"]] = row
        out["variants"][variant] = {"fields_sha256": (combined.get(variant) or {}).get("fields_sha256"), "cases": rows}
    return out


# --- how far the assumptions move the answer --------------------------------------------------

def sensitivity(runs: dict, plan: dict, conv: dict) -> dict:
    size = plan["support_and_range_size_mm"]
    out = {}
    for variant in plan["support_and_range_variants"]:
        base = ok_run(runs, f"{variant}/h{size:g}/roller")
        if not base or not conv[variant]["complete"]:
            out[variant] = None
            continue
        good = {c: [s for s, v in conv[variant]["cases"][c]["stations"].items() if v["converged"]] for c in UNIT}

        def peak(run, case):
            values = [run["cases"][case]["stress"]["stations"][s]["von_mises_off_fold_MPa"] for s in good[case]]
            values = [v for v in values if v is not None]
            return max(values) if values else None

        rows = []

        def add(label: str, kind: str, name: str) -> None:
            run = ok_run(runs, name)
            row = {"change": label, "kind": kind, "status": "ok" if run else "failed"}
            if run:
                row["compliance_ratio"] = {c: sig(run["cases"][c]["compliance"] / base["cases"][c]["compliance"], 4) for c in UNIT}
                row["stress_ratio"] = {c: sig(peak(run, c) / peak(base, c), 4) if peak(run, c) and peak(base, c) else None
                                       for c in UNIT}
            rows.append(row)

        add("both ends held along the bar", "support", f"{variant}/h{size:g}/pinned")
        for k in plan["mount_stiffness_N_per_mm"]:
            add(f"mounts on springs of {k:g} N/mm", "support", f"{variant}/h{size:g}/springs{k:g}")
        for kind, block in (("interface", "interface_cover"), ("idealisation", "idealisation_checks")):
            for key, values in plan[block].items():
                for value in values:
                    folder = "cover" if kind == "interface" else "ideal"
                    add(f"{key} = {value:g}", kind, f"{variant}/h{size:g}/{folder}/{key}={value:g}")
        out[variant] = {"size_mm": size, "stations_used": good, "rows": rows}
    return out


# --- independent checks -----------------------------------------------------------------------

def hand_checks(runs: dict, plan: dict, combined: dict) -> dict:
    finest = min(plan["sizes_mm"])
    out = {}
    for variant in plan["variants"]:
        record = runs.get(f"{variant}/h{finest:g}/roller")
        if not record or record["status"] != "ok":
            out[variant] = None
            continue
        p, run = record["parameters"], record["run"]
        fy, fz, mz = (run["cases"][c] for c in ("FY", "FZ", "MZ"))
        force_y, force_z, couple = fy["load"]["value"], fz["load"]["value"], mz["load"]["value"]
        height = p["group_up"] - p["mount_height"]          # bracket above the mount points
        depth = -(p["bow"] + p["tube_offset"])              # bracket in front of the mount points
        statics = [
            ("down load: reaction at the left mount, N", -force_y / 2, fy["mount_l"]["rf_N"][1]),
            ("down load: reaction at the right mount, N", -force_y / 2, fy["mount_r"]["rf_N"][1]),
            ("down load: moment the bracket must hold about the bar, N·mm", depth * force_y, fy["bracket_holding_moment_Nmm"][0]),
            ("fore-aft load: moment the bracket must hold about the bar, N·mm", -height * force_z, fz["bracket_holding_moment_Nmm"][0]),
            ("couple: reaction at the left mount, N", couple / p["span"], mz["mount_l"]["rf_N"][1]),
            ("couple: reaction at the right mount, N", -couple / p["span"], mz["mount_r"]["rf_N"][1]),
        ]
        x_s = 0.5 * (p["lean_from"] + p["x_end"])
        s = (x_s - p["pad_half_length"]) / (p["x_end"] - p["pad_half_length"])
        h = p["pad_height"] + (p["tip_height"] - p["pad_height"]) * s
        t, b = p["t"], p["flange"]
        closed = bool(p["closed_back"]) and x_s >= p["back_from"]
        inertia = t * h ** 3 / 12 + 2 * b * t * (h / 2) ** 2 + (p["back_t"] * h ** 3 / 12 if closed else 0.0)
        moment = abs(force_y) / 2 * (p["x_tube"] - x_s)
        beam = moment * math.hypot(1.0, p["bow"] / (p["x_tube"] - p["lean_from"])) * (h / 2) / inertia
        edges = (combined.get(variant) or {}).get("arm_mid_axial_MPa") or {}
        slope = p["bow"] / (p["x_tube"] - p["lean_from"])
        along_arm = moment * math.hypot(1.0, slope)         # the arm is longer than its length along the bar
        section = edges.get("section_moment_Nmm")
        out[variant] = {
            "statics": [{"quantity": q, "statics": sig(a, 6), "model": sig(m, 6),
                         "relative_gap": sig(abs(m - a) / abs(a), 3) if a else None} for q, a, m in statics],
            "beam": {"station_mm": sig(x_s), "section_height_mm": sig(h), "closed_section": closed,
                     "second_moment_mm4": sig(inertia), "moment_Nmm": sig(along_arm),
                     "model_section_moment_Nmm": section,
                     "section_moment_ratio": sig(section / along_arm, 4) if section else None,
                     "beam_stress_MPa": sig(beam), "model_near_fold_MPa": edges.get("edge_near_fold_MPa"),
                     "model_near_free_edge_MPa": edges.get("edge_near_free_edge_MPa")}}
    return out


def balance(records: list[dict]):
    """Largest relative residual of forces and moments over the unit cases of some runs."""
    return max((max(case["equilibrium"]["relative_force"], case["equilibrium"]["relative_moment"])
                for record in records for case in record["run"]["cases"].values()), default=None)


def spring_force_gap(records: list[dict]):
    """Largest relative gap between the spring force CalculiX prints and stiffness times travel.

    The force balance of a run on springs uses the reaction of each spring on the model, taken as
    stiffness times travel, reversed. The solver prints the force in the spring on its own, so
    the two must cancel.
    """
    worst = None
    for record in records:
        for case in record["run"]["cases"].values():
            pairs = [(printed, reaction) for mount in ("mount_l", "mount_r")
                     for printed, reaction in zip(case[mount]["spring_force_printed_N"], case[mount]["rf_N"])]
            scale = max(abs(reaction) for _, reaction in pairs)
            gap = max(abs(printed + reaction) for printed, reaction in pairs) / scale
            worst = gap if worst is None else max(worst, gap)
    return worst


# --- second model with solid elements ---------------------------------------------------------

def solid_check(solid: dict | None, solid_plan: dict | None, runs_doc: dict, plan: dict, conv: dict,
                solid_plan_sha256: str | None) -> dict | None:
    """The solid model at its finest size against the shell model at its finest size, by solid-check-plan.json.

    Nothing is compared unless the solid check ran from the plan file as it is now, from the study
    plan of the shell runs, and from the same model sources, solver and mesher as the shell runs.
    """
    if not solid or not solid_plan:
        return None
    runs = {r["job"]: r for r in runs_doc["runs"]}
    variant = solid["variant"]
    shell = ok_run(runs, f"{variant}/h{min(plan['sizes_mm']):g}/roller")
    done = sorted((r for r in solid["runs"] if r["status"] == "ok"), key=lambda r: -r["size_mm"])
    crit = solid_plan["agreement"]
    strips = [{"size_mm": s["size_mm"], "nodes": s["nodes"],
               "deviation": sig(max(abs(c["ratio"] - 1) for c in s["cases"].values()))}
              for s in solid["strip"] if s["status"] == "ok"]
    strip_limit = solid_plan["strip_check"]["ratio_within"]
    same = {"its_plan_is_the_file_as_it_is": solid["plan_sha256"] == solid_plan_sha256,
            "study_plan_of_the_shell_runs": solid["study_plan_sha256"] == runs_doc["plan_sha256"],
            "model_sources_of_the_shell_runs": all(solid["sources_sha256"].get(name) == runs_doc["sources_sha256"].get(name)
                                                   for name in ("carrier_model.py", "shellfe.py")),
            "solver_and_mesher_of_the_shell_runs": (solid["solver"], solid["mesher"]) == (runs_doc["solver"], runs_doc["mesher"])}
    out = {"variant": variant, "plan_sha256": solid["plan_sha256"], "sources_sha256": solid["sources_sha256"],
           "solver": solid["solver"], "mesher": solid["mesher"],
           "planned_sizes_mm": solid_plan["sizes_mm"], "same_as": same,
           "failed": [{"size_mm": r["size_mm"], "error": r.get("error")} for r in solid["runs"] if r["status"] != "ok"],
           "strip_failed_mm": [s["size_mm"] for s in solid["strip"] if s["status"] != "ok"],
           "runs": [{"size_mm": r["size_mm"], "nodes": r["nodes"], "elements": r["elements"], "mass_kg": sig(r["mass_kg"], 4),
                     "equilibrium_worst": sig(max(max(c["equilibrium"]["relative_force"], c["equilibrium"]["relative_moment"])
                                                  for c in r["cases"].values()), 3)} for r in done],
           "strip": {"rows": strips, "limit": strip_limit,
                     "ok": bool(strips) and min(strips, key=lambda s: s["size_mm"])["deviation"] <= strip_limit},
           "limits": {"compliance": crit["compliance_within"], "station_stress": crit["station_stress_within"]},
           "cases": {}, "compared": bool(shell and done) and all(same.values()) and conv[variant]["complete"]}
    if not out["compared"]:
        return out
    fine, before = done[-1], (done[-2] if len(done) > 1 else None)
    out["solid_size_mm"], out["shell_size_mm"] = fine["size_mm"], min(plan["sizes_mm"])
    out["solid_sizes_that_ran"] = len(done)

    def gap(a, b):
        return abs(a / b - 1) if a is not None and b else None

    def resolved(difference, own_change):
        """A gap no larger than the solid model's own change at its last refinement is not resolved."""
        return None if difference is None or own_change is None else difference > own_change

    for case in UNIT:
        a, b = fine["cases"][case]["compliance"], shell["cases"][case]["compliance"]
        change = gap(before["cases"][case]["compliance"], a) if before else None
        entry = {"solid": sig(a, 6), "shell": sig(b, 6), "gap": sig(gap(a, b), 3), "solid_change": sig(change, 3),
                 "within": gap(a, b) <= crit["compliance_within"], "resolved": resolved(gap(a, b), change), "stations": {}}
        for name, state in conv[variant]["cases"][case]["stations"].items():
            if not state["converged"]:
                continue
            s_solid = fine["cases"][case]["stress"]["stations"][name]["von_mises_off_fold_MPa"]
            s_shell = shell["cases"][case]["stress"]["stations"][name]["von_mises_off_fold_MPa"]
            s_before = before["cases"][case]["stress"]["stations"][name]["von_mises_off_fold_MPa"] if before else None
            g = gap(s_solid, s_shell)
            own = gap(s_before, s_solid) if s_before and s_solid else None
            # The plan sets the solid model against the shell model and names no base for the gap: the shell
            # value is taken. The gap on the solid value is kept, to say when that choice decides a verdict.
            entry["stations"][name] = {"solid_MPa": sig(s_solid), "shell_MPa": sig(s_shell), "gap": sig(g, 3),
                                       "gap_on_the_solid_value": sig(gap(s_shell, s_solid), 3),
                                       "solid_change": sig(own, 3), "resolved": resolved(g, own),
                                       "within": g is not None and g <= crit["station_stress_within"]}
        peak_solid, peak_shell = (r["cases"][case]["stress"]["field_peak_off_fold"] for r in (fine, shell))
        entry["field_peak"] = {"solid_MPa": sig(peak_solid["von_mises_MPa"]), "shell_MPa": sig(peak_shell["von_mises_MPa"]),
                               "solid_at_flat_mm": [round(v, 1) for v in peak_solid["at_flat_mm"]],
                               "shell_at_flat_mm": [round(v, 1) for v in peak_shell["at_flat_mm"]]}
        out["cases"][case] = entry
    compared = [s for c in out["cases"].values() for s in c["stations"].values()]
    other_base = [{"unit_load": case, "station": name, "gap_on_the_solid_value": s["gap_on_the_solid_value"]}
                  for case, c in out["cases"].items() for name, s in c["stations"].items()
                  if s["within"] and s["gap_on_the_solid_value"] is not None
                  and s["gap_on_the_solid_value"] > crit["station_stress_within"]]
    out["agreement"] = {"compliance": all(c["within"] for c in out["cases"].values()),
                        "stations_compared": len(compared),
                        "unit_loads_without_a_station": sum(not c["stations"] for c in out["cases"].values()),
                        "station_stress": all(s["within"] for s in compared) if compared else None,
                        "gap_taken_on": "the shell value",
                        "within_only_on_the_shell_value": other_base}
    return out


# --- addendum: rounded outline ----------------------------------------------------------------

def rounded_outline(doc: dict | None, addendum: dict | None, loads: dict, criteria: dict, combined: dict,
                    main_doc: dict, plan: dict, addendum_sha256: str | None = None, reach: dict | None = None) -> dict | None:
    """The variants of rounded-outline-plan.json, read by the same rules as the five sections.

    The page sets them next to a variant of the main runs, so it records whether both sets of runs
    come from the same sources, solver and mesher, at the same mesh sizes, and whether the plan
    file is still the one the runs were made from.
    """
    if not doc or not addendum:
        return None
    runs = {r["job"]: r for r in doc["runs"]}
    done = [r for r in runs.values() if r["status"] == "ok"]
    conv = convergence(runs, addendum)
    limit = addendum["criteria"]["equilibrium_relative_residual_at_most"]
    worst = balance(done)
    same = {"sources": doc["sources_sha256"] == main_doc["sources_sha256"],
            "solver_and_mesher": (doc["solver"], doc["mesher"]) == (main_doc["solver"], main_doc["mesher"]),
            "mesh_sizes": sorted(addendum["sizes_mm"]) == sorted(plan["sizes_mm"])}
    return {"plan_sha256": doc["plan_sha256"], "plan_is_the_file_as_it_is": doc["plan_sha256"] == addendum_sha256,
            "sources_sha256": doc["sources_sha256"], "solver": doc["solver"],
            "mesher": doc["mesher"], "base_variant": addendum["base_variant"], "same_as_the_main_runs": same,
            "runs": {"total": len(runs), "ok": len(done), "failed": sorted(r["job"] for r in runs.values() if r["status"] != "ok")},
            "equilibrium": {"worst": sig(worst, 3), "limit": limit, "ok": worst is not None and worst <= limit},
            "convergence": conv, "load_cases": load_cases(runs, addendum, loads, criteria, conv, combined),
            "reach_scan": reach, "combined_stations": combined}


# --- summary and page -------------------------------------------------------------------------

def build(runs_doc: dict, bench: dict, plan: dict, loads: dict, criteria: dict, combined: dict,
          solid: dict | None = None, solid_plan: dict | None = None, rounded: dict | None = None,
          solid_plan_sha256: str | None = None, reach: dict | None = None) -> dict:
    runs = {r["job"]: r for r in runs_doc["runs"]}
    conv = convergence(runs, plan)
    done = [r for r in runs.values() if r["status"] == "ok"]
    on_springs = [r for r in done if r["run"]["support"] == "springs"]
    rigid = balance([r for r in done if r["run"]["support"] != "springs"])
    sprung = balance(on_springs)
    limit = plan["criteria"]["equilibrium_relative_residual_at_most"]
    bench_rows = benchmark_rows(bench, plan["criteria"]["benchmarks"])
    return {
        "schema": "993-eng-carrier-steel-concept-summary/2",
        "generated_by": "parts/993-eng-carrier-0001/source/steel-concept-20261230/summarise.py",
        "part_id": plan["part_id"], "part_number": plan["part_number"],
        "safety_class": plan["safety_class"], "catalogue_status": plan["catalogue_status"],
        "what_this_is": "Concept study on assumed and photo-estimated interfaces. No fit, strength, fatigue or manufacturing claim",
        "physical_validation": False, "strength_pass": None, "manufacturing_authorized": False,
        "plan_sha256": runs_doc["plan_sha256"], "solver": runs_doc["solver"], "mesher": runs_doc["mesher"],
        "sources_sha256": runs_doc["sources_sha256"],
        "runs": {"total": len(runs), "ok": sum(r["status"] == "ok" for r in runs.values()),
                 "failed": sorted(r["job"] for r in runs.values() if r["status"] != "ok")},
        "benchmarks": {"rows": bench_rows, "all_frozen_criteria_met": all(r["ok"] for r in bench_rows if r["ok"] is not None)},
        "equilibrium": {"worst_on_rigid_supports": sig(rigid, 3), "worst_on_springs": sig(sprung, 3),
                        "runs_on_springs": len(on_springs), "limit": limit,
                        "ok": all(v is not None and v <= limit for v in (rigid, sprung)),
                        "spring_force_gap": sig(spring_force_gap(on_springs), 3),
                        "note": "At a sprung mount CalculiX prints the force in the spring, not a reaction. The balance "
                                "of those runs uses the reaction of each spring on the model, stiffness times travel, "
                                "reversed"},
        "convergence": conv,
        "load_cases": load_cases(runs, plan, loads, criteria, conv, combined),
        "sensitivity": sensitivity(runs, plan, conv),
        "independent_checks": hand_checks(runs, plan, combined),
        "solid_check": solid_check(solid, solid_plan, runs_doc, plan, conv, solid_plan_sha256),
        "rounded_outline": rounded,
        "reach_scan": reach,
        "combined_stations": combined,
    }


# --- how far the reach of the left-out zones moves the stresses --------------------------------

def reach_values(scan: dict | None, conv: dict, variant: str, case: str, stations=None) -> list | None:
    """Largest stress over the converged stations of one unit load, at each reach of the scan."""
    block = ((scan or {}).get("variants") or {}).get(variant)
    if not block:
        return None
    values = block["unit"][case]["stations_MPa"]
    good = [s for s, a in conv[variant]["cases"][case]["stations"].items()
            if a["converged"] and s in values and (stations is None or s.startswith(stations))]
    return [max((values[s][i] for s in good if values[s][i] is not None), default=None)
            for i in range(len(scan["reaches_in_thicknesses"]))]


def moves(values: list | None) -> bool:
    """Whether a value changes by more than MOVES of itself from the narrowest to the widest zone."""
    if not values or None in values or not values[len(values) // 2]:
        return False
    return (max(values) - min(values)) / values[len(values) // 2] > MOVES


def dagger(values: list | None) -> str:
    return " †" if moves(values) else ""


def trio(values: list | None, limit: float | None = None) -> str:
    if not values:
        return "—"
    return " / ".join("—" if v is None else num(v) + (" ▲" if limit is not None and v > limit else "") for v in values)


def spread(values: list | None) -> str:
    """Change from the model's reach to the narrowest and to the widest zone."""
    if not values or None in values or not values[len(values) // 2]:
        return "—"
    if len(set(values)) == 1:
        return "none"
    mid = values[len(values) // 2]
    return " / ".join("0 %" if v == mid else f"{100 * (v - mid) / mid:+.1f} %" for v in (values[0], values[-1]))


def changed(scan: dict | None) -> set:
    return {(c["variant"], c["case"], c["bound"]) for c in (scan or {}).get("verdicts_that_change", [])}


def peak_values(scan: dict | None, variant: str, case: str) -> list | None:
    block = ((scan or {}).get("variants") or {}).get(variant)
    return block["unit"][case]["field_peak_MPa"] if block else None


def station_values(scan: dict | None, variant: str, case: str, station: str) -> list | None:
    block = ((scan or {}).get("variants") or {}).get(variant)
    return block["unit"][case]["stations_MPa"].get(station) if block else None


def case_values(scan: dict | None, variant: str, case: str, bound: str, key: str = "largest_converged_MPa") -> list | None:
    block = ((scan or {}).get("variants") or {}).get(variant)
    return block["cases"][case][bound][key] if block else None


def reach_note() -> list[str]:
    return [f"† marks a value that moves by more than {100 * MOVES:g} % between the narrowest and the widest zone tried around the fold",
            "lines: it depends on where that zone ends."]


def reach_page(scan: dict, conv: dict, names: list, letters: dict, pad_edge: bool = False) -> list[str]:
    """Table of the unit loads at each reach, then the verdicts that change."""
    reaches = " / ".join(f"{r:g}" for r in scan["reaches_in_thicknesses"])
    head = ["Variant", "Unit load"]
    if pad_edge:
        head += [f"Station at the edge of the pad at {reaches}, MPa", "Moves by"]
    head += [f"Largest converged station at {reaches}, MPa", "Moves by", f"Largest outside the stations at {reaches}, MPa", "Moves by"]
    rows = []
    for c in UNIT:
        for v in names:
            block = (scan.get("variants") or {}).get(v)
            if not block:
                continue
            row = [letters[v], UNIT_TEXT[c]]
            if pad_edge:
                pad = reach_values(scan, conv, v, c, "pad_edge")
                row += [trio(pad), spread(pad)]
            top, peak = reach_values(scan, conv, v, c), block["unit"][c]["field_peak_MPa"]
            rows.append(row + [trio(top), spread(top), trio(peak), spread(peak)])
    out = table(head, rows)
    names_in = [v for v in names if (scan.get("variants") or {}).get(v)]
    zones: dict[str, list] = {}
    for v in names_in:
        zones.setdefault(" / ".join(f"{z:g}" for z in scan["variants"][v]["zone_mm"]), []).append(letters[v])
    out += ["In millimetres the zone reaches " + " and ".join(f"{zone} for {', '.join(group)}" for zone, group in zones.items())
            + (": a thinner sheet is read closer to its folds." if len(zones) > 1 else ".")]
    out += [f"The thickness counted is that of the folded sheet, also at the joints with the {num(scan['variants'][v]['back_plate_mm'])} mm "
            f"back plate of {letters[v]}." for v in names_in if scan["variants"][v].get("back_plate_mm")] + [""]
    every = [values for v in names_in for unit in scan["variants"][v]["unit"].values() for values in unit["stations_MPa"].values()]
    out += [f"Station by station, {sum(moves(values) for values in every)} of the {len(every)} values of {', '.join(letters[v] for v in names_in)} "
            f"move by more than {100 * MOVES:g} %, whether the station converged or not.", ""]
    rows = []
    for c in scan["verdicts_that_change"]:
        if c["variant"] in names_in:
            entry = scan["variants"][c["variant"]]["cases"][c["case"]][c["bound"]]
            rows.append([letters[c["variant"]], c["case"].replace("_", " "), "nominal" if c["bound"] == "nominal" else "highest",
                         num(c["limit_MPa"]), trio(entry["largest_converged_MPa"], c["limit_MPa"])])
    compared = sum("verdict" in entry for v in names_in for case in scan["variants"][v]["cases"].values() for entry in case.values())
    if rows:
        out += [f"Of the {compared} comparisons with a limit, {len(rows)} change between {scan['reaches_in_thicknesses'][0]:g} and "
                f"{scan['reaches_in_thicknesses'][-1]:g} thicknesses (◇ in the table of load cases):", ""]
        out += table(["Variant", "Case", "Load", "Limit, MPa", f"Largest converged station at {reaches}, MPa"], rows)
        out += ["The other comparisons come out the same at all three.", ""]
    else:
        out += [f"None of the {compared} comparisons with a limit changes between {scan['reaches_in_thicknesses'][0]:g} and "
                f"{scan['reaches_in_thicknesses'][-1]:g} thicknesses.", ""]
    return out


def num(x, digits: int = 3) -> str:
    if x is None:
        return "—"
    if isinstance(x, bool):
        return "yes" if x else "no"
    if x == 0:
        return "0"
    if abs(x) >= 1000:
        return f"{x:,.0f}"
    return f"{x:.{digits}g}"


def pct(x) -> str:
    return "—" if x is None else f"{100 * x:.1f} %"


def where(at) -> str:
    return "—" if not at else f"x {at[0]:g}, y {at[1]:g}, z {at[2]:g}"


def table(head: list[str], rows: list[list[str]]) -> list[str]:
    return ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)] + ["| " + " | ".join(r) + " |" for r in rows] + [""]


def solid_page(solid: dict) -> list[str]:
    letter = solid["variant"].split("_")[0]
    out = ["## Second model with solid elements", "",
           f"Variant {letter} again, as a solid of the sheet thickness meshed with second-order tetrahedra ({solid['solver']},",
           f"{solid['mesher']}). The outline, supports, loads and the reading of the results are the same; the element, the",
           "mesh and the deck are not. Its plan, [solid-check-plan.json](solid-check-plan.json), was written before its",
           f"first run: SHA-256 `{solid['plan_sha256']}`.", ""]
    out += table(["Solid mesh size, mm", "Nodes", "Elements", "Mass of the sheet, kg", "Largest residual of forces and moments"],
                 [[num(r["size_mm"]), num(r["nodes"]), num(r["elements"]), num(r["mass_kg"], 4), num(r["equilibrium_worst"])]
                  for r in solid["runs"]])
    out += [f"A planned size did not run: {num(f['size_mm'])} mm." for f in solid["failed"]]
    strip = solid["strip"]
    if strip["rows"]:
        out += ["A straight strip as a cantilever with the same tetrahedra, against beam theory: largest deviation "
                + ", ".join(f"{pct(r['deviation'])} at {num(r['size_mm'])} mm" for r in strip["rows"])
                + f" (limit {pct(strip['limit'])} at the finest size): {'met' if strip['ok'] else 'NOT met'}."]
    out += [f"The strip did not run at {num(size)} mm." for size in solid["strip_failed_mm"]] + [""]
    if not all(solid["same_as"].values()):
        missing = ", ".join(key.replace("_", " ") for key, held in solid["same_as"].items() if not held)
        return out + [f"**No comparison.** The solid check on file was not run from the same: {missing}.", ""]
    if not solid["compared"]:
        return out + ["No comparison: a shell run of this variant or every solid run is missing.", ""]
    lim = solid["limits"]
    rows = []
    for c in UNIT:
        e = solid["cases"][c]
        scale, unit = (1000.0, "mm") if c != "MZ" else (1e6 * 1000.0, "mrad")
        rows.append([UNIT_TEXT[c], f"{num(e['shell'] * scale, 4)} {unit}", f"{num(e['solid'] * scale, 4)} {unit}", pct(e["gap"]),
                     pct(e["solid_change"]), num(e["within"]), "—" if e["resolved"] is None else num(e["resolved"])])
    out += [f"Travel of the bracket per unit load: shell model at {num(solid['shell_size_mm'])} mm against the solid model at "
            f"{num(solid['solid_size_mm'])} mm. A gap is resolved when it is larger than the change of the solid model at its",
            "last refinement.", ""]
    out += table(["Unit load", "Shell model", "Solid model", "Gap", "Change of the solid model at its last refinement",
                  f"Within {pct(lim['compliance'])}", "Gap resolved"], rows)
    rows = []
    for c in UNIT:
        stations = solid["cases"][c]["stations"]
        if not stations:
            rows.append([UNIT_TEXT[c], "0", "—", "—", "—", "—", "—", "—"])
            continue
        worst = max(stations, key=lambda s: stations[s]["gap"] if stations[s]["gap"] is not None else float("inf"))
        w = stations[worst]
        rows.append([UNIT_TEXT[c], str(len(stations)), str(sum(s["within"] for s in stations.values())),
                     "—" if solid["solid_sizes_that_ran"] < 2 else str(sum(s["resolved"] is False for s in stations.values())),
                     f"{pct(w['gap'])} at {worst.replace('_', ' ')}", num(w["shell_MPa"]), num(w["solid_MPa"]), pct(w["solid_change"])])
    out += ["Stress at the named stations, away from fold lines, washers and end joints, for the stations that met the",
            "convergence rule of the shell study. Each gap is taken on the shell value.", ""]
    out += table(["Unit load", "Stations compared", f"Within {pct(lim['station_stress'])}", "Gap not resolved", "Largest gap",
                  "Shell there, MPa", "Solid there, MPa", "Change of the solid value at its last refinement"], rows)
    out += ["Largest stress outside the stations, not compared with any limit. Both models leave out the same zones, so a",
            "value read at the edge of a zone is read at the same distance from the fold in both.", ""]
    out += table(["Unit load", "Shell model, MPa", "Where", "Solid model, MPa", "Where"],
                 [[UNIT_TEXT[c], num(solid["cases"][c]["field_peak"]["shell_MPa"]), where(solid["cases"][c]["field_peak"]["shell_at_flat_mm"]),
                   num(solid["cases"][c]["field_peak"]["solid_MPa"]), where(solid["cases"][c]["field_peak"]["solid_at_flat_mm"])]
                  for c in UNIT])
    ok = solid["agreement"]
    if ok["station_stress"] is None:
        stations = "No station could be compared, so nothing is said about the station stresses."
    else:
        stations = ("On the station stresses they " + ("agree" if ok["station_stress"] else "do NOT agree")
                    + f", over {ok['stations_compared']} stations compared.")
        if ok["unit_loads_without_a_station"]:
            stations += f" For {ok['unit_loads_without_a_station']} of the {len(UNIT)} unit loads no station could be compared."
    out += ["By the limits written beforehand, the two models " + ("agree" if ok["compliance"] else "do NOT agree")
            + " on stiffness. " + stations,
            ("Only one solid size ran, so whether a gap is resolved cannot be judged." if solid["solid_sizes_that_ran"] < 2 else
             "A gap that is not resolved still counts as within or outside its limit, as the plan defines it.")]
    if ok["within_only_on_the_shell_value"]:
        names = ", ".join(f"{s['station'].replace('_', ' ')} under {UNIT_TEXT[s['unit_load']]} ({pct(s['gap_on_the_solid_value'])})"
                          for s in ok["within_only_on_the_shell_value"])
        out += [f"The plan names no base for the gap. Taken on the solid value, {len(ok['within_only_on_the_shell_value'])} of the "
                f"station gaps counted as within would be outside the limit: {names}."]
    out += ["Two models of the same idealisation that agree say nothing about the part.", ""]
    return out


def rounded_page(summary: dict, plan: dict, addendum: dict, loads: dict) -> list[str]:
    block = summary["rounded_outline"]
    base = block["base_variant"]
    conv = dict({base: summary["convergence"][base]}, **block["convergence"])
    cases = dict({base: summary["load_cases"]["variants"][base]}, **block["load_cases"]["variants"])
    names = list(conv)
    letters = {v: v.split("_")[0] for v in names}
    notes = dict({base: plan["variant_notes"][base]}, **addendum["variant_notes"])
    eq = block["equilibrium"]
    same = block["same_as_the_main_runs"]
    main_scan, own_scan = summary.get("reach_scan"), block.get("reach_scan")
    scan = None
    if main_scan and own_scan and (main_scan.get("variants") or {}).get(base):      # the base variant next to the rounded ones
        scan = dict(own_scan, variants=dict({base: main_scan["variants"][base]}, **own_scan["variants"]),
                    verdicts_that_change=[c for c in main_scan["verdicts_that_change"] if c["variant"] == base]
                    + own_scan["verdicts_that_change"])
    flips = changed(scan)
    pad_edges = {v: [s for c in conv[v]["cases"].values() for name, s in c["stations"].items() if name.startswith("pad_edge")]
                 for v in names}
    web_only = {v: bool(pad_edges[v]) and all(s["edge_nodes"] == 0 for s in pad_edges[v]) for v in names}
    out = ["## Addendum: outline rounded where the pad meets the arms", "",
           "The outline of the five sections has a corner at each end of the pad, so each folded edge has a crease there,",
           "and a stress on a crease is never quoted. In this addendum the corner is a rounding. The folded edge follows",
           "it without a crease, and its free edge at the end of the pad is read like any other place.",
           f"Plan: [rounded-outline-plan.json](rounded-outline-plan.json), SHA-256 `{block['plan_sha256']}`."
           + ("" if block["plan_is_the_file_as_it_is"] else " **That file has changed since these runs were made.**"), "",
           f"{block['runs']['total']} runs, {len(block['runs']['failed'])} failed. Largest relative residual of forces and moments: "
           f"{num(eq['worst'])} (limit {num(eq['limit'])}): {'met' if eq['ok'] else 'NOT met'}.",
           ("These runs and those of the five sections come from the same sources, solver and mesher, at the same mesh sizes."
            if all(same.values()) else
            "**These runs do NOT share the " + ", ".join(k.replace("_", " ") for k, held in same.items() if not held)
            + f" of the runs of the five sections: {letters[base]} is not comparable with the others here.**"), ""]
    if web_only[base] and not any(web_only[v] for v in names if v != base):
        out += [f"**The station at the edge of the pad does not read the same metal in {letters[base]} and in the rounded variants.**",
                f"In {letters[base]} every node of a folded edge inside that strip lies within 2.5 sheet thicknesses of the crease,",
                "so the station value comes from the web alone, and the folded edge next to the crease appears only under",
                "\"largest outside the stations\". In the rounded variants the station also reads the folded edges, down to",
                "their free edge. A higher station value there is first of all a wider reading.", ""]
    out += table(["Variant", "Section", "Mass of the sheet, kg", "Nodes at the finest size"],
                 [[letters[v], notes[v], num(conv[v]["mass_kg"], 4), num(conv[v]["nodes"][-1])] for v in names])
    rows = []
    for c in UNIT:
        for v in names:
            e = conv[v]["cases"].get(c)
            if not e:
                rows.append([UNIT_TEXT[c], letters[v], "run missing"] + ["—"] * 6)
                continue
            scale, unit = (1000.0, "mm") if c != "MZ" else (1e6 * 1000.0, "mrad")
            pad = {s: a for s, a in e["stations"].items() if s.startswith("pad_edge")}
            side = max(pad, key=lambda s: pad[s]["fine_MPa"] or 0.0)
            good = {s: a for s, a in e["stations"].items() if a["converged"]}
            top = max(good, key=lambda s: good[s]["fine_MPa"]) if good else None
            rows.append([UNIT_TEXT[c], letters[v], f"{num(e['compliance'][-1] * scale, 4)} {unit}",
                         "converged" if e["compliance_converged"] else "not converged",
                         f"{num(pad[side]['fine_MPa'])} MPa{dagger(station_values(scan, v, c, side))}"
                         + ("" if pad[side]["converged"] else " (not converged)")
                         + (", web only" if pad[side]["edge_nodes"] == 0 else ""),
                         where(pad[side]["at_flat_mm"]),
                         f"{num(good[top]['fine_MPa'])} MPa at {top.replace('_', ' ')}{dagger(reach_values(scan, conv, v, c))}"
                         if top else "none converged",
                         f"{num(e['field_peak']['fine_MPa'])} MPa{dagger(peak_values(scan, v, c))}", where(e["field_peak"]["at_flat_mm"])])
    out += ["Per unit load, finest mesh. The station at the edge of the pad is given on its more stressed side.", ""]
    out += table(["Unit load", "Variant", "Travel", "Frozen rule (1 %)", "Station at the edge of the pad", "Where",
                  "Largest converged station", "Largest outside the stations", "Where"], rows)
    if scan:
        out += ["† marks a value that depends on the reach of the zone around the fold lines, as in the section on that reach",
                "above. The same values at each reach; the station at the edge of the pad is the larger of its sides that",
                "converged:", ""]
        out += reach_page(scan, conv, names, letters, pad_edge=True)
    rows = []
    for case in loads["cases"]:
        row = [case["name"].replace("_", " "), case["tier"]]
        for v in names:
            cell = []
            for bound in BOUNDS:
                entry = cases[v]["cases"][case["name"]][bound] if cases.get(v) else None
                top = entry.get("largest_converged") if entry else None
                mark = ((" ▲" if entry and entry.get("verdict") == "above" else "")
                        + dagger(case_values(scan, v, case["name"], bound)) + (" ◇" if (v, case["name"], bound) in flips else ""))
                cell.append(f"{num(top['von_mises_MPa'])}{mark}" if top else "n.c.")
            row.append(" / ".join(cell))
        rows.append(row)
    out += ["Largest converged station stress under the load cases, nominal / highest load, in MPa, with the limits and",
            "marks of the table of load cases above.", ""]
    out += table(["Case", "Tier"] + [letters[v] for v in names], rows)
    return out


def page(summary: dict, plan: dict, loads: dict, addendum: dict | None = None) -> str:
    conv, cases = summary["convergence"], summary["load_cases"]
    variants = list(plan["variants"])
    sizes = sorted(plan["sizes_mm"], reverse=True)
    letters = {v: v.split("_")[0] for v in variants}
    scan = summary.get("reach_scan")
    flips = changed(scan)
    out = [
        "# Results of the steel concept study — 30 December 2026", "",
        "> [!CAUTION]",
        "> Concept study only. No specimen of 993 115 021 53 has been measured, the interfaces are",
        "> assumptions and photo estimates, and the joints are idealised. Nothing below supports fit,",
        "> strength, fatigue life or manufacture. \"Below\" and \"above\" refer to declared screening",
        "> limits, not to design allowables.", "",
        "This page is written by [summarise.py](summarise.py) from [results/runs.json](results/runs.json).",
        "The plan was frozen first: [plan.json](plan.json), SHA-256 `" + summary["plan_sha256"] + "`.", "",
        "## What ran", "",
        f"- {summary['runs']['total']} runs with {summary['solver']} on meshes from {summary['mesher']}; "
        f"{len(summary['runs']['failed'])} failed.",
    ]
    out += [f"- Failed: `{name}`." for name in summary["runs"]["failed"]]
    eq = summary["equilibrium"]
    out += [f"- Largest relative residual of forces and moments: {num(eq['worst_on_rigid_supports'])} on rigid supports and "
            f"{num(eq['worst_on_springs'])} over the {eq['runs_on_springs']} runs on springs "
            f"(limit {num(eq['limit'])}): {'met' if eq['ok'] else 'NOT met'}.",
            f"- {eq['note']}. The spring forces the solver prints differ from that by at most "
            f"{num(eq['spring_force_gap'])} of the largest reaction.", "",
            "## Checks against closed forms", ""]
    out += table(["Check", "Mesh size, mm", "Nodes", "Deviation", "Frozen limit", "Met"],
                 [[r["check"], num(r["size_mm"]), num(r["nodes"]), pct(r["deviation"]),
                   "none" if r["limit"] is None else pct(r["limit"]), "—" if r["ok"] is None else num(r["ok"])]
                  for r in summary["benchmarks"]["rows"]])
    out += ["All frozen limits are met." if summary["benchmarks"]["all_frozen_criteria_met"] else
            "**Not every frozen limit is met. The carrier results below are therefore not qualified.**", "",
            "## The sections", ""]
    out += table(["Variant", "Section", "Mass of the sheet, kg", "Nodes at 2 mm"],
                 [[letters[v], plan["variant_notes"][v], num(conv[v]["mass_kg"], 4), num(conv[v]["nodes"][-1])] for v in variants])
    out += ["The mass is that of the modelled sheet only: no tubes, welds or fasteners.", "",
            "## Stiffness per unit load", "",
            "Travel of the bracket per unit load on rigid mounts, finest mesh, and its change at the two refinements.", ""]
    rows = []
    for v in variants:
        for c in UNIT:
            e = conv[v]["cases"].get(c)
            if not e:
                rows.append([letters[v], UNIT_TEXT[c], "run missing"] + ["—"] * len(sizes))
                continue
            scale, unit = (1000.0, "mm") if c != "MZ" else (1e6 * 1000.0, "mrad")
            rows.append([letters[v], UNIT_TEXT[c], f"{num(e['compliance'][-1] * scale, 4)} {unit}"]
                        + [pct(x) for x in e["compliance_change"]]
                        + ["converged" if e["compliance_converged"] else "not converged"])
    out += table(["Variant", "Unit load", "Travel"] + [f"Change {a:g} to {b:g} mm" for a, b in zip(sizes[:-1], sizes[1:])]
                 + ["Frozen rule (1 %)"], rows)
    out += ["## Stress per unit load at the named stations", "",
            "Largest von Mises stress in each station strip, away from fold lines, washers and end joints, finest mesh.",
            "A station counts only if its value changes by less than 5 % from 4 to 2 mm.", "",
            "Fold lines are the folds between the web and the folded edges, the creases where the edge of the pad meets the",
            "edge of an arm, and the joints with the back plate. Nodes within 2.5 sheet thicknesses of one are left out.",
            "Positions are in the flat sheet before the bend, in mm: x along the bar from the middle, y up, z through the",
            "sheet, negative towards the free end of the folded edges.", ""]
    pad_edges = [s for v in variants for e in conv[v]["cases"].values() for name, s in e["stations"].items()
                 if name.startswith("pad_edge")]
    if pad_edges and all(s["edge_nodes"] == 0 for s in pad_edges):
        out += ["At the edge of the pad the whole strip lies within 2.5 sheet thicknesses of the crease in each folded edge.",
                "That station therefore reads the web alone, in every section. What a folded edge carries next to the crease",
                "appears only as the largest stress outside the stations.", ""]
    rows = []
    for v in variants:
        for c in UNIT:
            e = conv[v]["cases"].get(c)
            if not e:
                continue
            good = {s: a for s, a in e["stations"].items() if a["converged"]}
            top = max(good, key=lambda s: good[s]["fine_MPa"]) if good else None
            rows.append([letters[v], UNIT_TEXT[c], f"{len(good)} of {len(e['stations'])}",
                         f"{num(good[top]['fine_MPa'])} MPa at {top.replace('_', ' ')}{dagger(reach_values(scan, conv, v, c))}"
                         if top else "none converged",
                         where(good[top]["at_flat_mm"]) if top else "—",
                         f"{num(e['field_peak']['fine_MPa'])} MPa{dagger(peak_values(scan, v, c))}, changed {pct(e['field_peak']['change'])}",
                         where(e["field_peak"]["at_flat_mm"])])
    out += table(["Variant", "Unit load", "Stations converged", "Largest converged station", "Where",
                  "Largest outside the stations", "Where"], rows)
    out += ["The last two columns give the largest stress anywhere away from fold lines, washers and end joints, with its",
            "change from 4 to 2 mm. It is not a station and is not set against any limit.", ""]
    missed = [f"{letters[v]} under {UNIT_TEXT[c]} at {name.replace('_', ' ')} ({pct(s['change'])})" for v in variants for c in UNIT
              for name, s in (conv[v]["cases"].get(c) or {"stations": {}})["stations"].items() if not s["converged"]]
    if missed:
        out += ["Stations that missed the rule, with their change from 4 to 2 mm: " + "; ".join(missed) + ".", ""]
    if scan:
        reaches = " / ".join(f"{r:g}" for r in scan["reaches_in_thicknesses"])
        out += reach_note() + ["",
                "### How far the reach of the left-out zones moves these values", "",
                "The plan says \"away from fold lines\" and names no distance. The model leaves out the nodes within "
                f"{scan['model_reach_in_thicknesses']:g} sheet",
                "thicknesses of a fold line. Where the stress still rises towards a fold, the largest value outside the zone sits",
                "at its edge and moves with that choice. The stress fields of the finest meshes are read here again with the zone",
                f"at {reaches} thicknesses. \"Moves by\" is the change from the model's reach to the narrowest and to the widest",
                "zone. The zones around the washers and at the end joints are not varied, so a value without a mark can still be",
                "read at the edge of one of those. Which stations count as converged is taken from the model's reach, since the",
                "stress fields of the coarser meshes are not kept.", ""]
        out += reach_page(scan, conv, variants, letters)
        out += ["A value that falls from the model's reach to the widest zone is the stress at a distance from a fold that the",
                "model chose, beside a fold drawn as a sharp line without its bend radius. It is not the stress of the fold. A",
                "value that is the same at those two and higher at the narrowest zone is not read beside a fold: a higher stress",
                "lies inside the model's zone. Either way the comparison with a limit holds only as far as the three readings",
                "agree. The values at each reach for every load case are in [results/summary.json](results/summary.json).", ""]
    lim = cases["limits_MPa"]
    out += ["## Load cases, second version", "",
            "Loads from [loads-v2.json](loads-v2.json): screening loads from public data and declared assumptions, none measured.",
            f"Service cases are set against {num(lim['service'])} MPa and abuse cases against the {num(lim['abuse'])} MPa yield placeholder of",
            "[acceptance-criteria.json](../../evidence/acceptance-criteria.json). Each cell gives the largest converged station stress",
            "for the nominal and for the highest load, in MPa, on rigid mounts. `n.c.` marks a case with no converged station.", ""]
    rows = []
    for case in loads["cases"]:
        row = [case["name"].replace("_", " "), case["tier"]]
        for v in variants:
            block = cases["variants"].get(v)
            cell = []
            for bound in BOUNDS:
                entry = block["cases"][case["name"]][bound] if block else None
                top = entry.get("largest_converged") if entry else None
                mark = {"above": " ▲", "below": "", "not compared": ""}.get(entry.get("verdict", "") if entry else "", "")
                if top:
                    mark += dagger(case_values(scan, v, case["name"], bound)) + (" ◇" if (v, case["name"], bound) in flips else "")
                cell.append(f"{num(top['von_mises_MPa'])}{mark}" if top else "n.c.")
            row.append(" / ".join(cell))
        rows.append(row)
    out += table(["Case", "Tier"] + [letters[v] for v in variants], rows)
    out += ["▲ marks a value above its screening limit. Retention cases have no limit here."]
    if scan:
        out += reach_note() + ["◇ marks a comparison with a limit that comes out differently when that zone is "
                               f"{scan['reaches_in_thicknesses'][0]:g} or {scan['reaches_in_thicknesses'][-1]:g} sheet thicknesses",
                               "wide: see the section on the reach of the left-out zones above."]
    out += ["",
            "### Largest stress outside the stations under the same cases", "",
            "Largest von Mises stress anywhere away from fold lines, washers and end joints, nominal / highest load, in MPa.",
            "It is not set against any limit: its convergence is checked for the unit loads only, in the table above.", ""]
    rows = []
    for case in loads["cases"]:
        row = [case["name"].replace("_", " "), case["tier"]]
        for v in variants:
            block = cases["variants"].get(v)
            cell = []
            for bound in BOUNDS:
                entry = block["cases"][case["name"]][bound] if block else None
                peak = entry.get("field_peak_off_fold") if entry else None
                cell.append(num(peak["von_mises_MPa"]) + dagger(case_values(scan, v, case["name"], bound, "field_peak_MPa"))
                            if peak else "—")
            row.append(" / ".join(cell))
        rows.append(row)
    out += table(["Case", "Tier"] + [letters[v] for v in variants], rows)
    out += [f"### Travel of the bracket under the service cases (limit {num(cases['displacement_limit_mm'])} mm, rigid mounts)", ""]
    rows = []
    for case in loads["cases"]:
        if case["tier"] != "service":
            continue
        row = [case["name"].replace("_", " ")]
        for v in variants:
            block = cases["variants"].get(v)
            cell = []
            for bound in BOUNDS:
                entry = block["cases"][case["name"]][bound] if block else None
                if not entry:
                    cell.append("—")
                    continue
                mark = " ▲" if entry.get("travel_verdict") == "above" else " (n.c.)" if entry.get("travel_verdict") == "not compared" else ""
                cell.append(f"{num(entry['bracket_travel_mm'])}{mark}")
            row.append(" / ".join(cell))
        rows.append(row)
    out += table(["Case"] + [letters[v] + ", mm" for v in variants], rows)
    out += ["## How far the assumptions move the answer", "",
            "One change at a time on the 4 mm mesh. Each cell is the ratio to the unchanged model: travel of the bracket,",
            "then largest stress at the stations that converged. With springs the travel includes the give of the mounts.", "",
            "`span`: distance between the end tubes. `bolt_upper`, `bolt_lower`: spacing of the upper and lower pair of holes.",
            "`bolt_rows`: distance between the two rows. `group_up`, `group_side`: position of the hole group. `bow`: middle of",
            "the bar to the tube line. `lean_from`: where the arms start to lean. `washer`: diameter held rigid under each bolt.",
            "`joint_strip`: length held rigid at each end. `blend`: half-length of the rounding where the arms start to lean.",
            "`mount_height`: mount point above the middle of the bar. `tube_offset`: mount point in front of the sheet.", ""]
    for v, block in summary["sensitivity"].items():
        out += [f"### Variant {letters[v]}", ""]
        if not block:
            out += ["Baseline missing.", ""]
            continue
        rows = []
        for r in block["rows"]:
            if r["status"] != "ok":
                rows.append([r["change"], r["kind"]] + ["run failed"] * len(UNIT))
                continue
            rows.append([r["change"], r["kind"]] + [f"{num(r['compliance_ratio'][c], 3)} / {num(r['stress_ratio'][c], 3)}" for c in UNIT])
        out += table(["Change", "Kind"] + [UNIT_TEXT[c] for c in UNIT], rows)
    out += ["## Independent checks", "",
            "Statics gives the reactions and the moment the bracket must hold without any stiffness.", ""]
    rows = []
    for v in variants:
        block = summary["independent_checks"].get(v)
        for r in (block or {}).get("statics", []):
            rows.append([letters[v], r["quantity"], num(r["statics"], 6), num(r["model"], 6), pct(r["relative_gap"])])
    out += table(["Variant", "Quantity", "Statics", "Model", "Gap"], rows)
    beams = [b for b in ((summary["independent_checks"].get(v) or {}).get("beam") for v in variants)
             if b and None not in (b["model_near_fold_MPa"], b["model_near_free_edge_MPa"])]
    falls = bool(beams) and all(b["model_near_free_edge_MPa"] < b["model_near_fold_MPa"] for b in beams)
    between = all(b["model_near_free_edge_MPa"] < b["beam_stress_MPa"] < b["model_near_fold_MPa"] for b in beams)
    out += ["Two checks of the stress field at the middle of an arm under 1 kN down. First, the model's stresses summed over",
            "the section must return the bending moment that statics gives; the sum uses bin averages of nodal values and",
            "treats the corners roughly. Second, beam theory gives one bending stress for a whole folded edge."]
    if falls:
        out += ["In the model the stress falls from the fold to the free edge in every variant, the boxed one included, and the",
                ("beam value lies between the two." if between else "beam value does NOT lie between the two in every variant.")
                + " What causes that fall is not separated here.", ""]
    else:
        out += ["**In the model the stress does NOT fall from the fold to the free edge in every variant.**", ""]
    rows = []
    for v in variants:
        b = (summary["independent_checks"].get(v) or {}).get("beam")
        if b:
            rows.append([letters[v], num(b["station_mm"]), "closed" if b["closed_section"] else "open",
                         num(b["moment_Nmm"]), num(b["section_moment_ratio"], 3), num(b["beam_stress_MPa"]),
                         num(b["model_near_fold_MPa"]), num(b["model_near_free_edge_MPa"])])
    out += table(["Variant", "Station, mm", "Section there", "Moment from statics, N·mm", "Model's section moment / statics",
                  "Beam theory, MPa", "Model near the fold, MPa", "Model near the free edge, MPa"], rows)
    if summary.get("solid_check"):
        out += solid_page(summary["solid_check"])
    if summary.get("rounded_outline") and addendum:
        out += rounded_page(summary, plan, addendum, loads)
    out += ["## Limits", "", plan["limits"], "",
            "The stress fields of the finest meshes stay outside Git. Their SHA-256 values are in",
            "[results/summary.json](results/summary.json), with every number of this page.", ""]
    return "\n".join(out)


def from_committed() -> tuple[dict, str]:
    """Summary and page rebuilt from the committed files alone: no solver, no stress field, no extra package.

    Two blocks need the stress fields, which stay outside Git, and are taken from the committed
    summary: combined_stations (the stresses of the combined load cases, the reading of the
    section at the middle of an arm, the hashes of the fields) and the scan of the reach of the
    left-out zones. Everything else is computed again. The tests tie the load cases and the scan
    to the committed runs as far as that can be done without the fields, and say what is left.
    """
    plan, loads, criteria = load(HERE / "plan.json"), load(HERE / "loads-v2.json"), load(ROOT / CRITERIA)
    committed = load(RESULTS / "summary.json")
    runs_doc = load(RESULTS / "runs.json")
    addendum = optional(HERE / "rounded-outline-plan.json")
    before = committed.get("rounded_outline") or {}
    rounded = rounded_outline(optional(RESULTS / "rounded-runs.json"), addendum, loads, criteria,
                              before.get("combined_stations") or {}, runs_doc, plan,
                              hash_if_there(HERE / "rounded-outline-plan.json"), before.get("reach_scan"))
    summary = build(runs_doc, load(RESULTS / "benchmarks.json"), plan, loads, criteria,
                    committed["combined_stations"], optional(RESULTS / "solid-check.json"),
                    optional(HERE / "solid-check-plan.json"), rounded, hash_if_there(HERE / "solid-check-plan.json"),
                    committed.get("reach_scan"))
    return summary, page(summary, plan, loads, addendum)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--work", type=Path, help="private run area holding results.json, benchmarks.json and the fields")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    if args.check:
        summary, text = from_committed()
        problems = []
        if text_of(summary) != (RESULTS / "summary.json").read_text(encoding="utf-8"):
            problems.append("results/summary.json does not follow from the committed runs")
        if text != (HERE / "RESULTS.md").read_text(encoding="utf-8"):
            problems.append("RESULTS.md does not follow from the summary")
        if summary["plan_sha256"] != sha256(HERE / "plan.json"):
            problems.append("plan.json changed after the runs")
        if problems:
            raise SystemExit("; ".join(problems))
        print("summary and page follow from the committed runs")
        return
    if not args.work:
        parser.error("--work or --check is required")
    plan, loads, criteria = load(HERE / "plan.json"), load(HERE / "loads-v2.json"), load(ROOT / CRITERIA)
    runs_doc, bench = load(args.work / "results.json"), load(args.work / "benchmarks.json")
    runs = {r["job"]: r for r in runs_doc["runs"]}
    combined = combine_from_fields(args.work, runs, plan, loads)
    reach = reach_scan(args.work, runs, plan, loads, criteria, convergence(runs, plan))
    RESULTS.mkdir(exist_ok=True)
    addendum, rounded_doc = optional(HERE / "rounded-outline-plan.json"), optional(args.work / "rounded" / "results.json")
    rounded = None
    if addendum and rounded_doc:        # the addendum ran in the folder "rounded" of the same private area
        rounded_runs = {r["job"]: r for r in rounded_doc["runs"]}
        rounded = rounded_outline(rounded_doc, addendum, loads, criteria,
                                  combine_from_fields(args.work / "rounded", rounded_runs, addendum, loads), runs_doc, plan,
                                  hash_if_there(HERE / "rounded-outline-plan.json"),
                                  reach_scan(args.work / "rounded", rounded_runs, addendum, loads, criteria,
                                             convergence(rounded_runs, addendum)))
        (RESULTS / "rounded-runs.json").write_text(text_of(rounded_doc, compact=True), encoding="utf-8")
    summary = build(runs_doc, bench, plan, loads, criteria, combined, optional(RESULTS / "solid-check.json"),
                    optional(HERE / "solid-check-plan.json"), rounded, hash_if_there(HERE / "solid-check-plan.json"), reach)
    (RESULTS / "runs.json").write_text(text_of(runs_doc, compact=True), encoding="utf-8")
    (RESULTS / "benchmarks.json").write_text(text_of(bench), encoding="utf-8")
    (RESULTS / "summary.json").write_text(text_of(summary), encoding="utf-8")
    (HERE / "RESULTS.md").write_text(page(summary, plan, loads, addendum), encoding="utf-8")
    print(f"runs {summary['runs']['total']} ok {summary['runs']['ok']} failed {len(summary['runs']['failed'])}")
    print("benchmarks met:", summary["benchmarks"]["all_frozen_criteria_met"], "equilibrium:", summary["equilibrium"])
    for name in ("runs.json", "benchmarks.json", "summary.json"):
        print(name, (RESULTS / name).stat().st_size, "bytes")


if __name__ == "__main__":
    main()
