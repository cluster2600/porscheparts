#!/usr/bin/env python3
"""Screening of the bolted joint between the central pad of the steel concept and the engine bracket.

Hand formulas on the declared assumptions of inputs.json, which was committed before this script was first run
on it. For every load case of the concept studies it works out what each of the four bolts has to carry, the clamp
load a bolt must keep so that the pad does not slip on the bracket, and sets that against what an M10 bolt keeps
under the assumptions. It runs no solver and reads no stress.

    python3 joint.py            writes summary.json and the results block of README.md
    python3 joint.py --check    says whether both are what this script writes

This is a screening, not a verification of a bolted joint, and it says nothing about the real joint: of that the
repository registers three rows of the parts list and nothing else.
"""
from __future__ import annotations

import ast
import hashlib
import itertools
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SOURCE = HERE.parent
ROOT = HERE.parents[3]
BASE = SOURCE / "steel-concept-20261230"
PAD = SOURCE / "steel-concept-pad-height-20270101"
READ = {
    "loads-v2.json": BASE / "loads-v2.json",
    "carrier_model.py": BASE / "carrier_model.py",
    "study-inputs.json": SOURCE / "web-geometry-20261223" / "study-inputs.json",
    "runs.json": PAD / "results" / "runs.json",
    "requirements.json": SOURCE / "pet-redo" / "requirements.json",
}
BOLTS = ("upper left", "upper right", "lower left", "lower right")     # the order of bolt_centres of the model
UNITS = ("FX", "FY", "FZ", "MZ")
KEYS = {"FX": "FX_N", "FY": "FY_N", "FZ": "FZ_N", "MZ": "MZ_Nmm"}
ENDS = ("low", "high")
WORDS = {"nominal": "nominal", "max": "highest"}
START, END = "<!-- results: written by joint.py -->", "<!-- end of results -->"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def constant(source: str, name: str) -> dict:
    """A dictionary of plain values that a module assigns at its top level, read without running the module."""
    for node in ast.parse(source).body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == name for t in node.targets):
            return ast.literal_eval(node.value)
    raise SystemExit(f"{name} is not assigned in the model")


# ---- the bolt ----------------------------------------------------------------------------------------------------

def thread(d: float, pitch: float) -> dict:
    """Diameters and areas of a metric thread, mm and mm2."""
    d2 = d - 0.649519 * pitch
    d3 = d - 1.226869 * pitch
    mean = (d2 + d3) / 2
    return {"d2": d2, "d3": d3, "stress_diameter": mean, "stress_area": math.pi / 4 * mean ** 2,
            "shank_area": math.pi / 4 * d ** 2, "minor_area": math.pi / 4 * d3 ** 2}


def permitted_preload(cut: dict, pitch: float, proof: float, friction: float, use: float) -> float:
    """Assembly preload at which tension and the torsion of tightening together use the share `use` of the yield, N."""
    twist = 1.5 * cut["d2"] / cut["stress_diameter"] * (pitch / (math.pi * cut["d2"]) + 1.155 * friction)
    return cut["stress_area"] * use * proof / math.sqrt(1 + 3 * twist ** 2)


def torque_per_preload(cut: dict, pitch: float, in_thread: float, under_head: float, bearing_mean: float) -> float:
    """Tightening torque per unit of preload, mm."""
    return 0.16 * pitch + 0.58 * cut["d2"] * in_thread + bearing_mean / 2 * under_head


def bolt_give(cut: dict, d: float, grip: float, modulus: float) -> float:
    """How far a bolt threaded over the whole grip stretches per unit of load, mm per N: head, grip, engaged
    thread and nut, each as a bar."""
    bars = 0.5 * d / cut["shank_area"] + grip / cut["minor_area"] + 0.5 * d / cut["minor_area"] + 0.4 * d / cut["shank_area"]
    return bars / modulus


