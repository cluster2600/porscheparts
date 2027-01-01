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
- every sentence of "What the results say" is set against the record;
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
LABELS = ("accurate", "fitted", "tested", "safe", "released", "approved", "certified", "validated", "verified")
# M10, as a public handbook of a fastener maker tabulates it from VDI 2230: friction, preload in kN, torque in N m.
TABULATED = {"8.8": [(0.08, 31.0, 36.0), (0.12, 29.6, 48.0)], "10.9": [(0.12, 43.4, None)]}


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


class BoltedJointTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.joint = joint()
        cls.inputs = load(HERE / "inputs.json")
        cls.summary = load(HERE / "summary.json")
        cls.readme = (HERE / "README.md").read_text(encoding="utf-8")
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

    # ---- the loads on the bolts, worked out here ----

    def rows(self, face: dict, case: dict, bound: str, check: bool = False) -> list[tuple[float, float, int]]:
        """Per combination of signs, face of the pad and sense of the upright moment, and per bolt: the force in the
        plane, the pull, the bolt. About the middle of the group, in closed form for a pattern that is alike left
        and right."""
        half = face["bolt_rows"] / 2
        points = [(-face["bolt_upper"] / 2, half), (face["bolt_upper"] / 2, half),
                  (-face["bolt_lower"] / 2, -half), (face["bolt_lower"] / 2, -half)]
        sxx, syy = sum(x * x for x, _ in points), sum(y * y for _, y in points)
        self.assertAlmostEqual(sum(x * y for x, y in points), 0.0, places=9)
        out = []
        for fx, fy, fz, mz in own_signed(case, bound):
            about_bar = -(face["bow"] + self.design["tube_offset"]) * fy - (face["group_up"] - self.design["mount_height"]) * fz
            size = sum(self.upright[unit] * abs(value) for unit, value in zip(UNITS, (fx, fy, fz, mz)))
            for turn in (1, -1):
                about_upright = turn * size
                pushes = [(fx / 4 - mz * y / (sxx + syy), fy / 4 + mz * x / (sxx + syy)) for x, y in points]
                pulls = [fz / 4 + about_bar * y / syy - about_upright * x / sxx for x, y in points]
                if check:       # what the four bolts take together is what the bracket passes into the pad
                    scale = max(1.0, abs(fx), abs(fy), abs(fz))
                    self.assertAlmostEqual(sum(p[0] for p in pushes) / scale, fx / scale, places=9)
                    self.assertAlmostEqual(sum(p[1] for p in pushes) / scale, fy / scale, places=9)
                    self.assertAlmostEqual(sum(x * p[1] - y * p[0] for (x, y), p in zip(points, pushes)), mz, delta=1e-6 * max(1.0, abs(mz)))
                    self.assertAlmostEqual(sum(pulls) / scale, fz / scale, places=9)
                    self.assertAlmostEqual(sum(y * pull for (_, y), pull in zip(points, pulls)), about_bar, delta=1e-6 * max(1.0, abs(about_bar)))
                    self.assertAlmostEqual(-sum(x * pull for (x, _), pull in zip(points, pulls)), about_upright, delta=1e-6 * max(1.0, size))
                for side in (1, -1):
                    out.extend((math.hypot(*pushes[i]), max(side * pulls[i], 0.0), i) for i in range(4))
        return out

    @staticmethod
    def friction(rows: list, clamp: float) -> float:
        """The friction the most demanding bolt needs; infinite where the pull uses up the clamp load."""
        return max(math.inf if clamp - pull <= 0 else push / (clamp - pull) for push, pull, _ in rows)

    def clamp_loads(self) -> dict:
        """Permitted preload, torque, most and least clamp load of each class, worked out here from the inputs."""
        bolt, tight, bed = self.inputs["fastener"], self.inputs["tightening"], self.inputs["embedding"]
        d, pitch, glide = bolt["thread"]["d_mm"], bolt["thread"]["pitch_mm"], self.inputs["friction"]["thread_and_head"]
        microns = bed["micrometres"]
        settles = {end: microns["thread"] + 2 * microns["head_or_nut_face"][end] + bed["inner_faces"][end] * microns["inner_face"][end]
                   for end in ("low", "high")}
        loss = {"low": settles["low"] / 1000 / own_give(d, pitch, bed["grip_mm"]["high"], bolt["E_MPa"]),
                "high": settles["high"] / 1000 / own_give(d, pitch, bed["grip_mm"]["low"], bolt["E_MPa"])}
        out = {"settles": settles, "loss": loss, "classes": {}}
        for name, steel in bolt["classes"].items():
            permitted = own_preload(d, pitch, steel["Rp02_MPa"], glide["low"], tight["utilisation_of_yield"])
            out["classes"][name] = {
                "permitted": permitted,
                "torque": permitted * own_torque_per_load(d, pitch, glide["low"], (bolt["head_bearing_mm"] + bolt["hole_mm"]) / 2),
                "most": permitted / tight["scatter"]["low"],
                "least": permitted / tight["scatter"]["high"] - loss["high"],
                "shear": steel["shear_ratio"] * steel["Rm_MPa"]}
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
        self.assertIn("estimated by hand several of the results that follow", self.inputs["seen_before_these_inputs"])
        self.assertIn("committed before\n`joint.py` was first run on it", self.readme)

    def test_files_read_are_the_files_as_they_are(self) -> None:
        now = {name: sha256(path) for name, path in READ.items()}
        self.assertEqual(self.inputs["read_sha256"], now)
        self.assertEqual(self.summary["read_sha256"], now)
        self.assertEqual({name: path.resolve() for name, path in self.joint.READ.items()}, {name: path.resolve() for name, path in READ.items()})

    def test_registered_rows_are_those_of_the_parts_list(self) -> None:
        rows = {row["position"]: row for row in load(READ["requirements.json"])["assembly"]}
        named = self.inputs["registered"]
        for key, position, quantity, designation in (("bolts", 19, 4, "M10 x 20"), ("nuts", 20, 4, "M10"), ("washers", 6, 8, "A 10.5")):
            self.assertEqual(named[key], {"position": position, "quantity": quantity, "designation": designation})
            self.assertEqual((rows[position]["quantity"], rows[position]["designation"]), (quantity, designation))
            self.assertEqual(self.summary["registered"][key], named[key])
        self.assertIn("shared by the illustrated joints", rows[6]["role"])
        self.assertEqual(self.summary["registered"]["not_registered"], named["not_registered"])
        for words in ("four bolts M10 x 20, four nuts M10, and washers A 10.5", "no tightening torque, no"):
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
                for preload in (own_preload(d, pitch, proof, friction, 0.9), self.joint.permitted_preload(cut, pitch, proof, friction, 0.9)):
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
        self.assertLess(bed["bolt_gives_micrometres_per_kN"]["at_the_short_grip"], bed["bolt_gives_micrometres_per_kN"]["at_the_long_grip"])
        self.assertEqual(set(self.summary["classes"]), {"8.8", "10.9"})
        for name, bolt in own["classes"].items():
            said = self.summary["classes"][name]
            self.assertAlmostEqual(said["permitted_assembly_preload_N"], bolt["permitted"], delta=1.0)
            self.assertAlmostEqual(said["torque_that_gives_it_at_the_lowest_friction_Nm"], bolt["torque"] / 1000, delta=0.2)
            self.assertAlmostEqual(said["most_clamp_load_N"], bolt["most"], delta=1.0)
            self.assertAlmostEqual(said["least_clamp_load_N"], bolt["least"], delta=1.0)
            self.assertAlmostEqual(said["after_the_scatter_of_tightening_N"]["high"] - bed["loss_N"]["high"], said["least_clamp_load_N"], delta=0.11)
            self.assertEqual(said["after_the_scatter_of_tightening_N"]["low"], said["most_clamp_load_N"])
            self.assertAlmostEqual(said["shear_strength_of_the_shank_MPa"], bolt["shear"], places=6)
            self.assertGreater(said["least_clamp_load_N"], 0.0)
        self.assertEqual(self.inputs["friction"]["thread_and_head"], {"low": 0.08, "high": 0.16})
        self.assertEqual(self.inputs["tightening"]["scatter"], {"low": 1.6, "high": 2.0})

    # ---- the loads ----

    def test_bracket_moments_are_those_of_the_runs(self) -> None:
        moments = self.summary["bracket_moments"]
        self.assertEqual(len(self.runs), 48)
        self.assertEqual(moments["about_the_bar_per_unit_load"], {"FY": -self.face["bow"], "FZ": -self.face["group_up"]})
        self.assertEqual((self.design["tube_offset"], self.design["mount_height"]), (0.0, 0.0))
        for run in self.runs:       # statics gives the moment about the bar, and every run agrees
            for unit, expected in (("FY", -self.face["bow"]), ("FZ", -self.face["group_up"]), ("FX", 0.0), ("MZ", 0.0)):
                case = run["cases"][unit]
                self.assertAlmostEqual(case["bracket_holding_moment_Nmm"][0] / case["load"]["value"], expected, places=5, msg=run["name"])
        for unit in UNITS:
            self.assertAlmostEqual(moments["about_the_upright_per_unit_load"][unit], self.upright[unit], places=6)
            low, high = moments["in_the_runs_of_the_pad_height_study"][unit]["about_the_upright"]
            self.assertAlmostEqual(max(abs(low), abs(high)), self.upright[unit], places=6)
        # Statics alone would not bound the moment about the upright axis: the largest exceeds load times bow.
        self.assertGreater(self.upright["FX"], self.face["bow"])
        self.assertEqual(moments["in_the_runs_of_the_pad_height_study"]["FX"]["largest_about_the_upright_in_run"], "t5_h95__face__fine")

    def test_loads_on_the_bolts_balance_the_case_and_are_those_of_the_record(self) -> None:
        faces = self.inputs["friction"]["faces"]
        self.assertEqual(faces, {"low": 0.10, "high": 0.23})
        self.assertEqual([case["name"] for case in self.loads["cases"]], list(self.summary["cases"]))
        self.assertEqual(len(self.loads["cases"]), 12)
        centres = self.summary["bolt_centres_mm"]
        self.assertEqual(list(centres), list(BOLTS))
        half, gx, gy = self.face["bolt_rows"] / 2, self.face["group_side"], self.face["group_up"]
        self.assertEqual(centres, {"upper left": [gx - self.face["bolt_upper"] / 2, gy + half], "upper right": [gx + self.face["bolt_upper"] / 2, gy + half],
                                   "lower left": [gx - self.face["bolt_lower"] / 2, gy - half], "lower right": [gx + self.face["bolt_lower"] / 2, gy - half]})
        for case in self.loads["cases"]:
            entry = self.summary["cases"][case["name"]]
            self.assertEqual((entry["tier"], entry["both_signs_of"]), (case["tier"], case.get("run_both_signs_of") or []))
            self.assertEqual(list(entry["bounds"]), list(BOUNDS))
            for bound in BOUNDS:
                rows = self.rows(self.face, case, bound, check=True)
                said = entry["bounds"][bound]
                self.assertEqual(said["components"], {KEYS[unit]: float(case.get(KEYS[unit], {}).get(bound, 0.0)) for unit in UNITS})
                here = said["at_the_study_values"]
                self.assertAlmostEqual(here["in_the_plane_on_the_most_loaded_bolt_N"], max(row[0] for row in rows), delta=0.06)
                self.assertAlmostEqual(here["largest_pull_on_a_bolt_N"], max(row[1] for row in rows), delta=0.06)
                self.assertIn(here["that_bolt"], BOLTS)
                for key, friction in (("at_the_lowest_friction", faces["low"]), ("at_the_highest_friction", faces["high"])):
                    self.assertAlmostEqual(here["clamp_load_needed_N"][key], max(push / friction + pull for push, pull, _ in rows), delta=0.06)
                over = max(max(push / faces["low"] + pull for push, pull, _ in self.rows(face, case, bound)) for face in [self.face] + self.covered)
                self.assertAlmostEqual(said["clamp_load_needed_at_the_lowest_friction_over_the_covered_ranges_N"], over, delta=0.06)
        # A load in the plane with no couple is shared alike: a quarter each.
        down = self.summary["cases"]["rough_road_down"]["bounds"]["max"]
        self.assertAlmostEqual(down["at_the_study_values"]["in_the_plane_on_the_most_loaded_bolt_N"], abs(down["components"]["FY_N"]) / 4, delta=0.06)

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

    # ---- the states ----

    def test_states_follow_from_the_numbers(self) -> None:
        faces, own = self.inputs["friction"]["faces"], self.clamp_loads()["classes"]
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
                    low, high = min(self.friction(r, bolt["most"]) for r in over), max(self.friction(r, bolt["least"]) for r in over)
                    for value, expected in ((at["with_the_most_clamp_load"], self.friction(rows, bolt["most"])),
                                            (at["with_the_least_clamp_load"], self.friction(rows, bolt["least"])),
                                            (span["lowest_with_the_most_clamp_load"], low), (span["highest_with_the_least_clamp_load"], high)):
                        if math.isinf(expected):
                            self.assertIsNone(value, (case["name"], bound, name))
                        else:
                            self.assertAlmostEqual(value, expected, delta=2e-4, msg=(case["name"], bound, name))
                    expected = "holds" if high <= faces["low"] else "does not hold" if low > faces["high"] else "depends"
                    if case["tier"] not in judged:
                        expected = None
                    else:
                        tally = counts.setdefault(bound, {}).setdefault(case["tier"], {}).setdefault(name, {"holds": 0, "depends": 0, "does not hold": 0})
                        tally[expected] += 1
                        # No state turns on the last digit the record keeps.
                        for value, limit in ((low, faces["high"]), (high, faces["low"])):
                            self.assertGreater(abs(value - limit), 5e-4, (case["name"], bound, name))
                    self.assertEqual(said[name]["state"], expected, (case["name"], bound, name))
        self.assertEqual(self.summary["counts"], counts)
        self.assertEqual(sum(sum(tally.values()) for tiers in counts.values() for classes in tiers.values() for tally in classes.values()), 2 * 2 * 11)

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

    # ---- the page ----

    def test_readme_says_what_the_record_says(self) -> None:
        text, cases, counts = flowed(self.readme), self.summary["cases"], self.summary["counts"]
        states = {(case, bound, name): entry["bounds"][bound]["classes"][name]["state"]
                  for case, entry in cases.items() for bound in BOUNDS for name in ("8.8", "10.9")}
        self.assertIn("**With class 8.8 no judged case holds over the whole of the assumptions.**", text)
        self.assertEqual([key for key, value in states.items() if key[2] == "8.8" and value == "holds"], [])
        self.assertEqual(sum(tally["8.8"]["holds"] for tiers in counts.values() for tally in tiers.values()), 0)
        self.assertIn("**One case does not hold with either class: the clutch engagement in first gear at the highest load.**", text)
        for name in ("8.8", "10.9"):
            self.assertEqual([key[:2] for key, value in states.items() if key[2] == name and value == "does not hold"],
                             [("clutch_engagement_first_gear", "max")])
        # "There the couple about the crank direction loads the bolts as much as the weight does."
        clutch = cases["clutch_engagement_first_gear"]["bounds"]["max"]["components"]
        arm = math.hypot(self.face["bolt_upper"] / 2, self.face["bolt_rows"] / 2)
        polar = 2 * (self.face["bolt_upper"] / 2) ** 2 + 2 * (self.face["bolt_lower"] / 2) ** 2 + 4 * (self.face["bolt_rows"] / 2) ** 2
        by_couple, by_weight = clutch["MZ_Nmm"] * arm / polar, abs(clutch["FY_N"]) / 4
        self.assertIn("There the couple about the crank direction loads the bolts as much as the weight does.", text)
        self.assertAlmostEqual(by_couple / by_weight, 1.0, delta=0.15)
        self.assertIn("**With class 10.9 the static load, cornering, braking and the fore-and-aft abuse case hold at both loads.** "
                      "The rough road downwards, the launch and the two shock cases depend on the assumptions at both loads.", text)
        for case in ("static_1g", "cornering_1g", "braking_1g", "fore_aft_3g"):
            self.assertEqual([states[(case, bound, "10.9")] for bound in BOUNDS], ["holds", "holds"], case)
        for case in ("rough_road_down", "launch_first_gear", "shock_6g_down", "shock_4g_up"):
            self.assertEqual([states[(case, bound, "10.9")] for bound in BOUNDS], ["depends", "depends"], case)
        for bound in BOUNDS:
            self.assertIsNone(states[("impact_11g", bound, "8.8")])
            self.assertEqual(self.readme.count(f"| impact_11g | retention | {'nominal' if bound == 'nominal' else 'highest'} |"), 2)
        self.assertEqual(self.readme.count("| not judged |"), 4)
        # The results block is the only place where a result stands as a number.
        head, rest = self.readme.split(self.joint.START)
        _, tail = rest.split(self.joint.END)
        for part in (head, tail):
            self.assertIsNone(re.search(r"\d+(?:\.\d+)?\s*(?:kN|MPa|N·m|µm)", part))

    def test_page_and_record_say_what_the_screening_is_not(self) -> None:
        text, record = flowed(self.readme), self.summary
        for words in ("> Concept only, not for manufacture.",
                      "verification of a bolted joint and not a statement about the real joint, and nothing",
                      "supports a claim of fit, strength, fatigue life or manufacture.",
                      "VDI 2230 itself was not read.",
                      "No margin against slipping is applied, though the guideline asks for one",
                      "it changes no verdict of that study",
                      "are compared with nothing: no limit for either is declared for the concept",
                      "allowed for concept studies only by [decision 0026]",
                      "The loads are the screening loads of the concept studies. None is measured.",
                      "no second reader has read the page, and no planted errors have been tried on the tests. No engineer has seen it."):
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

    def test_folder_holds_the_screening_and_nothing_else(self) -> None:
        names = sorted(path.name for path in HERE.iterdir() if path.name != "__pycache__")
        self.assertEqual(names, ["README.md", "inputs.json", "joint.py", "summary.json"])
        for name in names:
            self.assertLess((HERE / name).stat().st_size, 1_000_000, name)
        self.assertEqual(self.summary["schema"], "993-eng-carrier-bolted-joint-summary/1")
        self.assertEqual(self.inputs["schema"], "993-eng-carrier-bolted-joint-inputs/1")


if __name__ == "__main__":
    unittest.main()
