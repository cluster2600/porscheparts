"""Guard the frozen plan, the receipts and the generated pages of the sizing study of 31 December 2026.

What these tests cannot see. The stress fields stay outside Git. results/readings-coarse.json and
results/readings-fine.json hold what summarise.py --work read from them, and are tied to the
committed runs only this far:
- by the SHA-256 of the result file and of the node positions each run of the readings names;
- every reading sits where the plan allows one: in the strip of its station, outside the left-out
  zones, in the region its position gives, and its mark for a poor element follows the record;
- the readings agree with each other: a station value is the largest of the values of its three
  parts, at the same node; no value exceeds the largest value of its field; a node has one
  position and one region wherever it is read in a run;
- a load case with one component is the unit load scaled, at the same node; a load case with
  several components lies between two bounds from the unit loads. The same holds for the largest
  value of the field under a load case.
That a reading is the largest value of its strip or of its region is confirmed only by
summarise.py --work, with the fields.

results/field-beside-washers.json holds what summarise.py --work --beside read from the fields of
the fine level after the review of the study. It is tied to the readings by the node, the value
and the signs of every entry, and by its distances within the rounding of the positions. Whether a
node of the left-out zone carries a larger stress, close to the value or in the same bend, is
confirmed only with the fields. So is where the zone carries the most: here that is held by its
counts per candidate and by the range of its distance from the rigid rim, as fixed numbers.

Also outside these tests:
- what the run script wrote into results/runs.json is taken as written: the travel of the bracket,
  the balance of forces, the volumes and the mesh figures. The tests check what ties them together:
  the travel per unit load falls with a thicker sheet and with a deeper edge, the volume a millimetre
  of edge depth adds is even and in proportion to the sheet, the drawn volume lies within 0.02 % of
  the volume of the mesh before the bar is bent (0.004 % at the coarse level), and the reference
  candidate has the travel and the volumes of the run of the bend-radius study it repeats. A change
  made alike to the drawn and to the mesh volume of every run of one sheet thickness would still
  pass, and it could change a printed mass;
- the finite-element values of results/strip-check.json are taken as the run script wrote them;
  the tests check the exact solution, the rows the plan asks for and the verdict drawn from them;
- of README.md, only the list it shares with RESULTS.md is compared with the results, and the
  sentences these tests name;
- the reader takes its functions from the reader of the bend-radius study, and its rules are tested
  there. The summary records the SHA-256 of that file: when the file changes, summarise.py --check
  fails until the summary is rebuilt, and the change then shows in results/summary.json.
"""
import ast
import hashlib
import importlib.util
import itertools
import json
import math
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PART = ROOT / "parts/993-eng-carrier-0001"
STUDY = PART / "source/steel-concept-sizing-20261231"
BEND = PART / "source/steel-concept-bend-radius-20261231"
BASE = PART / "source/steel-concept-20261230"
INPUTS = json.loads((PART / "source/web-geometry-20261223/study-inputs.json").read_text(encoding="utf-8"))
PLAN_SHA256 = "72555f1f20c3a1372b5b63fbd20926e83137e872388035fde543cf0bad57611f"
RUN_SCRIPT_SHA256 = "04e0b1331266fcbd999f431f624e9dd41b7becf51bfb7971ced1ffd29fabb04e"
# What the verdicts were drawn with: the load cases of 30 December and the screening limits of the criteria file.
LOADS_SHA256 = "cbb37be7ff5fd3d10f088123a69a94f3de9955112c3c172e052ce8d113594b62"
LIMITS_MPA = {"service": 140.0, "abuse": 350.0}
TRAVEL_LIMIT_MM = 1.5
NAMES = {
    "bolt_upper": ("bolt_pattern", "upper_pair_apart"), "bolt_lower": ("bolt_pattern", "lower_pair_apart"),
    "bolt_rows": ("bolt_pattern", "rows_apart"), "group_up": ("bolt_pattern", "group_above_tube_middle"),
    "group_side": ("bolt_pattern", "group_sideways"), "bow": ("bend", "middle_to_tube_line"),
    "lean_from": ("bend", "arms_lean_from_centre"),
}
REUSED = {"bend_model.py": BEND, "strip_check.py": BEND, "shellfe.py": BASE, "carrier_model.py": BASE, "solid_check.py": BASE}
UNIT = ("FY", "FZ", "FX", "MZ")
COMPONENT = {"FY": "FY_N", "FZ": "FZ_N", "FX": "FX_N", "MZ": "MZ_Nmm"}
REGIONS = ("web", "bend", "edge")
BOUNDS = ("nominal", "max")
ROUNDING = 0.006            # mm: positions in the readings are rounded to 0.01 mm
NEAR = 0.015                # mm: a distance to 0.01 mm against the same distance from a rounded position
KEPT = 9                    # figures the summary keeps of a value it derives


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(name: str):
    return json.loads((STUDY / name).read_text(encoding="utf-8"))


def readings() -> dict:
    """The readings of the two mesh levels as one table of runs, with the rules they name."""
    runs, rules = {}, []
    for level in read("plan.json")["mesh"]["levels"]:
        doc = read(f"results/readings-{level}.json")
        assert doc["level"] == level and all(name.endswith(f"__{level}") for name in doc["runs"])
        runs.update(doc["runs"])
        rules.append(doc["rules"])
    assert all(rule == rules[0] for rule in rules)
    return {"runs": runs, "rules": rules[0]}


def summarise():
    spec = importlib.util.spec_from_file_location("sizing_summarise", STUDY / "summarise.py")
    loaded = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(loaded)
    return loaded


def constant(script: str, name: str, folder: Path = STUDY):
    """A table written as a literal at the top of a script, without importing the script."""
    for node in ast.parse((folder / script).read_text(encoding="utf-8")).body:
        if isinstance(node, ast.Assign) and getattr(node.targets[0], "id", "") == name:
            return ast.literal_eval(node.value)
    raise AssertionError(f"{script} has no {name}")


def planned_jobs(plan: dict) -> list:
    """The runs plan.json asks for, in its order: every candidate at the coarse level, then at the fine level."""
    jobs = []
    for level, mesh in plan["mesh"]["levels"].items():
        for variant, v in plan["variants"].items():
            job = {"name": f"{variant}__{level}", "variant": variant, "level": level, "pad_blend": v["pad_blend"], "t": v["t"],
                   "edge_depth": v["edge_depth"], "inside_radius": v["inside_radius"], "size": mesh["size_mm"],
                   "bend_size": round(v["t"] / mesh["elements_through_the_sheet_in_a_bend"], 3)}
            if mesh.get("solver_memory_kb"):
                job["memory_kb"] = mesh["solver_memory_kb"]
            jobs.append(job)
    return jobs


