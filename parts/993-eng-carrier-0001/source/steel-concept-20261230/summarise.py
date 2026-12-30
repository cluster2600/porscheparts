#!/usr/bin/env python3
"""Tables of the steel concept study, written from the collected runs.

    summarise.py --work DIR    reads the private run area, writes results/ and RESULTS.md
    summarise.py --check       rebuilds the summary and the page from results/ and compares

No number in RESULTS.md is typed by hand. The stresses of the combined load cases need the
stress fields of the finest meshes, which stay outside Git: --check takes those values from
the committed summary and rebuilds everything else from results/runs.json.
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


def sig(x, digits: int = 5):
    if x is None or (isinstance(x, float) and not math.isfinite(x)):
        return None
    return float(f"{x:.{digits}g}")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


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
                                  "converged": change is not None and change < crit["station_stress_change_below"]}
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


def combine_from_fields(work: Path, runs: dict, plan: dict, loads: dict) -> dict:
    """Largest von Mises stress at each named station, away from folds, for each combined load case."""
    import numpy as np
    from carrier_model import stress_report

    finest = min(plan["sizes_mm"])
    out = {}
    for variant in plan["variants"]:
        name = f"{variant}/h{finest:g}/roller"
        record, path = runs.get(name), work / name / "fields.npz"
        if not record or record["status"] != "ok" or not path.exists():
            out[variant] = None
            continue
        p = record["parameters"]
        thickness = {"web": p["t"], "flange": p["t"], "back": p["back_t"]}
        data = np.load(path)
        xyz = data["xyz"]
        fields = {c: data[f"S_{c}"] for c in UNIT}
        unit = {c: record["run"]["cases"][c]["load"]["value"] for c in UNIT}
        cases = {}
        for case in loads["cases"]:
            entry = {}
            for bound in BOUNDS:
                tensors = []
                for signs in sign_sets(case):
                    total = np.zeros_like(fields["FY"])
                    for c in UNIT:
                        value = case.get(COMPONENT[c], {}).get(bound, 0.0) * signs.get(c, 1)
                        if value:
                            total = total + (value / unit[c]) * fields[c]
                    tensors.append({"STRESS": total})
                worst: dict[str, float] = {}
                for report in stress_report({"xyz": xyz, "steps": tensors}, p, thickness):
                    for station, at in report["stations"].items():
                        if at["von_mises_off_fold_MPa"] is not None:
                            worst[station] = max(worst.get(station, 0.0), at["von_mises_off_fold_MPa"])
                entry[bound] = {"stations_MPa": {k: sig(v) for k, v in worst.items()}, "sign_combinations": len(tensors)}
            cases[case["name"]] = entry
        out[variant] = {"fields_sha256": sha256(path), "cases": cases,
                        "arm_mid_axial_MPa": flange_stress(np, xyz, fields["FY"], p)}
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


def balance(record: dict) -> float:
    """Largest relative residual of forces and moments of one run.

    At a sprung mount CalculiX prints the force in the spring, not a reaction, and the run script
    added the spring reaction to it: the `equilibrium` entries of the runs on springs count the
    springs twice. Their balance is rebuilt here from the recorded residual and the spring reactions.
    """
    run, p = record["run"], record["parameters"]
    worst = 0.0
    lever = math.hypot(p["x_tube"] + abs(p["group_side"]), p["bow"] + p["tube_offset"])
    for case in run["cases"].values():
        if run["support"] != "springs":
            worst = max(worst, case["equilibrium"]["relative_force"], case["equilibrium"]["relative_moment"])
            continue
        force = list(case["equilibrium"]["force_residual_N"])
        moment = list(case["equilibrium"]["moment_residual_Nmm"])
        for name, side in (("mount_l", -1), ("mount_r", 1)):
            pull = case[name]["spring_N"]
            arm = (side * p["x_tube"] - p["group_side"], p["mount_height"] - p["group_up"], p["bow"] + p["tube_offset"])
            force = [f + s for f, s in zip(force, pull)]
            moment = [moment[0] + arm[1] * pull[2] - arm[2] * pull[1],
                      moment[1] + arm[2] * pull[0] - arm[0] * pull[2],
                      moment[2] + arm[0] * pull[1] - arm[1] * pull[0]]
        load = abs(case["load"]["value"])
        scale_f, scale_m = (load, load * lever) if case["load"]["kind"] == "force_N" else (load / lever, load)
        worst = max(worst, math.sqrt(sum(v * v for v in force)) / scale_f, math.sqrt(sum(v * v for v in moment)) / scale_m)
    return worst


# --- summary and page -------------------------------------------------------------------------

def build(runs_doc: dict, bench: dict, plan: dict, loads: dict, criteria: dict, combined: dict) -> dict:
    runs = {r["job"]: r for r in runs_doc["runs"]}
    conv = convergence(runs, plan)
    done = [r for r in runs.values() if r["status"] == "ok"]
    rigid = max((balance(r) for r in done if r["run"]["support"] != "springs"), default=None)
    sprung = max((balance(r) for r in done if r["run"]["support"] == "springs"), default=None)
    limit = plan["criteria"]["equilibrium_relative_residual_at_most"]
    bench_rows = benchmark_rows(bench, plan["criteria"]["benchmarks"])
    return {
        "schema": "993-eng-carrier-steel-concept-summary/1",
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
        "equilibrium": {"worst_on_rigid_supports": sig(rigid, 3), "worst_on_springs_rebuilt": sig(sprung, 3),
                        "runs_on_springs": sum(r["run"]["support"] == "springs" for r in done), "limit": limit,
                        "ok": all(v is not None and v <= limit for v in (rigid, sprung)),
                        "note": "At a sprung mount CalculiX prints the force in the spring, and the run script added the "
                                "spring reaction to it, so the equilibrium entries of the runs on springs in runs.json "
                                "count the springs twice. Their balance is rebuilt from the applied load, the spring "
                                "reactions and the moments held at the bracket"},
        "convergence": conv,
        "load_cases": load_cases(runs, plan, loads, criteria, conv, combined),
        "sensitivity": sensitivity(runs, plan, conv),
        "independent_checks": hand_checks(runs, plan, combined),
        "combined_stations": combined,
    }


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


def table(head: list[str], rows: list[list[str]]) -> list[str]:
    return ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)] + ["| " + " | ".join(r) + " |" for r in rows] + [""]


def page(summary: dict, plan: dict, loads: dict) -> str:
    conv, cases = summary["convergence"], summary["load_cases"]
    variants = list(plan["variants"])
    sizes = sorted(plan["sizes_mm"], reverse=True)
    letters = {v: v.split("_")[0] for v in variants}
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
            f"{num(eq['worst_on_springs_rebuilt'])} over the {eq['runs_on_springs']} runs on springs "
            f"(limit {num(eq['limit'])}): {'met' if eq['ok'] else 'NOT met'}.",
            f"- {eq['note']}.", "",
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
            "A station counts only if its value changes by less than 5 % from 4 to 2 mm.", ""]
    rows = []
    for v in variants:
        for c in UNIT:
            e = conv[v]["cases"].get(c)
            if not e:
                continue
            good = {s: a for s, a in e["stations"].items() if a["converged"]}
            top = max(good, key=lambda s: good[s]["fine_MPa"]) if good else None
            rows.append([letters[v], UNIT_TEXT[c], f"{len(good)} of {len(e['stations'])}",
                         f"{num(good[top]['fine_MPa'])} MPa at {top.replace('_', ' ')}" if top else "none converged",
                         f"{num(e['field_peak']['fine_MPa'])} MPa, changed {pct(e['field_peak']['change'])}"])
    out += table(["Variant", "Unit load", "Stations converged", "Largest converged station", "Peak anywhere off the folds (not quoted)"], rows)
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
                cell.append(f"{num(top['von_mises_MPa'])}{mark}" if top else "n.c.")
            row.append(" / ".join(cell))
        rows.append(row)
    out += table(["Case", "Tier"] + [letters[v] for v in variants], rows)
    out += ["▲ marks a value above its screening limit. Retention cases have no limit here.", "",
            f"### Travel of the bracket under the service cases (limit {num(cases['displacement_limit_mm'])} mm, rigid mounts)", ""]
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
    out += ["Two checks of the stress field at the middle of an arm under 1 kN down. First, the model's stresses summed over",
            "the section must return the bending moment that statics gives; the sum uses bin averages of nodal values and",
            "treats the corners roughly. Second, beam theory gives one bending stress for a whole folded edge. In the model",
            "the stress falls from the fold to the free edge in every variant, the boxed one included, and the beam value",
            "lies between the two. What causes that fall is not separated here.", ""]
    rows = []
    for v in variants:
        b = (summary["independent_checks"].get(v) or {}).get("beam")
        if b:
            rows.append([letters[v], num(b["station_mm"]), "closed" if b["closed_section"] else "open",
                         num(b["moment_Nmm"]), num(b["section_moment_ratio"], 3), num(b["beam_stress_MPa"]),
                         num(b["model_near_fold_MPa"]), num(b["model_near_free_edge_MPa"])])
    out += table(["Variant", "Station, mm", "Section there", "Moment from statics, N·mm", "Model's section moment / statics",
                  "Beam theory, MPa", "Model near the fold, MPa", "Model near the free edge, MPa"], rows)
    out += ["## Limits", "", plan["limits"], "",
            "The stress fields of the finest meshes stay outside Git. Their SHA-256 values are in",
            "[results/summary.json](results/summary.json), with every number of this page.", ""]
    return "\n".join(out)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--work", type=Path, help="private run area holding results.json, benchmarks.json and the fields")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    plan, loads, criteria = load(HERE / "plan.json"), load(HERE / "loads-v2.json"), load(ROOT / CRITERIA)
    if args.check:
        runs_doc, bench = load(RESULTS / "runs.json"), load(RESULTS / "benchmarks.json")
        committed = load(RESULTS / "summary.json")
        summary = build(runs_doc, bench, plan, loads, criteria, committed["combined_stations"])
        problems = []
        if text_of(summary) != (RESULTS / "summary.json").read_text(encoding="utf-8"):
            problems.append("results/summary.json does not follow from results/runs.json")
        if page(summary, plan, loads) != (HERE / "RESULTS.md").read_text(encoding="utf-8"):
            problems.append("RESULTS.md does not follow from the summary")
        if runs_doc["plan_sha256"] != sha256(HERE / "plan.json"):
            problems.append("plan.json changed after the runs")
        if problems:
            raise SystemExit("; ".join(problems))
        print("summary and page follow from the committed runs")
        return
    if not args.work:
        parser.error("--work or --check is required")
    runs_doc, bench = load(args.work / "results.json"), load(args.work / "benchmarks.json")
    runs = {r["job"]: r for r in runs_doc["runs"]}
    combined = combine_from_fields(args.work, runs, plan, loads)
    summary = build(runs_doc, bench, plan, loads, criteria, combined)
    RESULTS.mkdir(exist_ok=True)
    (RESULTS / "runs.json").write_text(text_of(runs_doc, compact=True), encoding="utf-8")
    (RESULTS / "benchmarks.json").write_text(text_of(bench), encoding="utf-8")
    (RESULTS / "summary.json").write_text(text_of(summary), encoding="utf-8")
    (HERE / "RESULTS.md").write_text(page(summary, plan, loads), encoding="utf-8")
    print(f"runs {summary['runs']['total']} ok {summary['runs']['ok']} failed {len(summary['runs']['failed'])}")
    print("benchmarks met:", summary["benchmarks"]["all_frozen_criteria_met"], "equilibrium:", summary["equilibrium"])
    for name in ("runs.json", "benchmarks.json", "summary.json"):
        print(name, (RESULTS / name).stat().st_size, "bytes")


if __name__ == "__main__":
    main()
