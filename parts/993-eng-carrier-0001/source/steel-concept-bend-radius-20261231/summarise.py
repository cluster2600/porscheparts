#!/usr/bin/env python3
"""Stress reading and tables of the bend-radius study of the carrier steel concept, by plan.json.

    summarise.py --work DIR --strip FILE   reads the kept result files of the runs under DIR and the result
                                           of strip_check.py, writes results/ and RESULTS.md
    summarise.py --check                   rebuilds the summary and the page from results/ and compares

Written after plan.json was frozen and after the runs had finished (plan.json, "reading"). The run
script reads no stress: this is the only place where a stress of this model is read.

results/readings.json holds what is read from the stress fields, which stay outside Git.
results/summary.json and RESULTS.md follow from the committed files alone and are rebuilt by --check.
No number in RESULTS.md is typed by hand.
"""
from __future__ import annotations

import argparse
import hashlib
import itertools
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
BASE = HERE.parent / "steel-concept-20261230"
RESULTS = HERE / "results"
CRITERIA = "parts/993-eng-carrier-0001/evidence/acceptance-criteria.json"
SHELL_SUMMARY = "parts/993-eng-carrier-0001/source/steel-concept-20261230/results/summary.json"
UNIT = ("FY", "FZ", "FX", "MZ")
COMPONENT = {"FY": "FY_N", "FZ": "FZ_N", "FX": "FX_N", "MZ": "MZ_Nmm"}
UNIT_TEXT = {"FY": "1 kN down", "FZ": "1 kN front to back", "FX": "1 kN along the bar", "MZ": "1 kN·m about the crank direction"}
BOUNDS = ("nominal", "max")
BOUND_TEXT = {"nominal": "nominal", "max": "highest"}
REGIONS = ("web", "bend", "edge")
REGION_TEXT = {"web": "flat web", "bend": "bend", "edge": "folded edge"}
STRIP = 4.0                 # mm either side of a station (plan.json, reading.stations)
ON_A_LINE = 0.01            # mm: a node this close to a line that bounds a bend counts as in the bend
DEPENDS = 0.05              # plan.json, criteria.depends_on_radius: "more than 5 % of the larger one"
AGREEMENT = (0.95, 1.05)    # plan.json, criteria.agreement_with_shell_model
SHELL_OUTLINE = {15.0: "F_fold40_round15", 30.0: "G_fold40_round30"}    # same rounding of the outline, as shells
JOB_SETTINGS = ("name", "variant", "level", "pad_blend", "inside_radius", "size", "bend_size", "memory_kb")
NOT_CONVERGED, POOR = "†", "‡"


