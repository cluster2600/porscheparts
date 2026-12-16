"""Independent inputs for the F3 packaging study."""
import importlib.util
import json
import math
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch


CHASSIS = Path(__file__).resolve().parents[1] / "twins/964-chassis"
FOLDER = CHASSIS / "cell-f3-20261216"
SPEC = importlib.util.spec_from_file_location("f3_interfaces", FOLDER / "interfaces.py")
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class F3InterfacesTests(unittest.TestCase):
    def test_checked_report_and_exit_code_for_physical_use(self):
        result = MODULE.audit()
        self.assertEqual(result, json.loads((FOLDER / "interfaces.json").read_text()))
        self.assertEqual(result["gauge"]["endpoints_mm"], [[1200, -625, 610], [1200, 625, 610]])
        self.assertIsNone(result["gauge"]["vehicle_width_delta_mm"])
        self.assertEqual(result["front_side_member_span_ranges_mm"]["gap_between_printed_ranges"], 58.5)
        self.assertFalse(result["functional_geometry_admitted"])
        self.assertIsNone(result["source_to_scan_transform"])
        run = subprocess.run([sys.executable, str(FOLDER / "interfaces.py"), "--require-registration"],
                             text=True, capture_output=True, timeout=15)
        self.assertEqual(run.returncode, 1)
        self.assertIn("No qualified source-to-scan registration", run.stderr)

    def test_distances_do_not_discriminate_mirror(self):
        # Independent source plane 8x + 963z = 155605.
        distances = MODULE.audit()["Mi_bolt_heads_source_only"]["reflection_displacement_mm"]
        x, y, z = 2604, 320, 542
        factor = 2 * (8*x + 963*z - 155605) / (8**2 + 963**2)
        mirror = (x - factor*8, y, z - factor*963)
        self.assertAlmostEqual(math.dist((x, y, z), mirror), distances["I"], places=6)
        for side in (-1, 1):
            for vertex in [(-652, side*306, 167), (1274, side*218, 151)]:
                self.assertAlmostEqual(math.dist(vertex, (x, y, z)), math.dist(vertex, mirror))

    def test_wrong_contact_state_and_modified_source_are_rejected(self):
        folder = CHASSIS / "body-contact-alternatives-20261106"
        mi = json.loads((CHASSIS / "owner-frame-data-20261105/source-data.json").read_text())["mi"]
        correction = json.loads((folder / "mi-b-width-correction.json").read_text())
        pattern = json.loads((folder / "nominal-bh.json").read_text())
        height = next(p for p in mi["points"] if p["point_id"] == "H")["height_above_printed_datum_line"]
        height["bolt_head"] = height["frame_surface_parts_removed"]
        with self.assertRaisesRegex(ValueError, "pattern mismatch"):
            MODULE.head_checks(mi, correction, pattern)
        with patch.object(Path, "read_bytes", return_value=b"{}"):
            with self.assertRaisesRegex(ValueError, "changed interface evidence"):
                MODULE.audit()