def keeps(inputs: dict) -> dict:
    """What a bolt of each property class keeps under the assumptions, N."""
    bolt, glide, tight, bed = inputs["fastener"], inputs["friction"]["thread_and_head"], inputs["tightening"], inputs["embedding"]
    d, pitch = bolt["thread"]["d_mm"], bolt["thread"]["pitch_mm"]
    cut = thread(d, pitch)
    microns = bed["micrometres"]
    settles = {end: microns["thread"] + 2 * microns["head_or_nut_face"][end] + bed["inner_faces"][end] * microns["inner_face"][end]
               for end in ENDS}
    # The short grip gives the stiff bolt, and with it the large loss: the low loss goes with the long grip.
    give = {"low": bolt_give(cut, d, bed["grip_mm"]["high"], bolt["E_MPa"]), "high": bolt_give(cut, d, bed["grip_mm"]["low"], bolt["E_MPa"])}
    loss = {end: settles[end] / 1000 / give[end] for end in ENDS}
    bearing_mean = (bolt["head_bearing_mm"] + bolt["hole_mm"]) / 2
    classes = {}
    for name, steel in bolt["classes"].items():
        permitted = permitted_preload(cut, pitch, steel["Rp02_MPa"], glide["low"], tight["utilisation_of_yield"])
        after = {end: permitted / tight["scatter"][end] for end in ENDS}
        classes[name] = {"permitted": permitted,
                         "torque": permitted * torque_per_preload(cut, pitch, glide["low"], glide["low"], bearing_mean),
                         "after": after, "most": after["low"], "least": after["high"] - loss["high"],
                         "shear_strength": steel["shear_ratio"] * steel["Rm_MPa"]}
    return {"thread": cut, "settles": settles, "give": give, "loss": loss, "classes": classes}


# ---- the loads on the joint -------------------------------------------------------------------------------------

def centres(face: dict) -> list[tuple[float, float]]:
    """The four bolt centres on the flat pad, as bolt_centres of carrier_model.py places them."""
    gx, gy, rows = face["group_side"], face["group_up"], face["bolt_rows"]
    return [(gx - face["bolt_upper"] / 2, gy + rows / 2), (gx + face["bolt_upper"] / 2, gy + rows / 2),
            (gx - face["bolt_lower"] / 2, gy - rows / 2), (gx + face["bolt_lower"] / 2, gy - rows / 2)]


def held(runs: list) -> dict:
    """What the bracket holds in the runs of the pad-height study, per unit of load: about the bar and about the
    upright axis (N mm per N; for the couple MZ, N mm per N mm)."""
    out = {}
    for unit in UNITS:
        per = []
        for run in runs:
            case = run["cases"][unit]
            per.append((run["name"], [moment / case["load"]["value"] for moment in case["bracket_holding_moment_Nmm"]]))
        name, largest = max(((run, abs(moments[1])) for run, moments in per), key=lambda item: item[1])
        out[unit] = {"about_the_bar": [min(m[0] for _, m in per), max(m[0] for _, m in per)],
                     "about_the_upright": [min(m[1] for _, m in per), max(m[1] for _, m in per)],
                     "largest_about_the_upright": largest, "in_run": name}
    return out


def signed(case: dict, bound: str) -> list[dict]:
    """The components of a case at a bound, N and N mm, in every combination of the signs the case asks for."""
    base = {unit: float(case.get(KEYS[unit], {}).get(bound, 0.0)) for unit in UNITS}
    both = case.get("run_both_signs_of") or []
    out = []
    for signs in itertools.product((1.0, -1.0), repeat=len(both)):
        parts = dict(base)
        for unit, sign in zip(both, signs):
            parts[unit] = sign * parts[unit]
        out.append(parts)
    return out


