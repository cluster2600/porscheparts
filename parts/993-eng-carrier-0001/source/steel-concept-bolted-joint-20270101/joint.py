#!/usr/bin/env python3
"""Screening of the bolted joint between the central pad of the steel concept and the engine bracket.

Hand formulas on the declared assumptions of inputs.json, which was committed before this script was first run
on it. For every load case of the concept studies it works out what each of the four bolts has to carry, the clamp
load a bolt must keep so that the pad does not slip on the bracket, and sets that against what an M10 bolt keeps
under the assumptions. It runs no solver and reads no stress.

When the page was reviewed, figures were added that say what some of the states rest on. The states themselves
stay those of the inputs.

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
REVIEW = ("added when the page was reviewed, after the results had been seen. The states are those of the frozen inputs "
          "and are not changed; these figures say what some of them rest on")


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
    bolt, tight, bed = inputs["fastener"], inputs["tightening"], inputs["embedding"]
    glide = inputs["friction"]["thread_and_head"]
    d, pitch = bolt["thread"]["d_mm"], bolt["thread"]["pitch_mm"]
    cut = thread(d, pitch)
    microns = bed["micrometres"]

    def settled(inner: int, end: str) -> float:
        return microns["thread"] + 2 * microns["head_or_nut_face"][end] + inner * microns["inner_face"][end]

    def stretch(grip: float) -> float:
        return bolt_give(cut, d, grip, bolt["E_MPa"])

    settles = {end: settled(bed["inner_faces"][end], end) for end in ENDS}
    # The short grip gives the stiff bolt, and with it the large loss: the low loss goes with the long grip.
    give = {"low": stretch(bed["grip_mm"]["high"]), "high": stretch(bed["grip_mm"]["low"])}
    loss = {end: settles[end] / 1000 / give[end] for end in ENDS}
    # Found at review: the largest loss pairs the inner faces of a joint with washers with the grip of one without.
    # The inputs picture two joints: without washers, the fewer inner faces and the short grip; with washers, the
    # more inner faces and the long grip. This is the larger loss of those two, at the rough end of the guide values.
    together = max(settled(bed["inner_faces"][end], "high") / 1000 / stretch(bed["grip_mm"][end]) for end in ENDS)
    # Found at the second reading: the least loss pairs the other two ends. This is the smaller loss of those two
    # joints, at the fine end of the guide values.
    small = min(settled(bed["inner_faces"][end], "low") / 1000 / stretch(bed["grip_mm"][end]) for end in ENDS)
    bearing_mean = (bolt["head_bearing_mm"] + bolt["hole_mm"]) / 2
    classes = {}
    for name, steel in bolt["classes"].items():
        permitted = permitted_preload(cut, pitch, steel["Rp02_MPa"], glide["low"], tight["utilisation_of_yield"])
        after = {end: permitted / tight["scatter"][end] for end in ENDS}
        classes[name] = {"permitted": permitted,
                         "torque": permitted * torque_per_preload(cut, pitch, glide["low"], glide["low"], bearing_mean),
                         "after": after, "most": after["low"], "least": after["high"] - loss["high"],
                         "least_together": after["high"] - together,
                         # Found at the second reading: the most a bolt can keep is the permitted preload less the
                         # least loss. No joint of these guide values loses nothing.
                         "kept_at_most": permitted - loss["low"],
                         "shear_strength": steel["shear_ratio"] * steel["Rm_MPa"]}
    return {"thread": cut, "settles": settles, "give": give, "loss": loss, "loss_together": together,
            "loss_small_together": small, "classes": classes}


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


def sliding(parts: dict, arms: list) -> float:
    """The load, as a multiple of the case, at which four bolts that each hold one unit of friction all slip.

    Added at review. A pad does not slide because its most loaded bolt has reached its friction: the others take
    over until all four slip. For any rigid motion of the pad in its plane, the friction work over the work of the
    load bounds that multiple from above, and the least of those bounds is the limit itself. It is sought on a grid
    of motions (a shift along x, one along y, and a turn scaled by the reach of the bolts) that closes in on the
    least. Infinite where the case has no load in the plane."""
    fx, fy, mz = parts["FX"], parts["FY"], parts["MZ"]
    reach = max(math.hypot(x, y) for x, y in arms)

    def ratio(a: float, b: float) -> tuple[float, float, float]:
        ux, uy, turn = math.cos(b) * math.cos(a), math.cos(b) * math.sin(a), math.sin(b) / reach
        work = ux * fx + uy * fy + turn * mz
        if work <= 0.0:
            return math.inf, a, b
        return sum(math.hypot(ux - turn * y, uy + turn * x) for x, y in arms) / work, a, b

    step = math.pi / 36
    best = min(ratio(step * i, step * j - math.pi / 2) for i in range(72) for j in range(37))
    for _ in range(40):
        _, a0, b0 = best
        best = min([best] + [ratio(a0 + step * i / 4, b0 + step * j / 4) for i in range(-4, 5) for j in range(-4, 5)])
        step /= 2
    return best[0]


def needed_together(pattern: dict, case: dict, bound: str, friction: float) -> float:
    """The clamp load each bolt must keep so that the four do not all slip, with no pull counted, N."""
    arms = [(x - pattern["group_side"], y - pattern["group_up"]) for x, y in centres(pattern)]
    return max(1 / (friction * sliding(parts, arms)) for parts in signed(case, bound))


def holding(parts: dict, arms: list, friction: float, lost: list) -> float:
    """The clamp load each bolt must keep so that the four do not all slip, where bolt i has lost[i] of it, N.

    A rigid motion of the pad slips when the work of the load on it exceeds the friction work of the four bolts, each
    at the clamp load it has left. The clamp load needed is the largest that any motion asks for, sought on a grid
    of motions as in sliding(), coarser at the start. With nothing lost it is what sliding() gives."""
    fx, fy, mz = parts["FX"], parts["FY"], parts["MZ"]
    reach = max(math.hypot(x, y) for x, y in arms)

    def need(a: float, b: float) -> tuple[float, float, float]:
        ux, uy, turn = math.cos(b) * math.cos(a), math.cos(b) * math.sin(a), math.sin(b) / reach
        speeds = [math.hypot(ux - turn * y, uy + turn * x) for x, y in arms]
        work = ux * fx + uy * fy + turn * mz
        return (work / friction + sum(gone * speed for gone, speed in zip(lost, speeds))) / sum(speeds), a, b

    step = math.pi / 18
    best = max(need(step * i, step * j - math.pi / 2) for i in range(36) for j in range(19))
    for _ in range(30):
        _, a0, b0 = best
        best = max([best] + [need(a0 + step * i / 4, b0 + step * j / 4) for i in range(-4, 5) for j in range(-4, 5)])
        step /= 2
    if best[0] < max(lost):
        raise SystemExit("a bolt has lost more than the clamp load found: the search does not cover that")
    return best[0]


def needed_with_pull(pattern: dict, design: dict, upright: dict, case: dict, bound: str, friction: float) -> float:
    """The same with the pull taken off as elsewhere here: a bolt that is pulled loses that much clamp load and one
    that is pressed is credited with nothing, for the worse face and sense, N."""
    arms = [(x - pattern["group_side"], y - pattern["group_up"]) for x, y in centres(pattern)]
    worst = 0.0
    for parts in signed(case, bound):
        for side in (1, -1):
            for turn in (1, -1):
                pulls = bolt_loads(pattern, design, upright, parts, side, turn)[1]
                worst = max(worst, holding(parts, arms, friction, [max(pull, 0.0) for pull in pulls]))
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

MARGIN = 1.2    # an illustration added at the second reading, not a value taken from the guideline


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
    review = {"does_not_hold": [], "would_hold_with_ends_that_go_together": [], "differs_at_the_study_values": [],
              "would_not_hold_with_a_margin_of_a_fifth": []}
    for case in loads["cases"]:
        entry = {"tier": case["tier"], "both_signs_of": case.get("run_both_signs_of") or [], "bounds": {}}
        for bound in inputs["loads"]["bounds"]:
            rows = demands(face, design, upright, case, bound)
            over = [demands(pattern, design, upright, case, bound) for pattern in covered]
            everywhere = [rows] + over
            in_plane, at = max((row[0], row[2]) for row in rows)
            pull, pulled = max((row[1], row[2]) for row in rows)
            classes = {}
            together = None         # worked out only where a state of "does not hold" is looked into
            for name, bolt in kept["classes"].items():
                at_most = [friction_needed(other, bolt["most"]) for other in everywhere]
                at_least = [friction_needed(other, bolt["least"]) for other in everywhere]
                low, high = lowest(at_most), highest(at_least)
                verdict = state(low, high, faces) if case["tier"] in judged else None
                classes[name] = {
                    "friction_needed_at_the_study_values": {"with_the_most_clamp_load": rounded(at_most[0], 4),
                                                            "with_the_least_clamp_load": rounded(at_least[0], 4)},
                    "friction_needed_over_the_covered_ranges": {"lowest_with_the_most_clamp_load": rounded(low, 4),
                                                                "highest_with_the_least_clamp_load": rounded(high, 4)},
                    "state": verdict}
                if verdict is None:
                    continue
                tally = counts[bound].setdefault(case["tier"], {}).setdefault(name, {"holds": 0, "depends": 0, "does not hold": 0})
                tally[verdict] += 1
                # ---- added at review: what the state rests on ----
                which = {"case": case["name"], "load": bound, "class": name}
                alone = state(at_most[0], at_least[0], faces)
                if alone != verdict:
                    review["differs_at_the_study_values"].append({**which, "state": verdict, "at_the_study_values_alone": alone})
                paired = highest([friction_needed(other, bolt["least_together"]) for other in everywhere])
                if verdict != "holds" and not beyond(paired, faces["low"]):
                    review["would_hold_with_ends_that_go_together"].append({**which, "friction_needed": rounded(paired, 4)})
                if verdict == "does not hold":
                    if together is None:
                        together = {
                            "with_no_pull_counted":
                                [needed_together(pattern, case, bound, faces["high"]) for pattern in [face] + covered],
                            "with_the_pull_taken_off":
                                [needed_with_pull(pattern, design, upright, case, bound, faces["high"]) for pattern in [face] + covered]}
                    at_best = lowest([friction_needed(other, bolt["kept_at_most"]) for other in everywhere])
                    review["does_not_hold"].append({
                        **which,
                        "friction_needed": {"with_the_most_clamp_load": rounded(low, 4),
                                            "with_the_most_a_bolt_can_keep": rounded(at_best, 4)},
                        "clamp_load_needed_if_the_pad_slips_only_when_all_four_bolts_slip_N": {
                            key: {"at_the_study_values": round(needs[0], 1),
                                  "lowest_over_the_covered_ranges": round(min(needs), 1),
                                  "highest_over_the_covered_ranges": round(max(needs), 1)} for key, needs in together.items()},
                        "still_does_not_hold": {
                            "with_the_most_a_bolt_can_keep": beyond(at_best, faces["high"]),
                            "if_the_pad_slips_only_when_all_four_bolts_slip":
                                {key: min(needs) > bolt["most"] for key, needs in together.items()},
                            "with_both": {key: min(needs) > bolt["kept_at_most"] for key, needs in together.items()}}})
                if verdict == "holds" and beyond(high * MARGIN, faces["low"]):
                    review["would_not_hold_with_a_margin_of_a_fifth"].append({**which, "friction_needed": rounded(high, 4)})
            entry["bounds"][bound] = {
                "components": {KEYS[unit]: float(case.get(KEYS[unit], {}).get(bound, 0.0)) for unit in UNITS},
                "at_the_study_values": {
                    "in_the_plane_on_the_most_loaded_bolt_N": round(in_plane, 1), "that_bolt": BOLTS[at],
                    "largest_pull_on_a_bolt_N": round(pull, 1), "pulled_bolt": BOLTS[pulled],
                    "clamp_load_needed_N": {"at_the_highest_friction": round(clamp_needed(rows, faces["high"]), 1),
                                            "at_the_lowest_friction": round(clamp_needed(rows, faces["low"]), 1)}},
                "clamp_load_needed_at_the_lowest_friction_over_the_covered_ranges_N":
                    round(max(clamp_needed(other, faces["low"]) for other in everywhere), 1),
                "classes": classes,
                "if_it_slips": {"bearing_MPa": {f"{sheet:g}": round(in_plane / (d * sheet), 1) for sheet in sheets},
                                "shear_MPa": round(in_plane / kept["thread"]["stress_area"], 1)},
            }
        cases[case["name"]] = entry

    cut = kept["thread"]
    summary = {
        "schema": "993-eng-carrier-bolted-joint-summary/2",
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
        "scatter_of_tightening": inputs["tightening"]["scatter"],
        "classes": {name: {"permitted_assembly_preload_N": round(bolt["permitted"], 1),
                           "torque_that_gives_it_at_the_lowest_friction_Nm": round(bolt["torque"] / 1000, 1),
                           "after_the_scatter_of_tightening_N": {end: round(bolt["after"][end], 1) for end in ENDS},
                           "most_clamp_load_N": round(bolt["most"], 1), "least_clamp_load_N": round(bolt["least"], 1),
                           "shear_strength_of_the_bolt_steel_MPa": round(bolt["shear_strength"], 1)}
                    for name, bolt in kept["classes"].items()},
        "friction_between_the_faces": faces,
        "states": {key: inputs["states"][key] for key in ("holds", "does not hold", "depends", "judged", "not_judged")},
        "counts": counts,
        "cases": cases,
        "review": {
            "what": REVIEW,
            "the_most_a_bolt_can_keep_N": {name: round(bolt["kept_at_most"], 1) for name, bolt in kept["classes"].items()},
            "loss_by_embedding_with_ends_that_go_together_N": {"low": round(kept["loss_small_together"], 1),
                                                               "high": round(kept["loss_together"], 1)},
            "least_clamp_load_with_ends_that_go_together_N": {name: round(bolt["least_together"], 1)
                                                              for name, bolt in kept["classes"].items()},
            **review},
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
    bed, scatter, review = summary["embedding"], summary["scatter_of_tightening"], summary["review"]
    out = ["**What an M10 bolt keeps under the assumptions**", "",
           "| | " + " | ".join(f"Class {name}" for name in names) + " |", "|---|" + "---:|" * len(names)]

    def line(label: str, cell) -> None:
        out.append(f"| {label} | " + " | ".join(cell(classes[name]) for name in names) + " |")

    def after(bolt: dict, end: str) -> str:
        return kn(bolt["after_the_scatter_of_tightening_N"][end])

    def named(row: dict) -> str:
        return f"{row['case']} at the {WORDS[row['load']]} load with class {row['class']}"

    line("Permitted assembly preload, kN", lambda c: kn(c["permitted_assembly_preload_N"]))
    line("Torque that gives it at the lowest friction in thread and under the head, N·m",
         lambda c: f"{c['torque_that_gives_it_at_the_lowest_friction_Nm']:.0f}")
    line(f"Least preload after tightening, at a scatter of {scatter['low']:g} and of {scatter['high']:g}, kN",
         lambda c: f"{after(c, 'low')} and {after(c, 'high')}")
    line("Loss by embedding, guide values, kN", lambda c: f"{kn(bed['loss_N']['low'])} to {kn(bed['loss_N']['high'])}")
    line(f'"Most clamp load": the least preload at a scatter of {scatter["low"]:g}, nothing lost, kN',
         lambda c: kn(c["most_clamp_load_N"]))
    line(f'"Least clamp load": the least preload at a scatter of {scatter["high"]:g}, less the largest loss, kN',
         lambda c: kn(c["least_clamp_load_N"]))
    out.append("| The most a bolt can keep (added at review): the permitted preload less the least loss, kN | "
               + " | ".join(kn(review["the_most_a_bolt_can_keep_N"][name]) for name in names) + " |")
    out += ["", f"The guide values let the joint settle by {bed['settles_micrometres']['low']:g} to "
                f"{bed['settles_micrometres']['high']:g} µm. The bolt stretches by "
                f"{bed['bolt_gives_micrometres_per_kN']['at_the_short_grip']:.2f} µm per kN at the short grip and by "
                f"{bed['bolt_gives_micrometres_per_kN']['at_the_long_grip']:.2f} at the long one. The torque is what these "
                "assumptions give, for information: no tightening torque is registered for this joint.", ""]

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

    marked = {(row["case"], row["load"], row["class"]) for row in review["does_not_hold"]
              if not any(row["still_does_not_hold"]["with_both"].values())}
    parted = []
    out += ["", "**Whether friction holds it**", "",
            'Friction needed between the faces: from the "most clamp load" to the "least", over the covered ranges of the '
            f"estimates from photographs. The faces are taken to give {faces['low']:.2f} to {faces['high']:.2f}.", "",
            "| Case | Tier | Load | " + " | ".join(f"Class {name}: friction needed | state" for name in names) + " |",
            "|---|---|---|" + "---|---|" * len(names)]
    for case, entry in summary["cases"].items():
        for bound, row in entry["bounds"].items():
            cells = []
            for name in names:
                span = row["classes"][name]["friction_needed_over_the_covered_ranges"]
                low, high = span["lowest_with_the_most_clamp_load"], span["highest_with_the_least_clamp_load"]
                mark = " \\*" if (case, bound, name) in marked else ""
                cells.append(f"{rub(low, faces)} to {rub(high, faces)} | {row['classes'][name]['state'] or 'not judged'}{mark}")
                parted += [f"{case} at the {WORDS[bound]} load with the {end} clamp load of class {name}"
                           for end, value in (("most", low), ("least", high)) if value is None]
            out.append(f"| {case} | {entry['tier']} | {WORDS[bound]} | " + " | ".join(cells) + " |")
    out += ["", "A friction is printed with four decimals where two would not show on which side of a limit it lies."]
    if parted:
        out += ["", '"No clamp load left": the pull on a bolt is larger than its clamp load, so the faces would part. '
                    "It occurs in " + "; ".join(parted) + "."]
    if marked:
        out += ["", "\\* By the rule of the frozen inputs. The state does not survive the review: see the table on what "
                    "such a state rests on."]

    out += ["", "**How many cases hold**", "",
            "| Tier | Load | " + " | ".join(f"Class {name}: holds | depends | does not hold" for name in names) + " |",
            "|---|---|" + "---:|---:|---:|" * len(names)]
    for tier in summary["states"]["judged"]:
        for bound, tiers in summary["counts"].items():
            tally = tiers[tier]
            out.append(f"| {tier} | {WORDS[bound]} | "
                       + " | ".join(f"{tally[name]['holds']} | {tally[name]['depends']} | {tally[name]['does not hold']}"
                                    for name in names) + " |")
    if marked:
        out += ["", "The counts are by the rule of the frozen inputs: the marked states are in the last column."]

    out += ["", '**What a state of "does not hold" rests on** (added at review)', ""]
    if review["does_not_hold"]:
        out += ["The friction needed is the lowest over the covered ranges, to be set against the highest friction of the "
                f"faces, {faces['high']:.2f}. The most a bolt can keep is the permitted preload less the least loss by "
                "embedding. The clamp load needed for the pad as a whole is at that friction, from its lowest to its highest "
                "over the covered ranges. It is given twice: with no pull counted, and with the pull taken off as elsewhere here, "
                "where a bolt that is pulled loses that much clamp load and one that is pressed is credited with nothing.", "",
                '| Case | Load | Class | Friction needed with the "most clamp load" | with the most a bolt can keep '
                "| Clamp load needed if the pad slips only as a whole, no pull counted, kN "
                '| the same, pull taken off, kN | "Most clamp load", kN | The most a bolt can keep, kN |',
                "|---|---|---|---:|---:|---:|---:|---:|---:|"]
        says = {True: "still does not hold", False: "depends"}

        def both_ways(pair: dict) -> str:
            free, off = says[pair["with_no_pull_counted"]], says[pair["with_the_pull_taken_off"]]
            return f"{free} either way" if free == off else f"{free} with no pull counted and {off} with the pull taken off"

        notes = []
        for row in review["does_not_hold"]:
            bolt, still = classes[row["class"]], row["still_does_not_hold"]
            need = row["clamp_load_needed_if_the_pad_slips_only_when_all_four_bolts_slip_N"]
            spans = [f"{kn(need[key]['lowest_over_the_covered_ranges'])} to {kn(need[key]['highest_over_the_covered_ranges'])}"
                     for key in ("with_no_pull_counted", "with_the_pull_taken_off")]
            out.append(f"| {row['case']} | {WORDS[row['load']]} | {row['class']} "
                       f"| {rub(row['friction_needed']['with_the_most_clamp_load'], faces)} "
                       f"| {rub(row['friction_needed']['with_the_most_a_bolt_can_keep'], faces)} "
                       f"| {spans[0]} | {spans[1]} "
                       f"| {kn(bolt['most_clamp_load_N'])} | {kn(review['the_most_a_bolt_can_keep_N'][row['class']])} |")
            notes.append(f"- Class {row['class']}, {row['case']} at the {WORDS[row['load']]} load: with the most a bolt can keep "
                         f"it {says[still['with_the_most_a_bolt_can_keep']]}; if the pad slips only as a whole it "
                         f"{both_ways(still['if_the_pad_slips_only_when_all_four_bolts_slip'])}; with both it "
                         f"{both_ways(still['with_both'])}.")
        out += [""] + notes
    else:
        out.append("No judged case has that state.")
    paired, would = review["least_clamp_load_with_ends_that_go_together_N"], review["would_hold_with_ends_that_go_together"]
    span = review["loss_by_embedding_with_ends_that_go_together_N"]
    out += ["", "With a grip and inner faces that go together the loss by embedding is "
                f"{kn(span['low'])} to {kn(span['high'])} kN, and the least clamp load is "
                + " and ".join(f"{kn(paired[name])} kN with class {name}" for name in names) + ". "
                + ("These entries would then hold: " + "; ".join(named(row) for row in would) + "." if would
                   else "No further entry would then hold.")]
    differs = review["differs_at_the_study_values"]
    out += ["", ("At the study values alone these entries would read otherwise: "
                 + "; ".join(f"{named(row)}, {row['at_the_study_values_alone']} (over the covered ranges: {row['state']})"
                             for row in differs) + "." if differs
                 else "No entry would read otherwise at the study values alone.")]
    thin = review["would_not_hold_with_a_margin_of_a_fifth"]
    out += ["", "No margin against slipping is applied. With a margin of a fifth, which is an illustration and not a value "
                "taken from the guideline, "
                + ("these entries would no longer hold: " + "; ".join(named(row) for row in thin) + "." if thin
                   else "every entry that holds would still hold.")]

    sheets = list(next(iter(summary["cases"].values()))["bounds"]["max"]["if_it_slips"]["bearing_MPa"])
    out += ["", "**If it slips**", "",
            "| Case | Load | " + " | ".join(f"Bearing pressure, sheet of {sheet} mm, MPa" for sheet in sheets)
            + " | Shear stress on the stress area of the thread, MPa |", "|---|---|" + "---:|" * (len(sheets) + 1)]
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
        wrong = [name for name, path in paths.items()
                 if not path.exists() or path.read_text(encoding="utf-8") != written[name]]
        print("not what joint.py writes: " + ", ".join(wrong) if wrong else "summary.json and README.md are what joint.py writes")
        return 1 if wrong else 0
    for name, path in paths.items():
        path.write_text(written[name], encoding="utf-8")
    print(f"wrote {', '.join(paths)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
