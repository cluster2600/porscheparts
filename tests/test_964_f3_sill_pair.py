"""Independent geometry calculations on the two retained sill insert checks."""
from hashlib import sha256
import json
import math
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
STUDY = ROOT / "twins/964-chassis/cell-f3-20261216"
REPORT = json.loads((STUDY / "mechanics/sill_pair.json").read_text())


class SillPairTests(unittest.TestCase):
    def test_inputs_and_receipt(self):
        for path in [ROOT / "parts/964-central-cell-f3/derived/cell.step",
                     STUDY / "cad/tools.step", STUDY / "cad/sill-pair.step",
                     STUDY / "check_step.py", STUDY / "mechanics/sill_pair.py"]:
            self.assertEqual(REPORT["sha256"][path.name], sha256(path.read_bytes()).hexdigest())
        self.assertEqual(set(REPORT["fixed"]), {"Floor", "Platen", "Sill_L", "Sill_R"})
        self.assertFalse(REPORT["complete_mould"])
        self.assertFalse(REPORT["manufacturing_authorised"])

    def test_profile_and_assembly_order(self):
        # Each R54 fillet consumes r tan(turn / 2) on both adjoining lines.
        a, b = math.atan2(357, 60), math.atan2(382, 160)
        u, v = 54 * math.tan(a/2), 54 * math.tan(b/2)
        lengths = [150-u, 54*a, math.hypot(60, 357)-2*u, 54*a, 1020-u-v,
                   54*b, math.hypot(160, 382)-2*v, 54*b, 170-v]
        for side, sign in (("L", 1), ("R", -1)):
            case = REPORT["sides"][side]
            areas = case["contact_areas_front_to_rear_mm2"]
            self.assertEqual(len(areas), 9)
            for length, area in zip(lengths, areas):
                self.assertAlmostEqual(155 * length, area, delta=0.0001)
            self.assertAlmostEqual(sum(areas), case["total_mm2"], places=5)
            self.assertLess(abs(case["common_volume_mm3"]), 1e-5)
            self.assertAlmostEqual(case["reverse_0_25_mm_overlap_mm3"], 1560*155*0.25, delta=0.001)
            self.assertGreater(case["installed_roof_overlap_mm3"], 0)
            self.assertEqual(case["pull_mm"], [0, sign*200, 40])
            self.assertEqual(case["envelope"]["touches"], 1)
            self.assertEqual(case["envelope"]["closest"][1], "Sill_" + side)
            self.assertGreaterEqual(case["final"]["minimum_mm"], 200-155)
        self.assertEqual(REPORT["envelope_pair"]["minimum_mm"], 2*632)