def bolt_loads(face: dict, design: dict, upright: dict, parts: dict, side: int, turn: int) -> tuple[list, list]:
    """The force in the plane of the pad and the pull on each bolt, N.

    side: which face of the pad the bracket sits on. turn: the sense of the moment about the upright axis."""
    points = centres(face)
    count = len(points)
    middle = (sum(x for x, _ in points) / count, sum(y for _, y in points) / count)
    if math.hypot(middle[0] - face["group_side"], middle[1] - face["group_up"]) > 1e-9:
        raise SystemExit("the loads do not act at the middle of the bolt group")
    arms = [(x - middle[0], y - middle[1]) for x, y in points]
    sxx, syy = sum(dx * dx for dx, _ in arms), sum(dy * dy for _, dy in arms)
    sxy = sum(dx * dy for dx, dy in arms)
    fx, fy, fz, mz = (parts[unit] for unit in UNITS)
    # In the plane: a quarter of the force each, and the couple by the distance from the middle.
    in_plane = [math.hypot(fx / count - mz * dy / (sxx + syy), fy / count + mz * dx / (sxx + syy)) for dx, dy in arms]
    # Along the bolts: the moment about the bar that the mount points cannot hold, and the one about the upright axis.
    depth = -(face["bow"] + design["tube_offset"])          # the bracket in front of the mount points
    height = face["group_up"] - design["mount_height"]      # the bracket above the mount points
    about_bar = depth * fy - height * fz
    about_upright = turn * sum(upright[unit] * abs(parts[unit]) for unit in UNITS)
    det = sxx * syy - sxy * sxy
    slope_x = -(sxy * about_bar + syy * about_upright) / det
    slope_y = (sxy * about_upright + sxx * about_bar) / det
    pull = [side * (fz / count + slope_x * dx + slope_y * dy) for dx, dy in arms]
    return in_plane, pull


def demands(face: dict, design: dict, upright: dict, case: dict, bound: str) -> list[tuple[float, float, int]]:
    """For every combination of signs, face and sense, and every bolt: the force in the plane, the pull, the bolt."""
    rows = []
    for parts in signed(case, bound):
        for side in (1, -1):
            for turn in (1, -1):
                in_plane, pull = bolt_loads(face, design, upright, parts, side, turn)
                rows.extend((in_plane[i], max(pull[i], 0.0), i) for i in range(len(in_plane)))
    return rows


def clamp_needed(rows: list, friction: float) -> float:
    """The clamp load the most demanding bolt has to keep at a friction between the faces, N."""
    return max(in_plane / friction + pull for in_plane, pull, _ in rows)


def friction_needed(rows: list, clamp: float) -> float | None:
    """The friction between the faces the most demanding bolt needs at a clamp load. None where the pull on a
    bolt uses up its clamp load."""
    worst = 0.0
    for in_plane, pull, _ in rows:
        left = clamp - pull
        if left <= 0.0:
            return None
        worst = max(worst, in_plane / left)
    return worst


def patterns(face: dict, study: dict, used: dict) -> list[dict]:
    """The interface at every combination of the ends of the ranges the registered inputs ask a study to cover."""
    photo = study["photo_estimates"]
    values = {**photo["bolt_pattern"]["values_mm"], **photo["bend"]["values_mm"]}
    for key, name in used.items():
        if float(values[name]["study"]) != float(face[key]):
            raise SystemExit(f"{key} of the model is not the study value of {name}")
    keys = list(used)
    out = []
    for corner in itertools.product(*[values[used[key]]["cover"] for key in keys]):
        out.append({**face, **{key: float(end) for key, end in zip(keys, corner)}})
    return out


def beyond(value: float | None, limit: float) -> bool:
    return value is None or value > limit


def state(low: float | None, high: float | None, faces: dict) -> str:
    """low: the friction needed with the most clamp load, at its lowest over the covered ranges.
    high: the friction needed with the least clamp load, at its highest over them."""
    if not beyond(high, faces["low"]):
        return "holds"
    if beyond(low, faces["high"]):
        return "does not hold"
    return "depends"


# ---- the record -------------------------------------------------------------------------------------------------

def rounded(value: float | None, digits: int) -> float | None:
    return None if value is None else round(value, digits)


def lowest(values: list) -> float | None:
    """The lowest friction of a list in which None stands for more than any friction."""
    known = [value for value in values if value is not None]
    return min(known) if known else None


