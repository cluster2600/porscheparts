"""Guard the frozen plan, the receipts and the generated pages of the bend-radius study of 31 December 2026.

What these tests cannot see. The stress fields stay outside Git. results/readings.json holds what
summarise.py --work read from them, and is tied to the committed runs only this far:
- by the SHA-256 of the result file and of the node positions each run of the readings names;
- every reading sits where the plan allows one: in the strip of its station, outside the left-out
  zones, in the region its position gives, and its mark for a poor element follows the record;
- the readings agree with each other: a station value is the largest of the values of its three
  parts, at the same node; no value exceeds the largest value of its field; a node has one
  position and one region wherever it is read in a run;
- a load case with one component is the unit load scaled, at the same node; a load case with
  several components lies between two bounds from the unit loads.
That a reading is the largest value of its strip or of its region is confirmed only by
summarise.py --work, with the fields. The same holds for the extra level, which these tests tie
to its record by hash, by position and by the checks above, and for no more.

Also outside these tests:
- the finite-element values of results/strip-check.json are taken as strip_check.py wrote them;
  the tests check the exact solution, the rows the plan asks for and the verdict drawn from them;
- of README.md, only the list it shares with RESULTS.md is compared with the results. The rest of
  its text is prose and is not checked against anything.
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
STUDY = PART / "source/steel-concept-bend-radius-20261231"
BASE = PART / "source/steel-concept-20261230"
INPUTS = json.loads((PART / "source/web-geometry-20261223/study-inputs.json").read_text(encoding="utf-8"))
PLAN_SHA256 = "d9a200de695cdd09b12a6c266bae35f73936eda12f41289ca4cac184c0a7a04d"
RUN_SCRIPT_SHA256 = "8e1c5324c81d2a98aa24a8460abbdd3001792e1fa9f92a9f2d7fe69984def523"
NAMES = {
    "bolt_upper": ("bolt_pattern", "upper_pair_apart"), "bolt_lower": ("bolt_pattern", "lower_pair_apart"),
    "bolt_rows": ("bolt_pattern", "rows_apart"), "group_up": ("bolt_pattern", "group_above_tube_middle"),
    "group_side": ("bolt_pattern", "group_sideways"), "bow": ("bend", "middle_to_tube_line"),
    "lean_from": ("bend", "arms_lean_from_centre"),
}
UNIT = ("FY", "FZ", "FX", "MZ")
COMPONENT = {"FY": "FY_N", "FZ": "FZ_N", "FX": "FX_N", "MZ": "MZ_Nmm"}
REGIONS = ("web", "bend", "edge")
BOUNDS = ("nominal", "max")
ROUNDING = 0.006            # mm: positions in the readings are rounded to 0.01 mm


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(name: str):
    return json.loads((STUDY / name).read_text(encoding="utf-8"))


def summarise():
    spec = importlib.util.spec_from_file_location("bend_radius_summarise", STUDY / "summarise.py")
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
    """The runs plan.json asks for, in its order: every variant at every level, then the extra level."""
    jobs = []
    for level, sizes in plan["mesh"]["levels"].items():
        for variant, v in plan["variants"].items():
            jobs.append({"name": f"{variant}__{level}", "variant": variant, "level": level, "pad_blend": v["pad_blend"],
                         "inside_radius": v["inside_radius"], "size": sizes["size_mm"], "bend_size": sizes["bend_size_mm"]})
    extra = plan["mesh"]["extra_level"]
    v = plan["variants"][extra["variant"]]
    jobs.append({"name": f"{extra['variant']}__{extra['name']}", "variant": extra["variant"], "level": extra["name"],
                 "pad_blend": v["pad_blend"], "inside_radius": v["inside_radius"], "size": extra["size_mm"],
                 "bend_size": extra["bend_size_mm"], "memory_kb": extra["solver_memory_kb"]})
    return jobs


def fingerprint(job: dict, stamp: dict) -> str:
    payload = {"stamp": stamp, "job": {key: job.get(key) for key in constant("bend_model.py", "JOB_SETTINGS")}}
    return hashlib.sha256(json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def golovin(a: float, b: float, r: float, m: float) -> float:
    """Hoop stress at radius r of a curved bar (inside radius a, outside radius b) under the couple m per width."""
    n = (b * b - a * a) ** 2 - 4 * a * a * b * b * math.log(b / a) ** 2
    return -(4 * m / n) * (-(a * a * b * b / (r * r)) * math.log(b / a) + b * b * math.log(r / b)
                           + a * a * math.log(a / r) + b * b - a * a)


def change(before: float, after: float) -> float:
    return abs(after - before) / abs(after)


def readings_of(run: dict):
    """Every reading of one run: (what it is, station or None, the reading)."""
    for c, state in run["unit"].items():
        for station, at in state["stations"].items():
            yield (c, "value"), station, at["value"]
            for region, part in at["regions"].items():
                yield (c, region), station, part
        yield (c, "field"), None, state["field_peak"]
    for name, case in run.get("cases", {}).items():
        for bound, combinations in case.items():
            for k, combination in enumerate(combinations):
                for station, at in combination["stations"].items():
                    yield (name, bound, k), station, at
                yield (name, bound, k, "field"), None, combination["field_peak"]


class CarrierBendRadius(unittest.TestCase):
    def test_plan_is_the_frozen_one_and_claims_nothing(self):
        self.assertEqual(sha256(STUDY / "plan.json"), PLAN_SHA256)
        plan = read("plan.json")
        self.assertEqual(plan["part_number"], "993 115 021 53")
        self.assertEqual((plan["safety_class"], plan["catalogue_status"]), ("safety_critical", "concept"))
        self.assertIs(plan["manufacturing_authorized"], False)
        self.assertEqual(plan["fills_measurement_plan_dimensions"], [])
        self.assertIn("ASSUMPTION", plan["inside_radius_tag"])
        # The plan stands on the study of 30 December as it is committed: its plans and the three sources it reuses.
        self.assertEqual(plan["follows"]["plan_sha256"], sha256(BASE / "plan.json"))
        self.assertEqual(plan["follows"]["rounded_outline_plan_sha256"], sha256(BASE / "rounded-outline-plan.json"))
        for name, digest in plan["reused_sources_sha256"].items():
            with self.subTest(source=name):
                self.assertEqual(sha256(BASE / name), digest)
        # The numbers summarise.py takes from sentences of the plan are the ones those sentences give.
        module = summarise()
        self.assertIn("more than 5 % of the larger one", plan["criteria"]["depends_on_radius"])
        self.assertEqual(module.DEPENDS, 0.05)
        self.assertIn("between 0.95 and 1.05", plan["criteria"]["agreement_with_shell_model"])
        self.assertEqual(module.AGREEMENT, (0.95, 1.05))
        self.assertIn("strips of 4 mm either side", plan["reading"]["stations"])
        self.assertEqual(module.STRIP, 4.0)
        addendum = json.loads((BASE / "rounded-outline-plan.json").read_text(encoding="utf-8"))
        for blend, name in module.SHELL_OUTLINE.items():
            self.assertEqual(addendum["variants"][name]["pad_blend"], blend)
        self.assertEqual({v["pad_blend"] for v in plan["variants"].values()}, set(module.SHELL_OUTLINE))

    def test_runs_come_from_the_committed_plan_and_sources(self):
        plan, runs = read("plan.json"), read("results/runs.json")
        stamp = runs["stamp"]
        self.assertEqual(sha256(STUDY / "bend_model.py"), RUN_SCRIPT_SHA256)
        self.assertEqual(stamp["plan_sha256"], PLAN_SHA256)
        self.assertEqual(set(stamp["sources_sha256"]), {"bend_model.py", *plan["reused_sources_sha256"]})
        for name, digest in stamp["sources_sha256"].items():
            with self.subTest(source=name):
                self.assertEqual(sha256((STUDY if name == "bend_model.py" else BASE) / name), digest)
        self.assertEqual(constant("bend_model.py", "JOB_SETTINGS"), constant("summarise.py", "JOB_SETTINGS"))
        # Every run of the plan is there, in the order of the plan, run or failed: none can be dropped quietly.
        jobs = planned_jobs(plan)
        self.assertEqual([record["name"] for record in runs["runs"]], [job["name"] for job in jobs])
        self.assertEqual(len(jobs), 2 * len(plan["variants"]) + 1)
        for job, record in zip(jobs, runs["runs"]):
            with self.subTest(run=job["name"]):
                # The fingerprint of a record is that of the committed sources, the plan, the tools and its settings.
                self.assertEqual(record["fingerprint"], fingerprint(job, stamp))
                self.assertEqual(record["stamp"], stamp)
                self.assertIs(record["trial"], False)
                self.assertEqual(record["status"], "ok")
                self.assertEqual(list(record["cases"]), list(UNIT))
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
                self.assertLess(row["largest_relative_gap"], 1e-5)

    def test_interfaces_are_the_registered_study_inputs(self):
        readings, plan = read("results/readings.json"), read("plan.json")
        estimates = INPUTS["photo_estimates"]
        for name, run in readings["runs"].items():
            p = run["parameters"]
            with self.subTest(run=name):
                self.assertEqual(p["span"], INPUTS["span"]["study_value_mm"])
                for key, (group, field) in NAMES.items():
                    self.assertEqual(p[key], estimates[group]["values_mm"][field]["study"], key)
                variant = plan["variants"][name.split("__")[0]]
                self.assertEqual(p["pad_blend"], variant["pad_blend"])
                self.assertEqual((p["t"], p["flange"], p["closed_back"]), (3.0, 40.0, False))
                # Every parameter is the one the frozen model of 30 December declares; only the rounding of the
                # outline is set by the variant.
                expected = dict(constant("carrier_model.py", "INTERFACE", BASE), **constant("carrier_model.py", "DESIGN", BASE))
                expected["pad_blend"] = variant["pad_blend"]
                expected["x_tube"] = expected["span"] / 2
                expected["x_end"] = expected["x_tube"] - expected["joint_radius"]
                self.assertEqual(p, expected)

    def test_every_reading_sits_where_the_plan_allows(self):
        plan, runs, readings = read("plan.json"), read("results/runs.json"), read("results/readings.json")
        records = {record["name"]: record for record in runs["runs"]}
        self.assertEqual(set(readings["runs"]), set(records))
        module = summarise()
        strip = readings["rules"]["strip_mm_either_side"]
        line = readings["rules"]["on_a_line_mm"]
        # The rules the readings name are those of the script, and the strip is the one the plan words.
        self.assertEqual((strip, line), (module.STRIP, module.ON_A_LINE))
        self.assertEqual(strip, 4.0)
        seen = marked = 0
        for name, run in readings["runs"].items():
            record, p = records[name], run["parameters"]
            self.assertEqual(run["result_file_sha256"], record["kept"]["result_file_sha256"])
            self.assertEqual(run["flat_positions_sha256"], record["kept"]["flat_positions_sha256"])
            self.assertEqual(run["nodes"], record["nodes"])
            self.assertLess(run["positions_agree_within_mm"], 0.01)
            self.assertLess(max(run["regions_off_the_drawn_solid_mm"].values()), 0.05)
            self.assertEqual("cases" in run, record["level"] in plan["mesh"]["levels"])
            t, r_i = p["t"], record["inside_radius"]
            axis = t / 2 + r_i
            stations = {"pad_edge": p["pad_half_length"], "lean_start": p["lean_from"],
                        "arm_mid": 0.5 * (p["lean_from"] + p["x_end"]), "arm_outer": p["x_end"] - 40.0}
            self.assertEqual([stations[key] for key in ("pad_edge", "lean_start", "arm_mid", "arm_outer")], [100.0, 130.0, 244.0, 318.0])
            bolts = [(p["group_side"] + sx * span / 2, p["group_up"] + sy * p["bolt_rows"] / 2)
                     for sy, span in ((1, p["bolt_upper"]), (-1, p["bolt_lower"])) for sx in (-1, 1)]
            poor = {node for element in record["poor_elements"] for node in element["nodes"]}
            for what, station, at in readings_of(run):
                with self.subTest(run=name, what=what, station=station):
                    self.assertIsNotNone(at)
                    x, y, z = at["at_flat_mm"]
                    across = at["across_mm"]
                    # Left out: under a washer, and the last 18 mm of the sheet at each end. Nothing else.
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
                    marked += bool(at.get("at_poor_element"))
        self.assertGreater(seen, 3000)

    def test_readings_agree_with_each_other(self):
        readings = read("results/readings.json")
        stations = fields = 0
        for name, run in readings["runs"].items():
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
            for case_name, case in run.get("cases", {}).items():
                for bound, combinations in case.items():
                    for combination in combinations:
                        top = combination["field_peak"]["von_mises_MPa"]
                        with self.subTest(run=name, case=case_name, bound=bound, signs=combination["signs"]):
                            self.assertTrue(all(at["von_mises_MPa"] <= top for at in combination["stations"].values()))
                            fields += 1
        self.assertEqual(stations, len(readings["runs"]) * len(UNIT) * 8)
        self.assertGreater(fields, 200)

    def test_combined_load_cases_are_tied_to_the_unit_loads(self):
        runs, readings = read("results/runs.json"), read("results/readings.json")
        loads = json.loads((BASE / "loads-v2.json").read_text(encoding="utf-8"))
        records = {record["name"]: record for record in runs["runs"]}
        exact = bounded = 0
        for name, run in readings["runs"].items():
            if "cases" not in run:
                continue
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
        self.assertGreater(exact, 500)
        self.assertGreater(bounded, 500)

    def test_convergence_flags_follow_the_frozen_rules(self):
        plan, runs, readings = read("plan.json"), read("results/runs.json"), read("results/readings.json")
        summary = read("results/summary.json")
        records = {record["name"]: record for record in runs["runs"]}
        rule = plan["criteria"]["convergence"]
        self.assertEqual(list(plan["mesh"]["levels"]), ["coarse", "fine"])
        flags = 0
        for variant in plan["variants"]:
            coarse, fine = (f"{variant}__{level}" for level in ("coarse", "fine"))
            state = summary["convergence"][variant]
            self.assertIs(state["complete"], True)
            for c in UNIT:
                travel = change(records[coarse]["cases"][c]["compliance"], records[fine]["cases"][c]["compliance"])
                self.assertEqual(state["cases"][c]["compliance_converged"], travel < rule["compliance_change_below"])
                for station, entry in state["cases"][c]["stations"].items():
                    before, after = (readings["runs"][run]["unit"][c]["stations"][station] for run in (coarse, fine))
                    pairs = [(entry, before["value"], after["value"])]
                    pairs += [(entry["regions"][region], before["regions"][region], after["regions"][region]) for region in REGIONS]
                    for got, a, b in pairs:
                        with self.subTest(variant=variant, unit_load=c, station=station, region=got["region"]):
                            self.assertEqual((got["coarse_MPa"], got["fine_MPa"]), (a["von_mises_MPa"], b["von_mises_MPa"]))
                            self.assertEqual(got["converged"],
                                             change(a["von_mises_MPa"], b["von_mises_MPa"]) < rule["station_stress_change_below"])
                            self.assertEqual(got["at_poor_element"], bool(a.get("at_poor_element") or b.get("at_poor_element")))
                            flags += 1
        self.assertEqual(flags, len(plan["variants"]) * len(UNIT) * 8 * 4)
        # The extra level is reported and decides nothing: the flags above come from the two planned levels alone.
        extra = summary["extra_level"]
        self.assertIs(extra["ran"], True)
        self.assertEqual(extra["run"], f"{plan['mesh']['extra_level']['variant']}__{plan['mesh']['extra_level']['name']}")
        fine, finest = (readings["runs"][run] for run in (f"{extra['variant']}__fine", extra["run"]))
        largest = 0.0
        for c in UNIT:
            for station, entry in extra["cases"][c]["stations"].items():
                a, b = fine["unit"][c]["stations"][station]["value"], finest["unit"][c]["stations"][station]["value"]
                self.assertEqual((entry["fine_MPa"], entry["finest_MPa"]), (a["von_mises_MPa"], b["von_mises_MPa"]))
                largest = max(largest, change(a["von_mises_MPa"], b["von_mises_MPa"]))
        self.assertEqual(extra["largest_change_of_a_station_value"], float(f"{largest:.3g}"))

    def test_summary_and_page_follow_from_the_committed_files(self):
        module = summarise()
        summary, page = module.from_committed()
        self.assertEqual(module.text_of(summary), (STUDY / "results/summary.json").read_text(encoding="utf-8"))
        self.assertEqual(page, (STUDY / "RESULTS.md").read_text(encoding="utf-8"))
        # The README quotes the list the page starts with, word for word, and nothing else from the results.
        readme = (STUDY / "README.md").read_text(encoding="utf-8")
        items = module.short_list(page)
        self.assertGreaterEqual(len(items), 8)
        self.assertEqual(module.readme_with(readme, page), readme)
        quoted = readme.split(module.MARKS[0], 1)[1].split(module.MARKS[1], 1)[0]
        self.assertEqual([line for line in quoted.split("\n") if line], items)
        self.assertIs(summary["plan_is_the_file_as_it_is"], True)
        self.assertEqual(set(summary["sources_are_the_files_as_they_are"].values()), {True})
        self.assertEqual({row["stress_file_is_the_recorded_one"] for row in summary["runs"]["rows"]}, {True})
        # The shell values are those of the committed summary of the study of 30 December.
        self.assertEqual(summary["shell_model"]["sha256"], sha256(ROOT / summary["shell_model"]["file"]))

    def test_summary_claims_nothing(self):
        plan, summary, readings = read("plan.json"), read("results/summary.json"), read("results/readings.json")
        self.assertIs(summary["physical_validation"], False)
        self.assertIsNone(summary["strength_pass"])
        self.assertIs(summary["manufacturing_authorized"], False)
        self.assertEqual(summary["catalogue_status"], "concept")
        criteria = json.loads((PART / "evidence/acceptance-criteria.json").read_text(encoding="utf-8"))
        limits = {"service": criteria["criteria"]["allowable_static_stress_mpa"]["value"],
                  "abuse": criteria["material_placeholder"]["yield_mpa"]["value"]}
        self.assertEqual(summary["load_cases"]["limits_MPa"], limits)
        rule = plan["criteria"]["convergence"]["station_stress_change_below"]
        set_against_a_limit = 0
        for variant, block in summary["load_cases"]["variants"].items():
            coarse, fine = (readings["runs"][f"{variant}__{level}"]["cases"] for level in ("coarse", "fine"))
            for name, case in block["cases"].items():
                for bound in BOUNDS:
                    entry = case[bound]
                    with self.subTest(variant=variant, case=name, bound=bound):
                        self.assertEqual("verdict" in entry, case["tier"] in limits)
                        # The largest station value of the case that met the frozen rule, from the readings: for each
                        # station the combination of signs that gives the largest value at the fine level, and the
                        # change of that same combination from the coarse level.
                        good = {}
                        for station in fine[name][bound][0]["stations"]:
                            k = max(range(len(fine[name][bound])), key=lambda i: fine[name][bound][i]["stations"][station]["von_mises_MPa"])
                            a = coarse[name][bound][k]["stations"][station]["von_mises_MPa"]
                            b = fine[name][bound][k]["stations"][station]["von_mises_MPa"]
                            if change(a, b) < rule:
                                good[station] = b
                        top = max(good, key=good.get)
                        self.assertEqual(entry["largest_converged"]["von_mises_MPa"], good[top])
                        if "verdict" in entry:
                            self.assertEqual(entry["verdict"], "below" if good[top] <= limits[case["tier"]] else "above")
                            set_against_a_limit += 1
        self.assertEqual(set_against_a_limit, len(plan["variants"]) * 2 * sum(case["tier"] in limits for case in next(
            iter(summary["load_cases"]["variants"].values()))["cases"].values()))

    def test_comparisons_follow_the_plan(self):
        plan, summary = read("plan.json"), read("results/summary.json")
        module = summarise()
        conv = summary["convergence"]
        # Radius: the outline with three inside radii, its values at the smallest and the largest.
        (blend, block), = summary["radius"].items()
        self.assertEqual(block["inside_radius_mm"], [3.0, 4.5, 6.0])
        self.assertEqual({plan["variants"][v]["pad_blend"] for v in block["variants"]}, {float(blend)})
        compared = depends = 0
        for c in UNIT:
            for station, line in block["cases"][c].items():
                entries = [conv[v]["cases"][c]["stations"][station] for v in block["variants"]]
                rows = [(line, entries)] + [(line["regions"][r], [e["regions"][r] for e in entries]) for r in REGIONS]
                for got, items in rows:
                    with self.subTest(unit_load=c, station=station):
                        # Compared when converged at the two radii the plan names: the smallest and the largest.
                        self.assertEqual(got["compared"], items[0]["converged"] and items[-1]["converged"])
                        if got["compared"]:
                            low, high = items[0]["fine_MPa"], items[-1]["fine_MPa"]
                            self.assertEqual(got["depends_on_radius"], abs(low - high) / max(low, high) > module.DEPENDS)
                            compared += 1
                            depends += got["depends_on_radius"]
        self.assertEqual(compared, block["station_values_compared"] + block["region_values_compared"])
        self.assertEqual(depends, block["station_values_that_depend"] + block["region_values_that_depend"])
        # Outline: the two outlines at the one radius they share.
        (pair,) = summary["outline"]
        self.assertEqual(pair["inside_radius_mm"], 4.5)
        self.assertEqual([plan["variants"][v]["pad_blend"] for v in pair["variants"]], [30.0, 15.0])
        # Shell model: every ratio is this model's fine value over the shell value of the same outline and station.
        shell = json.loads((ROOT / summary["shell_model"]["file"]).read_text(encoding="utf-8"))["rounded_outline"]
        self.assertEqual(summary["shell_model"]["reaches_in_thicknesses"], [2.0, 2.5, 3.0])
        ratios = agree = 0
        by_load = {c: [] for c in UNIT}
        for variant, block in summary["shell_model"]["variants"].items():
            theirs = shell["reach_scan"]["variants"][block["shell_variant"]]["unit"]
            for c in UNIT:
                travel = shell["convergence"][block["shell_variant"]]["cases"][c]["compliance"][-1]
                self.assertAlmostEqual(block["travel"][c]["ratio"], conv[variant]["cases"][c]["compliance"][-1] / travel, places=3)
                for station, row in block["cases"][c].items():
                    entry = conv[variant]["cases"][c]["stations"][station]
                    with self.subTest(variant=variant, unit_load=c, station=station):
                        self.assertEqual(row["shell_model_MPa"], theirs[c]["stations_MPa"][station])
                        self.assertEqual(row["compared"], entry["converged"])
                        if row["compared"]:
                            for shown, value, ok in zip(row["ratio"], row["shell_model_MPa"], row["agreement"]):
                                ratio = entry["fine_MPa"] / value
                                self.assertAlmostEqual(shown, ratio, places=3)
                                # Agreement is judged on the ratio as it is, not on the rounded one the summary shows.
                                self.assertEqual(ok, module.AGREEMENT[0] <= ratio <= module.AGREEMENT[1])
                                by_load[c].append(ratio)
                                ratios += 1
                                agree += ok
        self.assertEqual((ratios, agree), (summary["shell_model"]["ratios"], summary["shell_model"]["ratios_in_agreement"]))
        for c, values in by_load.items():
            part = summary["shell_model"]["by_unit_load"][c]
            inside = sum(module.AGREEMENT[0] <= ratio <= module.AGREEMENT[1] for ratio in values)
            self.assertEqual((part["ratios"], part["ratios_in_agreement"]), (len(values), inside), c)
            self.assertEqual((part["lowest_ratio"], part["highest_ratio"]),
                             (float(f"{min(values):.4g}"), float(f"{max(values):.4g}")), c)

    def test_bent_strip_follows_its_closed_form(self):
        plan, strip, summary = read("plan.json"), read("results/strip-check.json"), read("results/summary.json")
        self.assertEqual(strip["stamp"]["plan_sha256"], PLAN_SHA256)
        self.assertEqual(strip["stamp"]["sources_sha256"]["strip_check.py"], sha256(STUDY / "strip_check.py"))
        for name in ("shellfe.py", "solid_check.py"):
            self.assertEqual(strip["stamp"]["sources_sha256"][name], sha256(BASE / name))
        spec, rule = strip["strip"], plan["criteria"]["bent_strip"]
        self.assertEqual((spec["width_mm"], spec["thickness_mm"], spec["leg_mm"], spec["nu"]), (6.0, 3.0, 15.0, 0.0))
        radii = sorted({v["inside_radius"] for v in plan["variants"].values()})
        sizes = [level["bend_size_mm"] for level in plan["mesh"]["levels"].values()] + [plan["mesh"]["extra_level"]["bend_size_mm"]]
        self.assertEqual([(row["inside_radius_mm"], row["bend_size_mm"]) for row in strip["rows"]],
                         [(radius, size) for radius in radii for size in sizes])
        fine = plan["mesh"]["levels"]["fine"]["bend_size_mm"]
        for row in strip["rows"]:
            a, t = row["inside_radius_mm"], spec["thickness_mm"]
            straight = 6 * spec["couple_Nmm"] / (spec["width_mm"] * t ** 2)
            with self.subTest(radius=a, size=row["bend_size_mm"]):
                for surface, r in (("inside", a), ("outside", a + t)):
                    exact = abs(golovin(a, a + t, r, spec["couple_Nmm"] / spec["width_mm"]))
                    self.assertAlmostEqual(row[surface]["exact_MPa"] / exact, 1.0, places=9)
                    self.assertAlmostEqual(row[surface]["exact_over_straight_beam"], exact / straight, places=9)
                if row["bend_size_mm"] == fine:
                    met = abs(row["inside"]["whole_width"]["mean"] - 1) <= rule["mean_inside_stress_within"]
                    self.assertEqual(strip["criterion"]["met"][f"{a:g}"], met)
                    self.assertEqual(summary["bent_strip"]["met"][f"{a:g}"], met)
                    self.assertEqual(summary["bend_stress_quoted_for_radius_mm"][f"{a:g}"], met)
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
