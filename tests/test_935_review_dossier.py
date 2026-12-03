"""Tests of the 935 head twin's evidence dossier for an independent reviewer (#709).

The dossier lists receipts and holds no verdict. These tests read the committed files and synthetic
inputs only, and import the standard library only.
"""

import ast
import contextlib
import hashlib
import importlib.util
import io
import json
import re
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TWIN = ROOT / "twins" / "935-cylinder-head-cad-twin"
GENERATOR = TWIN / "source" / "review_dossier.py"
DOSSIER = TWIN / "params" / "review-dossier.json"

spec = importlib.util.spec_from_file_location("review_dossier_935", GENERATOR)
rd = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rd)

VERDICTS = ["passed", "failed", "blocked", "unknown"]
# the claims issue #709 names, and the steps of the tracking issue #710
ISSUE_CLAIMS = {"scale", "interfaces", "hidden geometry", "valve train", "thermal correlation", "stress", "fatigue", "build"}
TRACKED_STEPS = {f"#{n}" for n in range(692, 709)}
REGENERATE = "stale dossier: rerun python3 twins/935-cylinder-head-cad-twin/source/review_dossier.py"


def sha256(rel):
    return hashlib.sha256((ROOT / rel).read_bytes()).hexdigest()


class CommittedDossierTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text = DOSSIER.read_text(encoding="utf-8")
        cls.dossier = json.loads(cls.text)
        cls.rows = {row["id"]: row for row in cls.dossier["rows"]}
        cls.register = {item["id"]: item for item in json.loads((TWIN / "hypotheses.json").read_text())["items"]}

    def test_the_dossier_regenerates_byte_identically_from_the_committed_records(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "review-dossier.json"
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(rd.main(["--out", str(out)]), 0)
            self.assertEqual(out.read_text(encoding="utf-8"), self.text, REGENERATE)

    def test_every_hash_matches_the_current_file(self):
        self.assertEqual(self.dossier["readme"]["sha256"], sha256(self.dossier["readme"]["file"]), REGENERATE)
        self.assertEqual(self.dossier["register"]["sha256"], sha256(self.dossier["register"]["file"]), REGENERATE)
        for row in self.dossier["rows"]:
            self.assertTrue(row["records"], row["id"])
            for entry in row["records"] + row["rules"]:
                self.assertEqual(entry["sha256"], sha256(entry["file"]), f"{row['id']}: {entry['file']}")
            for pin in row["pins_held_by_the_records"]:
                self.assertEqual(pin["current_sha256"], sha256(pin["file"]), f"{row['id']}: {pin['in']}")
                self.assertEqual(pin["matches"], pin["current_sha256"] == pin["recorded_sha256"], pin["in"])

    def test_every_hypothesis_id_exists_in_the_register(self):
        self.assertEqual(self.dossier["register"]["ids"], list(self.register))
        for row in self.dossier["rows"]:
            for hyp in row["hypotheses"]:
                self.assertIn(hyp["id"], self.register, row["id"])
                self.assertEqual(hyp["register_status"], self.register[hyp["id"]]["status"])
                self.assertEqual(hyp["retire_with"], self.register[hyp["id"]]["retire_with"])
                self.assertTrue(hyp["cited_in"], hyp["id"])
                self.assertGreaterEqual(hyp["citations"], len(hyp["cited_in"]))
                for cite in hyp["cited_in"]:
                    self.assertTrue((ROOT / cite["source"].split("#")[0]).is_file(), cite["source"])
            # a name the register does not hold is shown beside the row, never attributed to an entry
            for stray in row["hypothesis_names_not_in_register"]:
                self.assertNotIn(stray["as"], self.register, row["id"])

    def test_no_row_carries_a_verdict(self):
        self.assertEqual(self.dossier["verdict_values"], VERDICTS)
        for row in self.dossier["rows"]:
            self.assertIsNone(row["reviewer_verdict"], row["id"])
            self.assertIsNone(row["reviewer_note"], row["id"])
            self.assertEqual(row["reviewer_verdict_allowed"], VERDICTS, row["id"])
        self.assertIn("holds no verdict", self.dossier["what_this_is"])
        self.assertIn("not a manufacturing or engine-use release", self.dossier["not_a_release"])

    def test_every_claim_the_issue_names_has_a_row(self):
        named = [row["named_in_issue_709"] for row in self.dossier["rows"] if row["named_in_issue_709"]]
        self.assertEqual(sorted(named), sorted(ISSUE_CLAIMS))
        self.assertEqual({row["issue"] for row in self.dossier["rows"]} - {None}, TRACKED_STEPS)
        for row in self.dossier["rows"]:
            claim = row["claim"]
            self.assertTrue(claim["readme_ledger"] or claim["readme_text"], row["id"])
            self.assertTrue(claim["records"], row["id"])

    def test_readme_quotes_are_in_the_readme(self):
        readme = " ".join((TWIN / "README.md").read_text(encoding="utf-8").split())
        ledger = rd.readme_ledger((TWIN / "README.md").read_text(encoding="utf-8"))
        for row in self.dossier["rows"]:
            for quoted in row["claim"]["readme_text"]:
                self.assertIn(" ".join(quoted["text"].split()), readme, row["id"])
            for entry in row["claim"]["readme_ledger"]:
                self.assertEqual(entry["state"], ledger[entry["phase"]]["State"], entry["phase"])
        # every ledger row of the README is either quoted by a claim row or listed outside them
        quoted = {e["phase"] for row in self.dossier["rows"] for e in row["claim"]["readme_ledger"]}
        outside = {e["phase"] for e in self.dossier["ledger_phases_outside_the_rows"]}
        self.assertEqual(quoted | outside, set(ledger))
        self.assertFalse(quoted & outside)

    def test_a_rule_says_when_it_was_committed_or_says_that_the_records_do_not(self):
        for row in self.dossier["rows"]:
            if not row["rules"]:
                self.assertIn("rules_note", row)
            for rule in row["rules"]:
                if rule["committed_before_the_result"] is None:
                    self.assertIn("why_null", rule)
                if rule["commit_named_by_the_records"] is None:
                    self.assertIn("why_no_commit", rule)
                else:
                    self.assertRegex(rule["commit_named_by_the_records"], r"^[0-9a-f]{7,40}$")
        # the stress rules name the commit the stress record gives
        for rule in self.rows["stress"]["rules"]:
            self.assertEqual(rule["commit_named_by_the_records"], "8597675c")

    def test_the_build_row_waits_for_the_fixed_solid_series_until_it_is_on_this_branch(self):
        build = self.rows["build"]
        pending = [b for b in build["open_blockers"] if b["named"] == "#706 fixed-solid series pending"]
        on_branch = (TWIN / "params" / "build-sim-fixed-solid-rule.json").exists()
        self.assertEqual(len(pending), 0 if on_branch else 1)
        files = {entry["file"] for entry in build["records"]}
        rules = {entry["file"] for entry in build["rules"]}
        for name in ("build-sim.json", "build-sim-dolfinx.json"):
            self.assertIn(f"twins/935-cylinder-head-cad-twin/params/{name}", files)
        self.assertIn("twins/935-cylinder-head-cad-twin/params/build-sim-convergence-rule.json", rules)
        self.assertFalse(files & rules)
        # the cell-size verdicts are quoted from the record, not re-worded
        verdicts = {q["source"].split("#")[1]: q["value"] for q in build["record_says"] if q["source"].endswith(".verdict")}
        record = json.loads((TWIN / "params" / "build-sim-dolfinx.json").read_text())
        for name, row in record["cell_size_rows"]["rows"].items():
            self.assertEqual(verdicts[f"cell_size_rows.rows.{name}.verdict"], row["verdict"])
        # once the fixed-solid rule is here, each of its rows is quoted, and a null verdict names its missing levels
        if on_branch:
            self.assertIn("twins/935-cylinder-head-cad-twin/params/build-sim-fixed-solid-rule.json", rules)
            for name, row in record["fixed_solid_rows"]["rows"].items():
                self.assertEqual(verdicts[f"fixed_solid_rows.rows.{name}.verdict"], row["verdict"])
                named = [b for b in build["open_blockers"] if b["source"].endswith(f"fixed_solid_rows.rows.{name}")]
                if row["verdict"] is None:
                    self.assertEqual(len(named), 1, name)
                    self.assertEqual(named[0]["record_value"]["missing"], row["missing"])
                    for level in row["missing"]:
                        self.assertIn(level, named[0]["named"])
                else:
                    self.assertEqual(named, [], name)

    def test_the_readme_points_to_the_dossier_and_keeps_its_status_line(self):
        readme = (TWIN / "README.md").read_text(encoding="utf-8")
        self.assertIn("](params/review-dossier.json)", readme)
        self.assertIn("](source/review_dossier.py)", readme)
        self.assertIn("**The dossier holds no verdict.**", readme)
        flat = " ".join(readme.split())
        self.assertIn("engine use and metal manufacture stay prohibited", flat)
        self.assertTrue(self.dossier["readme"]["status_line"].startswith(
            "**Study twin. Not measured, not functional, not released.**"))
        self.assertEqual(self.dossier["readme"]["status_line"], rd.readme_status_line(readme))

    def test_the_dossier_stays_small(self):
        self.assertLess(DOSSIER.stat().st_size, 1 << 20)


class GeneratorTests(unittest.TestCase):
    DOC = {"a": {"b": [{"id": "x", "v": 1}, {"id": "y", "v": 2}]}, "c.d": 3}

    def select(self, selector):
        return rd.apply(self.DOC, rd.parse_selector(selector), selector)

    def test_selectors_read_exactly_what_they_name(self):
        self.assertEqual(self.select("a.b[id=y].v"), 2)
        self.assertEqual(self.select("a.b[*].id"), ["x", "y"])
        self.assertEqual(self.select("a.b[0]"), {"id": "x", "v": 1})
        self.assertEqual(self.select('["c.d"]'), 3)
        self.assertEqual(self.select("*"), self.DOC)

    def test_a_missing_or_ambiguous_reference_stops_the_generator(self):
        for selector in ("a.c", "a.b[2]", "a.b[id=z].v", "c.d"):
            with self.assertRaises(rd.DossierError, msg=selector):
                self.select(selector)
        reader = rd.Reader(ROOT)
        with self.assertRaises(rd.DossierError):
            rd.quote(reader, rd.t("params/scale-check.json#no_such_key"))
        with self.assertRaises(rd.DossierError):
            rd.quote(reader, rd.t("params/no-such-record.json#claims"))
        with self.assertRaises(rd.DossierError):
            rd.readme_quote("one sentence. one sentence.", "one sentence.")
        with self.assertRaises(rd.DossierError):
            rd.readme_quote("a text", "a sentence the text does not hold")

    def test_hypothesis_mentions_expand_ranges_and_ignore_lookalikes(self):
        found = sorted({n for n, _ in rd.mentions("rules for H21 to H26, and H05-valve-seats-guides")})
        self.assertEqual(found, [5, 21, 22, 23, 24, 25, 26])
        self.assertEqual(list(rd.mentions("SHA256, H100, CH12 and H5")), [])

    def test_walk_writes_selectors_the_parser_reads_back(self):
        for selector, _key, value in rd.walk(self.DOC):
            if selector:
                self.assertEqual(self.select(selector), value, selector)

    def test_the_generator_imports_the_standard_library_only(self):
        imported = set()
        for node in ast.walk(ast.parse(GENERATOR.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Import):
                imported |= {a.name.split(".")[0] for a in node.names}
            elif isinstance(node, ast.ImportFrom):
                imported.add((node.module or "").split(".")[0])
        self.assertLessEqual(imported, {"__future__", "argparse", "hashlib", "json", "re", "sys", "pathlib"})

    def test_no_row_specification_names_a_verdict(self):
        source = GENERATOR.read_text(encoding="utf-8")
        self.assertIsNone(re.search(r'"reviewer_verdict":\s*"', source))
        for spec in rd.ROWS:
            self.assertNotIn("reviewer_verdict", spec)


if __name__ == "__main__":
    unittest.main()