def highest(values: list) -> float | None:
    return None if any(value is None for value in values) else max(values)


def registered(inputs: dict, parts_list: dict) -> None:
    """The three rows of the parts list are those the inputs name."""
    rows = {row["position"]: row for row in parts_list["assembly"]}
    for key in ("bolts", "nuts", "washers"):
        named = inputs["registered"][key]
        row = rows[named["position"]]
        if (row["quantity"], row["designation"]) != (named["quantity"], named["designation"]):
            raise SystemExit(f"the parts list does not hold the {key} the inputs name")


def build() -> tuple[str, str]:
    inputs = load(HERE / "inputs.json")
    for name, path in READ.items():
        if sha256(path) != inputs["read_sha256"][name]:
            raise SystemExit(f"{name} is not the file the inputs were written for")
    loads, study = load(READ["loads-v2.json"]), load(READ["study-inputs.json"])
    registered(inputs, load(READ["requirements.json"]))
    source = READ["carrier_model.py"].read_text(encoding="utf-8")
    face, design = constant(source, "INTERFACE"), constant(source, "DESIGN")
    if design["bolt_hole"] != inputs["fastener"]["hole_mm"]:
        raise SystemExit("the hole of the inputs is not the hole of the model")
    in_runs = held(load(READ["runs.json"])["runs"])
    upright = {unit: in_runs[unit]["largest_about_the_upright"] for unit in UNITS}
    covered = patterns(face, study, inputs["interface_estimates"]["used"])
    kept = keeps(inputs)
    faces = inputs["friction"]["faces"]
    d = inputs["fastener"]["thread"]["d_mm"]
    sheets = inputs["if_it_slips"]["sheet_mm"]
    judged = inputs["states"]["judged"]

    cases = {}
    counts = {bound: {} for bound in inputs["loads"]["bounds"]}
    for case in loads["cases"]:
        entry = {"tier": case["tier"], "both_signs_of": case.get("run_both_signs_of") or [], "bounds": {}}
        for bound in inputs["loads"]["bounds"]:
            rows = demands(face, design, upright, case, bound)
            over = [demands(pattern, design, upright, case, bound) for pattern in covered]
            in_plane, at = max((row[0], row[2]) for row in rows)
            pull, pulled = max((row[1], row[2]) for row in rows)
            classes = {}
            for name, bolt in kept["classes"].items():
                here = {"with_the_most_clamp_load": friction_needed(rows, bolt["most"]),
                        "with_the_least_clamp_load": friction_needed(rows, bolt["least"])}
                low = lowest([friction_needed(rows, bolt["most"])] + [friction_needed(other, bolt["most"]) for other in over])
                high = highest([friction_needed(rows, bolt["least"])] + [friction_needed(other, bolt["least"]) for other in over])
                verdict = state(low, high, faces) if case["tier"] in judged else None
                classes[name] = {"friction_needed_at_the_study_values": {key: rounded(value, 4) for key, value in here.items()},
                                 "friction_needed_over_the_covered_ranges": {"lowest_with_the_most_clamp_load": rounded(low, 4),
                                                                             "highest_with_the_least_clamp_load": rounded(high, 4)},
                                 "state": verdict}
                if verdict is not None:
                    tally = counts[bound].setdefault(case["tier"], {}).setdefault(name, {"holds": 0, "depends": 0, "does not hold": 0})
                    tally[verdict] += 1
            entry["bounds"][bound] = {
                "components": {KEYS[unit]: float(case.get(KEYS[unit], {}).get(bound, 0.0)) for unit in UNITS},
                "at_the_study_values": {
                    "in_the_plane_on_the_most_loaded_bolt_N": round(in_plane, 1), "that_bolt": BOLTS[at],
                    "largest_pull_on_a_bolt_N": round(pull, 1), "pulled_bolt": BOLTS[pulled],
                    "clamp_load_needed_N": {"at_the_highest_friction": round(clamp_needed(rows, faces["high"]), 1),
                                            "at_the_lowest_friction": round(clamp_needed(rows, faces["low"]), 1)}},
                "clamp_load_needed_at_the_lowest_friction_over_the_covered_ranges_N":
                    round(max(clamp_needed(other, faces["low"]) for other in [rows] + over), 1),
                "classes": classes,
                "if_it_slips": {"bearing_MPa": {f"{sheet:g}": round(in_plane / (d * sheet), 1) for sheet in sheets},
                                "shear_MPa": round(in_plane / kept["thread"]["stress_area"], 1)},
            }
        cases[case["name"]] = entry

    cut = kept["thread"]
    summary = {
        "schema": "993-eng-carrier-bolted-joint-summary/1",
        "generated_by": (HERE / "joint.py").relative_to(ROOT).as_posix(),
        "part_id": inputs["part_id"], "part_number": inputs["part_number"],
        "safety_class": inputs["safety_class"], "catalogue_status": inputs["catalogue_status"],
        "what_this_is": inputs["what_this_is"],
        "physical_validation": False, "strength_pass": None, "manufacturing_authorized": False,
        "fills_measurement_plan_dimensions": [],
        "inputs_sha256": sha256(HERE / "inputs.json"),
        "read_sha256": {name: sha256(path) for name, path in READ.items()},
        "registered": {key: inputs["registered"][key] for key in ("bolts", "nuts", "washers", "not_registered")},
        "bolt_centres_mm": {BOLTS[i]: [round(x, 3), round(y, 3)] for i, (x, y) in enumerate(centres(face))},
        "covered_patterns": len(covered),
        "thread": {"pitch_diameter_mm": round(cut["d2"], 4), "minor_diameter_mm": round(cut["d3"], 4),
                   "stress_area_mm2": round(cut["stress_area"], 3)},
        "bracket_moments": {
            "about_the_bar_per_unit_load": {"FY": -(face["bow"] + design["tube_offset"]),
                                            "FZ": -(face["group_up"] - design["mount_height"])},
            "about_the_upright_per_unit_load": {unit: round(upright[unit], 6) for unit in UNITS},
            "in_the_runs_of_the_pad_height_study": {
                unit: {"about_the_bar": [round(value, 6) for value in in_runs[unit]["about_the_bar"]],
                       "about_the_upright": [round(value, 6) for value in in_runs[unit]["about_the_upright"]],
                       "largest_about_the_upright_in_run": in_runs[unit]["in_run"]} for unit in UNITS},
            "units": "N mm per N; for the couple MZ, N mm per N mm"},
        "embedding": {"settles_micrometres": {end: round(kept["settles"][end], 2) for end in ENDS},
                      "bolt_gives_micrometres_per_kN": {"at_the_short_grip": round(kept["give"]["high"] * 1e6, 4),
                                                        "at_the_long_grip": round(kept["give"]["low"] * 1e6, 4)},
                      "loss_N": {end: round(kept["loss"][end], 1) for end in ENDS}},
        "classes": {name: {"permitted_assembly_preload_N": round(bolt["permitted"], 1),
                           "torque_that_gives_it_at_the_lowest_friction_Nm": round(bolt["torque"] / 1000, 1),
                           "after_the_scatter_of_tightening_N": {end: round(bolt["after"][end], 1) for end in ENDS},
                           "most_clamp_load_N": round(bolt["most"], 1), "least_clamp_load_N": round(bolt["least"], 1),
                           "shear_strength_of_the_shank_MPa": round(bolt["shear_strength"], 1)}
                    for name, bolt in kept["classes"].items()},
        "friction_between_the_faces": faces,
        "states": {key: inputs["states"][key] for key in ("holds", "does not hold", "depends", "judged", "not_judged")},
        "counts": counts,
        "cases": cases,
        "limits": inputs["limits"],
    }
    return json.dumps(summary, indent=2, ensure_ascii=False) + "\n", listed(summary)


