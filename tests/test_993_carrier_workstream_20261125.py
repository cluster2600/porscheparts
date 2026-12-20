"""Carrier workstream of 2026-11-25 (issues #751-#756, #758): each evidence JSON regenerates byte for byte
from its script, the part stays concept and safety_critical, and decision 0025 sets conditions for future review."""
from __future__ import annotations

import json
import re
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PART = ROOT / "parts/993-eng-carrier-0001"
SOURCE = PART / "source/workstream-20261125"
EVIDENCE = PART / "evidence"
DECISION = ROOT / "docs/decisions/0025-engine-carrier-additive-manufacturing-admissibility.md"

GENERATED = {
    "step751_load_cases.py": "load-case-derivation.json",
    "step752_acceptance_criteria.py": "acceptance-criteria.json",
    "step753_measurement_blocker.py": "measurement-blocker.json",
    "step754_material_process.py": "material-process-screening.json",
    "step755_fea_framework.py": "fea-framework.json",
}
WRITTEN = ["engineering-review-pathway.md", "review-dossier-template.md", "workstream-summary.md"]


class WorkstreamEvidence(unittest.TestCase):
    def test_each_json_regenerates_identically(self):
        for script, output in GENERATED.items():
            with self.subTest(script=script):
                run = subprocess.run(
                    [sys.executable, str(SOURCE / script), "--check", "--out", str(EVIDENCE / output)],
                    cwd=ROOT, capture_output=True, text=True, check=False,
                )
                self.assertEqual(run.returncode, 0, run.stdout + run.stderr)

    def test_records_name_their_generator_and_keep_the_part_concept(self):
        for script, output in GENERATED.items():
            with self.subTest(output=output):
                data = json.loads((EVIDENCE / output).read_text(encoding="utf-8"))
                self.assertEqual(data["generated_by"], (SOURCE / script).relative_to(ROOT).as_posix())
                self.assertEqual(data["catalogue_status"], "concept")
                self.assertEqual(data["safety_class"], "safety_critical")
        record = json.loads((ROOT / "catalog/parts/993-eng-carrier-0001.json").read_text(encoding="utf-8"))
        self.assertEqual(record["validation"]["status"], "concept")
        self.assertEqual(record["classification"]["safety_class"], "safety_critical")
        self.assertEqual(record["manufacturing"]["preferred_process"], "undecided")

    def test_loads_follow_the_turbo_mass_bound(self):
        loads = json.loads((EVIDENCE / "load-case-derivation.json").read_text(encoding="utf-8"))
        self.assertEqual(loads["engine_mass"]["min_kg"]["value"], 195.0)
        self.assertEqual(loads["engine_mass"]["max_kg"]["value"], 268.0)
        plan = json.loads((EVIDENCE / "fea-framework.json").read_text(encoding="utf-8"))
        self.assertEqual(plan["status"], "proposed_not_run")
        self.assertFalse(plan["execution"]["run"])
        vertical = next(c for c in loads["load_cases"] if c["name"] == "vertical_bad_road")
        planned = next(c for c in plan["analysis_cases"] if c["name"] == "static_vertical_bad_road")
        self.assertEqual(planned["loads"][0]["nominal_n"], vertical["load_n_nominal"])

    def test_decision_0025_accepts_conditions_for_future_review(self):
        text = DECISION.read_text(encoding="utf-8")
        status = text.split("## Status", 1)[1].split("##", 1)[0]
        self.assertIn("**Accepted**", status)
        self.assertIn("future review", status)
        self.assertEqual(re.findall(r"^(\d+)\. \*\*", text, re.MULTILINE), list("12345678"))
        self.assertFalse(list((ROOT / "docs/decisions").glob("0024-engine-carrier-additive*")))

    def test_no_host_paths_or_crawler_addresses(self):
        files = [EVIDENCE / name for name in [*GENERATED.values(), *WRITTEN]]
        files += sorted(SOURCE.glob("*.py")) + [DECISION]
        for path in files:
            with self.subTest(path=path.name):
                text = path.read_text(encoding="utf-8")
                self.assertIsNone(re.search(r"/home/|/mnt/[a-z]/|workers\.dev|k33-twin", text))

    def test_no_release_language(self):
        claims = re.compile(r"\b(is|are) (safe|qualified|validated|released|fitted)\b", re.IGNORECASE)
        for name in [*GENERATED.values(), *WRITTEN]:
            with self.subTest(name=name):
                self.assertIsNone(claims.search((EVIDENCE / name).read_text(encoding="utf-8")))


if __name__ == "__main__":
    unittest.main()