def sig(x, digits: int = 6):
    if x is None or (isinstance(x, float) and not math.isfinite(x)):
        return None
    return float(f"{x:.{digits}g}")


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load(path: Path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def text_of(data, compact: bool = False) -> str:
    if compact:
        return json.dumps(data, separators=(",", ":"), ensure_ascii=False) + "\n"
    return json.dumps(data, indent=1, ensure_ascii=False) + "\n"


def fingerprint(job: dict, stamp: dict) -> str:
    """As bend_model.fingerprint: SHA-256 of the source hashes, the plan, the tool versions and the settings of one run."""
    payload = {"stamp": stamp, "job": {key: job.get(key) for key in JOB_SETTINGS}}
    return hashlib.sha256(json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def run_name(variant: str, level: str) -> str:
    return f"{variant}__{level}"


def sign_sets(case: dict):
    """The combinations of signs of one load case, as in the study of 30 December."""
    flips = [c for c in UNIT if c in case.get("run_both_signs_of", [])]
    for signs in itertools.product((1, -1), repeat=len(flips)):
        yield dict(zip(flips, signs))


# --- reading the stress fields (needs numpy and the kept result files) ------------------------

def read_fields(np, shellfe, bow, folder: Path, record: dict, p: dict):
    """Positions before the bar is bent and the stress tensors of the unit cases, from the kept files of one run.

    The result file is parsed once and its stresses are kept beside it, under its SHA-256.
    """
    kept = record["kept"]
    frd_path, flat_path = folder / kept["result_file"], folder / kept["flat_positions"]
    if sha256(frd_path) != kept["result_file_sha256"] or sha256(flat_path) != kept["flat_positions_sha256"]:
        raise SystemExit(f"{record['name']}: the kept files are not the ones the record names")
    flat = np.load(flat_path)
    nodes = record["nodes"]
    if list(record["cases"]) != list(UNIT) or len(flat) != nodes:
        raise SystemExit(f"{record['name']}: the record does not describe the kept files")
    cache = folder / "fields.npz"
    if cache.exists():
        data = np.load(cache)
        if str(data["result_file_sha256"]) == kept["result_file_sha256"]:
            return flat, {c: data[f"S_{c}"] for c in UNIT}, float(data["positions_gap_mm"])
    frd = shellfe.read_frd(frd_path)
    if not np.array_equal(frd["ids"][:nodes], np.arange(1, nodes + 1)) or len(frd["steps"]) != len(UNIT):
        raise SystemExit(f"{record['name']}: the result file does not hold the nodes and steps of the run")
    fields = {c: step["STRESS"][:nodes] for c, step in zip(UNIT, frd["steps"])}
    if not all(np.isfinite(field).all() for field in fields.values()):
        raise SystemExit(f"{record['name']}: a node of the mesh has no stress")
    gap = float(np.abs(frd["xyz"][:nodes] - bow(flat, p)).max())
    np.savez(cache, result_file_sha256=kept["result_file_sha256"], positions_gap_mm=gap,
             **{f"S_{c}": fields[c] for c in UNIT})
    return flat, fields, gap


def geometry(np, model, flat, p: dict, r_i: float) -> dict:
    """Which nodes are left out, which strip and which region each node belongs to (plan.json, reading).

    Positions are those before the bar is bent. `across` is the distance of a node from the outline of the
    web, across it, in the plane of the web, positive towards the middle of the web. A bend turns about an
    axis that lies half a thickness plus the inside radius inside the outline and as far below the
    mid-plane of the web. The flat web lies further inside than that axis, a folded edge lies below it,
    and the bend is what is left: the quarter turn between the two.
    """
    x, y, z = flat[:, 0], flat[:, 1], flat[:, 2]
    t, xp, xe, w = p["t"], p["pad_half_length"], p["x_end"], p["pad_blend"]
    washer = np.zeros(len(x), dtype=bool)
    for cx, cy in model.bolt_centres(p):
        washer |= np.hypot(x - cx, y - cy) <= p["washer"] / 2 + 2 * t
    washer &= z >= -t                               # a washer sits on the web: deeper down nothing is under one
    ends = np.abs(x) >= xe - p["joint_strip"] - 10.0
    across = np.full(len(x), np.inf)
    for side in (-1, 1):
        pad = p["group_up"] + side * p["pad_height"] / 2
        slope = (side * p["tip_height"] / 2 - pad) / (xe - xp) * np.clip((np.abs(x) - xp + w) / (2 * w), 0.0, 1.0)
        across = np.minimum(across, side * (model.edge_y(x, p, side) - y) / np.hypot(1.0, slope))
    axis = t / 2 + r_i
    edge = z < -axis - ON_A_LINE
    web = ~edge & (across > axis + ON_A_LINE)
    region = np.where(edge, 2, np.where(web, 0, 1))
    radius = np.hypot(across - axis, z + axis)
    admissible = ~(washer | ends)
    stations = model.station_table(p)
    strips = {f"{name}_{label}": np.flatnonzero(admissible & (np.abs(x - sign * xs) <= STRIP))
              for name, xs in stations.items() for sign, label in ((-1, "left"), (1, "right"))}
    in_bend = region == 1
    check = {"web_nodes_off_the_web": float((np.abs(z[region == 0]) - t / 2).max()),
             "edge_nodes_off_the_edge": float((np.abs(across[edge]) - t / 2).max()),
             "bend_nodes_inside_the_inside_surface": float((r_i - radius[in_bend]).max()),
             "bend_nodes_outside_the_outside_surface": float((radius[in_bend] - r_i - t).max())}
    return {"flat": flat, "across": across, "region": region, "radius": radius,
            "angle": np.degrees(np.arctan2(axis - across, z + axis)), "depth": (radius - r_i) / t,
            "admissible": np.flatnonzero(admissible), "strips": strips,
            "stations_mm": {f"{name}_{label}": sign * xs for name, xs in stations.items()
                            for sign, label in ((-1, "left"), (1, "right"))},
            "left_out": {"under_washers": int(washer.sum()), "at_the_ends": int((ends & ~washer).sum())},
            "by_region": {name: int((region == k).sum()) for k, name in enumerate(REGIONS)}, "check": check}


def pick(np, vm, geo: dict, nodes, poor: set) -> dict | None:
    """The largest von Mises stress over some nodes, with where it sits."""
    if not len(nodes):
        return None
    i = int(nodes[np.argmax(vm[nodes])])
    out = {"von_mises_MPa": sig(float(vm[i])), "node": i + 1, "region": REGIONS[int(geo["region"][i])],
           "at_flat_mm": [round(float(v), 2) for v in geo["flat"][i]], "across_mm": round(float(geo["across"][i]), 2)}
    if out["region"] == "bend":
        out["bend_angle_deg"] = round(float(geo["angle"][i]), 1)
        out["bend_depth"] = round(float(geo["depth"][i]), 3)
    if i + 1 in poor:
        out["at_poor_element"] = True
    return out


def read_state(np, vm, geo: dict, poor: set, regions: bool) -> dict:
    """Station values and the largest value in the field for one stress state; per region as well if asked."""
    out = {"stations": {}}
    for station, nodes in geo["strips"].items():
        value = pick(np, vm, geo, nodes, poor)
        if regions:
            value = {"x_mm": geo["stations_mm"][station], "nodes": int(len(nodes)), "value": value,
                     "regions": {name: pick(np, vm, geo, nodes[geo["region"][nodes] == k], poor)
                                 for k, name in enumerate(REGIONS)}}
        out["stations"][station] = value
    out["field_peak"] = pick(np, vm, geo, geo["admissible"], poor)
    return out


def read_runs(work: Path, plan: dict, loads: dict) -> tuple[dict, dict]:
    """runs.json of the private area, and what is read from the kept result files of its runs."""
    import numpy as np

    sys.path.insert(0, str(BASE))
    import carrier_model
    import shellfe

    runs_doc = load(work / "runs.json")
    planned = set(plan["mesh"]["levels"])
    out = {"schema": "993-eng-carrier-steel-concept-bend-radius-readings/1",
           "generated_by": "parts/993-eng-carrier-0001/source/steel-concept-bend-radius-20261231/summarise.py --work",
           "what_this_is": "Largest von Mises stresses read from the stress fields of the runs, which stay outside Git. "
                           "Concept study; no fit, strength, fatigue or manufacturing claim",
           "rules": {"strip_mm_either_side": STRIP, "on_a_line_mm": ON_A_LINE,
                     "left_out": "nodes within half a washer plus two sheet thicknesses of a bolt centre and no deeper "
                                 "than one sheet thickness below the mid-plane of the web; nodes within the joint strip "
                                 "plus 10 mm of an end of the sheet; nothing at a fold",
                     "regions": "by the position before the bar is bent: edge = below the axis of the bend; web = further "
                                "inside the outline than that axis; bend = the rest; a node within on_a_line_mm of one of "
                                "the two lines counts as in the bend",
                     "bend_angle_deg": "0 where the bend leaves the web, 90 where it meets the folded edge",
                     "bend_depth": "0 on the inside surface of the bend, 1 on the outside surface"},
           "runs": {}}
    for record in runs_doc["runs"]:
        name = record["name"]
        if record.get("status") != "ok":
            out["runs"][name] = None
            continue
        p = carrier_model.parameters(pad_blend=record["pad_blend"])
        flat, fields, gap = read_fields(np, shellfe, carrier_model.bow, work / name, record, p)
        geo = geometry(np, carrier_model, flat, p, record["inside_radius"])
        worst = max(geo["check"].values())
        if worst > 0.05:
            raise SystemExit(f"{name}: the regions do not follow the drawn solid ({geo['check']})")
        poor = {node for element in record["poor_elements"] for node in element["nodes"]}
        entry = {"result_file_sha256": record["kept"]["result_file_sha256"],
                 "flat_positions_sha256": record["kept"]["flat_positions_sha256"],
                 "positions_agree_within_mm": sig(gap, 3), "parameters": {key: p[key] for key in sorted(p)},
                 "nodes": int(len(flat)), "nodes_left_out": geo["left_out"], "nodes_by_region": geo["by_region"],
                 "regions_off_the_drawn_solid_mm": {key: sig(value, 3) for key, value in geo["check"].items()},
                 "nodes_of_poor_elements": len(poor),
                 "unit": {c: read_state(np, shellfe.von_mises(fields[c]), geo, poor, True) for c in UNIT}}
        if record["level"] in planned:                      # the load cases are read at the two planned levels
            unit_load = {c: record["cases"][c]["load"]["value"] for c in UNIT}
            entry["cases"] = {}
            for case in loads["cases"]:
                entry["cases"][case["name"]] = {}
                for bound in BOUNDS:
                    combinations = []
                    for signs in sign_sets(case):
                        total = np.zeros_like(fields["FY"])
                        for c in UNIT:
                            value = case.get(COMPONENT[c], {}).get(bound, 0.0) * signs.get(c, 1)
                            if value:
                                total += (value / unit_load[c]) * fields[c]
                        combinations.append({"signs": signs, **read_state(np, shellfe.von_mises(total), geo, poor, False)})
                    entry["cases"][case["name"]][bound] = combinations
        out["runs"][name] = entry
        print(f"read {name}: {len(flat)} nodes, positions within {gap:.2g} mm, regions within {worst:.2g} mm", flush=True)
    return runs_doc, out


# --- from the committed files alone ------------------------------------------------------------

def change(before, after):
    """Relative change from one level to the next finer one, on the finer value (as in the study of 30 December)."""
    return abs(after - before) / abs(after) if after else None


def pair(a: dict | None, b: dict | None, limit: float, quoted: bool, place: bool = True) -> dict | None:
    """One value at the coarse and at the fine level: its change, and whether it counts as converged."""
    if not a or not b:
        return None
    moved = change(a["von_mises_MPa"], b["von_mises_MPa"])
    out = {"coarse_MPa": a["von_mises_MPa"], "fine_MPa": b["von_mises_MPa"], "change": sig(moved, 3),
           "converged": moved is not None and moved < limit, "region": b["region"], "region_at_the_coarse_level": a["region"]}
    for key in ("at_flat_mm", "across_mm", "bend_angle_deg", "bend_depth"):
        if place and key in b:
            out[key] = b[key]
    out["at_poor_element"] = bool(b.get("at_poor_element") or a.get("at_poor_element"))
    if b["region"] == "bend" and not quoted:
        out["quoted"] = False               # the bent strip missed its limit for this radius: no stress in a bend is quoted
    return out


def usable(entry: dict | None) -> bool:
    """A value that may be compared with something: converged, and quoted."""
    return bool(entry) and entry["converged"] and entry.get("quoted", True)


def nearest_bolt(p: dict, at: list) -> float:
    """Distance in the plane of the web from a position to the nearest bolt centre."""
    bolts = [(p["group_side"] + sx * span / 2, p["group_up"] + sy * p["bolt_rows"] / 2)
             for sy, span in ((1, p["bolt_upper"]), (-1, p["bolt_lower"])) for sx in (-1, 1)]
    return min(math.hypot(at[0] - cx, at[1] - cy) for cx, cy in bolts)


def strip_block(strip: dict, plan: dict) -> dict:
    rule = plan["criteria"]["bent_strip"]
    sizes = {name: level["bend_size_mm"] for name, level in plan["mesh"]["levels"].items()}
    fine_size = sizes[list(sizes)[-1]]
    rows, met = [], {}
    for row in strip["rows"]:
        inside, outside = row["inside"]["whole_width"], row["outside"]["whole_width"]
        rows.append({"inside_radius_mm": row["inside_radius_mm"], "bend_size_mm": row["bend_size_mm"], "level": row["level"],
                     "nodes": row["nodes"], "min_element_quality_sicn": sig(row["min_element_quality_sicn"], 3),
                     "exact_inside_over_straight_beam": sig(row["inside"]["exact_over_straight_beam"], 4),
                     "inside_mean": sig(inside["mean"], 4), "inside_min": sig(inside["min"], 4),
                     "inside_max": sig(inside["max"], 4), "inside_nodes": inside["nodes"],
                     "inside_mean_middle_half_of_width": sig(row["inside"]["middle_half_of_width"]["mean"], 4),
                     "outside_mean": sig(outside["mean"], 4),
                     "legs": [sig(v, 4) for v in row["leg_surface_over_straight_beam"]]})
        if row["bend_size_mm"] == fine_size:
            met[f"{row['inside_radius_mm']:g}"] = abs(inside["mean"] - 1) <= rule["mean_inside_stress_within"]
    radii = sorted({f"{v['inside_radius']:g}" for v in plan["variants"].values()}, key=float)
    return {"strip": strip["strip"], "stamp": strip["stamp"], "limit": rule["mean_inside_stress_within"],
            "judged_at_bend_size_mm": fine_size, "rows": rows,
            "met": {radius: bool(met.get(radius, False)) for radius in radii},
            "same_as_the_verdict_of_the_check": {r: bool(v) for r, v in met.items()} == strip["criterion"]["met"]}


def statics_rows(record: dict, p: dict) -> list:
    """Support reactions and the holding moment of the bracket from statics (plan.json, independent_checks)."""
    fy, fz, fx, mz = (record["cases"][c] for c in UNIT)
    force_y, force_z, force_x, couple = (case["load"]["value"] for case in (fy, fz, fx, mz))
    height = p["group_up"] - p["mount_height"]          # bracket above the mount points
    depth = -(p["bow"] + p["tube_offset"])              # bracket in front of the mount points
    rows = [("down load: reaction at the left mount, N", -force_y / 2, fy["mount_l"]["rf_N"][1]),
            ("down load: reaction at the right mount, N", -force_y / 2, fy["mount_r"]["rf_N"][1]),
            ("down load: moment the bracket must hold about the bar, N·mm", depth * force_y, fy["bracket_holding_moment_Nmm"][0]),
            ("fore-aft load: moment the bracket must hold about the bar, N·mm", -height * force_z, fz["bracket_holding_moment_Nmm"][0]),
            ("load along the bar: reaction at the left mount along the bar, N", -force_x, fx["mount_l"]["rf_N"][0]),
            ("couple: reaction at the left mount, N", couple / p["span"], mz["mount_l"]["rf_N"][1]),
            ("couple: reaction at the right mount, N", -couple / p["span"], mz["mount_r"]["rf_N"][1])]
    return [{"quantity": q, "statics": sig(a), "model": sig(m), "relative_gap": sig(abs(m - a) / abs(a), 3)} for q, a, m in rows]


def runs_block(plan: dict, runs_doc: dict, readings: dict) -> dict:
    crit = plan["criteria"]
    stamp = runs_doc["stamp"]
    rows, statics = [], {}
    for record in runs_doc["runs"]:
        row = {"name": record["name"], "variant": record["variant"], "level": record["level"],
               "inside_radius_mm": record["inside_radius"], "pad_blend_mm": record["pad_blend"],
               "size_mm": record["size"], "bend_size_mm": record["bend_size"], "status": record.get("status"),
               "fingerprint_follows_from_the_stamp": fingerprint(record, stamp) == record.get("fingerprint")
               and record.get("stamp") == stamp}
        if record.get("status") != "ok":
            row["error"] = record.get("error")
            rows.append(row)
            continue
        gap = abs(record["volume_flat_mesh_mm3"] / record["volume_drawn_mm3"] - 1)
        balance = max(max(case["equilibrium"]["relative_force"], case["equilibrium"]["relative_moment"])
                      for case in record["cases"].values())
        reading = readings["runs"][record["name"]]
        row.update({"nodes": record["nodes"], "elements": record["elements"], "mass_kg": sig(record["mass_kg"], 4),
                    "min_element_quality_sicn": sig(record["min_element_quality_sicn"], 3),
                    "elements_below_quality": record["elements_below_quality"],
                    "mesh_volume_gap": sig(gap, 3), "mesh_volume_within": gap <= crit["mesh_volume_within"],
                    "balance": sig(balance, 3), "balance_within": balance <= crit["equilibrium_relative_residual_at_most"],
                    "solve_s": record["solve"]["wall_s"], "rigid_nodes": record["rigid_nodes"],
                    "stress_file_is_the_recorded_one": reading["result_file_sha256"] == record["kept"]["result_file_sha256"]
                    and reading["flat_positions_sha256"] == record["kept"]["flat_positions_sha256"]})
        for line in statics_rows(record, reading["parameters"]):
            statics.setdefault(line["quantity"], []).append(line)
        rows.append(row)
    ok = [row for row in rows if row["status"] == "ok"]
    return {"total": len(rows), "ok": len(ok), "failed": [row["name"] for row in rows if row["status"] != "ok"],
            "rows": rows,
            "equilibrium": {"worst": max((row["balance"] for row in ok), default=None),
                            "limit": crit["equilibrium_relative_residual_at_most"],
                            "ok": bool(ok) and all(row["balance_within"] for row in ok)},
            "mesh_volume": {"worst": max((row["mesh_volume_gap"] for row in ok), default=None),
                            "limit": crit["mesh_volume_within"], "ok": bool(ok) and all(row["mesh_volume_within"] for row in ok)},
            "statics": [{"quantity": q, "statics": lines[0]["statics"], "runs": len(lines),
                         "largest_relative_gap": max(line["relative_gap"] for line in lines)} for q, lines in statics.items()]}


def convergence(plan: dict, records: dict, readings: dict, quoted: dict) -> dict:
    rule = plan["criteria"]["convergence"]
    levels = list(plan["mesh"]["levels"])
    limit = rule["station_stress_change_below"]
    out = {}
    for variant, v in plan["variants"].items():
        names = [run_name(variant, level) for level in levels]
        pairs = [(records.get(name), readings["runs"].get(name)) for name in names]
        entry = {"levels": levels, "complete": all(r and r.get("status") == "ok" and s for r, s in pairs), "cases": {}}
        out[variant] = entry
        if not entry["complete"]:
            continue
        (coarse, read_coarse), (fine, read_fine) = pairs[0], pairs[-1]
        can_quote = quoted[f"{v['inside_radius']:g}"]
        entry["nodes"] = [coarse["nodes"], fine["nodes"]]
        for c in UNIT:
            travel = [r["cases"][c]["compliance"] for r in (coarse, fine)]
            moved = change(*travel)
            stations = {}
            for station, at in read_fine["unit"][c]["stations"].items():
                before = read_coarse["unit"][c]["stations"][station]
                stations[station] = dict(pair(before["value"], at["value"], limit, can_quote), x_mm=at["x_mm"],
                                         regions={name: pair(before["regions"][name], at["regions"][name], limit, can_quote)
                                                  for name in REGIONS})
            peak = pair(read_coarse["unit"][c]["field_peak"], read_fine["unit"][c]["field_peak"], limit, can_quote)
            peak["from_the_nearest_bolt_centre_mm"] = round(nearest_bolt(read_fine["parameters"], peak["at_flat_mm"]), 1)
            entry["cases"][c] = {"compliance": [sig(value) for value in travel], "compliance_change": sig(moved, 3),
                                 "compliance_converged": moved < rule["compliance_change_below"], "stations": stations,
                                 "field_peak": peak}
    return out


def outlines(plan: dict) -> dict:
    """The variants of each outline, by rising inside radius."""
    out = {}
    for variant, v in sorted(plan["variants"].items(), key=lambda item: item[1]["inside_radius"]):
        out.setdefault(v["pad_blend"], []).append(variant)
    return out


def spread(values: list) -> float:
    return abs(values[0] - values[-1]) / max(values[0], values[-1])


def radius_block(plan: dict, conv: dict) -> dict:
    """Converged station and region values of one outline at its inside radii (plan.json, comparisons.radius)."""
    out = {}
    for blend, variants in outlines(plan).items():
        if len(variants) < 2 or not all(conv[v]["complete"] for v in variants):
            continue
        block = {"variants": variants, "inside_radius_mm": [plan["variants"][v]["inside_radius"] for v in variants],
                 "depends_when_the_ends_differ_by_more_than": DEPENDS, "cases": {}}
        counts = {"station": [0, 0], "region": [0, 0]}
        for c in UNIT:
            rows = {}
            for station in conv[variants[0]]["cases"][c]["stations"]:
                entries = [conv[v]["cases"][c]["stations"][station] for v in variants]

                def line(items, kind):
                    row = {"fine_MPa": [item["fine_MPa"] if item else None for item in items],
                           "compared": usable(items[0]) and usable(items[-1])}      # the plan compares the two ends
                    if row["compared"]:
                        row["difference_between_the_ends"] = sig(spread(row["fine_MPa"]), 3)
                        row["depends_on_radius"] = spread(row["fine_MPa"]) > DEPENDS
                        counts[kind][0] += 1
                        counts[kind][1] += row["depends_on_radius"]
                    return row

                rows[station] = dict(line(entries, "station"),
                                     regions={name: line([e["regions"][name] for e in entries], "region") for name in REGIONS})
            block["cases"][c] = rows
        block["station_values_compared"], block["station_values_that_depend"] = counts["station"]
        block["region_values_compared"], block["region_values_that_depend"] = counts["region"]
        out[f"{blend:g}"] = block
    return out


def outline_block(plan: dict, conv: dict) -> list:
    """Two outlines at the same inside radius (plan.json, comparisons.outline)."""
    by_radius = {}
    for variant, v in plan["variants"].items():
        by_radius.setdefault(v["inside_radius"], []).append(variant)
    out = []
    for radius, variants in by_radius.items():
        if len(variants) != 2 or not all(conv[v]["complete"] for v in variants):
            continue
        wide, narrow = sorted(variants, key=lambda v: -plan["variants"][v]["pad_blend"])
        block = {"inside_radius_mm": radius, "variants": [wide, narrow], "ratio": f"{narrow} over {wide}", "cases": {}}
        for c in UNIT:
            rows = {}
            for station in conv[wide]["cases"][c]["stations"]:
                a, b = (conv[v]["cases"][c]["stations"][station] for v in (wide, narrow))
                row = {"fine_MPa": [a["fine_MPa"], b["fine_MPa"]], "compared": usable(a) and usable(b)}
                if row["compared"]:
                    row["ratio"] = sig(b["fine_MPa"] / a["fine_MPa"], 4)
                rows[station] = row
            block["cases"][c] = rows
        out.append(block)
    return out


def shell_block(plan: dict, conv: dict, shell: dict, shell_sha256: str) -> dict:
    """This model against the shell model of the same outline on its 2 mm mesh (plan.json, comparisons)."""
    rounded = shell["rounded_outline"]
    scan = rounded["reach_scan"]
    out = {"file": SHELL_SUMMARY, "sha256": shell_sha256, "reaches_in_thicknesses": scan["reaches_in_thicknesses"],
           "agreement_between": list(AGREEMENT), "shell_mesh_mm": min(next(iter(rounded["convergence"].values()))["sizes_mm"]),
           "variants": {}}
    by_load = {c: [] for c in UNIT}
    own = {c: [] for c in UNIT}                 # the ratios with the zone as wide as the shell study itself reads it
    middle = len(scan["reaches_in_thicknesses"]) // 2
    for variant, v in plan["variants"].items():
        name = SHELL_OUTLINE[v["pad_blend"]]
        block = {"shell_variant": name, "travel": {}, "cases": {}}
        out["variants"][variant] = block
        if not conv[variant]["complete"]:
            continue
        for c in UNIT:
            state = conv[variant]["cases"][c]
            shell_travel = rounded["convergence"][name]["cases"][c]["compliance"][-1]
            block["travel"][c] = {"this_model": state["compliance"][-1], "shell_model": shell_travel,
                                  "compared": state["compliance_converged"],
                                  "ratio": sig(state["compliance"][-1] / shell_travel, 4) if state["compliance_converged"] else None}
            rows = {}
            for station, entry in state["stations"].items():
                values = scan["variants"][name]["unit"][c]["stations_MPa"][station]
                theirs = rounded["convergence"][name]["cases"][c]["stations"][station]["converged"]
                row = {"this_model_MPa": entry["fine_MPa"], "shell_model_MPa": values,
                       "compared": usable(entry) and theirs and all(values)}
                if row["compared"]:
                    ratios = [entry["fine_MPa"] / value for value in values]
                    row["ratio"] = [sig(r, 4) for r in ratios]
                    row["agreement"] = [AGREEMENT[0] <= r <= AGREEMENT[1] for r in ratios]    # judged before rounding
                    by_load[c] += ratios
                    own[c].append(ratios[middle])
                rows[station] = row
            block["cases"][c] = rows

    def count(ratios: list, at_own: list) -> dict:
        return {"ratios": len(ratios), "ratios_in_agreement": sum(AGREEMENT[0] <= r <= AGREEMENT[1] for r in ratios),
                "lowest_ratio": sig(min(ratios), 4) if ratios else None,
                "highest_ratio": sig(max(ratios), 4) if ratios else None,
                "lowest_ratio_at_the_reach_of_that_study": sig(min(at_own), 4) if at_own else None,
                "highest_ratio_at_the_reach_of_that_study": sig(max(at_own), 4) if at_own else None}

    out["reach_of_that_study_in_thicknesses"] = scan["reaches_in_thicknesses"][middle]
    out.update(count([r for ratios in by_load.values() for r in ratios], [r for ratios in own.values() for r in ratios]))
    out["by_unit_load"] = {c: count(by_load[c], own[c]) for c in UNIT}
    return out


def load_cases(plan: dict, loads: dict, criteria: dict, records: dict, readings: dict, conv: dict, quoted: dict,
               shell: dict) -> dict:
    """The load cases of the study of 30 December against the same screening limits (plan.json, reading and criteria)."""
    static = criteria["criteria"]["allowable_static_stress_mpa"]["value"]
    yield_mpa = criteria["material_placeholder"]["yield_mpa"]["value"]
    travel_limit = criteria["criteria"]["max_displacement_mm"]["value"]
    limits = {"service": static, "abuse": yield_mpa}
    levels = list(plan["mesh"]["levels"])
    limit = plan["criteria"]["convergence"]["station_stress_change_below"]
    shell_cases = shell["rounded_outline"]["load_cases"]["variants"]
    out = {"limits_MPa": limits, "displacement_limit_mm": travel_limit, "variants": {}}
    for variant, v in plan["variants"].items():
        if not conv[variant]["complete"]:
            out["variants"][variant] = None
            continue
        run = records[run_name(variant, levels[-1])]
        coarse, fine = (readings["runs"][run_name(variant, level)]["cases"] for level in (levels[0], levels[-1]))
        can_quote = quoted[f"{v['inside_radius']:g}"]
        unit = {c: run["cases"][c]["load"]["value"] for c in UNIT}
        theirs = (shell_cases.get(SHELL_OUTLINE[v["pad_blend"]]) or {}).get("cases", {})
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
                    travel_mm = max(travel_mm, math.sqrt(sum(x * x for x in u)))
                travel_ok = all(conv[variant]["cases"][c]["compliance_converged"] for c in active)
                entry = {"loads": {COMPONENT[c]: value[c] for c in active}, "bracket_travel_mm": sig(travel_mm, 4),
                         "travel_converged": travel_ok}
                if tier == "service":
                    entry["travel_verdict"] = ("not compared" if not travel_ok else
                                               "below" if travel_mm <= travel_limit else "above")
                before, after = coarse[case["name"]][bound], fine[case["name"]][bound]
                if [c["signs"] for c in before] != [c["signs"] for c in after]:
                    raise SystemExit(f"{variant} {case['name']}: the two levels were not read with the same combinations")
                stations = {}
                for station in after[0]["stations"]:
                    k = max(range(len(after)), key=lambda i: after[i]["stations"][station]["von_mises_MPa"])
                    stations[station] = dict(pair(before[k]["stations"][station], after[k]["stations"][station], limit, can_quote,
                                                  place=False), signs=after[k]["signs"])
                k = max(range(len(after)), key=lambda i: after[i]["field_peak"]["von_mises_MPa"])
                entry["sign_combinations"] = len(after)
                entry["stations"] = stations
                entry["field_peak"] = pair(before[k]["field_peak"], after[k]["field_peak"], limit, can_quote, place=False)
                good = {s: e["fine_MPa"] for s, e in stations.items() if usable(e)}
                entry["stations_not_converged"] = sorted(s for s, e in stations.items() if not e["converged"])
                if good:
                    top = max(good, key=good.get)
                    entry["largest_converged"] = {"station": top, "von_mises_MPa": good[top], "region": stations[top]["region"]}
                any_station = max(stations, key=lambda s: stations[s]["fine_MPa"])
                if not good or stations[any_station]["fine_MPa"] > good[max(good, key=good.get)]:
                    entry["larger_value_not_compared"] = {"station": any_station, "von_mises_MPa": stations[any_station]["fine_MPa"],
                                                          "change": stations[any_station]["change"]}
                if tier in limits:
                    entry["limit_MPa"] = limits[tier]
                    entry["verdict"] = ("not compared" if not good else
                                        "below" if good[max(good, key=good.get)] <= limits[tier] else "above")
                other = (theirs.get(case["name"]) or {}).get(bound) or {}
                entry["shell_model_for_information"] = {
                    "von_mises_MPa": (other.get("largest_converged") or {}).get("von_mises_MPa"), "verdict": other.get("verdict")}
                row[bound] = entry
            rows[case["name"]] = row
        out["variants"][variant] = {"cases": rows}
    return out


def extra_block(plan: dict, records: dict, readings: dict) -> dict:
    """One variant once more, finer in the bends: the change of every station and region value (plan.json, mesh)."""
    extra = plan["mesh"]["extra_level"]
    variant, levels = extra["variant"], list(plan["mesh"]["levels"])
    fine_name, name = run_name(variant, levels[-1]), run_name(variant, extra["name"])
    out = {"variant": variant, "run": name, "bend_size_mm": extra["bend_size_mm"],
           "ran": bool((records.get(name) or {}).get("status") == "ok" and readings["runs"].get(name)),
           "use": "reported; it does not change which values count as converged"}
    if not out["ran"] or not readings["runs"].get(fine_name):
        out["ran"] = False
        return out
    fine, finest = readings["runs"][fine_name], readings["runs"][name]
    out["nodes"] = [records[fine_name]["nodes"], records[name]["nodes"]]
    out["cases"] = {}
    largest = {"station": 0.0, "region": 0.0}
    for c in UNIT:
        travel = [records[n]["cases"][c]["compliance"] for n in (fine_name, name)]

        def step(a, b, kind):
            if not a or not b:
                return None
            moved = change(a["von_mises_MPa"], b["von_mises_MPa"])
            largest[kind] = max(largest[kind], moved)
            return {"fine_MPa": a["von_mises_MPa"], "finest_MPa": b["von_mises_MPa"], "change": sig(moved, 3),
                    "region": b["region"], "at_poor_element": bool(a.get("at_poor_element") or b.get("at_poor_element"))}

        stations = {}
        for station, at in finest["unit"][c]["stations"].items():
            before = fine["unit"][c]["stations"][station]
            stations[station] = dict(step(before["value"], at["value"], "station"),
                                     regions={r: step(before["regions"][r], at["regions"][r], "region") for r in REGIONS})
        out["cases"][c] = {"compliance": [sig(value) for value in travel], "compliance_change": sig(change(*travel), 3),
                           "stations": stations,
                           "field_peak": step(fine["unit"][c]["field_peak"], finest["unit"][c]["field_peak"], "region")}
    out["largest_change_of_a_station_value"] = sig(largest["station"], 3)
    out["largest_change_of_a_region_or_field_value"] = sig(largest["region"], 3)
    return out


def build(plan: dict, runs_doc: dict, readings: dict, strip: dict, loads: dict, criteria: dict, shell: dict,
          hashes: dict) -> dict:
    records = {record["name"]: record for record in runs_doc["runs"]}
    stamp = runs_doc["stamp"]
    strips = strip_block(strip, plan)
    quoted = strips["met"]
    conv = convergence(plan, records, readings, quoted)
    p = next((run["parameters"] for run in readings["runs"].values() if run), None)
    left_out = p and {"bracket_rigid_within_mm": p["washer"] / 2, "under_washers_within_mm": p["washer"] / 2 + 2 * p["t"],
                      "under_washers_no_deeper_than_mm": p["t"], "at_the_ends_mm": p["joint_strip"] + 10.0,
                      "arms_rigid_over_the_last_mm": p["joint_strip"]}
    return {
        "schema": "993-eng-carrier-steel-concept-bend-radius-summary/1",
        "generated_by": "parts/993-eng-carrier-0001/source/steel-concept-bend-radius-20261231/summarise.py",
        "part_id": plan["part_id"], "part_number": plan["part_number"], "safety_class": plan["safety_class"],
        "catalogue_status": plan["catalogue_status"],
        "what_this_is": "Concept study on assumed and photo-estimated interfaces, with an assumed inside radius of the "
                        "bends. No fit, strength, fatigue or manufacturing claim",
        "physical_validation": False, "strength_pass": None, "manufacturing_authorized": False,
        "plan_sha256": stamp["plan_sha256"], "plan_is_the_file_as_it_is": stamp["plan_sha256"] == hashes["plan.json"],
        "solver": stamp["solver"], "mesher": stamp["mesher"], "sources_sha256": stamp["sources_sha256"],
        "sources_are_the_files_as_they_are": {name: digest == hashes.get(name)
                                              for name, digest in stamp["sources_sha256"].items()},
        "inside_radius_tag": plan["inside_radius_tag"],
        "sheet": next((record["sheet"] for record in runs_doc["runs"] if record.get("status") == "ok"), None),
        "left_out": left_out,
        "middle_line": p and {"at_the_pad_mm": p["group_up"], "pad_half_length_mm": p["pad_half_length"],
                              "sheet_half_length_mm": p["x_end"]},
        "runs": runs_block(plan, runs_doc, readings), "bent_strip": strips,
        "bend_stress_quoted_for_radius_mm": quoted, "convergence": conv,
        "radius": radius_block(plan, conv), "outline": outline_block(plan, conv),
        "shell_model": shell_block(plan, conv, shell, hashes["shell_summary"]),
        "load_cases": load_cases(plan, loads, criteria, records, readings, conv, quoted, shell),
        "extra_level": extra_block(plan, records, readings),
    }


def current_hashes() -> dict:
    out = {"plan.json": sha256(HERE / "plan.json"), "bend_model.py": sha256(HERE / "bend_model.py"),
           "shell_summary": sha256(ROOT / SHELL_SUMMARY)}
    out.update({name: sha256(BASE / name) for name in ("shellfe.py", "carrier_model.py", "solid_check.py")})
    return out


def from_committed() -> tuple[dict, str]:
    """Summary and page rebuilt from the committed files alone: no solver, no stress field, no extra package."""
    plan, loads = load(HERE / "plan.json"), load(BASE / "loads-v2.json")
    summary = build(plan, load(RESULTS / "runs.json"), load(RESULTS / "readings.json"), load(RESULTS / "strip-check.json"),
                    loads, load(ROOT / CRITERIA), load(ROOT / SHELL_SUMMARY), current_hashes())
    return summary, page(summary, plan, loads)


MARKS = ("<!-- in-short:begin -->", "<!-- in-short:end -->")


def short_list(text: str) -> list[str]:
    """The list the page starts with: the items of its section "In short"."""
    lines = text.split("\n")
    start = lines.index("## In short") + 1
    end = next(i for i in range(start, len(lines)) if lines[i].startswith("## "))
    return [line for line in lines[start:end] if line.startswith("- ")]


def readme_with(readme: str, text: str) -> str:
    """README.md with that list between its two marks, so that the README quotes no number of its own."""
    head, rest = readme.split(MARKS[0], 1)
    tail = rest.split(MARKS[1], 1)[1]
    return head + MARKS[0] + "\n\n" + "\n".join(short_list(text)) + "\n\n" + MARKS[1] + tail


# --- the page ---------------------------------------------------------------------------------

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


def pct(x, digits: int = 1) -> str:
    return "—" if x is None else f"{100 * x:.{digits}f} %"


def table(head: list[str], rows: list[list[str]]) -> list[str]:
    return ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)] + ["| " + " | ".join(r) + " |" for r in rows] + [""]


