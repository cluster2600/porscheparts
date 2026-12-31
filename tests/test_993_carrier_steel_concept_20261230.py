"""Guard the frozen plan, the receipts and the generated pages of the 30 December 2026 carrier study.

What these tests cannot see. The stress fields stay outside Git, so what the summary reads from
them is tied to the committed runs only as far as statics allows.
- The stresses of the combined load cases: a case with one component exactly; a case with several
  between two bounds, which are about 30 % apart at the median and leave the verdict of 9 of the 84
  comparisons of such cases open.
- The scan of the reach of the left-out zones: exactly at the model's reach; at the other reaches by
  the same ties and bounds against the scan's own unit loads, which are held only by their direction.
- The reading of the section at the middle of an arm, three columns of the independent checks: only
  the order of its values.
- The SHA-256 of the fields: nothing.
Only summarise.py --work, with the fields, confirms those. A record that feeds no number of the
pages, such as a station value on a coarser mesh that is not the last refinement, is not guarded
beyond the fingerprint of the run that wrote it.
"""
import ast
import hashlib
import importlib.util
import json
import math
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PART = ROOT / "parts/993-eng-carrier-0001"
STUDY = PART / "source/steel-concept-20261230"
INPUTS = json.loads((PART / "source/web-geometry-20261223/study-inputs.json").read_text(encoding="utf-8"))
PLAN_SHA256 = "ea7961ebb0c31518e42990c9601ba734f37d166169cc09d67fc0bb06633adf3b"
SOLID_PLAN_SHA256 = "e29d68f61c67bd100cbb0d1a7097da3215ee89fe2ef007819634f88e5cf293dd"
ROUNDED_PLAN_SHA256 = "586bcdaa0089e1511691474d41fcdefa9033aebdac9e81d4a5139f15907fe2d6"
RUN_SETS = (("results/runs.json", "plan.json", PLAN_SHA256),
            ("results/rounded-runs.json", "rounded-outline-plan.json", ROUNDED_PLAN_SHA256))
NAMES = {
    "bolt_upper": ("bolt_pattern", "upper_pair_apart"), "bolt_lower": ("bolt_pattern", "lower_pair_apart"),
    "bolt_rows": ("bolt_pattern", "rows_apart"), "group_up": ("bolt_pattern", "group_above_tube_middle"),
    "group_side": ("bolt_pattern", "group_sideways"), "bow": ("bend", "middle_to_tube_line"),
    "lean_from": ("bend", "arms_lean_from_centre"),
}
COMPONENT = {"FY": "FY_N", "FZ": "FZ_N", "FX": "FX_N", "MZ": "MZ_Nmm"}


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(name: str):
    return json.loads((STUDY / name).read_text(encoding="utf-8"))


def module(name: str):
    spec = importlib.util.spec_from_file_location(f"steel_concept_{name}", STUDY / f"{name}.py")
    loaded = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(loaded)
    return loaded


def sets_of_runs(summary: dict) -> list:
    """The five sections and the addendum, each with its runs, its plan and its blocks of the summary."""
    rounded = summary["rounded_outline"]
    return [(read("results/runs.json"), read("plan.json"), summary["combined_stations"], summary["load_cases"],
             summary["convergence"], summary["reach_scan"]),
            (read("results/rounded-runs.json"), read("rounded-outline-plan.json"), rounded["combined_stations"],
             rounded["load_cases"], rounded["convergence"], rounded["reach_scan"])]


def factors(case: dict, bound: str, unit: dict) -> dict:
    """What each unit load is multiplied by in one load case at one load level."""
    return {c: abs(case[key][bound] / unit[c]["load"]["value"]) for c, key in COMPONENT.items()
            if case.get(key, {}).get(bound)}


def unit_stress(unit: dict, c: str, place: str):
    stress = unit[c]["stress"]
    return (stress["field_peak_off_fold"]["von_mises_MPa"] if place == "field"
            else stress["stations"][place]["von_mises_off_fold_MPa"])


