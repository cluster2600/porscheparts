"""Guard the frozen plan, the run records and the generated pages of the buckling study of 31 December 2026.

What these tests cannot see. The solver output stays outside Git. A run record holds the six buckling
factors of its run and where its first mode is largest, as the run script read them, with the
SHA-256 of the deck and of the output file the factors were read from. No test can set those
numbers against the solver output. The tests tie the records to the plan this far:
- every run of the plan is there, in the order of the plan, with the load the plan gives it and
  the fingerprint of the committed sources, plan, load cases and tools;
- every run of a load case with several components is set against its lower bound from the
  unit loads of the same candidate and level, which a factor read from the wrong run or scaled
  wrongly would be likely to miss;
- the flat plate is set against its closed form, computed here.
Everything the summary and the page say beyond the records is recomputed here from the records.

Also outside these tests: of README.md, only the list it shares with RESULTS.md is compared with
the results.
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
STUDY = PART / "source/steel-concept-buckling-20261231"
SIZING = PART / "source/steel-concept-sizing-20261231"
BASE = PART / "source/steel-concept-20261230"
PLAN_SHA256 = "3fe011143e6b407d346d7b6fbe7bdf657cdc8ddd4dcaf69bd7a0c9f1933b015a"
RUN_SCRIPT_SHA256 = "dc9a231f211c8fbd73dacf503633b4520251e29273b4c4f804d20ff5fd83956d"
REUSED = ("shellfe.py", "carrier_model.py")
UNIT = ("FY", "FZ", "FX", "MZ")
COMPONENT = {"FY": "FY_N", "FZ": "FZ_N", "FX": "FX_N", "MZ": "MZ_Nmm"}
BOUNDS = ("nominal", "max")
LEVELS = ("coarse", "fine")
PARTS = {"web", "upper edge", "lower edge"}


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(name: str):
    return json.loads((STUDY / name).read_text(encoding="utf-8"))


def summarise():
    spec = importlib.util.spec_from_file_location("buckling_summarise", STUDY / "summarise.py")
    loaded = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(loaded)
    return loaded


def constant(script: str, name: str, folder: Path = STUDY):
    """A table written as a literal at the top of a script, without importing the script."""
    for node in ast.parse((folder / script).read_text(encoding="utf-8")).body:
        if isinstance(node, ast.Assign) and getattr(node.targets[0], "id", "") == name:
            return ast.literal_eval(node.value)
    raise AssertionError(f"{script} has no {name}")


def unit_loads() -> dict:
    """The unit loads the frozen model of 30 December declares: name -> (reference or rotation node, dof, value)."""
    for node in ast.parse((BASE / "carrier_model.py").read_text(encoding="utf-8")).body:
        if isinstance(node, ast.Assign) and getattr(node.targets[0], "id", "") == "UNIT_STEPS":
            return {ast.literal_eval(call.args[0]): tuple(ast.literal_eval(call.args[1])[0][1:]) for call in node.value.elts}
    raise AssertionError("carrier_model.py has no UNIT_STEPS")


def load_cases() -> list:
    return json.loads((BASE / "loads-v2.json").read_text(encoding="utf-8"))["cases"]


def sign_sets(case: dict) -> list:
    flips = [c for c in UNIT if c in case.get("run_both_signs_of", [])]
    return [dict(zip(flips, signs)) for signs in itertools.product((1, -1), repeat=len(flips))]


def tail(sign: dict) -> str:
    return "".join(f"{c}{'+' if s > 0 else '-'}" for c, s in sign.items()) or "as_given"


def components(case: dict, bound: str) -> dict:
    return {c: case[COMPONENT[c]][bound] for c in UNIT if case.get(COMPONENT[c], {}).get(bound)}


def planned_loads(cases: list, unit: dict) -> list:
    """The loads the plan asks for: the unit loads in both senses, then every load case with more than one component
    at the nominal and at the highest load, with every combination of signs the case asks for."""
    loads = []
    for name, (kind, dof, value) in unit.items():
        for sense in (1, -1):
            loads.append({"label": f"{name}{'+' if sense > 0 else '-'}", "kind": "unit", "unit": name, "sense": sense,
                          "cloads": [[kind, dof, sense * value]]})
    for case in cases:
        for bound in BOUNDS:
            parts = components(case, bound)
            if len(parts) < 2:
                continue
            for sign in sign_sets(case):
                loads.append({"label": f"{case['name']}__{bound}__{tail(sign)}", "kind": "case", "case": case["name"],
                              "bound": bound, "signs": sign,
                              "cloads": [[unit[c][0], unit[c][1], value * sign.get(c, 1)] for c, value in parts.items()]})
    return loads


def planned_jobs(plan: dict, level: str) -> list:
    loads = planned_loads(load_cases(), unit_loads())
    return [{"name": f"{variant}__{level}__{load['label']}", "variant": variant, "level": level, "pad_blend": v["pad_blend"],
             "t": v["t"], "edge_depth": v["edge_depth"], "size": plan["mesh"]["levels"][level]["size_mm"], "load": load,
             "modes": plan["solver"]["modes"], "accuracy": plan["solver"]["accuracy"]}
            for variant, v in plan["variants"].items() for load in loads]


def fingerprint(job: dict, stamp: dict) -> str:
    payload = {"stamp": stamp, "job": {key: job.get(key) for key in constant("buckle_model.py", "JOB_SETTINGS")}}
    return hashlib.sha256(json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def records() -> dict:
    """Every run record, by candidate and level, then by the label of its load."""
    out = {}
    for level in LEVELS:
        for record in read(f"results/runs-{level}.json")["runs"]:
            out.setdefault((record["variant"], record["level"]), {})[record["load"]["label"]] = record
    return out


def lowest(record: dict) -> float:
    return min(record["factors"])


def change(before: float, after: float) -> float:
    return abs(after - before) / abs(after)


def rounded(value: float, digits: int) -> float:
    return float(f"{value:.{digits}g}")


def lower_bound(load: dict, runs: dict, unit: dict) -> float:
    """One over the sum, over the components of a load, of the component over the load at which the model buckles
    under that component alone in the same sense."""
    name = {(kind, dof): c for c, (kind, dof, _) in unit.items()}
    total = 0.0
    for kind, dof, value in load["cloads"]:
        c = name[(kind, dof)]
        alone = lowest(runs[f"{c}{'+' if value * unit[c][2] > 0 else '-'}"]) * abs(unit[c][2])
        total += abs(value) / alone
    return 1 / total


class CarrierBuckling(unittest.TestCase):
    def test_plan_is_the_frozen_one_and_claims_nothing(self):
        self.assertEqual(sha256(STUDY / "plan.json"), PLAN_SHA256)
        plan = read("plan.json")
        self.assertEqual(plan["part_number"], "993 115 021 53")
        self.assertEqual((plan["safety_class"], plan["catalogue_status"]), ("safety_critical", "concept"))
        self.assertIs(plan["manufacturing_authorized"], False)
        self.assertEqual(plan["fills_measurement_plan_dimensions"], [])
        for folder in plan["follows"]["studies"]:
            self.assertTrue((ROOT / folder).is_dir(), folder)
        self.assertEqual(set(plan["reused_sources_sha256"]), set(REUSED))
        for name, digest in plan["reused_sources_sha256"].items():
            with self.subTest(source=name):
                self.assertEqual(sha256(BASE / name), digest)
        self.assertEqual(sha256(ROOT / plan["load_cases"]["file"]), plan["load_cases"]["sha256"])
        # The candidates are those of the sizing study: same sheet, edge depth and outline.
        sizing = json.loads((SIZING / "plan.json").read_text(encoding="utf-8"))["variants"]
        self.assertEqual({name: (v["t"], v["edge_depth"], v["pad_blend"]) for name, v in plan["variants"].items()},
                         {name: (v["t"], v["edge_depth"], v["pad_blend"]) for name, v in sizing.items()})
        self.assertEqual(list(plan["variants"]), list(sizing))
        self.assertEqual(list(plan["mesh"]["levels"]), list(LEVELS))
        module = summarise()
        self.assertIn(f"ratio to that of {module.REFERENCE}", plan["comparisons"]["candidates"])
        self.assertIn("no buckling criterion is registered", plan["comparisons"]["no_limit"])
        self.assertIn("not a collapse load", plan["limits"])
        self.assertEqual((plan["criteria"]["convergence"]["factor_change_below"], plan["criteria"]["flat_plate"]["first_factor_within"],
                          plan["criteria"]["combined_loads"]["tolerance"]), (0.05, 0.05, 0.01))
        # No buckling criterion is registered for the part: the study sets none.
        criteria = (PART / "evidence/acceptance-criteria.json").read_text(encoding="utf-8")
        self.assertNotIn("buckl", criteria.lower())

    def test_runs_come_from_the_committed_plan_and_sources(self):
        plan, summary = read("plan.json"), read("results/summary.json")
        self.assertEqual(sha256(STUDY / "buckle_model.py"), RUN_SCRIPT_SHA256)
        self.assertEqual(constant("buckle_model.py", "JOB_SETTINGS"), constant("summarise.py", "JOB_SETTINGS"))
        loads = planned_loads(load_cases(), unit_loads())
        self.assertEqual((len(loads), sum(load["kind"] == "unit" for load in loads)), (32, 8))
        total = 0
        for level in LEVELS:
            doc = read(f"results/runs-{level}.json")
            stamp = doc["stamp"]
            self.assertEqual(doc["level"], level)
            self.assertEqual(stamp["plan_sha256"], PLAN_SHA256)
            self.assertEqual(stamp["loads_sha256"], plan["load_cases"]["sha256"])
            self.assertEqual(set(stamp["sources_sha256"]), {"buckle_model.py", *REUSED})
            for name, digest in stamp["sources_sha256"].items():
                self.assertEqual(sha256((STUDY if name == "buckle_model.py" else BASE) / name), digest, name)
            # Every run of the plan is there, in the order of the plan, run or failed: none can be dropped quietly.
            jobs = planned_jobs(plan, level)
            self.assertEqual([record["name"] for record in doc["runs"]], [job["name"] for job in jobs])
            for job, record in zip(jobs, doc["runs"]):
                with self.subTest(run=job["name"]):
                    self.assertEqual(record["load"], job["load"])
                    self.assertEqual(record["fingerprint"], fingerprint(job, stamp))
                    self.assertEqual(record["stamp"], stamp)
                    self.assertIs(record["trial"], False)
                    self.assertEqual(record["status"], "ok")
                    self.assertEqual(len(record["factors"]), plan["solver"]["modes"])
                    self.assertTrue(all(factor > 0 for factor in record["factors"]))
                    self.assertEqual(record["kept"]["deck_sha256"], record["solve"]["deck_sha256"])
                    total += 1
        self.assertEqual(total, 576)
        self.assertEqual((summary["runs"]["total"], summary["runs"]["ok"], summary["runs"]["failed"]), (total, total, []))
        self.assertIs(summary["runs"]["fingerprints_follow_from_the_stamp"], True)
        self.assertIs(summary["same_stamp_at_both_levels"], True)
        # One mesh per candidate and level, used by its 32 runs; the fine one is the finer.
        table = records()
        for variant in plan["variants"]:
            sizes = []
            for level in LEVELS:
                self.assertEqual(len({(r["nodes"], r["elements"], r["min_element_quality_sicn"]) for r in table[variant, level].values()}), 1)
                sizes.append(next(iter(table[variant, level].values()))["nodes"])
            self.assertLess(sizes[0], sizes[1], variant)

    def test_factors_and_convergence_follow_the_plan(self):
        plan, summary, table = read("plan.json"), read("results/summary.json"), records()
        module = summarise()
        rule = plan["criteria"]["convergence"]["factor_change_below"]
        reference = module.REFERENCE
        self.assertIn(reference, plan["variants"])
        converged = seen = 0
        for variant in plan["variants"]:
            coarse, fine = table[variant, "coarse"], table[variant, "fine"]
            rows = summary["factors"][variant]
            self.assertEqual(list(rows), list(fine))
            missed = []
            for label, record in fine.items():
                entry = rows[label]
                before, after = lowest(coarse[label]), lowest(record)
                with self.subTest(candidate=variant, load=label):
                    self.assertEqual(entry["factor"], {"coarse": rounded(before, 5), "fine": rounded(after, 5)})
                    self.assertEqual(entry["converged"], change(before, after) < rule)
                    ours = (lowest(table[reference, "coarse"][label]), lowest(table[reference, "fine"][label]))
                    both = entry["converged"] and change(*ours) < rule and (
                        entry["kind"] == "unit" or (entry["consistent"]["fine"] and summary["factors"][reference][label]["consistent"]["fine"]))
                    self.assertEqual(entry["ratio_to_reference"], rounded(after / ours[1], 4) if both else None)
                seen += 1
                converged += entry["converged"]
                if not entry["converged"]:
                    missed.append(label)
            state = summary["convergence"][variant]
            self.assertEqual((state["factors"], state["converged"]), (len(fine), len(fine) - len(missed)))
            self.assertEqual([item["load"] for item in state["not_converged"]], missed)
            self.assertEqual(state["not_compared"], [])
        self.assertEqual(seen, 288)

    def test_lower_bound_holds_for_every_run_of_a_load_case(self):
        plan, summary, table = read("plan.json"), read("results/summary.json"), records()
        unit = unit_loads()
        tolerance = plan["criteria"]["combined_loads"]["tolerance"]
        checked, inconsistent = 0, []
        for (variant, level), runs in table.items():
            for label, record in runs.items():
                if record["load"]["kind"] != "case":
                    continue
                ratio = lowest(record) / lower_bound(record["load"], runs, unit)
                entry = summary["factors"][variant][label]
                with self.subTest(candidate=variant, level=level, load=label):
                    self.assertGreaterEqual(len(record["load"]["cloads"]), 2)
                    self.assertEqual(entry["over_lower_bound"][level], rounded(ratio, 4))
                    self.assertEqual(entry["consistent"][level], ratio >= 1 - tolerance)
                checked += 1
                if ratio < 1 - tolerance:
                    inconsistent.append((variant, label, level))
        block = summary["lower_bound"]
        self.assertEqual((block["runs_of_a_load_case"], block["checked"], block["not_checked"]), (checked, checked, []))
        self.assertEqual(checked, 2 * 9 * 24)
        self.assertEqual([(item["variant"], item["load"], item["level"]) for item in block["inconsistent"]], inconsistent)
        self.assertEqual(block["tolerance"], tolerance)

    def test_load_case_factors_follow_the_plan(self):
        plan, summary, table = read("plan.json"), read("results/summary.json"), records()
        unit, cases = unit_loads(), load_cases()
        rule = plan["criteria"]["convergence"]["factor_change_below"]
        tolerance = plan["criteria"]["combined_loads"]["tolerance"]
        self.assertEqual(list(summary["load_cases"]), [case["name"] for case in cases])
        self.assertEqual(summary["unit_loads"], {c: value for c, (_, _, value) in unit.items()})
        scaled = run = 0
        below = []
        for variant in plan["variants"]:
            coarse, fine = table[variant, "coarse"], table[variant, "fine"]
            for case in cases:
                for bound in BOUNDS:
                    parts = components(case, bound)
                    found = []
                    for sign in sign_sets(case):
                        if len(parts) >= 2:
                            label = f"{case['name']}__{bound}__{tail(sign)}"
                            if lowest(fine[label]) / lower_bound(fine[label]["load"], fine, unit) >= 1 - tolerance:
                                found.append((lowest(fine[label]), label))
                        else:
                            (c, v), = parts.items()
                            value = v * sign.get(c, 1)
                            label = f"{c}{'+' if value * unit[c][2] > 0 else '-'}"
                            # One component: the unit load in the same sense times the unit load over the load of the case.
                            found.append((lowest(fine[label]) * abs(unit[c][2]) / abs(value), label))
                    factor, label = min(found, key=lambda item: item[0])
                    cell = summary["load_cases"][case["name"]][bound][variant]
                    with self.subTest(candidate=variant, case=case["name"], bound=bound):
                        self.assertEqual(summary["load_cases"][case["name"]]["tier"], case["tier"])
                        self.assertEqual((cell["factor"], cell["from_run"]), (rounded(factor, 4), label))
                        self.assertEqual(cell["converged"], change(lowest(coarse[label]), lowest(fine[label])) < rule)
                        self.assertEqual(cell["run_for_this_case"], len(parts) >= 2)
                        self.assertEqual(cell["components"], list(parts))
                    scaled += len(parts) == 1
                    run += len(parts) >= 2
                    if rounded(factor, 4) < 1:
                        below.append((variant, case["name"], bound))
        self.assertEqual((scaled + run, run), (9 * 12 * 2, 9 * 6 * 2))
        self.assertEqual(sorted((item["variant"], item["case"], item["bound"]) for item in summary["below_one"]), sorted(below))
        # The smallest factor of each tier: over its cases, the factors that are converged.
        tiers = {}
        for case in cases:
            tiers.setdefault(case["tier"], []).append(case["name"])
        self.assertEqual(list(summary["tiers"]), list(tiers))
        for tier, names in tiers.items():
            for bound in BOUNDS:
                for variant in plan["variants"]:
                    cells = {name: summary["load_cases"][name][bound][variant] for name in names}
                    usable = [(cell["factor"], name) for name, cell in cells.items() if cell["converged"]]
                    best = min(usable, key=lambda item: item[0]) if usable else (None, None)
                    got = summary["tiers"][tier][bound][variant]
                    self.assertEqual((got["factor"], got["case"]), best, (tier, bound, variant))
                    self.assertEqual(got["left_out"], [name for name, cell in cells.items() if not cell["converged"]])

    def test_first_mode_is_reported_as_recorded(self):
        plan, summary, table = read("plan.json"), read("results/summary.json"), records()
        parts, same, seen = {}, 0, 0
        for (variant, level), runs in table.items():
            v = plan["variants"][variant]
            for label, record in runs.items():
                mode = record["first_mode"]
                x, y, z = mode["at_flat_mm"]
                with self.subTest(candidate=variant, level=level, load=label):
                    self.assertIn(mode["part"], PARTS)
                    # The part is the one the position gives: the web down to one sheet thickness, a folded edge below.
                    if z > -v["t"] + 0.06:
                        self.assertEqual(mode["part"], "web")
                    elif z < -v["t"] - 0.06:
                        self.assertNotEqual(mode["part"], "web")
                    # The result file holds the shell as a solid, half a sheet thickness either side of its mid-surface.
                    self.assertTrue(-v["edge_depth"] - v["t"] / 2 - 0.06 <= z <= v["t"] / 2 + 0.06 and abs(x) <= 374.0)
                    self.assertAlmostEqual(math.sqrt(sum(value ** 2 for value in mode["direction"])), 1.0, delta=0.02)
                    self.assertGreaterEqual(mode["blocks_in_result_file"], 2)
                    entry = summary["factors"][variant][label]["first_mode"]
                    self.assertEqual(entry["part"][level], mode["part"])
                if level == "fine":
                    self.assertEqual(summary["factors"][variant][label]["first_mode"]["at_flat_mm"], mode["at_flat_mm"])
                    seen += 1
                    parts[mode["part"]] = parts.get(mode["part"], 0) + 1
                    same += table[variant, "coarse"][label]["first_mode"]["part"] == mode["part"]
        self.assertEqual(summary["first_mode"], {"runs": seen, "by_part": parts, "same_part_at_both_levels": same})
        self.assertEqual(seen, 288)

    def test_flat_plate_follows_its_closed_form(self):
        plan, plate, summary = read("plan.json"), read("results/plate-check.json"), read("results/summary.json")
        self.assertEqual(plate["stamp"], read("results/runs-coarse.json")["stamp"])
        self.assertIs(summary["flat_plate_ran_with_the_stamp_of_the_runs"], True)
        rule, material = plan["criteria"]["flat_plate"], plan["model"]["material"]
        wide = plan["flat_plate"]["width_over_thickness"]
        wanted = [(t, wide * t, mesh["size_mm"], level) for t in sorted({v["t"] for v in plan["variants"].values()})
                  for level, mesh in plan["mesh"]["levels"].items()]
        self.assertEqual([(row["t_mm"], row["width_mm"], row["size_mm"], row["level"]) for row in plate["rows"]], wanted)
        for row, got in zip(plate["rows"], summary["flat_plate"]["rows"]):
            t, b = row["t_mm"], row["width_mm"]
            # Simply supported square plate pressed on two opposite edges: four times pi squared times D over b squared.
            exact = 4 * math.pi ** 2 * material["E_MPa"] * t ** 3 / (12 * (1 - material["nu"] ** 2)) / b ** 2
            with self.subTest(sheet=t, level=row["level"]):
                self.assertAlmostEqual(row["exact_N_per_mm"] / exact, 1.0, places=12)
                self.assertAlmostEqual(row["first_over_exact"] / (row["factors"][0] / exact), 1.0, places=12)
                self.assertAlmostEqual(row["load_N"] / b, 1.0, places=9)          # 1 N/mm on the pressed edge
                self.assertEqual(row["factors"][0], min(row["factors"]))
                self.assertEqual(got["first_over_closed_form"], rounded(row["factors"][0] / exact, 4))
                if row["level"] == rule["at_level"]:
                    met = abs(row["factors"][0] / exact - 1) <= rule["first_factor_within"]
                    self.assertEqual(plate["met"][f"t{t:g}"], met)
                    self.assertEqual(summary["flat_plate"]["met"][f"t{t:g}"], met)
        self.assertIs(summary["flat_plate"]["same_as_the_verdict_of_the_check"], True)

    def test_summary_and_page_follow_from_the_committed_files(self):
        module = summarise()
        summary, page = module.from_committed()
        self.assertEqual(module.text_of(summary), (STUDY / "results/summary.json").read_text(encoding="utf-8"))
        self.assertEqual(page, (STUDY / "RESULTS.md").read_text(encoding="utf-8"))
        # The README quotes the list the page starts with, word for word, and nothing else from the results.
        readme = (STUDY / "README.md").read_text(encoding="utf-8")
        items = module.short_list(page)
        self.assertGreaterEqual(len(items), 6)
        self.assertEqual(module.readme_with(readme, page), readme)
        quoted = readme.split(module.MARKS[0], 1)[1].split(module.MARKS[1], 1)[0]
        self.assertEqual([line for line in quoted.split("\n") if line], items)
        self.assertIs(summary["plan_is_the_file_as_it_is"], True)
        self.assertIs(summary["loads_are_the_file_as_it_is"], True)
        self.assertEqual(set(summary["sources_are_the_files_as_they_are"].values()), {True})

    def test_summary_claims_nothing(self):
        summary = read("results/summary.json")
        self.assertIs(summary["physical_validation"], False)
        self.assertIsNone(summary["strength_pass"])
        self.assertIs(summary["manufacturing_authorized"], False)
        self.assertIs(summary["buckling_criterion_registered"], False)
        self.assertEqual(summary["catalogue_status"], "concept")
        page = (STUDY / "RESULTS.md").read_text(encoding="utf-8")
        self.assertIn("Concept study only", page)
        self.assertIn("It is not a collapse load", page)
        self.assertIn("reported with no limit", page)

    def test_no_solver_output_is_committed(self):
        refused = {".frd", ".dat", ".inp", ".npz", ".npy", ".sta", ".cvg", ".msh", ".12d", ".log"}
        for path in STUDY.rglob("*"):
            if path.is_file() and "__pycache__" not in path.parts:
                with self.subTest(file=path.name):
                    self.assertNotIn(path.suffix, refused)
                    self.assertLess(path.stat().st_size, 1 << 20)


if __name__ == "__main__":
    unittest.main()
