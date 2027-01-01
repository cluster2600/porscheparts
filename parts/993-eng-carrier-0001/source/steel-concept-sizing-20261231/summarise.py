#!/usr/bin/env python3
"""Stress reading and tables of the sizing study of the carrier steel concept, by plan.json.

    summarise.py --work WORK/runs --strip WORK/strip/strip-check.json
        read the kept result files of the runs; write results/, RESULTS.md and the list in README.md
    summarise.py --work WORK/runs --beside
        only look again at the zone left out beside the largest stress in the field (results/field-beside-washers.json)
    summarise.py --check
        rebuild the summary and the page from results/ and compare them with the committed ones

The run script (sizing_model.py) reads no stress. This script was written after the plan was frozen. It
reads the stresses as the bend-radius study of 31 December does, with the functions of that study's
reader (its summarise.py; the summary records the SHA-256 of that file), and sets them against the
screening limits by the rules of this study's plan. `--work` needs numpy and the result files of the
runs, which stay outside Git. `--check` needs neither.

Numbers are rounded once. The readings hold six figures of every stress. The summary keeps nine figures of
what it derives, and the page prints a number from those or with the figures it is stored with.

Concept study only. No fit, strength, fatigue or manufacturing claim follows from a number here.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
BEND = HERE.parent / "steel-concept-bend-radius-20261231"
BASE = HERE.parent / "steel-concept-20261230"
RESULTS = HERE / "results"
CRITERIA = "parts/993-eng-carrier-0001/evidence/acceptance-criteria.json"
JOB_SETTINGS = ("name", "variant", "level", "pad_blend", "t", "edge_depth", "inside_radius", "size", "bend_size",
                "memory_kb")
REUSED = {"bend_model.py": BEND, "strip_check.py": BEND, "shellfe.py": BASE, "carrier_model.py": BASE,
          "solid_check.py": BASE}
REFERENCE = "t3_d40"            # plan.json, comparisons.thickness_and_depth
SAME_AS = "G_round30_r4p5"      # the run of the bend-radius study that t3_d40 repeats (comparisons.bend_radius_study)
NO_SHELL = {"rounded_outline": {"load_cases": {"variants": {}}}}       # the shell model has none of these candidates
REACH = (3.0, 5.0)              # mm around a quoted node within which the zone left out beside it is looked at
KEPT = 9                        # figures kept of a value the summary derives: the page prints three or four of them


def bend_reader():
    """The reader of the bend-radius study, loaded from its file: this study reads the stresses with its functions."""
    spec = importlib.util.spec_from_file_location("bend_radius_summarise", BEND / "summarise.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


B = bend_reader()
UNIT, COMPONENT, BOUNDS, REGIONS = B.UNIT, B.COMPONENT, B.BOUNDS, B.REGIONS
sig, sha256, load, text_of, num, pct, table = B.sig, B.sha256, B.load, B.text_of, B.num, B.pct, B.table


def fingerprint(job: dict, stamp: dict) -> str:
    """As sizing_model.fingerprint: SHA-256 of the source hashes, the plan, the tool versions and the settings of one run."""
    payload = {"stamp": stamp, "job": {key: job.get(key) for key in JOB_SETTINGS}}
    return hashlib.sha256(json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def readings_file(level: str) -> Path:
    return RESULTS / f"readings-{level}.json"


def beside_file() -> Path:
    return RESULTS / "field-beside-washers.json"


# --- reading the stress fields (needs numpy and the kept result files) ------------------------

def read_runs(work: Path, plan: dict, loads: dict) -> tuple[dict, dict]:
    """runs.json of the private area, and what is read from the kept result files of its runs, per mesh level."""
    import numpy as np

    sys.path.insert(0, str(BASE))
    import carrier_model
    import shellfe

    runs_doc = load(work / "runs.json")
    out = {level: {"schema": "993-eng-carrier-steel-concept-sizing-readings/1",
                   "generated_by": "parts/993-eng-carrier-0001/source/steel-concept-sizing-20261231/summarise.py --work",
                   "what_this_is": "Largest von Mises stresses read from the stress fields of the runs of one mesh "
                                   "level, which stay outside Git. Concept study; no fit, strength, fatigue or "
                                   "manufacturing claim",
                   "level": level,
                   "rules": {"strip_mm_either_side": B.STRIP, "on_a_line_mm": B.ON_A_LINE,
                             "left_out": "nodes within half a washer plus two sheet thicknesses of a bolt centre and no "
                                         "deeper than one sheet thickness below the mid-plane of the web; nodes within "
                                         "the joint strip plus 10 mm of an end of the sheet; nothing at a fold",
                             "regions": "by the position before the bar is bent: edge = below the axis of the bend; web = "
                                        "further inside the outline than that axis; bend = the rest; a node within "
                                        "on_a_line_mm of one of the two lines counts as in the bend",
                             "bend_angle_deg": "0 where the bend leaves the web, 90 where it meets the folded edge",
                             "bend_depth": "0 on the inside surface of the bend, 1 on the outside surface"},
                   "runs": {}} for level in plan["mesh"]["levels"]}
    for record in runs_doc["runs"]:
        name = record["name"]
        if record.get("status") != "ok":
            out[record["level"]]["runs"][name] = None
            continue
        p = carrier_model.parameters(pad_blend=record["pad_blend"], t=record["t"], flange=record["edge_depth"])
        flat, fields, gap = B.read_fields(np, shellfe, carrier_model.bow, work / name, record, p)
        geo = B.geometry(np, carrier_model, flat, p, record["inside_radius"])
        worst = max(geo["check"].values())
        if worst > 0.05:
            raise SystemExit(f"{name}: the regions do not follow the drawn solid ({geo['check']})")
        poor = {node for element in record["poor_elements"] for node in element["nodes"]}
        entry = {"result_file_sha256": record["kept"]["result_file_sha256"],
                 "flat_positions_sha256": record["kept"]["flat_positions_sha256"],
                 "positions_agree_within_mm": sig(gap, 3), "parameters": {key: p[key] for key in sorted(p)},
                 "inside_radius_mm": record["inside_radius"],
                 "nodes": int(len(flat)), "nodes_left_out": geo["left_out"], "nodes_by_region": geo["by_region"],
                 "regions_off_the_drawn_solid_mm": {key: sig(value, 3) for key, value in geo["check"].items()},
                 "nodes_of_poor_elements": len(poor),
                 "unit": {c: B.read_state(np, shellfe.von_mises(fields[c]), geo, poor, True) for c in UNIT},
                 "cases": {}}
        unit_load = {c: record["cases"][c]["load"]["value"] for c in UNIT}
        for case in loads["cases"]:
            entry["cases"][case["name"]] = {}
            for bound in BOUNDS:
                combinations = []
                for signs in B.sign_sets(case):
                    total = np.zeros_like(fields["FY"])
                    for c in UNIT:
                        value = case.get(COMPONENT[c], {}).get(bound, 0.0) * signs.get(c, 1)
                        if value:
                            total += (value / unit_load[c]) * fields[c]
                    combinations.append({"signs": signs, **B.read_state(np, shellfe.von_mises(total), geo, poor, False)})
                entry["cases"][case["name"]][bound] = combinations
        out[record["level"]]["runs"][name] = entry
        print(f"read {name}: {len(flat)} nodes, positions within {gap:.2g} mm, regions within {worst:.2g} mm", flush=True)
    return runs_doc, out


def read_beside(work: Path, plan: dict, loads: dict, readings: dict) -> dict:
    """For the largest stress in the field under every load case: what the stress does in the left-out zone beside it.

    Added after the independent review of the study (README.md, "Departures and additions"). The plan leaves the
    zone around a washer out of every reading, and no stress inside it is written down here either. What is
    written down: whether a node of that zone carries a larger stress in the same case, within REACH of the quoted
    node or anywhere in the same bend, and where the quoted node lies against the zone and the bolts, from its
    position before that position is rounded. A look within a reach alone can answer no where the bend carries
    more further along: the look along the bend was added for that.
    """
    import numpy as np

    sys.path.insert(0, str(BASE))
    import carrier_model
    import shellfe

    fine = list(plan["mesh"]["levels"])[-1]
    records = {record["name"]: record for record in load(work / "runs.json")["runs"]}
    out = {"schema": "993-eng-carrier-steel-concept-sizing-field-beside-washers/3",
           "generated_by": "parts/993-eng-carrier-0001/source/steel-concept-sizing-20261231/summarise.py --work --beside",
           "what_this_is": "For the largest von Mises stress in the field under every load case, at the fine level: where "
                           "its node lies against the zone left out around the nearest washer, and whether a node of that "
                           "zone carries a larger stress in the same case, close to it or anywhere in the same bend. For the "
                           "largest stress in the field per unit load: how far its node lies from the nearest bolt centre. "
                           "No stress inside the zone is written down. Read from the stress fields, which stay outside Git, "
                           "after the results of the study had been read and reviewed. Concept study; no fit, strength, "
                           "fatigue or manufacturing claim",
           "level": fine, "reach_mm": list(REACH),
           "rules": {"zone": "nodes within half a washer plus two sheet thicknesses of a bolt centre and no deeper than one "
                             "sheet thickness below the mid-plane of the web, as the readings leave them out",
                     "positions": "those before the bar is bent, not rounded; distances are rounded once, to 0.01 mm",
                     "within_reach": "distance in space from the quoted node, per entry of reach_mm",
                     "same_bend": "for a value in a bend: the nodes of the zone that lie in the same bend by the rule of the "
                                  "readings, at every bolt that bend passes (a bend runs along one side of the web), at any "
                                  "distance from the quoted node; null for a value elsewhere",
                     "off_its_lines": "the same question with the nodes on the two lines that bound a bend left out; the "
                                      "readings count those nodes as bend",
                     "most": "for a value in a bend: where the node of the zone in the same bend with the largest stress "
                             "lies: on which of the two lines that bound the bend, if on one, and how far outside the rim of "
                             "the zone that the model holds rigid around its bolt (negative inside it); its stress is not "
                             "written down",
                     "below_the_floor": "negative for a node above the floor of the zone"},
           "runs": {}}
    for variant in plan["variants"]:
        name = B.run_name(variant, fine)
        record, reading = records.get(name), readings["runs"].get(name)
        if not record or record.get("status") != "ok" or not reading:
            out["runs"][name] = None
            continue
        p = carrier_model.parameters(pad_blend=record["pad_blend"], t=record["t"], flange=record["edge_depth"])
        flat, fields, _ = B.read_fields(np, shellfe, carrier_model.bow, work / name, record, p)
        geo = B.geometry(np, carrier_model, flat, p, record["inside_radius"])
        radius = p["washer"] / 2 + 2 * p["t"]
        bolts = np.array([np.hypot(flat[:, 0] - cx, flat[:, 1] - cy) for cx, cy in carrier_model.bolt_centres(p)])
        bolt = bolts.min(axis=0)
        zone = np.flatnonzero((bolt <= radius) & (flat[:, 2] >= -p["t"]))
        in_bend = geo["region"] == B.REGIONS.index("bend")
        # A bend runs along one side of the web and passes every bolt of that side. The two lines that bound it: where
        # it leaves the web and where it meets the folded edge (B.geometry counts the nodes on them as bend).
        upper = flat[:, 1] > p["group_up"]
        axis = p["t"] / 2 + record["inside_radius"]
        to_web = in_bend & (np.abs(geo["across"] - axis) <= B.ON_A_LINE)
        to_edge = in_bend & (np.abs(flat[:, 2] + axis) <= B.ON_A_LINE)
        if (record["kept"]["result_file_sha256"] != reading["result_file_sha256"]
                or {key: p[key] for key in sorted(p)} != reading["parameters"] or geo["left_out"] != reading["nodes_left_out"]
                or len(zone) != reading["nodes_left_out"]["under_washers"]):
            raise SystemExit(f"{name}: the run, its parameters or its left-out zones are not those of the committed readings")
        unit_load = {c: record["cases"][c]["load"]["value"] for c in UNIT}
        entry = {"result_file_sha256": record["kept"]["result_file_sha256"],
                 "flat_positions_sha256": record["kept"]["flat_positions_sha256"],
                 "nodes_left_out_under_washers": int(len(zone)), "unit": {}, "cases": {}}
        for c in UNIT:
            peak = reading["unit"][c]["field_peak"]
            vm, i = shellfe.von_mises(fields[c]), peak["node"] - 1
            if sig(float(vm[i])) != peak["von_mises_MPa"] or int(geo["admissible"][np.argmax(vm[geo["admissible"]])]) != i:
                raise SystemExit(f"{name}, {c}: the stress field does not give the committed reading")
            entry["unit"][c] = {"node": peak["node"], "von_mises_MPa": peak["von_mises_MPa"], "region": peak["region"],
                                "from_the_nearest_bolt_centre_mm": round(float(bolt[i]), 2)}
        for case in loads["cases"]:
            entry["cases"][case["name"]] = {}
            for bound in BOUNDS:
                chosen = max(reading["cases"][case["name"]][bound], key=lambda item: item["field_peak"]["von_mises_MPa"])
                peak = chosen["field_peak"]
                total = np.zeros_like(fields["FY"])
                for c in UNIT:
                    value = case.get(COMPONENT[c], {}).get(bound, 0.0) * chosen["signs"].get(c, 1)
                    if value:
                        total += (value / unit_load[c]) * fields[c]
                vm = shellfe.von_mises(total)
                i = peak["node"] - 1
                if sig(float(vm[i])) != peak["von_mises_MPa"] or int(geo["admissible"][np.argmax(vm[geo["admissible"]])]) != i:
                    raise SystemExit(f"{name}, {case['name']}, {bound}: the stress field does not give the committed reading")
                apart = np.linalg.norm(flat[zone] - flat[i], axis=1)
                beside, below = float(bolt[i]) - radius, float(-flat[i, 2] - p["t"])
                if bool(in_bend[i]) != (peak["region"] == "bend"):
                    raise SystemExit(f"{name}, {case['name']}, {bound}: the node is not in the region of the committed reading")
                # The parts of the same bend that the zone covers, at every bolt the bend passes. Found by the second
                # reviewers: at the nearest bolt alone, two values of 4/40 were called a largest value of their bend while
                # the same bend carries more beside the other bolt of its side.
                same = zone[in_bend[zone] & (upper[zone] == upper[i])] if in_bend[i] else None
                inner = None if same is None else same[~(to_web[same] | to_edge[same])]
                most = None
                if same is not None and len(same):
                    k = same[np.argmax(vm[same])]
                    most = {"on_the_line_to": "web" if to_web[k] else "edge" if to_edge[k] else None,
                            "from_the_rim_of_the_rigid_zone_mm": round(float(bolt[k]) - p["washer"] / 2, 2)}
                entry["cases"][case["name"]][bound] = {
                    "node": peak["node"], "signs": chosen["signs"], "von_mises_MPa": peak["von_mises_MPa"],
                    "region": peak["region"], "from_the_nearest_bolt_centre_mm": round(float(bolt[i]), 2),
                    "inside_the_radius_of_the_zone": bool(beside <= 0),
                    "below_the_floor_of_the_zone_mm": round(below, 2),
                    "from_the_zone_mm": round(math.hypot(max(beside, 0.0), max(below, 0.0)), 2),
                    "nodes_of_the_zone_within_reach": [int((apart <= reach).sum()) for reach in REACH],
                    "larger_stress_in_the_zone_within_reach": [bool((vm[zone[apart <= reach]] > vm[i]).any())
                                                               for reach in REACH],
                    "nodes_of_the_zone_in_the_same_bend": None if same is None else int(len(same)),
                    "larger_stress_in_the_zone_in_the_same_bend": None if same is None else bool((vm[same] > vm[i]).any()),
                    "larger_stress_in_the_zone_in_the_same_bend_off_its_lines":
                        None if inner is None else bool((vm[inner] > vm[i]).any()),
                    "where_the_zone_carries_most_in_the_same_bend": most}
        out["runs"][name] = entry
        print(f"looked beside the washers of {name}: {len(zone)} nodes in the zone", flush=True)
    return out


# --- from the committed files alone ------------------------------------------------------------

def strip_block(strip: dict, plan: dict) -> dict:
    """The bent strip at every sheet thickness and both bend sizes (plan.json, criteria.bent_strip)."""
    rule = plan["criteria"]["bent_strip"]
    rows, met = [], {}
    for row in strip["rows"]:
        inside, outside = row["inside"]["whole_width"], row["outside"]["whole_width"]
        rows.append({"t_mm": row["t_mm"], "inside_radius_mm": row["inside_radius_mm"], "bend_size_mm": row["bend_size_mm"],
                     "level": row["level"], "nodes": row["nodes"],
                     "min_element_quality_sicn": sig(row["min_element_quality_sicn"], KEPT),
                     "exact_inside_over_straight_beam": sig(row["inside"]["exact_over_straight_beam"], KEPT),
                     "inside_mean": sig(inside["mean"], KEPT), "inside_min": sig(inside["min"], KEPT),
                     "inside_max": sig(inside["max"], KEPT), "inside_nodes": inside["nodes"],
                     "outside_mean": sig(outside["mean"], KEPT),
                     "legs": [sig(v, KEPT) for v in row["leg_surface_over_straight_beam"]]})
        if row["level"] == rule["at_level"]:
            met[f"t{row['t_mm']:g}"] = bool(abs(inside["mean"] - 1) <= rule["mean_inside_stress_within"])
    wanted = sorted({f"t{v['t']:g}" for v in plan["variants"].values()})
    return {"stamp": strip["stamp"], "limit": rule["mean_inside_stress_within"], "judged_at_level": rule["at_level"],
            "rows": rows, "met": {key: bool(met.get(key, False)) for key in wanted},
            "same_as_the_verdict_of_the_check": met == strip["met"]}


def runs_block(plan: dict, runs_doc: dict, readings: dict) -> dict:
    crit = plan["criteria"]
    stamp = runs_doc["stamp"]
    density = plan["model"]["material"]["density_kg_m3"]
    rows, statics = [], {}
    for record in runs_doc["runs"]:
        row = {"name": record["name"], "variant": record["variant"], "level": record["level"], "t_mm": record["t"],
               "edge_depth_mm": record["edge_depth"], "inside_radius_mm": record["inside_radius"],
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
        row.update({"nodes": record["nodes"], "elements": record["elements"],
                    "mass_kg": sig(record["volume_drawn_mm3"] * density * 1e-9, KEPT),
                    "min_element_quality_sicn": sig(record["min_element_quality_sicn"], KEPT),
                    "elements_below_quality": record["elements_below_quality"],
                    "mesh_volume_gap": sig(gap, KEPT), "mesh_volume_within": gap <= crit["mesh_volume_within"],
                    "balance": sig(balance, KEPT), "balance_within": balance <= crit["equilibrium_relative_residual_at_most"],
                    "solve_s": record["solve"]["wall_s"], "deck_sha256": record["solve"]["deck_sha256"],
                    "rigid_nodes": record["rigid_nodes"],
                    "stress_file_is_the_recorded_one": reading["result_file_sha256"] == record["kept"]["result_file_sha256"]
                    and reading["flat_positions_sha256"] == record["kept"]["flat_positions_sha256"]})
        for line in B.statics_rows(record, reading["parameters"]):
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
            "statics": [{"quantity": q, "statics": lines[0]["statics"],
                         "same_in_every_run": all(line["statics"] == lines[0]["statics"] for line in lines), "runs": len(lines),
                         "largest_relative_gap": max(line["relative_gap"] for line in lines)} for q, lines in statics.items()]}


def convergence_block(plan: dict, conv: dict, records: dict) -> dict:
    """What the page says about convergence; the values themselves follow from the readings."""
    levels = list(plan["mesh"]["levels"])
    out = {}
    for variant in plan["variants"]:
        state = conv[variant]
        entry = {"complete": state["complete"]}
        if state["complete"]:
            stations = [(c, station, at) for c in UNIT for station, at in state["cases"][c]["stations"].items()]
            # A part of a strip holds the station value when the largest value of the strip sits in it at the fine level.
            parts = [(c, station, name, part, at if at["region"] == name and at["fine_MPa"] == part["fine_MPa"] else None)
                     for c, station, at in stations for name, part in at["regions"].items() if part]
            recorded = {c: [records[B.run_name(variant, level)]["cases"][c]["compliance"] for level in (levels[0], levels[-1])]
                        for c in UNIT}
            # The change of the travel from the travel as the runs recorded it: the reader of the bend-radius study
            # keeps three figures of it, which is too few for the two decimals the page prints.
            shift = {c: B.change(*recorded[c]) for c in UNIT}
            if any(sig(shift[c], 3) != state["cases"][c]["compliance_change"]
                   or [sig(value) for value in recorded[c]] != state["cases"][c]["compliance"] for c in UNIT):
                raise SystemExit(f"{variant}: the travel per unit load or its change is not the one the reader found")
            entry.update({
                "nodes": state["nodes"],
                "travel": {c: {"per_unit_load": recorded[c], "change": sig(shift[c], KEPT),
                               "converged": state["cases"][c]["compliance_converged"]} for c in UNIT},
                "station_values": len(stations), "station_values_converged": sum(at["converged"] for _, _, at in stations),
                "not_converged": [{"unit_load": c, "station": station, "coarse_MPa": at["coarse_MPa"],
                                   "fine_MPa": at["fine_MPa"], "change": at["change"], "region": at["region"]}
                                  for c, station, at in stations if not at["converged"]],
                "region_values": len(parts), "region_values_converged": sum(part["converged"] for _, _, _, part, _ in parts),
                "region_values_not_converged": [
                    {"unit_load": c, "station": station, "region": name, "coarse_MPa": part["coarse_MPa"],
                     "fine_MPa": part["fine_MPa"], "change": part["change"],
                     "the_station_value_of_its_strip": top and {
                         "coarse_MPa": top["coarse_MPa"], "fine_MPa": top["fine_MPa"], "converged": top["converged"],
                         "region_at_the_coarse_level": top["region_at_the_coarse_level"]}}
                    for c, station, name, part, top in parts if not part["converged"]]})
        out[variant] = entry
    return out


def travel_of(case: dict, bound: str, run: dict) -> float:
    """Travel of the bracket under a load case, combined as the reader of the bend-radius study combines it, not rounded."""
    unit = {c: run["cases"][c]["load"]["value"] for c in UNIT}
    value = {c: case.get(COMPONENT[c], {}).get(bound, 0.0) for c in UNIT}
    travel = 0.0
    for signs in B.sign_sets(case):
        u = [sum(value[c] * signs.get(c, 1) / unit[c] * run["cases"][c]["bracket_u_mm"][k] for c in UNIT if value[c])
             for k in range(3)]
        travel = max(travel, math.sqrt(sum(x * x for x in u)))
    return travel


def case_table(plan: dict, loads: dict, cases: dict, records: dict) -> dict:
    """For every load case, load level and candidate: the largest converged station value and the travel of the bracket."""
    limits = cases["limits_MPa"]
    fine = list(plan["mesh"]["levels"])[-1]
    out = {"limits_MPa": limits, "displacement_limit_mm": cases["displacement_limit_mm"], "cases": {}}
    for case in loads["cases"]:
        row = {"tier": case["tier"], "limit_MPa": limits.get(case["tier"])}
        for bound in BOUNDS:
            cells = {}
            for variant in plan["variants"]:
                block = cases["variants"][variant]
                if block is None:
                    cells[variant] = None
                    continue
                entry = block["cases"][case["name"]][bound]
                top = entry.get("largest_converged") or {}
                # The travel before it is rounded: the reader of the bend-radius study keeps four figures, the page prints three.
                travel = travel_of(case, bound, records[B.run_name(variant, fine)])
                if sig(travel, 4) != entry["bracket_travel_mm"]:
                    raise SystemExit(f"{variant}, {case['name']}, {bound}: the travel of the bracket is not the one the reader found")
                cell = {"von_mises_MPa": top.get("von_mises_MPa"), "station": top.get("station"), "region": top.get("region"),
                        "verdict": entry.get("verdict"),
                        "at_poor_element": bool(top and entry["stations"][top["station"]]["at_poor_element"]),
                        "bracket_travel_mm": sig(travel, KEPT), "travel_verdict": entry.get("travel_verdict"),
                        "stations_not_converged": entry["stations_not_converged"]}
                if entry.get("larger_value_not_compared"):
                    cell["larger_value_not_compared"] = entry["larger_value_not_compared"]
                cells[variant] = cell
            row[bound] = cells
        out["cases"][case["name"]] = row
    return out


def candidates_block(plan: dict, cases: dict, strips: dict, conv: dict, masses: dict) -> dict:
    """Meets, does not meet or undecided, per candidate and load level (plan.json, comparisons.meets and .close)."""
    close_within = plan["criteria"]["convergence"]["station_stress_change_below"]
    travel_limit = cases["displacement_limit_mm"]
    out = {}
    for variant, v in plan["variants"].items():
        entry = {"t_mm": v["t"], "edge_depth_mm": v["edge_depth"], "inside_radius_mm": v["inside_radius"],
                 "mass_kg": masses.get(variant)}
        for bound in BOUNDS:
            if not conv[variant]["complete"]:
                entry[bound] = {"verdict": "undecided", "why": "a run of this candidate failed"}
                continue
            if not strips["met"][f"t{v['t']:g}"]:
                entry[bound] = {"verdict": "undecided", "why": "the bent strip missed its limit for this sheet thickness"}
                continue
            above, open_, close, governing = [], [], [], None
            for name, row in cases["cases"].items():
                cell, limit = row[bound][variant], row["limit_MPa"]
                if limit is not None:
                    value = cell["von_mises_MPa"]
                    if cell["verdict"] == "above":
                        above.append({"case": name, "what": "stress", "value": value, "limit": limit})
                    if cell["verdict"] == "not compared":
                        open_.append({"case": name, "what": "no station value of the case is converged"})
                    more = cell.get("larger_value_not_compared")
                    if more and more["von_mises_MPa"] > limit:
                        open_.append({"case": name, "what": "a station value that is not converged is above the limit",
                                      "value": more["von_mises_MPa"], "limit": limit, "station": more["station"]})
                    if value is not None:
                        if abs(value / limit - 1) < close_within:
                            close.append({"case": name, "what": "stress", "value": value, "limit": limit})
                        if governing is None or value / limit > governing["over_its_limit"]:
                            governing = {"case": name, "station": cell["station"], "region": cell["region"],
                                         "von_mises_MPa": value, "limit_MPa": limit, "over_its_limit": sig(value / limit, KEPT)}
                if cell["travel_verdict"] is not None:
                    travel = cell["bracket_travel_mm"]
                    if cell["travel_verdict"] == "above":
                        above.append({"case": name, "what": "travel", "value": travel, "limit": travel_limit})
                    elif cell["travel_verdict"] == "not compared":
                        open_.append({"case": name, "what": "the travel of the bracket is not converged"})
                    if cell["travel_verdict"] in ("below", "above") and abs(travel / travel_limit - 1) < close_within:
                        close.append({"case": name, "what": "travel", "value": travel, "limit": travel_limit})
            entry[bound] = {"verdict": "does not meet" if above else "undecided" if open_ else "meets",
                            "above": above, "not_decided": open_, "close": close, "largest_stress_over_its_limit": governing}
        out[variant] = entry
    return out


def lightest_block(candidates: dict) -> dict:
    out = {}
    for bound in BOUNDS:
        meets = {variant: entry["mass_kg"] for variant, entry in candidates.items() if entry[bound]["verdict"] == "meets"}
        best = min(meets, key=meets.get) if meets else None
        out[bound] = {"meets": sorted(meets, key=meets.get), "lightest": best, "mass_kg": meets.get(best),
                      "meets_with_a_close_comparison": [variant for variant in sorted(meets, key=meets.get)
                                                        if candidates[variant][bound]["close"]],
                      "undecided": [variant for variant, entry in candidates.items() if entry[bound]["verdict"] == "undecided"],
                      "does_not_meet": [variant for variant, entry in candidates.items()
                                        if entry[bound]["verdict"] == "does not meet"]}
    return out


def scaling_block(plan: dict, conv: dict, records: dict) -> dict:
    """Station values and travel of every candidate against the reference candidate (comparisons.thickness_and_depth)."""
    base = conv[REFERENCE] if conv[REFERENCE]["complete"] else None
    fine = list(plan["mesh"]["levels"])[-1]
    out = {"reference": REFERENCE, "travel": {}, "cases": {}}
    for c in UNIT:
        out["travel"][c] = {}
        rows = {}
        for variant in plan["variants"]:
            state = conv[variant]
            if not state["complete"]:
                out["travel"][c][variant] = None
                continue
            travel = records[B.run_name(variant, fine)]["cases"][c]["compliance"]     # as the run recorded it
            out["travel"][c][variant] = {
                "per_unit_load": travel, "converged": state["cases"][c]["compliance_converged"],
                "ratio": sig(travel / records[B.run_name(REFERENCE, fine)]["cases"][c]["compliance"], KEPT) if base else None}
            for station, at in state["cases"][c]["stations"].items():
                ours = base["cases"][c]["stations"][station] if base else None
                cell = {"fine_MPa": at["fine_MPa"], "region": at["region"], "converged": at["converged"],
                        "at_poor_element": at["at_poor_element"], "compared": B.usable(at) and B.usable(ours)}
                if cell["compared"]:
                    cell["ratio"] = sig(at["fine_MPa"] / ours["fine_MPa"], KEPT)
                rows.setdefault(station, {})[variant] = cell
        out["cases"][c] = rows
    return out


def repeat_block(plan: dict, records: dict, readings: dict, bend_runs: dict, bend_readings: dict, hashes: dict) -> dict:
    """The reference candidate against the run of the bend-radius study it repeats (comparisons.bend_radius_study)."""
    theirs = {record["name"]: record for record in bend_runs["runs"]}
    out = {"candidate": REFERENCE, "run_of_the_bend_radius_study": SAME_AS,
           "files_sha256": {"runs.json": hashes["bend_runs"], "readings.json": hashes["bend_readings"]}, "levels": {}}
    for level in plan["mesh"]["levels"]:
        mine, other = records.get(f"{REFERENCE}__{level}"), theirs.get(f"{SAME_AS}__{level}")
        reading, their_reading = readings["runs"].get(f"{REFERENCE}__{level}"), bend_readings["runs"].get(f"{SAME_AS}__{level}")
        entry = {"compared": bool(mine and mine.get("status") == "ok" and other and reading and their_reading)}
        if entry["compared"]:
            stations = [abs(reading["unit"][c]["stations"][s]["value"]["von_mises_MPa"]
                            / their_reading["unit"][c]["stations"][s]["value"]["von_mises_MPa"] - 1)
                        for c in UNIT for s in reading["unit"][c]["stations"]]
            travel = [abs(mine["cases"][c]["compliance"] / other["cases"][c]["compliance"] - 1) for c in UNIT]
            entry.update({"deck_sha256": mine["solve"]["deck_sha256"], "deck_of_that_run_sha256": other["solve"]["deck_sha256"],
                          "same_deck": mine["solve"]["deck_sha256"] == other["solve"]["deck_sha256"],
                          "nodes": [mine["nodes"], other["nodes"]], "station_values_compared": len(stations),
                          "largest_difference_of_a_station_value": sig(max(stations), KEPT),
                          "largest_difference_of_the_travel": sig(max(travel), KEPT)})
        out["levels"][level] = entry
    return out


def field_block(plan: dict, conv: dict, readings: dict, beside: dict) -> dict:
    """The largest stress in the field per unit load, as the reader of the bend-radius study pairs the two levels.

    That reader takes the distance from the nearest bolt centre from a position already rounded to 0.01 mm and
    rounds it again, to 0.1 mm. Here the distance comes from results/field-beside-washers.json, which took it
    from the position before it was rounded (README.md, "Departures and additions").
    """
    fine = list(plan["mesh"]["levels"])[-1]
    out = {}
    for variant in plan["variants"]:
        if not conv[variant]["complete"]:
            out[variant] = None
            continue
        name = B.run_name(variant, fine)
        looked = (beside["runs"].get(name) or {}).get("unit", {})
        out[variant] = {}
        for c in UNIT:
            entry, seen = dict(conv[variant]["cases"][c]["field_peak"]), looked.get(c)
            read = readings["runs"][name]["unit"][c]["field_peak"]
            if (not seen or beside["runs"][name]["result_file_sha256"] != readings["runs"][name]["result_file_sha256"]
                    or (seen["node"], seen["von_mises_MPa"], seen["region"]) != (read["node"], read["von_mises_MPa"], read["region"])
                    or entry["fine_MPa"] != read["von_mises_MPa"]
                    or abs(seen["from_the_nearest_bolt_centre_mm"] - entry["from_the_nearest_bolt_centre_mm"]) > 0.061):
                raise SystemExit(f"{variant}, {c}: results/field-beside-washers.json is not about this reading")
            entry["from_the_nearest_bolt_centre_mm"] = seen["from_the_nearest_bolt_centre_mm"]
            out[variant][c] = entry
    return out


def washer_zone_gap(p: dict, at: list) -> float:
    """Distance from a position to the zone left out around the nearest washer (plan.json, reading.left_out)."""
    beside = B.nearest_bolt(p, at) - (p["washer"] / 2 + 2 * p["t"])
    below = -at[2] - p["t"]
    return math.hypot(max(beside, 0.0), max(below, 0.0))


def case_field_block(plan: dict, loads: dict, detail: dict, readings: dict, cases: dict, beside: dict) -> dict:
    """The largest stress in the field under every load case, beside the station value the screening compares.

    Added after the results had been read (README.md, "Departures and additions"). The plan reports this value per
    unit load and compares it with nothing. Nothing here enters a verdict. Where the value lies against the zone
    left out around a washer, and whether the stress goes on rising inside that zone, comes from
    results/field-beside-washers.json, which was read from the stress fields after the review of the study.
    """
    fine = list(plan["mesh"]["levels"])[-1]
    if beside["level"] != fine or beside["reach_mm"] != list(REACH):
        raise SystemExit("results/field-beside-washers.json was not read at the fine level with the reach of this script")
    out = {"what_this_is": "For every load case, load level and candidate: the largest von Mises stress at any node that is "
                           "not left out, for the combination of signs that gives the largest value at the fine level, beside "
                           "the largest converged station value of the same case. Added after the results had been read. The "
                           "plan compares station values only, and no verdict uses a value of this table",
           "reach_mm": list(REACH), "cases": {}}
    for case in loads["cases"]:
        name = case["name"]
        row = {"tier": case["tier"], "limit_MPa": cases["limits_MPa"].get(case["tier"])}
        for bound in BOUNDS:
            cells = {}
            for variant in plan["variants"]:
                block = detail["variants"][variant]
                if block is None:
                    cells[variant] = None
                    continue
                run = readings["runs"][B.run_name(variant, fine)]
                chosen = max(run["cases"][name][bound], key=lambda entry: entry["field_peak"]["von_mises_MPa"])
                read = chosen["field_peak"]
                cell = dict(block["cases"][name][bound]["field_peak"])
                if cell["fine_MPa"] != read["von_mises_MPa"]:
                    raise SystemExit(f"{variant}, {name}, {bound}: the largest stress in the field is not the one of the readings")
                looked = (beside["runs"].get(B.run_name(variant, fine)) or {"cases": {}})["cases"].get(name, {}).get(bound)
                if (not looked or beside["runs"][B.run_name(variant, fine)]["result_file_sha256"] != run["result_file_sha256"]
                        or (looked["node"], looked["von_mises_MPa"], looked["signs"], looked["region"])
                        != (read["node"], read["von_mises_MPa"], chosen["signs"], read["region"])
                        or abs(looked["from_the_nearest_bolt_centre_mm"]
                               - B.nearest_bolt(run["parameters"], read["at_flat_mm"])) > 0.011
                        or abs(looked["from_the_zone_mm"] - washer_zone_gap(run["parameters"], read["at_flat_mm"])) > 0.011):
                    raise SystemExit(f"{variant}, {name}, {bound}: results/field-beside-washers.json is not about this reading")
                station = cases["cases"][name][bound][variant]["von_mises_MPa"]
                cell.update({"at_flat_mm": read["at_flat_mm"],
                             "from_the_nearest_bolt_centre_mm": looked["from_the_nearest_bolt_centre_mm"],
                             "from_the_zone_left_out_around_a_washer_mm": looked["from_the_zone_mm"],
                             "inside_the_radius_of_that_zone": looked["inside_the_radius_of_the_zone"],
                             "nodes_of_that_zone_within_reach": looked["nodes_of_the_zone_within_reach"],
                             "larger_stress_in_that_zone_within_reach": looked["larger_stress_in_the_zone_within_reach"],
                             "nodes_of_that_zone_in_the_same_bend": looked["nodes_of_the_zone_in_the_same_bend"],
                             "larger_stress_in_that_zone_in_the_same_bend": looked["larger_stress_in_the_zone_in_the_same_bend"],
                             "larger_stress_in_that_zone_in_the_same_bend_off_its_lines":
                                 looked["larger_stress_in_the_zone_in_the_same_bend_off_its_lines"],
                             "where_that_zone_carries_most_in_the_same_bend":
                                 looked["where_the_zone_carries_most_in_the_same_bend"],
                             "largest_converged_station_value_MPa": station,
                             "over_that_station_value": sig(cell["fine_MPa"] / station, KEPT) if station else None})
                if row["limit_MPa"] is not None:
                    cell["above_the_limit_of_its_tier"] = B.usable(cell) and cell["fine_MPa"] > row["limit_MPa"]
                cells[variant] = cell
            row[bound] = cells
        out["cases"][name] = row
    out["against_the_zone_left_out_around_a_washer"] = {}
    for variant in plan["variants"]:
        cells = [row[bound][variant] for row in out["cases"].values() for bound in BOUNDS if row[bound][variant]]
        bend = [cell for cell in cells if cell["region"] == "bend"]
        gaps = [cell["from_the_zone_left_out_around_a_washer_mm"] for cell in bend]
        more = [cell["where_that_zone_carries_most_in_the_same_bend"] for cell in bend
                if cell["larger_stress_in_that_zone_in_the_same_bend"]]
        rims = [item["from_the_rim_of_the_rigid_zone_mm"] for item in more]
        out["against_the_zone_left_out_around_a_washer"][variant] = {
            "values": len(cells), "in_a_bend": len(bend),
            "of_them_inside_the_radius_of_the_zone": sum(cell["inside_the_radius_of_that_zone"] for cell in bend),
            "from_the_zone_mm": [min(gaps), max(gaps)] if gaps else None,
            "of_them_with_no_node_of_the_zone_within_reach":
                [sum(not cell["nodes_of_that_zone_within_reach"][k] for cell in bend) for k in range(len(REACH))],
            "of_them_with_a_larger_stress_in_the_zone_within_reach":
                [sum(cell["larger_stress_in_that_zone_within_reach"][k] for cell in bend) for k in range(len(REACH))],
            "elsewhere_with_a_larger_stress_in_the_zone_within_reach":
                [sum(cell["larger_stress_in_that_zone_within_reach"][k] for cell in cells if cell["region"] != "bend")
                 for k in range(len(REACH))],
            "elsewhere_with_nodes_of_the_zone_within_reach":
                [sum(bool(cell["nodes_of_that_zone_within_reach"][k]) for cell in cells if cell["region"] != "bend")
                 for k in range(len(REACH))],
            "of_them_with_no_node_of_the_zone_in_the_same_bend":
                sum(not cell["nodes_of_that_zone_in_the_same_bend"] for cell in bend),
            "of_them_with_a_larger_stress_in_the_zone_in_the_same_bend":
                sum(cell["larger_stress_in_that_zone_in_the_same_bend"] for cell in bend),
            "of_them_with_one_in_the_same_bend_and_none_within_reach":
                [sum(cell["larger_stress_in_that_zone_in_the_same_bend"] and not cell["larger_stress_in_that_zone_within_reach"][k]
                     for cell in bend) for k in range(len(REACH))],
            "of_them_with_a_larger_stress_in_the_zone_in_the_same_bend_off_its_lines":
                sum(bool(cell["larger_stress_in_that_zone_in_the_same_bend_off_its_lines"]) for cell in bend),
            "where_the_zone_carries_most_where_it_carries_more":
                {"values": len(more), "on_the_line_to_the_web": sum(item["on_the_line_to"] == "web" for item in more),
                 "from_the_rim_of_the_rigid_zone_mm": [min(rims), max(rims)]} if more else None}
    return out


def seat_block(plan: dict, readings: dict) -> dict:
    """Flat web between a bolt centre and the nearest bend, against the zone the model holds rigid around a bolt.

    Added after the results had been read, from the parameters of the runs alone. The plan sets the inside radius
    to one and a half sheet thicknesses and does not look at the room that leaves beside the bolts.
    """
    fine = list(plan["mesh"]["levels"])[-1]
    out = {}
    for variant, v in plan["variants"].items():
        run = readings["runs"].get(B.run_name(variant, fine))
        if not run:
            continue
        p = run["parameters"]
        bolts = [(p["group_side"] + sx * span / 2, p["group_up"] + sy * p["bolt_rows"] / 2)
                 for sy, span in ((1, p["bolt_upper"]), (-1, p["bolt_lower"])) for sx in (-1, 1)]
        if any(abs(cx) > p["pad_half_length"] - p["pad_blend"] for cx, _ in bolts):
            raise SystemExit(f"{variant}: a bolt sits beside the rounded part of the outline; the flat seat is not written for that")
        outline = min(p["pad_height"] / 2 - abs(cy - p["group_up"]) for _, cy in bolts)
        bend = outline - (p["t"] / 2 + v["inside_radius"])
        zone = p["washer"] / 2 + 2 * p["t"]
        entry = {"t_mm": p["t"], "inside_radius_mm": v["inside_radius"], "from_a_bolt_centre_to_the_outline_mm": sig(outline),
                 "flat_web_from_a_bolt_centre_to_the_nearest_bend_mm": sig(bend),
                 "held_rigid_within_mm": p["washer"] / 2,
                 "rigid_zone_reaches_into_a_bend_by_mm": sig(max(0.0, p["washer"] / 2 - bend)),
                 "left_out_within_mm": zone,
                 "left_out_zone_reaches_past_the_start_of_a_bend_by_mm": sig(max(0.0, zone - bend)),
                 "left_out_zone_reaches_past_the_outline_by_mm": sig(max(0.0, zone - outline))}
        if out.setdefault(f"t{p['t']:g}", entry) != entry:
            raise SystemExit(f"{variant}: the flat seat differs between two candidates of one sheet thickness")
    return out


def seat_text(seat: dict) -> tuple[str, bool]:
    """The flat seat in words, and whether a rigid zone reaches into a bend."""
    tight = [entry for entry in seat.values() if entry["rigid_zone_reaches_into_a_bend_by_mm"] > 0]
    text = ("From a bolt centre to where the nearest bend begins there are "
            + ", ".join(f"{entry['flat_web_from_a_bolt_centre_to_the_nearest_bend_mm']:g} mm" for entry in seat.values())
            + " of flat web (for " + ", ".join(f"{entry['t_mm']:g}" for entry in seat.values()) + " mm sheet). "
            + (" ".join(f"In {entry['t_mm']:g} mm sheet that is less than the {entry['held_rigid_within_mm']:g} mm the model "
                        f"holds rigid around a bolt: the rigid zone reaches up to "
                        f"{entry['rigid_zone_reaches_into_a_bend_by_mm']:g} mm into the bends, and a washer of "
                        f"{2 * entry['held_rigid_within_mm']:g} mm has no flat seat." for entry in tight)
               if tight else "That is more than the model holds rigid around a bolt."))
    return text, bool(tight)


def zone_text(seat: dict) -> str:
    """How far the zone left out around a washer reaches over the bends beside the bolts, in words."""
    over = [entry for entry in seat.values() if entry["left_out_zone_reaches_past_the_start_of_a_bend_by_mm"] > 0]
    if not over:
        return "The zone left out around a washer ends before the nearest bend begins."
    past = [entry for entry in over if entry["left_out_zone_reaches_past_the_outline_by_mm"] > 0]
    return ("The zone left out around a washer is wider than that flat web: it reaches "
            + ", ".join(f"{entry['left_out_zone_reaches_past_the_start_of_a_bend_by_mm']:g} mm" for entry in over)
            + " past the start of the nearest bend (for " + ", ".join(f"{entry['t_mm']:g}" for entry in over) + " mm sheet)"
            + "".join(f", and in {entry['t_mm']:g} mm sheet {entry['left_out_zone_reaches_past_the_outline_by_mm']:g} mm past "
                      "the outline" for entry in past)
            + ". The nodes of a bend inside it are left out down to one sheet thickness below the middle of the web, and are "
              "read below that.")


def moved(entry: dict) -> str:
    """The change of a value between the two mesh levels in per cent, from the two values and not from a rounded change."""
    return pct(B.change(entry["coarse_MPa"], entry["fine_MPa"]))


def half_way(value: float, figures: int = 3) -> bool:
    """Whether a kept value sits exactly half-way between two numbers of that many figures.

    The readings hold six figures of a stress. Printed to three, such a value may be one off in its last figure
    against the value the solver gave, which is not kept.
    """
    digits = f"{abs(value):.15e}".split("e")[0].replace(".", "").rstrip("0")
    return len(digits) == figures + 1 and digits[-1] == "5"


def where(entry: dict | None, t: float, depth: float, line: dict) -> str:
    """Where a value sits, in the words of the reader of the bend-radius study, with every number as it is stored."""
    if not entry:
        return "—"
    x, y, z = entry["at_flat_mm"]
    pad, end = line["pad_half_length_mm"], line["sheet_half_length_mm"]
    side = "upper" if y > line["at_the_pad_mm"] * min(1.0, max(0.0, (end - abs(x)) / (end - pad))) else "lower"
    if entry["region"] == "bend":
        through = entry["bend_depth"]
        face = ("inside surface" if through <= 0.05 else "outside surface" if through >= 0.95
                else f"{100 * through:.1f} % through the sheet")
        return f"{side} bend, {face}, {entry['bend_angle_deg']:g}° from the web"
    if entry["region"] == "edge":
        across = entry["across_mm"]
        face = "inner face" if across >= t / 2 - 0.05 else "outer face" if across <= -t / 2 + 0.05 else "inside the sheet"
        down = "at its free edge" if z <= -depth + 0.05 else f"{-z:g} mm below the middle of the web"
        return f"{side} folded edge, {face}, {down}"
    face = "inner face" if z <= -t / 2 + 0.05 else "outer face" if z >= t / 2 - 0.05 else "inside the sheet"
    return f"web, {face}, {abs(entry['across_mm']):g} mm inside the {side} outline"


def build(plan: dict, runs_doc: dict, readings: dict, strip: dict, loads: dict, criteria: dict, bend_runs: dict,
          bend_readings: dict, hashes: dict, beside: dict) -> tuple[dict, dict]:
    """The summary that is committed, and the values per station it is drawn from (rebuilt, not committed)."""
    records = {record["name"]: record for record in runs_doc["runs"]}
    stamp = runs_doc["stamp"]
    strips = strip_block(strip, plan)
    quoted = {f"{v['inside_radius']:g}": strips["met"][f"t{v['t']:g}"] for v in plan["variants"].values()}
    conv = B.convergence(plan, records, readings, quoted)
    detail = B.load_cases(plan, loads, criteria, records, readings, conv, quoted, NO_SHELL)
    cases = case_table(plan, loads, detail, records)
    levels = list(plan["mesh"]["levels"])
    density = plan["model"]["material"]["density_kg_m3"]
    masses = {variant: sig(records[f"{variant}__{levels[-1]}"]["volume_drawn_mm3"] * density * 1e-9, KEPT)
              for variant in plan["variants"] if records.get(f"{variant}__{levels[-1]}", {}).get("status") == "ok"}
    candidates = candidates_block(plan, cases, strips, conv, masses)
    p = next((run["parameters"] for run in readings["runs"].values() if run), None)
    summary = {
        "schema": "993-eng-carrier-steel-concept-sizing-summary/1",
        "generated_by": "parts/993-eng-carrier-0001/source/steel-concept-sizing-20261231/summarise.py",
        "part_id": plan["part_id"], "part_number": plan["part_number"], "safety_class": plan["safety_class"],
        "catalogue_status": plan["catalogue_status"],
        "what_this_is": "Concept study on assumed and photo-estimated interfaces; sheet thickness, edge depth and inside "
                        "radius are choices of the concept. No fit, strength, fatigue or manufacturing claim",
        "physical_validation": False, "strength_pass": None, "manufacturing_authorized": False,
        "plan_sha256": stamp["plan_sha256"], "plan_is_the_file_as_it_is": stamp["plan_sha256"] == hashes["plan.json"],
        "solver": stamp["solver"], "mesher": stamp["mesher"], "sources_sha256": stamp["sources_sha256"],
        "sources_are_the_files_as_they_are": {name: digest == hashes.get(name)
                                              for name, digest in stamp["sources_sha256"].items()},
        "reader_of_the_bend_radius_study_sha256": hashes["bend_reader"],
        "candidates_tag": plan["candidates_tag"], "inside_radius_tag": plan["inside_radius_tag"],
        "left_out": p and {"bracket_rigid_within_mm": p["washer"] / 2,
                           "under_washers_within_mm": {f"t{t:g}": p["washer"] / 2 + 2 * t
                                                       for t in sorted({v["t"] for v in plan["variants"].values()})},
                           "under_washers_no_deeper_than": "one sheet thickness below the mid-plane of the web",
                           "at_the_ends_mm": p["joint_strip"] + 10.0, "arms_rigid_over_the_last_mm": p["joint_strip"]},
        "middle_line": p and {"at_the_pad_mm": p["group_up"], "pad_half_length_mm": p["pad_half_length"],
                              "sheet_half_length_mm": p["x_end"]},
        "runs": runs_block(plan, runs_doc, readings), "bent_strip": strips,
        "bent_strip_ran_with_the_stamp_of_the_runs": strip["stamp"] == stamp,
        "convergence": convergence_block(plan, conv, records),
        "candidates": candidates, "lightest": lightest_block(candidates),
        "load_cases": cases,
        "thickness_and_depth": scaling_block(plan, conv, records),
        "bend_radius_study": repeat_block(plan, records, readings, bend_runs, bend_readings, hashes),
        "field": field_block(plan, conv, readings, beside),
        "field_under_load_cases": case_field_block(plan, loads, detail, readings, cases, beside),
        "flat_seat": seat_block(plan, readings),
    }
    return summary, {"convergence": conv, "load_cases": detail}


def current_hashes() -> dict:
    out = {"plan.json": sha256(HERE / "plan.json"), "sizing_model.py": sha256(HERE / "sizing_model.py"),
           "bend_reader": sha256(BEND / "summarise.py"), "bend_runs": sha256(BEND / "results/runs.json"),
           "bend_readings": sha256(BEND / "results/readings.json")}
    out.update({name: sha256(folder / name) for name, folder in REUSED.items()})
    return out


def committed_readings(plan: dict) -> dict:
    """The readings of the two levels as one table of runs."""
    runs = {}
    for level in plan["mesh"]["levels"]:
        runs.update(load(readings_file(level))["runs"])
    return {"runs": runs}


def from_committed() -> tuple[dict, str]:
    """Summary and page rebuilt from the committed files alone: no solver, no stress field, no extra package."""
    plan, loads = load(HERE / "plan.json"), load(BASE / "loads-v2.json")
    summary, detail = build(plan, load(RESULTS / "runs.json"), committed_readings(plan), load(RESULTS / "strip-check.json"),
                            loads, load(ROOT / CRITERIA), load(BEND / "results/runs.json"),
                            load(BEND / "results/readings.json"), current_hashes(), load(beside_file()))
    return summary, page(summary, detail, plan, loads)


# --- the page ---------------------------------------------------------------------------------

def tag(plan: dict, variant: str) -> str:
    v = plan["variants"][variant]
    return f"{v['t']:g}/{v['edge_depth']:g}"


def names(plan: dict, variants: list) -> str:
    return ", ".join(tag(plan, variant) for variant in variants) if variants else "none"


def case_text(name: str) -> str:
    return name.replace("_", " ")


def page(summary: dict, detail: dict, plan: dict, loads: dict) -> str:
    runs, strips, cands, cases = summary["runs"], summary["bent_strip"], summary["candidates"], summary["load_cases"]
    conv, state = detail["convergence"], summary["convergence"]
    if not all(strips["met"].values()):
        # The tables would still print the values in the bends of that thickness. The plan says they are not quoted.
        raise SystemExit("the bent strip missed its limit for a thickness: this page is not written for that case")
    variants = list(plan["variants"])
    done = [variant for variant in variants if state[variant]["complete"]]
    rule = plan["criteria"]["convergence"]
    close_within = pct(rule["station_stress_change_below"], 0)
    limits = cases["limits_MPa"]
    out = ["# Results of the sizing study of the steel concept — 31 December 2026", "",
           "> [!CAUTION]",
           "> Concept study only. No specimen of 993 115 021 53 has been measured, the interfaces are",
           "> assumptions and photo estimates, and sheet thickness, edge depth and inside radius are",
           "> choices of the concept. Nothing below supports fit, strength, fatigue life or manufacture.",
           "> \"Meets the screening\" refers to declared screening limits on a placeholder yield, not to",
           "> design allowables.", "",
           "This page is written by [summarise.py](summarise.py) from [results/runs.json](results/runs.json),",
           "the readings of the two mesh levels ([coarse](results/readings-coarse.json), [fine](results/readings-fine.json))",
           "and [results/strip-check.json](results/strip-check.json).",
           f"The plan was frozen first: [plan.json](plan.json), SHA-256 `{summary['plan_sha256']}`.",
           "The stresses were read after the runs, by that script and by the rules of the plan.", "",
           "A candidate is named by its sheet thickness and the depth of its folded edges, in mm: 4/50 is 4 mm sheet",
           "with edges 50 mm deep, measured from the middle of the web. The inside radius of the bends is one and a",
           "half sheet thicknesses. Stresses are von Mises stresses in MPa. Positions are those before the bar is bent.", "",
           f"- {B.NOT_CONVERGED} the value changed by {pct(rule['station_stress_change_below'], 0)} or more from the coarse to "
           "the fine level: reported, not compared with anything.",
           f"- {B.POOR} the value was read at a node of an element of poor quality (below 0.1).", ""]

    in_short = len(out)         # the section "In short" is written last and put here

    # Verdicts
    out += ["## Which candidates meet the screening", "",
            f"A candidate meets the screening at a load level when every comparison of the plan comes out below its limit: the "
            f"largest converged station value of every service case against {limits['service']:g} MPa and of every abuse case "
            f"against {limits['abuse']:g} MPa, and the travel of the bracket in every service case against "
            f"{cases['displacement_limit_mm']:g} mm.",
            "It is undecided when nothing is above a limit but a station value that is not converged is, when no station value "
            "of a case or the travel of the bracket in a service case is converged, or when one of its runs failed.",
            "The last column of each load level gives the comparison nearest to its limit, or furthest above it: the stress "
            "over its limit, the load case and where the value sits.", ""]
    rows = []
    for variant in variants:
        entry = cands[variant]
        row = [tag(plan, variant), f"{entry['t_mm']:g}", f"{entry['edge_depth_mm']:g}", f"{entry['inside_radius_mm']:g}",
               num(entry["mass_kg"])]
        for bound in BOUNDS:
            verdict = entry[bound]
            top = verdict.get("largest_stress_over_its_limit")
            row += [verdict["verdict"] + (f" ({verdict['why']})" if verdict.get("why") else ""),
                    f"{num(top['over_its_limit'])}: {case_text(top['case'])}, {B.station_text(top['station'])}, "
                    f"{B.REGION_TEXT[top['region']]}" if top else "—"]
        rows.append(row)
    out += table(["Candidate", "Sheet, mm", "Edge depth, mm", "Inside radius, mm", "Mass of the sheet, kg",
                  "Nominal load", "Nearest to its limit", "Highest load", "Nearest to its limit"], rows)
    out += ["The mass is the volume of the drawn solid at 7850 kg/m³. Tubes, welds and fasteners are not in it.", ""]
    for bound in BOUNDS:
        best = summary["lightest"][bound]
        out += [f"- At the {B.BOUND_TEXT[bound]} load: meet the screening, lightest first: {names(plan, best['meets'])}; do not meet it: "
                f"{names(plan, best['does_not_meet'])}; undecided: {names(plan, best['undecided'])}. "
                + (f"The lightest that meets it is {tag(plan, best['lightest'])}, {num(best['mass_kg'])} kg."
                   if best["lightest"] else "No candidate meets it.")]
    for bound in BOUNDS:
        lines = []
        for variant in variants:
            verdict = cands[variant][bound]
            if verdict.get("above"):
                lines.append(f"{tag(plan, variant)}: " + ", ".join(
                    f"{case_text(item['case'])} ({item['what']} {num(item['value'])} against {item['limit']:g})"
                    for item in verdict["above"]))
        out += [f"- Above a limit at the {B.BOUND_TEXT[bound]} load: " + ("; ".join(lines) + "." if lines else "nothing.")]
    for bound in BOUNDS:
        lines = []
        for variant in variants:
            verdict = cands[variant][bound]
            if verdict.get("close"):
                lines.append(f"{tag(plan, variant)}: " + ", ".join(
                    f"{case_text(item['case'])} ({item['what']} {num(item['value'])} against {item['limit']:g})"
                    for item in verdict["close"]))
        out += [f"- Within {close_within} of a limit at the {B.BOUND_TEXT[bound]} load, the change allowed between the two "
                "mesh levels: " + ("; ".join(lines) + "." if lines else "nothing.")]
    lines = []
    for variant in variants:
        for bound in BOUNDS:
            verdict = cands[variant][bound]
            if verdict["verdict"] == "undecided" and verdict.get("why"):
                lines.append(f"{tag(plan, variant)}, {B.BOUND_TEXT[bound]} load: {verdict['why']}")
            for item in verdict.get("not_decided", []):
                lines.append(f"{tag(plan, variant)}, {B.BOUND_TEXT[bound]} load, {case_text(item['case'])}: {item['what']}"
                             + (f" ({num(item['value'])} against {item['limit']:g})" if "value" in item else ""))
    out += ["- What leaves a candidate undecided: " + ("; ".join(lines) + "." if lines else "nothing."), ""]

    # What ran
    out += ["## What ran", "",
            f"- {runs['total']} runs with {summary['solver']} on meshes from {summary['mesher']}; {len(runs['failed'])} failed"
            + (f" ({', '.join(runs['failed'])})." if runs["failed"] else "."),
            f"- Largest relative residual of forces and moments: {num(runs['equilibrium']['worst'])} "
            f"(limit {num(runs['equilibrium']['limit'])}): {'met' if runs['equilibrium']['ok'] else 'not met'}.",
            f"- Volume of the mesh before the bar is bent against the drawn solid: within {pct(runs['mesh_volume']['worst'], 3)} "
            f"(limit {pct(runs['mesh_volume']['limit'])}): {'met' if runs['mesh_volume']['ok'] else 'not met'}."]
    ties = [f"{tag(plan, variant)}, {B.UNIT_TEXT[c]}, {B.station_text(station)} ({cell['fine_MPa']:g}, printed as "
            f"{num(cell['fine_MPa'])})" for c in UNIT for station, row in summary["thickness_and_depth"]["cases"][c].items()
            for variant, cell in row.items() if cell and half_way(cell["fine_MPa"])]
    ties += [f"{tag(plan, variant)}, {case_text(name)}, {B.BOUND_TEXT[bound]} load ({cell['von_mises_MPa']:g}, printed as "
             f"{num(cell['von_mises_MPa'])})" for name, row in cases["cases"].items() for bound in BOUNDS
             for variant, cell in row[bound].items() if cell and cell["von_mises_MPa"] and half_way(cell["von_mises_MPa"])]
    ties += [f"{tag(plan, variant)}, {B.UNIT_TEXT[c]}, largest in the field ({entry[c]['fine_MPa']:g}, printed as "
             f"{num(entry[c]['fine_MPa'])})" for variant, entry in summary["field"].items() if entry for c in UNIT
             if half_way(entry[c]["fine_MPa"])]
    ties += [f"{tag(plan, variant)}, {case_text(name)}, {B.BOUND_TEXT[bound]} load, largest in the field ({cell['fine_MPa']:g}, "
             f"printed as {num(cell['fine_MPa'])})" for name, row in summary["field_under_load_cases"]["cases"].items()
             for bound in BOUNDS for variant, cell in row[bound].items() if cell and half_way(cell["fine_MPa"])]
    out += ["- Numbers are rounded once. The readings hold six figures of every stress, the summary keeps nine figures of what "
            "it derives, and this page prints from those. "
            + (f"{len(ties)} of the stresses in the tables below "
               f"{'sits' if len(ties) == 1 else 'sit'} exactly half-way between two numbers of three figures at the six figures "
               f"kept, so that the last figure printed may be one off: {'; '.join(ties)}." if ties else
               "None of the stresses in the tables below sits exactly half-way between two numbers of three figures at the six "
               "figures kept."), ""]
    rows = []
    for row in runs["rows"]:
        if row["status"] != "ok":
            rows.append([f"{tag(plan, row['variant'])}, {row['level']}", "failed"] + ["—"] * 7)
            continue
        rows.append([f"{tag(plan, row['variant'])}, {row['level']}", f"{row['size_mm']:g} / {row['bend_size_mm']:g}",
                     f"{row['nodes']:,}", f"{row['elements']:,}", num(row["min_element_quality_sicn"], 2),
                     str(row["elements_below_quality"]), pct(row["mesh_volume_gap"], 3), num(row["balance"], 2),
                     f"{row['solve_s']:.0f}"])
    out += table(["Run (candidate, level)", "Size / size in the bends, mm", "Nodes", "Elements", "Worst element quality",
                  "Elements below 0.1", "Mesh volume against the drawn solid", "Balance of forces", "Solver time, s"], rows)

    # Checks
    out += ["## Independent checks", "", "Reactions and the moment the bracket must hold, from statics, against every run:", ""]
    out += table(["Quantity", "Statics", "Runs", "Largest relative gap"],
                 [[row["quantity"], num(row["statics"], 6), str(row["runs"]), num(row["largest_relative_gap"], 3)]
                  for row in runs["statics"]])
    out += ["Bent strip against the exact solution for a curved bar in pure bending, for each sheet thickness with its inside "
            "radius and its two sizes in the bend.",
            "Mean von Mises stress on the inside surface between 30 and 60 degrees of the bend, over the exact value there:", ""]
    out += table(["Sheet, mm", "Inside radius, mm", "Size in the bend, mm", "Level", "Nodes",
                  "Exact inside stress over a straight beam", "Mean over exact (lowest to highest node)",
                  "Outside surface, mean over exact"],
                 [[f"{row['t_mm']:g}", f"{row['inside_radius_mm']:g}", f"{row['bend_size_mm']:g}", row["level"], f"{row['nodes']:,}",
                   num(row["exact_inside_over_straight_beam"]),
                   f"{row['inside_mean']:.3f} ({row['inside_min']:.3f} to {row['inside_max']:.3f})",
                   f"{row['outside_mean']:.3f}"] for row in strips["rows"]])
    judged = [row for row in strips["rows"] if row["level"] == strips["judged_at_level"]]
    low = [1 - row["inside_mean"] for row in judged]
    out += [f"The limit of the plan is {pct(strips['limit'], 0)} on that mean at the {strips['judged_at_level']} level. "
            + " ".join(f"{float(key[1:]):g} mm sheet: {'met' if ok else 'not met'}." for key, ok in strips["met"].items()), ""]

    # Convergence
    out += ["## Convergence from the coarse to the fine level", "",
            f"Travel of the bracket per unit load at the fine level, with its change from the coarse level "
            f"(limit on the change {pct(rule['compliance_change_below'], 0)}). In mm per N, or in rad per N·mm for the couple:", ""]
    out += table(["Candidate"] + [B.UNIT_TEXT[c] for c in UNIT],
                 [[tag(plan, variant)] + [f"{num(state[variant]['travel'][c]['per_unit_load'][-1], 4)} "
                                          f"({pct(state[variant]['travel'][c]['change'], 2)})"
                                          + ("" if state[variant]["travel"][c]["converged"] else " " + B.NOT_CONVERGED)
                                          for c in UNIT] for variant in done])
    stations_total = sum(state[variant]["station_values"] for variant in done)
    stations_ok = sum(state[variant]["station_values_converged"] for variant in done)
    regions_total = sum(state[variant]["region_values"] for variant in done)
    regions_ok = sum(state[variant]["region_values_converged"] for variant in done)
    missed = [f"{tag(plan, variant)}, {B.UNIT_TEXT[item['unit_load']]}, {B.station_text(item['station'])} ({moved(item)})"
              for variant in done for item in state[variant]["not_converged"]]
    loose_parts = [(f"{tag(plan, variant)}, {B.UNIT_TEXT[item['unit_load']]}, {B.station_text(item['station'])}",
                    f"{B.REGION_TEXT[item['region']]} ({num(item['fine_MPa'])} MPa, changed by {moved(item)})",
                    item["the_station_value_of_its_strip"])
                   for variant in done for item in state[variant]["region_values_not_converged"]]
    tops = [f"{place}: at the coarse level the largest value of the strip sat in the "
            f"{B.REGION_TEXT[top['region_at_the_coarse_level']]}, {num(top['coarse_MPa'])} MPa, so the station value changed by "
            f"{moved(top)} and counts as {'converged' if top['converged'] else 'not converged'}"
            for place, _, top in loose_parts if top]
    out += [f"- Station values per unit load: {stations_ok} of {stations_total} changed by less than "
            f"{pct(rule['station_stress_change_below'], 0)}." + (f" Not converged: {'; '.join(missed)}." if missed else ""),
            f"- Values per part of a strip (flat web, bend, folded edge): {regions_ok} of {regions_total} changed by less than "
            f"{pct(rule['station_stress_change_below'], 0)}."
            + (" Not converged: " + "; ".join(f"{place}, {text}" for place, text, _ in loose_parts) + "."
               + (" None of them is the station value of its strip: in each of these strips another part holds the larger "
                  "stress." if not tops else
                  f" {len(tops)} of them {'is' if len(tops) == 1 else 'are'} the station value of its strip at the fine level. "
                  + "; ".join(tops) + "."
                  + (" In the other strips another part holds the larger stress." if len(tops) < len(loose_parts) else ""))
               if loose_parts else "")
            + " The values per part are in the two files of readings; this page gives the station values.", ""]

    # Load cases
    out += ["## Load cases against the screening limits", "",
            "The load cases of the study of 30 December ([loads-v2.json](../steel-concept-20261230/loads-v2.json)), combined from "
            "the stress fields of the unit loads at every node.",
            f"Each cell is the largest station value of the case that changed by less than {pct(rule['station_stress_change_below'], 0)} "
            "from the coarse to the fine level. A value above its limit is in bold.", ""]
    for bound in BOUNDS:
        rows = []
        for case in loads["cases"]:
            row = cases["cases"][case["name"]]
            line = [case_text(case["name"]), row["tier"], num(row["limit_MPa"])]
            for variant in variants:
                cell = row[bound][variant]
                if not cell or cell["von_mises_MPa"] is None:
                    line.append("—")
                    continue
                text = num(cell["von_mises_MPa"]) + (" " + B.POOR if cell["at_poor_element"] else "")
                line.append(f"**{text}**" if cell["verdict"] == "above" else text)
            rows.append(line)
        out += [f"### {B.BOUND_TEXT[bound].capitalize()} load", ""]
        out += table(["Case", "Tier", "Limit, MPa"] + [tag(plan, variant) for variant in variants], rows)
    larger = []
    for case in loads["cases"]:
        for bound in BOUNDS:
            for variant in variants:
                cell = cases["cases"][case["name"]][bound][variant]
                more = cell and cell.get("larger_value_not_compared")
                if more:
                    larger.append(f"{tag(plan, variant)}, {case_text(case['name'])}, {B.BOUND_TEXT[bound]} load "
                                  f"({num(more['von_mises_MPa'])} MPa at {B.station_text(more['station'])}, changed by "
                                  f"{pct(more['change'])})")
    out += ["- Cases in which a station value larger than the one in the table is not compared, because it changed by "
            f"{pct(rule['station_stress_change_below'], 0)} or more between the levels: " + ("; ".join(larger) + "." if larger else "none."), ""]
    out += [f"Travel of the bracket in mm at the nominal / the highest load (limit {cases['displacement_limit_mm']:g} mm for a "
            "service case; a value above it is in bold):", ""]
    rows = []
    for case in loads["cases"]:
        row = cases["cases"][case["name"]]
        line = [case_text(case["name"]), row["tier"]]
        for variant in variants:
            cells = [row[bound][variant] for bound in BOUNDS]
            if not all(cells):
                line.append("—")
                continue
            line.append(" / ".join(f"**{num(cell['bracket_travel_mm'])}**" if cell["travel_verdict"] == "above"
                                   else num(cell["bracket_travel_mm"]) for cell in cells))
        rows.append(line)
    out += table(["Case", "Tier"] + [tag(plan, variant) for variant in variants], rows)

    # Thickness and depth
    scale = summary["thickness_and_depth"]
    out += ["## Thickness and depth", "",
            f"Station value per unit load at the fine level and, in brackets, its ratio to that of {tag(plan, scale['reference'])}. "
            "A ratio is given when both values are converged. Reported; no threshold is set on these ratios.", ""]
    for c in UNIT:
        rows = []
        for station, row in scale["cases"][c].items():
            line = [B.station_text(station)]
            for variant in variants:
                cell = row.get(variant)
                if not cell:
                    line.append("—")
                    continue
                text = num(cell["fine_MPa"]) + ("" if cell["converged"] else " " + B.NOT_CONVERGED) \
                    + (" " + B.POOR if cell["at_poor_element"] else "")
                line.append(text + (f" ({num(cell['ratio'])})" if cell["compared"] else ""))
            rows.append(line)
        out += [f"### {B.UNIT_TEXT[c][0].upper() + B.UNIT_TEXT[c][1:]}", ""]
        out += table(["Station"] + [tag(plan, variant) for variant in variants], rows)
    out += ["Where the station value sits (flat web / bend / folded edge), counted over the eight stations:", ""]
    rows = []
    for c in UNIT:
        line = [B.UNIT_TEXT[c]]
        for variant in variants:
            cells = [row[variant] for row in scale["cases"][c].values() if row.get(variant)]
            line.append(" / ".join(str(sum(cell["region"] == name for cell in cells)) for name in REGIONS) if cells else "—")
        rows.append(line)
    out += table(["Unit load"] + [tag(plan, variant) for variant in variants], rows)
    out += [f"Travel of the bracket per unit load as a multiple of that of {tag(plan, scale['reference'])}:", ""]
    out += table(["Unit load"] + [tag(plan, variant) for variant in variants],
                 [[B.UNIT_TEXT[c]] + [num(scale["travel"][c][variant]["ratio"]) if scale["travel"][c].get(variant) else "—"
                                      for variant in variants] for c in UNIT])

    # The reference candidate
    repeat = summary["bend_radius_study"]
    out += ["## The reference candidate against the bend-radius study", "",
            f"{tag(plan, repeat['candidate'])} is built with the settings of the run {repeat['run_of_the_bend_radius_study']} of the "
            "[bend-radius study](../steel-concept-bend-radius-20261231/README.md), by this study's run script.", ""]
    for level, entry in repeat["levels"].items():
        if not entry["compared"]:
            out += [f"- {level.capitalize()} level: not compared."]
            continue
        out += [f"- {level.capitalize()} level: the deck {'has' if entry['same_deck'] else 'does not have'} the SHA-256 recorded for "
                f"that run. Largest difference of a station value per unit load: {pct(entry['largest_difference_of_a_station_value'], 2)}; "
                f"of the travel of the bracket: {pct(entry['largest_difference_of_the_travel'], 2)}."]
    out += [""]

    # Field
    left = summary["left_out"]
    out += ["## Largest stress in the field", "",
            "The largest von Mises stress per unit load at any node that is not left out, at the fine level, with its change from "
            "the coarse level. Reported, not compared with a limit.",
            f"The bracket is rigid within {left['bracket_rigid_within_mm']:g} mm of each bolt centre. Nodes within "
            + ", ".join(f"{value:g} mm" for value in left["under_washers_within_mm"].values())
            + " of a bolt centre (for " + ", ".join(f"{float(key[1:]):g}" for key in left["under_washers_within_mm"])
            + " mm sheet) are left out, but only down to one sheet thickness below the middle of the web."]
    seat, tight = seat_text(summary["flat_seat"])
    out += [seat + (" The plan did not look at this. It was found after the runs, and what it does to the stresses of those "
                    "candidates is not examined ([README.md](README.md), \"Departures and additions\")." if tight else ""),
            zone_text(summary["flat_seat"]), ""]
    rows = []
    for variant in done:
        v = plan["variants"][variant]
        for c in UNIT:
            entry = summary["field"][variant][c]
            rows.append([tag(plan, variant), B.UNIT_TEXT[c], B.value_cell(entry), moved(entry),
                         where(entry, v["t"], v["edge_depth"], summary["middle_line"])
                         + f", {abs(entry['at_flat_mm'][0]):g} mm from the middle of the bar",
                         f"{entry['from_the_nearest_bolt_centre_mm']:g}", f"{-entry['at_flat_mm'][2]:g}"])
    out += table(["Candidate", "Unit load", "MPa", "Change from the coarse level", "Where", "From the nearest bolt centre, mm",
                  "Below the middle of the web, mm"], rows)

    # The same value under the load cases: an addition, the plan reports it per unit load only
    under = summary["field_under_load_cases"]["cases"]
    out += ["### Under the load cases", "",
            "The same value under every load case, at the fine level, for the combination of signs that gives the largest value. "
            "In brackets: that value over the largest converged station value of the same case, which is what the screening "
            "compares.",
            "The plan reports the largest stress in the field per unit load and compares it with nothing. The two tables below "
            "were added after the results had been read ([README.md](README.md), \"Departures and additions\"). No verdict "
            "uses them.", ""]
    for bound in BOUNDS:
        rows = []
        for case in loads["cases"]:
            row = under[case["name"]]
            line = [case_text(case["name"]), row["tier"], num(row["limit_MPa"])]
            for variant in variants:
                cell = row[bound][variant]
                line.append("—" if not cell else B.value_cell(cell) + (f" ({num(cell['over_that_station_value'])})"
                                                                       if cell["over_that_station_value"] else ""))
            rows.append(line)
        out += [f"#### Field at the {B.BOUND_TEXT[bound]} load", ""]
        out += table(["Case", "Tier", "Limit of the tier for a station value, MPa"] + [tag(plan, variant) for variant in variants],
                     rows)
    field_cells = [(variant, case["name"], bound, under[case["name"]][bound][variant]) for case in loads["cases"]
                   for bound in BOUNDS for variant in variants if under[case["name"]][bound][variant]]
    field_ratios = [cell["over_that_station_value"] for _, _, _, cell in field_cells
                    if cell["over_that_station_value"] and B.usable(cell)]
    in_bend = [cell for _, _, _, cell in field_cells if cell["region"] == "bend"]
    elsewhere = [sum(cell["region"] == name for _, _, _, cell in field_cells) for name in ("edge", "web")]
    middle = summary["middle_line"]
    reach = middle["sheet_half_length_mm"] - middle["pad_half_length_mm"]
    upper = sum(cell["at_flat_mm"][1] > middle["at_the_pad_mm"]
                * min(1.0, max(0.0, (middle["sheet_half_length_mm"] - abs(cell["at_flat_mm"][0])) / reach)) for cell in in_bend)
    out += [f"- Over the largest converged station value of its case: {num(min(field_ratios))} to {num(max(field_ratios))} "
            f"times, in {len(field_ratios)} converged values." if field_ratios else "- No value is converged.",
            f"- {len(in_bend)} of {len(field_cells)} values sit in a bend"
            + (f" ({upper} of them in the upper one)"
               f", {min(cell['from_the_nearest_bolt_centre_mm'] for cell in in_bend):g} to "
               f"{max(cell['from_the_nearest_bolt_centre_mm'] for cell in in_bend):g} mm from the nearest bolt centre and "
               f"{min(cell['from_the_zone_left_out_around_a_washer_mm'] for cell in in_bend):g} to "
               f"{max(cell['from_the_zone_left_out_around_a_washer_mm'] for cell in in_bend):g} mm from the zone left out "
               "around a washer" if in_bend else "")
            + f"; {elsewhere[0]} sit in a folded edge and {elsewhere[1]} in the flat web."]
    for bound in BOUNDS:
        lines = []
        for variant in variants:
            hits = [f"{case_text(name)} ({num(cell['fine_MPa'])} against {under[name]['limit_MPa']:g})"
                    for other, name, level, cell in field_cells
                    if other == variant and level == bound and cell.get("above_the_limit_of_its_tier")]
            if hits:
                lines.append(f"{tag(plan, variant)}: " + ", ".join(hits))
        out += [f"- Larger than the screening limit of its tier at the {B.BOUND_TEXT[bound]} load: "
                + ("; ".join(lines) + "." if lines else "nothing.")]
    for bound in BOUNDS:
        lines = []
        for variant in variants:
            hits = [case_text(name) for other, name, level, cell in field_cells
                    if other == variant and level == bound and cell.get("above_the_limit_of_its_tier")
                    and cases["cases"][name][bound][variant]["verdict"] == "below"]
            if hits:
                lines.append(f"{tag(plan, variant)}: " + ", ".join(hits))
        out += [f"- Of these, in a case whose largest converged station value is below that limit at the {B.BOUND_TEXT[bound]} "
                "load: " + ("; ".join(lines) + "." if lines else "none.")]
    loose = [f"{tag(plan, variant)}, {case_text(name)}, {B.BOUND_TEXT[bound]} load ({num(cell['fine_MPa'])} MPa, changed by "
             f"{moved(cell)})" for variant, name, bound, cell in field_cells if not cell["converged"]]
    out += [f"- Values that changed by {pct(rule['station_stress_change_below'], 0)} or more between the levels, compared with "
            "nothing: " + ("; ".join(loose) + "." if loose else "none."), ""]

    # What the stress does inside the zone left out beside such a value: looked at after the review of the study
    against = summary["field_under_load_cases"]["against_the_zone_left_out_around_a_washer"]
    reaches = summary["field_under_load_cases"]["reach_mm"]
    out += ["#### Against the zone left out around a washer", "",
            "A value of the two tables that sits in a bend lies next to the zone left out around a washer, beside that zone "
            "or under it: inside its radius around a bolt centre and deeper than one sheet thickness below the middle of the "
            "web.",
            "After the independent review of the study the stress fields of the fine level were opened once more for these "
            "values ([README.md](README.md), \"Departures and additions\"): does a node of the zone carry a larger stress in "
            "the same load case, within " + " or ".join(f"{value:g} mm" for value in reaches) + " of the node of the value, or "
            "anywhere in the parts of the same bend that the zone covers, at every bolt the bend passes? No stress inside the "
            "zone is written down, and no verdict uses the answer.",
            "Where no node of the zone in the same bend does, the value is a largest value of that bend. Where one does, the "
            "bend carries more inside the zone than the value says, and the value stands where the reading stops. The look "
            "within " + " or ".join(f"{value:g} mm" for value in reaches) + " shows only part of that: it can answer no where "
            "a node further along the bend carries more. As in the readings, the nodes on the two lines that bound a bend "
            "belong to the bend; the last column leaves them out.", ""]
    out += table(["Candidate", "Values in a bend", "Of them under the zone", "From the zone, mm"]
                 + [f"A larger stress in the zone within {value:g} mm" for value in reaches]
                 + ["A larger stress in the zone, in the same bend", "The same, without the nodes on the two lines"],
                 [[tag(plan, variant), f"{entry['in_a_bend']} of {entry['values']}",
                   str(entry["of_them_inside_the_radius_of_the_zone"]),
                   " to ".join(f"{value:g}" for value in entry["from_the_zone_mm"]) if entry["from_the_zone_mm"] else "—"]
                  + [str(count) for count in entry["of_them_with_a_larger_stress_in_the_zone_within_reach"]]
                  + [str(entry["of_them_with_a_larger_stress_in_the_zone_in_the_same_bend"]),
                     str(entry["of_them_with_a_larger_stress_in_the_zone_in_the_same_bend_off_its_lines"])]
                  for variant, entry in against.items()])
    stray = [sum(entry["elsewhere_with_a_larger_stress_in_the_zone_within_reach"][k] for entry in against.values())
             for k in range(len(reaches))]
    apart = [sum(entry["elsewhere_with_nodes_of_the_zone_within_reach"][k] for entry in against.values())
             for k in range(len(reaches))]
    bare = [sum(entry["of_them_with_no_node_of_the_zone_within_reach"][k] for entry in against.values())
            for k in range(len(reaches))]
    lone = sum(entry["of_them_with_no_node_of_the_zone_in_the_same_bend"] for entry in against.values())
    further = {variant: entry["of_them_with_one_in_the_same_bend_and_none_within_reach"][-1] for variant, entry in against.items()}
    most = [entry["where_the_zone_carries_most_where_it_carries_more"] for entry in against.values()
            if entry["where_the_zone_carries_most_where_it_carries_more"]]
    rims = [value for item in most for value in item["from_the_rim_of_the_rigid_zone_mm"]]
    at_the_rim = bool(most) and min(rims) >= 0 and all(item["on_the_line_to_the_web"] == item["values"] for item in most)
    out += ["- Of the values in a bend, "
            + "; ".join(f"every one has nodes of the zone within {value:g} mm" if not count else
                        f"{count} {'has' if count == 1 else 'have'} no node of the zone within {value:g} mm, so that the look "
                        f"within {value:g} mm says nothing about {'it' if count == 1 else 'them'}"
                        for count, value in zip(bare, reaches))
            + ("; every one has nodes of the zone in the same bend." if not lone else
               f"; {lone} {'has' if lone == 1 else 'have'} no node of the zone in the same bend, so that the look along the "
               f"bend says nothing about {'it' if lone == 1 else 'them'}."),
            f"- In {sum(further.values())} of the values in a bend no node of the zone within {reaches[-1]:g} mm carries a larger "
            "stress, and one further along the same bend does"
            + (": " + ", ".join(f"{count} in {tag(plan, variant)}" for variant, count in further.items() if count) + "."
               if any(further.values()) else ".")]
    if most:
        out += ["- Where a node of the zone in the same bend carries more, the node of the zone that carries the most lies on "
                f"the line where the bend leaves the web in {sum(item['on_the_line_to_the_web'] for item in most)} of "
                f"{sum(item['values'] for item in most)} values, {min(rims):g} to {max(rims):g} mm from the rim of the zone that "
                "the model holds rigid around the bolt" + (", outside it" if min(rims) >= 0 else " (negative: inside it)")
                + ". What the bend carries there depends on how the bolted joint is idealised."]
    out += ["- Of the values that do not sit in a bend, "
            + (f"none has a node of the zone within {reaches[-1]:g} mm: the look says nothing about them" if not any(apart) else
               " and ".join(f"{count} {'has' if count == 1 else 'have'} a node of the zone with a larger stress within "
                            f"{value:g} mm" for count, value in zip(stray, reaches)) if any(stray) else
               "none has a node of the zone with a larger stress within " + " or ".join(f"{value:g} mm" for value in reaches))
            + ".", ""]

    out += ["## What this does not show", "", plan["limits"], ""]

    # In short
    met = runs["equilibrium"]["ok"] and runs["mesh_volume"]["ok"] and all(strips["met"].values())
    short = ["## In short", "",
             f"- {runs['ok']} of {runs['total']} planned runs ran. The frozen limits on the balance of forces, on the volume of the "
             f"mesh and on the bent strip are {'all met' if met else 'not all met: see the sections below'}: the balance closes "
             f"within {num(runs['equilibrium']['worst'])}, the volume of every mesh is within {pct(runs['mesh_volume']['worst'], 3)} "
             f"of the drawn solid, and the mean stress on the inside surface of the bent strip is {pct(min(low))} to "
             f"{pct(max(low))} below the exact value.",
             f"- {stations_ok} of {stations_total} station values per unit load changed by less than "
             f"{pct(rule['station_stress_change_below'], 0)} from the coarse to the fine level"
             + (f" (not {'; '.join(missed)})." if missed else ".")]
    if not isinstance(missed, list):
        raise SystemExit("the list of station values that did not converge was overwritten: this page would name the wrong things")
    for bound in BOUNDS:
        best = summary["lightest"][bound]
        yes, no, open_ = len(best["meets"]), len(best["does_not_meet"]), len(best["undecided"])
        short.append(
            f"- At the {B.BOUND_TEXT[bound]} load {yes} of {len(variants)} candidates {'meets' if yes == 1 else 'meet'} the screening"
            + (f" (lightest first: {names(plan, best['meets'])})" if yes > 1 else f" ({names(plan, best['meets'])})" if yes else "")
            + f", {no} {'does' if no == 1 else 'do'} not" + (f" ({names(plan, best['does_not_meet'])})" if no else "")
            + f" and {open_} {'is' if open_ == 1 else 'are'} undecided" + (f" ({names(plan, best['undecided'])})" if open_ else "")
            + ". " + (f"The lightest that meets it is {tag(plan, best['lightest'])}: {num(best['mass_kg'])} kg of sheet"
                      + (f", against {num(cands[scale['reference']]['mass_kg'])} kg for {tag(plan, scale['reference'])}."
                         if cands[scale["reference"]]["mass_kg"] and best["lightest"] != scale["reference"] else ".")
                      if best["lightest"] else "No candidate meets it.")
            + (f" Of those that meet it, {names(plan, best['meets_with_a_close_comparison'])} "
               f"{'does' if len(best['meets_with_a_close_comparison']) == 1 else 'do'} so with a comparison within "
               f"{close_within} of its limit." if best["meets_with_a_close_comparison"] else ""))
    top = BOUNDS[-1]
    governing = {}
    for variant in variants:
        item = cands[variant][top].get("largest_stress_over_its_limit")
        if item:
            governing.setdefault(case_text(item["case"]), []).append(tag(plan, variant))
    if governing:
        short.append(f"- At the {B.BOUND_TEXT[top]} load the stress nearest to its limit, or furthest above it, is that of: "
                     + "; ".join(f"{case} ({', '.join(tags)})" for case, tags in governing.items()) + ".")
    for other, what in ((f"t{max(v['t'] for v in plan['variants'].values()):g}_d{plan['variants'][scale['reference']]['edge_depth']:g}",
                         "the thickest sheet with the edges of the reference"),
                        (f"t{plan['variants'][scale['reference']]['t']:g}_d{max(v['edge_depth'] for v in plan['variants'].values()):g}",
                         "the deepest edges with the sheet of the reference")):
        parts = []
        for c in UNIT:
            ratios = [row[other]["ratio"] for row in scale["cases"][c].values() if row.get(other) and row[other]["compared"]]
            if ratios:
                least, most = num(min(ratios)), num(max(ratios))
                parts.append(f"{B.UNIT_TEXT[c]}: {least}" + ("" if least == most else f" to {most}"))
        if parts:
            short.append(f"- Station values of {tag(plan, other)} ({what}) as a multiple of those of "
                         f"{tag(plan, scale['reference'])}: " + "; ".join(parts) + ".")
    decks = [entry["same_deck"] for entry in repeat["levels"].values() if entry["compared"]]
    if decks:
        gaps = [entry["largest_difference_of_a_station_value"] for entry in repeat["levels"].values() if entry["compared"]]
        short.append(f"- {tag(plan, repeat['candidate'])} repeats a run of the bend-radius study: "
                     f"{sum(decks)} of {len(decks)} decks have the SHA-256 recorded there, and "
                     + ("every station value per unit load is the same as in that run." if max(gaps) == 0 else
                        f"no station value per unit load differs by more than {pct(max(gaps), 2)}."))
    peaks = [summary["field"][variant][c] for variant in done for c in UNIT]
    near = [peak["from_the_nearest_bolt_centre_mm"] for peak in peaks if peak["region"] == "bend"]
    marked = sum(peak["at_poor_element"] for peak in peaks)
    for variant in done:
        for c in UNIT:
            for entry in conv[variant]["cases"][c]["stations"].values():
                marked += entry["at_poor_element"] + sum(part["at_poor_element"] for part in entry["regions"].values() if part)
        for row in detail["load_cases"]["variants"][variant]["cases"].values():
            marked += sum(entry["at_poor_element"] for bound in BOUNDS for entry in row[bound]["stations"].values())
    marked += sum(cell["at_poor_element"] for _, _, _, cell in field_cells)
    flagged = [f"{names(plan, hit)} at the {B.BOUND_TEXT[bound]} load" for bound in BOUNDS
               for hit in [[variant for variant in summary["lightest"][bound]["meets"]
                            if any(cell.get("above_the_limit_of_its_tier") for other, _, level, cell in field_cells
                                   if other == variant and level == bound)]] if hit]
    short += [f"- The largest stress in the field sits in a bend in {len(near)} of {len(peaks)} pairs of candidate and unit load"
              + (f", {min(near):g} to {max(near):g} mm from the nearest bolt centre." if near else ".")]
    if field_ratios:
        short += [f"- Under the load cases the largest stress in the field is {num(min(field_ratios))} to "
                  f"{num(max(field_ratios))} times the largest converged station value of its case, which is what the screening "
                  "compares. No verdict uses it. "
                  + ("Of the candidates that meet the screening, " + " and ".join(flagged) + " have such a value above the "
                     "screening limit of its tier in at least one case." if flagged else
                     "No candidate that meets the screening has such a value above the screening limit of its tier.")]
    by_sheet, off_lines = {}, {}
    for variant, entry in against.items():
        sheet = plan["variants"][variant]["t"]
        off_lines[sheet] = (off_lines.get(sheet, 0)
                            + entry["of_them_with_a_larger_stress_in_the_zone_in_the_same_bend_off_its_lines"])
        total = by_sheet.setdefault(sheet, [0] * (2 + len(reaches)))
        total[0] += entry["in_a_bend"]
        for k, count in enumerate(entry["of_them_with_a_larger_stress_in_the_zone_within_reach"]):
            total[k + 1] += count
        total[-1] += entry["of_them_with_a_larger_stress_in_the_zone_in_the_same_bend"]
    if any(total[0] for total in by_sheet.values()):
        # The look along the bend first: a look within a reach can answer no where the bend carries more further along.
        counts = [f"{total[-1]} of {total[0]}" + (" such values" if k == 0 else "") + f" in {t:g} mm sheet"
                  for k, (t, total) in enumerate(by_sheet.items())]
        short += ["- Where that value sits in a bend it lies next to the zone left out around a washer. A node of that zone "
                  "in the same bend carries a larger stress in "
                  + (", ".join(counts[:-1]) + " and " + counts[-1] if len(counts) > 1 else counts[0])
                  + " (" + "; ".join(f"within {value:g} mm of the value: "
                                     + ", ".join(str(total[k + 1]) for total in by_sheet.values())
                                     for k, value in reversed(list(enumerate(reaches)))) + ")"
                  + ". Where none does, the value is a largest value of that bend. Where one does, the bend carries more "
                    "inside the zone than the value says"
                  + (", most of all next to the rim that the model holds rigid around the bolt" if at_the_rim else "")
                  + ", and the value stands where the reading stops. Without the nodes on the two lines that bound a bend: "
                  + ", ".join(str(off_lines[sheet]) for sheet in by_sheet) + "."]
    short += [f"- {seat}" + (" What that does to the stresses of those candidates is not examined." if tight else "")]
    short += [f"- {marked} of the values read (station, region, field and load-case values) sit at a node of an element of "
              "poor quality.", ""]
    out[in_short:in_short] = short
    return "\n".join(out)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--work", type=Path, help="private run area of sizing_model.py: runs.json and one folder per run")
    parser.add_argument("--strip", type=Path, help="strip-check.json written by sizing_model.py --strip")
    parser.add_argument("--beside", action="store_true",
                        help="with --work: leave the readings as committed and only look again beside the washers")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    plan = load(HERE / "plan.json")
    if args.check:
        summary, text = from_committed()
        problems = []
        if text_of(summary) != (RESULTS / "summary.json").read_text(encoding="utf-8"):
            problems.append("results/summary.json does not follow from the committed runs and readings")
        if text != (HERE / "RESULTS.md").read_text(encoding="utf-8"):
            problems.append("RESULTS.md does not follow from the summary")
        readme = (HERE / "README.md").read_text(encoding="utf-8")
        if B.readme_with(readme, text) != readme:
            problems.append("README.md does not carry the list RESULTS.md starts with")
        if not summary["plan_is_the_file_as_it_is"]:
            problems.append("plan.json changed after the runs")
        if not all(summary["sources_are_the_files_as_they_are"].values()):
            problems.append("a source changed after the runs")
        if problems:
            raise SystemExit("; ".join(problems))
        print("summary, page and the list in the README follow from the committed runs and readings")
        return
    if not args.work or not (args.strip or args.beside):
        parser.error("--work with --strip or with --beside, or --check, is required")
    loads = load(BASE / "loads-v2.json")
    if args.beside:
        if text_of(load(args.work / "runs.json"), compact=True) != (RESULTS / "runs.json").read_text(encoding="utf-8"):
            raise SystemExit("the runs of that folder are not the committed ones")
    else:
        runs_doc, readings = read_runs(args.work, plan, loads)
        if runs_doc["stamp"]["plan_sha256"] != sha256(HERE / "plan.json"):
            raise SystemExit("the runs were not made from plan.json as it is")
        RESULTS.mkdir(exist_ok=True)
        (RESULTS / "runs.json").write_text(text_of(runs_doc, compact=True), encoding="utf-8")
        for level, doc in readings.items():
            readings_file(level).write_text(text_of(doc, compact=True), encoding="utf-8")
        (RESULTS / "strip-check.json").write_text(text_of(load(args.strip)), encoding="utf-8")
    beside = read_beside(args.work, plan, loads, committed_readings(plan))
    beside_file().write_text(text_of(beside, compact=True), encoding="utf-8")
    summary, text = from_committed()
    (RESULTS / "summary.json").write_text(text_of(summary), encoding="utf-8")
    (HERE / "RESULTS.md").write_text(text, encoding="utf-8")
    if (HERE / "README.md").exists():
        readme = (HERE / "README.md").read_text(encoding="utf-8")
        (HERE / "README.md").write_text(B.readme_with(readme, text), encoding="utf-8")
    print(f"runs {summary['runs']['total']} ok {summary['runs']['ok']} failed {len(summary['runs']['failed'])}")
    for path in sorted(RESULTS.iterdir()):
        print(path.name, path.stat().st_size, "bytes")


if __name__ == "__main__":
    main()