def never_rises(values: list) -> bool:
    """A value read with a wider and wider zone left out cannot rise; the zone can swallow a station whole."""
    seen = [v for v in values if v is not None]
    return seen == sorted(seen, reverse=True) and all(v is None for v in values[len(seen):])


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

    def test_runs_come_from_the_committed_plans_and_sources(self):
        runner = module("run_study")
        for results, plan_name, digest in RUN_SETS:
            runs, plan = read(results), read(plan_name)
            self.assertEqual(sha256(STUDY / plan_name), digest)
            self.assertEqual(runs["plan_sha256"], digest)
            self.assertEqual(set(runs["sources_sha256"]), {"shellfe.py", "carrier_model.py", "run_study.py"})
            for name, source in runs["sources_sha256"].items():
                with self.subTest(results=results, source=name):
                    self.assertEqual(sha256(STUDY / name), source)
            jobs = [run["job"] for run in runs["runs"]]
            self.assertEqual(len(jobs), len(set(jobs)))
            # Every record carries the fingerprint of the sources, the tools and its own settings,
            # as its plan and the committed sources give them today: a stale record cannot pass.
            stamp = {key: runs[key] for key in ("sources_sha256", "solver", "mesher")}
            planned = {job["name"]: runner.fingerprint(job, stamp) for job in runner.jobs_from(plan, Path("work"))}
            self.assertEqual(set(jobs), set(planned))
            for run in runs["runs"]:
                with self.subTest(job=run["job"]):
                    self.assertEqual(run["fingerprint"], planned[run["job"]])
                    self.assertEqual(run["status"], "ok")

    def test_no_quoted_stress_sits_on_a_fold_line(self):
        # Written apart from the model: the outline and the three families of fold lines again.
        def outline(x: float, p: dict, side: int) -> tuple:
            """Height and slope of the top (+1) or bottom (-1) edge of the web at x."""
            pad = p["group_up"] + side * p["pad_height"] / 2
            slope = (side * p["tip_height"] / 2 - pad) / (p["x_end"] - p["pad_half_length"])
            along, w = abs(x) - p["pad_half_length"], p["pad_blend"]
            if w > 0 and abs(along) < w:
                return pad + slope * (along + w) ** 2 / (4 * w), slope * (along + w) / (2 * w)   # the rounding, a parabola
            if along <= 0:
                return pad, 0.0
            return pad + slope * min(along, p["x_end"] - p["pad_half_length"]), slope

        def clearance(at: list, p: dict) -> float:
            """Distance from a point of the flat sheet to the nearest fold line, measured across the line."""
            x, y, z = at
            gaps = []
            for side in (-1, 1):
                height, slope = outline(x, p, side)
                across = (y - height) / math.hypot(1.0, slope)
                gaps.append(math.hypot(across, z))                                         # web to folded edge
                if p["pad_blend"] == 0:
                    corner = outline(p["pad_half_length"], p, side)[0]
                    gaps.append(math.hypot(abs(x) - p["pad_half_length"], y - corner))       # pad edge to arm edge
                if p["closed_back"]:
                    short = max(p["back_from"] - abs(x), 0.0)
                    gaps.append(math.hypot(short, across, z + p["flange"]))                  # folded edge to back plate
            return min(gaps)

        def quoted(case: dict) -> list:
            """Every stress of one load case that is given with a position: the stations and the field peak."""
            points = [(station, entry["off_fold_at_flat_mm"]) for station, entry in case["stress"]["stations"].items()
                      if entry["von_mises_off_fold_MPa"] is not None]
            return points + [("field peak", case["stress"]["field_peak_off_fold"]["at_flat_mm"])]

        def check(points: list, p: dict, **where) -> int:
            for label, at in points:
                with self.subTest(point=label, **where):
                    self.assertGreater(clearance(at, p), 2.5 * p["t"] - 0.15)        # positions are stored to 0.1 mm
            return len(points)

        checked, parameters = 0, {}
        for results, _, _ in RUN_SETS:
            for run in read(results)["runs"]:
                parameters[run["job"]] = run["parameters"]
                for name, case in run["run"]["cases"].items():
                    checked += check(quoted(case), run["parameters"], job=run["job"], case=name)
        self.assertGreater(checked, 2500)

        # The combined load cases quote a field peak too, and so does the second model.
        summary, finest = read("results/summary.json"), min(read("plan.json")["sizes_mm"])
        peaks = 0
        for block in (summary["combined_stations"], summary["rounded_outline"]["combined_stations"]):
            for variant, combined in block.items():
                p = parameters[f"{variant}/h{finest:g}/roller"]
                for name, case in combined["cases"].items():
                    peaks += check([(bound, entry["field_peak_off_fold"]["at_flat_mm"]) for bound, entry in case.items()],
                                   p, variant=variant, case=name)
        self.assertGreater(peaks, 150)
        solid = read("results/solid-check.json")
        ran = [run for run in solid["runs"] if run["status"] == "ok"]
        self.assertTrue(ran)
        for run in ran:
            for name, case in run["cases"].items():
                check(quoted(case), parameters[f"{solid['variant']}/h{finest:g}/roller"], solid_size=run["size_mm"], case=name)

    def test_the_edge_of_the_pad_is_read_as_the_page_says(self):
        # With the cornered outline the strip at the edge of the pad lies inside the reach of the crease, so the
        # station reads the web alone. With a rounded outline it reads the folded edges too.
        parameters = {}
        for results, _, _ in RUN_SETS:
            for run in read(results)["runs"]:
                parameters[run["job"]] = run["parameters"]
                rounded = run["parameters"]["pad_blend"] > 0
                for name, case in run["run"]["cases"].items():
                    for station, entry in case["stress"]["stations"].items():
                        if station.startswith("pad_edge"):
                            with self.subTest(job=run["job"], case=name, station=station):
                                self.assertEqual(entry["nodes_off_fold_on_edges"] > 0, rounded)
        # The second model is set against the shell model station by station, so it has to read the same metal.
        solid, finest = read("results/solid-check.json"), min(read("plan.json")["sizes_mm"])
        rounded = parameters[f"{solid['variant']}/h{finest:g}/roller"]["pad_blend"] > 0
        read_here = 0
        for run in solid["runs"]:
            if run["status"] != "ok":
                continue
            for name, case in run["cases"].items():
                for station, entry in case["stress"]["stations"].items():
                    if station.startswith("pad_edge"):
                        with self.subTest(solid_size=run["size_mm"], case=name, station=station):
                            self.assertEqual(entry["nodes_off_fold_on_edges"] > 0, rounded)
                            read_here += 1
        self.assertGreater(read_here, 0)

    def test_combined_load_cases_are_tied_to_the_unit_loads(self):
        # The stress fields stay outside Git, so the combined cases cannot be computed again here. Statics still ties
        # them to the committed unit loads. Von Mises stress is a seminorm of the stress state: a case with one
        # component is that unit load scaled, and a case with several lies between its largest part and the sum of
        # its parts, as long as at most one of its components keeps its sign.
        loads = read("loads-v2.json")["cases"]
        exact = bounded = 0
        for runs, plan, combined, *_ in sets_of_runs(read("results/summary.json")):
            finest = min(plan["sizes_mm"])
            by_job = {run["job"]: run for run in runs["runs"]}
            for variant in plan["variants"]:
                unit = by_job[f"{variant}/h{finest:g}/roller"]["run"]["cases"]
                for case in loads:
                    for bound in ("nominal", "max"):
                        entry = combined[variant]["cases"][case["name"]][bound]
                        factor = factors(case, bound, unit)
                        keeps_its_sign = [c for c in factor if c not in case.get("run_both_signs_of", [])]
                        self.assertLessEqual(len(keeps_its_sign), 1, case["name"])
                        quoted = dict(entry["stations_MPa"], field=entry["field_peak_off_fold"]["von_mises_MPa"])
                        self.assertEqual(set(quoted), set(unit["FY"]["stress"]["stations"]) | {"field"})
                        for place, value in quoted.items():
                            parts = [factor[c] * unit_stress(unit, c, place) for c in factor]
                            with self.subTest(variant=variant, case=case["name"], bound=bound, place=place):
                                if len(parts) == 1:
                                    self.assertAlmostEqual(value / parts[0], 1.0, delta=1e-4)
                                    exact += 1
                                else:
                                    self.assertGreaterEqual(value, max(parts) * (1 - 1e-4))
                                    self.assertLessEqual(value, sum(parts) * (1 + 1e-4))
                                    bounded += 1
        self.assertGreater(exact, 700)
        self.assertGreater(bounded, 700)

    def test_the_scan_of_the_reach_is_tied_to_the_runs(self):
        # The scan reads the stress fields again with a narrower and a wider zone left out around the fold lines.
        # What can be checked without the fields: at the model's reach it returns the runs and the load cases; a
        # narrower zone leaves more metal in, so no value may rise as the zone widens; the list of comparisons that
        # change follows from the values and the limits; and at every reach a case with one component is its unit
        # load scaled, and a case with several lies between its largest part and the sum of its parts.
        summary, loads = read("results/summary.json"), read("loads-v2.json")["cases"]
        for runs, plan, _, cases, convergence, scan in sets_of_runs(summary):
            reaches = scan["reaches_in_thicknesses"]
            self.assertEqual((reaches, scan["model_reach_in_thicknesses"]), ([2.0, 2.5, 3.0], 2.5))
            at = reaches.index(scan["model_reach_in_thicknesses"])
            finest = min(plan["sizes_mm"])
            by_job = {run["job"]: run for run in runs["runs"]}
            flips, compared = [], 0
            self.assertEqual(list(scan["variants"]), list(plan["variants"]))
            for variant in plan["variants"]:
                block, record = scan["variants"][variant], by_job[f"{variant}/h{finest:g}/roller"]
                unit = record["run"]["cases"]
                self.assertEqual(block["zone_mm"], [reach * record["parameters"]["t"] for reach in reaches])
                for c in COMPONENT:
                    series = dict(block["unit"][c]["stations_MPa"], field=block["unit"][c]["field_peak_MPa"])
                    self.assertEqual(set(series), set(unit[c]["stress"]["stations"]) | {"field"})
                    for place, values in series.items():
                        with self.subTest(variant=variant, unit_load=c, place=place):
                            self.assertAlmostEqual(values[at] / unit_stress(unit, c, place), 1.0, delta=1e-4)
                            self.assertTrue(never_rises(values), values)
                for case in loads:
                    for bound in ("nominal", "max"):
                        entry, row = cases["variants"][variant]["cases"][case["name"]][bound], block["cases"][case["name"]][bound]
                        largest, peak = row["largest_converged_MPa"], row["field_peak_MPa"]
                        # What the list of changed comparisons has to hold, counted before anything can fail here.
                        if "verdict" in entry:
                            compared += 1
                            limit = entry["limit_MPa"]
                            verdicts = ["not compared" if value is None else "above" if value > limit else "below" for value in largest]
                            if len(set(verdicts)) > 1:
                                flips.append({"variant": variant, "case": case["name"], "bound": bound, "limit_MPa": limit})
                        with self.subTest(variant=variant, case=case["name"], bound=bound):
                            self.assertEqual(largest[at], (entry.get("largest_converged") or {}).get("von_mises_MPa"))
                            self.assertEqual(peak[at], entry["field_peak_off_fold"]["von_mises_MPa"])
                            self.assertTrue(never_rises(largest) and never_rises(peak), (largest, peak))
                            if "verdict" in entry:
                                self.assertEqual(row["verdict"], verdicts)
                                self.assertEqual(row["verdict"][at], entry["verdict"])
                            else:
                                self.assertNotIn("verdict", row)
                            # The ties of the combined load cases hold at every reach, against the scan's own unit loads.
                            factor = factors(case, bound, unit)
                            good = [s for s in block["unit"]["FY"]["stations_MPa"]
                                    if all(convergence[variant]["cases"][c]["stations"][s]["converged"] for c in factor)]
                            for k in range(len(reaches)):
                                parts = [[factor[c] * block["unit"][c]["stations_MPa"][s][k] for c in factor] for s in good
                                         if None not in [block["unit"][c]["stations_MPa"][s][k] for c in factor]]
                                fields = [factor[c] * block["unit"][c]["field_peak_MPa"][k] for c in factor]
                                pairs = [(peak[k], max(fields), sum(fields))]
                                if parts:
                                    pairs.append((largest[k], max(max(p) for p in parts), max(sum(p) for p in parts)))
                                else:
                                    self.assertIsNone(largest[k])
                                for value, lower, upper in pairs:
                                    if len(factor) == 1:
                                        self.assertAlmostEqual(value / upper, 1.0, delta=2e-4)
                                    else:
                                        self.assertGreaterEqual(value, lower * (1 - 2e-4))
                                        self.assertLessEqual(value, upper * (1 + 2e-4))
            self.assertEqual(scan["verdicts_compared"], compared)
            # The whole list, in the order of the plan and of the load cases: its limits are printed, and its length too.
            self.assertEqual(scan["verdicts_that_change"], flips)

    def test_summary_and_page_follow_from_the_runs(self):
        summarise = module("summarise")
        summary, page = summarise.from_committed()
        self.assertEqual(summarise.text_of(summary), (STUDY / "results/summary.json").read_text(encoding="utf-8"))
        self.assertEqual(page, (STUDY / "RESULTS.md").read_text(encoding="utf-8"))
        # The second model and the addendum are part of what was run: they cannot drop out of the page,
        # and what they are set against comes from the same sources, tools, plans and mesh sizes.
        self.assertEqual(set(summary["solid_check"]["same_as"].values()), {True})
        self.assertEqual(set(summary["rounded_outline"]["same_as_the_main_runs"].values()), {True})
        self.assertIs(summary["rounded_outline"]["plan_is_the_file_as_it_is"], True)
        # The page says on which value a gap between the two models is taken, and one sentence names the
        # stations whose verdict hangs on that choice: read that sentence, not the tables around it.
        agreement = summary["solid_check"]["agreement"]
        self.assertIn(f"Each gap is taken on {agreement['gap_taken_on']}.", page)
        sentence = next((line for line in page.splitlines() if line.startswith("The plan names no base for the gap.")), "")
        self.assertEqual(bool(sentence), bool(agreement["within_only_on_the_shell_value"]))
        for station in agreement["within_only_on_the_shell_value"]:
            self.assertIn(f"{station['station'].replace('_', ' ')} under {summarise.UNIT_TEXT[station['unit_load']]}", sentence)
        # The page says that the stress falls from the fold to the free edge at the middle of an arm, with the
        # beam value between the two. Those readings come from the stress fields; their order is all that is tied.
        for variant, block in summary["independent_checks"].items():
            with self.subTest(variant=variant):
                beam = block["beam"]
                self.assertLess(beam["model_near_free_edge_MPa"], beam["beam_stress_MPa"])
                self.assertLess(beam["beam_stress_MPa"], beam["model_near_fold_MPa"])

    def test_summary_claims_nothing(self):
        summary = read("results/summary.json")
        self.assertIs(summary["physical_validation"], False)
        self.assertIsNone(summary["strength_pass"])
        self.assertIs(summary["manufacturing_authorized"], False)
        self.assertEqual(summary["catalogue_status"], "concept")
        # Every stress set against a limit sits at a station that met the frozen convergence rule for each
        # unit load the case is made of, in the five sections and in the addendum. The rule is looked up in
        # the convergence block, not in the field written next to the verdict.
        unit_load = {key: c for c, key in COMPONENT.items()}
        rounded = summary["rounded_outline"]
        set_against_a_limit = above = 0
        for cases, convergence in ((summary["load_cases"], summary["convergence"]),
                                   (rounded["load_cases"], rounded["convergence"])):
            for variant, block in cases["variants"].items():
                self.assertTrue(block, variant)
                for name, case in block["cases"].items():
                    for bound in ("nominal", "max"):
                        entry = case[bound]
                        if entry.get("verdict") in ("below", "above"):
                            station = entry["largest_converged"]["station"]
                            for key in entry["loads"]:
                                state = convergence[variant]["cases"][unit_load[key]]["stations"][station]
                                self.assertTrue(state["converged"], (variant, name, bound, station))
                            set_against_a_limit += 1
                            above += entry["verdict"] == "above"
        self.assertGreater(set_against_a_limit, 100)
        self.assertGreater(above, 0)

    def test_convergence_flags_follow_the_frozen_rules(self):
        # The flags the summary writes are the frozen rules applied to the committed runs: the stress at a station
        # between the two finest meshes, and the compliance at both refinements.
        flags = 0
        for runs, plan, _, _, convergence, _ in sets_of_runs(read("results/summary.json")):
            rule = plan["criteria"]["convergence"]
            by_job = {run["job"]: run for run in runs["runs"]}
            sizes = sorted(plan["sizes_mm"], reverse=True)
            for variant in plan["variants"]:
                meshes = [by_job[f"{variant}/h{size:g}/roller"]["run"]["cases"] for size in sizes]
                for c in COMPONENT:
                    state = convergence[variant]["cases"][c]
                    travel = [mesh[c]["compliance"] for mesh in meshes]
                    changes = [abs(b - a) / abs(b) for a, b in zip(travel[:-1], travel[1:])]
                    self.assertEqual(state["compliance_converged"], all(x < rule["compliance_change_below"] for x in changes),
                                     (variant, c))
                    for station, entry in state["stations"].items():
                        coarse, fine = (unit_stress(mesh, c, station) for mesh in meshes[-2:])
                        expected = (coarse is not None and bool(fine)
                                    and abs(fine - coarse) / fine < rule["station_stress_change_below"])
                        with self.subTest(variant=variant, unit_load=c, station=station):
                            self.assertEqual(entry["converged"], expected)
                            flags += 1
        self.assertGreater(flags, 200)

    def test_loads_follow_from_their_generator(self):
        loads = module("loads_v2")
        text = json.dumps(loads.build(), indent=2, ensure_ascii=False) + "\n"
        self.assertEqual(text, (STUDY / "loads-v2.json").read_text(encoding="utf-8"))
        data = read("loads-v2.json")
        self.assertIn("No load is measured", data["what_this_is"])
        for case in data["cases"]:
            for source in case.get("sources", []):
                self.assertIn(source, data["sources"], case["name"])

    def test_solid_check_follows_its_plan_and_the_committed_sources(self):
        self.assertEqual(sha256(STUDY / "solid-check-plan.json"), SOLID_PLAN_SHA256)
        plan, check = read("solid-check-plan.json"), read("results/solid-check.json")
        self.assertIs(plan["manufacturing_authorized"], False)
        self.assertEqual((check["plan_sha256"], check["study_plan_sha256"]), (SOLID_PLAN_SHA256, PLAN_SHA256))
        self.assertEqual(set(check["sources_sha256"]), {"solid_check.py", "carrier_model.py", "shellfe.py"})
        for name, digest in check["sources_sha256"].items():
            with self.subTest(source=name):
                self.assertEqual(sha256(STUDY / name), digest)
        self.assertEqual(check["variant"], plan["variant"])
        # Every planned size is there, run or failed: a size that did not run cannot be dropped quietly.
        self.assertEqual([run["size_mm"] for run in check["runs"]], plan["sizes_mm"])
        self.assertEqual([run["size_mm"] for run in check["strip"]], plan["sizes_mm"])
        summary = read("results/summary.json")["solid_check"]
        self.assertEqual(summary["limits"], {"compliance": plan["agreement"]["compliance_within"],
                                             "station_stress": plan["agreement"]["station_stress_within"]})

    def test_load_sources_are_registered(self):
        registry = {}
        for path in (ROOT / "catalog/sources").glob("*.json"):
            record = json.loads(path.read_text(encoding="utf-8"))
            registry[record["source_id"]] = record
        for name, source in read("loads-v2.json")["sources"].items():
            with self.subTest(source=name):
                if "url" in source:
                    self.assertEqual(registry[source["source_id"]]["url"], source["url"])
                else:
                    self.assertTrue((ROOT / source["path"]).is_file())

    def test_no_solver_output_is_committed(self):
        refused = {".frd", ".dat", ".inp", ".npz", ".sta", ".cvg", ".msh", ".12d", ".log"}
        for path in STUDY.rglob("*"):
            if path.is_file() and "__pycache__" not in path.parts:
                with self.subTest(file=path.name):
                    self.assertNotIn(path.suffix, refused)
                    self.assertLess(path.stat().st_size, 1 << 20)


if __name__ == "__main__":
    unittest.main()
