"""Tests for the screening of the bolted joint of the steel concept of the 993 Turbo engine carrier (1 January 2027).

joint.py works out, by hand formulas on the declared assumptions of inputs.json, what the four bolts between the
central pad and the engine bracket have to carry and whether friction holds the pad. These tests do not take its
word for what they can work out themselves:

- the record and the results block of the README are what joint.py writes from the committed files;
- inputs.json is the file that was committed before joint.py was first run, and the files read are as they are;
- the three rows of the parts list are those the inputs name;
- the permitted preload and the tightening torque are derived here from the yield condition and set against the
  values a public handbook of a fastener maker tabulates from VDI 2230 for M10;
- the loads on the bolts are worked out here a second way, and they balance the loads of every case;
- the moments the bracket passes into the pad are set against the run records of the pad-height study;
- the clamp loads, the friction needed at the study values and over the covered ranges, the states, their counts,
  and the bearing and shear values are worked out here from the inputs;
- what the review added is worked out here too: the load at which all four bolts slip is found by a search of its
  own, with the proof that it is the limit and not only a bound;
- the rows of every table of the page are built here from the record, with formats written here;
- the five statements of "What the results say" are pinned, and those that name cases are set against the record;
- the page and the record say what the screening is not, and the folder holds the four files and nothing else.

No test can see whether the assumptions are right. They are declared, not checked.
"""
from __future__ import annotations

import ast
import hashlib
import importlib.util
import itertools
import json
import math
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "parts" / "993-eng-carrier-0001" / "source"
HERE = SOURCE / "steel-concept-bolted-joint-20270101"
BASE = SOURCE / "steel-concept-20261230"
PAD = SOURCE / "steel-concept-pad-height-20270101"
READ = {"loads-v2.json": BASE / "loads-v2.json", "carrier_model.py": BASE / "carrier_model.py",
        "study-inputs.json": SOURCE / "web-geometry-20261223" / "study-inputs.json",
        "runs.json": PAD / "results" / "runs.json", "requirements.json": SOURCE / "pet-redo" / "requirements.json"}
FROZEN = "36f3a0c1f2c81869dd13205ad0602c140c65bc2f43e4016816c77059225cda51"    # inputs.json as committed in f0ddb730
UNITS = ("FX", "FY", "FZ", "MZ")
KEYS = {"FX": "FX_N", "FY": "FY_N", "FZ": "FZ_N", "MZ": "MZ_Nmm"}
BOLTS = ("upper left", "upper right", "lower left", "lower right")
BOUNDS = ("nominal", "max")
LEVELS = {"nominal": "nominal", "max": "highest"}
CLASSES = ("8.8", "10.9")
TALLY = ("holds", "depends", "does not hold")
LABELS = ("accurate", "fitted", "tested", "safe", "released", "approved", "certified", "validated", "verified")
# M10, as a public handbook of a fastener maker tabulates it from VDI 2230: friction, preload in kN, torque in N m.
TABULATED = {"8.8": [(0.08, 31.0, 36.0), (0.12, 29.6, 48.0)], "10.9": [(0.12, 43.4, None)]}
# "What the results say", statement by statement.
SAYS = [
    "- **With class 8.8 one case does not hold at any clamp load a bolt can keep. With class 10.9 there is no such "
    "case.** The case is the clutch "
    "engagement in first gear at the highest load, where the couple about the normal of the pad loads the bolts about "
    "as much as the vertical load of the case does. By the rule of the frozen inputs it does not hold with either "
    "class. The review tried that state at the favourable end of the assumptions: the most a bolt can keep, which is "
    "the permitted preload less the least loss by embedding, and a pad that slips only as a whole. With class 10.9 the "
    'state falls to "depends" on the clamp load alone: by the rule of the most loaded bolt the case slips at the "most '
    'clamp load" of the inputs and no longer at the most a bolt can keep. With class 8.8 it stands: even then the four '
    "bolts keep less "
    "than the pad needs, whether the pull is counted or not.",
    '- **With class 8.8 no judged case holds by the rule of the frozen inputs.** The "least clamp load" is small: in a '
    "grip this short the guide values for embedding take most of the preload that the larger scatter leaves. The "
    'static load at the nominal level misses "holds" by a hair, at one end of the ranges from photographs. And the rule '
    "pairs the short grip with the face count of a joint with washers, which do not go together. With ends that do, "
    "four entries would hold with class 8.8, all at the nominal load level: the static load, cornering, braking and "
    "the fore-and-aft abuse case.",
    "- **With class 10.9 the static load, cornering, braking and the fore-and-aft abuse case hold at both load levels, "
    "and the rough road upwards at the nominal level.** Every other judged entry depends on the assumptions, but for "
    "the one of the first point. One of those that depend, the sideways kerb case at the nominal level, would hold "
    "with a loss by embedding whose ends go together. The class stands for a tightening here: the tightening of each "
    "bolt is taken to aim at the permitted preload of its class, at which the stress in the bolt reaches nine tenths "
    "of the yield point while it is tightened, and no torque is registered for this joint. A bolt of class 10.9 "
    "tightened only "
    'as far as one of class 8.8 keeps what class 8.8 keeps. "Holds" stands for these assumptions only: that '
    "tightening, the two finer classes of roughness, the friction class taken for thread and head, the stretch of the "
    "bolt as worked out here, and no margin. A rougher face, a stiffer bolt or a margin each takes from it. The "
    "entries that a margin of a fifth would take are named under the tables.",
    "- Where the joint holds, the load passes through the clamped faces, which the washer and face joints of the "
    "pad-height study idealise. Where it slips, the bolts bear on the walls of their holes, which its hole joint "
    "idealises. This screening cannot say which the real joint does, and it changes no verdict of that study.",
    "- The bearing pressures and shear stresses are compared with nothing: no limit for either is declared for the "
    "concept. They are those of the most loaded bolt, with the load shared among the four as before slipping, and not "
    "those of four bolts bearing alike, as `inputs.json` has it. In holes "
    "larger than the bolts one of them can bear alone before the others touch. The bolt is taken as threaded over the "
    "whole grip, so the holes would bear on thread crests. A joint that slips back and forth can work loose; whether "
    "this one would is not examined.",
]
# Each stands once on the page.
PINNED = (
    "> Concept only, not for manufacture.",
    "verification of a bolted joint and not a statement about the real joint, and nothing",
    "supports a claim of fit, strength, fatigue life or manufacture.",
    "VDI 2230 itself was not read.",
    "allowed for concept studies only by [decision 0026]",
    "Two more have a range there and change nothing in this model",
    "it is known from runs at the study values only",
    "It is taken at the largest value any of those runs shows.",
    "each bolt takes a quarter of the force",
    "pad and bracket taken as rigid where embedding is worked out, which gives the largest loss",
    "the whole pull on a bolt taken off its clamp load",
    "The material of the bracket is not known, and paint or a coating is not covered.",
    "`inputs.json` was committed before `joint.py` was first run on it.",
    "The freeze therefore protects the states only from the output of the script: no input could be chosen to suit a "
    "result it had printed. It does not protect the range of the clamp load, on which most of them turn, and the hand "
    "estimates had already shown which way some cases would go.",
    'Whether a state of "does not hold" survives the review rests wholly on figures worked out after the freeze.',
    'A state that does not survive the review carries a mark in the table "Whether friction holds it".',
    "They describe the set of assumptions, not the joint:",
    'a case **holds** when the most loaded bolt does not slip with the "least clamp load" and the lowest friction, at '
    "the study values and at every covered combination. It carries no margin against slipping;",
    'it **does not hold** when that bolt slips with the "most clamp load" and the highest friction, at the study '
    "values and at every covered combination;",
    'The "most clamp load" of the inputs is not the most a bolt can carry.',
    "The retention case is reported, not judged, as the load cases have it.",
    "it changes no verdict of that study",
    "are compared with nothing: no limit for either is declared for the concept",
    "`inputs.json` is frozen and is not corrected.",
    "were worked out after the results had been seen",
    '**The "most clamp load" is not the most.**',
    '**The most loaded bolt is the wrong rule for "does not hold".**',
    'A state of "does not hold" has to be tried at the favourable end, and that is the most a bolt can keep: the '
    "permitted preload less the least loss by embedding.",
    "It gives it twice: with no pull counted, and with the pull taken off as elsewhere here, which credits nothing to a "
    "bolt that is pressed. The first leaves out what the pull does to the faces; the second counts where it unloads "
    "them and not where it loads them. With both counted the figure lies between the two, because the worse face is "
    "taken.",
    "The table on what such a state rests on gives the clamp load needed for that, worked out as the limit load of four "
    "friction patches.",
    "Before the pad slips as a whole, the most loaded bolt slips where it sits: in the case of that table it does so "
    "with class 8.8 at every clamp load a bolt can keep.",
    "That reader also worked out, by a static method of its own, the two clamp loads that the record gives for the "
    "study values, and found the same.",
    "A third reader, an AI model again, then set each of those findings against the page as changed.",
    "The least loss pairs the other two ends and errs towards holding.",
    'The author had tried the state of "does not hold" at the permitted preload with nothing lost, although the guide '
    "values of this page give a loss for every joint, and had written that no case was shown to slip. With the least "
    "loss counted the state stands for class 8.8, and the page now says so.",
    'Which way the other choices lean. Two of them are worked out: the pull, in the table on what a state of "does not '
    'hold" rests on, and a margin of a fifth, under it:',
    "towards holding, where the pad is let slip only as a whole: the friction taken to stay at its full value while the "
    "first bolts slide, the load applied once and not back and forth, and the four bolts taken to be tightened alike.",
    "**The largest loss by embedding pairs ends that do not go together**",
    "**A state can read otherwise at the study values.**",
    'towards slipping, which suits "holds" and not "does not hold": the whole pull taken off the clamp load; nothing '
    "credited to a bolt that is pressed; the moment about the upright axis at the largest value of the runs; the worse "
    "face and sense; rigid plates where embedding is worked out;",
    "towards holding: tightening taken to reach the permitted preload at the lowest friction in the thread; the two "
    "finer classes of roughness;",
    'No margin against slipping is applied, though the guideline asks for one: "holds" means no more than that the '
    "limit is not reached.",
    "Loss of preload by temperature, by creep of a coating or by relaxation.",
    'That the other bolts take over when one slips is worked out only where a state of "does not hold" turns on it.',
    "The loads are the screening loads of the concept studies. None is measured.",
    "The reviewers are AI models, and so is the author. No engineer has seen this page.",
)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def constant(name: str) -> dict:
    for node in ast.parse(READ["carrier_model.py"].read_text(encoding="utf-8")).body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == name for t in node.targets):
            return ast.literal_eval(node.value)
    raise AssertionError(name)


