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
    def test_retaining_studs_have_a_count_but_no_measured_pattern_or_envelope(self):
        facts = read_json("catalog/reference/993-turbo-research-20261002/engine-facts.json")
        source = {r["id"]: r["value"] for r in facts["records"]}
        bom = read_json("twins/m64-engine-system/bom/m64-bom-v1.json")
        parts = {p["bom_id_local"]: p for p in bom["parts"]}
        self.assertEqual(parts["M64B-HD-001"]["part_number"], source["ENGINE-D113"])
        self.assertEqual(parts["M64B-HD-001"]["quantity"], 6)  # PET 103-00, position 1
        for line, ref in (("VT-001", "D114"), ("VT-002", "D115"), ("VT-003", "D116"), ("FG-001", "D118")):
            part = parts["M64B-" + line]
            self.assertEqual(f"{part['part_number']}; quantity {part['quantity']}", source["ENGINE-" + ref])
        stud = parts["M64B-FG-001"]
        self.assertEqual(stud["evidence"]["dims"], "missing")
        self.assertEqual(stud["evidence"]["interfaces"], "missing")

        twin = read_json("catalog/twins/twin-993-m64-engine-system-0001.json")
        joint = next(i for i in twin["interfaces"] if i["interface_id"] == "IF_HEAD_BASE_LEFT")
        self.assertIn("head_retaining_stud_axes", joint["required_measurements"])
        self.assertNotIn("entraxe_goujons_M8_reel", joint["required_measurements"])
        scene = read_json("twins/omniverse-engine-assembly/assembly-engine-v1.json")
        marker, = (item for zone in scene["zones"] for item in zone["items"]
                   if stud["bom_id_local"] in item["bom_lines"])
        self.assertEqual(marker["asset_kind"], "envelope_unknown")

    def test_all_required_fields_are_requested_once_per_interface(self):
        expected = {}
        for issue, slug in (
            ("526", "m64-engine-system-0001"),
            ("481", "intercooler-bracket-ti-f0"),
            ("529", "m64-60-piston-gallery-f0"),
        ):
            twin = read_json(f"catalog/twins/twin-993-{slug}.json")
            for interface in twin["interfaces"]:
                self.assertNotEqual(interface["status"], "passed",
                                    f"{issue}/{interface['interface_id']} lacks an independent verdict")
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
