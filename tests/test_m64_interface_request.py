"""Check the blank M64/60 request against the independent interface records."""
import csv
import json
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
SHEET = ROOT / "twins/m64-engine-system/metrology/interface-request.csv"


def read_json(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


class M64InterfaceRequestTests(unittest.TestCase):
    def test_all_required_fields_are_requested_once_per_interface(self):
        expected = {}
        for issue, slug in (
            ("526", "m64-engine-system-0001"),
            ("481", "intercooler-bracket-ti-f0"),
            ("529", "m64-60-piston-gallery-f0"),
        ):
            twin = read_json(f"catalog/twins/twin-993-{slug}.json")
            for interface in twin["interfaces"]:
                expected[issue, interface["interface_id"]] = interface["required_measurements"]

        mounts = read_json("twins/993-engine-mount-system-f0/interface-contract.json")
        for name, joint in mounts["interfaces"].items():
            expected["466", name] = [key for key, value in joint.items() if value is None]

        bracket = read_json(
            "parts/993-eng-intercooler-bracket-ti-f1-0001/evidence/engineering-screen.json"
        )
        metadata = {"id", "feature", "topology_evidence", "candidate_hardware", "status"}
        for feature in bracket["interfaces"]:
            expected["481", feature["id"]] = feature.keys() - metadata

        with SHEET.open(newline="", encoding="utf-8") as stream:
            reader = csv.DictReader(stream)
            self.assertEqual(reader.fieldnames, [
                "issue", "interface_id", "required_fields", "request", "part_ref",
                "host_ref", "source_ref", "limit_ref", "review_ref", "status",
            ])
            rows = list(reader)
        self.assertCountEqual([(r["issue"], r["interface_id"]) for r in rows], list(expected))
        for row in rows:
            key = row["issue"], row["interface_id"]
            with self.subTest(interface=key):
                self.assertCountEqual(row["required_fields"].split(), expected[key])
                self.assertTrue(row["request"].strip())
                self.assertEqual(row["status"], "missing_data")
                self.assertNotIn(None, row)
                for field in ("part_ref", "host_ref", "source_ref", "limit_ref", "review_ref"):
                    self.assertEqual(row[field], "")
