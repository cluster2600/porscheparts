"""Guard the frozen plan, the receipts and the generated pages of the 30 December 2026 carrier study."""
import ast
import hashlib
import importlib.util
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PART = ROOT / "parts/993-eng-carrier-0001"
STUDY = PART / "source/steel-concept-20261230"
INPUTS = json.loads((PART / "source/web-geometry-20261223/study-inputs.json").read_text(encoding="utf-8"))
PLAN_SHA256 = "ea7961ebb0c31518e42990c9601ba734f37d166169cc09d67fc0bb06633adf3b"
NAMES = {
    "bolt_upper": ("bolt_pattern", "upper_pair_apart"), "bolt_lower": ("bolt_pattern", "lower_pair_apart"),
    "bolt_rows": ("bolt_pattern", "rows_apart"), "group_up": ("bolt_pattern", "group_above_tube_middle"),
    "group_side": ("bolt_pattern", "group_sideways"), "bow": ("bend", "middle_to_tube_line"),
    "lean_from": ("bend", "arms_lean_from_centre"),
}


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(name: str):
    return json.loads((STUDY / name).read_text(encoding="utf-8"))


def module(name: str):
    spec = importlib.util.spec_from_file_location(f"steel_concept_{name}", STUDY / f"{name}.py")
    loaded = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(loaded)
    return loaded


def interface_of_the_model() -> dict:
    tree = ast.parse((STUDY / "carrier_model.py").read_text(encoding="utf-8"))
    for node in tree.body:
        if isinstance(node, ast.Assign) and getattr(node.targets[0], "id", "") == "INTERFACE":
            return ast.literal_eval(node.value)
    raise AssertionError("carrier_model.py has no INTERFACE table")


class CarrierSteelConcept(unittest.TestCase):
    def test_plan_is_the_frozen_one_and_claims_nothing(self):
        self.assertEqual(sha256(STUDY / "plan.json"), PLAN_SHA256)
        plan = read("plan.json")
        self.assertEqual(plan["part_number"], "993 115 021 53")
        self.assertEqual((plan["safety_class"], plan["catalogue_status"]), ("safety_critical", "concept"))
        self.assertIs(plan["manufacturing_authorized"], False)
        self.assertEqual(plan["fills_measurement_plan_dimensions"], [])
        self.assertEqual(plan["sizes_mm"], [8, 4, 2])

    def test_interfaces_are_the_registered_study_inputs(self):
        model, plan = interface_of_the_model(), read("plan.json")
        span = INPUTS["span"]
        self.assertEqual(model["span"], span["study_value_mm"])
        self.assertEqual(plan["interface_cover"]["span"], span["study_range_mm"])
        estimates = INPUTS["photo_estimates"]
        for name, (group, key) in NAMES.items():
            with self.subTest(value=name):
                value = estimates[group]["values_mm"][key]
                self.assertEqual(model[name], value["study"])
                ends = [end for end in value["cover"] if end != value["study"]]
                self.assertEqual(plan["interface_cover"][name], ends)
        # Decision 0026 admits the bolt pattern and the bend, nothing else.
        self.assertEqual(set(model), {"span", *NAMES})

    def test_runs_come_from_the_committed_plan_and_sources(self):
        runs = read("results/runs.json")
        self.assertEqual(runs["plan_sha256"], PLAN_SHA256)
        self.assertEqual(set(runs["sources_sha256"]), {"shellfe.py", "carrier_model.py", "run_study.py"})
        for name, digest in runs["sources_sha256"].items():
            with self.subTest(source=name):
                self.assertEqual(sha256(STUDY / name), digest)
        jobs = [run["job"] for run in runs["runs"]]
        self.assertEqual(len(jobs), len(set(jobs)))
        plan = read("plan.json")
        for variant in plan["variants"]:
            for size in plan["sizes_mm"]:
                self.assertIn(f"{variant}/h{size}/roller", jobs)

    def test_summary_and_page_follow_from_the_runs(self):
        summarise = module("summarise")
        plan, loads = read("plan.json"), read("loads-v2.json")
        criteria = json.loads((ROOT / summarise.CRITERIA).read_text(encoding="utf-8"))
        committed = read("results/summary.json")
        summary = summarise.build(read("results/runs.json"), read("results/benchmarks.json"), plan, loads, criteria,
                                  committed["combined_stations"])
        self.assertEqual(summarise.text_of(summary), (STUDY / "results/summary.json").read_text(encoding="utf-8"))
        self.assertEqual(summarise.page(summary, plan, loads), (STUDY / "RESULTS.md").read_text(encoding="utf-8"))

    def test_summary_claims_nothing(self):
        summary = read("results/summary.json")
        self.assertIs(summary["physical_validation"], False)
        self.assertIsNone(summary["strength_pass"])
        self.assertIs(summary["manufacturing_authorized"], False)
        self.assertEqual(summary["catalogue_status"], "concept")
        # Every stress set against a limit sits at a station that met the frozen convergence rule.
        for variant, block in summary["load_cases"]["variants"].items():
            if not block:
                continue
            for name, case in block["cases"].items():
                for bound in ("nominal", "max"):
                    entry = case[bound]
                    if entry.get("verdict") in ("below", "above"):
                        station = entry["largest_converged"]["station"]
                        self.assertNotIn(station, entry["stations_not_converged"], (variant, name, bound))

    def test_loads_follow_from_their_generator(self):
        loads = module("loads_v2")
        text = json.dumps(loads.build(), indent=2, ensure_ascii=False) + "\n"
        self.assertEqual(text, (STUDY / "loads-v2.json").read_text(encoding="utf-8"))
        data = read("loads-v2.json")
        self.assertIn("No load is measured", data["what_this_is"])
        for case in data["cases"]:
            for source in case.get("sources", []):
                self.assertIn(source, data["sources"], case["name"])

    def test_no_solver_output_is_committed(self):
        refused = {".frd", ".dat", ".inp", ".npz", ".sta", ".cvg", ".msh", ".12d", ".log"}
        for path in STUDY.rglob("*"):
            if path.is_file() and "__pycache__" not in path.parts:
                with self.subTest(file=path.name):
                    self.assertNotIn(path.suffix, refused)
                    self.assertLess(path.stat().st_size, 1 << 20)


if __name__ == "__main__":
    unittest.main()
