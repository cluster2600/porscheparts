#!/usr/bin/env python3
"""Read the runs of the pad-height study of 1 January 2027 and write its summary and its page.

    summarise.py --work WORK --strip STRIP.json   read the kept result files under WORK (runs.json and one folder
                                                  per run), copy the records, the readings and the strip check
                                                  into results/, then write results/summary.json and RESULTS.md
    summarise.py --check                          rebuild the summary and the page from the committed files and
                                                  compare them with what is committed

Written after plan.json was frozen. The stresses are read with the functions of the readers of the bend-radius
study and of the sizing study, used as they are: the same regions, strips, rule for the load cases and rule for
a candidate under one joint. What is new here is what the plan adds: one zone around the bolted joint for the
three runs of a candidate, the pad as a fifth reading, the order of the three joints on one mesh, a verdict
across the joints, and the comparisons by pad height, by joint and with the sizing study.

Concept study only. No fit, strength, fatigue or manufacturing claim follows from a number written here.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
SIZING = HERE.parent / "steel-concept-sizing-20261231"
BEND = HERE.parent / "steel-concept-bend-radius-20261231"
BASE = HERE.parent / "steel-concept-20261230"
RESULTS = HERE / "results"
CRITERIA = "parts/993-eng-carrier-0001/evidence/acceptance-criteria.json"
GENERATED_BY = "parts/993-eng-carrier-0001/source/steel-concept-pad-height-20270101/summarise.py"
JOB_SETTINGS = ("name", "variant", "joint", "level", "pad_blend", "t", "edge_depth", "inside_radius", "pad_height",
                "size", "bend_size", "memory_kb")
REUSED = {"bend_model.py": BEND, "strip_check.py": BEND, "shellfe.py": BASE, "carrier_model.py": BASE,
          "solid_check.py": BASE}
JOINT_TEXT = {"hole": "hole walls", "washer": "washers", "face": "bracket face"}
PAD = "pad"                      # the fifth reading, kept as a ninth strip beside the eight of the stations
SAME_AS = {"t4_h95": "t4_d40", "t5_h95": "t5_d40"}      # plan.json, comparisons.sizing_study
VERDICTS = ("meets", "does not meet", "undecided", "depends on the joint")
NOT_CLEAR = "its bends are not clear of the zone around the bolted joint"
# Where a pad value or the largest value of a field sits: the keys the readings give with it.
PLACE = ("at_flat_mm", "from_the_nearest_bolt_centre_mm", "from_the_zone_mm", "below_the_floor_of_the_zone")
# What leaves a comparison open, as the reader of the sizing study words it, and as this plan words it for a station
# and for the pad: the pad is not a station (plan.json, comparisons.under_a_joint).
REASONS = {"a station value that is not converged is above the limit":
               ("a station value is not converged and lies above its limit",
                "the pad value is not converged and lies above its limit"),
           "no station value of the case is converged":
               ("no station value and no pad value of the case is converged",) * 2}
KEPT = 9                         # figures kept of a value the summary derives
TOO_LARGE = 1_000_000            # bytes: a file of a study folder stays below 1 MiB


def module_from(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


Z = module_from(SIZING / "summarise.py", "sizing_summarise")        # the reader of the sizing study
B = Z.B                                                            # the reader of the bend-radius study, as it loads it
UNIT, COMPONENT, BOUNDS, REGIONS = B.UNIT, B.COMPONENT, B.BOUNDS, B.REGIONS
sig, sha256, load, text_of, num, pct, table = B.sig, B.sha256, B.load, B.text_of, B.num, B.pct, B.table


def fingerprint(job: dict, stamp: dict) -> str:
    """As pad_model.fingerprint: SHA-256 of the source hashes, the plan, the tool versions and the settings of one run."""
    payload = {"stamp": stamp, "job": {key: job.get(key) for key in JOB_SETTINGS}}
    return hashlib.sha256(json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def key_of(variant: str, joint: str) -> str:
    return f"{variant}__{joint}"


def joint_plan(plan: dict) -> dict:
    """The plan with one entry per candidate and joint.

    The readers of the earlier studies know one run per variant and level. Here a candidate has three runs per
    level, one per joint, so each candidate under each joint is handed to them as a variant of its own.
    """
    variants = {key_of(variant, joint): dict(v, candidate=variant, joint=joint)
                for variant, v in plan["variants"].items() for joint in plan["joints"]}
    return dict(plan, variants=variants)


def readings_file(joint: str, level: str) -> Path:
    return RESULTS / f"readings-{joint}-{level}.json"


def flat_lists(data, depth: int = 0) -> str:
    """JSON with one key per line and a list of plain values on one line: the summary holds many short lists."""
    pad = " " * depth
    if isinstance(data, dict) and data:
        return "{\n" + ",\n".join(f"{pad} {json.dumps(key, ensure_ascii=False)}: {flat_lists(value, depth + 1)}"
                                  for key, value in data.items()) + "\n" + pad + "}"
    if isinstance(data, list) and any(isinstance(item, (dict, list)) for item in data):
        return "[\n" + ",\n".join(f"{pad} {flat_lists(item, depth + 1)}" for item in data) + "\n" + pad + "]"
    return json.dumps(data, ensure_ascii=False)


def summary_text(summary: dict) -> str:
    return flat_lists(summary) + "\n"


# --- reading the stress fields (needs numpy and the kept result files) ------------------------

def bolt_field_distance(np, model, p: dict, flat):
    """Distance in plan of every node from the quadrilateral through the four bolt centres; zero inside it."""
    upper_left, upper_right, lower_left, lower_right = model.bolt_centres(p)
    ring = np.array([upper_left, upper_right, lower_right, lower_left])         # clockwise, seen from the front
    points = flat[:, :2]
    inside = np.ones(len(points), dtype=bool)
    away = np.full(len(points), np.inf)
    for a, b in zip(ring, np.roll(ring, -1, axis=0)):
        side, rel = b - a, points - a
        inside &= side[0] * rel[:, 1] - side[1] * rel[:, 0] <= 0.0
        along = np.clip(rel @ side / (side @ side), 0.0, 1.0)
        away = np.minimum(away, np.hypot(rel[:, 0] - along * side[0], rel[:, 1] - along * side[1]))
    return np.where(inside, 0.0, away)


def geometry(np, model, flat, p: dict, r_i: float) -> dict:
    """Regions as in the earlier studies; the zone around the bolted joint, the strips and the pad as plan.json says.

    The zone is the same for the three runs of a candidate: nodes within half a washer plus two sheet
    thicknesses, in plan, of the quadrilateral through the four bolt centres, and no deeper than one sheet
    thickness below the mid-plane of the web. The pad is every node nearer to the middle of the bar than the
    strips of the pad edge that is not left out.
    """
    geo = B.geometry(np, model, flat, p, r_i)
    x, z = flat[:, 0], flat[:, 2]
    reach = p["washer"] / 2 + 2 * p["t"]
    away = bolt_field_distance(np, model, p, flat)
    zone = (away <= reach) & (z >= -p["t"])
    ends = np.abs(x) >= p["x_end"] - p["joint_strip"] - 10.0
    admissible = ~(zone | ends)
    stations = model.station_table(p)
    strips = {f"{name}_{label}": np.flatnonzero(admissible & (np.abs(x - sign * xs) <= B.STRIP))
              for name, xs in stations.items() for sign, label in ((-1, "left"), (1, "right"))}
    bound = min(stations.values()) - B.STRIP
    strips[PAD] = np.flatnonzero(admissible & (np.abs(x) < bound))
    bolts = np.min([np.hypot(flat[:, 0] - cx, flat[:, 1] - cy) for cx, cy in model.bolt_centres(p)], axis=0)
    geo.update({"admissible": np.flatnonzero(admissible), "strips": strips,
                "stations_mm": dict(geo["stations_mm"], **{PAD: 0.0}),
                "left_out": {"around_the_bolted_joint": int(zone.sum()), "at_the_ends": int((ends & ~zone).sum())},
                "bend_nodes_in_the_zone": int(((geo["region"] == 1) & zone).sum()),
                "from_the_zone": away - reach, "under_the_floor": (away <= reach) & (z < -p["t"]),
                "from_a_bolt": bolts, "pad_bound_mm": float(bound)})
    return geo


def placed(geo: dict, value: dict | None) -> None:
    """Where a value sits against the bolts and the zone, from its position before that position is rounded."""
    if value:
        i = value["node"] - 1
        value["from_the_nearest_bolt_centre_mm"] = round(float(geo["from_a_bolt"][i]), 2)
        value["from_the_zone_mm"] = round(float(geo["from_the_zone"][i]), 2)
        value["below_the_floor_of_the_zone"] = bool(geo["under_the_floor"][i])


def read_state(np, vm, geo: dict, poor: set, regions: bool) -> dict:
    """As the reader of the bend-radius study reads one stress state, with the pad among the strips."""
    found = B.read_state(np, vm, geo, poor, regions)
    pad = found["stations"][PAD]
    for value in ([pad["value"], *pad["regions"].values()] if regions else [pad]):
        placed(geo, value)
    placed(geo, found["field_peak"])
    return found


def read_runs(work: Path, plan: dict, loads: dict) -> tuple[dict, dict]:
    """runs.json of the private area, and what is read from the kept result files, per joint and mesh level."""
    import numpy as np

    sys.path.insert(0, str(BASE))
    import carrier_model
    import shellfe

    runs_doc = load(work / "runs.json")
    out = {(joint, level): {
        "schema": "993-eng-carrier-steel-concept-pad-height-readings/1", "generated_by": GENERATED_BY + " --work",
        "what_this_is": "Largest von Mises stresses read from the stress fields of the runs of one joint at one mesh "
                        "level, which stay outside Git. Concept study; no fit, strength, fatigue or manufacturing claim",
        "joint": joint, "level": level,
        "rules": {"strip_mm_either_side": B.STRIP, "on_a_line_mm": B.ON_A_LINE,
                  "left_out": "the same nodes under the three joints: nodes within half a washer plus two sheet "
                              "thicknesses, in plan, of the quadrilateral through the four bolt centres and no deeper "
                              "than one sheet thickness below the mid-plane of the web; nodes within the joint strip "
                              "plus 10 mm of an end of the sheet; nothing at a fold",
                  "pad": "the strip called pad holds every node nearer to the middle of the bar than the strips of the "
                         "pad edge that is not left out",
                  "regions": "by the position before the bar is bent: edge = below the axis of the bend; web = further "
                             "inside the outline than that axis; bend = the rest; a node within on_a_line_mm of one of "
                             "the two lines counts as in the bend",
                  "from_the_zone_mm": "distance in plan from the rim of the zone around the bolted joint; not positive "
                                      "for a node that lies under the floor of the zone",
                  "below_the_floor_of_the_zone": "the node lies inside the rim of the zone in plan and deeper than its "
                                                 "floor, one sheet thickness below the mid-plane of the web",
                  "bend_angle_deg": "0 where the bend leaves the web, 90 where it meets the folded edge",
                  "bend_depth": "0 on the inside surface of the bend, 1 on the outside surface"},
        "runs": {}} for level in plan["mesh"]["levels"] for joint in plan["joints"]}
    for record in runs_doc["runs"]:
        name = record["name"]
        doc = out[(record["joint"], record["level"])]
        if record.get("status") != "ok":
            doc["runs"][name] = None
            continue
        p = carrier_model.parameters(pad_blend=record["pad_blend"], t=record["t"], flange=record["edge_depth"],
                                     pad_height=record["pad_height"])
        flat, fields, gap = B.read_fields(np, shellfe, carrier_model.bow, work / name, record, p)
        geo = geometry(np, carrier_model, flat, p, record["inside_radius"])
        worst = max(geo["check"].values())
        if worst > 0.05:
            raise SystemExit(f"{name}: the regions do not follow the drawn solid ({geo['check']})")
        poor = {node for element in record["poor_elements"] for node in element["nodes"]}
        entry = {"result_file_sha256": record["kept"]["result_file_sha256"],
                 "flat_positions_sha256": record["kept"]["flat_positions_sha256"],
                 "positions_agree_within_mm": sig(gap, 3), "parameters": {key: p[key] for key in sorted(p)},
                 "inside_radius_mm": record["inside_radius"], "nodes": int(len(flat)),
                 "nodes_left_out": geo["left_out"], "bend_nodes_in_the_zone": geo["bend_nodes_in_the_zone"],
                 "pad_bound_mm": geo["pad_bound_mm"], "nodes_by_region": geo["by_region"],
                 "regions_off_the_drawn_solid_mm": {key: sig(value, 3) for key, value in geo["check"].items()},
                 "nodes_of_poor_elements": len(poor),
                 "unit": {c: read_state(np, shellfe.von_mises(fields[c]), geo, poor, True) for c in UNIT},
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
                    combinations.append({"signs": signs, **read_state(np, shellfe.von_mises(total), geo, poor, False)})
                entry["cases"][case["name"]][bound] = combinations
        doc["runs"][name] = entry
        print(f"read {name}: {len(flat)} nodes, positions within {gap:.2g} mm, regions within {worst:.2g} mm, "
              f"{geo['bend_nodes_in_the_zone']} bend nodes in the zone", flush=True)
    return runs_doc, out


# --- the summary (plain Python, from the committed files) -------------------------------------

def runs_block(plan: dict, runs_doc: dict, readings: dict) -> dict:
    """Every run with the two checks the plan asks of it; a run that misses one counts as failed."""
    crit, stamp = plan["criteria"], runs_doc["stamp"]
    rows, statics = [], {}
    for record in runs_doc["runs"]:
        row = {"name": record["name"], "variant": record["variant"], "joint": record["joint"], "level": record["level"],
               "t_mm": record["t"], "pad_height_mm": record["pad_height"], "size_mm": record["size"],
               "bend_size_mm": record["bend_size"], "status": record.get("status"),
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
                    "min_element_quality_sicn": sig(record["min_element_quality_sicn"], KEPT),
                    "elements_below_quality": record["elements_below_quality"],
                    "mesh_volume_gap": sig(gap, KEPT), "mesh_volume_within": gap <= crit["mesh_volume_within"],
                    "balance": sig(balance, KEPT), "balance_within": balance <= crit["equilibrium_relative_residual_at_most"],
                    "solve_s": record["solve"]["wall_s"], "deck_sha256": record["solve"]["deck_sha256"],
                    "flat_positions_sha256": record["kept"]["flat_positions_sha256"],
                    "held_nodes": record["rigid_nodes"]["bracket"], "nodes_each_joint_would_hold": record["held_nodes"],
                    "held_nodes_as_counted": record["held_nodes"][record["joint"]] == record["rigid_nodes"]["bracket"],
                    "stress_file_is_the_recorded_one": reading["result_file_sha256"] == record["kept"]["result_file_sha256"]
                    and reading["flat_positions_sha256"] == record["kept"]["flat_positions_sha256"]})
        for line in B.statics_rows(record, reading["parameters"]):
            statics.setdefault(line["quantity"], []).append(line)
        rows.append(row)
    ok = [row for row in rows if row["status"] == "ok"]
    return {"total": len(rows), "ok": len(ok), "failed": [row["name"] for row in rows if row["status"] != "ok"],
            "count_as_failed": [row["name"] for row in ok if not (row["mesh_volume_within"] and row["balance_within"])],
            "rows": rows,
            "equilibrium": {"worst": max((row["balance"] for row in ok), default=None),
                            "limit": crit["equilibrium_relative_residual_at_most"],
                            "ok": bool(ok) and all(row["balance_within"] for row in ok)},
            "mesh_volume": {"worst": max((row["mesh_volume_gap"] for row in ok), default=None),
                            "limit": crit["mesh_volume_within"], "ok": bool(ok) and all(row["mesh_volume_within"] for row in ok)},
            "statics": [{"quantity": q, "statics_of_the_first_run": lines[0]["statics"], "runs": len(lines),
                         "largest_relative_gap": max(line["relative_gap"] for line in lines)} for q, lines in statics.items()]}


def judged(runs_doc: dict, runs: dict) -> dict:
    """The records as the plan judges them: a run that misses the balance of forces or the volume rule counts as failed."""
    bad = set(runs["count_as_failed"])
    return {record["name"]: dict(record, status="counts as failed") if record["name"] in bad else record
            for record in runs_doc["runs"]}


def candidate_masses(plan: dict, records: dict, order: dict) -> dict:
    """Mass of the drawn solid of every candidate, from its runs at the fine level (plan.json, reading.mass)."""
    density = plan["model"]["material"]["density_kg_m3"]
    fine = list(plan["mesh"]["levels"])[-1]
    out = {}
    for variant in plan["variants"]:
        drawn = {record["volume_drawn_mm3"] for record in records.values()
                 if record["variant"] == variant and record["level"] == fine and "volume_drawn_mm3" in record}
        if len(drawn) > 1 and order[variant]["levels"][fine]["one_mesh"]:
            raise SystemExit(f"{variant}: one mesh, and its runs were not drawn alike")
        # Runs of a level that are not on one mesh leave the candidate undecided (criteria.same_mesh).
        out[variant] = sig(max(drawn) * density * 1e-9, KEPT) if drawn else None
    return out


def where_in_the_pad(readings: dict, run: str, case: str, bound: str) -> dict:
    """Where the pad value of a load case sits at the fine level: in the combination of signs that gives the largest one."""
    combinations = readings["runs"][run]["cases"][case][bound]
    top = max(combinations, key=lambda combination: combination["stations"][PAD]["von_mises_MPa"])["stations"][PAD]
    return {key: top[key] for key in PLACE}


def zone_block(plan: dict, readings: dict, order: dict) -> dict:
    """Flat web at the bolts by the drawing, and whether the bends are clear of the zone (plan.json, reading.clear)."""
    levels = list(plan["mesh"]["levels"])
    # The bolt pattern and the washer are those of every candidate: taken from any run that was read.
    common = next((run["parameters"] for run in readings["runs"].values() if run), None)
    out = {}
    for variant, v in plan["variants"].items():
        counts = {}
        for level in levels:
            seen = {run["bend_nodes_in_the_zone"] for joint in plan["joints"]
                    if (run := readings["runs"].get(B.run_name(key_of(variant, joint), level)))}
            if len(seen) > 1 and order[variant]["levels"][level]["one_mesh"]:
                raise SystemExit(f"{variant}, {level}: one mesh, and the zone is not the same under the three joints")
            # Runs of a level that are not on one mesh leave the candidate undecided (criteria.same_mesh); the
            # largest count is kept, so that its bends count as clear only when they are clear in each of its runs.
            counts[level] = max(seen) if seen else None
        entry = {"t_mm": v["t"], "pad_height_mm": v["pad_height"], "bend_nodes_in_the_zone": counts,
                 "clear": None if counts[levels[-1]] is None else counts[levels[-1]] == 0}
        if common:
            flat = (v["pad_height"] - common["bolt_rows"]) / 2 - (v["t"] / 2 + v["inside_radius"])
            reach = common["washer"] / 2 + 2 * v["t"]
            entry.update({"flat_web_at_a_bolt_mm": flat, "washer_radius_mm": common["washer"] / 2,
                          "washer_seats_on_flat_web": flat >= common["washer"] / 2, "zone_reach_mm": reach,
                          "clear_by_the_drawing": flat > reach + B.ON_A_LINE})
        out[variant] = entry
    return out


def reason(item: dict) -> str:
    """Why a comparison is left open, in the words of this plan."""
    said = REASONS.get(item["what"])
    return item["what"] if said is None else said[item.get("station") == PAD]


def order_block(plan: dict, records: dict) -> dict:
    """One mesh for the runs of a candidate at a level, and the order of the three joints on it (plan.json, criteria)."""
    within = plan["criteria"]["joints_order"]["within"]
    out = {}
    for variant in plan["variants"]:
        entry = {"same_mesh": True, "in_order": True, "levels": {}}
        for level in plan["mesh"]["levels"]:
            runs = {joint: records.get(B.run_name(key_of(variant, joint), level)) for joint in plan["joints"]}
            good = [joint for joint in plan["joints"] if runs[joint] and runs[joint].get("status") == "ok"]
            meshes = {(runs[joint]["nodes"], runs[joint]["elements"], runs[joint]["kept"]["flat_positions_sha256"])
                      for joint in good}
            travel = {c: {joint: runs[joint]["cases"][c]["compliance"] for joint in good} for c in UNIT}
            if any(value <= 0 for row in travel.values() for value in row.values()):
                raise SystemExit(f"{variant}, {level}: a travel per unit load is not positive")
            ratios = [travel[c][more] / travel[c][less] for less, more in zip(good, good[1:]) for c in UNIT]
            state = {"runs_that_did_not_fail": good, "one_mesh": len(meshes) <= 1,
                     "largest_ratio_to_the_joint_that_holds_less": sig(max(ratios), KEPT) if ratios else None,
                     "in_order": all(ratio <= 1 + within for ratio in ratios), "travel_per_unit_load": travel}
            entry["levels"][level] = state
            entry["same_mesh"] &= state["one_mesh"]
            entry["in_order"] &= state["in_order"]
        out[variant] = entry
    return out


def verdict_block(plan: dict, under: dict, cases: dict, zone: dict, order: dict, masses: dict, readings: dict) -> dict:
    """The verdict of every candidate under each joint and across the joints (plan.json, comparisons)."""
    fine = list(plan["mesh"]["levels"])[-1]
    out = {}
    for variant, v in plan["variants"].items():
        entry = {"t_mm": v["t"], "pad_height_mm": v["pad_height"], "mass_kg": masses[variant]}
        stop = ("the runs of a level are not on one mesh" if not order[variant]["same_mesh"] else
                "the travel under the three joints is out of order" if not order[variant]["in_order"] else None)
        for bound in BOUNDS:
            joints = {}
            for joint in plan["joints"]:
                key = key_of(variant, joint)
                found = under[key][bound]
                verdict, why = found["verdict"], found.get("why")
                not_decided = [dict(item, what=reason(item)) for item in found.get("not_decided", [])]
                open_ = sorted({item["what"] for item in not_decided})
                if stop:
                    verdict, why = "undecided", stop
                elif why is None and verdict != "does not meet" and not zone[variant]["clear"]:
                    verdict, why = "undecided", "; ".join([NOT_CLEAR] + open_)
                elif why is None and verdict == "undecided":
                    why = "; ".join(open_)
                loose = []
                if verdict == "meets":                  # named, as the plan asks: a value not converged below its limit
                    loose = [{"case": name, "values": row[bound][key]["stations_not_converged"]}
                             for name, row in cases["cases"].items()
                             if row["limit_MPa"] is not None and row[bound][key]["stations_not_converged"]]
                top = found.get("largest_stress_over_its_limit")
                if top:
                    top = dict(top, at_poor_element=cases["cases"][top["case"]][bound][key]["at_poor_element"])
                    if top["station"] == PAD:
                        top.update(where_in_the_pad(readings, B.run_name(key, fine), top["case"], bound))
                joints[joint] = {"verdict": verdict, "why": why, "above": found.get("above", []),
                                 "not_decided": not_decided, "close": found.get("close", []),
                                 "largest_stress_over_its_limit": top, "not_converged_below_its_limit": loose}
            same = {state["verdict"] for state in joints.values()}
            entry[bound] = {"verdict": same.pop() if len(same) == 1 else "depends on the joint", "joints": joints}
        out[variant] = entry
    return out


def lightest_block(plan: dict, candidates: dict) -> dict:
    out = {}
    for bound in BOUNDS:
        groups = {verdict: [variant for variant in plan["variants"] if candidates[variant][bound]["verdict"] == verdict]
                  for verdict in VERDICTS}
        meets = sorted(groups["meets"], key=lambda variant: candidates[variant]["mass_kg"])
        out[bound] = {"meets": meets, "lightest": meets[0] if meets else None,
                      "mass_kg": candidates[meets[0]]["mass_kg"] if meets else None,
                      "meets_with_a_close_comparison": [variant for variant in meets if any(
                          state["close"] for state in candidates[variant][bound]["joints"].values())],
                      "does_not_meet": groups["does not meet"], "undecided": groups["undecided"],
                      "depends_on_the_joint": groups["depends on the joint"]}
    return out


def lowest_pad(plan: dict, variant: str) -> str:
    """The candidate of the same sheet with the lowest pad (plan.json, comparisons.pad_height)."""
    t = plan["variants"][variant]["t"]
    return min((name for name, v in plan["variants"].items() if v["t"] == t),
               key=lambda name: plan["variants"][name]["pad_height"])


def over(value, base):
    return sig(value / base, KEPT) if value is not None and base else None


def pad_height_block(plan: dict, conv: dict, readings: dict, order: dict) -> dict:
    """Converged values per unit load of every candidate over those of the lowest pad of its sheet, under each joint."""
    fine = list(plan["mesh"]["levels"])[-1]
    out = {}
    for joint in plan["joints"]:
        out[joint] = {}
        for c in UNIT:
            stations, largest, travel = {}, {}, {}
            for variant in plan["variants"]:
                state, base = conv[key_of(variant, joint)], conv[key_of(lowest_pad(plan, variant), joint)]
                if not state["complete"]:
                    continue
                read = readings["runs"][B.run_name(key_of(variant, joint), fine)]["unit"][c]["stations"]
                top = None
                for station, at in state["cases"][c]["stations"].items():
                    good = at["fine_MPa"] if B.usable(at) else None
                    ref = base["cases"][c]["stations"][station] if base["complete"] else None
                    cell = {"fine_MPa": at["fine_MPa"], "converged": B.usable(at), "region": at["region"],
                            "at_poor_element": at["at_poor_element"],
                            "over_the_lowest_pad": over(good, ref["fine_MPa"] if ref and B.usable(ref) else None)}
                    if station == PAD:
                        cell.update({key: read[PAD]["value"][key] for key in PLACE})
                    elif good is not None and (top is None or good > top["fine_MPa"]):
                        top = {"station": station, "fine_MPa": good, "region": at["region"],
                               "at_poor_element": at["at_poor_element"]}
                    stations.setdefault(station, {})[variant] = cell
                if top:
                    largest[variant] = top
                travel[variant] = {"per_unit_load": order[variant]["levels"][fine]["travel_per_unit_load"][c][joint],
                                   "converged": state["cases"][c]["compliance_converged"]}
            for variant, top in largest.items():
                ref = largest.get(lowest_pad(plan, variant))
                top["over_the_lowest_pad"] = over(top["fine_MPa"], ref and ref["fine_MPa"])
            for variant, moved in travel.items():
                ref = travel.get(lowest_pad(plan, variant))
                moved["over_the_lowest_pad"] = over(moved["per_unit_load"] if moved["converged"] else None,
                                                    ref and ref["converged"] and ref["per_unit_load"])
            out[joint][c] = {"stations": stations, "largest_station_value": largest, "travel": travel}
    return out


def spread(values: list):
    good = [value for value in values if value is not None]
    return sig(max(good) / min(good), KEPT) if len(good) > 1 and min(good) > 0 else None


def joints_block(plan: dict, loads: dict, conv: dict, detail: dict, records: dict, order: dict) -> dict:
    """Converged values under the three joints and the largest over the smallest of them (plan.json, comparisons.joints)."""
    fine = list(plan["mesh"]["levels"])[-1]
    out = {"order": list(plan["joints"]), "unit": {}, "load_cases": {}}
    for variant in plan["variants"]:
        keys = [key_of(variant, joint) for joint in plan["joints"]]
        states = [conv[key] if conv[key]["complete"] else None for key in keys]
        unit = {}
        for c in UNIT:
            rows = {}
            for station in next((state["cases"][c]["stations"] for state in states if state), {}):
                values = [state["cases"][c]["stations"][station]["fine_MPa"]
                          if state and B.usable(state["cases"][c]["stations"][station]) else None for state in states]
                rows[station] = {"fine_MPa": values, "largest_over_smallest": spread(values)}
            moved = [order[variant]["levels"][fine]["travel_per_unit_load"][c].get(joint)
                     if state and state["cases"][c]["compliance_converged"] else None
                     for joint, state in zip(plan["joints"], states)]
            unit[c] = {"stations": rows, "travel_per_unit_load": moved, "travel_largest_over_smallest": spread(moved)}
        out["unit"][variant] = unit
        blocks = [detail["variants"][key] for key in keys]
        table_ = {}
        for case in loads["cases"]:
            table_[case["name"]] = {}
            for bound in BOUNDS:
                entries = [block["cases"][case["name"]][bound] if block else None for block in blocks]
                rows = {}
                for station in next((entry["stations"] for entry in entries if entry), {}):
                    values = [entry["stations"][station]["fine_MPa"]
                              if entry and B.usable(entry["stations"][station]) else None for entry in entries]
                    rows[station] = {"fine_MPa": values, "largest_over_smallest": spread(values)}
                tops = [(entry.get("largest_converged") or {}) if entry else {} for entry in entries]
                top = [found.get("von_mises_MPa") for found in tops]
                # A value that is not converged is reported, with both levels, and is compared with nothing.
                adrift = [{station: {name: at[name] for name in ("coarse_MPa", "fine_MPa", "region", "at_poor_element")}
                           for station, at in entry["stations"].items() if not at["converged"]} if entry else {}
                          for entry in entries]
                moved = [sig(Z.travel_of(case, bound, records[B.run_name(key, fine)]), KEPT)
                         if entry and entry["travel_converged"] else None for key, entry in zip(keys, entries)]
                # The largest converged value of a joint is not always read at the same place as that of another.
                table_[case["name"]][bound] = {
                    "stations": rows, "largest_converged_MPa": top, "read_at": [found.get("station") for found in tops],
                    "at_poor_element": [bool(found) and entry["stations"][found["station"]]["at_poor_element"]
                                        for found, entry in zip(tops, entries)],
                    "no_converged_value": [bool(entry) and not found for found, entry in zip(tops, entries)],
                    "not_converged": adrift,
                    "largest_over_smallest": spread(top),
                    "bracket_travel_mm": moved, "travel_largest_over_smallest": spread(moved),
                    "travel_not_converged": [bool(entry) and not entry["travel_converged"] for entry in entries]}
        out["load_cases"][variant] = table_
    return out


def sizing_block(plan: dict, records: dict, readings: dict, sizing_runs: dict, sizing_readings: dict) -> dict:
    """Two candidates under the washer joint against the runs of the sizing study they repeat (plan.json, comparisons)."""
    theirs = {record["name"]: record for record in sizing_runs["runs"]}
    out = {}
    for variant, other in SAME_AS.items():
        entry = {"repeats": other, "levels": {}}
        for level in plan["mesh"]["levels"]:
            name, old_name = B.run_name(key_of(variant, "washer"), level), B.run_name(other, level)
            mine, old = records.get(name), theirs.get(old_name)
            read, old_read = readings["runs"].get(name), sizing_readings[level]["runs"].get(old_name)
            if not (mine and old and read and old_read and mine.get("status") == "ok" and old.get("status") == "ok"):
                entry["levels"][level] = None
                continue
            travel = {c: [mine["cases"][c]["compliance"], old["cases"][c]["compliance"]] for c in UNIT}
            values = {c: {station: [read["unit"][c]["stations"][station]["value"], at["value"]]
                          for station, at in old_read["unit"][c]["stations"].items()} for c in UNIT}
            pairs = [pair for row in values.values() for pair in row.values()]
            entry["levels"][level] = {
                "same_node_and_element_counts": (mine["nodes"], mine["elements"]) == (old["nodes"], old["elements"]),
                "same_node_positions": mine["kept"]["flat_positions_sha256"] == old["kept"]["flat_positions_sha256"],
                "same_deck": mine["solve"]["deck_sha256"] == old["solve"]["deck_sha256"],
                "travel_per_unit_load_here_and_there": travel,
                "largest_difference_of_the_travel_per_unit_load": sig(max(abs(a / b - 1) for a, b in travel.values()), KEPT),
                "station_values_per_unit_load": len(pairs),
                "read_at_the_same_nodes": sum(a["node"] == b["node"] for a, b in pairs),
                "station_values_MPa_here_and_there": {c: {station: [a["von_mises_MPa"], b["von_mises_MPa"]]
                                                          for station, (a, b) in row.items()} for c, row in values.items()},
                "largest_difference_of_a_station_value": sig(max(abs(a["von_mises_MPa"] / b["von_mises_MPa"] - 1)
                                                                 for a, b in pairs), KEPT)}
        out[variant] = entry
    return out


def field_block(plan: dict, loads: dict, conv: dict, detail: dict, readings: dict) -> dict:
    """The largest stress at any node that is not left out: reported, not compared with a limit (plan.json, reading.field)."""
    fine = list(plan["mesh"]["levels"])[-1]
    out = {}
    for key in joint_plan(plan)["variants"]:
        if not conv[key]["complete"]:
            out[key] = None
            continue
        read = readings["runs"][B.run_name(key, fine)]["unit"]
        unit = {c: dict({name: conv[key]["cases"][c]["field_peak"].get(name) for name in
                         ("fine_MPa", "change", "converged", "region", "at_poor_element")},
                        **{name: read[c]["field_peak"][name] for name in PLACE}) for c in UNIT}
        top = {}
        for bound in BOUNDS:
            peaks = {case["name"]: detail["variants"][key]["cases"][case["name"]][bound]["field_peak"]
                     for case in loads["cases"]}
            name = max(peaks, key=lambda case: peaks[case]["fine_MPa"])
            top[bound] = {"case": name, "fine_MPa": peaks[name]["fine_MPa"], "region": peaks[name]["region"],
                          "change": peaks[name]["change"], "converged": peaks[name]["converged"]}
        out[key] = {"unit": unit, "largest_under_a_load_case": top}
    return out


def build(plan: dict, runs_doc: dict, readings: dict, strip: dict, loads: dict, criteria: dict, sizing_runs: dict,
          sizing_readings: dict, hashes: dict) -> tuple[dict, dict, dict]:
    """The summary and the comparisons that are committed, and the values per station they are drawn from (not committed)."""
    by_joint = joint_plan(plan)
    stamp = runs_doc["stamp"]
    runs = runs_block(plan, runs_doc, readings)
    records = judged(runs_doc, runs)
    strips = Z.strip_block(strip, plan)
    if not all(strips["met"].values()):
        # As the sizing study settled it: the page has no layout that leaves out the bends of one sheet thickness.
        raise SystemExit("the bent strip missed its limit for a sheet thickness: no stress in a bend may be quoted for it, "
                         "and no page is written")
    quoted = {f"{v['inside_radius']:g}": strips["met"][f"t{v['t']:g}"] for v in plan["variants"].values()}
    conv = B.convergence(by_joint, records, readings, quoted)
    detail = B.load_cases(by_joint, loads, criteria, records, readings, conv, quoted, Z.NO_SHELL)
    cases = Z.case_table(by_joint, loads, detail, records)
    order = order_block(plan, records)
    masses = candidate_masses(plan, records, order)
    under = Z.candidates_block(by_joint, cases, strips, conv,
                               {key: masses[v["candidate"]] for key, v in by_joint["variants"].items()})
    zone = zone_block(plan, readings, order)
    candidates = verdict_block(plan, under, cases, zone, order, masses, readings)
    summary = {
        "schema": "993-eng-carrier-steel-concept-pad-height-summary/1", "generated_by": GENERATED_BY,
        "part_id": plan["part_id"], "part_number": plan["part_number"], "safety_class": plan["safety_class"],
        "catalogue_status": plan["catalogue_status"],
        "what_this_is": "Concept study on assumed and photo-estimated interfaces; sheet thickness, pad height, edge depth "
                        "and inside radius are choices of the concept, and none of the three joints is the real joint. "
                        "No fit, strength, fatigue or manufacturing claim",
        "physical_validation": False, "strength_pass": None, "manufacturing_authorized": False,
        "plan_sha256": stamp["plan_sha256"], "plan_is_the_file_as_it_is": stamp["plan_sha256"] == hashes["plan.json"],
        "solver": stamp["solver"], "mesher": stamp["mesher"], "sources_sha256": stamp["sources_sha256"],
        "sources_are_the_files_as_they_are": {name: digest == hashes.get(name)
                                              for name, digest in stamp["sources_sha256"].items()},
        "reader_of_the_bend_radius_study_sha256": hashes["bend_reader"],
        "reader_of_the_sizing_study_sha256": hashes["sizing_reader"],
        "sizing_study_files_sha256": {name: hashes[name] for name in ("sizing_runs", "sizing_readings_coarse",
                                                                      "sizing_readings_fine")},
        "candidates_tag": plan["candidates_tag"], "inside_radius_tag": plan["inside_radius_tag"],
        "joints_tag": plan["joints_tag"], "joints": list(plan["joints"]),
        "runs": runs, "bent_strip": strips, "bent_strip_ran_with_the_stamp_of_the_runs": strip["stamp"] == stamp,
        "zone": zone, "joints_order": order,
        "convergence": Z.convergence_block(by_joint, conv, records),
        "candidates": candidates, "lightest": lightest_block(plan, candidates),
        "load_cases": cases,
        "sizing_study": sizing_block(plan, records, readings, sizing_runs, sizing_readings),
        "field": field_block(plan, loads, conv, detail, readings),
    }
    # The two comparisons that are reported without a threshold fill a file of their own: one file would pass 1 MiB.
    comparisons = {
        "schema": "993-eng-carrier-steel-concept-pad-height-comparisons/1", "generated_by": GENERATED_BY,
        "what_this_is": "The values of the summary set side by side, by pad height and by joint; reported, no threshold is "
                        "set on a ratio. Concept study; no fit, strength, fatigue or manufacturing claim",
        "plan_sha256": stamp["plan_sha256"],
        "pad_height": pad_height_block(plan, conv, readings, order),
        "by_joint": joints_block(plan, loads, conv, detail, records, order),
    }
    return summary, comparisons, {"convergence": conv, "load_cases": detail}


def current_hashes() -> dict:
    out = {"plan.json": sha256(HERE / "plan.json"), "pad_model.py": sha256(HERE / "pad_model.py"),
           "bend_reader": sha256(BEND / "summarise.py"), "sizing_reader": sha256(SIZING / "summarise.py"),
           "sizing_runs": sha256(SIZING / "results/runs.json"),
           "sizing_readings_coarse": sha256(SIZING / "results/readings-coarse.json"),
           "sizing_readings_fine": sha256(SIZING / "results/readings-fine.json")}
    out.update({name: sha256(folder / name) for name, folder in REUSED.items()})
    return out


def committed_readings(plan: dict) -> dict:
    """The readings of the three joints and the two levels as one table of runs."""
    runs = {}
    for level in plan["mesh"]["levels"]:
        for joint in plan["joints"]:
            runs.update(load(readings_file(joint, level))["runs"])
    return {"runs": runs}


def sizing_files(plan: dict) -> tuple[dict, dict]:
    return (load(SIZING / "results/runs.json"),
            {level: load(SIZING / f"results/readings-{level}.json") for level in plan["mesh"]["levels"]})


def from_committed() -> tuple[dict, dict, str]:
    """Summary, comparisons and page rebuilt from the committed files alone: no solver, no stress field, no extra package."""
    plan, loads = load(HERE / "plan.json"), load(BASE / "loads-v2.json")
    summary, comparisons, _ = build(plan, load(RESULTS / "runs.json"), committed_readings(plan),
                                    load(RESULTS / "strip-check.json"), loads, load(ROOT / CRITERIA), *sizing_files(plan),
                                    current_hashes())
    return summary, comparisons, page(summary, comparisons, plan, loads)


# --- the page ---------------------------------------------------------------------------------

def tag(plan: dict, variant: str) -> str:
    v = plan["variants"][variant]
    return f"{v['t']:g}/{v['pad_height']:g}"


def names(plan: dict, variants: list) -> str:
    return ", ".join(tag(plan, variant) for variant in variants) if variants else "none"


def case_text(name: str) -> str:
    return name.replace("_", " ")


def where_undecided(cells: set, joints: list) -> str:
    """Words for the load levels and joints, given as pairs, at which a candidate is undecided for one reason:
    none when that is so under every joint at both load levels."""
    def under(found: list) -> str:
        return "" if len(found) == len(joints) else " under the " + " and the ".join(JOINT_TEXT[joint] for joint in found)

    by_level = {bound: found for bound in BOUNDS if (found := [joint for joint in joints if (bound, joint) in cells])}
    if len(by_level) == len(BOUNDS) and len({tuple(found) for found in by_level.values()}) == 1:
        return under(by_level[BOUNDS[0]])
    return " and".join(f"{under(found)} at the {B.BOUND_TEXT[bound]} load" for bound, found in by_level.items())


def strip_name(station: str) -> str:
    return "pad" if station == PAD else B.station_text(station)


def ratio(x) -> str:
    """A ratio with three decimals, or with as many more as it takes to tell it from one when it is not one."""
    if x is None:
        return "—"
    digits = 3
    while x != 1 and float(f"{x:.{digits}f}") == 1 and digits < KEPT:
        digits += 1
    return f"{x:.{digits}f}"


def gap_text(x) -> str:
    """A relative difference between two values that should agree."""
    return "—" if x is None else "none" if x == 0 else pct(x, 4)


def rim_text(at: dict) -> str:
    """Where a node sits against the zone around the bolted joint, from its distance in plan to the rim of the zone."""
    if at["below_the_floor_of_the_zone"]:
        return f"below the floor of the zone, {abs(at['from_the_zone_mm']):g} mm inside its rim"
    return f"{abs(at['from_the_zone_mm']):g} mm outside the zone"


def compared(item: dict) -> str:
    """A compared value against its limit: a stress with the figures it is stored with, a travel with five."""
    if item["what"] == "stress":
        return f"stress {item['value']:g} MPa against {item['limit']:g}"
    return f"travel {num(item['value'], 5)} mm against {item['limit']:g}"


def over_limits(between: dict, cases: dict, variant: str, bound: str, j: int) -> tuple:
    """Largest converged value over its limit at the eight stations alone and in the pad, under joint number j."""
    at_stations, in_pad = None, None
    for name, row in cases["cases"].items():
        if row["limit_MPa"] is None:
            continue
        for station, item in between["load_cases"][variant][name][bound]["stations"].items():
            value = item["fine_MPa"][j]
            if value is None:
                continue
            if station == PAD:
                in_pad = max(in_pad or 0.0, value / row["limit_MPa"])
            else:
                at_stations = max(at_stations or 0.0, value / row["limit_MPa"])
    return at_stations, in_pad


def page(summary: dict, comparisons: dict, plan: dict, loads: dict) -> str:
    variants, joints = list(plan["variants"]), list(plan["joints"])
    coarse, fine = list(plan["mesh"]["levels"])[0], list(plan["mesh"]["levels"])[-1]
    runs, zone, order, candidates = summary["runs"], summary["zone"], summary["joints_order"], summary["candidates"]
    conv, cases, lightest = summary["convergence"], summary["load_cases"], summary["lightest"]
    heights, between, limits = comparisons["pad_height"], comparisons["by_joint"], cases["limits_MPa"]
    travel_limit = cases["displacement_limit_mm"]
    files = ", ".join(f"[{JOINT_TEXT[joint]}, {level}](results/{readings_file(joint, level).name})"
                      for joint in joints for level in (coarse, fine))
    out = ["# Results of the pad-height study of the steel concept — 1 January 2027", "",
           "> [!CAUTION]",
           f"> Concept study only. No specimen of {plan['part_number']} has been measured, the interfaces are",
           "> assumptions and photo estimates, and sheet thickness, pad height, edge depth and inside radius are",
           "> choices of the concept. None of the three joints is the real joint. Nothing below supports fit,",
           "> strength, fatigue life or manufacture. \"Meets the screening\" refers to declared screening limits on a",
           "> placeholder yield, not to design allowables.", "",
           "This page is written by [summarise.py](summarise.py) from [results/runs.json](results/runs.json),",
           f"the readings of the three joints at the two mesh levels ({files})",
           "and [results/strip-check.json](results/strip-check.json). Its numbers are in",
           "[results/summary.json](results/summary.json) and [results/comparisons.json](results/comparisons.json).",
           f"The plan was frozen first: [plan.json](plan.json), SHA-256 `{summary['plan_sha256']}`.",
           "The stresses were read after the runs, by that script and by the rules of the plan.", "",
           "A candidate is named by its sheet thickness and the height of its pad, in mm: 4/115 is 4 mm sheet with a",
           "pad 115 mm high. Every candidate has edges 40 mm deep and an inside radius of one and a half sheet",
           "thicknesses. A joint is one of three ways in which the bracket holds the web in the model: by the walls of",
           "the four bolt holes, by the web under the four washers (the joint of the earlier studies), or by the web",
           "under the whole face of the bracket. Stresses are von Mises stresses in MPa. Positions are those before the",
           "bar is bent.", "",
           f"- {B.NOT_CONVERGED} not converged from the coarse to the fine level: a stress that changed by 5 % or more, or a "
           "travel per unit load that changed by 1 % or more. Reported, not compared with anything. On a cell that gives the "
           "largest of the values under the three joints, it says that a value under one of the joints is left out for "
           "that reason.",
           f"- {B.POOR} the value was read at a node of an element of poor quality (below 0.1).", ""]
    add = out.append
    halves = []

    def mpa(value) -> str:
        """A stress with three figures; one that sits half-way between two such numbers is named under "What ran"."""
        if value is not None and Z.half_way(value):
            halves.append(value)
        return num(value)

    def poor(flag) -> str:
        return " " + B.POOR if flag else ""

    # In short
    add("## In short")
    add("")
    not_counted = runs["failed"] + runs["count_as_failed"]
    add(f"- {runs['total'] - len(not_counted)} of {runs['total']} runs solved and passed the checks on the balance of "
        f"forces and on the volume of the mesh" + (f"; not {', '.join(not_counted)}." if not_counted else "."))
    clear = [variant for variant in variants if zone[variant]["clear"]]
    hidden = [variant for variant in variants if zone[variant]["clear"] is False]
    unread = [variant for variant in variants if zone[variant]["clear"] is None]
    drawn = [variant for variant in variants if zone[variant].get("clear_by_the_drawing")]
    in_zone = [zone[variant]["bend_nodes_in_the_zone"][fine] for variant in hidden]
    add(f"- Bends clear of the zone that is left out around the bolted joint: {names(plan, clear)}."
        + (f" Not clear: {names(plan, hidden)}, where {min(in_zone):,} to {max(in_zone):,} nodes of a bend lie in the "
           f"zone at the fine level, so that the sheet beside the bolts is not read in full." if hidden else "")
        + (f" Not read at the fine level: {names(plan, unread)}." if unread else "")
        + (" By the drawing the same candidates are clear." if drawn == clear and not unread
           else f" By the drawing: {names(plan, drawn)}."))
    loose = [variant for variant in variants if zone[variant].get("washer_seats_on_flat_web") is False]
    seats = ", ".join(f"{zone[variant]['flat_web_at_a_bolt_mm']:g}" for variant in loose)
    add("- By the drawing a washer of 20 mm seats on flat web in every candidate"
        + (f" but {names(plan, loose)} (flat web between a bolt centre and the nearest bend: {seats} mm)." if loose else "."))
    for bound in BOUNDS:
        groups = [f"{verdict}: {names(plan, found)}" for verdict in VERDICTS
                  if (found := [variant for variant in variants if candidates[variant][bound]["verdict"] == verdict])]
        best = lightest[bound]
        add(f"- Screening at the {B.BOUND_TEXT[bound]} load, the three joints taken together: {'; '.join(groups)}. "
            + (f"The lightest that meets it under each joint is {tag(plan, best['lightest'])}, {num(best['mass_kg'])} kg."
               if best["lightest"] else "No candidate meets it under each of the three joints.")
            + (f" Meets it with a comparison within 5 % of a limit: {names(plan, best['meets_with_a_close_comparison'])}."
               if best["meets_with_a_close_comparison"] else ""))
    reasons = {}
    for variant in variants:
        for bound in BOUNDS:
            for joint, state in candidates[variant][bound]["joints"].items():
                if state["verdict"] == "undecided":
                    reasons.setdefault(state["why"], {}).setdefault(variant, set()).add((bound, joint))
    for why, found in reasons.items():
        # A candidate that is undecided for this reason under some of the joints only, or at one of the two load
        # levels only, is named with those joints and that level.
        add(f"- Undecided because {why}: " + ", ".join(
            tag(plan, variant) + where_undecided(found[variant], joints) for variant in variants if variant in found) + ".")
    widest = max(((at["largest_over_smallest"], variant, name, bound, station) for variant in variants
                  for name, row in between["load_cases"][variant].items() for bound, item in row.items()
                  for station, at in item["stations"].items() if at["largest_over_smallest"]), default=None)
    moved = [between["unit"][variant][c]["travel_largest_over_smallest"] for variant in variants for c in UNIT
             if between["unit"][variant][c]["travel_largest_over_smallest"]]
    if widest and moved:
        add(f"- Between the three joints, a converged value read in one strip or in the pad under a load case differs by "
            f"a factor of up to {ratio(widest[0])} ({tag(plan, widest[1])}, {case_text(widest[2])}, "
            f"{B.BOUND_TEXT[widest[3]]} load, {strip_name(widest[4])}), and the converged travel of the bracket per unit "
            f"load by a factor of {ratio(min(moved))} to {ratio(max(moved))}.")
    for t in sorted({v["t"] for v in plan["variants"].values()}):
        same = [variant for variant in variants if plan["variants"][variant]["t"] == t]
        cells = [heights["washer"]["FY"]["largest_station_value"].get(variant) for variant in same]
        pads = [heights["washer"]["FY"]["stations"].get(PAD, {}).get(variant) for variant in same]
        if all(cells) and all(pads):
            tall = ", ".join(f"{plan['variants'][variant]['pad_height']:g}" for variant in same)
            at_stations = ", ".join(ratio(cell["over_the_lowest_pad"]) for cell in cells)
            in_pad = ", ".join(ratio(cell["over_the_lowest_pad"]) for cell in pads)
            add(f"- {t:g} mm sheet under 1 kN down, washer joint, pads of {tall} mm: the largest converged station value "
                f"is {at_stations} times that of the lowest pad (not always at the same station), and the pad value "
                f"{in_pad} times (the pad of a candidate whose bends are not clear is read in part only).")
    washer = joints.index("washer")
    for variant in SAME_AS:
        at_stations, in_pad = over_limits(between, cases, variant, BOUNDS[-1], washer)
        if at_stations is not None and in_pad is not None:
            add(f"- {tag(plan, variant)} under the washer joint at the highest load: compared at the eight stations alone, "
                f"as the verdicts of the earlier studies were, the largest converged stress comes to {ratio(at_stations)} "
                f"of its limit; the pad value, which enters a verdict here for the first time, comes to {ratio(in_pad)}.")
    governed = [state["largest_stress_over_its_limit"] for variant in variants
                for state in candidates[variant][BOUNDS[-1]]["joints"].values() if state["largest_stress_over_its_limit"]]
    if governed:
        in_pad = [top for top in governed if top["station"] == PAD]
        add(f"- At the highest load the largest converged stress over its limit is the pad value for {len(in_pad)} of "
            f"{len(governed)} candidates and joints" + (f", read in a bend in {sum(top['region'] == 'bend' for top in in_pad)} "
                                                        f"of them." if in_pad else "."))
        below = [top for top in in_pad if top["below_the_floor_of_the_zone"]]
        beside = [top["from_the_zone_mm"] for top in in_pad if not top["below_the_floor_of_the_zone"]]
        if in_pad:
            add(f"- Of those {len(in_pad)} pad values, {len(below)} lie below the floor of the zone around the bolted joint, "
                "inside its rim in plan" + (f"; the others lie {min(beside):g} to {max(beside):g} mm outside the rim."
                                            if beside else "."))
    repeats = [(variant, entry["repeats"], entry["levels"][fine]) for variant, entry in summary["sizing_study"].items()]
    if all(state for _, _, state in repeats):
        add("- " + "; ".join(
            f"{tag(plan, variant)} under the washer joint repeats {other.replace('_d', '/').lstrip('t')} of the sizing "
            f"study on " + ("the same mesh" if state["same_node_positions"] else "another mesh")
            + f"; largest difference of a station value per unit load: "
            f"{gap_text(state['largest_difference_of_a_station_value'])}" for variant, other, state in repeats) + ".")
    done = [entry for entry in conv.values() if entry["complete"]]
    add(f"- {sum(entry['station_values_converged'] for entry in done)} of {sum(entry['station_values'] for entry in done)} "
        f"station and pad values per unit load changed by less than 5 % from the coarse to the fine level"
        + ("." if len(done) == len(conv) else f", in the {len(done)} of {len(conv)} candidates and joints whose two runs "
                                              f"both count."))
    # Under a load case a value is judged again, on the combination of signs that is largest at the fine level.
    unsettled = {}
    for variant in variants:
        for name, row in between["load_cases"][variant].items():
            for bound in BOUNDS:
                for joint, found in zip(joints, row[bound]["not_converged"]):
                    for station, at in found.items():
                        unsettled.setdefault((variant, joint, name, station), {})[bound] = at
    if unsettled:
        add(f"- Under the load cases {len(unsettled)} station or pad value{'' if len(unsettled) == 1 else 's'} "
            f"{'is' if len(unsettled) == 1 else 'are'} not converged, and compared with nothing: "
            + "; ".join(f"{tag(plan, variant)}, {JOINT_TEXT[joint]}, {case_text(name)}, {strip_name(station)}"
                        for variant, joint, name, station in unsettled) + ".")
    else:
        add("- Under the load cases every station and pad value " + ("that could be judged " if len(done) != len(conv) else "")
            + "is converged.")
    add("")

    # The candidates
    add("## The candidates")
    add("")
    rows = []
    for variant in variants:
        state = zone[variant]
        rows.append([tag(plan, variant), f"{state['t_mm']:g}", f"{state['pad_height_mm']:g}",
                     num(candidates[variant]["mass_kg"]), num(state.get("flat_web_at_a_bolt_mm"), 4),
                     num(state.get("washer_seats_on_flat_web")),
                     " / ".join("—" if state["bend_nodes_in_the_zone"][level] is None
                                else f"{state['bend_nodes_in_the_zone'][level]:,}" for level in (coarse, fine)),
                     num(state["clear"])])
    out += table(["Candidate", "Sheet, mm", "Pad, mm", "Mass, kg", "Flat web from a bolt centre to the bend, mm",
                  "Washer on flat web", "Bend nodes in the zone, coarse / fine", "Bends clear of the zone"], rows)
    add("The mass is the volume of the drawn solid times 7850 kg/m3; tubes, welds and fasteners are not in it. "
        "The zone around the bolted joint reaches half a washer plus two sheet thicknesses beyond the quadrilateral "
        "through the four bolt centres, down to one sheet thickness below the mid-plane of the web; nothing is read "
        "in it, under any of the three joints.")
    add("")

    # Verdicts
    add("## Screening")
    add("")
    add(f"Limits: {num(limits['service'])} MPa for the service cases, {num(limits['abuse'])} MPa for the abuse cases, "
        f"{travel_limit:g} mm of travel of the bracket for the service cases. A candidate meets the screening under a "
        "joint only if its bends are clear of the zone; meeting it is a screening result and no more.")
    add("")
    for bound in BOUNDS:
        rows = []
        for variant in variants:
            entry = candidates[variant][bound]
            cells = []
            for joint in joints:
                state = entry["joints"][joint]
                top = state["largest_stress_over_its_limit"]
                rim = ", " + rim_text(top) if top and "from_the_zone_mm" in top else ""
                cells.append(state["verdict"] + (
                    f" ({ratio(top['over_its_limit'])}{poor(top['at_poor_element'])}: {case_text(top['case'])}, "
                    f"{strip_name(top['station'])}, {B.REGION_TEXT[top['region']]}{rim})" if top else ""))
            rows.append([tag(plan, variant), *cells, entry["verdict"]])
        add(f"At the {B.BOUND_TEXT[bound]} load (in brackets the largest converged stress over its limit, with its "
            "load case and where it was read):")
        add("")
        out += table(["Candidate", *(JOINT_TEXT[joint] for joint in joints), "The three together"], rows)
    notes = []
    for variant in variants:
        for bound in BOUNDS:
            for joint, state in candidates[variant][bound]["joints"].items():
                where = f"{tag(plan, variant)}, {JOINT_TEXT[joint]}, {B.BOUND_TEXT[bound]} load"
                for item in state["above"]:
                    notes.append(f"- Above a limit: {where}: {compared(item)} ({case_text(item['case'])}).")
                for item in state["close"]:
                    notes.append(f"- Within 5 % of a limit: {where}: {compared(item)} ({case_text(item['case'])}).")
                for item in state["not_converged_below_its_limit"]:
                    notes.append(f"- Meets with a value that is not converged and below its limit: {where}: "
                                 f"{case_text(item['case'])} ({', '.join(strip_name(s) for s in item['values'])}).")
    out += notes or ["- No comparison is above a limit or within 5 % of one."]
    add("")
    add("The verdicts of the earlier studies compared the eight stations only; the sizing study printed the largest "
        "stress of its fields, which mostly sits in a bend beside the bolts, and used it in no verdict. Largest converged "
        "stress over its limit at the eight stations alone, and in the pad, at the nominal and at the highest load:")
    add("")
    rows = []
    for variant in variants:
        cells = []
        for j in range(len(joints)):
            found = [over_limits(between, cases, variant, bound, j) for bound in BOUNDS]
            cells.append(" / ".join(ratio(at_stations) for at_stations, _ in found))
            cells.append(" / ".join(ratio(in_pad) for _, in_pad in found))
        rows.append([tag(plan, variant), *cells])
    out += table(["Candidate", *(f"{what}, {JOINT_TEXT[joint]}" for joint in joints for what in ("Stations", "Pad"))], rows)

    # What ran
    add("## What ran")
    add("")
    add(f"{summary['solver']}, {summary['mesher']}. {runs['total']} runs: each candidate is meshed once per level and "
        f"solved under the three joints on that mesh.")
    add("")
    rows = []
    for variant in variants:
        for level in (coarse, fine):
            mine = [row for row in runs["rows"] if row["variant"] == variant and row["level"] == level and row["status"] == "ok"]
            if not mine:
                rows.append([tag(plan, variant), level] + ["—"] * 6)
                continue
            first = mine[0]
            rows.append([tag(plan, variant), level, f"{first['nodes']:,}", f"{first['elements']:,}",
                         num(first["min_element_quality_sicn"]), str(first["elements_below_quality"]),
                         " / ".join(f"{first['nodes_each_joint_would_hold'][joint]:,}" for joint in joints),
                         pct(max(row["mesh_volume_gap"] for row in mine), 3)])
    out += table(["Candidate", "Level", "Nodes", "Elements", "Worst element quality", "Elements below 0.1",
                  "Nodes held: " + " / ".join(JOINT_TEXT[joint] for joint in joints), "Mesh volume off the drawn solid"], rows)
    add(f"- Balance of forces: at most {num(runs['equilibrium']['worst'])} against a limit of "
        f"{runs['equilibrium']['limit']:g}. Mesh volume before the bar is bent: within "
        f"{pct(runs['mesh_volume']['worst'], 3)} of the drawn solid, against {pct(runs['mesh_volume']['limit'], 1)}.")
    add("- Support reactions and the holding moment of the bracket against statics: largest relative gap "
        + (num(max(line["largest_relative_gap"] for line in runs["statics"])) if runs["statics"] else "—") + ".")
    add("- One mesh for the three runs of a candidate at a level: "
        + ("yes, for every candidate." if all(order[variant]["same_mesh"] for variant in variants)
           else "not for " + names(plan, [variant for variant in variants if not order[variant]["same_mesh"]]) + ".")
        + (" Judged between the runs that did not fail." if not_counted else ""))
    rounding = len(out)          # the line on rounding goes here once every table is written
    add("")

    # The three joints on one mesh
    add("## The three joints on one mesh")
    add("")
    add("Travel of the bracket per unit load in the direction of the load, at the fine level, as the runs gave it, "
        "converged or not. Holding more of the web cannot let the bracket move further under its own load, so on one "
        "mesh the values must fall from left to right.")
    add("")
    rows = []
    for variant in variants:
        state = order[variant]["levels"][fine]
        for c in UNIT:
            moved_ = [state["travel_per_unit_load"][c].get(joint) for joint in joints]
            rows.append([tag(plan, variant), B.UNIT_TEXT[c], *(num(value, 4) for value in moved_),
                         ratio(moved_[0] / moved_[-1]) if moved_[0] and moved_[-1] else "—"])
    out += table(["Candidate", "Unit load", *(JOINT_TEXT[joint] for joint in joints), "Hole walls over bracket face"], rows)
    out_of_order = [f"{tag(plan, variant)} at the {level} level" for variant in variants for level in (coarse, fine)
                    if not order[variant]["levels"][level]["in_order"]]
    add("The order holds " + ("in every candidate at both levels" if not out_of_order else "except in " + ", ".join(out_of_order))
        + (", judged between the runs that did not fail" if not_counted else "")
        + ". Millimetres per newton for the three forces, radians per newton millimetre for the couple.")
    add("")

    # Convergence
    add("## Convergence")
    add("")
    rows = []
    for variant in variants:
        for joint in joints:
            entry = conv[key_of(variant, joint)]
            if not entry["complete"]:
                rows.append([tag(plan, variant), JOINT_TEXT[joint]] + ["—"] * 3)
                continue
            rows.append([tag(plan, variant), JOINT_TEXT[joint],
                         ", ".join(pct(entry["travel"][c]["change"], 2) + ("" if entry["travel"][c]["converged"]
                                                                            else " " + B.NOT_CONVERGED) for c in UNIT),
                         f"{entry['station_values_converged']} of {entry['station_values']}",
                         f"{entry['region_values_converged']} of {entry['region_values']}"])
    out += table(["Candidate", "Joint", "Change of the travel per unit load (down, front to back, along the bar, couple)",
                  "Station and pad values within 5 %", "Values per region within 5 %"], rows)
    stray = [(variant, joint, item) for variant in variants for joint in joints
             for item in conv[key_of(variant, joint)].get("not_converged", [])]
    for variant, joint, item in stray:
        flagged = heights[joint][item["unit_load"]]["stations"][item["station"]][variant]["at_poor_element"]
        add(f"- Not converged: {tag(plan, variant)}, {JOINT_TEXT[joint]}, {B.UNIT_TEXT[item['unit_load']]}, "
            f"{strip_name(item['station'])}: {mpa(item['coarse_MPa'])} MPa at the coarse level, {mpa(item['fine_MPa'])}"
            f"{poor(flagged)} MPa at the fine level ({pct(B.change(item['coarse_MPa'], item['fine_MPa']))}), "
            f"{B.REGION_TEXT[item['region']]}.")
    unjudged = [f"{tag(plan, variant)} under the {JOINT_TEXT[joint]}" for variant in variants for joint in joints
                if not conv[key_of(variant, joint)]["complete"]]
    if not stray:
        add("- Every station and pad value per unit load " + ("that could be judged " if unjudged else "") + "is converged.")
    for (variant, joint, name, station), levels in unsettled.items():
        for bound, at in levels.items():
            add(f"- Not converged under a load case: {tag(plan, variant)}, {JOINT_TEXT[joint]}, {case_text(name)}, "
                f"{B.BOUND_TEXT[bound]} load, {strip_name(station)}: {mpa(at['coarse_MPa'])} MPa at the coarse level, "
                f"{mpa(at['fine_MPa'])}{poor(at['at_poor_element'])} MPa at the fine level "
                f"({pct(B.change(at['coarse_MPa'], at['fine_MPa']))}), {B.REGION_TEXT[at['region']]}.")
    if not unsettled:
        add("- Every station and pad value under a load case " + ("that could be judged " if unjudged else "")
            + "is converged.")
    judged = [entry for entry in conv.values() if entry["complete"]]
    adrift_regions = sum(entry["region_values"] - entry["region_values_converged"] for entry in judged)
    if adrift_regions:
        add(f"- {adrift_regions} of {sum(entry['region_values'] for entry in judged):,} values per region and unit load "
            "changed by 5 % or more. A value per region is compared with nothing; the readings hold them all.")
    if unjudged:
        add(f"- Not judged, a run of the two levels failed or counts as failed: {', '.join(unjudged)}. No value of such a "
            "candidate under such a joint is shown on this page; what its other run gave is in the readings.")
    add("")

    # Unit loads
    add("## Under the unit loads: the pad and the stations")
    add("")
    add("Largest von Mises stress per unit load at the fine level, in MPa, and in brackets its ratio to the value of "
        "the lowest pad of the same sheet. The pad is everything nearer to the middle of the bar than the strips of "
        "the pad edge that is not left out; in a candidate whose bends are not clear of the zone it is read in part "
        "only. The mesh at the joint also changes with the pad height. The largest station value is the largest "
        "converged one of the eight stations, and a ratio is given where both values are converged. Every station value "
        "is in `results/comparisons.json`.")
    add("")
    for c in UNIT:
        rows = []
        for variant in variants:
            cells = []
            for joint in joints:
                cell = heights[joint][c]["stations"].get(PAD, {}).get(variant)
                cells.append("—" if not cell else mpa(cell["fine_MPa"]) + ("" if cell["converged"] else " " + B.NOT_CONVERGED)
                             + poor(cell["at_poor_element"]) + f" ({ratio(cell['over_the_lowest_pad'])})")
            for joint in joints:
                cell = heights[joint][c]["largest_station_value"].get(variant)
                cells.append("—" if not cell else f"{mpa(cell['fine_MPa'])}{poor(cell['at_poor_element'])} "
                                                  f"({ratio(cell['over_the_lowest_pad'])})")
            at = heights["washer"][c]["stations"].get(PAD, {}).get(variant)
            top = heights["washer"][c]["largest_station_value"].get(variant)
            rows.append([tag(plan, variant), *cells,
                         "—" if not at else f"{B.REGION_TEXT[at['region']]}, {rim_text(at)}",
                         "—" if not top else f"{strip_name(top['station'])}, {B.REGION_TEXT[top['region']]}"])
        add(f"{B.UNIT_TEXT[c]}:")
        add("")
        out += table(["Candidate", *(f"Pad, {JOINT_TEXT[joint]}" for joint in joints),
                      *(f"Largest converged station value, {JOINT_TEXT[joint]}" for joint in joints),
                      "Where the pad value sits (washers)", "Where the largest converged station value sits (washers)"], rows)

    # Load cases
    add("## Under the load cases")
    add("")
    add("Largest converged value among the eight station values and the pad value, in MPa: the largest of the three "
        "joints, with the factor between the largest and the smallest of the three in brackets. The three are not "
        f"always read in the same strip. Where a value under one joint is not converged ({B.NOT_CONVERGED}), the largest "
        "converged value of that joint may be read elsewhere, and the factor then says less about the joint. The values "
        "per strip under each joint are in `results/comparisons.json`.")
    add("")
    for bound in BOUNDS:
        rows = []
        for case in loads["cases"]:
            row = cases["cases"][case["name"]]
            cells = []
            for variant in variants:
                item = between["load_cases"][variant][case["name"]][bound]
                values = [(value, j) for j, value in enumerate(item["largest_converged_MPa"]) if value is not None]
                gone = " " + B.NOT_CONVERGED if any(item["no_converged_value"]) or any(item["not_converged"]) else ""
                cells.append(gone.strip() or "—" if not values else
                             mpa(max(values)[0]) + gone + poor(item["at_poor_element"][max(values)[1]])
                             + f" ({ratio(item['largest_over_smallest'])})")
            rows.append([case_text(case["name"]), "—" if row["limit_MPa"] is None else num(row["limit_MPa"]), *cells])
        add(f"At the {B.BOUND_TEXT[bound]} load:")
        add("")
        out += table(["Load case", "Limit, MPa", *(tag(plan, variant) for variant in variants)], rows)
    rows = []
    for variant in variants:
        cells = []
        for bound in BOUNDS:
            service = {name: item[bound] for name, item in between["load_cases"][variant].items()
                       if cases["cases"][name]["tier"] == "service"}
            found = [(max(value for value in item["bracket_travel_mm"] if value is not None), name)
                     for name, item in service.items() if any(value is not None for value in item["bracket_travel_mm"])]
            gone = " " + B.NOT_CONVERGED if any(any(item["travel_not_converged"]) for item in service.values()) else ""
            cells.append(gone.strip() or "—" if not found else f"{num(max(found)[0])}{gone} ({case_text(max(found)[1])})")
        rows.append([tag(plan, variant), *cells])
    add(f"Largest converged travel of the bracket under a service case, in mm, the largest of the three joints (limit "
        f"{travel_limit:g} mm):")
    add("")
    out += table(["Candidate", *(f"{B.BOUND_TEXT[bound].capitalize()} load" for bound in BOUNDS)], rows)
    # A travel that is not converged is left out of that table: it is named here, with its value.
    not_shown = []
    for variant in variants:
        for name, item in between["load_cases"][variant].items():
            for j, joint in enumerate(joints):
                at_loads = [bound for bound in BOUNDS
                            if cases["cases"][name]["tier"] == "service" and item[bound]["travel_not_converged"][j]]
                if at_loads:
                    not_shown.append(
                        f"- {B.NOT_CONVERGED} {tag(plan, variant)}: the travel under {case_text(name)} under the "
                        f"{JOINT_TEXT[joint]} is not converged and is left out: " + " and ".join(
                            f"{num(cases['cases'][name][bound][key_of(variant, joint)]['bracket_travel_mm'])} mm at the "
                            f"{B.BOUND_TEXT[bound]} load" for bound in at_loads) + ".")
    out += not_shown + [""] * bool(not_shown)

    # Field
    add("## The largest stress of the field")
    add("")
    add("The largest von Mises stress at any node that is not left out, per unit load at the fine level, in MPa. "
        "Reported; it is not compared with a limit.")
    add("")
    rows = []
    for variant in variants:
        for joint in joints:
            entry = summary["field"][key_of(variant, joint)]
            if not entry:
                rows.append([tag(plan, variant), JOINT_TEXT[joint]] + ["—"] * len(UNIT))
                continue
            rows.append([tag(plan, variant), JOINT_TEXT[joint],
                         *(mpa(entry["unit"][c]["fine_MPa"]) + ("" if entry["unit"][c]["converged"] else " " + B.NOT_CONVERGED)
                           + poor(entry["unit"][c]["at_poor_element"])
                           + f" ({B.REGION_TEXT[entry['unit'][c]['region']]}, "
                           f"{entry['unit'][c]['from_the_nearest_bolt_centre_mm']:g} mm from a bolt centre, "
                           f"{rim_text(entry['unit'][c])})" for c in UNIT)])
    out += table(["Candidate", "Joint", *(B.UNIT_TEXT[c] for c in UNIT)], rows)

    # Sizing study
    add("## Against the sizing study")
    add("")
    rows = []
    for variant, entry in summary["sizing_study"].items():
        for level in (coarse, fine):
            state = entry["levels"][level]
            other = entry["repeats"].replace("_d", "/").lstrip("t")
            rows.append([tag(plan, variant), other, level] + (["—"] * 5 if not state else [
                num(state["same_node_and_element_counts"]), num(state["same_node_positions"]), num(state["same_deck"]),
                gap_text(state["largest_difference_of_the_travel_per_unit_load"]),
                gap_text(state["largest_difference_of_a_station_value"])
                + f" ({state['read_at_the_same_nodes']} of {state['station_values_per_unit_load']} at the same node)"]))
    out += table(["Candidate, washer joint", "Repeats, of the sizing study", "Level", "Same node and element counts",
                  "Same node positions", "Same deck", "Largest difference of the travel per unit load",
                  "Largest difference of a station value per unit load"], rows)

    # Bent strip
    add("## The bent strip")
    add("")
    strips = summary["bent_strip"]
    out += table(["Sheet, mm", "Inside radius, mm", "Size in the bend, mm", "Level", "Nodes",
                  "Mean stress on the inside surface over the exact value"],
                 [[f"{row['t_mm']:g}", f"{row['inside_radius_mm']:g}", f"{row['bend_size_mm']:g}", row["level"],
                   f"{row['nodes']:,}", f"{row['inside_mean']:.3f}"] for row in strips["rows"]])
    add(f"The limit is {pct(strips['limit'], 0)} at the {strips['judged_at_level']} level: "
        + ("met for every sheet thickness." if all(strips["met"].values()) else "not met for "
           + ", ".join(key for key, met in strips["met"].items() if not met) + ".")
        + (" The strip ran with the stamp of the runs." if summary["bent_strip_ran_with_the_stamp_of_the_runs"]
           else " The strip did not run with the stamp of the runs."))
    add("")

    # Limits
    add("## What this does not show")
    add("")
    add(plan["limits"])
    add("")
    # The mark for an element of poor quality: where no value on the page carries it, the legend says so.
    legend = next(i for i, line in enumerate(out) if line.startswith(f"- {B.POOR} "))
    if not any(B.POOR in line for line in out[legend + 1:]):
        out[legend] += " No value on this page was read at such a node."
    ties = sorted(set(halves))
    out.insert(rounding, "- Numbers are rounded once. The readings hold six figures of every stress, the summary keeps nine "
               "figures of what it derives, and this page prints from those. "
               + (f"{len(ties)} of the stresses printed with three figures in the tables and lists below "
                  f"{'sits' if len(ties) == 1 else 'sit'} exactly half-way between two numbers of three figures at the "
                  f"figures kept, so that the last figure printed may be one off: "
                  + ", ".join(f"{value:g} (printed as {num(value)})" for value in ties) + "."
                  if ties else "None of the stresses printed with three figures in the tables and lists below sits exactly "
                               "half-way between two numbers of three figures at the figures kept."))
    return "\n".join(out)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--work", type=Path, help="private run area of pad_model.py: runs.json and one folder per run")
    parser.add_argument("--strip", type=Path, help="strip-check.json written by pad_model.py --strip")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    plan = load(HERE / "plan.json")
    if args.check:
        summary, comparisons, text = from_committed()
        problems = []
        if summary_text(summary) != (RESULTS / "summary.json").read_text(encoding="utf-8"):
            problems.append("results/summary.json does not follow from the committed runs and readings")
        if summary_text(comparisons) != (RESULTS / "comparisons.json").read_text(encoding="utf-8"):
            problems.append("results/comparisons.json does not follow from the committed runs and readings")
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
    for (joint, level), doc in readings.items():
        readings_file(joint, level).write_text(text_of(doc, compact=True), encoding="utf-8")
    (RESULTS / "strip-check.json").write_text(text_of(load(args.strip)), encoding="utf-8")
    summary, comparisons, text = from_committed()
    (RESULTS / "summary.json").write_text(summary_text(summary), encoding="utf-8")
    (RESULTS / "comparisons.json").write_text(summary_text(comparisons), encoding="utf-8")
    (HERE / "RESULTS.md").write_text(text, encoding="utf-8")
    if (HERE / "README.md").exists():
        readme = (HERE / "README.md").read_text(encoding="utf-8")
        (HERE / "README.md").write_text(B.readme_with(readme, text), encoding="utf-8")
    print(f"runs {summary['runs']['total']} ok {summary['runs']['ok']} failed {len(summary['runs']['failed'])} "
          f"counting as failed {len(summary['runs']['count_as_failed'])}")
    for path in sorted(RESULTS.iterdir()):
        print(path.name, path.stat().st_size, "bytes", "TOO LARGE" if path.stat().st_size >= TOO_LARGE else "")


if __name__ == "__main__":
    main()