def label(plan: dict, variant: str) -> str:
    return f"{variant[0]}, {plan['variants'][variant]['inside_radius']:g} mm"


def station_text(station: str) -> str:
    return station.replace("_", " ")


def marks(entry: dict | None) -> str:
    if not entry:
        return ""
    return ((" " + NOT_CONVERGED) if not usable(entry) else "") + ((" " + POOR) if entry.get("at_poor_element") else "")


def value_cell(entry: dict | None, key: str = "fine_MPa") -> str:
    return "—" if not entry else num(entry[key]) + marks(entry)


def where(entry: dict | None, t: float, depth: float, line: dict | None = None) -> str:
    """Where a value sits, in words, from its position before the bar is bent."""
    if not entry:
        return "—"
    x, y, z = entry["at_flat_mm"]
    middle = 0.0            # the line half-way between the two outlines, the rounding of its corner left aside
    if line:
        pad, end = line["pad_half_length_mm"], line["sheet_half_length_mm"]
        middle = line["at_the_pad_mm"] * min(1.0, max(0.0, (end - abs(x)) / (end - pad)))
    side = "upper" if y > middle else "lower"
    if entry["region"] == "bend":
        through = entry["bend_depth"]
        face = "inside surface" if through <= 0.05 else "outside surface" if through >= 0.95 else f"{100 * through:.0f} % through the sheet"
        return f"{side} bend, {face}, {entry['bend_angle_deg']:.0f}° from the web"
    if entry["region"] == "edge":
        across = entry["across_mm"]
        face = "inner face" if across >= t / 2 - 0.05 else "outer face" if across <= -t / 2 + 0.05 else "inside the sheet"
        down = "at its free edge" if z <= -depth + 0.05 else f"{-z:.0f} mm below the middle of the web"
        return f"{side} folded edge, {face}, {down}"
    face = "inner face" if z <= -t / 2 + 0.05 else "outer face" if z >= t / 2 - 0.05 else "inside the sheet"
    return f"web, {face}, {abs(entry['across_mm']):.0f} mm inside the {side} outline"


