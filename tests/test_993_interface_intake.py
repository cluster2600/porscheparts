"""Keep the public F2 request aligned with each independent twin interface."""
import csv
import json
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
SHEET = ROOT / "docs/993/interface-intake-v1.csv"
TWINS = {
    "527": "door-opener-lever-alsi10mg",
    "528": "headlamp-spring-hook-alsi10mg",
    "530": "oval-exhaust-tip-in625",
}


class InterfaceIntakeTests(unittest.TestCase):
    def test_blank_request_covers_each_twin_requirement_once(self):
        expected = []
        for issue, slug in TWINS.items():
            twin = json.loads((ROOT / f"catalog/twins/twin-993-{slug}-f0.json").read_text())
            self.assertEqual(len(twin["interfaces"]), 3, slug)
            for interface in twin["interfaces"]:
                # The v1 intake has no independent pass for any of these nine
                # interfaces. Preserve partial evidence and failed observations.
                with self.subTest(issue=issue, interface=interface["interface_id"]):
                    self.assertNotEqual(interface["status"], "passed",
                                        "A pass needs an independent verdict beyond the v1 intake")
                for field in interface["required_measurements"]:
                    expected.append((issue, interface["interface_id"], field))
        with SHEET.open(newline="", encoding="utf-8") as stream:
            reader = csv.DictReader(stream)
            self.assertEqual(reader.fieldnames, [
                "issue", "interface_id", "required_measurement", "request", "part_ref",
                "host_ref", "source_ref", "limit_ref", "review_ref", "status",
            ])
            rows = list(reader)
        self.assertCountEqual([(r["issue"], r["interface_id"], r["required_measurement"]) for r in rows],
                              expected)
        for row in rows:
            with self.subTest(field=row["required_measurement"]):
                self.assertTrue(row["request"].strip())
                self.assertEqual(row["status"], "missing_data")
                for field in ("part_ref", "host_ref", "source_ref", "limit_ref", "review_ref"):
                    self.assertEqual(row[field], "")
                self.assertNotIn(None, row)

    def test_exhaust_comparison_only_shares_the_drawn_assumptions(self):
        def screen(route, name):
            path = ROOT / f"parts/993-exh-oval-tip-{route}-0001/evidence/engineering-screen{name}.json"
            return json.loads(path.read_text())

        nickel = screen("in625-f0", "")
        titanium = screen("ti-f1", "-ti64")
        self.assertNotEqual(nickel["part_id"], titanium["part_id"])
        for record in (nickel, titanium):
            geometry = record["geometry_authority"]
            self.assertEqual(geometry["published"], ["commercial outlet envelope 120 x 85 mm"])
            for assumption in ("66 mm round outer inlet", "56.6 mm round flow inlet", "120 mm axial length"):
                self.assertIn(assumption, geometry["hypotheses"])
            self.assertIs(record["release_authorized"], False)