def fingerprint(job: dict, stamp: dict) -> str:
    payload = {"stamp": stamp, "job": {key: job.get(key) for key in constant("sizing_model.py", "JOB_SETTINGS")}}
    return hashlib.sha256(json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def golovin(a: float, b: float, r: float, m: float) -> float:
    """Hoop stress at radius r of a curved bar (inside radius a, outside radius b) under the couple m per width."""
    n = (b * b - a * a) ** 2 - 4 * a * a * b * b * math.log(b / a) ** 2
    return -(4 * m / n) * (-(a * a * b * b / (r * r)) * math.log(b / a) + b * b * math.log(r / b)
                           + a * a * math.log(a / r) + b * b - a * a)


def change(before: float, after: float) -> float:
    return abs(after - before) / abs(after)


def rounded(value: float, digits: int) -> float:
    return float(f"{value:.{digits}g}")


def readings_of(run: dict):
    """Every reading of one run: (what it is, station or None, the reading)."""
    for c, state in run["unit"].items():
        for station, at in state["stations"].items():
            yield (c, "value"), station, at["value"]
            for region, part in at["regions"].items():
                yield (c, region), station, part
        yield (c, "field"), None, state["field_peak"]
    for name, case in run["cases"].items():
        for bound, combinations in case.items():
            for k, combination in enumerate(combinations):
                for station, at in combination["stations"].items():
                    yield (name, bound, k), station, at
                yield (name, bound, k, "field"), None, combination["field_peak"]


def case_values(coarse: dict, fine: dict, name: str, bound: str, rule: float) -> tuple[dict, dict]:
    """Per station of a load case: the value of the combination of signs that is largest at the fine level, for the
    stations that met the frozen rule and for all of them."""
    good, every = {}, {}
    for station in fine[name][bound][0]["stations"]:
        k = max(range(len(fine[name][bound])), key=lambda i: fine[name][bound][i]["stations"][station]["von_mises_MPa"])
        a = coarse[name][bound][k]["stations"][station]["von_mises_MPa"]
        b = fine[name][bound][k]["stations"][station]["von_mises_MPa"]
        every[station] = b
        if change(a, b) < rule:
            good[station] = b
    return good, every


def bracket_travel(case: dict, bound: str, record: dict) -> float:
    """The travel of the bracket under a load case, from its travel under the unit loads of one run, not rounded:
    the largest over the combinations of signs the load case asks for."""
    value = {c: case.get(COMPONENT[c], {}).get(bound, 0.0) for c in UNIT}
    flips = [c for c in UNIT if c in case.get("run_both_signs_of", [])]
    travel = 0.0
    for signs in itertools.product((1, -1), repeat=len(flips)):
        sign = dict(zip(flips, signs))
        u = [sum(value[c] * sign.get(c, 1) / record["cases"][c]["load"]["value"] * record["cases"][c]["bracket_u_mm"][k]
                 for c in UNIT if value[c]) for k in range(3)]
        travel = max(travel, math.sqrt(sum(x * x for x in u)))
    return travel


def half_way(value: float, figures: int = 3) -> bool:
    """Whether a stress, kept to six figures, sits exactly half-way between two numbers of that many figures."""
    digits = f"{abs(value):.5e}".split("e")[0].replace(".", "").rstrip("0")
    return len(digits) == figures + 1 and digits.endswith("5")


def bolt_centres(p: dict) -> list:
    return [(p["group_side"] + sx * span / 2, p["group_up"] + sy * p["bolt_rows"] / 2)
            for sy, span in ((1, p["bolt_upper"]), (-1, p["bolt_lower"])) for sx in (-1, 1)]


class CarrierSizing(unittest.TestCase):
    def test_plan_is_the_frozen_one_and_claims_nothing(self):
        self.assertEqual(sha256(STUDY / "plan.json"), PLAN_SHA256)
        plan = read("plan.json")
        self.assertEqual(plan["part_number"], "993 115 021 53")
        self.assertEqual((plan["safety_class"], plan["catalogue_status"]), ("safety_critical", "concept"))
        self.assertIs(plan["manufacturing_authorized"], False)
        self.assertEqual(plan["fills_measurement_plan_dimensions"], [])
        self.assertIn("ASSUMPTION", plan["candidates_tag"])
        self.assertIn("ASSUMPTION", plan["inside_radius_tag"])
        # The plan stands on the bend-radius study as it is committed: its plan and the sources it reuses.
        self.assertEqual(plan["follows"]["plan_sha256"], sha256(BEND / "plan.json"))
        self.assertEqual(set(plan["reused_sources_sha256"]), set(REUSED))
        for name, digest in plan["reused_sources_sha256"].items():
            with self.subTest(source=name):
                self.assertEqual(sha256(REUSED[name] / name), digest)
        # Nine candidates: three thicknesses by three depths, the inside radius at one and a half thicknesses.
        self.assertEqual({(v["t"], v["edge_depth"]) for v in plan["variants"].values()},
                         set(itertools.product((3.0, 4.0, 5.0), (40.0, 50.0, 60.0))))
        for name, v in plan["variants"].items():
            self.assertEqual(name, f"t{v['t']:g}_d{v['edge_depth']:g}")
            self.assertEqual((v["inside_radius"], v["pad_blend"]), (1.5 * v["t"], 30.0))
        module = summarise()
        self.assertIn(module.REFERENCE, plan["variants"])
        self.assertIn(f"ratio to that of {module.REFERENCE}", plan["comparisons"]["thickness_and_depth"])
        self.assertIn(module.SAME_AS, plan["comparisons"]["bend_radius_study"])
        self.assertIn("within 5 % of its limit", plan["comparisons"]["close"])
        self.assertEqual(plan["criteria"]["convergence"]["station_stress_change_below"], 0.05)

    def test_runs_come_from_the_committed_plan_and_sources(self):
        plan, runs = read("plan.json"), read("results/runs.json")
        stamp = runs["stamp"]
        self.assertEqual(sha256(STUDY / "sizing_model.py"), RUN_SCRIPT_SHA256)
        self.assertEqual(stamp["plan_sha256"], PLAN_SHA256)
        self.assertEqual(set(stamp["sources_sha256"]), {"sizing_model.py", *REUSED})
        for name, digest in stamp["sources_sha256"].items():
            with self.subTest(source=name):
                self.assertEqual(sha256((STUDY if name == "sizing_model.py" else REUSED[name]) / name), digest)
        self.assertEqual(constant("sizing_model.py", "JOB_SETTINGS"), constant("summarise.py", "JOB_SETTINGS"))
        # Every run of the plan is there, in the order of the plan, run or failed: none can be dropped quietly.
        jobs = planned_jobs(plan)
        self.assertEqual([record["name"] for record in runs["runs"]], [job["name"] for job in jobs])
        self.assertEqual(len(jobs), 2 * len(plan["variants"]))
        for job, record in zip(jobs, runs["runs"]):
            with self.subTest(run=job["name"]):
                # The fingerprint of a record is that of the committed sources, the plan, the tools and its settings.
                self.assertEqual(record["fingerprint"], fingerprint(job, stamp))
                self.assertEqual(record["stamp"], stamp)
                self.assertIs(record["trial"], False)
                self.assertEqual(record["status"], "ok")
                self.assertEqual(list(record["cases"]), list(UNIT))
                self.assertEqual(record["sheet"], {"t_mm": job["t"], "edge_depth_mm": job["edge_depth"],
                                                   "pad_blend_mm": job["pad_blend"], "inside_radius_mm": job["inside_radius"]})
        summary = read("results/summary.json")
        self.assertEqual((summary["runs"]["total"], summary["runs"]["ok"], summary["runs"]["failed"]), (len(jobs), len(jobs), []))
        self.assertEqual({row["fingerprint_follows_from_the_stamp"] for row in summary["runs"]["rows"]}, {True})

    def test_criteria_on_every_run_are_the_frozen_ones(self):
        plan, runs, summary = read("plan.json"), read("results/runs.json"), read("results/summary.json")
        crit = plan["criteria"]
        rows = {row["name"]: row for row in summary["runs"]["rows"]}
        for record in runs["runs"]:
            with self.subTest(run=record["name"]):
                balance = max(max(case["equilibrium"]["relative_force"], case["equilibrium"]["relative_moment"])
                              for case in record["cases"].values())
                volume = abs(record["volume_flat_mesh_mm3"] / record["volume_drawn_mm3"] - 1)
                row = rows[record["name"]]
                self.assertEqual(row["balance_within"], balance <= crit["equilibrium_relative_residual_at_most"])
                self.assertEqual(row["mesh_volume_within"], volume <= crit["mesh_volume_within"])
                self.assertLessEqual(balance, crit["equilibrium_relative_residual_at_most"])
                self.assertLessEqual(volume, crit["mesh_volume_within"])
                # Found by the second look at the study: the ties across the grid further down let a shift of the drawn
                # volume of one whole sheet thickness pass. Before the bar is bent the mesh holds the drawn solid far
                # closer than the limit of the plan asks: within 0.012 %, as the plan records it was seen before the freeze.
                # Found by the reviewers of that correction: at 0.02 % for every run, a shift of the drawn volume of a
                # whole sheet thickness by 0.007 % still passed and changed a printed mass. The coarse mesh holds the
                # drawn solid within 0.002 %, and the drawn volume is the same at both levels, so the coarse level is
                # held closer: the room that is left is too small to change a printed mass, which is checked here.
                coarse = record["name"].endswith("__coarse")
                self.assertLessEqual(volume, 4e-5 if coarse else 2e-4)
                if coarse:
                    # Every drawn volume that this tie lets pass beside the mesh volume as recorded prints the same mass.
                    density = plan["model"]["material"]["density_kg_m3"] * 1e-9
                    room = (record["volume_flat_mesh_mm3"] / (1 + 4e-5), record["volume_drawn_mm3"],
                            record["volume_flat_mesh_mm3"] / (1 - 4e-5))
                    self.assertEqual(len({f"{value * density:.3g}" for value in room}), 1)
                # The mass is the drawn volume at the density of the plan: the mesh has no part in it.
                self.assertEqual(row["mass_kg"],
                                 rounded(record["volume_drawn_mm3"] * plan["model"]["material"]["density_kg_m3"] * 1e-9, KEPT))
                # The quality the plan asks to record: the worst element, and the nodes of every element below 0.1.
                self.assertEqual(record["elements_below_quality"], len(record["poor_elements"]))
                self.assertTrue(all(element["quality"] < 0.1 and len(element["nodes"]) == 10 for element in record["poor_elements"]))
                self.assertEqual(record["min_element_quality_sicn"] < 0.1, bool(record["poor_elements"]))
                # The travel per unit load is what the bracket moved in the direction of the load, over the load.
                for c, case in record["cases"].items():
                    moved = case["bracket_u_mm"] if case["load"]["kind"].startswith("force") else case["bracket_rot_rad"]
                    self.assertAlmostEqual(case["compliance"] / (moved[case["load"]["dof"] - 1] / case["load"]["value"]), 1.0,
                                           places=6, msg=c)
        self.assertIs(summary["runs"]["equilibrium"]["ok"], True)
        self.assertIs(summary["runs"]["mesh_volume"]["ok"], True)
        # Statics: the reactions and the moment the bracket holds, in every run.
        for row in summary["runs"]["statics"]:
            with self.subTest(quantity=row["quantity"]):
                self.assertEqual(row["runs"], len(runs["runs"]))
                self.assertIs(row["same_in_every_run"], True)
                self.assertLess(row["largest_relative_gap"], 1e-5)
        # The two levels of a candidate are the same drawn solid.
        records = {record["name"]: record for record in runs["runs"]}
        for variant in plan["variants"]:
            coarse, fine = (rows[f"{variant}__{level}"] for level in plan["mesh"]["levels"])
            self.assertEqual(coarse["mass_kg"], fine["mass_kg"], variant)
            self.assertEqual(summary["candidates"][variant]["mass_kg"], fine["mass_kg"], variant)
            self.assertEqual(*(records[f"{variant}__{level}"]["volume_drawn_mm3"] for level in plan["mesh"]["levels"]), variant)
        # What the run script wrote is taken as written. These ties hold between its numbers, at both levels: the
        # volume a millimetre of edge depth adds is even and in proportion to the sheet, and the travel per unit load
        # falls with a thicker sheet and with a deeper edge.
        sheets = sorted({v["t"] for v in plan["variants"].values()})
        depths = sorted({v["edge_depth"] for v in plan["variants"].values()})
        for level in plan["mesh"]["levels"]:
            at = {(v["t"], v["edge_depth"]): records[f"{name}__{level}"] for name, v in plan["variants"].items()}
            steps = {t: [(at[t, b]["volume_drawn_mm3"] - at[t, a]["volume_drawn_mm3"]) / (b - a)
                         for a, b in zip(depths, depths[1:])] for t in sheets}
            for t in sheets:
                with self.subTest(level=level, sheet=t):
                    self.assertAlmostEqual(max(steps[t]) / min(steps[t]), 1.0, delta=1e-9)
                    self.assertAlmostEqual(steps[t][0] / t / (steps[sheets[0]][0] / sheets[0]), 1.0, delta=1e-8)
            for c in UNIT:
                travel = {key: record["cases"][c]["compliance"] for key, record in at.items()}
                for (t, thicker), d in itertools.product(zip(sheets, sheets[1:]), depths):
                    self.assertGreater(travel[t, d], travel[thicker, d], (level, c, t, d))
                for t, (d, deeper) in itertools.product(sheets, zip(depths, depths[1:])):
                    self.assertGreater(travel[t, d], travel[t, deeper], (level, c, t, d))

    def test_interfaces_are_the_registered_study_inputs(self):
        plan, table = read("plan.json"), readings()
        estimates = INPUTS["photo_estimates"]
        for name, run in table["runs"].items():
            p = run["parameters"]
            with self.subTest(run=name):
                self.assertEqual(p["span"], INPUTS["span"]["study_value_mm"])
                for key, (group, field) in NAMES.items():
                    self.assertEqual(p[key], estimates[group]["values_mm"][field]["study"], key)
                variant = plan["variants"][name.split("__")[0]]
                # Every parameter is the one the frozen model of 30 December declares; the candidate sets the sheet
                # thickness and the edge depth, and the rounding of the outline is that of the plan.
                expected = dict(constant("carrier_model.py", "INTERFACE", BASE), **constant("carrier_model.py", "DESIGN", BASE))
                expected.update({"t": variant["t"], "flange": variant["edge_depth"], "pad_blend": variant["pad_blend"]})
                expected["x_tube"] = expected["span"] / 2
                expected["x_end"] = expected["x_tube"] - expected["joint_radius"]
                self.assertEqual(p, expected)
                self.assertEqual(run["inside_radius_mm"], variant["inside_radius"])

    def test_every_reading_sits_where_the_plan_allows(self):
        plan, runs, table = read("plan.json"), read("results/runs.json"), readings()
        records = {record["name"]: record for record in runs["runs"]}
        self.assertEqual(set(table["runs"]), set(records))
        module = summarise()
        strip, line = table["rules"]["strip_mm_either_side"], table["rules"]["on_a_line_mm"]
        # The rules the readings name are those of the reader, and the strip is the one the plan words.
        self.assertEqual((strip, line), (module.B.STRIP, module.B.ON_A_LINE))
        self.assertEqual(strip, 4.0)
        self.assertIn("strips of 4 mm either side", plan["reading"]["stations"])
        seen = 0
        for name, run in table["runs"].items():
            record, p = records[name], run["parameters"]
            self.assertEqual(run["result_file_sha256"], record["kept"]["result_file_sha256"])
            self.assertEqual(run["flat_positions_sha256"], record["kept"]["flat_positions_sha256"])
            self.assertEqual(run["nodes"], record["nodes"])
            # The counts of a run are those of its record, so that the readings of another candidate do not fit it.
            self.assertEqual((list(run["nodes_by_region"]), sum(run["nodes_by_region"].values())), (list(REGIONS), record["nodes"]))
            self.assertLess(run["positions_agree_within_mm"], 0.01)
            self.assertLess(max(run["regions_off_the_drawn_solid_mm"].values()), 0.05)
            t, r_i = p["t"], record["inside_radius"]
            axis = t / 2 + r_i
            stations = {"pad_edge": p["pad_half_length"], "lean_start": p["lean_from"],
                        "arm_mid": 0.5 * (p["lean_from"] + p["x_end"]), "arm_outer": p["x_end"] - 40.0}
            self.assertEqual([stations[key] for key in ("pad_edge", "lean_start", "arm_mid", "arm_outer")], [100.0, 130.0, 244.0, 318.0])
            bolts = [(p["group_side"] + sx * span / 2, p["group_up"] + sy * p["bolt_rows"] / 2)
                     for sy, span in ((1, p["bolt_upper"]), (-1, p["bolt_lower"])) for sx in (-1, 1)]
            poor = {node for element in record["poor_elements"] for node in element["nodes"]}
            self.assertEqual(run["nodes_of_poor_elements"], len(poor), name)
            heights = []
            for what, station, at in readings_of(run):
                with self.subTest(run=name, what=what, station=station):
                    self.assertIsNotNone(at)
                    x, y, z = at["at_flat_mm"]
                    across = at["across_mm"]
                    # Inside the sheet of this candidate: no higher than the upper face of its web, no deeper than its edges.
                    self.assertTrue(-p["flange"] <= z <= t / 2)
                    heights.append(z)
                    # Left out: under a washer, down to one sheet thickness, and the last 18 mm of the sheet at each end.
                    self.assertLess(abs(x), p["x_end"] - p["joint_strip"] - 10.0 + ROUNDING)
                    under = any(math.hypot(x - cx, y - cy) <= p["washer"] / 2 + 2 * t - ROUNDING for cx, cy in bolts)
                    self.assertFalse(under and z >= -t + ROUNDING)
                    if station:
                        side = -1 if station.endswith("_left") else 1
                        self.assertLessEqual(abs(x - side * stations[station.rsplit("_", 1)[0]]), strip + ROUNDING)
                    # The region is the one the position gives; a node on a bounding line is in the bend.
                    if z < -axis - line - ROUNDING:
                        expected = {"edge"}
                    elif z <= -axis - line + ROUNDING:
                        expected = {"edge", "bend"}
                    elif across > axis + line + ROUNDING:
                        expected = {"web"}
                    elif across >= axis + line - ROUNDING:
                        expected = {"web", "bend"}
                    else:
                        expected = {"bend"}
                    self.assertIn(at["region"], expected)
                    if len(what) == 2 and what[1] in REGIONS:
                        self.assertEqual(at["region"], what[1])
                    self.assertEqual("bend_depth" in at, at["region"] == "bend")
                    if at["region"] == "bend":
                        self.assertTrue(-0.02 <= at["bend_depth"] <= 1.02 and -0.5 <= at["bend_angle_deg"] <= 90.5)
                    self.assertEqual(bool(at.get("at_poor_element")), at["node"] in poor)
                    self.assertTrue(1 <= at["node"] <= record["nodes"])
                    seen += 1
            # Some reading of a run sits on the upper face of the web and some on the free edge of a folded edge: the
            # readings of a run have the sheet thickness and the edge depth of its own candidate.
            self.assertEqual((min(heights), max(heights)), (-p["flange"], t / 2), name)
        self.assertGreater(seen, 8000)

    def test_readings_agree_with_each_other(self):
        table = readings()
        stations = fields = 0
        for name, run in table["runs"].items():
            # A node has one position and one region wherever it is read in a run.
            places = {}
            for what, station, at in readings_of(run):
                here = (at["at_flat_mm"], at["region"], at["across_mm"])
                self.assertEqual(places.setdefault(at["node"], here), here, (name, what, station))
            for c, state in run["unit"].items():
                top = state["field_peak"]["von_mises_MPa"]
                for station, at in state["stations"].items():
                    with self.subTest(run=name, unit_load=c, station=station):
                        parts = [part for part in at["regions"].values() if part]
                        largest = max(parts, key=lambda part: part["von_mises_MPa"])
                        # The station value is the largest of the values of the parts of its strip, at the same node.
                        self.assertEqual(at["value"], largest)
                        self.assertEqual(at["regions"][at["value"]["region"]], at["value"])
                        # Nothing read in a strip exceeds the largest value of the field.
                        self.assertTrue(all(part["von_mises_MPa"] <= top for part in parts))
                        stations += 1
            for case_name, case in run["cases"].items():
                for bound, combinations in case.items():
                    for combination in combinations:
                        top = combination["field_peak"]["von_mises_MPa"]
                        with self.subTest(run=name, case=case_name, bound=bound, signs=combination["signs"]):
                            self.assertTrue(all(at["von_mises_MPa"] <= top for at in combination["stations"].values()))
                            fields += 1
        self.assertEqual(stations, len(table["runs"]) * len(UNIT) * 8)
        self.assertGreater(fields, 500)

    def test_combined_load_cases_are_tied_to_the_unit_loads(self):
        runs, table = read("results/runs.json"), readings()
        loads = json.loads((BASE / "loads-v2.json").read_text(encoding="utf-8"))
        records = {record["name"]: record for record in runs["runs"]}
        exact = bounded = 0
        for name, run in table["runs"].items():
            unit_load = {c: records[name]["cases"][c]["load"]["value"] for c in UNIT}
            self.assertEqual(list(run["cases"]), [case["name"] for case in loads["cases"]])
            for case in loads["cases"]:
                flips = [c for c in UNIT if c in case.get("run_both_signs_of", [])]
                signs = [dict(zip(flips, s)) for s in itertools.product((1, -1), repeat=len(flips))]
                for bound in BOUNDS:
                    combinations = run["cases"][case["name"]][bound]
                    self.assertEqual([c["signs"] for c in combinations], signs)
                    factor = {c: abs(case[key][bound] / unit_load[c]) for c, key in COMPONENT.items() if case.get(key, {}).get(bound)}
                    for combination in combinations:
                        for station, at in combination["stations"].items():
                            unit = {c: run["unit"][c]["stations"][station]["value"] for c in factor}
                            with self.subTest(run=name, case=case["name"], bound=bound, station=station):
                                if len(factor) == 1:
                                    (c, f), = factor.items()
                                    self.assertEqual(at["node"], unit[c]["node"])
                                    self.assertAlmostEqual(at["von_mises_MPa"] / (f * unit[c]["von_mises_MPa"]), 1.0, delta=2e-5)
                                    exact += 1
                                else:
                                    parts = {c: f * unit[c]["von_mises_MPa"] for c, f in factor.items()}
                                    upper = sum(parts.values())
                                    lower = max(2 * part - upper for part in parts.values())
                                    self.assertLessEqual(at["von_mises_MPa"], upper * (1 + 2e-5))
                                    self.assertGreaterEqual(at["von_mises_MPa"], lower * (1 - 2e-5))
                                    bounded += 1
        self.assertGreater(exact, 1000)
        self.assertGreater(bounded, 1000)

    def test_convergence_follows_the_frozen_rules(self):
        plan, runs, table, summary = read("plan.json"), read("results/runs.json"), readings(), read("results/summary.json")
        records = {record["name"]: record for record in runs["runs"]}
        rule = plan["criteria"]["convergence"]
        self.assertEqual(list(plan["mesh"]["levels"]), ["coarse", "fine"])
        named = []
        for variant in plan["variants"]:
            coarse, fine = (f"{variant}__{level}" for level in ("coarse", "fine"))
            state = summary["convergence"][variant]
            self.assertIs(state["complete"], True)
            self.assertEqual(state["nodes"], [records[coarse]["nodes"], records[fine]["nodes"]])
            good = total = good_parts = parts = 0
            missed, missed_parts = [], []
            for c in UNIT:
                recorded = [records[name]["cases"][c]["compliance"] for name in (coarse, fine)]
                travel = change(*recorded)
                self.assertEqual(state["travel"][c]["converged"], travel < rule["compliance_change_below"], (variant, c))
                # The travel is the one the runs recorded, and its change is rounded once.
                self.assertEqual((state["travel"][c]["per_unit_load"], state["travel"][c]["change"]),
                                 (recorded, rounded(travel, KEPT)), (variant, c))
                for station, after in table["runs"][fine]["unit"][c]["stations"].items():
                    before = table["runs"][coarse]["unit"][c]["stations"][station]
                    moved = change(before["value"]["von_mises_MPa"], after["value"]["von_mises_MPa"])
                    total += 1
                    good += moved < rule["station_stress_change_below"]
                    if not moved < rule["station_stress_change_below"]:
                        missed.append((c, station, after["value"]["von_mises_MPa"]))
                    for region in REGIONS:
                        a, b = before["regions"][region], after["regions"][region]
                        if a and b:
                            parts += 1
                            shift = change(a["von_mises_MPa"], b["von_mises_MPa"])
                            good_parts += shift < rule["station_stress_change_below"]
                            if not shift < rule["station_stress_change_below"]:
                                # Named, with the station value of its strip when it is that value at the fine level.
                                top = {"coarse_MPa": before["value"]["von_mises_MPa"], "fine_MPa": b["von_mises_MPa"],
                                       "converged": moved < rule["station_stress_change_below"],
                                       "region_at_the_coarse_level": before["value"]["region"]} if after["value"] == b else None
                                missed_parts.append({"unit_load": c, "station": station, "region": region,
                                                     "coarse_MPa": a["von_mises_MPa"], "fine_MPa": b["von_mises_MPa"],
                                                     "change": rounded(shift, 3), "the_station_value_of_its_strip": top})
            self.assertEqual((state["station_values"], state["station_values_converged"]), (total, good), variant)
            self.assertEqual((state["region_values"], state["region_values_converged"]), (parts, good_parts), variant)
            self.assertEqual([(item["unit_load"], item["station"], item["fine_MPa"]) for item in state["not_converged"]], missed)
            self.assertEqual(state["region_values_not_converged"], missed_parts, variant)
            named += missed_parts
        # The page names every value per part that did not converge, and says which of them is a station value.
        page = (STUDY / "RESULTS.md").read_text(encoding="utf-8")
        line = next(text for text in page.split("\n") if text.startswith("- Values per part of a strip"))
        self.assertGreater(len(named), 0)
        for item in named:
            self.assertIn(f"({item['fine_MPa']:.3g} MPa, changed by {100 * change(item['coarse_MPa'], item['fine_MPa']):.1f} %)", line)
        tops = [item["the_station_value_of_its_strip"] for item in named if item["the_station_value_of_its_strip"]]
        self.assertEqual(line.count("changed by"), 1 + len(named) + len(tops))
        self.assertEqual(line.count("so the station value changed by"), len(tops))
        self.assertIn(f"{len(tops)} of them {'is' if len(tops) == 1 else 'are'} the station value of its strip at the fine level"
                      if tops else "None of them is the station value of its strip", line)
        readme = " ".join((STUDY / "README.md").read_text(encoding="utf-8").split())
        self.assertIn("The values per part of a strip that did not converge were counted and not named.", readme)

    def test_verdicts_follow_the_plan(self):
        plan, runs, table, summary = read("plan.json"), read("results/runs.json"), readings(), read("results/summary.json")
        loads = json.loads((BASE / "loads-v2.json").read_text(encoding="utf-8"))
        criteria = json.loads((PART / "evidence/acceptance-criteria.json").read_text(encoding="utf-8"))
        limits = {"service": criteria["criteria"]["allowable_static_stress_mpa"]["value"],
                  "abuse": criteria["material_placeholder"]["yield_mpa"]["value"]}
        travel_limit = criteria["criteria"]["max_displacement_mm"]["value"]
        # The verdicts were drawn with these loads and limits: a change to either file must show here first.
        self.assertEqual(sha256(BASE / "loads-v2.json"), LOADS_SHA256)
        self.assertEqual((limits, travel_limit), (LIMITS_MPA, TRAVEL_LIMIT_MM))
        on_a_limit = 0
        cases = summary["load_cases"]
        self.assertEqual((cases["limits_MPa"], cases["displacement_limit_mm"]), (limits, travel_limit))
        self.assertEqual(list(cases["cases"]), [case["name"] for case in loads["cases"]])
        records = {record["name"]: record for record in runs["runs"]}
        rule = plan["criteria"]["convergence"]["station_stress_change_below"]
        verdicts = {}
        for variant, v in plan["variants"].items():
            coarse, fine = (table["runs"][f"{variant}__{level}"]["cases"] for level in ("coarse", "fine"))
            record = records[f"{variant}__fine"]
            for bound in BOUNDS:
                above = undecided = False
                close, worst = [], None
                for case in loads["cases"]:
                    name, tier = case["name"], case["tier"]
                    cell = cases["cases"][name][bound][variant]
                    with self.subTest(candidate=variant, case=name, bound=bound):
                        self.assertEqual((cases["cases"][name]["tier"], cases["cases"][name]["limit_MPa"]), (tier, limits.get(tier)))
                        # The largest station value of the case that met the frozen rule, from the readings.
                        good, every = case_values(coarse, fine, name, bound, rule)
                        top = max(good, key=good.get) if good else None
                        self.assertEqual((cell["von_mises_MPa"], cell["station"]), (good[top], top) if good else (None, None))
                        self.assertEqual(sorted(set(every) - set(good)), cell["stations_not_converged"])
                        larger = not good or max(every.values()) > good[top]
                        self.assertEqual("larger_value_not_compared" in cell, larger)
                        # The travel of the bracket, from the travel under the unit loads of the fine run.
                        value = {c: case.get(COMPONENT[c], {}).get(bound, 0.0) for c in UNIT}
                        travel = bracket_travel(case, bound, record)
                        self.assertEqual(cell["bracket_travel_mm"], rounded(travel, KEPT))
                        travel_ok = all(summary["convergence"][variant]["travel"][c]["converged"] for c in UNIT if value[c])
                        if tier in limits:
                            # A case with no converged station value is not compared, and leaves its candidate undecided.
                            # A value exactly on its limit would count as below it.
                            expected = "not compared" if not good else "below" if good[top] <= limits[tier] else "above"
                            self.assertEqual(cell["verdict"], expected)
                            above |= expected == "above"
                            undecided |= not good or (larger and max(every.values()) > limits[tier])
                            if good and abs(good[top] / limits[tier] - 1) < rule:
                                close.append((name, "stress"))
                            if good:
                                on_a_limit += good[top] == limits[tier]
                                if worst is None or good[top] / limits[tier] > worst[0]:
                                    worst = (good[top] / limits[tier], name, top, good[top], limits[tier])
                        else:
                            self.assertIsNone(cell["verdict"])
                        if tier == "service":
                            on_a_limit += travel == travel_limit
                            expected = "not compared" if not travel_ok else "below" if travel <= travel_limit else "above"
                            self.assertEqual(cell["travel_verdict"], expected)
                            above |= expected == "above"
                            undecided |= expected == "not compared"
                            if travel_ok and abs(travel / travel_limit - 1) < rule:
                                close.append((name, "travel"))
                        else:
                            self.assertIsNone(cell["travel_verdict"])
                got = summary["candidates"][variant][bound]
                verdicts[variant, bound] = "does not meet" if above else "undecided" if undecided else "meets"
                self.assertEqual(got["verdict"], verdicts[variant, bound], (variant, bound))
                self.assertEqual(sorted((item["case"], item["what"]) for item in got["close"]), sorted(close), (variant, bound))
                self.assertEqual(bool(got["above"]), above)
                # The stress nearest to its limit, or furthest above it: the ratio is rounded once, from the two values.
                nearest = got["largest_stress_over_its_limit"]
                self.assertEqual((nearest["over_its_limit"], nearest["case"], nearest["station"], nearest["von_mises_MPa"],
                                  nearest["limit_MPa"]), (rounded(worst[0], KEPT), *worst[1:]), (variant, bound))
        # No compared value lies on its limit, as the README says where it settles how such a value would count.
        self.assertEqual(on_a_limit, 0)
        readme = " ".join((STUDY / "README.md").read_text(encoding="utf-8").split())
        self.assertIn('A value exactly on its limit counts as below it: the reader of the bend-radius study compares with '
                      '"at most". No compared value lies on a limit.', readme)
        # The lightest candidate that meets the screening, per load level, and the others named beside it.
        masses = {variant: summary["candidates"][variant]["mass_kg"] for variant in plan["variants"]}
        for bound in BOUNDS:
            best = summary["lightest"][bound]
            meets = [variant for variant in plan["variants"] if verdicts[variant, bound] == "meets"]
            self.assertEqual(sorted(best["meets"]), sorted(meets))
            self.assertEqual(best["undecided"], [variant for variant in plan["variants"] if verdicts[variant, bound] == "undecided"])
            self.assertEqual(best["does_not_meet"], [variant for variant in plan["variants"] if verdicts[variant, bound] == "does not meet"])
            if meets:
                self.assertEqual(masses[best["lightest"]], min(masses[variant] for variant in meets))
                self.assertEqual(best["mass_kg"], masses[best["lightest"]])
            else:
                self.assertIsNone(best["lightest"])
            self.assertEqual(best["meets_with_a_close_comparison"],
                             [variant for variant in best["meets"] if summary["candidates"][variant][bound]["close"]])

    def test_field_under_the_load_cases_is_set_beside_the_screened_station_value(self):
        # An addition made after the results were read: it must follow from the readings, and feed no verdict.
        plan, runs, table, summary = read("plan.json"), read("results/runs.json"), readings(), read("results/summary.json")
        beside = read("results/field-beside-washers.json")
        loads = json.loads((BASE / "loads-v2.json").read_text(encoding="utf-8"))
        records = {record["name"]: record for record in runs["runs"]}
        rule = plan["criteria"]["convergence"]["station_stress_change_below"]
        screened, block = summary["load_cases"], summary["field_under_load_cases"]["cases"]
        self.assertEqual(list(block), [case["name"] for case in loads["cases"]])
        cells = above = exact = bounded = 0
        ratios = []
        for case in loads["cases"]:
            name, row = case["name"], block[case["name"]]
            self.assertEqual((row["tier"], row["limit_MPa"]), (case["tier"], screened["limits_MPa"].get(case["tier"])))
            for bound in BOUNDS:
                self.assertEqual(list(row[bound]), list(plan["variants"]))
                for variant, v in plan["variants"].items():
                    coarse, fine = (table["runs"][f"{variant}__{level}"] for level in ("coarse", "fine"))
                    peaks = [combination["field_peak"] for combination in fine["cases"][name][bound]]
                    k = max(range(len(peaks)), key=lambda i: peaks[i]["von_mises_MPa"])
                    before, after = coarse["cases"][name][bound][k]["field_peak"], peaks[k]
                    cell, p = row[bound][variant], fine["parameters"]
                    with self.subTest(candidate=variant, case=name, bound=bound):
                        # The combination of signs that is largest at the fine level, and the same one at the coarse level.
                        self.assertEqual((cell["coarse_MPa"], cell["fine_MPa"]), (before["von_mises_MPa"], after["von_mises_MPa"]))
                        moved = change(before["von_mises_MPa"], after["von_mises_MPa"])
                        self.assertEqual((cell["change"], cell["converged"]), (rounded(moved, 3), moved < rule))
                        self.assertEqual((cell["region"], cell["at_flat_mm"], cell["at_poor_element"]),
                                         (after["region"], after["at_flat_mm"],
                                          bool(after.get("at_poor_element") or before.get("at_poor_element"))))
                        # Tied to the unit loads as the station values are, at both levels: a case with one component
                        # is its unit load scaled, at the same node; the others lie between two bounds.
                        for level, run, peak in (("coarse", coarse, before), ("fine", fine, after)):
                            unit_load = {c: records[f"{variant}__{level}"]["cases"][c]["load"]["value"] for c in UNIT}
                            factor = {c: abs(case[key][bound] / unit_load[c]) for c, key in COMPONENT.items()
                                      if case.get(key, {}).get(bound)}
                            unit = {c: run["unit"][c]["field_peak"] for c in factor}
                            if len(factor) == 1:
                                (c, f), = factor.items()
                                self.assertEqual(peak["node"], unit[c]["node"])
                                self.assertAlmostEqual(peak["von_mises_MPa"] / (f * unit[c]["von_mises_MPa"]), 1.0, delta=2e-5)
                                exact += 1
                            else:
                                parts = {c: f * unit[c]["von_mises_MPa"] for c, f in factor.items()}
                                upper = sum(parts.values())
                                self.assertLessEqual(peak["von_mises_MPa"], upper * (1 + 2e-5))
                                self.assertGreaterEqual(peak["von_mises_MPa"],
                                                        max(2 * part - upper for part in parts.values()) * (1 - 2e-5))
                                bounded += 1
                        # Where it sits, against the bolts and against the zone left out around a washer: as the look
                        # beside the washers gives it, from the position before it was rounded.
                        looked = beside["runs"][f"{variant}__fine"]["cases"][name][bound]
                        x, y, z = after["at_flat_mm"]
                        bolts = [(p["group_side"] + sx * span / 2, p["group_up"] + sy * p["bolt_rows"] / 2)
                                 for sy, span in ((1, p["bolt_upper"]), (-1, p["bolt_lower"])) for sx in (-1, 1)]
                        near = min(math.hypot(x - cx, y - cy) for cx, cy in bolts)
                        self.assertEqual(p["t"], v["t"])
                        gap = math.hypot(max(near - (p["washer"] / 2 + 2 * v["t"]), 0.0), max(-z - v["t"], 0.0))
                        self.assertEqual(
                            (cell["from_the_nearest_bolt_centre_mm"], cell["from_the_zone_left_out_around_a_washer_mm"],
                             cell["inside_the_radius_of_that_zone"], cell["nodes_of_that_zone_within_reach"],
                             cell["larger_stress_in_that_zone_within_reach"], cell["nodes_of_that_zone_in_the_same_bend"],
                             cell["larger_stress_in_that_zone_in_the_same_bend"]),
                            (looked["from_the_nearest_bolt_centre_mm"], looked["from_the_zone_mm"],
                             looked["inside_the_radius_of_the_zone"], looked["nodes_of_the_zone_within_reach"],
                             looked["larger_stress_in_the_zone_within_reach"], looked["nodes_of_the_zone_in_the_same_bend"],
                             looked["larger_stress_in_the_zone_in_the_same_bend"]))
                        self.assertAlmostEqual(cell["from_the_nearest_bolt_centre_mm"], near, delta=NEAR)
                        self.assertAlmostEqual(cell["from_the_zone_left_out_around_a_washer_mm"], gap, delta=NEAR)
                        # Beside the value the screening compares: the stations are part of the field.
                        station = screened["cases"][name][bound][variant]["von_mises_MPa"]
                        self.assertEqual(cell["largest_converged_station_value_MPa"], station)
                        self.assertEqual(cell["over_that_station_value"],
                                         rounded(after["von_mises_MPa"] / station, KEPT) if station else None)
                        if station:
                            self.assertGreaterEqual(after["von_mises_MPa"], station)
                            if moved < rule:
                                ratios.append(cell["over_that_station_value"])
                        # The limit of the tier is shown beside it. A value that is not converged is compared with nothing.
                        if row["limit_MPa"] is None:
                            self.assertNotIn("above_the_limit_of_its_tier", cell)
                        else:
                            self.assertIs(cell["above_the_limit_of_its_tier"],
                                          moved < rule and after["von_mises_MPa"] > row["limit_MPa"])
                            above += cell["above_the_limit_of_its_tier"]
                        cells += 1
        self.assertEqual(cells, len(loads["cases"]) * len(BOUNDS) * len(plan["variants"]))
        self.assertEqual(exact + bounded, 2 * cells)
        self.assertGreater(min(exact, bounded), 100)
        self.assertGreater(above, 0)
        # No verdict reads this table: test_verdicts_follow_the_plan rebuilds every verdict from the station values and
        # the travel of the bracket alone. The page says so where it shows the table, and the README lists the addition.
        page = (STUDY / "RESULTS.md").read_text(encoding="utf-8")
        section = page.split("### Under the load cases", 1)[1].split("\n## ", 1)[0]
        self.assertIn("No verdict uses them.", section)
        self.assertIn("added after the results had been read", section)
        # The line of the list the page starts with carries the range of those ratios and names the candidates that
        # meet the screening while such a value lies above the limit of its tier.
        self.assertIn(f"- Under the load cases the largest stress in the field is {min(ratios):.3g} to {max(ratios):.3g} "
                      "times the largest converged station value of its case", page)
        named = []
        for bound, text in (("nominal", "nominal"), ("max", "highest")):
            hit = [variant for variant in summary["lightest"][bound]["meets"]
                   if any(row[bound][variant].get("above_the_limit_of_its_tier") for row in block.values())]
            if hit:
                named.append(", ".join(f"{plan['variants'][variant]['t']:g}/{plan['variants'][variant]['edge_depth']:g}"
                                       for variant in hit) + f" at the {text} load")
        self.assertIn("Of the candidates that meet the screening, " + " and ".join(named) + " have such a value above"
                      if named else "No candidate that meets the screening has such a value above", page)
        readme = (STUDY / "README.md").read_text(encoding="utf-8")
        departures = " ".join(readme.split("## Departures and additions", 1)[1].split("## Not done", 1)[0].split())
        self.assertIn("the largest stress in the field under every load case", departures)
        self.assertIn("no verdict changed", departures)

    def test_look_beside_the_washers_is_tied_to_the_readings(self):
        # Read from the stress fields after the review of the study. Without the fields these tests tie it to the
        # readings and hold the pages to what it says; they cannot confirm its answers.
        plan, runs, table, summary = read("plan.json"), read("results/runs.json"), readings(), read("results/summary.json")
        beside, module = read("results/field-beside-washers.json"), summarise()
        loads = json.loads((BASE / "loads-v2.json").read_text(encoding="utf-8"))
        records = {record["name"]: record for record in runs["runs"]}
        reach = beside["reach_mm"]
        self.assertEqual((beside["level"], reach), ("fine", list(module.REACH)))
        self.assertEqual((len(reach), reach), (2, sorted(reach)))
        self.assertEqual(list(beside["runs"]), [f"{variant}__fine" for variant in plan["variants"]])
        self.assertTrue(beside["schema"].endswith("-field-beside-washers/3"))
        self.assertEqual(beside["rules"]["below_the_floor"], "negative for a node above the floor of the zone")
        self.assertIn("at every bolt that bend passes", beside["rules"]["same_bend"])
        keys = {"node", "signs", "von_mises_MPa", "region", "from_the_nearest_bolt_centre_mm", "inside_the_radius_of_the_zone",
                "below_the_floor_of_the_zone_mm", "from_the_zone_mm", "nodes_of_the_zone_within_reach",
                "larger_stress_in_the_zone_within_reach", "nodes_of_the_zone_in_the_same_bend",
                "larger_stress_in_the_zone_in_the_same_bend", "larger_stress_in_the_zone_in_the_same_bend_off_its_lines",
                "where_the_zone_carries_most_in_the_same_bend"}
        by_sheet = {}
        for variant, v in plan["variants"].items():
            name = f"{variant}__fine"
            looked, run = beside["runs"][name], table["runs"][name]
            p = run["parameters"]
            self.assertEqual((looked["result_file_sha256"], looked["flat_positions_sha256"], looked["nodes_left_out_under_washers"]),
                             (records[name]["kept"]["result_file_sha256"], records[name]["kept"]["flat_positions_sha256"],
                              run["nodes_left_out"]["under_washers"]), variant)
            self.assertEqual(list(looked["cases"]), [case["name"] for case in loads["cases"]])
            radius, bolts = p["washer"] / 2 + 2 * v["t"], bolt_centres(p)
            # The largest stress per unit load: the node and the value of the readings, and how far that node lies from
            # the nearest bolt centre. The summary takes that distance from here, not from the rounded position.
            self.assertEqual(list(looked["unit"]), list(UNIT))
            for c, cell in looked["unit"].items():
                peak = run["unit"][c]["field_peak"]
                with self.subTest(candidate=variant, unit_load=c):
                    self.assertEqual(set(cell), {"node", "von_mises_MPa", "region", "from_the_nearest_bolt_centre_mm"})
                    self.assertEqual((cell["node"], cell["von_mises_MPa"], cell["region"]),
                                     (peak["node"], peak["von_mises_MPa"], peak["region"]))
                    x, y, _ = peak["at_flat_mm"]
                    self.assertAlmostEqual(cell["from_the_nearest_bolt_centre_mm"],
                                           min(math.hypot(x - cx, y - cy) for cx, cy in bolts), delta=NEAR)
                    self.assertEqual(summary["field"][variant][c]["from_the_nearest_bolt_centre_mm"],
                                     cell["from_the_nearest_bolt_centre_mm"])
            values = bend = inside = same = lone = off = on_web = 0
            gaps, bare, larger, stray, apart, missed, rims = [], [0, 0], [0, 0], [0, 0], [0, 0], [0, 0], []
            for case, row in looked["cases"].items():
                self.assertEqual(list(row), list(BOUNDS))
                for bound, cell in row.items():
                    chosen = max(run["cases"][case][bound], key=lambda entry: entry["field_peak"]["von_mises_MPa"])
                    peak = chosen["field_peak"]
                    with self.subTest(candidate=variant, case=case, bound=bound):
                        # The entry carries the value of the readings and no other stress: none of the zone is written down.
                        self.assertEqual(set(cell), keys)
                        self.assertEqual((cell["node"], cell["von_mises_MPa"], cell["signs"], cell["region"]),
                                         (peak["node"], peak["von_mises_MPa"], chosen["signs"], peak["region"]))
                        x, y, z = peak["at_flat_mm"]
                        near = min(math.hypot(x - cx, y - cy) for cx, cy in bolts)
                        below = -z - v["t"]                 # negative for a node above the floor of the zone
                        self.assertAlmostEqual(cell["from_the_nearest_bolt_centre_mm"], near, delta=NEAR)
                        self.assertAlmostEqual(cell["below_the_floor_of_the_zone_mm"], below, delta=NEAR)
                        self.assertAlmostEqual(cell["from_the_zone_mm"], math.hypot(max(near - radius, 0.0), max(below, 0.0)),
                                               delta=NEAR)
                        if abs(near - radius) > NEAR:
                            self.assertEqual(cell["inside_the_radius_of_the_zone"], near < radius)
                        # The node is read, so it is not in the zone: outside its radius, or below its floor.
                        self.assertGreater(cell["from_the_zone_mm"], 0.0)
                        self.assertTrue(not cell["inside_the_radius_of_the_zone"] or cell["below_the_floor_of_the_zone_mm"] > 0)
                        # A wider reach holds the nodes of a narrower one, and no node of the zone is nearer than the zone.
                        nodes, more = cell["nodes_of_the_zone_within_reach"], cell["larger_stress_in_the_zone_within_reach"]
                        self.assertLessEqual(nodes[0], nodes[1])
                        self.assertTrue(more[1] or not more[0])
                        for k, within in enumerate(reach):
                            self.assertTrue(nodes[k] or not more[k])
                            if cell["from_the_zone_mm"] > within + NEAR:
                                self.assertEqual(nodes[k], 0)
                        # The look along the bend is asked of a value in a bend only, and a larger stress needs a node.
                        along, over = cell["nodes_of_the_zone_in_the_same_bend"], cell["larger_stress_in_the_zone_in_the_same_bend"]
                        if cell["region"] == "bend":
                            self.assertIsInstance(along, int)
                            self.assertIsInstance(over, bool)
                            self.assertTrue(along or not over)
                        else:
                            self.assertEqual((along, over), (None, None))
                        # The same look with the nodes on the two lines that bound a bend left out, and where the node of
                        # the zone that carries the most lies: a position, never a stress.
                        inner, most = (cell["larger_stress_in_the_zone_in_the_same_bend_off_its_lines"],
                                       cell["where_the_zone_carries_most_in_the_same_bend"])
                        if cell["region"] == "bend":
                            self.assertIsInstance(inner, bool)
                            self.assertTrue(over or not inner)          # fewer nodes cannot hold a larger stress more often
                            self.assertEqual(set(most), {"on_the_line_to", "from_the_rim_of_the_rigid_zone_mm"})
                            self.assertIn(most["on_the_line_to"], ("web", "edge", None))
                            if over and not inner:                      # every larger stress is on a line, so the largest is
                                self.assertIsNotNone(most["on_the_line_to"])
                            # That node is in the zone: no further from the rim held rigid than two sheet thicknesses.
                            self.assertLessEqual(most["from_the_rim_of_the_rigid_zone_mm"], 2 * v["t"] + NEAR)
                            self.assertGreaterEqual(most["from_the_rim_of_the_rigid_zone_mm"], -p["washer"] / 2)
                        else:
                            self.assertEqual((inner, most), (None, None))
                    values += 1
                    if cell["region"] == "bend":
                        bend += 1
                        inside += cell["inside_the_radius_of_the_zone"]
                        gaps.append(cell["from_the_zone_mm"])
                        same += cell["larger_stress_in_the_zone_in_the_same_bend"]
                        lone += not cell["nodes_of_the_zone_in_the_same_bend"]
                        off += cell["larger_stress_in_the_zone_in_the_same_bend_off_its_lines"]
                        if cell["larger_stress_in_the_zone_in_the_same_bend"]:
                            on_web += cell["where_the_zone_carries_most_in_the_same_bend"]["on_the_line_to"] == "web"
                            rims.append(cell["where_the_zone_carries_most_in_the_same_bend"]["from_the_rim_of_the_rigid_zone_mm"])
                    for k in range(len(reach)):
                        if cell["region"] == "bend":
                            bare[k] += not cell["nodes_of_the_zone_within_reach"][k]
                            larger[k] += cell["larger_stress_in_the_zone_within_reach"][k]
                            missed[k] += (cell["larger_stress_in_the_zone_in_the_same_bend"]
                                          and not cell["larger_stress_in_the_zone_within_reach"][k])
                        else:
                            stray[k] += cell["larger_stress_in_the_zone_within_reach"][k]
                            apart[k] += bool(cell["nodes_of_the_zone_within_reach"][k])
            self.assertEqual(summary["field_under_load_cases"]["against_the_zone_left_out_around_a_washer"][variant],
                             {"values": values, "in_a_bend": bend, "of_them_inside_the_radius_of_the_zone": inside,
                              "from_the_zone_mm": [min(gaps), max(gaps)] if gaps else None,
                              "of_them_with_no_node_of_the_zone_within_reach": bare,
                              "of_them_with_a_larger_stress_in_the_zone_within_reach": larger,
                              "elsewhere_with_a_larger_stress_in_the_zone_within_reach": stray,
                              "elsewhere_with_nodes_of_the_zone_within_reach": apart,
                              "of_them_with_no_node_of_the_zone_in_the_same_bend": lone,
                              "of_them_with_a_larger_stress_in_the_zone_in_the_same_bend": same,
                              "of_them_with_one_in_the_same_bend_and_none_within_reach": missed,
                              "of_them_with_a_larger_stress_in_the_zone_in_the_same_bend_off_its_lines": off,
                              "where_the_zone_carries_most_where_it_carries_more":
                                  {"values": same, "on_the_line_to_the_web": on_web,
                                   "from_the_rim_of_the_rigid_zone_mm": [min(rims), max(rims)]} if same else None}, variant)
            total = by_sheet.setdefault(v["t"], {"bend": 0, "same": 0, "lone": 0, "bare": [0, 0], "larger": [0, 0],
                                                 "stray": [0, 0], "apart": [0, 0], "missed": [0, 0], "off": 0, "on_web": 0,
                                                 "rims": []})
            total["bend"] += bend
            total["same"] += same
            total["lone"] += lone
            total["off"] += off
            total["on_web"] += on_web
            total["rims"] += rims
            for k in range(len(reach)):
                for key, count in (("bare", bare), ("larger", larger), ("stray", stray), ("apart", apart), ("missed", missed)):
                    total[key][k] += count[k]
        # Every value in a bend has nodes of the zone within the wider reach and in its own bend, so that "none carries a
        # larger stress" says something there. What the README says per sheet thickness is held to the look along the bend.
        self.assertEqual([total["bare"][-1] for total in by_sheet.values()], [0, 0, 0])
        self.assertEqual([total["lone"] for total in by_sheet.values()], [0, 0, 0])
        self.assertEqual(list(by_sheet), [3.0, 4.0, 5.0])
        self.assertEqual((by_sheet[3.0]["larger"], by_sheet[3.0]["same"]), ([0, 0], 0))
        for t in (4.0, 5.0):
            self.assertGreater(by_sheet[t]["same"], by_sheet[t]["bend"] / 2)
            self.assertGreaterEqual(by_sheet[t]["same"], by_sheet[t]["larger"][-1])
        against = summary["field_under_load_cases"]["against_the_zone_left_out_around_a_washer"]
        example = against["t4_d50"]
        self.assertEqual(example["of_them_with_a_larger_stress_in_the_zone_within_reach"], [0, 0])
        # Found by the reviewers of the look along the bend: its answers per candidate were held by the file alone, and
        # the look stopped at the nearest bolt, which missed two values of 4/40. The counts are pinned here, with and
        # without the nodes on the two lines that bound a bend: a change means that the fields were read again.
        self.assertEqual({variant: (entry["of_them_with_a_larger_stress_in_the_zone_in_the_same_bend"],
                                    entry["of_them_with_a_larger_stress_in_the_zone_in_the_same_bend_off_its_lines"])
                          for variant, entry in against.items()},
                         {"t3_d40": (0, 0), "t3_d50": (0, 0), "t3_d60": (0, 0), "t4_d40": (20, 18), "t4_d50": (18, 18),
                          "t4_d60": (18, 18), "t5_d40": (18, 18), "t5_d50": (21, 19), "t5_d60": (22, 20)})
        readme = " ".join((STUDY / "README.md").read_text(encoding="utf-8").split())
        self.assertIn("with the nodes on the two lines that bound a bend left out the counts are "
                      f"{by_sheet[4.0]['off']} of {by_sheet[4.0]['bend']} and {by_sheet[5.0]['off']} of {by_sheet[5.0]['bend']}",
                      readme)
        self.assertIn("In 3 mm sheet no node of the zone in the same bend carries a larger stress: the value is a largest "
                      "value of that bend", readme)
        self.assertIn("In 4 and 5 mm sheet a node of the zone in the same bend carries a larger stress in most of the values, "
                      f"{by_sheet[4.0]['same']} of {by_sheet[4.0]['bend']} and {by_sheet[5.0]['same']} of {by_sheet[5.0]['bend']}",
                      readme)
        self.assertIn(f"in 4/50 no node of the zone within {reach[-1]:g} mm carries a larger stress, and one further along the "
                      f"same bend does in {example['of_them_with_a_larger_stress_in_the_zone_in_the_same_bend']} of "
                      f"{example['in_a_bend']} values", readme)
        departures = readme.split("## Departures and additions", 1)[1].split("## Not done", 1)[0]
        self.assertIn("That holds for most of the values in 4 and 5 mm sheet and for none in 3 mm sheet.", departures)
        self.assertIn("No stress inside the zone is written down, and no verdict uses them.", departures)
        self.assertIn(f"in 4/50 no node within {reach[-1]:g} mm carries more, and one further along the same bend does in "
                      f"{example['of_them_with_a_larger_stress_in_the_zone_in_the_same_bend']} of {example['in_a_bend']} values",
                      departures)
        # The page: the line of the list it starts with, the look along the bend first, and the part that holds the table.
        page = (STUDY / "RESULTS.md").read_text(encoding="utf-8")
        counts = [f"{total['same']} of {total['bend']}" + (" such values" if k == 0 else "") + f" in {t:g} mm sheet"
                  for k, (t, total) in enumerate(by_sheet.items())]
        self.assertIn("A node of that zone in the same bend carries a larger stress in "
                      + ", ".join(counts[:-1]) + " and " + counts[-1] + " ("
                      + "; ".join(f"within {reach[k]:g} mm of the value: "
                                  + ", ".join(str(total["larger"][k]) for total in by_sheet.values()) for k in (1, 0))
                      + "). Where none does, the value is a largest value of that bend. Where one does, the bend carries more "
                        "inside the zone than the value says, most of all next to the rim that the model holds rigid around the "
                        "bolt, and the value stands where the reading stops. Without the nodes on the two lines that bound a "
                        "bend: " + ", ".join(str(total["off"]) for total in by_sheet.values()) + ".", page)
        self.assertNotIn("a largest value of the bend itself", page)
        # Where the bend carries more, what it carries most lies where it leaves the web, just outside the rim held rigid.
        yes, rims = sum(total["same"] for total in by_sheet.values()), [r for total in by_sheet.values() for r in total["rims"]]
        self.assertEqual(sum(total["on_web"] for total in by_sheet.values()), yes)
        self.assertGreater(min(rims), 0.0)
        # The tests cannot open the stress fields, and a distance changed by half a millimetre in the committed look, with
        # the summary and the page written again from it, passed them: the range is held to what the kept fields gave.
        self.assertEqual((min(rims), max(rims)), (0.19, 0.69))
        self.assertIn(f"lies on the line where the bend leaves the web in {yes} of {yes} values, {min(rims):g} to {max(rims):g} mm "
                      "from the rim of the zone that the model holds rigid around the bolt, outside it.", page)
        # Found by the same reviewers: a name used twice in the page script had put the nine candidates behind this line.
        line = next(text for text in page.split("\n") if text.startswith("- ") and "station values per unit load changed" in text)
        self.assertRegex(line, r"^- (\d+) of \1 station values per unit load changed by less than 5 % from the coarse to the "
                               r"fine level\.$")
        self.assertIn(line, (STUDY / "README.md").read_text(encoding="utf-8").split("\n"))
        section = page.split("#### Against the zone left out around a washer", 1)[1].split("\n## ", 1)[0]
        self.assertIn("No stress inside the zone is written down, and no verdict uses the answer.", section)
        self.assertIn(f"every one has nodes of the zone within {reach[-1]:g} mm", section)
        self.assertIn("every one has nodes of the zone in the same bend.", section)
        narrow = sum(total["bare"][0] for total in by_sheet.values())
        self.assertIn(f"{narrow} have no node of the zone within {reach[0]:g} mm" if narrow > 1 else
                      f"every one has nodes of the zone within {reach[0]:g} mm", section)
        self.assertIn(f"- In {sum(total['missed'][-1] for total in by_sheet.values())} of the values in a bend no node of the "
                      f"zone within {reach[-1]:g} mm carries a larger stress, and one further along the same bend does", section)
        rows = {line.split("|")[1].strip(): [cell.strip() for cell in line.strip("|").split("|")]
                for line in section.split("\n") if line.startswith("| ") and "/" in line.split("|")[1]}
        for variant, v in plan["variants"].items():
            row = rows[f"{v['t']:g}/{v['edge_depth']:g}"]
            self.assertEqual(row[-4:], [str(count) for count in against[variant]["of_them_with_a_larger_stress_in_the_zone_within_reach"]]
                             + [str(against[variant]["of_them_with_a_larger_stress_in_the_zone_in_the_same_bend"]),
                                str(against[variant]["of_them_with_a_larger_stress_in_the_zone_in_the_same_bend_off_its_lines"])],
                             variant)
        self.assertEqual([sum(total["stray"][k] for total in by_sheet.values()) for k in range(len(reach))], [0, 0])
        self.assertEqual([sum(total["apart"][k] for total in by_sheet.values()) for k in range(len(reach))], [0, 0])
        self.assertIn(f"Of the values that do not sit in a bend, none has a node of the zone within {reach[-1]:g} mm", section)

    def test_numbers_on_the_page_are_rounded_once(self):
        # Found by the review: the summary kept three or four figures of what it derives and the page printed fewer, so
        # that a printed number could be one off in its last figure. The page must print what the value itself rounds to.
        plan, summary, table = read("plan.json"), read("results/summary.json"), readings()
        runs = {record["name"]: record for record in read("results/runs.json")["runs"]}
        loads = json.loads((BASE / "loads-v2.json").read_text(encoding="utf-8"))
        module = summarise()
        self.assertEqual(module.KEPT, KEPT)
        page = (STUDY / "RESULTS.md").read_text(encoding="utf-8")

        def rows_after(text: str) -> list:
            """The cells of the rows of the first table after a text of the page."""
            lines = page.split(text, 1)[1].split("\n")
            start = next(k for k, line in enumerate(lines) if line.startswith("|---"))
            end = next(k for k in range(start, len(lines)) if not lines[k].startswith("|"))
            return [[cell.strip() for cell in line.strip("|").split("|")] for line in lines[start + 1:end]]

        tags = [f"{v['t']:g}/{v['edge_depth']:g}" for v in plan["variants"].values()]
        # The mass of the sheet, and the stress nearest to its limit at the two load levels.
        rows = {row[0]: row for row in rows_after("## Which candidates meet the screening")}
        self.assertEqual(list(rows), tags)
        for tag, variant in zip(tags, plan["variants"]):
            mass = runs[f"{variant}__fine"]["volume_drawn_mm3"] * plan["model"]["material"]["density_kg_m3"] * 1e-9
            self.assertEqual(rows[tag][4], f"{mass:.3g}", variant)
            for bound, column in zip(BOUNDS, (6, 8)):
                nearest = summary["candidates"][variant][bound]["largest_stress_over_its_limit"]
                self.assertTrue(rows[tag][column].startswith(f"{nearest['von_mises_MPa'] / nearest['limit_MPa']:.3g}: "),
                                (variant, bound, rows[tag][column]))
        # The travel of the bracket under the load cases, from its travel under the unit loads as the runs recorded it.
        rows = rows_after("Travel of the bracket in mm at the nominal / the highest load")
        self.assertEqual(len(rows), len(loads["cases"]))
        for row, case in zip(rows, loads["cases"]):
            self.assertEqual(len(row), 2 + len(tags))
            for variant, text in zip(plan["variants"], row[2:]):
                shown = [f"{bracket_travel(case, bound, runs[f'{variant}__fine']):.3g}" for bound in BOUNDS]
                self.assertEqual(text.replace("*", ""), " / ".join(shown), (case["name"], variant))
        # The station values per unit load and their ratio to the reference candidate, from the readings.
        reference = summary["thickness_and_depth"]["reference"]
        cells = 0
        for c in UNIT:
            rows = {row[0]: row for row in rows_after(f"### {module.B.UNIT_TEXT[c]}\n")}
            fine = {variant: table["runs"][f"{variant}__fine"]["unit"][c]["stations"] for variant in plan["variants"]}
            for station in fine[reference]:
                row = rows[station.replace("_", " ")]
                self.assertEqual(len(row), 1 + len(tags))
                for variant, text in zip(plan["variants"], row[1:]):
                    value, base = (fine[name][station]["value"]["von_mises_MPa"] for name in (variant, reference))
                    self.assertEqual(text, f"{value:.3g} ({value / base:.3g})", (c, station, variant))
                    cells += 1
        self.assertEqual(cells, len(UNIT) * 8 * len(tags))
        # How far the largest stress per unit load lies from the nearest bolt centre: printed with the figures the look
        # beside the washers stored, which took the distance from the position before it was rounded.
        beside = read("results/field-beside-washers.json")
        rows = rows_after("## Largest stress in the field")
        self.assertEqual(len(rows), len(tags) * len(UNIT))
        for row, (variant, c) in zip(rows, itertools.product(plan["variants"], UNIT)):
            self.assertEqual(row[5], f"{beside['runs'][f'{variant}__fine']['unit'][c]['from_the_nearest_bolt_centre_mm']:g}",
                             (variant, c))
        # What is left: the readings hold six figures of a stress, and a stress whose six figures sit half-way between
        # two numbers of three figures may be one off as printed. The page names every such stress of its tables.
        stresses = [cell["fine_MPa"] for c in UNIT for row in summary["thickness_and_depth"]["cases"][c].values()
                    for cell in row.values()]
        stresses += [cell["von_mises_MPa"] for row in summary["load_cases"]["cases"].values() for bound in BOUNDS
                     for cell in row[bound].values() if cell["von_mises_MPa"]]
        stresses += [entry[c]["fine_MPa"] for entry in summary["field"].values() for c in UNIT]
        stresses += [cell["fine_MPa"] for row in summary["field_under_load_cases"]["cases"].values() for bound in BOUNDS
                     for cell in row[bound].values()]
        ties = sum(half_way(value) for value in stresses)
        self.assertGreater(len(stresses), 700)
        self.assertLess(ties, len(stresses) / 100)
        line = next(text for text in page.split("## What ran", 1)[1].split("\n## ", 1)[0].split("\n")
                    if text.startswith("- Numbers are rounded once."))
        self.assertEqual(line.count("printed as"), ties)
        self.assertIn(f"{ties} of the stresses in the tables below" if ties else "None of the stresses in the tables below", line)
        readme = " ".join((STUDY / "README.md").read_text(encoding="utf-8").split())
        self.assertIn("Numbers are rounded once.", readme)
        self.assertIn("may still be one off in its last figure", readme)
        self.assertIn("Numbers rounded twice.", readme.split("## Departures and additions", 1)[1].split("## Not done", 1)[0])

    def test_flat_seat_beside_the_bolts_follows_from_the_parameters(self):
        # Found after the runs: the room between a bolt and the nearest bend, against the zone the model holds rigid.
        plan, table, summary = read("plan.json"), readings(), read("results/summary.json")
        seat = summary["flat_seat"]
        self.assertEqual(list(seat), [f"t{t:g}" for t in sorted({v["t"] for v in plan["variants"].values()})])
        for variant, v in plan["variants"].items():
            p = table["runs"][f"{variant}__fine"]["parameters"]
            entry = seat[f"t{v['t']:g}"]
            bolts = [(p["group_side"] + sx * span / 2, p["group_up"] + sy * p["bolt_rows"] / 2)
                     for sy, span in ((1, p["bolt_upper"]), (-1, p["bolt_lower"])) for sx in (-1, 1)]
            with self.subTest(candidate=variant):
                # Every bolt sits beside the straight part of the pad, where the outline runs along the bar.
                self.assertTrue(all(abs(cx) <= p["pad_half_length"] - p["pad_blend"] for cx, _ in bolts))
                outline = min(min(p["group_up"] + p["pad_height"] / 2 - cy, cy - p["group_up"] + p["pad_height"] / 2)
                              for _, cy in bolts)
                bend = outline - (v["t"] / 2 + v["inside_radius"])
                self.assertEqual((entry["t_mm"], entry["inside_radius_mm"]), (v["t"], v["inside_radius"]))
                self.assertAlmostEqual(entry["from_a_bolt_centre_to_the_outline_mm"], outline, places=9)
                self.assertAlmostEqual(entry["flat_web_from_a_bolt_centre_to_the_nearest_bend_mm"], bend, places=9)
                self.assertEqual(entry["held_rigid_within_mm"], p["washer"] / 2)
                self.assertAlmostEqual(entry["rigid_zone_reaches_into_a_bend_by_mm"], max(0.0, p["washer"] / 2 - bend), places=9)
                # The zone left out around a washer is wider than the one held rigid: half a washer and two thicknesses.
                zone = p["washer"] / 2 + 2 * v["t"]
                self.assertEqual(entry["left_out_within_mm"], zone)
                self.assertAlmostEqual(entry["left_out_zone_reaches_past_the_start_of_a_bend_by_mm"], max(0.0, zone - bend), places=9)
                self.assertAlmostEqual(entry["left_out_zone_reaches_past_the_outline_by_mm"], max(0.0, zone - outline), places=9)
        # The zone held rigid is the one the run script ties to the bracket: half a washer around a bolt centre.
        self.assertIn('<= p["washer"] / 2 + 1e-9', (BEND / "bend_model.py").read_text(encoding="utf-8"))
        # The page and the list name every thickness whose bends begin inside that zone; the README words it for 5 mm.
        page = (STUDY / "RESULTS.md").read_text(encoding="utf-8")
        tight = [entry for entry in seat.values() if entry["rigid_zone_reaches_into_a_bend_by_mm"] > 0]
        self.assertEqual([entry["t_mm"] for entry in tight], [5.0])
        for entry in tight:
            sentence = (f"In {entry['t_mm']:g} mm sheet that is less than the {entry['held_rigid_within_mm']:g} mm the model "
                        f"holds rigid around a bolt: the rigid zone reaches up to "
                        f"{entry['rigid_zone_reaches_into_a_bend_by_mm']:g} mm into the bends")
            self.assertEqual(page.count(sentence), 2)           # in the list the page starts with, and beside the field
        # The zone left out reaches over the start of the bends in every sheet thickness, and the page says by how much.
        over = [entry for entry in seat.values() if entry["left_out_zone_reaches_past_the_start_of_a_bend_by_mm"] > 0]
        self.assertEqual(len(over), len(seat))
        self.assertIn("The zone left out around a washer is wider than that flat web: it reaches "
                      + ", ".join(f"{entry['left_out_zone_reaches_past_the_start_of_a_bend_by_mm']:g} mm" for entry in over)
                      + " past the start of the nearest bend", page)
        self.assertIn("the zone left out around a washer reaches over the bends beside the bolts in every sheet thickness",
                      " ".join((STUDY / "README.md").read_text(encoding="utf-8").split()))
        readme = (STUDY / "README.md").read_text(encoding="utf-8")
        self.assertIn("In 5 mm sheet the washers have no flat seat",
                      readme.split("How to read that list:", 1)[1].split("## Departures and additions", 1)[0])
        departures = " ".join(readme.split("## Departures and additions", 1)[1].split("## Not done", 1)[0].split())
        self.assertIn("A flaw of the plan, found after the runs.", departures)
        self.assertIn("the three candidates were not run again", departures)

    def test_thickness_and_depth_are_set_against_the_reference(self):
        plan, table, summary = read("plan.json"), readings(), read("results/summary.json")
        runs = {record["name"]: record for record in read("results/runs.json")["runs"]}
        scale = summary["thickness_and_depth"]
        reference = scale["reference"]
        self.assertEqual(reference, summarise().REFERENCE)
        rule = plan["criteria"]["convergence"]["station_stress_change_below"]
        ratios = 0
        for c in UNIT:
            for variant in plan["variants"]:
                travel = runs[f"{variant}__fine"]["cases"][c]["compliance"] / runs[f"{reference}__fine"]["cases"][c]["compliance"]
                self.assertEqual((scale["travel"][c][variant]["per_unit_load"], scale["travel"][c][variant]["ratio"]),
                                 (runs[f"{variant}__fine"]["cases"][c]["compliance"], rounded(travel, KEPT)), (c, variant))
                for station, row in scale["cases"][c].items():
                    values = {}
                    for name in (variant, reference):
                        a, b = (table["runs"][f"{name}__{level}"]["unit"][c]["stations"][station]["value"] for level in ("coarse", "fine"))
                        values[name] = (b["von_mises_MPa"], change(a["von_mises_MPa"], b["von_mises_MPa"]) < rule, b["region"])
                    cell = row[variant]
                    with self.subTest(unit_load=c, station=station, candidate=variant):
                        self.assertEqual((cell["fine_MPa"], cell["converged"], cell["region"]), values[variant])
                        self.assertEqual(cell["compared"], values[variant][1] and values[reference][1])
                        if cell["compared"]:
                            self.assertEqual(cell["ratio"], rounded(values[variant][0] / values[reference][0], KEPT))
                            ratios += 1
        self.assertGreater(ratios, 200)

    def test_reference_candidate_is_set_against_the_bend_radius_study(self):
        plan, table, summary = read("plan.json"), readings(), read("results/summary.json")
        module = summarise()
        repeat = summary["bend_radius_study"]
        self.assertEqual((repeat["candidate"], repeat["run_of_the_bend_radius_study"]), (module.REFERENCE, module.SAME_AS))
        self.assertEqual(repeat["files_sha256"], {"runs.json": sha256(BEND / "results/runs.json"),
                                                  "readings.json": sha256(BEND / "results/readings.json")})
        # The candidate has the settings of that run: same outline, sheet, edge depth and inside radius.
        bend_plan = json.loads((BEND / "plan.json").read_text(encoding="utf-8"))
        theirs, ours = bend_plan["variants"][module.SAME_AS], plan["variants"][module.REFERENCE]
        self.assertEqual((theirs["pad_blend"], theirs["inside_radius"]), (ours["pad_blend"], ours["inside_radius"]))
        self.assertEqual((ours["t"], ours["edge_depth"]), (3.0, 40.0))
        bend_runs = {record["name"]: record for record in json.loads((BEND / "results/runs.json").read_text(encoding="utf-8"))["runs"]}
        bend_readings = json.loads((BEND / "results/readings.json").read_text(encoding="utf-8"))["runs"]
        mine = {record["name"]: record for record in read("results/runs.json")["runs"]}
        for level in plan["mesh"]["levels"]:
            entry = repeat["levels"][level]
            a, b = mine[f"{module.REFERENCE}__{level}"], bend_runs[f"{module.SAME_AS}__{level}"]
            with self.subTest(level=level):
                self.assertIs(entry["compared"], True)
                self.assertEqual((a["size"], a["bend_size"]), (b["size"], b["bend_size"]))
                self.assertEqual(entry["same_deck"], a["solve"]["deck_sha256"] == b["solve"]["deck_sha256"])
                self.assertEqual(entry["nodes"], [a["nodes"], b["nodes"]])
                gaps = [abs(table["runs"][a["name"]]["unit"][c]["stations"][s]["value"]["von_mises_MPa"]
                            / bend_readings[b["name"]]["unit"][c]["stations"][s]["value"]["von_mises_MPa"] - 1)
                        for c in UNIT for s in table["runs"][a["name"]]["unit"][c]["stations"]]
                self.assertEqual(entry["largest_difference_of_a_station_value"], rounded(max(gaps), KEPT))
                travel = [abs(a["cases"][c]["compliance"] / b["cases"][c]["compliance"] - 1) for c in UNIT]
                self.assertEqual(entry["largest_difference_of_the_travel"], rounded(max(travel), KEPT))
                # The same deck gives the same run: the travel of the bracket, the volumes and the mesh, to the last figure.
                if entry["same_deck"]:
                    self.assertEqual(max(gaps + travel), 0.0)
                    for key in ("nodes", "elements", "volume_drawn_mm3", "volume_flat_mesh_mm3"):
                        self.assertEqual(a[key], b[key], key)
                    for c in UNIT:
                        for key in ("compliance", "bracket_u_mm", "bracket_rot_rad"):
                            self.assertEqual(a["cases"][c][key], b["cases"][c][key], (c, key))
        self.assertEqual({entry["same_deck"] for entry in repeat["levels"].values()}, {True})

    def test_summary_and_page_follow_from_the_committed_files(self):
        module = summarise()
        summary, page = module.from_committed()
        self.assertEqual(module.text_of(summary), (STUDY / "results/summary.json").read_text(encoding="utf-8"))
        self.assertEqual(page, (STUDY / "RESULTS.md").read_text(encoding="utf-8"))
        # The README quotes the list the page starts with, word for word, and nothing else from the results.
        readme = (STUDY / "README.md").read_text(encoding="utf-8")
        items = module.B.short_list(page)
        self.assertGreaterEqual(len(items), 6)
        self.assertEqual(module.B.readme_with(readme, page), readme)
        quoted = readme.split(module.B.MARKS[0], 1)[1].split(module.B.MARKS[1], 1)[0]
        self.assertEqual([line for line in quoted.split("\n") if line], items)
        self.assertIs(summary["plan_is_the_file_as_it_is"], True)
        self.assertEqual(set(summary["sources_are_the_files_as_they_are"].values()), {True})
        self.assertEqual({row["stress_file_is_the_recorded_one"] for row in summary["runs"]["rows"]}, {True})
        self.assertEqual(summary["reader_of_the_bend_radius_study_sha256"], sha256(BEND / "summarise.py"))

    def test_summary_claims_nothing(self):
        summary = read("results/summary.json")
        self.assertIs(summary["physical_validation"], False)
        self.assertIsNone(summary["strength_pass"])
        self.assertIs(summary["manufacturing_authorized"], False)
        self.assertEqual(summary["catalogue_status"], "concept")
        page = (STUDY / "RESULTS.md").read_text(encoding="utf-8")
        self.assertIn("Concept study only", page)
        self.assertIn("not to\n> design allowables", page)

    def test_bent_strip_follows_its_closed_form(self):
        plan, strip, summary = read("plan.json"), read("results/strip-check.json"), read("results/summary.json")
        runs = read("results/runs.json")
        # The strip ran with the committed sources and plan, as the runs did.
        self.assertEqual(strip["stamp"], runs["stamp"])
        self.assertIs(summary["bent_strip_ran_with_the_stamp_of_the_runs"], True)
        self.assertIn("WIDTH, LEG, HELD, MOMENT = 6.0, 15.0, 4.0, 1000.0", (BEND / "strip_check.py").read_text(encoding="utf-8"))
        width, couple = 6.0, 1000.0
        rule = plan["criteria"]["bent_strip"]
        wanted = []
        for t in sorted({v["t"] for v in plan["variants"].values()}):
            for level, mesh in plan["mesh"]["levels"].items():
                wanted.append((t, 1.5 * t, round(t / mesh["elements_through_the_sheet_in_a_bend"], 3), level))
        self.assertEqual([(row["t_mm"], row["inside_radius_mm"], row["bend_size_mm"], row["level"]) for row in strip["rows"]], wanted)
        for row in strip["rows"]:
            t, a = row["t_mm"], row["inside_radius_mm"]
            straight = 6 * couple / (width * t ** 2)
            with self.subTest(sheet=t, level=row["level"]):
                for surface, r in (("inside", a), ("outside", a + t)):
                    exact = abs(golovin(a, a + t, r, couple / width))
                    self.assertAlmostEqual(row[surface]["exact_MPa"] / exact, 1.0, places=9)
                    self.assertAlmostEqual(row[surface]["exact_over_straight_beam"], exact / straight, places=9)
                if row["level"] == rule["at_level"]:
                    met = abs(row["inside"]["whole_width"]["mean"] - 1) <= rule["mean_inside_stress_within"]
                    self.assertEqual(strip["met"][f"t{t:g}"], met)
                    self.assertEqual(summary["bent_strip"]["met"][f"t{t:g}"], met)
        self.assertIs(summary["bent_strip"]["same_as_the_verdict_of_the_check"], True)

    def test_no_solver_output_is_committed(self):
        refused = {".frd", ".dat", ".inp", ".npz", ".npy", ".sta", ".cvg", ".msh", ".12d", ".log"}
        for path in STUDY.rglob("*"):
            if path.is_file() and "__pycache__" not in path.parts:
                with self.subTest(file=path.name):
                    self.assertNotIn(path.suffix, refused)
                    self.assertLess(path.stat().st_size, 1 << 20)


if __name__ == "__main__":
    unittest.main()
