#!/usr/bin/env python3
"""Stress reading and tables of the sizing study of the carrier steel concept, by plan.json.

    summarise.py --work WORK/runs --strip WORK/strip/strip-check.json
        read the kept result files of the runs; write results/, RESULTS.md and the list in README.md
    summarise.py --check
        rebuild the summary and the page from results/ and compare them with the committed ones

The run script (sizing_model.py) reads no stress. This script was written after the plan was frozen. It
reads the stresses as the bend-radius study of 31 December does, with the functions of that study's
reader (its summarise.py; the summary records the SHA-256 of that file), and sets them against the
screening limits by the rules of this study's plan. `--work` needs numpy and the result files of the
runs, which stay outside Git. `--check` needs neither.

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


# --- from the committed files alone ------------------------------------------------------------

def strip_block(strip: dict, plan: dict) -> dict:
    """The bent strip at every sheet thickness and both bend sizes (plan.json, criteria.bent_strip)."""
    rule = plan["criteria"]["bent_strip"]
    rows, met = [], {}
    for row in strip["rows"]:
        inside, outside = row["inside"]["whole_width"], row["outside"]["whole_width"]
        rows.append({"t_mm": row["t_mm"], "inside_radius_mm": row["inside_radius_mm"], "bend_size_mm": row["bend_size_mm"],
                     "level": row["level"], "nodes": row["nodes"],
                     "min_element_quality_sicn": sig(row["min_element_quality_sicn"], 3),
                     "exact_inside_over_straight_beam": sig(row["inside"]["exact_over_straight_beam"], 4),
                     "inside_mean": sig(inside["mean"], 4), "inside_min": sig(inside["min"], 4),
                     "inside_max": sig(inside["max"], 4), "inside_nodes": inside["nodes"],
                     "outside_mean": sig(outside["mean"], 4),
                     "legs": [sig(v, 4) for v in row["leg_surface_over_straight_beam"]]})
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
                    "mass_kg": sig(record["volume_drawn_mm3"] * density * 1e-9, 4),
                    "min_element_quality_sicn": sig(record["min_element_quality_sicn"], 3),
                    "elements_below_quality": record["elements_below_quality"],
                    "mesh_volume_gap": sig(gap, 3), "mesh_volume_within": gap <= crit["mesh_volume_within"],
                    "balance": sig(balance, 3), "balance_within": balance <= crit["equilibrium_relative_residual_at_most"],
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


def convergence_block(plan: dict, conv: dict) -> dict:
    """What the page says about convergence; the values themselves follow from the readings."""
    out = {}
    for variant in plan["variants"]:
        state = conv[variant]
        entry = {"complete": state["complete"]}
        if state["complete"]:
            stations = [(c, station, at) for c in UNIT for station, at in state["cases"][c]["stations"].items()]
            parts = [part for _, _, at in stations for part in at["regions"].values() if part]
            entry.update({
                "nodes": state["nodes"],
                "travel": {c: {"per_unit_load": state["cases"][c]["compliance"],
                               "change": state["cases"][c]["compliance_change"],
                               "converged": state["cases"][c]["compliance_converged"]} for c in UNIT},
                "station_values": len(stations), "station_values_converged": sum(at["converged"] for _, _, at in stations),
                "not_converged": [{"unit_load": c, "station": station, "fine_MPa": at["fine_MPa"], "change": at["change"],
                                   "region": at["region"]} for c, station, at in stations if not at["converged"]],
                "region_values": len(parts), "region_values_converged": sum(part["converged"] for part in parts)})
        out[variant] = entry
    return out


def case_table(plan: dict, loads: dict, cases: dict) -> dict:
    """For every load case, load level and candidate: the largest converged station value and the travel of the bracket."""
    limits = cases["limits_MPa"]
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
                cell = {"von_mises_MPa": top.get("von_mises_MPa"), "station": top.get("station"), "region": top.get("region"),
                        "verdict": entry.get("verdict"),
                        "at_poor_element": bool(top and entry["stations"][top["station"]]["at_poor_element"]),
                        "bracket_travel_mm": entry["bracket_travel_mm"], "travel_verdict": entry.get("travel_verdict"),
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
                                         "von_mises_MPa": value, "limit_MPa": limit, "over_its_limit": sig(value / limit, 4)}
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


def scaling_block(plan: dict, conv: dict) -> dict:
    """Station values and travel of every candidate against the reference candidate (comparisons.thickness_and_depth)."""
    base = conv[REFERENCE] if conv[REFERENCE]["complete"] else None
    out = {"reference": REFERENCE, "travel": {}, "cases": {}}
    for c in UNIT:
        out["travel"][c] = {}
        rows = {}
        for variant in plan["variants"]:
            state = conv[variant]
            if not state["complete"]:
                out["travel"][c][variant] = None
                continue
            travel = state["cases"][c]["compliance"][-1]
            out["travel"][c][variant] = {
                "per_unit_load": travel, "converged": state["cases"][c]["compliance_converged"],
                "ratio": sig(travel / base["cases"][c]["compliance"][-1], 4) if base else None}
            for station, at in state["cases"][c]["stations"].items():
                ours = base["cases"][c]["stations"][station] if base else None
                cell = {"fine_MPa": at["fine_MPa"], "region": at["region"], "converged": at["converged"],
                        "at_poor_element": at["at_poor_element"], "compared": B.usable(at) and B.usable(ours)}
                if cell["compared"]:
                    cell["ratio"] = sig(at["fine_MPa"] / ours["fine_MPa"], 4)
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
                          "largest_difference_of_a_station_value": sig(max(stations), 3),
                          "largest_difference_of_the_travel": sig(max(travel), 3)})
        out["levels"][level] = entry
    return out


def field_block(plan: dict, conv: dict) -> dict:
    return {variant: {c: conv[variant]["cases"][c]["field_peak"] for c in UNIT} if conv[variant]["complete"] else None
            for variant in plan["variants"]}


def washer_zone_gap(p: dict, at: list) -> float:
    """Distance from a position to the zone left out around the nearest washer (plan.json, reading.left_out)."""
    beside = B.nearest_bolt(p, at) - (p["washer"] / 2 + 2 * p["t"])
    below = -at[2] - p["t"]
    return math.hypot(max(beside, 0.0), max(below, 0.0))


def case_field_block(plan: dict, loads: dict, detail: dict, readings: dict, cases: dict) -> dict:
    """The largest stress in the field under every load case, beside the station value the screening compares.

    Added after the results had been read (README.md, "Departures and additions"). The plan reports this value per
    unit load and compares it with nothing. Nothing here enters a verdict.
    """
    fine = list(plan["mesh"]["levels"])[-1]
    out = {"what_this_is": "For every load case, load level and candidate: the largest von Mises stress at any node that is "
                           "not left out, for the combination of signs that gives the largest value at the fine level, beside "
                           "the largest converged station value of the same case. Added after the results had been read. The "
                           "plan compares station values only, and no verdict uses a value of this table",
           "cases": {}}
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
                read = max((entry["field_peak"] for entry in run["cases"][name][bound]), key=lambda peak: peak["von_mises_MPa"])
                cell = dict(block["cases"][name][bound]["field_peak"])
                if cell["fine_MPa"] != read["von_mises_MPa"]:
                    raise SystemExit(f"{variant}, {name}, {bound}: the largest stress in the field is not the one of the readings")
                station = cases["cases"][name][bound][variant]["von_mises_MPa"]
                cell.update({"at_flat_mm": read["at_flat_mm"],
                             "from_the_nearest_bolt_centre_mm": round(B.nearest_bolt(run["parameters"], read["at_flat_mm"]), 1),
                             "from_the_zone_left_out_around_a_washer_mm":
                                 round(washer_zone_gap(run["parameters"], read["at_flat_mm"]), 1),
                             "largest_converged_station_value_MPa": station,
                             "over_that_station_value": sig(cell["fine_MPa"] / station, 4) if station else None})
                if row["limit_MPa"] is not None:
                    cell["above_the_limit_of_its_tier"] = B.usable(cell) and cell["fine_MPa"] > row["limit_MPa"]
                cells[variant] = cell
            row[bound] = cells
        out["cases"][name] = row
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
        entry = {"t_mm": p["t"], "inside_radius_mm": v["inside_radius"], "from_a_bolt_centre_to_the_outline_mm": sig(outline),
                 "flat_web_from_a_bolt_centre_to_the_nearest_bend_mm": sig(bend),
                 "held_rigid_within_mm": p["washer"] / 2,
                 "rigid_zone_reaches_into_a_bend_by_mm": sig(max(0.0, p["washer"] / 2 - bend))}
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


def build(plan: dict, runs_doc: dict, readings: dict, strip: dict, loads: dict, criteria: dict, bend_runs: dict,
          bend_readings: dict, hashes: dict) -> tuple[dict, dict]:
    """The summary that is committed, and the values per station it is drawn from (rebuilt, not committed)."""
    records = {record["name"]: record for record in runs_doc["runs"]}
    stamp = runs_doc["stamp"]
    strips = strip_block(strip, plan)
    quoted = {f"{v['inside_radius']:g}": strips["met"][f"t{v['t']:g}"] for v in plan["variants"].values()}
    conv = B.convergence(plan, records, readings, quoted)
    detail = B.load_cases(plan, loads, criteria, records, readings, conv, quoted, NO_SHELL)
    cases = case_table(plan, loads, detail)
    levels = list(plan["mesh"]["levels"])
    density = plan["model"]["material"]["density_kg_m3"]
    masses = {variant: sig(records[f"{variant}__{levels[-1]}"]["volume_drawn_mm3"] * density * 1e-9, 4)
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
        "convergence": convergence_block(plan, conv),
        "candidates": candidates, "lightest": lightest_block(candidates),
        "load_cases": cases,
        "thickness_and_depth": scaling_block(plan, conv),
        "bend_radius_study": repeat_block(plan, records, readings, bend_runs, bend_readings, hashes),
        "field": field_block(plan, conv),
        "field_under_load_cases": case_field_block(plan, loads, detail, readings, cases),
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
                            load(BEND / "results/readings.json"), current_hashes())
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
            "It is undecided when nothing is above a limit but a station value that is not converged is, or when one of its "
            "runs failed.",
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
            f"(limit {pct(runs['mesh_volume']['limit'])}): {'met' if runs['mesh_volume']['ok'] else 'not met'}.", ""]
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
                 [[row["quantity"], num(row["statics"], 6), str(row["runs"]), num(row["largest_relative_gap"], 2)]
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
    missed = [f"{tag(plan, variant)}, {B.UNIT_TEXT[item['unit_load']]}, {B.station_text(item['station'])} ({pct(item['change'])})"
              for variant in done for item in state[variant]["not_converged"]]
    out += [f"- Station values per unit load: {stations_ok} of {stations_total} changed by less than "
            f"{pct(rule['station_stress_change_below'], 0)}." + (f" Not converged: {'; '.join(missed)}." if missed else ""),
            f"- Values per part of a strip (flat web, bend, folded edge): {regions_ok} of {regions_total} changed by less than "
            f"{pct(rule['station_stress_change_below'], 0)}.", ""]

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
                    "candidates is not examined ([README.md](README.md), \"Departures and additions\")." if tight else ""), ""]
    rows = []
    for variant in done:
        v = plan["variants"][variant]
        for c in UNIT:
            entry = summary["field"][variant][c]
            rows.append([tag(plan, variant), B.UNIT_TEXT[c], B.value_cell(entry), pct(entry["change"]),
                         B.where(entry, v["t"], v["edge_depth"], summary["middle_line"])
                         + f", {abs(entry['at_flat_mm'][0]):.0f} mm from the middle of the bar",
                         num(entry["from_the_nearest_bolt_centre_mm"]), f"{-entry['at_flat_mm'][2]:.1f}"])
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
               f", {min(cell['from_the_nearest_bolt_centre_mm'] for cell in in_bend):.0f} to "
               f"{max(cell['from_the_nearest_bolt_centre_mm'] for cell in in_bend):.0f} mm from the nearest bolt centre and "
               f"{num(min(cell['from_the_zone_left_out_around_a_washer_mm'] for cell in in_bend))} to "
               f"{num(max(cell['from_the_zone_left_out_around_a_washer_mm'] for cell in in_bend))} mm from the zone left out "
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
             f"{pct(cell['change'])})" for variant, name, bound, cell in field_cells if not cell["converged"]]
    out += [f"- Values that changed by {pct(rule['station_stress_change_below'], 0)} or more between the levels, compared with "
            "nothing: " + ("; ".join(loose) + "." if loose else "none."), ""]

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
              + (f", {min(near):.0f} to {max(near):.0f} mm from the nearest bolt centre." if near else ".")]
    if field_ratios:
        short += [f"- Under the load cases the largest stress in the field is {num(min(field_ratios))} to "
                  f"{num(max(field_ratios))} times the largest converged station value of its case, which is what the screening "
                  "compares. No verdict uses it. "
                  + ("Of the candidates that meet the screening, " + " and ".join(flagged) + " have such a value above the "
                     "screening limit of its tier in at least one case." if flagged else
                     "No candidate that meets the screening has such a value above the screening limit of its tier.")]
    short += [f"- {seat}" + (" What that does to the stresses of those candidates is not examined." if tight else "")]
    short += [f"- {marked} of the values read (station, region, field and load-case values) sit at a node of an element of "
              "poor quality.", ""]
    out[in_short:in_short] = short
    return "\n".join(out)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--work", type=Path, help="private run area of sizing_model.py: runs.json and one folder per run")
    parser.add_argument("--strip", type=Path, help="strip-check.json written by sizing_model.py --strip")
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
    if not args.work or not args.strip:
        parser.error("--work with --strip, or --check, is required")
    loads = load(BASE / "loads-v2.json")
    runs_doc, readings = read_runs(args.work, plan, loads)
    if runs_doc["stamp"]["plan_sha256"] != sha256(HERE / "plan.json"):
        raise SystemExit("the runs were not made from plan.json as it is")
    RESULTS.mkdir(exist_ok=True)
    (RESULTS / "runs.json").write_text(text_of(runs_doc, compact=True), encoding="utf-8")
    for level, doc in readings.items():
        readings_file(level).write_text(text_of(doc, compact=True), encoding="utf-8")
    (RESULTS / "strip-check.json").write_text(text_of(load(args.strip)), encoding="utf-8")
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
