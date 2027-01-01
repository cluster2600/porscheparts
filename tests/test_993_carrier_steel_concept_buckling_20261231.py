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

Recomputed here from the records, without the reader: the factor of every run and its change between
the levels, the ratios to the reference candidate, the lower bound of every run of a load case and
the smallest and the largest factor over it, the factor of every load case and the smallest of every
tier, where the first mode is largest and how often the two levels agree on its part and on its
side, how close the two lowest factors of a run lie, the mesh figures and the solver time of the
table of runs, and every factor and ratio the tables of the page print, rounded once. Since
1 January 2027 also: every cell of the tables of the convergence and of the flat plate, the run each
table and each sentence names, and the counts and ranges of the list the page starts with and of the
sentences under "What ran", "Independent checks", "Convergence" and "Where the first mode is largest".
Compared only with what summarise.py itself writes: the wording of the page, the words for the senses
of the unit loads (which mount is held, which is pressed down) and the layout of the tables.

Also outside these tests:
- the node and element counts, the element quality and the solver times are taken as the run script
  recorded them, like the factors;
- of README.md, only the list it shares with RESULTS.md is compared with the results, and the
  sentences these tests name.
"""
import ast
import decimal
import hashlib
import importlib.util
import itertools
import json
import math
import re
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


def run_text(label: str, unit_text: dict) -> str:
    """A run as the page names it. A unit load keeps the words of the reader, which no test holds. A run of a load case
    is named here, from its label: the case, the load level, and the components the case runs in both senses."""
    if label in unit_text:
        return unit_text[label]
    name, bound, signs = label.split("__")
    senses = " ".join(sense.replace("-", "−") for sense in re.findall(r"[A-Z]{2}[+-]", signs))
    return f"{name.replace('_', ' ')}, {'highest' if bound == 'max' else 'nominal'} load" + (f", {senses}" if senses else "")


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


KEPT = 9            # figures the summary keeps of a value it derives; the page does the only rounding a reader sees


def shown(value: float, digits: int = 3) -> str:
    """A number as the page prints it: rounded once, from the value itself."""
    return f"{value:,.0f}" if abs(value) >= 1000 else f"{value:.{digits}g}"


def side_of(x: float) -> str:
    return "middle" if f"{abs(x):.0f}" == "0" else "left" if x < 0 else "right"


def half_way(value: float) -> bool:
    """Whether a factor, as its record holds it, lies exactly half-way between two numbers as the page prints them:
    three figures, whole numbers from 1,000 up."""
    number = decimal.Decimal(repr(abs(value)))
    step = decimal.Decimal(1) if number >= 1000 else decimal.Decimal(1).scaleb(number.adjusted() - 2)
    return (number / step) % 1 == decimal.Decimal("0.5")


def case_factor(case: dict, bound: str, fine: dict, unit: dict, tolerance: float):
    """The factor of a load case at one load level and the run it comes from: the smallest over its combinations of
    signs, of the runs that do not lie below their lower bound. A case with one component is its unit load, scaled."""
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
    return min(found, key=lambda item: item[0]) if found else (None, None)


def tables_of(page: str) -> dict:
    """The rows of every table of the page, by the text of its first header cell and the heading it stands under."""
    out, heading, lines = {}, "", page.split("\n")
    for k, line in enumerate(lines):
        if line.startswith("#"):
            heading = line.lstrip("# ").strip()
        if line.startswith("|---"):
            end = next(i for i in range(k, len(lines)) if not lines[i].startswith("|"))
            head = [cell.strip() for cell in lines[k - 1].strip("|").split("|")]
            out[heading, head[0]] = (head, [[cell.strip() for cell in row.strip("|").split("|")] for row in lines[k + 1:end]])
    return out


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
        # The table of runs: the mesh figures and the solver time of a candidate at a level, from its records. They
        # are taken as the run script recorded them; no test can set them against anything else.
        rows = {(row["variant"], row["level"]): row for row in summary["runs"]["rows"]}
        self.assertEqual(list(rows), list(itertools.product(plan["variants"], LEVELS)))
        for (variant, level), runs in table.items():
            first, row = next(iter(runs.values())), rows[variant, level]
            self.assertEqual((row["runs"], row["ok"], row["nodes"], row["elements"], row["rigid_nodes"], row["size_mm"]),
                             (len(runs), len(runs), first["nodes"], first["elements"], first["rigid_nodes"],
                              plan["mesh"]["levels"][level]["size_mm"]), (variant, level))
            self.assertEqual(row["min_element_quality_sicn"], rounded(first["min_element_quality_sicn"], KEPT))
            self.assertEqual(row["solve_s"], rounded(sum(record["solve"]["wall_s"] for record in runs.values()), KEPT))
        every = [record for runs in table.values() for record in runs.values()]
        self.assertEqual(summary["runs"]["runs_whose_first_factor_is_not_the_lowest"],
                         sum(record["factors"][0] != min(record["factors"]) for record in every))
        self.assertEqual(summary["runs"]["runs_with_a_factor_that_is_not_positive"],
                         sum(any(factor <= 0 for factor in record["factors"]) for record in every))
        self.assertEqual(summary["runs"]["factors_per_run"], [plan["solver"]["modes"]])

    def test_factors_and_convergence_follow_the_plan(self):
        plan, summary, table = read("plan.json"), read("results/summary.json"), records()
        module = summarise()
        rule = plan["criteria"]["convergence"]["factor_change_below"]
        reference = module.REFERENCE
        self.assertIn(reference, plan["variants"])
        converged = seen = 0
        # The table of the page: found by the second reviewers, a wrong largest change or a wrong run beside it passed.
        page = (STUDY / "RESULTS.md").read_text(encoding="utf-8")
        head, lines = tables_of(page)["Convergence from the coarse to the fine level", "Candidate"]
        self.assertEqual((head, len(lines)), (["Candidate", "Factors", f"Changed by less than {100 * rule:g} %", "Largest change",
                                               "Under"], len(plan["variants"])))
        largest = 0.0
        for line, (variant, v) in zip(lines, plan["variants"].items()):
            coarse, fine = table[variant, "coarse"], table[variant, "fine"]
            rows = summary["factors"][variant]
            self.assertEqual(list(rows), list(fine))
            missed = []
            for label, record in fine.items():
                entry = rows[label]
                before, after = lowest(coarse[label]), lowest(record)
                with self.subTest(candidate=variant, load=label):
                    # The factors are those of the records, not rounded; what is derived from them keeps nine figures.
                    self.assertEqual(entry["factor"], {"coarse": before, "fine": after})
                    self.assertEqual(entry["change"], rounded(change(before, after), KEPT))
                    self.assertEqual(entry["converged"], change(before, after) < rule)
                    ours = (lowest(table[reference, "coarse"][label]), lowest(table[reference, "fine"][label]))
                    both = entry["converged"] and change(*ours) < rule and (
                        entry["kind"] == "unit" or (entry["consistent"]["fine"] and summary["factors"][reference][label]["consistent"]["fine"]))
                    self.assertEqual(entry["ratio_to_reference"], rounded(after / ours[1], KEPT) if both else None)
                seen += 1
                converged += entry["converged"]
                if not entry["converged"]:
                    missed.append(label)
            state = summary["convergence"][variant]
            self.assertEqual((state["factors"], state["converged"]), (len(fine), len(fine) - len(missed)))
            # The largest change of a candidate is chosen on the changes themselves, not on rounded ones.
            changes = {label: change(lowest(coarse[label]), lowest(record)) for label, record in fine.items()}
            worst = max(changes, key=changes.get)
            self.assertEqual((state["largest_change_at"], state["largest_change"]), (worst, rounded(changes[worst], KEPT)))
            self.assertEqual([item["load"] for item in state["not_converged"]], missed)
            self.assertEqual(state["not_compared"], [])
            # The row of the page: the largest change, rounded once from the change itself, and the run it belongs to.
            self.assertEqual(line, [f"{v['t']:g}/{v['edge_depth']:g}", str(len(fine)), str(len(fine) - len(missed)),
                                    f"{100 * changes[worst]:.2f} %", run_text(worst, module.UNIT_TEXT)], variant)
            largest = max(largest, changes[worst])
        self.assertEqual(seen, 288)
        self.assertIn(f"- {converged} of {seen} factors changed by less than {100 * rule:g} % from the coarse to the fine level; "
                      f"the largest change is {100 * largest:.2f} %.", page)
        self.assertIn("- Not converged: none." if converged == seen else "- Not converged: ", page)

    def test_lower_bound_holds_for_every_run_of_a_load_case(self):
        plan, summary, table = read("plan.json"), read("results/summary.json"), records()
        unit = unit_loads()
        tolerance = plan["criteria"]["combined_loads"]["tolerance"]
        checked, inconsistent, ratios = 0, [], {}
        for (variant, level), runs in table.items():
            for label, record in runs.items():
                if record["load"]["kind"] != "case":
                    continue
                bound = lower_bound(record["load"], runs, unit)
                ratio = ratios[variant, label, level] = lowest(record) / bound
                entry = summary["factors"][variant][label]
                with self.subTest(candidate=variant, level=level, load=label):
                    self.assertGreaterEqual(len(record["load"]["cloads"]), 2)
                    self.assertEqual(entry["lower_bound"][level], rounded(bound, KEPT))
                    self.assertEqual(entry["over_lower_bound"][level], rounded(ratio, KEPT))
                    self.assertEqual(entry["consistent"][level], ratio >= 1 - tolerance)
                checked += 1
                if ratio < 1 - tolerance:
                    inconsistent.append((variant, label, level))
        block = summary["lower_bound"]
        # The smallest and the largest factor over its bound, chosen on the ratios themselves. Found by the review: chosen
        # on rounded ratios, the page named the coarse level for a smallest value that belongs to the fine one.
        page = (STUDY / "RESULTS.md").read_text(encoding="utf-8")
        low, high = min(ratios, key=ratios.get), max(ratios, key=ratios.get)
        for key, item in ((low, block["smallest_factor_over_its_bound"]), (high, block["largest_factor_over_its_bound"])):
            self.assertEqual((item["variant"], item["load"], item["level"], item["over_lower_bound"]),
                             (*key, rounded(ratios[key], KEPT)))
        # The whole line, with the run it names. Found by the second reviewers: the tests held the choice in the summary
        # and not the run the page names, and the counts of the two sentences were compared with nothing.
        words = summarise().UNIT_TEXT
        self.assertIn(f"- {checked} of {checked} runs of a load case were set against that bound, at both levels. Factor over "
                      f"bound: from {ratios[low]:.4g} ({plan['variants'][low[0]]['t']:g}/"
                      f"{plan['variants'][low[0]]['edge_depth']:g}, {run_text(low[1], words)}, {low[2]} level) to "
                      f"{ratios[high]:.4g}.", page)
        self.assertIn(f" {len(inconsistent)} of {checked} runs of a load case lie below their lower bound from the unit loads by "
                      f"more than {100 * tolerance:g} %; the lowest is at {ratios[low]:.4g} times its bound.", page)
        self.assertIn(f"- Below the bound by more than {100 * tolerance:g} %, and so not quoted: "
                      + ("none." if not inconsistent else ""), page)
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
                    factor, label = case_factor(case, bound, fine, unit, tolerance)
                    cell = summary["load_cases"][case["name"]][bound][variant]
                    scaled += len(parts) == 1
                    run += len(parts) >= 2
                    with self.subTest(candidate=variant, case=case["name"], bound=bound):
                        self.assertEqual(summary["load_cases"][case["name"]]["tier"], case["tier"])
                        self.assertEqual(cell["run_for_this_case"], len(parts) >= 2)
                        self.assertEqual(cell["components"], list(parts))
                        if factor is None:
                            # No combination of signs can be quoted: the case has no factor. None is such in these runs.
                            self.assertEqual((cell["factor"], cell["converged"]), (None, False))
                            continue
                        self.assertEqual((cell["factor"], cell["from_run"]), (rounded(factor, KEPT), label))
                        self.assertEqual(cell["converged"], change(lowest(coarse[label]), lowest(fine[label])) < rule)
                    if factor is not None and factor < 1:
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
                    usable = [(cell["factor"], name) for name, cell in cells.items()
                              if cell["converged"] and cell["factor"] is not None]
                    best = min(usable, key=lambda item: item[0]) if usable else (None, None)
                    got = summary["tiers"][tier][bound][variant]
                    self.assertEqual((got["factor"], got["case"]), best, (tier, bound, variant))
                    self.assertEqual(got["left_out"], [name for name, cell in cells.items() if not cell["converged"]])

    def test_first_mode_is_reported_as_recorded(self):
        plan, summary, table = read("plan.json"), read("results/summary.json"), records()
        module = summarise()
        parts, same, seen, off_middle, flipped, gaps = {}, 0, 0, 0, [], []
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
                    # The upper edge lies above the middle of the bar and the lower edge below it, far from it: in these
                    # records a point in the upper edge has y from 48 to 53 mm and one in the lower edge from -46 to -42.
                    if mode["part"] != "web":
                        self.assertEqual(mode["part"], "upper edge" if y > 0 else "lower edge")
                        self.assertGreater(abs(y), 30.0)
                    # The result file holds the shell as a solid, half a sheet thickness either side of its mid-surface.
                    self.assertTrue(-v["edge_depth"] - v["t"] / 2 - 0.06 <= z <= v["t"] / 2 + 0.06 and abs(x) <= 374.0)
                    self.assertAlmostEqual(math.sqrt(sum(value ** 2 for value in mode["direction"])), 1.0, delta=0.02)
                    self.assertGreaterEqual(mode["blocks_in_result_file"], 2)
                    entry = summary["factors"][variant][label]["first_mode"]
                    self.assertEqual(entry["part"][level], mode["part"])
                    self.assertEqual(entry["side"][level], side_of(x))
                if level == "fine":
                    self.assertEqual(summary["factors"][variant][label]["first_mode"]["at_flat_mm"], mode["at_flat_mm"])
                    seen += 1
                    parts[mode["part"]] = parts.get(mode["part"], 0) + 1
                    before = table[variant, "coarse"][label]["first_mode"]
                    same += before["part"] == mode["part"]
                    # The side of the bar, where the point lies off the middle at both levels. Found by the review: the
                    # page gave a side per unit load and did not say that the coarse level gives the other one in some runs.
                    sides = (side_of(before["at_flat_mm"][0]), side_of(x))
                    if "middle" not in sides:
                        off_middle += 1
                        if sides[0] != sides[1]:
                            flipped.append((variant, label))
                    # How far the second factor of the run lies above the one that is given
                    two = sorted(record["factors"])[:2]
                    gaps.append((two[1] / two[0] - 1, variant, label))
                    self.assertEqual(summary["factors"][variant][label]["second_factor_above_the_first_by"],
                                     rounded(two[1] / two[0] - 1, KEPT))
        first = dict(summary["first_mode"])
        self.assertEqual([(item["variant"], item["load"]) for item in first.pop("runs_with_the_other_side_at_the_coarse_level")],
                         flipped)
        self.assertEqual(first, {"runs": seen, "by_part": parts, "same_part_at_both_levels": same,
                                 "off_the_middle_at_both_levels": off_middle, "other_side_at_the_coarse_level": len(flipped)})
        self.assertEqual(seen, 288)
        self.assertGreater(len(flipped), 0)
        gaps.sort()
        values = [gap for gap, _, _ in gaps]
        median = (values[len(values) // 2 - 1] + values[len(values) // 2]) / 2
        widest = gaps[-1]
        others = [gap for gap, variant, label in gaps if label == widest[2] and variant != widest[1]]
        flips = [gap for gap, variant, label in gaps if (variant, label) in set(flipped)]
        # Found by the second reviewers: the run with the widest gap is not alone. Every run with a wide gap is named,
        # widest first, beside the gaps of the other candidates under its load.
        wide = [{"variant": variant, "load": label, "gap": rounded(gap, KEPT),
                 "gap_of_the_other_candidates_under_that_load":
                     [rounded(pick(g for g, v, under in gaps if under == label and v != variant), KEPT) for pick in (min, max)]}
                for gap, variant, label in reversed(gaps) if gap >= module.WIDE]
        self.assertEqual(module.WIDE, 0.1)
        self.assertEqual([(item["variant"], item["load"]) for item in wide],
                         [("t5_d40", "FX-"), ("t5_d40", "kerb_3g_sideways__max__FX-"), ("t5_d40", "kerb_3g_sideways__nominal__FX-")])
        self.assertEqual(summary["two_lowest_factors"].pop("runs_with_a_wide_gap"), {"at_least": module.WIDE, "runs": wide})
        self.assertEqual(summary["two_lowest_factors"], {
            "runs": seen, "median_gap": rounded(median, KEPT),
            "runs_with_a_gap_below": {f"{limit:g}": sum(gap < limit for gap in values) for limit in module.CLOSE},
            "widest_gap": {"variant": widest[1], "load": widest[2], "gap": rounded(widest[0], KEPT),
                           "gap_of_the_other_candidates_under_that_load": [rounded(min(others), KEPT), rounded(max(others), KEPT)]},
            "gap_where_the_coarse_level_gives_the_other_side": [rounded(min(flips), KEPT), rounded(max(flips), KEPT)]})
        # The page says so where it gives a side, and the list it starts with carries the count.
        page = (STUDY / "RESULTS.md").read_text(encoding="utf-8")
        section = page.split("## Where the first mode is largest", 1)[1].split("\n## ", 1)[0]
        self.assertIn(f"In {off_middle} runs the point lies off the middle of the bar at both levels, and in {len(flipped)} of "
                      f"them the coarse level gives the other side: runs whose two lowest factors lie {100 * min(flips):.1f} % "
                      f"to {100 * max(flips):.1f} % apart.", section)
        # Found by the second reviewers: the counts by part, the counts of close factors, the run named beside the widest
        # gap and the range of the other candidates under it were compared with nothing.
        self.assertIn(f"Over the {seen} runs at the fine level the first mode is largest "
                      + ", ".join(f"in the {part} in {parts[part]}" for part in sorted(parts))
                      + f". The coarse level gives the same part of the sheet in {same} of them.", section)
        self.assertEqual(tuple(module.CLOSE), (0.02, 0.05))
        self.assertIn(f"the second is {100 * median:.1f} % above the first at the median of the {seen} runs of the fine level, and "
                      + " and ".join(f"less than {100 * limit:g} % above it in {sum(gap < limit for gap in values)}"
                                     for limit in (0.02, 0.05)) + ".", section)
        self.assertIn("which side the first mode favours is not a firm result", section)
        self.assertIn(f"The widest gap is {100 * widest[0]:.0f} %, in {plan['variants'][widest[1]]['t']:g}/"
                      f"{plan['variants'][widest[1]]['edge_depth']:g} under {run_text(widest[2], module.UNIT_TEXT)}; the other "
                      f"candidates have {100 * min(others):.1f} % to {100 * max(others):.1f} % under that load, ", section)
        beside = [value for item in wide for value in item["gap_of_the_other_candidates_under_that_load"]]
        self.assertIn(f"A gap of {100 * module.WIDE:.0f} % or more is found in {len(wide)} of the {seen} runs, all of 5/40: "
                      + "; ".join(module.UNIT_TEXT[item["load"]] if item["load"] in module.UNIT_TEXT else
                                  item["load"].split("__")[0].replace("_", " ") + ", "
                                  + {"nominal": "nominal", "max": "highest"}[item["load"].split("__")[1]] + " load, FX−"
                                  for item in wide)
                      + f". Their gaps are {100 * min(item['gap'] for item in wide):.1f} % to "
                        f"{100 * max(item['gap'] for item in wide):.1f} %, and the other candidates have {100 * min(beside):.1f} % "
                        f"to {100 * max(beside):.1f} % under those loads. The mode shapes were not kept", section)
        self.assertIn("**One candidate stands apart under three loads.**", (STUDY / "README.md").read_text(encoding="utf-8"))
        web = parts.get("web", 0)
        self.assertIn(f"- The first mode is largest in a folded edge in {seen - web} of {seen} runs at the fine level, and in the "
                      f"web in {web}. The coarse level gives the same part in {same} of them, and the other side of the bar in "
                      f"{len(flipped)}:", "\n".join(module.short_list(page)))
        # A point at the middle of the bar is printed as such, on neither side.
        head, rows = tables_of(page)["Where the first mode is largest", "Unit load"]
        self.assertEqual(len(rows), 8)
        for row in rows:
            label = next(key for key, text in module.UNIT_TEXT.items() if text == row[0])
            for variant, text in zip(plan["variants"], row[1:]):
                mode = table[variant, "fine"][label]["first_mode"]
                side = side_of(mode["at_flat_mm"][0])
                self.assertEqual(text, f"{mode['part']}, " + ("at the middle" if side == "middle" else
                                                               f"{abs(mode['at_flat_mm'][0]):.0f} {side}"), (label, variant))
        self.assertNotIn(", 0 right", section)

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
                self.assertEqual((got["first_over_closed_form"], got["closed_form_N_per_mm"], got["first_factor"]),
                                 (rounded(row["factors"][0] / exact, KEPT), rounded(exact, KEPT), row["factors"][0]))
                if row["level"] == rule["at_level"]:
                    met = abs(row["factors"][0] / exact - 1) <= rule["first_factor_within"]
                    self.assertEqual(plate["met"][f"t{t:g}"], met)
                    self.assertEqual(summary["flat_plate"]["met"][f"t{t:g}"], met)
        self.assertIs(summary["flat_plate"]["same_as_the_verdict_of_the_check"], True)

    def test_numbers_on_the_page_are_rounded_once(self):
        # Found by the review: the summary kept four or five figures of a factor or a ratio and the page printed three, so
        # that 27 printed numbers were one off in their last figure and two tables disagreed about the same run. Every
        # number of the tables is recomputed here from the run records, without the reader, and rounded once.
        plan, table, module = read("plan.json"), records(), summarise()
        unit, cases = unit_loads(), load_cases()
        tolerance = plan["criteria"]["combined_loads"]["tolerance"]
        self.assertEqual(module.KEPT, KEPT)
        page = (STUDY / "RESULTS.md").read_text(encoding="utf-8")
        tables = tables_of(page)
        variants = list(plan["variants"])
        tags = [f"{v['t']:g}/{v['edge_depth']:g}" for v in plan["variants"].values()]
        reference = module.REFERENCE
        fine = {variant: table[variant, "fine"] for variant in variants}
        labels = list(fine[reference])

        def run_cell(variant: str, label: str) -> str:
            return f"{shown(lowest(fine[variant][label]))} ({shown(lowest(fine[variant][label]) / lowest(fine[reference][label]))})"

        # Every factor is converged and quoted in these runs, so that every cell carries a ratio and no mark.
        self.assertEqual({state["converged"] for state in read("results/summary.json")["convergence"].values()}, {len(labels)})
        cells = 0
        head, rows = tables["Unit loads", "Unit load"]
        self.assertEqual(head, ["Unit load"] + tags)
        units = [label for label in labels if fine[reference][label]["load"]["kind"] == "unit"]
        self.assertEqual([row[0] for row in rows], [module.UNIT_TEXT[label] for label in units])
        for row, label in zip(rows, units):
            for variant, text in zip(variants, row[1:]):
                self.assertEqual(text, run_cell(variant, label), (label, variant))
                cells += 1
        head, rows = tables["Every run of a load case", "Run"]
        runs = [label for label in labels if label not in units]
        self.assertEqual((head, len(rows)), (["Run"] + tags, len(runs)))
        self.assertEqual([row[0] for row in rows], [run_text(label, module.UNIT_TEXT) for label in runs])
        for row, label in zip(rows, runs):
            for variant, text in zip(variants, row[1:]):
                self.assertEqual(text, run_cell(variant, label), (label, variant))
                cells += 1
        factor = {(case["name"], bound, variant): case_factor(case, bound, fine[variant], unit, tolerance)[0]
                  for case in cases for bound in BOUNDS for variant in variants}
        for bound, title in zip(BOUNDS, ("Nominal load", "Highest load")):
            head, rows = tables[title, "Case"]
            self.assertEqual((head[3:], [row[0] for row in rows]), (tags, [case["name"].replace("_", " ") for case in cases]))
            for row, case in zip(rows, cases):
                self.assertEqual(row[1:3], [case["tier"], "run" if len(components(case, bound)) >= 2 else "scaled"])
                for variant, text in zip(variants, row[3:]):
                    value = factor[case["name"], bound, variant]
                    self.assertEqual(text, f"**{shown(value)}**" if value < 1 else shown(value), (case["name"], bound, variant))
                    cells += 1
        tiers = {}
        for case in cases:
            tiers.setdefault(case["tier"], []).append(case["name"])
        head, rows = tables["Highest load", "Tier"]
        self.assertEqual((head[2:], len(rows)), (tags, len(tiers) * len(BOUNDS)))
        smallest = {}
        for row, (tier, bound) in zip(rows, itertools.product(tiers, BOUNDS)):
            self.assertEqual(row[:2], [tier, {"nominal": "nominal", "max": "highest"}[bound]])
            for variant, text in zip(variants, row[2:]):
                value, name = min((factor[name, bound, variant], name) for name in tiers[tier])
                smallest[tier, bound, variant] = (value, name)
                self.assertEqual(text, f"{shown(value)} ({name.replace('_', ' ')})", (tier, bound, variant))
                cells += 1
        self.assertEqual(cells, 9 * (8 + 24 + 2 * 12 + 2 * len(tiers)))
        # The list the page starts with: both ends of each range, with the candidate and the case or the unit load.
        short = module.short_list(page)
        tag = dict(zip(variants, tags))
        for tier in tiers:
            if tier == "reference":
                continue
            ends = {variant: smallest[tier, "max", variant] for variant in variants}
            low, high = min(ends, key=lambda name: ends[name][0]), max(ends, key=lambda name: ends[name][0])
            self.assertIn(f"{tier} case at the highest load: from {shown(ends[low][0])} for {tag[low]} "
                          f"({ends[low][1].replace('_', ' ')}) to {shown(ends[high][0])} for {tag[high]} "
                          f"({ends[high][1].replace('_', ' ')}).", "\n".join(short))
        for other in ("t5_d40", "t3_d60"):
            ratios = {label: lowest(fine[other][label]) / lowest(fine[reference][label]) for label in units}
            low, high = min(ratios, key=ratios.get), max(ratios, key=ratios.get)
            self.assertIn(f"- Factors of {tag[other]} (", "\n".join(short))
            self.assertIn(f"as a multiple of those of {tag[reference]}: from {shown(ratios[low])} ({module.UNIT_TEXT[low]}) to "
                          f"{shown(ratios[high])} ({module.UNIT_TEXT[high]}).", "\n".join(short))
        # The table of runs and the flat plate: from the records and from the closed form, rounded once.
        head, rows = tables["What ran", "Candidate"]
        for row, variant in zip(rows, variants):
            pair = [table[variant, level] for level in LEVELS]
            first = [next(iter(runs.values())) for runs in pair]
            self.assertEqual(row, [tag[variant], " / ".join(f"{record['nodes']:,}" for record in first),
                                   " / ".join(f"{record['elements']:,}" for record in first),
                                   " / ".join(f"{record['min_element_quality_sicn']:.2g}" for record in first),
                                   " / ".join(f"{len(runs)} of {len(runs)}" for runs in pair),
                                   " / ".join(f"{sum(record['solve']['wall_s'] for record in runs.values()):.0f}" for runs in pair)])
        plate, material = read("results/plate-check.json"), plan["model"]["material"]
        head, rows = tables["Independent checks", "Sheet, mm"]
        self.assertEqual(len(rows), len(plate["rows"]))
        rule, over, met = plan["criteria"]["flat_plate"], [], {}
        for row, line in zip(rows, plate["rows"]):
            exact = (4 * math.pi ** 2 * material["E_MPa"] * line["t_mm"] ** 3 / (12 * (1 - material["nu"] ** 2))
                     / line["width_mm"] ** 2)
            # Every cell of the row. Found by the second reviewers: the node counts were compared with nothing.
            self.assertEqual(row, [f"{line['t_mm']:g}", f"{line['width_mm']:g}", f"{line['size_mm']:g}", line["level"],
                                   f"{line['nodes']:,}", shown(exact, 4), f"{line['factors'][0] / exact:.3f}"],
                             (line["t_mm"], line["level"]))
            over.append(line["factors"][0] / exact)
            if line["level"] == rule["at_level"]:
                met[line["t_mm"]] = abs(line["factors"][0] / exact - 1) <= rule["first_factor_within"]
        # The verdict under the table names the level of the plan, and the list gives both ends over the two levels.
        self.assertEqual((rule["at_level"], set(met.values())), ("fine", {True}))
        self.assertIn(f"The limit of the plan is {100 * rule['first_factor_within']:g} % at the {rule['at_level']} level. "
                      + " ".join(f"{t:g} mm sheet: met." for t in met), page)
        self.assertIn(f"The flat plate comes to {min(over):.3f} to {max(over):.3f} of its closed form (limit "
                      f"{100 * rule['first_factor_within']:g} % either way): met for every sheet thickness.", "\n".join(short))
        # How many runs ran, and with what: from the records and their stamp.
        total, stamp = sum(len(runs) for runs in table.values()), read("results/runs-coarse.json")["stamp"]
        self.assertEqual(total, 2 * len(variants) * len(labels))
        self.assertIn(f"- {total} runs with {stamp['solver']} on meshes from {stamp['mesher']}; 0 failed.", page)
        self.assertIn(f"- {total} of {total} planned runs ran.", "\n".join(short))
        every = [record["factors"] for runs in table.values() for record in runs.values()]
        self.assertIn(f"- Factors per run: {', '.join(str(n) for n in sorted({len(found) for found in every}))}. Runs with a "
                      f"factor that is not positive: {sum(min(found) <= 0 for found in every)}. Runs whose first factor is not "
                      f"the lowest: {sum(found[0] != min(found) for found in every)}.", page)
        # No load case has a factor below 1 in these runs; the page says so twice.
        self.assertEqual([key for key, value in factor.items() if value < 1], [])
        self.assertIn("- Load cases with a factor below 1: none, at the nominal or at the highest load.", "\n".join(short))
        self.assertIn("\n- Load cases with a factor below 1: none.\n", page)
        # What is left: a factor the solver printed exactly half-way between two numbers of three figures.
        held = [lowest(record) for variant in variants for record in fine[variant].values()]
        ties = sum(half_way(value) for value in held)
        self.assertEqual((half_way(2.345), half_way(1185.5), half_way(1125.0), half_way(113.2075)), (True, True, False, False))
        self.assertEqual([module.half_way(value) for value in (2.345, 1185.5, 1125.0, 113.2075)], [True, True, False, False])
        line = next(text for text in page.split("## What ran", 1)[1].split("\n## ", 1)[0].split("\n")
                    if text.startswith("- Numbers are rounded once."))
        self.assertIn(f"{ties} of the {len(held)} factors" if ties else f"None of the {len(held)} factors", line)
        self.assertEqual(line.count("printed as"), ties)
        readme = " ".join((STUDY / "README.md").read_text(encoding="utf-8").split())
        self.assertIn("Numbers are rounded once.", readme)
        self.assertIn("Numbers rounded twice.", readme.split("## Departures and additions", 1)[1].split("## Not done", 1)[0])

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