def joint():
    spec = importlib.util.spec_from_file_location("carrier_bolted_joint_20270101", HERE / "joint.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def flowed(text: str) -> str:
    return " ".join(text.split())


def thousands(newtons: float) -> str:
    return f"{newtons / 1000:.1f}"


def own_thread(d: float, pitch: float) -> dict:
    """The thread from the height of its triangle, not from rounded factors."""
    d2, d3 = d - 3 * math.sqrt(3) / 8 * pitch, d - 17 * math.sqrt(3) / 24 * pitch
    return {"d2": d2, "d3": d3, "ds": (d2 + d3) / 2}


def own_preload(d: float, pitch: float, proof: float, friction: float, use: float) -> float:
    """From the yield condition: tension on the stress area, torsion of the thread torque on a fully plastic core."""
    cut = own_thread(d, pitch)
    area, core = math.pi / 4 * cut["ds"] ** 2, math.pi / 12 * cut["ds"] ** 3
    thread_torque_per_load = cut["d2"] / 2 * (pitch / (math.pi * cut["d2"]) + 1.155 * friction)
    shear_per_tension = thread_torque_per_load / core * area
    return use * proof * area / math.sqrt(1 + 3 * shear_per_tension ** 2)


def own_torque_per_load(d: float, pitch: float, friction: float, bearing_mean: float) -> float:
    cut = own_thread(d, pitch)
    return cut["d2"] / 2 * (pitch / (math.pi * cut["d2"]) + 1.155 * friction) + friction * bearing_mean / 2


def own_give(d: float, pitch: float, grip: float, modulus: float) -> float:
    cut = own_thread(d, pitch)
    shank, minor = math.pi / 4 * d * d, math.pi / 4 * cut["d3"] ** 2
    return (0.5 * d / shank + (grip + 0.5 * d) / minor + 0.4 * d / shank) / modulus


def own_signed(case: dict, bound: str) -> list[tuple]:
    base = [float(case.get(KEYS[unit], {}).get(bound, 0.0)) for unit in UNITS]
    both = case.get("run_both_signs_of") or []
    out = []
    for signs in itertools.product((1, -1), repeat=len(both)):
        parts = list(base)
        for unit, sign in zip(both, signs):
            parts[UNITS.index(unit)] *= sign
        out.append(tuple(parts))
    return out


def own_points(face: dict) -> list[tuple[float, float]]:
    """The four bolts about the middle of their group, for a pattern that is alike left and right."""
    half = face["bolt_rows"] / 2
    return [(-face["bolt_upper"] / 2, half), (face["bolt_upper"] / 2, half),
            (-face["bolt_lower"] / 2, -half), (face["bolt_lower"] / 2, -half)]


def own_sliding(push: tuple[float, float, float], points: list) -> tuple[float, float]:
    """Four bolts that each hold one unit of friction: the multiple of a load in the plane at which all four slip.

    Sought over the centres the pad can turn about (joint.py searches over motions instead): for a centre, the sum
    of the distances of the bolts over the moment of the load about it bounds the multiple from above. Returned with
    the proof that the least of those bounds is the limit itself: the largest residual of the balance between that
    multiple of the load and four unit friction forces, each square to the line from the centre to its bolt."""
    fx, fy, mz = push
    reach = max(math.hypot(x, y) for x, y in points)

    def centre(t: float, p: float) -> tuple[float, float]:
        return reach * math.tan(t) * math.cos(p), reach * math.tan(t) * math.sin(p)

    def bound(t: float, p: float) -> tuple[float, float, float]:
        cx, cy = centre(t, p)
        moment = mz + fx * cy - fy * cx
        if moment == 0.0:
            return math.inf, t, p
        return sum(math.hypot(x - cx, y - cy) for x, y in points) / abs(moment), t, p

    step = math.pi / 90
    best = min(bound(step * i, 2 * step * j) for i in range(45) for j in range(90))
    for _ in range(45):
        _, t0, p0 = best
        best = min([best] + [bound(t0 + step * i / 4, p0 + step * j / 2) for i in range(-4, 5) for j in range(-4, 5)])
        step /= 2
    kappa, t, p = best
    cx, cy = centre(t, p)
    sense = 1.0 if mz + fx * cy - fy * cx > 0 else -1.0
    sx = sy = sm = 0.0
    for x, y in points:
        far = math.hypot(x - cx, y - cy)
        tx, ty = -sense * (y - cy) / far, sense * (x - cx) / far
        sx, sy, sm = sx + tx, sy + ty, sm + x * ty - y * tx
    return kappa, max(abs(sx - kappa * fx), abs(sy - kappa * fy), abs(sm - kappa * mz) / reach)


def own_need(push: tuple[float, float, float], points: list, friction: float, lost: list) -> tuple[float, float]:
    """The clamp load each of four bolts must keep so that the pad does not slip as a whole, where bolt i has lost[i]
    of it to its pull.

    About a centre the pad turns when the moment of the load exceeds that of the friction the bolts have left, so
    each centre asks for a clamp load and the largest of them is needed. Returned with the proof that it is enough:
    the largest residual, as a share of the load, of the balance between the load and the friction of the four bolts
    at that clamp load, each force square to the line from the centre to its bolt."""
    fx, fy, mz = push
    reach = max(math.hypot(x, y) for x, y in points)

    def centre(t: float, p: float) -> tuple[float, float]:
        return reach * math.tan(t) * math.cos(p), reach * math.tan(t) * math.sin(p)

    def asked(t: float, p: float) -> tuple[float, float, float]:
        cx, cy = centre(t, p)
        far = [math.hypot(x - cx, y - cy) for x, y in points]
        return (abs(mz + fx * cy - fy * cx) / friction + sum(gone * r for gone, r in zip(lost, far))) / sum(far), t, p

    step = math.pi / 60
    best = max(asked(step * i, 2 * step * j) for i in range(30) for j in range(60))
    for _ in range(34):
        _, t0, p0 = best
        best = max([best] + [asked(t0 + step * i / 4, p0 + step * j / 2) for i in range(-4, 5) for j in range(-4, 5)])
        step /= 2
    clamp, t, p = best
    cx, cy = centre(t, p)
    if clamp <= max(lost) or min(math.hypot(x - cx, y - cy) for x, y in points) < 1e-6 * reach:
        return clamp, math.inf      # a bolt with nothing left, or one the pad turns about: the balance below proves nothing
    sense = 1.0 if mz + fx * cy - fy * cx > 0 else -1.0
    sx = sy = sm = 0.0
    for (x, y), gone in zip(points, lost):
        far, hold = math.hypot(x - cx, y - cy), friction * (clamp - gone)
        tx, ty = -sense * (y - cy) / far * hold, sense * (x - cx) / far * hold
        sx, sy, sm = sx + tx, sy + ty, sm + x * ty - y * tx
    return clamp, max(abs(sx - fx), abs(sy - fy), abs(sm - mz) / reach) / max(abs(fx), abs(fy), abs(mz) / reach)


class BoltedJointTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.joint = joint()
        cls.inputs = load(HERE / "inputs.json")
        cls.summary = load(HERE / "summary.json")
        cls.readme = (HERE / "README.md").read_text(encoding="utf-8")
        cls.head, rest = cls.readme.split(cls.joint.START)
        cls.block, cls.tail = rest.split(cls.joint.END)
        cls.loads = load(READ["loads-v2.json"])
        cls.study = load(READ["study-inputs.json"])
        cls.runs = load(READ["runs.json"])["runs"]
        cls.face, cls.design = constant("INTERFACE"), constant("DESIGN")
        cls.upright = {unit: max(abs(run["cases"][unit]["bracket_holding_moment_Nmm"][1] / run["cases"][unit]["load"]["value"])
                                 for run in cls.runs) for unit in UNITS}
        photo = cls.study["photo_estimates"]
        values = {**photo["bolt_pattern"]["values_mm"], **photo["bend"]["values_mm"]}
        used = cls.inputs["interface_estimates"]["used"]
        cls.covered = [{**cls.face, **dict(zip(used, corner))}
                       for corner in itertools.product(*[values[name]["cover"] for name in used.values()])]
        cls.values, cls.used = values, used
        cls.faces = cls.inputs["friction"]["faces"]

    # ---- worked out here ----

    def rows(self, face: dict, case: dict, bound: str, check: bool = False) -> list[tuple[float, float, int]]:
        """Per combination of signs, face of the pad and sense of the upright moment, and per bolt: the force in the
        plane, the pull, the bolt. About the middle of the group, in closed form for a pattern that is alike left
        and right."""
        points = own_points(face)
        sxx, syy = sum(x * x for x, _ in points), sum(y * y for _, y in points)
        self.assertAlmostEqual(sum(x * y for x, y in points), 0.0, places=9)
        out = []
        for fx, fy, fz, mz in own_signed(case, bound):
            about_bar = (-(face["bow"] + self.design["tube_offset"]) * fy
                         - (face["group_up"] - self.design["mount_height"]) * fz)
            size = sum(self.upright[unit] * abs(value) for unit, value in zip(UNITS, (fx, fy, fz, mz)))
            for turn in (1, -1):
                about_upright = turn * size
                pushes = [(fx / 4 - mz * y / (sxx + syy), fy / 4 + mz * x / (sxx + syy)) for x, y in points]
                pulls = [fz / 4 + about_bar * y / syy - about_upright * x / sxx for x, y in points]
                if check:       # what the four bolts take together is what the bracket passes into the pad
                    scale = max(1.0, abs(fx), abs(fy), abs(fz))
                    self.assertAlmostEqual(sum(p[0] for p in pushes) / scale, fx / scale, places=9)
                    self.assertAlmostEqual(sum(p[1] for p in pushes) / scale, fy / scale, places=9)
                    self.assertAlmostEqual(sum(x * p[1] - y * p[0] for (x, y), p in zip(points, pushes)), mz,
                                           delta=1e-6 * max(1.0, abs(mz)))
                    self.assertAlmostEqual(sum(pulls) / scale, fz / scale, places=9)
                    self.assertAlmostEqual(sum(y * pull for (_, y), pull in zip(points, pulls)), about_bar,
                                           delta=1e-6 * max(1.0, abs(about_bar)))
                    self.assertAlmostEqual(-sum(x * pull for (x, _), pull in zip(points, pulls)), about_upright,
                                           delta=1e-6 * max(1.0, size))
                for side in (1, -1):
                    out.extend((math.hypot(*pushes[i]), max(side * pulls[i], 0.0), i) for i in range(4))
        return out

    def lost(self, face: dict, load: tuple, credited: bool = False) -> list[list[float]]:
        """What each bolt loses to its pull under one load, per sense of the upright moment and face of the pad. A
        bolt that is pressed loses nothing and gains nothing, unless it is credited: then it gains what presses it."""
        points = own_points(face)
        sxx, syy = sum(x * x for x, _ in points), sum(y * y for _, y in points)
        _, fy, fz, _ = load
        about_bar = -(face["bow"] + self.design["tube_offset"]) * fy - (face["group_up"] - self.design["mount_height"]) * fz
        size = sum(self.upright[unit] * abs(value) for unit, value in zip(UNITS, load))
        out = []
        for turn in (1, -1):
            pulls = [fz / 4 + about_bar * y / syy - turn * size * x / sxx for x, y in points]
            out += [[side * pull if credited else max(side * pull, 0.0) for pull in pulls] for side in (1, -1)]
        return out

    @staticmethod
    def friction(rows: list, clamp: float) -> float:
        """The friction the most demanding bolt needs; infinite where the pull uses up the clamp load."""
        return max(math.inf if clamp - pull <= 0 else push / (clamp - pull) for push, pull, _ in rows)

    def state(self, low: float, high: float) -> str:
        return "holds" if high <= self.faces["low"] else "does not hold" if low > self.faces["high"] else "depends"

    def clamp_loads(self) -> dict:
        """Permitted preload, torque and the clamp loads of each class, worked out here from the inputs."""
        bolt, tight, bed = self.inputs["fastener"], self.inputs["tightening"], self.inputs["embedding"]
        d, pitch, glide = bolt["thread"]["d_mm"], bolt["thread"]["pitch_mm"], self.inputs["friction"]["thread_and_head"]
        microns, grip, inner = bed["micrometres"], bed["grip_mm"], bed["inner_faces"]

        def settled(count: int, end: str) -> float:
            return microns["thread"] + 2 * microns["head_or_nut_face"][end] + count * microns["inner_face"][end]

        def stretch(length: float) -> float:
            return own_give(d, pitch, length, bolt["E_MPa"])

        settles = {end: settled(inner[end], end) for end in ("low", "high")}
        loss = {"low": settles["low"] / 1000 / stretch(grip["high"]), "high": settles["high"] / 1000 / stretch(grip["low"])}
        # Without washers: the fewer inner faces and the short grip. With washers: the more inner faces and the long grip.
        together = max(settled(inner[end], "high") / 1000 / stretch(grip[end]) for end in ("low", "high"))
        small = min(settled(inner[end], "low") / 1000 / stretch(grip[end]) for end in ("low", "high"))
        out = {"settles": settles, "loss": loss, "loss_together": together, "loss_small_together": small, "classes": {},
               "stretch": {"short": stretch(grip["low"]), "long": stretch(grip["high"])}}
        mean = (bolt["head_bearing_mm"] + bolt["hole_mm"]) / 2
        for name, steel in bolt["classes"].items():
            permitted = own_preload(d, pitch, steel["Rp02_MPa"], glide["low"], tight["utilisation_of_yield"])
            out["classes"][name] = {
                "permitted": permitted,
                "torque": permitted * own_torque_per_load(d, pitch, glide["low"], mean),
                "most": permitted / tight["scatter"]["low"],
                "least": permitted / tight["scatter"]["high"] - loss["high"],
                "least_together": permitted / tight["scatter"]["high"] - together,
                "kept_at_most": permitted - loss["low"],       # no joint of these guide values loses nothing
                "shear": steel["shear_ratio"] * steel["Rm_MPa"]}
        return out

    def shown(self, value: float | None) -> str:
        """A friction as the page shows it: two decimals, and four where two would print a limit the value is not."""
        if value is None:
            return "no clamp load left"
        limits = list(self.faces.values())
        return f"{value:.4f}" if f"{value:.2f}" in [f"{limit:.2f}" for limit in limits] and value not in limits else f"{value:.2f}"

    def tables(self) -> dict:
        """The tables of the results block, by the bold title above each: rows of cells, header and rule included."""
        out, title = {}, None
        for line in self.block.splitlines():
            if line.startswith("**"):
                title = line.split("**")[1]
            elif line.startswith("|") and title is not None:
                out.setdefault(title, []).append([cell.strip() for cell in line.strip()[1:-1].split("|")])
        return out

    # ---- the files ----

    def test_files_are_what_joint_writes(self) -> None:
        record, block = self.joint.build()
        self.assertEqual(record, (HERE / "summary.json").read_text(encoding="utf-8"))
        self.assertEqual(self.joint.with_block(self.readme, block), self.readme)
        self.assertEqual(self.readme.count(block), 1)
        self.assertEqual(self.summary["generated_by"], (HERE / "joint.py").relative_to(ROOT).as_posix())

    def test_inputs_are_the_file_that_was_frozen(self) -> None:
        self.assertEqual(sha256(HERE / "inputs.json"), FROZEN)
        self.assertEqual(self.summary["inputs_sha256"], FROZEN)
        self.assertEqual(self.inputs["status"], "frozen: committed before joint.py was first run on it")
        seen = self.inputs["seen_before_these_inputs"]
        self.assertIn("estimated by hand several of the results that follow", seen)
        self.assertIn("the range of the grip and the two ends of the clamp load were settled with those estimates in view", seen)
        self.assertIn("settled the range of the grip and the two ends of the clamp load with those estimates in view",
                      flowed(self.readme))

    def test_files_read_are_the_files_as_they_are(self) -> None:
        now = {name: sha256(path) for name, path in READ.items()}
        self.assertEqual(self.inputs["read_sha256"], now)
        self.assertEqual(self.summary["read_sha256"], now)
        self.assertEqual({name: path.resolve() for name, path in self.joint.READ.items()},
                         {name: path.resolve() for name, path in READ.items()})
        # joint.py refuses to work on a file that is not the one the inputs were written for.
        kept = self.joint.sha256
        self.joint.sha256 = lambda path: "0" * 64
        try:
            with self.assertRaises(SystemExit):
                self.joint.build()
        finally:
            self.joint.sha256 = kept

    def test_registered_rows_are_those_of_the_parts_list(self) -> None:
        rows = {row["position"]: row for row in load(READ["requirements.json"])["assembly"]}
        named = self.inputs["registered"]
        for key, position, quantity, designation in (("bolts", 19, 4, "M10 x 20"), ("nuts", 20, 4, "M10"),
                                                     ("washers", 6, 8, "A 10.5")):
            self.assertEqual(named[key], {"position": position, "quantity": quantity, "designation": designation})
            self.assertEqual((rows[position]["quantity"], rows[position]["designation"]), (quantity, designation))
            self.assertEqual(self.summary["registered"][key], named[key])
            self.assertEqual(len(rows[position]["part_numbers"]), 2, key)
        self.assertIn("shared by the illustrated joints", rows[6]["role"])
        self.assertEqual((rows[18]["role"], rows[18]["part_numbers"]), ("engine bracket", ["993 115 103 52"]))
        self.assertEqual(set(rows[18]), {"position", "part_numbers", "quantity", "role"})
        self.assertEqual(self.summary["registered"]["not_registered"], named["not_registered"])
        for words in ("four bolts M10 x 20, four nuts M10, and washers A 10.5", "no tightening torque, no",
                      "Each of the three rows lists two alternative part numbers, which were not decoded.",
                      "The bracket is a row of the list too, with its part number and nothing more."):
            self.assertIn(words, flowed(self.readme))
        self.assertIn("tightening torques of the M10 and M8 bolts", self.loads["open_items"])

    # ---- the bolt ----

    def test_preload_and_torque_against_a_published_table(self) -> None:
        bolt = self.inputs["fastener"]
        d, pitch = bolt["thread"]["d_mm"], bolt["thread"]["pitch_mm"]
        self.assertEqual((d, pitch, bolt["hole_mm"], self.design["bolt_hole"]), (10.0, 1.5, 11.0, 11.0))
        cut, mean = self.joint.thread(d, pitch), (bolt["head_bearing_mm"] + bolt["hole_mm"]) / 2
        for name, rows in TABULATED.items():
            proof = bolt["classes"][name]["Rp02_MPa"]
            for friction, preload_kN, torque_Nm in rows:
                for preload in (own_preload(d, pitch, proof, friction, 0.9),
                                self.joint.permitted_preload(cut, pitch, proof, friction, 0.9)):
                    self.assertAlmostEqual(preload / 1000, preload_kN, delta=0.12, msg=(name, friction))
                if torque_Nm is not None:
                    here = own_preload(d, pitch, proof, friction, 0.9) * own_torque_per_load(d, pitch, friction, mean) / 1000
                    there = preload_kN * self.joint.torque_per_preload(cut, pitch, friction, friction, mean)
                    self.assertAlmostEqual(here, torque_Nm, delta=0.7, msg=(name, friction))
                    self.assertAlmostEqual(there, torque_Nm, delta=0.7, msg=(name, friction))
        own = own_thread(d, pitch)
        thread = self.summary["thread"]
        self.assertAlmostEqual(thread["pitch_diameter_mm"], own["d2"], places=3)
        self.assertAlmostEqual(thread["minor_diameter_mm"], own["d3"], places=3)
        self.assertAlmostEqual(thread["stress_area_mm2"], math.pi / 4 * own["ds"] ** 2, places=2)
        self.assertAlmostEqual(thread["stress_area_mm2"], 58.0, delta=0.05)

    def test_clamp_loads_follow_the_inputs(self) -> None:
        own, bed = self.clamp_loads(), self.summary["embedding"]
        self.assertEqual(bed["settles_micrometres"], {"low": 11.0, "high": 19.5})
        for end in ("low", "high"):
            self.assertAlmostEqual(bed["loss_N"][end], own["loss"][end], delta=0.5)
        gives = bed["bolt_gives_micrometres_per_kN"]
        self.assertAlmostEqual(gives["at_the_short_grip"], own["stretch"]["short"] * 1e6, places=3)
        self.assertAlmostEqual(gives["at_the_long_grip"], own["stretch"]["long"] * 1e6, places=3)
        self.assertLess(gives["at_the_short_grip"], gives["at_the_long_grip"])
        self.assertEqual(set(self.summary["classes"]), set(CLASSES))
        for name, bolt in own["classes"].items():
            said = self.summary["classes"][name]
            after = said["after_the_scatter_of_tightening_N"]
            self.assertAlmostEqual(said["permitted_assembly_preload_N"], bolt["permitted"], delta=1.0)
            self.assertAlmostEqual(said["torque_that_gives_it_at_the_lowest_friction_Nm"], bolt["torque"] / 1000, delta=0.2)
            self.assertAlmostEqual(said["most_clamp_load_N"], bolt["most"], delta=1.0)
            self.assertAlmostEqual(said["least_clamp_load_N"], bolt["least"], delta=1.0)
            self.assertAlmostEqual(after["high"] - bed["loss_N"]["high"], said["least_clamp_load_N"], delta=0.11)
            self.assertEqual(after["low"], said["most_clamp_load_N"])
            self.assertAlmostEqual(said["shear_strength_of_the_bolt_steel_MPa"], bolt["shear"], places=6)
            self.assertGreater(said["least_clamp_load_N"], 0.0)
            # The "most clamp load" is not the most: tightening can leave the permitted preload.
            self.assertLess(said["most_clamp_load_N"], said["permitted_assembly_preload_N"])
        self.assertEqual(self.inputs["friction"]["thread_and_head"], {"low": 0.08, "high": 0.16})
        self.assertEqual(self.inputs["tightening"]["scatter"], {"low": 1.6, "high": 2.0})
        self.assertEqual(self.summary["scatter_of_tightening"], self.inputs["tightening"]["scatter"])
        self.assertEqual(self.summary["friction_between_the_faces"], self.faces)

    # ---- the loads ----

    def test_bracket_moments_are_those_of_the_runs(self) -> None:
        moments = self.summary["bracket_moments"]
        in_runs = moments["in_the_runs_of_the_pad_height_study"]
        self.assertEqual(len(self.runs), 48)
        self.assertEqual(moments["about_the_bar_per_unit_load"], {"FY": -self.face["bow"], "FZ": -self.face["group_up"]})
        self.assertEqual((self.design["tube_offset"], self.design["mount_height"]), (0.0, 0.0))
        for run in self.runs:       # statics gives the moment about the bar, and every run agrees
            for unit, expected in (("FY", -self.face["bow"]), ("FZ", -self.face["group_up"]), ("FX", 0.0), ("MZ", 0.0)):
                case = run["cases"][unit]
                self.assertAlmostEqual(case["bracket_holding_moment_Nmm"][0] / case["load"]["value"], expected, places=5,
                                       msg=run["name"])
        for unit in UNITS:
            held = [[moment / run["cases"][unit]["load"]["value"] for moment in run["cases"][unit]["bracket_holding_moment_Nmm"]]
                    for run in self.runs]
            for key, axis in (("about_the_bar", 0), ("about_the_upright", 1)):
                low, high = in_runs[unit][key]
                self.assertAlmostEqual(low, min(row[axis] for row in held), places=5, msg=(unit, key))
                self.assertAlmostEqual(high, max(row[axis] for row in held), places=5, msg=(unit, key))
            self.assertAlmostEqual(moments["about_the_upright_per_unit_load"][unit], self.upright[unit], places=6)
            largest = max(self.runs, key=lambda run: abs(run["cases"][unit]["bracket_holding_moment_Nmm"][1]))
            self.assertEqual(in_runs[unit]["largest_about_the_upright_in_run"], largest["name"], unit)
        # Statics alone would not bound the moment about the upright axis: the largest exceeds load times bow.
        self.assertGreater(self.upright["FX"], self.face["bow"])
        self.assertEqual(in_runs["FX"]["largest_about_the_upright_in_run"], "t5_h95__face__fine")

    def test_loads_on_the_bolts_balance_the_case_and_are_those_of_the_record(self) -> None:
        faces = self.faces
        self.assertEqual(faces, {"low": 0.10, "high": 0.23})
        self.assertEqual([case["name"] for case in self.loads["cases"]], list(self.summary["cases"]))
        self.assertEqual(len(self.loads["cases"]), 12)
        centres = self.summary["bolt_centres_mm"]
        self.assertEqual(list(centres), list(BOLTS))
        gx, gy = self.face["group_side"], self.face["group_up"]
        self.assertEqual(centres, {name: [gx + x, gy + y] for name, (x, y) in zip(BOLTS, own_points(self.face))})
        for case in self.loads["cases"]:
            entry = self.summary["cases"][case["name"]]
            self.assertEqual((entry["tier"], entry["both_signs_of"]), (case["tier"], case.get("run_both_signs_of") or []))
            self.assertEqual(list(entry["bounds"]), list(BOUNDS))
            for bound in BOUNDS:
                rows = self.rows(self.face, case, bound, check=True)
                said = entry["bounds"][bound]
                self.assertEqual(said["components"], {KEYS[unit]: float(case.get(KEYS[unit], {}).get(bound, 0.0)) for unit in UNITS})
                here = said["at_the_study_values"]
                for key, bolt, column in (("in_the_plane_on_the_most_loaded_bolt_N", "that_bolt", 0),
                                          ("largest_pull_on_a_bolt_N", "pulled_bolt", 1)):
                    top = max(row[column] for row in rows)
                    self.assertAlmostEqual(here[key], top, delta=0.06)
                    # The bolt the record names is one of those that reach the largest value.
                    self.assertIn(here[bolt], {BOLTS[row[2]] for row in rows if row[column] >= top - 1e-6 * max(1.0, top)})
                for key, friction in (("at_the_lowest_friction", faces["low"]), ("at_the_highest_friction", faces["high"])):
                    self.assertAlmostEqual(here["clamp_load_needed_N"][key], max(push / friction + pull for push, pull, _ in rows),
                                           delta=0.06)
                over = max(max(push / faces["low"] + pull for push, pull, _ in self.rows(face, case, bound))
                           for face in [self.face] + self.covered)
                self.assertAlmostEqual(said["clamp_load_needed_at_the_lowest_friction_over_the_covered_ranges_N"], over, delta=0.06)
        # A load in the plane with no couple is shared alike: a quarter each.
        down = self.summary["cases"]["rough_road_down"]["bounds"]["max"]
        self.assertAlmostEqual(down["at_the_study_values"]["in_the_plane_on_the_most_loaded_bolt_N"],
                               abs(down["components"]["FY_N"]) / 4, delta=0.06)

    def test_loads_on_the_bolts_for_a_load_with_every_component(self) -> None:
        """The load cases mirror a sign or leave a component out, which can hide a wrong sign. This one does neither."""
        case = {"FX_N": {"max": 700.0}, "FY_N": {"max": -1300.0}, "FZ_N": {"max": 900.0}, "MZ_Nmm": {"max": 250000.0}}
        face = {**self.face, "bolt_rows": 50.0, "bow": 23.0, "group_up": 5.0}
        here = sorted((bolt, round(push, 6), round(pull, 6)) for push, pull, bolt in self.rows(face, case, "max", check=True))
        there = sorted((bolt, round(push, 6), round(pull, 6))
                       for push, pull, bolt in self.joint.demands(face, self.design, self.upright, case, "max"))
        self.assertEqual(len(here), 16)
        self.assertEqual(here, there)
        self.assertEqual(len({push for _, push, _ in here}), 4)        # no two bolts are loaded alike
        self.assertTrue(any(pull == 0.0 for _, _, pull in here))        # a pressed bolt is credited with nothing
        # The most demanding bolt is one bolt: its own force in the plane with its own pull.
        pairs = [(100.0, 0.0, 0), (0.0, 500.0, 1)]
        self.assertAlmostEqual(self.joint.clamp_needed(pairs, 0.1), 1000.0, places=9)
        self.assertAlmostEqual(self.joint.friction_needed(pairs, 600.0), 100.0 / 600.0, places=12)
        self.assertIsNone(self.joint.friction_needed(pairs, 500.0))

    def test_covered_ranges_are_those_of_the_registered_inputs(self) -> None:
        self.assertEqual(self.used, {"bolt_upper": "upper_pair_apart", "bolt_lower": "lower_pair_apart", "bolt_rows": "rows_apart",
                                     "group_up": "group_above_tube_middle", "bow": "middle_to_tube_line"})
        for key, name in self.used.items():
            self.assertEqual(float(self.values[name]["study"]), self.face[key], key)
            low, high = self.values[name]["cover"]
            self.assertLess(low, self.face[key])
            self.assertGreater(high, self.face[key])
        self.assertEqual((len(self.covered), self.summary["covered_patterns"]), (32, 32))
        self.assertEqual(len({tuple(sorted(pattern.items())) for pattern in self.covered}), 32)
        self.assertEqual(self.study["photo_estimates"]["decision"].split("/")[-1][:4], "0026")
        # Seven estimates have a range to cover. Five enter; the inputs say why the other two change nothing.
        ranged = sorted(name for name, value in self.values.items() if "cover" in value)
        self.assertEqual(sorted(set(ranged) - set(self.used.values())), ["arms_lean_from_centre", "group_sideways"])
        self.assertIn("group_sideways and arms_lean_from_centre change nothing here",
                      self.inputs["interface_estimates"]["without_effect"])
        self.assertIn("known from runs at the study values only", self.inputs["interface_estimates"]["not_varied"])
        # joint.py refuses a model whose value is not the study value of the estimate.
        with self.assertRaises(SystemExit):
            self.joint.patterns({**self.face, "bow": self.face["bow"] + 1.0}, self.study, self.used)

    # ---- the states ----

    def test_states_follow_from_the_numbers(self) -> None:
        faces, own = self.faces, self.clamp_loads()["classes"]
        judged = self.inputs["states"]["judged"]
        self.assertEqual((judged, self.inputs["states"]["not_judged"]), (["reference", "service", "abuse"], ["retention"]))
        counts: dict = {}
        for case in self.loads["cases"]:
            for bound in BOUNDS:
                said = self.summary["cases"][case["name"]]["bounds"][bound]["classes"]
                rows = self.rows(self.face, case, bound)
                over = [rows] + [self.rows(face, case, bound) for face in self.covered]
                for name, bolt in own.items():
                    at = said[name]["friction_needed_at_the_study_values"]
                    span = said[name]["friction_needed_over_the_covered_ranges"]
                    low = min(self.friction(r, bolt["most"]) for r in over)
                    high = max(self.friction(r, bolt["least"]) for r in over)
                    for value, expected in ((at["with_the_most_clamp_load"], self.friction(rows, bolt["most"])),
                                            (at["with_the_least_clamp_load"], self.friction(rows, bolt["least"])),
                                            (span["lowest_with_the_most_clamp_load"], low),
                                            (span["highest_with_the_least_clamp_load"], high)):
                        if math.isinf(expected):
                            self.assertIsNone(value, (case["name"], bound, name))
                        else:
                            self.assertAlmostEqual(value, expected, delta=2e-4, msg=(case["name"], bound, name))
                    expected = self.state(low, high)
                    if case["tier"] not in judged:
                        expected = None
                    else:
                        tally = counts.setdefault(bound, {}).setdefault(case["tier"], {}).setdefault(name, dict.fromkeys(TALLY, 0))
                        tally[expected] += 1
                        # No state turns on the last digit the record keeps.
                        for value, limit in ((low, faces["high"]), (high, faces["low"])):
                            self.assertGreater(abs(value - limit), 5e-4, (case["name"], bound, name))
                    self.assertEqual(said[name]["state"], expected, (case["name"], bound, name))
        self.assertEqual(self.summary["counts"], counts)
        self.assertEqual(sum(sum(tally.values()) for tiers in counts.values() for classes in tiers.values()
                             for tally in classes.values()), 2 * 2 * 11)
        self.assertEqual(self.summary["states"], {key: self.inputs["states"][key] for key in (*TALLY, "judged", "not_judged")})
        # At a limit: a friction needed that equals the lowest the faces give still holds, and one that equals the
        # highest does not yet fail. No clamp load left counts as beyond any friction.
        state = self.joint.state
        self.assertEqual(state(0.05, faces["low"], faces), "holds")
        self.assertEqual(state(faces["high"], 0.5, faces), "depends")
        self.assertEqual(state(0.3, 0.5, faces), "does not hold")
        self.assertEqual(state(0.05, None, faces), "depends")
        self.assertEqual(state(None, None, faces), "does not hold")

    def test_what_the_review_added_is_worked_out_here_too(self) -> None:
        review, faces, own = self.summary["review"], self.faces, self.clamp_loads()
        self.assertIn("after the results had been seen", review["what"])
        self.assertIn("The states are those of the frozen inputs and are not changed", review["what"])
        # The largest loss with a grip and inner faces that go together is smaller than the one the inputs pair.
        told = review["loss_by_embedding_with_ends_that_go_together_N"]
        self.assertEqual(list(told), ["low", "high"])
        self.assertAlmostEqual(told["high"], own["loss_together"], delta=0.5)
        self.assertAlmostEqual(told["low"], own["loss_small_together"], delta=0.5)
        self.assertLess(own["loss_together"], own["loss"]["high"])
        # The least loss of the inputs is mispaired too, the other way: it is less than any joint that goes together has.
        self.assertGreater(own["loss_small_together"], own["loss"]["low"])
        for name, bolt in own["classes"].items():       # the most a bolt can keep: the permitted preload less the least loss
            self.assertAlmostEqual(review["the_most_a_bolt_can_keep_N"][name], bolt["kept_at_most"], delta=1.0)
            self.assertAlmostEqual(review["the_most_a_bolt_can_keep_N"][name], self.summary["classes"][name][
                "permitted_assembly_preload_N"] - self.summary["embedding"]["loss_N"]["low"], delta=0.11)
        self.assertEqual((self.inputs["embedding"]["inner_faces"], self.inputs["embedding"]["grip_mm"]),
                         ({"low": 1, "high": 3}, {"low": 8.0, "high": 12.0}))
        self.assertIn("8 mm stands for a sheet of 4 mm on a bracket flange as thick, without washers",
                      self.inputs["embedding"]["grip_tag"])
        would, differs, fails, thin = [], [], [], []
        for case in self.loads["cases"]:
            if case["tier"] not in self.inputs["states"]["judged"]:
                continue
            for bound in BOUNDS:
                over = [self.rows(face, case, bound) for face in [self.face] + self.covered]
                for name, bolt in own["classes"].items():
                    low = min(self.friction(r, bolt["most"]) for r in over)
                    high = max(self.friction(r, bolt["least"]) for r in over)
                    said = self.state(low, high)
                    alone = self.state(self.friction(over[0], bolt["most"]), self.friction(over[0], bolt["least"]))
                    which = {"case": case["name"], "load": bound, "class": name}
                    if alone != said:
                        differs.append({**which, "state": said, "at_the_study_values_alone": alone})
                    paired = max(self.friction(r, bolt["least_together"]) for r in over)
                    if said != "holds" and paired <= faces["low"]:
                        would.append((which, paired))
                    if said == "does not hold":
                        fails.append((case, bound, name, bolt, low, min(self.friction(r, bolt["kept_at_most"]) for r in over)))
                    if said == "holds":
                        self.assertGreater(abs(high * 1.2 - faces["low"]), 1e-3, which)     # not on the last digit
                        if high * 1.2 > faces["low"]:
                            thin.append({**which, "friction_needed": round(high, 4)})
        self.assertEqual(review["differs_at_the_study_values"], differs)
        self.assertEqual(len(differs), 3)
        # A margin of a fifth against slipping, as an illustration: it takes two of the nine entries that hold.
        self.assertEqual(self.joint.MARGIN, 1.2)
        taken = review["would_not_hold_with_a_margin_of_a_fifth"]
        self.assertEqual([{key: row[key] for key in ("case", "load", "class")} for row in taken],
                         [{key: row[key] for key in ("case", "load", "class")} for row in thin])
        for row, mine in zip(taken, thin):
            self.assertAlmostEqual(row["friction_needed"], mine["friction_needed"], delta=2e-4)
        self.assertEqual(sorted((row["case"], row["load"], row["class"]) for row in thin),
                         [("cornering_1g", "max", "10.9"), ("rough_road_up", "nominal", "10.9")])
        told = review["would_hold_with_ends_that_go_together"]
        self.assertEqual([{key: row[key] for key in ("case", "load", "class")} for row in told], [which for which, _ in would])
        for row, (_, paired) in zip(told, would):
            self.assertAlmostEqual(row["friction_needed"], paired, delta=2e-4)
            self.assertGreater(faces["low"] - paired, 5e-4, row)
        for name, bolt in own["classes"].items():
            self.assertAlmostEqual(review["least_clamp_load_with_ends_that_go_together_N"][name], bolt["least_together"], delta=1.0)
        # Every state of "does not hold": tried again at the permitted preload, and with the pad slipping only when all
        # four bolts slip.
        self.assertEqual([(row["case"], row["load"], row["class"]) for row in review["does_not_hold"]],
                         [(case["name"], bound, name) for case, bound, name, *_ in fails])
        self.assertEqual(len(fails), 2)
        free, off = ways = ("with_no_pull_counted", "with_the_pull_taken_off")
        worked: dict = {}       # the two classes share the case, so its needs are worked out once
        for row, (case, bound, name, bolt, low, permitted) in zip(review["does_not_hold"], fails):
            self.assertAlmostEqual(row["friction_needed"]["with_the_most_clamp_load"], low, delta=2e-4)
            self.assertAlmostEqual(row["friction_needed"]["with_the_most_a_bolt_can_keep"], permitted, delta=2e-4)
            if (case["name"], bound) not in worked:
                needs = {way: [] for way in ways}
                for face in [self.face] + self.covered:
                    points, worst, between = own_points(face), dict.fromkeys(ways, 0.0), 0.0
                    for load in own_signed(case, bound):
                        fx, fy, _, mz = load
                        kappa, residual = own_sliding((fx, fy, mz), points)
                        self.assertLess(residual, 1e-6, (face, load))       # the bound is met by a force field
                        there = self.joint.sliding({"FX": fx, "FY": fy, "MZ": mz}, points)
                        self.assertAlmostEqual(there / kappa, 1.0, delta=1e-7)
                        worst[free] = max(worst[free], 1 / (faces["high"] * kappa))
                        for gone in self.lost(face, load):
                            clamp, residual = own_need((fx, fy, mz), points, faces["high"], gone)
                            self.assertLess(residual, 1e-6, (face, load, gone))
                            worst[off] = max(worst[off], clamp)
                        for gone in self.lost(face, load, credited=True):
                            between = max(between, own_need((fx, fy, mz), points, faces["high"], gone)[0])
                    # With the pull counted both ways, a pressed bolt credited, the need lies between the two figures,
                    # because the worse face of the pad is taken: the page says so of the two figures of its table.
                    self.assertLessEqual(worst[free], between * (1 + 1e-6))
                    self.assertLessEqual(between, worst[off] * (1 + 1e-6))
                    # Neither asks for more than the rule of the most loaded bolt does, without its pull and with it.
                    rows = self.rows(face, case, bound)
                    self.assertLessEqual(worst[free], max(r[0] for r in rows) / faces["high"] * (1 + 1e-9))
                    self.assertLessEqual(worst[off], max(r[0] / faces["high"] + r[1] for r in rows) * (1 + 1e-9))
                    self.assertGreater(worst[off], worst[free])         # taking the pull off can only ask for more
                    for way in ways:
                        needs[way].append(worst[way])
                worked[(case["name"], bound)] = needs
                # The pulls taken here are those of the loads on the bolts worked out above.
                self.assertAlmostEqual(max(max(gone) for load in own_signed(case, bound) for gone in self.lost(self.face, load)),
                                       max(r[1] for r in self.rows(self.face, case, bound)), places=6)
            needs = worked[(case["name"], bound)]
            said = row["clamp_load_needed_if_the_pad_slips_only_when_all_four_bolts_slip_N"]
            self.assertEqual(list(said), list(ways))
            for way in ways:
                self.assertAlmostEqual(said[way]["at_the_study_values"], needs[way][0], delta=0.06)
                self.assertAlmostEqual(said[way]["lowest_over_the_covered_ranges"], min(needs[way]), delta=0.06)
                self.assertAlmostEqual(said[way]["highest_over_the_covered_ranges"], max(needs[way]), delta=0.06)
                for limit in (bolt["most"], bolt["kept_at_most"]):      # no answer turns on the last digit
                    self.assertGreater(abs(min(needs[way]) - limit) / limit, 1e-3)
            self.assertEqual(row["still_does_not_hold"], {
                "with_the_most_a_bolt_can_keep": permitted > faces["high"],
                "if_the_pad_slips_only_when_all_four_bolts_slip": {way: min(needs[way]) > bolt["most"] for way in ways},
                "with_both": {way: min(needs[way]) > bolt["kept_at_most"] for way in ways}})
            self.assertGreater(abs(permitted - faces["high"]), 5e-4)
        # The searches of joint.py on loads whose answer is known.
        square = [(-50.0, 40.0), (50.0, 40.0), (-50.0, -40.0), (50.0, -40.0)]
        slid, held = self.joint.sliding, self.joint.holding
        self.assertAlmostEqual(slid({"FX": 0.0, "FY": -1000.0, "MZ": 0.0}, square) * 1000.0, 4.0, places=9)
        self.assertAlmostEqual(slid({"FX": 0.0, "FY": 0.0, "MZ": 1e6}, square) * 1e6, 4 * math.hypot(50.0, 40.0), places=6)
        self.assertTrue(math.isinf(slid({"FX": 0.0, "FY": 0.0, "MZ": 0.0}, square)))
        # A pure force on bolts that have each lost the same: a quarter of it over the friction, and what each has lost.
        down = {"FX": 0.0, "FY": -1000.0, "MZ": 0.0}
        self.assertAlmostEqual(held(down, square, 0.2, [250.0] * 4), 1000.0 / 4 / 0.2 + 250.0, places=6)
        # Where they have lost unlike amounts the pad turns, which asks for more than a shift with the mean of the
        # losses does, and for less than the rule of the most loaded bolt with the largest of them.
        gone = [0.0, 400.0, 100.0, 900.0]
        uneven = held(down, square, 0.2, gone)
        self.assertGreater(uneven, 1000.0 / 4 / 0.2 + sum(gone) / 4 + 1.0)
        self.assertLess(uneven, 1000.0 / 4 / 0.2 + max(gone))
        clamp, residual = own_need((0.0, -1000.0, 0.0), square, 0.2, gone)
        self.assertLess(residual, 1e-6)
        self.assertAlmostEqual(uneven / clamp, 1.0, delta=1e-7)
        # Where a bolt has lost more than the clamp load the search finds, joint.py stops: its search does not cover that.
        with self.assertRaises(SystemExit):
            held(down, square, 0.2, [0.0, 0.0, 0.0, 50000.0])
        # A load with a couple, on bolts that have lost unlike amounts: the search here agrees, and the balance closes.
        skew = {"FX": 300.0, "FY": -1000.0, "MZ": 2e5}
        clamp, residual = own_need((skew["FX"], skew["FY"], skew["MZ"]), square, 0.2, gone)
        self.assertLess(residual, 1e-6)
        self.assertAlmostEqual(held(skew, square, 0.2, gone) / clamp, 1.0, delta=1e-7)
        self.assertAlmostEqual(held(skew, square, 0.2, [0.0] * 4) * 0.2 * slid(skew, square), 1.0, delta=1e-9)
        # The need with the pull taken off, on made-up loads whose worse face of the pad and worse sense of the moment
        # about the upright axis differ from load to load: joint.py takes the worst of the four each time.
        worst_at = []
        for fx, fz, mz in ((3000.0, 4000.0, 3e5), (-3000.0, 4000.0, -3e5), (3000.0, -4000.0, 3e5), (-3000.0, -4000.0, -3e5)):
            made_up = {"name": "made up", KEYS["FX"]: {"max": fx}, KEYS["FY"]: {"max": -3000.0}, KEYS["FZ"]: {"max": fz},
                       KEYS["MZ"]: {"max": mz}}
            (load,) = own_signed(made_up, "max")
            each = [own_need((load[0], load[1], load[3]), own_points(self.face), 0.2, gone)[0]
                    for gone in self.lost(self.face, load)]
            worst_at.append(each.index(max(each)))
            self.assertGreater(max(each) / sorted(each)[-2], 1 + 1e-4, each)        # the worst stands alone
            there = self.joint.needed_with_pull(self.face, self.design, self.upright, made_up, "max", 0.2)
            self.assertAlmostEqual(there / max(each), 1.0, delta=1e-7)
        self.assertEqual(({at // 2 for at in worst_at}, {at % 2 for at in worst_at}), ({0, 1}, {0, 1}))

    def test_if_it_slips(self) -> None:
        slip, d = self.inputs["if_it_slips"], self.inputs["fastener"]["thread"]["d_mm"]
        self.assertEqual(slip["sheet_mm"], [4.0, 5.0])
        plan = load(PAD / "plan.json")["variants"]
        self.assertEqual([plan["t4_h125"]["t"], plan["t5_h125"]["t"]], slip["sheet_mm"])
        area = math.pi / 4 * own_thread(d, 1.5)["ds"] ** 2
        for case in self.loads["cases"]:
            for bound in BOUNDS:
                said = self.summary["cases"][case["name"]]["bounds"][bound]["if_it_slips"]
                push = max(row[0] for row in self.rows(self.face, case, bound))
                self.assertAlmostEqual(said["shear_MPa"], push / area, delta=0.06)
                self.assertEqual(list(said["bearing_MPa"]), ["4", "5"])
                for sheet in slip["sheet_mm"]:
                    self.assertAlmostEqual(said["bearing_MPa"][f"{sheet:g}"], push / (d * sheet), delta=0.06)
        self.assertEqual(slip["compared_with"], "nothing: no limit for either is declared for the concept")
        self.assertEqual(slip["shear_area"], "the stress area of the thread")

    # ---- the page ----

    def test_tables_of_the_page_are_built_from_the_record(self) -> None:
        """Nothing else reads the tables but joint.py itself. Here every row is built again from the record."""
        record, faces, tables = self.summary, self.faces, self.tables()
        classes, bed, review = record["classes"], record["embedding"], record["review"]
        scatter = self.inputs["tightening"]["scatter"]
        words = 'the least preload at a scatter of'
        first = tables["What an M10 bolt keeps under the assumptions"]
        self.assertEqual(first[0], ["", "Class 8.8", "Class 10.9"])
        self.assertEqual(first[2:], [
            ["Permitted assembly preload, kN"] + [thousands(classes[n]["permitted_assembly_preload_N"]) for n in CLASSES],
            ["Torque that gives it at the lowest friction in thread and under the head, N·m"]
            + [f"{classes[n]['torque_that_gives_it_at_the_lowest_friction_Nm']:.0f}" for n in CLASSES],
            [f"Least preload after tightening, at a scatter of {scatter['low']:g} and of {scatter['high']:g}, kN"]
            + [" and ".join(thousands(classes[n]["after_the_scatter_of_tightening_N"][end]) for end in ("low", "high"))
               for n in CLASSES],
            ["Loss by embedding, guide values, kN"] + [f"{thousands(bed['loss_N']['low'])} to {thousands(bed['loss_N']['high'])}"] * 2,
            [f'"Most clamp load": {words} {scatter["low"]:g}, nothing lost, kN']
            + [thousands(classes[n]["most_clamp_load_N"]) for n in CLASSES],
            [f'"Least clamp load": {words} {scatter["high"]:g}, less the largest loss, kN']
            + [thousands(classes[n]["least_clamp_load_N"]) for n in CLASSES],
            ["The most a bolt can keep (added at review): the permitted preload less the least loss, kN"]
            + [thousands(review["the_most_a_bolt_can_keep_N"][n]) for n in CLASSES]])
        gives = bed["bolt_gives_micrometres_per_kN"]
        self.assertIn(f"The guide values let the joint settle by {bed['settles_micrometres']['low']:g} to "
                      f"{bed['settles_micrometres']['high']:g} µm. The bolt stretches by {gives['at_the_short_grip']:.2f} µm per "
                      f"kN at the short grip and by {gives['at_the_long_grip']:.2f} at the long one. The torque is what these "
                      "assumptions give, for information: no tightening torque is registered for this joint.\n", self.block)

        carry = tables["What the joint has to carry, at the study values"]
        self.assertEqual(carry[0], ["Case", "Tier", "Load", "In the plane, on the most loaded bolt, N", "Largest pull on a bolt, N",
                                    f"Clamp load needed at friction {faces['high']:.2f}, kN", f"at friction {faces['low']:.2f}, kN"])
        holds = tables["Whether friction holds it"]
        self.assertEqual(holds[0], ["Case", "Tier", "Load", "Class 8.8: friction needed", "state",
                                    "Class 10.9: friction needed", "state"])
        slips = tables["If it slips"]
        self.assertEqual(slips[0], ["Case", "Load", "Bearing pressure, sheet of 4 mm, MPa", "Bearing pressure, sheet of 5 mm, MPa",
                                    "Shear stress on the stress area of the thread, MPa"])
        marked = {(row["case"], row["load"], row["class"]) for row in review["does_not_hold"]
                  if not any(row["still_does_not_hold"]["with_both"].values())}
        want_carry, want_holds, want_slips, parted = [], [], [], []
        for case, entry in record["cases"].items():
            for bound in BOUNDS:
                row = entry["bounds"][bound]
                here, need = row["at_the_study_values"], row["at_the_study_values"]["clamp_load_needed_N"]
                want_carry.append([case, entry["tier"], LEVELS[bound], f"{here['in_the_plane_on_the_most_loaded_bolt_N']:.0f}",
                                   f"{here['largest_pull_on_a_bolt_N']:.0f}", thousands(need["at_the_highest_friction"]),
                                   thousands(need["at_the_lowest_friction"])])
                cells = [case, entry["tier"], LEVELS[bound]]
                for name in CLASSES:
                    span = row["classes"][name]["friction_needed_over_the_covered_ranges"]
                    low, high = span["lowest_with_the_most_clamp_load"], span["highest_with_the_least_clamp_load"]
                    said = row["classes"][name]["state"]
                    self.assertEqual(said is None, entry["tier"] == "retention")
                    cells += [f"{self.shown(low)} to {self.shown(high)}",
                              (said or "not judged") + (" \\*" if (case, bound, name) in marked else "")]
                    for value in (low, high):       # a printed friction reads on the side of each limit the value is on
                        for limit in faces.values():
                            if value is not None:
                                self.assertEqual(float(self.shown(value)) > limit, value > limit, (case, bound, name))
                                self.assertEqual(float(self.shown(value)) == limit, value == limit, (case, bound, name))
                    parted += [f"{case} at the {LEVELS[bound]} load with the {end} clamp load of class {name}"
                               for end, value in (("most", low), ("least", high)) if value is None]
                want_holds.append(cells)
                slip = row["if_it_slips"]
                want_slips.append([case, LEVELS[bound], f"{slip['bearing_MPa']['4']:.0f}", f"{slip['bearing_MPa']['5']:.0f}",
                                   f"{slip['shear_MPa']:.0f}"])
        self.assertEqual(carry[2:], want_carry)
        self.assertEqual(holds[2:], want_holds)
        self.assertEqual(slips[2:], want_slips)
        self.assertEqual(len(want_carry), 24)
        self.assertEqual(marked, {("clutch_engagement_first_gear", "max", "10.9")})
        self.assertEqual(parted, ["impact_11g at the highest load with the least clamp load of class 8.8"])
        self.assertIn('\n"No clamp load left": the pull on a bolt is larger than its clamp load, so the faces would part. It occurs '
                      f"in {'; '.join(parted)}.\n", self.block)
        self.assertIn("\n\\* By the rule of the frozen inputs. The state does not survive the review: see the table on what such "
                      "a state rests on.\n", self.block)
        self.assertIn("\nThe counts are by the rule of the frozen inputs: the marked states are in the last column.\n", self.block)
        self.assertIn(f"The faces are taken to give {faces['low']:.2f} to {faces['high']:.2f}.\n", self.block)
        self.assertIn("\nA friction is printed with four decimals where two would not show on which side of a limit it lies.\n",
                      self.block)

        counted = tables["How many cases hold"]
        self.assertEqual(counted[0], ["Tier", "Load"] + [f"Class {name}: holds" if key == "holds" else key
                                                         for name in CLASSES for key in TALLY])
        self.assertEqual(counted[2:], [[tier, LEVELS[bound]] + [str(record["counts"][bound][tier][name][key])
                                                                for name in CLASSES for key in TALLY]
                                       for tier in self.inputs["states"]["judged"] for bound in BOUNDS])

        rests = tables['What a state of "does not hold" rests on']
        self.assertEqual(rests[0], ["Case", "Load", "Class", 'Friction needed with the "most clamp load"',
                                    "with the most a bolt can keep",
                                    "Clamp load needed if the pad slips only as a whole, no pull counted, kN",
                                    "the same, pull taken off, kN", '"Most clamp load", kN', "The most a bolt can keep, kN"])
        self.assertIn("\nThe friction needed is the lowest over the covered ranges, to be set against the highest friction of "
                      f"the faces, {faces['high']:.2f}. The most a bolt can keep is the permitted preload less the least loss by "
                      "embedding. The clamp load needed for the pad as a whole is at that friction, from its lowest to its highest "
                      "over the covered ranges. It is given twice: with no pull counted, and with the pull taken off as elsewhere "
                      "here, where a bolt that is pulled loses that much clamp load and one that is pressed is credited with "
                      "nothing.\n", self.block)
        ways = ("with_no_pull_counted", "with_the_pull_taken_off")
        want_rests, says = [], {True: "still does not hold", False: "depends"}

        def both_ways(pair: dict) -> str:
            free, off = (says[pair[way]] for way in ways)
            return f"{free} either way" if free == off else f"{free} with no pull counted and {off} with the pull taken off"

        for row in review["does_not_hold"]:
            need, still = row["clamp_load_needed_if_the_pad_slips_only_when_all_four_bolts_slip_N"], row["still_does_not_hold"]
            bolt = classes[row["class"]]
            want_rests.append([row["case"], LEVELS[row["load"]], row["class"],
                               self.shown(row["friction_needed"]["with_the_most_clamp_load"]),
                               self.shown(row["friction_needed"]["with_the_most_a_bolt_can_keep"])]
                              + [f"{thousands(need[way]['lowest_over_the_covered_ranges'])} to "
                                 f"{thousands(need[way]['highest_over_the_covered_ranges'])}" for way in ways]
                              + [thousands(bolt["most_clamp_load_N"]),
                                 thousands(review["the_most_a_bolt_can_keep_N"][row["class"]])])
            self.assertIn(f"\n- Class {row['class']}, {row['case']} at the {LEVELS[row['load']]} load: with the most a bolt can "
                          f"keep it {says[still['with_the_most_a_bolt_can_keep']]}; if the pad slips only as a whole it "
                          f"{both_ways(still['if_the_pad_slips_only_when_all_four_bolts_slip'])}; with both it "
                          f"{both_ways(still['with_both'])}.\n", self.block)
        self.assertEqual(rests[2:], want_rests)

        def named(row: dict) -> str:
            return f"{row['case']} at the {LEVELS[row['load']]} load with class {row['class']}"

        self.assertIn("\nNo margin against slipping is applied. With a margin of a fifth, which is an illustration and not a "
                      "value taken from the guideline, these entries would no longer hold: "
                      + "; ".join(named(row) for row in review["would_not_hold_with_a_margin_of_a_fifth"]) + ".\n", self.block)
        least, span = review["least_clamp_load_with_ends_that_go_together_N"], review["loss_by_embedding_with_ends_that_go_together_N"]
        self.assertIn("\nWith a grip and inner faces that go together the loss by embedding is "
                      f"{thousands(span['low'])} to {thousands(span['high'])} kN, and the least clamp load is "
                      + " and ".join(f"{thousands(least[name])} kN with class {name}" for name in CLASSES)
                      + ". These entries would then hold: "
                      + "; ".join(named(row) for row in review["would_hold_with_ends_that_go_together"]) + ".\n", self.block)
        self.assertIn("\nAt the study values alone these entries would read otherwise: "
                      + "; ".join(f"{named(row)}, {row['at_the_study_values_alone']} (over the covered ranges: {row['state']})"
                                  for row in review["differs_at_the_study_values"]) + ".\n", self.block)

        # The two lines on the moments, from the run records.
        bow, up = self.face["bow"], self.face["group_up"]
        along = [abs(run["cases"]["FX"]["bracket_holding_moment_Nmm"][1] / run["cases"]["FX"]["load"]["value"]) for run in self.runs]
        name = self.runs[along.index(max(along))]["name"]
        self.assertIn(f"\n- About the bar, by statics: {bow:g} N·mm per N of load in the plane of the pad and {up:g} N·mm per N of "
                      f"load through it. The 48 runs of the pad-height study give {bow:g} and {up:g}.\n", self.block)
        self.assertIn(f"\n- About the upright axis, the largest in those runs: {max(along):.1f} N·mm per N of load along the bar "
                      f"(run `{name}`; the smallest is {min(along):.1f}), {self.upright['FY']:.2f} per N in the plane of the pad, "
                      f"{self.upright['FZ']:.2f} per N through it, and {self.upright['MZ'] * 1000:.1f} N·mm per N·m of the "
                      "couple.\n", self.block)

    def test_readme_says_what_the_record_says(self) -> None:
        cases, counts, review = self.summary["cases"], self.summary["counts"], self.summary["review"]
        states = {(case, bound, name): entry["bounds"][bound]["classes"][name]["state"]
                  for case, entry in cases.items() for bound in BOUNDS for name in CLASSES}
        section = self.tail.split("## What the results say")[1].split("## What the review found")[0]
        self.assertEqual([flowed("- " + part) for part in section.split("\n- ")[1:]], SAYS)

        # First statement. By the frozen rule one entry does not hold with either class, and neither survives.
        for name in CLASSES:
            self.assertEqual([key[:2] for key, value in states.items() if key[2] == name and value == "does not hold"],
                             [("clutch_engagement_first_gear", "max")])
        still = {row["class"]: row["still_does_not_hold"] for row in review["does_not_hold"]}
        free, off = "with_no_pull_counted", "with_the_pull_taken_off"
        alone, both = "if_the_pad_slips_only_when_all_four_bolts_slip", "with_both"
        best = "with_the_most_a_bolt_can_keep"
        # With class 10.9 the state falls on the clamp load alone, by the rule of the most loaded bolt.
        self.assertIs(still["10.9"][best], False)
        self.assertEqual(still["10.9"][both], {free: False, off: False})
        strong = [row for row in review["does_not_hold"] if row["class"] == "10.9"][0]["friction_needed"]
        self.assertGreater(strong["with_the_most_clamp_load"], self.faces["high"])      # slips at the "most clamp load"
        self.assertLess(strong[best], self.faces["high"])                               # and no longer at the most kept
        # With class 8.8 it stands at the favourable end: the most a bolt can keep, the pad slipping only as a whole,
        # and no pull counted. And not by a hair.
        self.assertIs(still["8.8"][best], True)
        self.assertEqual(still["8.8"][alone], {free: True, off: True})
        self.assertEqual(still["8.8"][both], {free: True, off: True})
        weak = [row for row in review["does_not_hold"] if row["class"] == "8.8"][0]
        needed = weak["clamp_load_needed_if_the_pad_slips_only_when_all_four_bolts_slip_N"][free]["lowest_over_the_covered_ranges"]
        self.assertGreater(needed / review["the_most_a_bolt_can_keep_N"]["8.8"], 1.05)
        clutch = cases["clutch_engagement_first_gear"]["bounds"]["max"]["components"]
        arm = math.hypot(self.face["bolt_upper"] / 2, self.face["bolt_rows"] / 2)
        polar = sum(x * x + y * y for x, y in own_points(self.face))
        by_couple, by_vertical_load = clutch["MZ_Nmm"] * arm / polar, abs(clutch["FY_N"]) / 4
        self.assertAlmostEqual(by_couple / by_vertical_load, 1.0, delta=0.15)
        self.assertEqual((clutch["FX_N"], clutch["FZ_N"]), (0.0, 0.0))
        # Its vertical load is far more than the weight: the drive reaction is in it.
        self.assertGreater(abs(clutch["FY_N"]), 5 * abs(cases["static_1g"]["bounds"]["max"]["components"]["FY_N"]))

        # Second statement.
        self.assertEqual([key for key, value in states.items() if key[2] == "8.8" and value == "holds"], [])
        self.assertEqual(sum(tally["8.8"]["holds"] for tiers in counts.values() for tally in tiers.values()), 0)
        weak = self.summary["classes"]["8.8"]
        self.assertGreater(self.summary["embedding"]["loss_N"]["high"] / weak["after_the_scatter_of_tightening_N"]["high"], 0.5)
        static = cases["static_1g"]["bounds"]["nominal"]["classes"]["8.8"]
        self.assertIn({"case": "static_1g", "load": "nominal", "class": "8.8", "state": "depends",
                       "at_the_study_values_alone": "holds"}, review["differs_at_the_study_values"])
        self.assertLess(abs(static["friction_needed_over_the_covered_ranges"]["highest_with_the_least_clamp_load"]
                            - self.faces["low"]), 0.002)
        would = [(row["case"], row["load"], row["class"]) for row in review["would_hold_with_ends_that_go_together"]]
        self.assertEqual(sorted(key for key in would if key[2] == "8.8"),
                         [(case, "nominal", "8.8") for case in ("braking_1g", "cornering_1g", "fore_aft_3g", "static_1g")])

        # Third statement: the entries that hold with class 10.9 are these nine, and every other judged one depends,
        # but for the one of the first statement.
        hold = {(case, bound) for case in ("static_1g", "cornering_1g", "braking_1g", "fore_aft_3g") for bound in BOUNDS}
        hold.add(("rough_road_up", "nominal"))
        for (case, bound, name), value in states.items():
            if name == "10.9" and value is not None:
                expected = ("holds" if (case, bound) in hold
                            else "does not hold" if (case, bound) == ("clutch_engagement_first_gear", "max") else "depends")
                self.assertEqual(value, expected, (case, bound))
        # One of those that depend would hold with a loss by embedding whose ends go together.
        self.assertEqual([key for key in would if key[2] == "10.9"], [("kerb_3g_sideways", "nominal", "10.9")])
        # The tightening the class stands for aims at nine tenths of the yield point.
        self.assertEqual(self.inputs["tightening"]["utilisation_of_yield"], 0.9)
        for bound in BOUNDS:
            self.assertIsNone(states[("impact_11g", bound, "8.8")])
            self.assertEqual(self.readme.count(f"| impact_11g | retention | {LEVELS[bound]} |"), 2)
        self.assertEqual(self.readme.count("| not judged |"), 4)

        # The results block is the only place where a result stands as a number.
        for part in (self.head, self.tail):
            self.assertIsNone(re.search(r"\d+(?:\.\d+)?\s*(?:kN|MPa|N·m|µm|N\b)", part))
            self.assertIsNone(re.search(r"(?<![\d.])0\.\d+", part))

    def test_page_and_record_say_what_the_screening_is_not(self) -> None:
        text, record = flowed(self.readme), self.summary
        for words in PINNED:
            self.assertEqual(text.count(words), 1, words)
        for label in LABELS:
            self.assertIsNone(re.search(rf"(?<!\bnot )\b{label}\b", text, re.IGNORECASE), label)
        self.assertIs(record["physical_validation"], False)
        self.assertIsNone(record["strength_pass"])
        self.assertIs(record["manufacturing_authorized"], False)
        self.assertEqual((record["fills_measurement_plan_dimensions"], self.inputs["fills_measurement_plan_dimensions"]), ([], []))
        self.assertIs(self.inputs["manufacturing_authorized"], False)
        self.assertEqual(record["limits"], self.inputs["limits"])
        self.assertEqual(record["what_this_is"], self.inputs["what_this_is"])
        self.assertIn("not a verification of a bolted joint", record["what_this_is"])
        self.assertIn("Nothing here supports a claim of fit, strength, fatigue life or manufacture.", record["limits"])
        plan = load(PAD / "plan.json")
        self.assertEqual((record["part_id"], record["part_number"]), (plan["part_id"], plan["part_number"]))
        self.assertEqual((record["safety_class"], record["catalogue_status"]), ("safety_critical", "concept"))
        self.assertIn("no bolt, preload, contact or friction is modelled", plan["limits"])
        # No strength of the bolt stands on the page beside the stresses, which are compared with nothing.
        self.assertNotIn("strength of the", self.block.lower())

    def test_folder_holds_the_screening_and_nothing_else(self) -> None:
        names = sorted(path.name for path in HERE.iterdir() if path.name != "__pycache__")
        self.assertEqual(names, ["README.md", "inputs.json", "joint.py", "summary.json"])
        for name in names:
            self.assertLess((HERE / name).stat().st_size, 1_000_000, name)
        self.assertEqual(self.summary["schema"], "993-eng-carrier-bolted-joint-summary/2")
        self.assertEqual(self.inputs["schema"], "993-eng-carrier-bolted-joint-inputs/1")


if __name__ == "__main__":
    unittest.main()