def page(summary: dict, plan: dict, loads: dict) -> str:
    conv, runs, strips = summary["convergence"], summary["runs"], summary["bent_strip"]
    if not all(strips["met"].values()):
        # The tables below would still print the values in the bends of that radius. The plan says they are not quoted.
        raise SystemExit("the bent strip missed its limit for a radius: this page is not written for that case")
    variants = [v for v in plan["variants"] if conv[v]["complete"]]
    sheet_t, edge_depth = summary["sheet"]["t_mm"], summary["sheet"]["edge_depth_mm"]
    shown = plan["mesh"]["extra_level"]["variant"] if plan["mesh"]["extra_level"]["variant"] in variants else variants[0]
    rule = plan["criteria"]["convergence"]
    out = ["# Results of the bend-radius study of the steel concept — 31 December 2026", "",
           "> [!CAUTION]",
           "> Concept study only. No specimen of 993 115 021 53 has been measured, the interfaces are",
           "> assumptions and photo estimates, the inside radius of the bends is an assumption, and the",
           "> joints are idealised. Nothing below supports fit, strength, fatigue life or manufacture.",
           "> \"Below\" and \"above\" refer to declared screening limits, not to design allowables.", "",
           "This page is written by [summarise.py](summarise.py) from [results/runs.json](results/runs.json),",
           "[results/readings.json](results/readings.json) and [results/strip-check.json](results/strip-check.json).",
           f"The plan was frozen first: [plan.json](plan.json), SHA-256 `{summary['plan_sha256']}`.",
           "The stresses were read after the runs, by that script and by the rules of the plan.", "",
           "Stresses are von Mises stresses in MPa. Positions are those before the bar is bent. \"Inner\" is the side",
           "inside the channel the sheet forms: the face of the web the edges fold towards, the faces of the two",
           "folded edges that look at each other, and the inside surface of a bend.", "",
           f"- {NOT_CONVERGED} the value changed by {pct(rule['station_stress_change_below'], 0)} or more from the coarse to the fine level: "
           "reported, not compared with anything.",
           f"- {POOR} the value was read at a node of an element of poor quality (below 0.1).", ""]

    in_short = len(out)         # the section "In short" is written last and put here

    # What ran
    out += ["## What ran", "",
            f"- {runs['total']} runs with {summary['solver']} on meshes from {summary['mesher']}; {len(runs['failed'])} failed"
            + (f" ({', '.join(runs['failed'])})." if runs["failed"] else "."),
            f"- Largest relative residual of forces and moments: {num(runs['equilibrium']['worst'])} "
            f"(limit {num(runs['equilibrium']['limit'])}): {'met' if runs['equilibrium']['ok'] else 'not met'}.",
            f"- Volume of the mesh before the bar is bent against the drawn solid: within {pct(runs['mesh_volume']['worst'], 3)} "
            f"(limit {pct(runs['mesh_volume']['limit'])}): {'met' if runs['mesh_volume']['ok'] else 'not met'}.", ""]
    rows = []
    for row in runs["rows"]:
        if row["status"] != "ok":
            rows.append([row["name"].replace("__", ", "), "failed"] + ["—"] * 7)
            continue
        rows.append([f"{label(plan, row['variant'])}, {row['level']}", f"{row['size_mm']:g} / {row['bend_size_mm']:g}",
                     f"{row['nodes']:,}", f"{row['elements']:,}", num(row["min_element_quality_sicn"], 2),
                     str(row["elements_below_quality"]), pct(row["mesh_volume_gap"], 3), num(row["balance"], 2),
                     f"{row['solve_s']:.0f}"])
    out += table(["Run (outline, inside radius, level)", "Size / size in the bends, mm", "Nodes", "Elements",
                  "Worst element quality", "Elements below 0.1", "Mesh volume against the drawn solid", "Balance of forces",
                  "Solver time, s"], rows)

    # Checks
    out += ["## Independent checks", "", "Reactions and the moment the bracket must hold, from statics, against every run:", ""]
    out += table(["Quantity", "Statics", "Runs", "Largest relative gap"],
                 [[row["quantity"], num(row["statics"], 6), str(row["runs"]), num(row["largest_relative_gap"], 2)]
                  for row in runs["statics"]])
    spec = strips["strip"]
    out += [f"Bent strip against the exact solution for a curved bar in pure bending: {spec['width_mm']:g} mm wide, "
            f"{spec['thickness_mm']:g} mm thick, two legs of {spec['leg_mm']:g} mm joined by a quarter turn, Poisson's ratio {spec['nu']:g}.",
            "Mean von Mises stress on the inside surface between 30 and 60 degrees of the bend, over the exact value there:", ""]
    out += table(["Inside radius, mm", "Size in the bend, mm", "Nodes", "Exact inside stress over a straight beam",
                  "Mean over exact (lowest to highest node)", "Outside surface, mean over exact", "Legs over a straight beam"],
                 [[f"{row['inside_radius_mm']:g}", f"{row['bend_size_mm']:g}", f"{row['nodes']:,}",
                   num(row["exact_inside_over_straight_beam"]),
                   f"{row['inside_mean']:.3f} ({row['inside_min']:.3f} to {row['inside_max']:.3f})",
                   f"{row['outside_mean']:.3f}", f"{row['legs'][0]:.3f} to {row['legs'][1]:.3f}"] for row in strips["rows"]])
    judged = [row for row in strips["rows"] if row["bend_size_mm"] == strips["judged_at_bend_size_mm"]]
    low, top = [1 - row["inside_mean"] for row in judged], [row["inside_max"] - 1 for row in judged]
    out += [f"The limit of the plan is {pct(strips['limit'], 0)} on that mean at {strips['judged_at_bend_size_mm']:g} mm in the bend. "
            + " ".join(f"Radius {radius} mm: {'met' if ok else 'not met, so no stress in a bend is quoted for it'}."
                       for radius, ok in strips["met"].items()),
            f"At that size the mean on the inside surface of the strip comes out {pct(min(low))} to {pct(max(low))} below the exact value, "
            f"and its highest node {pct(min(top))} to {pct(max(top))} above it.", ""]

    # Convergence
    out += ["## Convergence from the coarse to the fine level", "",
            f"Travel of the bracket per unit load (limit on the change {pct(rule['compliance_change_below'], 0)}):", ""]
    out += table(["Run"] + [UNIT_TEXT[c] for c in UNIT],
                 [[label(plan, v)] + [f"{num(conv[v]['cases'][c]['compliance'][-1], 4)} ({pct(conv[v]['cases'][c]['compliance_change'], 2)})"
                                      + ("" if conv[v]["cases"][c]["compliance_converged"] else " " + NOT_CONVERGED) for c in UNIT]
                  for v in variants])
    out += ["Travel in mm per N, or in rad per N·mm for the couple, at the fine level, with its change from the coarse level.", ""]
    stations_total = stations_ok = regions_total = regions_ok = 0
    missed = []
    for v in variants:
        for c in UNIT:
            for station, entry in conv[v]["cases"][c]["stations"].items():
                stations_total += 1
                stations_ok += entry["converged"]
                if not entry["converged"]:
                    missed.append(f"{label(plan, v)}, {UNIT_TEXT[c]}, {station_text(station)} ({pct(entry['change'])})")
                for name in REGIONS:
                    part = entry["regions"][name]
                    if part:
                        regions_total += 1
                        regions_ok += part["converged"]
    out += [f"- Station values: {stations_ok} of {stations_total} changed by less than {pct(rule['station_stress_change_below'], 0)}."
            + (f" Not converged: {'; '.join(missed)}." if missed else ""),
            f"- Values per region of a strip: {regions_ok} of {regions_total} changed by less than "
            f"{pct(rule['station_stress_change_below'], 0)}; the others carry {NOT_CONVERGED} in the tables below.", ""]

    # Unit cases
    radius = summary["radius"]
    outline = summary["outline"]
    out += ["## Stress per unit load at the stations", "",
            f"Largest von Mises stress in a strip of {STRIP:g} mm either side of each station, at the fine level, with nothing left out",
            f"at the folds. Left out, as in the study of 30 December: nodes within {summary['left_out']['under_washers_within_mm']:g} mm of a bolt "
            f"centre and no deeper than {summary['left_out']['under_washers_no_deeper_than_mm']:g} mm below the middle of the web, and the last "
            f"{summary['left_out']['at_the_ends_mm']:g} mm of the sheet at each end.", ""]
    for c in UNIT:
        out += [f"### {UNIT_TEXT[c][0].upper() + UNIT_TEXT[c][1:]}", ""]
        head = ["Station"] + [label(plan, v) for v in variants]
        blocks = [b for b in radius.values()]
        if blocks:
            head.append("Between the smallest and the largest radius")
        if outline:
            head.append(f"{outline[0]['variants'][1][0]} over {outline[0]['variants'][0][0]}")
        head.append(f"Where ({label(plan, shown)})")
        rows = []
        for station in conv[variants[0]]["cases"][c]["stations"]:
            row = [station_text(station)] + [value_cell(conv[v]["cases"][c]["stations"][station]) for v in variants]
            if blocks:
                line = blocks[0]["cases"][c][station]
                row.append("not compared" if not line["compared"] else
                           pct(line["difference_between_the_ends"]) + (" depends" if line["depends_on_radius"] else ""))
            if outline:
                line = outline[0]["cases"][c][station]
                row.append(num(line.get("ratio")) if line["compared"] else "not compared")
            row.append(where(conv[shown]["cases"][c]["stations"][station], sheet_t, edge_depth, summary["middle_line"]))
            rows.append(row)
        out += table(head, rows)
        out += ["Largest value in each part of the strip: flat web / bend / folded edge.", ""]
        out += table(["Station"] + [label(plan, v) for v in variants],
                     [[station_text(station)] + [" / ".join(value_cell(conv[v]["cases"][c]["stations"][station]["regions"][name])
                                                           for name in REGIONS) for v in variants]
                      for station in conv[variants[0]]["cases"][c]["stations"]])

    # Radius
    out += ["## How far the values move with the inside radius", ""]
    for blend, block in radius.items():
        radii = " / ".join(f"{r:g}" for r in block["inside_radius_mm"])
        out += [f"Outline rounded over {blend} mm, inside radii {radii} mm. A converged value is said to depend on the radius when "
                f"its values at the smallest and the largest radius differ by more than {pct(DEPENDS, 0)} of the larger one.", "",
                f"- Station values: {block['station_values_that_depend']} of {block['station_values_compared']} compared depend on the radius.",
                f"- Values per region: {block['region_values_that_depend']} of {block['region_values_compared']} compared depend on the radius.", ""]
        rows = []
        for c in UNIT:
            for station, line in block["cases"][c].items():
                for name in REGIONS:
                    part = line["regions"][name]
                    if part["compared"] and part["depends_on_radius"]:
                        rows.append([UNIT_TEXT[c], station_text(station), REGION_TEXT[name]]
                                    + [num(value) for value in part["fine_MPa"]] + [pct(part["difference_between_the_ends"])])
        if rows:
            out += ["Values per region that depend on the radius:", ""]
            out += table(["Unit load", "Station", "Part of the strip"] + [f"{r:g} mm" for r in block["inside_radius_mm"]]
                         + ["Difference"], rows)

    # Shell model
    shell = summary["shell_model"]
    reaches = shell["reaches_in_thicknesses"]
    middle = len(reaches) // 2
    out += ["## Against the shell model of 30 December", "",
            f"Station value of this model over the station value of the shell model of the same outline on its {shell['shell_mesh_mm']:g} mm mesh.",
            f"The shell model reads no stress within a zone around each fold line; its value is taken with that zone at "
            f"{' / '.join(f'{r:g}' for r in reaches)} sheet thicknesses. Each cell gives the ratio at {reaches[middle]:g} thicknesses and, "
            f"in brackets, the ratios at {reaches[0]:g} and {reaches[-1]:g}.",
            f"A ratio between {AGREEMENT[0]:g} and {AGREEMENT[1]:g} is called agreement; no limit is set on it.", "",
            f"- {shell['ratios_in_agreement']} of {shell['ratios']} ratios are in agreement. All {shell['ratios']} run from "
            f"{num(shell['lowest_ratio'])} to {num(shell['highest_ratio'])}; with the zone at {reaches[middle]:g} thicknesses, as the "
            f"shell study reads it, from {num(shell['lowest_ratio_at_the_reach_of_that_study'])} to "
            f"{num(shell['highest_ratio_at_the_reach_of_that_study'])}.",
            *[f"- {UNIT_TEXT[c][0].upper() + UNIT_TEXT[c][1:]}: {part['ratios_in_agreement']} of {part['ratios']} in agreement; "
              f"all {part['ratios']} run from {num(part['lowest_ratio'])} to {num(part['highest_ratio'])}, and from "
              f"{num(part['lowest_ratio_at_the_reach_of_that_study'])} to {num(part['highest_ratio_at_the_reach_of_that_study'])} "
              f"at {reaches[middle]:g} thicknesses." for c, part in shell["by_unit_load"].items()],
            f"- Shell values: [{shell['file'].split('/')[-3]}/results/summary.json](../{shell['file'].split('/')[-3]}/results/summary.json), "
            f"SHA-256 `{shell['sha256']}`.", ""]
    for c in UNIT:
        rows = []
        for station in conv[variants[0]]["cases"][c]["stations"]:
            row = [station_text(station)]
            for v in variants:
                line = shell["variants"][v]["cases"][c][station]
                row.append("not compared" if not line["compared"] else
                           f"{line['ratio'][middle]:.2f} ({line['ratio'][0]:.2f}, {line['ratio'][-1]:.2f})")
            rows.append(row)
        out += [f"{UNIT_TEXT[c][0].upper() + UNIT_TEXT[c][1:]}:", ""]
        out += table(["Station"] + [label(plan, v) for v in variants], rows)
    out += ["Travel of the bracket per unit load over that of the shell model (reported, no limit: a bend takes material away from the corner):", ""]
    out += table(["Run"] + [UNIT_TEXT[c] for c in UNIT],
                 [[label(plan, v)] + [num(shell["variants"][v]["travel"][c]["ratio"], 4) if shell["variants"][v]["travel"][c]["compared"]
                                      else "not compared" for c in UNIT] for v in variants])

    # Load cases
    cases = summary["load_cases"]
    limits = cases["limits_MPa"]
    out += ["## Load cases against the screening limits", "",
            "The load cases of the study of 30 December ([loads-v2.json](../steel-concept-20261230/loads-v2.json)), combined from the",
            "stress fields of the unit loads at every node. For each case: the largest station value that changed by less than "
            f"{pct(rule['station_stress_change_below'], 0)} from the coarse to the fine level,",
            f"against {limits['service']:g} MPa for a service case and {limits['abuse']:g} MPa for an abuse case "
            "(declared screening limits; a pass is a screening result only).",
            "The last two columns give the same reading of the shell model of the same outline, with its zone at 2.5 thicknesses: "
            "for information, not a comparison the plan names.", ""]
    for v in variants:
        rows = []
        for case in loads["cases"]:
            row = cases["variants"][v]["cases"][case["name"]]
            line = [case["name"].replace("_", " "), row["tier"], num(limits.get(row["tier"]))]
            for bound in BOUNDS:
                entry = row[bound]
                top = entry.get("largest_converged")
                line += [num(top["von_mises_MPa"]) + marks(entry["stations"][top["station"]]) if top else "—",
                         f"{station_text(top['station'])}, {REGION_TEXT[top['region']]}" if top else "—", entry.get("verdict", "—")]
            line += [num(row[bound]["shell_model_for_information"]["von_mises_MPa"]) for bound in BOUNDS]
            rows.append(line)
        out += [f"### {label(plan, v)}", ""]
        out += table(["Case", "Tier", "Limit, MPa", "Nominal load, MPa", "At", "Against the limit", "Highest load, MPa", "At",
                      "Against the limit", "Shell model, nominal", "Shell model, highest"], rows)
    differ, above, close, compared = [], [], [], 0
    for case in loads["cases"]:
        for bound in BOUNDS:
            verdicts = {v: cases["variants"][v]["cases"][case["name"]][bound].get("verdict") for v in variants}
            compared += sum(verdict in ("below", "above") for verdict in verdicts.values())
            for v, verdict in verdicts.items():
                if verdict == "above":
                    above.append(f"{case['name'].replace('_', ' ')}, {BOUND_TEXT[bound]} load, {label(plan, v)}")
                if verdict in ("below", "above"):
                    value = cases["variants"][v]["cases"][case["name"]][bound]["largest_converged"]["von_mises_MPa"]
                    if abs(value / limits[case["tier"]] - 1) < rule["station_stress_change_below"]:
                        close.append(f"{case['name'].replace('_', ' ')}, {BOUND_TEXT[bound]} load, {label(plan, v)} "
                                     f"({num(value)} against {limits[case['tier']]:g})")
            if len(set(verdicts.values())) > 1:
                differ.append(f"{case['name'].replace('_', ' ')}, {BOUND_TEXT[bound]} load ("
                              + ", ".join(f"{label(plan, v)}: {verdict}" for v, verdict in verdicts.items()) + ")")
    other = []
    for v in variants:
        for case in loads["cases"]:
            for bound in BOUNDS:
                entry = cases["variants"][v]["cases"][case["name"]][bound]
                theirs = entry["shell_model_for_information"]["verdict"]
                if entry.get("verdict") in ("below", "above") and theirs in ("below", "above") and theirs != entry["verdict"]:
                    other.append(f"{case['name'].replace('_', ' ')}, {BOUND_TEXT[bound]} load, {label(plan, v)} "
                                 f"({entry['verdict']} here, {theirs} in the shell model)")
    larger = []
    for v in variants:
        for case in loads["cases"]:
            for bound in BOUNDS:
                more = cases["variants"][v]["cases"][case["name"]][bound].get("larger_value_not_compared")
                if more:
                    larger.append(f"{case['name'].replace('_', ' ')}, {BOUND_TEXT[bound]} load, {label(plan, v)} "
                                  f"({num(more['von_mises_MPa'])} MPa at {station_text(more['station'])}, changed by {pct(more['change'])})")
    out += [f"- {compared} comparisons with a limit; {len(above)} are above it" + (": " + "; ".join(above) + "." if above else "."),
            f"- Comparisons within {pct(rule['station_stress_change_below'], 0)} of their limit, the change allowed between the "
            f"two mesh levels ({len(close)}): " + ("; ".join(close) + "." if close else "none."),
            "- Comparisons whose outcome differs between the runs: " + ("; ".join(differ) + "." if differ else "none."),
            "- Comparisons whose outcome differs from the shell model of the same outline: " + ("; ".join(other) + "." if other else "none."),
            "- Cases in which a station value larger than the one in the table is not compared, because it changed by "
            f"{pct(rule['station_stress_change_below'], 0)} or more between the levels: " + ("; ".join(larger) + "." if larger else "none."), ""]
    out += [f"Travel of the bracket in mm at the nominal / the highest load (limit {cases['displacement_limit_mm']:g} mm for a service case):", ""]
    rows = []
    for case in loads["cases"]:
        line = [case["name"].replace("_", " "), case["tier"]]
        for v in variants:
            row = cases["variants"][v]["cases"][case["name"]]
            text = " / ".join(num(row[bound]["bracket_travel_mm"]) for bound in BOUNDS)
            verdicts = [row[bound].get("travel_verdict") for bound in BOUNDS]
            line.append(text + (f" ({' / '.join(verdicts)})" if verdicts[0] else ""))
        rows.append(line)
    out += table(["Case", "Tier"] + [label(plan, v) for v in variants], rows)

    # Extra level
    extra = summary["extra_level"]
    out += [f"## Once more, finer in the bends ({label(plan, extra['variant'])})", ""]
    if not extra["ran"]:
        out += ["The extra level did not run: reported as not run.", ""]
    else:
        out += [f"The same variant with {extra['bend_size_mm']:g} mm in the bends ({extra['nodes'][1]:,} nodes against {extra['nodes'][0]:,}). "
                "Reported; it does not change which values count as converged.", "",
                f"- Largest change of a station value from the fine level: {pct(extra['largest_change_of_a_station_value'])}.",
                f"- Largest change of a value per region or of the largest value in the field: "
                f"{pct(extra['largest_change_of_a_region_or_field_value'])}.", ""]
        rows = []
        for station in next(iter(extra["cases"].values()))["stations"]:
            row = [station_text(station)]
            for c in UNIT:
                entry = extra["cases"][c]["stations"][station]
                row.append(f"{num(entry['finest_MPa'])} ({pct(entry['change'])})" + (" " + POOR if entry["at_poor_element"] else ""))
            rows.append(row)
        out += ["Station value at the extra level, with its change from the fine level:", ""]
        out += table(["Station"] + [UNIT_TEXT[c] for c in UNIT], rows)

    # Field
    out += ["## Largest stress in the field", "",
            "The largest von Mises stress per unit load at any node that is not left out, at the fine level, with its change from "
            "the coarse level. Reported, not compared with a limit.",
            f"The last two columns place it against the bracket, which is rigid within {summary['left_out']['bracket_rigid_within_mm']:g} mm "
            f"of each bolt centre: nodes within {summary['left_out']['under_washers_within_mm']:g} mm of a bolt centre are left out, "
            f"but only down to {summary['left_out']['under_washers_no_deeper_than_mm']:g} mm below the middle of the web.", ""]
    rows = []
    for v in variants:
        for c in UNIT:
            entry = conv[v]["cases"][c]["field_peak"]
            rows.append([label(plan, v), UNIT_TEXT[c], value_cell(entry), pct(entry["change"]),
                         where(entry, sheet_t, edge_depth, summary["middle_line"])
                         + f", {abs(entry['at_flat_mm'][0]):.0f} mm from the middle of the bar",
                         num(entry["from_the_nearest_bolt_centre_mm"]), f"{-entry['at_flat_mm'][2]:.1f}"])
    out += table(["Run", "Unit load", "MPa", "Change from the coarse level", "Where", "From the nearest bolt centre, mm",
                  "Below the middle of the web, mm"], rows)

    out += ["## What this does not show", "", plan["limits"], ""]

    # In short: counts and ranges of what is above, nothing else
    sits = {c: {name: 0 for name in REGIONS} for c in UNIT}
    marked = 0
    for v in variants:
        for c in UNIT:
            state = conv[v]["cases"][c]
            marked += state["field_peak"]["at_poor_element"]
            for entry in state["stations"].values():
                sits[c][entry["region"]] += 1
                marked += entry["at_poor_element"] + sum(part["at_poor_element"] for part in entry["regions"].values() if part)
        for row in cases["variants"][v]["cases"].values():
            marked += sum(entry["at_poor_element"] for bound in BOUNDS for entry in row[bound]["stations"].values())
    peaks = [conv[v]["cases"][c]["field_peak"] for v in variants for c in UNIT]
    near = [peak["from_the_nearest_bolt_centre_mm"] for peak in peaks if peak["region"] == "bend"]
    met = runs["equilibrium"]["ok"] and runs["mesh_volume"]["ok"] and all(strips["met"].values())
    deep = [-conv[v]["cases"]["MZ"]["field_peak"]["at_flat_mm"][2] for v in variants]
    beside = [conv[v]["cases"]["MZ"]["field_peak"]["from_the_nearest_bolt_centre_mm"] for v in variants]
    beyond = []
    for v in variants:
        state = conv[v]["cases"]["FZ"]
        if state["field_peak"]["region"] == "bend":
            highest = max(entry["fine_MPa"] for entry in state["stations"].values())
            beyond.append(f"{label(plan, v)}: {num(state['field_peak']['fine_MPa'] / highest)} times the largest station value"
                          + marks(state["field_peak"]))
    short = ["## In short", "",
             f"- {runs['ok']} of {runs['total']} planned runs ran. The frozen limits on the balance of forces, on the volume of the mesh "
             f"and on the bent strip are {'all met' if met else 'not all met: see the next two sections'}: the balance closes within "
             f"{num(runs['equilibrium']['worst'])}, the volume of every mesh is within {pct(runs['mesh_volume']['worst'], 3)} of the drawn "
             f"solid, and the mean stress on the inside surface of the bent strip is {pct(min(low))} to {pct(max(low))} below the "
             "exact value.",
             f"- {stations_ok} of {stations_total} station values per unit load changed by less than "
             f"{pct(rule['station_stress_change_below'], 0)} from the coarse to the fine level"
             + (f" (not {'; '.join(missed)})" if missed else "")
             + (f"; at the extra level no station value of {label(plan, extra['variant'])} moved by more than "
                f"{pct(extra['largest_change_of_a_station_value'])}." if extra["ran"] else "."),
             f"- Where the station value sits, over the {len(variants)} runs at the fine level: "
             + "; ".join(f"{UNIT_TEXT[c]}: {sits[c]['bend']} in a bend, {sits[c]['edge']} in a folded edge, {sits[c]['web']} in the flat web"
                         for c in UNIT) + ".",
             "- Station value over that of the shell model of 30 December, same outline, with the zone that model leaves out "
             f"around a fold at {reaches[0]:g} to {reaches[-1]:g} sheet thicknesses (in brackets: at {reaches[middle]:g}, as that "
             "study reads it): "
             + "; ".join(f"{UNIT_TEXT[c]}: {num(part['lowest_ratio'])} to {num(part['highest_ratio'])} "
                         f"({num(part['lowest_ratio_at_the_reach_of_that_study'])} to "
                         f"{num(part['highest_ratio_at_the_reach_of_that_study'])})" for c, part in shell["by_unit_load"].items())
             + f". {shell['ratios_in_agreement']} of {shell['ratios']} ratios lie between {AGREEMENT[0]:g} and {AGREEMENT[1]:g}."]
    for blend, block in radius.items():
        names = [f"{station_text(station)} under {UNIT_TEXT[c]}" for c in UNIT for station, line in block["cases"][c].items()
                 if line["compared"] and line["depends_on_radius"]]
        moved = [line["difference_between_the_ends"] for c in UNIT for line in block["cases"][c].values()
                 if line["compared"] and line["depends_on_radius"]]
        short.append(f"- Outline rounded over {blend} mm: {block['station_values_that_depend']} of {block['station_values_compared']} "
                     "station values depend on the inside radius"
                     + (f" ({'; '.join(names)}); they differ by {pct(min(moved))} to {pct(max(moved))} between the smallest and the "
                        "largest radius. " if names else ". ")
                     + f"Of the values per part of a strip, {block['region_values_that_depend']} of {block['region_values_compared']} do.")
    for block in outline:
        parts = []
        for c in UNIT:
            ratios = [line["ratio"] for station, line in block["cases"][c].items() if station.startswith("pad_edge") and line["compared"]]
            if ratios:
                least, most = num(min(ratios)), num(max(ratios))
                parts.append(f"{UNIT_TEXT[c]}: {least}" + ("" if least == most else f" to {most}"))
        if parts:
            wide, narrow = (plan["variants"][v]["pad_blend"] for v in block["variants"])
            short.append(f"- Outline rounded over {narrow:g} mm instead of {wide:g} mm, inside radius {block['inside_radius_mm']:g} mm: "
                         "station value at the pad edge, as a multiple: " + "; ".join(parts) + ".")
    always = [case["name"].replace("_", " ") for case in loads["cases"]
              if all(cases["variants"][v]["cases"][case["name"]][BOUNDS[-1]].get("verdict") == "above" for v in variants)]
    short += [f"- {len(above)} of {compared} comparisons with a screening limit are above it; {len(other)} come out differently from "
              "the shell model of the same outline"
              + (f", all above here and below there" if other and all("above here" in text for text in other) else "")
              + f". Above at the {BOUND_TEXT[BOUNDS[-1]]} load in every run: {', '.join(always) if always else 'none'}. "
              f"{len(close)} comparisons lie within {pct(rule['station_stress_change_below'], 0)} of their limit.",
              f"- The largest stress in the field sits in a bend in {len(near)} of {len(peaks)} pairs of run and unit load"
              + (f", {min(near):.0f} to {max(near):.0f} mm from the nearest bolt centre; the bracket is rigid within "
                 f"{summary['left_out']['bracket_rigid_within_mm']:g} mm of each centre, and nodes within "
                 f"{summary['left_out']['under_washers_within_mm']:g} mm of it are left out only down to "
                 f"{summary['left_out']['under_washers_no_deeper_than_mm']:g} mm below the middle of the web." if near else "."),
              f"- Under {UNIT_TEXT['MZ']} that largest stress lies {min(deep):.1f} to {max(deep):.1f} mm below the middle of the web "
              f"and {min(beside):.1f} to {max(beside):.1f} mm from a bolt centre in the {len(variants)} runs. Under {UNIT_TEXT['FZ']} it "
              f"sits in a bend in {len(beyond)} of {len(variants)} runs" + (f" ({'; '.join(beyond)})." if beyond else "."),
              f"- {marked} of the values read (station, region, field and load-case values) sit at a node of an element of "
              "poor quality.", ""]
    out[in_short:in_short] = short
    return "\n".join(out)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--work", type=Path, help="private run area of bend_model.py: runs.json and one folder per run")
    parser.add_argument("--strip", type=Path, help="strip-check.json written by strip_check.py")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    if args.check:
        summary, text = from_committed()
        problems = []
        if text_of(summary) != (RESULTS / "summary.json").read_text(encoding="utf-8"):
            problems.append("results/summary.json does not follow from the committed runs and readings")
        if text != (HERE / "RESULTS.md").read_text(encoding="utf-8"):
            problems.append("RESULTS.md does not follow from the summary")
        readme = (HERE / "README.md").read_text(encoding="utf-8")
        if readme_with(readme, text) != readme:
            problems.append("README.md does not carry the list RESULTS.md starts with")
        if not summary["plan_is_the_file_as_it_is"]:
            problems.append("plan.json changed after the runs")
        if not all(summary["sources_are_the_files_as_they_are"].values()):
            problems.append("a source changed after the runs")
        if problems:
            raise SystemExit("; ".join(problems))
        print("summary, page and the list in the README follow from the committed runs and readings")
        return
    if not args.work or not args.strip:
        parser.error("--work with --strip, or --check, is required")
    plan, loads = load(HERE / "plan.json"), load(BASE / "loads-v2.json")
    runs_doc, readings = read_runs(args.work, plan, loads)
    if runs_doc["stamp"]["plan_sha256"] != sha256(HERE / "plan.json"):
        raise SystemExit("the runs were not made from plan.json as it is")
    RESULTS.mkdir(exist_ok=True)
    (RESULTS / "runs.json").write_text(text_of(runs_doc, compact=True), encoding="utf-8")
    (RESULTS / "readings.json").write_text(text_of(readings, compact=True), encoding="utf-8")
    (RESULTS / "strip-check.json").write_text(text_of(load(args.strip)), encoding="utf-8")
    summary, text = from_committed()
    (RESULTS / "summary.json").write_text(text_of(summary), encoding="utf-8")
    (HERE / "RESULTS.md").write_text(text, encoding="utf-8")
    readme = (HERE / "README.md").read_text(encoding="utf-8")
    (HERE / "README.md").write_text(readme_with(readme, text), encoding="utf-8")
    print(f"runs {summary['runs']['total']} ok {summary['runs']['ok']} failed {len(summary['runs']['failed'])}")
    for name in ("runs.json", "readings.json", "strip-check.json", "summary.json"):
        print(name, (RESULTS / name).stat().st_size, "bytes")


if __name__ == "__main__":
    main()
