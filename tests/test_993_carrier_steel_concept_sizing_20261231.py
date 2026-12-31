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

Also outside these tests:
- the finite-element values of results/strip-check.json are taken as the run script wrote them;
  the tests check the exact solution, the rows the plan asks for and the verdict drawn from them;
- of README.md, only the list it shares with RESULTS.md is compared with the results;
- the reader takes its functions from the reader of the bend-radius study. The summary records the
  SHA-256 of that file, and summarise.py --check fails when it changes; its rules are tested there.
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
                # The mass is the drawn volume at the density of the plan: the mesh has no part in it.
                self.assertEqual(row["mass_kg"],
                                 rounded(record["volume_drawn_mm3"] * plan["model"]["material"]["density_kg_m3"] * 1e-9, 4))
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
        for variant in plan["variants"]:
            coarse, fine = (rows[f"{variant}__{level}"] for level in plan["mesh"]["levels"])
            self.assertEqual(coarse["mass_kg"], fine["mass_kg"], variant)
            self.assertEqual(summary["candidates"][variant]["mass_kg"], fine["mass_kg"], variant)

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
            for what, station, at in readings_of(run):
                with self.subTest(run=name, what=what, station=station):
                    self.assertIsNotNone(at)
                    x, y, z = at["at_flat_mm"]
                    across = at["across_mm"]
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
        for variant in plan["variants"]:
            coarse, fine = (f"{variant}__{level}" for level in ("coarse", "fine"))
            state = summary["convergence"][variant]
            self.assertIs(state["complete"], True)
            self.assertEqual(state["nodes"], [records[coarse]["nodes"], records[fine]["nodes"]])
            good = total = good_parts = parts = 0
            missed = []
            for c in UNIT:
                travel = change(records[coarse]["cases"][c]["compliance"], records[fine]["cases"][c]["compliance"])
                self.assertEqual(state["travel"][c]["converged"], travel < rule["compliance_change_below"], (variant, c))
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
                            good_parts += change(a["von_mises_MPa"], b["von_mises_MPa"]) < rule["station_stress_change_below"]
            self.assertEqual((state["station_values"], state["station_values_converged"]), (total, good), variant)
            self.assertEqual((state["region_values"], state["region_values_converged"]), (parts, good_parts), variant)
            self.assertEqual([(item["unit_load"], item["station"], item["fine_MPa"]) for item in state["not_converged"]], missed)

    def test_verdicts_follow_the_plan(self):
        plan, runs, table, summary = read("plan.json"), read("results/runs.json"), readings(), read("results/summary.json")
        loads = json.loads((BASE / "loads-v2.json").read_text(encoding="utf-8"))
        criteria = json.loads((PART / "evidence/acceptance-criteria.json").read_text(encoding="utf-8"))
        limits = {"service": criteria["criteria"]["allowable_static_stress_mpa"]["value"],
                  "abuse": criteria["material_placeholder"]["yield_mpa"]["value"]}
        travel_limit = criteria["criteria"]["max_displacement_mm"]["value"]
        cases = summary["load_cases"]
        self.assertEqual((cases["limits_MPa"], cases["displacement_limit_mm"]), (limits, travel_limit))
        self.assertEqual(list(cases["cases"]), [case["name"] for case in loads["cases"]])
        records = {record["name"]: record for record in runs["runs"]}
        rule = plan["criteria"]["convergence"]["station_stress_change_below"]
        verdicts = {}
        for variant, v in plan["variants"].items():
            coarse, fine = (table["runs"][f"{variant}__{level}"]["cases"] for level in ("coarse", "fine"))
            record = records[f"{variant}__fine"]
            unit_load = {c: record["cases"][c]["load"]["value"] for c in UNIT}
            for bound in BOUNDS:
                above = undecided = False
                close = []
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
                        flips = [c for c in UNIT if c in case.get("run_both_signs_of", [])]
                        travel = 0.0
                        for signs in itertools.product((1, -1), repeat=len(flips)):
                            sign = dict(zip(flips, signs))
                            u = [sum(value[c] * sign.get(c, 1) / unit_load[c] * record["cases"][c]["bracket_u_mm"][k]
                                     for c in UNIT if value[c]) for k in range(3)]
                            travel = max(travel, math.sqrt(sum(x * x for x in u)))
                        self.assertEqual(cell["bracket_travel_mm"], rounded(travel, 4))
                        travel_ok = all(summary["convergence"][variant]["travel"][c]["converged"] for c in UNIT if value[c])
                        if tier in limits:
                            # A case with no converged station value is not compared, and leaves its candidate undecided.
                            expected = "not compared" if not good else "below" if good[top] <= limits[tier] else "above"
                            self.assertEqual(cell["verdict"], expected)
                            above |= expected == "above"
                            undecided |= not good or (larger and max(every.values()) > limits[tier])
                            if good and abs(good[top] / limits[tier] - 1) < rule:
                                close.append((name, "stress"))
                        else:
                            self.assertIsNone(cell["verdict"])
                        if tier == "service":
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
                        # Where it sits, against the bolts and against the zone left out around a washer.
                        x, y, z = after["at_flat_mm"]
                        bolts = [(p["group_side"] + sx * span / 2, p["group_up"] + sy * p["bolt_rows"] / 2)
                                 for sy, span in ((1, p["bolt_upper"]), (-1, p["bolt_lower"])) for sx in (-1, 1)]
                        near = min(math.hypot(x - cx, y - cy) for cx, cy in bolts)
                        self.assertEqual(p["t"], v["t"])
                        gap = math.hypot(max(near - (p["washer"] / 2 + 2 * v["t"]), 0.0), max(-z - v["t"], 0.0))
                        self.assertEqual(cell["from_the_nearest_bolt_centre_mm"], round(near, 1))
                        self.assertEqual(cell["from_the_zone_left_out_around_a_washer_mm"], round(gap, 1))
                        # Beside the value the screening compares: the stations are part of the field.
                        station = screened["cases"][name][bound][variant]["von_mises_MPa"]
                        self.assertEqual(cell["largest_converged_station_value_MPa"], station)
                        self.assertEqual(cell["over_that_station_value"],
                                         rounded(after["von_mises_MPa"] / station, 4) if station else None)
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
                self.assertEqual(scale["travel"][c][variant]["ratio"], rounded(travel, 4), (c, variant))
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
                            self.assertEqual(cell["ratio"], rounded(values[variant][0] / values[reference][0], 4))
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
                self.assertEqual(entry["largest_difference_of_a_station_value"], rounded(max(gaps), 3))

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