# ---- the page ---------------------------------------------------------------------------------------------------

def kn(newtons: float) -> str:
    return f"{newtons / 1000:.1f}"


def rub(value: float | None, faces: dict) -> str:
    """A friction for the page: two decimals, and four where two would read as a limit the value lies beyond."""
    if value is None:
        return "no clamp load left"
    text = f"{value:.2f}"
    if any(float(text) == limit and value != limit for limit in (faces["low"], faces["high"])):
        text = f"{value:.4f}"
    return text


def listed(summary: dict) -> str:
    """The results block of the README: every number in it is read from the summary."""
    classes, faces = summary["classes"], summary["friction_between_the_faces"]
    names = list(classes)
    bed = summary["embedding"]
    out = ["**What an M10 bolt keeps under the assumptions**", "",
           "| | " + " | ".join(f"Class {name}" for name in names) + " |", "|---|" + "---:|" * len(names)]

    def line(label: str, cell) -> None:
        out.append(f"| {label} | " + " | ".join(cell(classes[name]) for name in names) + " |")

    line("Permitted assembly preload, kN", lambda c: kn(c["permitted_assembly_preload_N"]))
    line("Torque that gives it at the lowest friction in thread and under the head, N·m",
         lambda c: f"{c['torque_that_gives_it_at_the_lowest_friction_Nm']:.0f}")
    line("After the scatter of tightening, kN",
         lambda c: f"{kn(c['after_the_scatter_of_tightening_N']['low'])} to {kn(c['after_the_scatter_of_tightening_N']['high'])}")
    line("Loss by embedding, guide values, kN", lambda c: f"{kn(bed['loss_N']['low'])} to {kn(bed['loss_N']['high'])}")
    line("Most clamp load, kN", lambda c: kn(c["most_clamp_load_N"]))
    line("Least clamp load, kN", lambda c: kn(c["least_clamp_load_N"]))
    line("Shear strength of the shank, MPa", lambda c: f"{c['shear_strength_of_the_shank_MPa']:.0f}")
    out += ["", f"The guide values let the joint settle by {bed['settles_micrometres']['low']:g} to "
                f"{bed['settles_micrometres']['high']:g} µm. The bolt gives "
                f"{bed['bolt_gives_micrometres_per_kN']['at_the_short_grip']:.2f} µm per kN at the short grip and "
                f"{bed['bolt_gives_micrometres_per_kN']['at_the_long_grip']:.2f} at the long one.", ""]

    out += ["**What the joint has to carry, at the study values**", "",
            f"| Case | Tier | Load | In the plane, on the most loaded bolt, N | Largest pull on a bolt, N "
            f"| Clamp load needed at friction {faces['high']:.2f}, kN | at friction {faces['low']:.2f}, kN |",
            "|---|---|---|---:|---:|---:|---:|"]
    for case, entry in summary["cases"].items():
        for bound, row in entry["bounds"].items():
            here = row["at_the_study_values"]
            out.append(f"| {case} | {entry['tier']} | {WORDS[bound]} | {here['in_the_plane_on_the_most_loaded_bolt_N']:.0f} "
                       f"| {here['largest_pull_on_a_bolt_N']:.0f} | {kn(here['clamp_load_needed_N']['at_the_highest_friction'])} "
                       f"| {kn(here['clamp_load_needed_N']['at_the_lowest_friction'])} |")

    out += ["", "**Whether friction holds it**", "",
            "Friction needed between the faces: from the most clamp load to the least, over the covered ranges of the "
            f"estimates from photographs. The faces are taken to give {faces['low']:.2f} to {faces['high']:.2f}.", "",
            "| Case | Tier | Load | " + " | ".join(f"Class {name}: friction needed | state" for name in names) + " |",
            "|---|---|---|" + "---|---|" * len(names)]
    for case, entry in summary["cases"].items():
        for bound, row in entry["bounds"].items():
            cells = []
            for name in names:
                span = row["classes"][name]["friction_needed_over_the_covered_ranges"]
                cells.append(f"{rub(span['lowest_with_the_most_clamp_load'], faces)} to {rub(span['highest_with_the_least_clamp_load'], faces)} "
                             f"| {row['classes'][name]['state'] or 'not judged'}")
            out.append(f"| {case} | {entry['tier']} | {WORDS[bound]} | " + " | ".join(cells) + " |")

    out += ["", "**How many cases hold**", "",
            "| Tier | Load | " + " | ".join(f"Class {name}: holds | depends | does not hold" for name in names) + " |",
            "|---|---|" + "---:|---:|---:|" * len(names)]
    for tier in summary["states"]["judged"]:
        for bound, tiers in summary["counts"].items():
            tally = tiers[tier]
            out.append(f"| {tier} | {WORDS[bound]} | "
                       + " | ".join(f"{tally[name]['holds']} | {tally[name]['depends']} | {tally[name]['does not hold']}" for name in names)
                       + " |")

    sheets = list(next(iter(summary["cases"].values()))["bounds"]["max"]["if_it_slips"]["bearing_MPa"])
    out += ["", "**If it slips**", "",
            "| Case | Load | " + " | ".join(f"Bearing pressure, sheet of {sheet} mm, MPa" for sheet in sheets)
            + " | Shear stress in the shank, MPa |", "|---|---|" + "---:|" * (len(sheets) + 1)]
    for case, entry in summary["cases"].items():
        for bound, row in entry["bounds"].items():
            slip = row["if_it_slips"]
            out.append(f"| {case} | {WORDS[bound]} | " + " | ".join(f"{slip['bearing_MPa'][sheet]:.0f}" for sheet in sheets)
                       + f" | {slip['shear_MPa']:.0f} |")

    moments = summary["bracket_moments"]
    runs = moments["in_the_runs_of_the_pad_height_study"]
    out += ["", "**The moments the bracket passes into the pad**", "",
            f"- About the bar, by statics: {abs(moments['about_the_bar_per_unit_load']['FY']):g} N·mm per N of load in the plane "
            f"of the pad and {abs(moments['about_the_bar_per_unit_load']['FZ']):g} N·mm per N of load through it. The 48 runs of "
            f"the pad-height study give {abs(runs['FY']['about_the_bar'][0]):g} and {abs(runs['FZ']['about_the_bar'][0]):g}.",
            f"- About the upright axis, the largest in those runs: {moments['about_the_upright_per_unit_load']['FX']:.1f} N·mm "
            f"per N of load along the bar (run `{runs['FX']['largest_about_the_upright_in_run']}`; the smallest is "
            f"{min(abs(value) for value in runs['FX']['about_the_upright']):.1f}), "
            f"{moments['about_the_upright_per_unit_load']['FY']:.2f} per N in the plane of the pad, "
            f"{moments['about_the_upright_per_unit_load']['FZ']:.2f} per N through it, and "
            f"{moments['about_the_upright_per_unit_load']['MZ'] * 1000:.1f} N·mm per N·m of the couple."]
    return "\n".join(out) + "\n"


def with_block(readme: str, block: str) -> str:
    head, rest = readme.split(START)
    _, tail = rest.split(END)
    return f"{head}{START}\n{block}{END}{tail}"


def main() -> int:
    record, block = build()
    paths = {"summary.json": HERE / "summary.json", "README.md": HERE / "README.md"}
    readme = paths["README.md"].read_text(encoding="utf-8")
    written = {"summary.json": record, "README.md": with_block(readme, block)}
    if "--check" in sys.argv[1:]:
        wrong = [name for name, path in paths.items() if not path.exists() or path.read_text(encoding="utf-8") != written[name]]
        print("not what joint.py writes: " + ", ".join(wrong) if wrong else "summary.json and README.md are what joint.py writes")
        return 1 if wrong else 0
    for name, path in paths.items():
        path.write_text(written[name], encoding="utf-8")
    print(f"wrote {', '.join(paths)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
