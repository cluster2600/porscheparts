"""Receipt and independent arithmetic checks for the C2 lap experiment."""
from hashlib import sha256
import json
import math
from pathlib import Path
import unittest

HERE = Path(__file__).resolve().parents[1] / "twins/964-chassis/cell-f3-20261216/mechanics/lap"
CAD = HERE / "cad"
R = json.loads((CAD / "result.json").read_bytes())
CASES = R["independent_translations_per_axis_mm"]


class Lap(unittest.TestCase):
    def test_receipts(self):
        self.assertEqual(R["step_sha256"], sha256((CAD/"lap-c2.step").read_bytes()).hexdigest())
        self.assertEqual(R["script_sha256"], sha256((HERE/"lap.py").read_bytes()).hexdigest())
        self.assertFalse(R["functional_geometry"] or R["manufacturing_release"])
        lower = json.loads((HERE.parent/"lower/cad/result.json").read_bytes())
        self.assertEqual(R["source_sha256"], lower["source_sha256"])
        self.assertEqual(set(CASES), {"0", "0.25"})

    def test_minimum_strokes(self):
        for key, case in CASES.items():
            d = float(key)
            stroke = case["strokes"]
            self.assertEqual(list(stroke), ["Lower", "Rail_L", "Rail_R", "Panel", "Upper"])
            self.assertEqual([s["min_mm"] for s in stroke.values()], [3, 1-d, 1-d, 1-2*d, 3-d])
            self.assertEqual([s["objects"] for s in stroke.values()], [18, 18, 19, 20, 21])
            self.assertTrue(all(s["endpoint_above_obstacles_mm"] > 0 for s in stroke.values()))

    def test_projections_and_separations(self):
        for key, case in CASES.items():
            d = float(key)
            gaps = case["static_gaps_mm"]
            for side in ("L", "R"):
                rail, web = "Rail_"+side, "Side_"+side
                self.assertEqual(case["projected_areas_per_rail_mm2"][side],
                                 dict(to_panel=(1367-2*d)*(16-2*d), to_web=1367*12))
                for part in (rail, "Panel"):
                    for fixed in (web, "Front", "Rear"):
                        self.assertEqual(gaps[part][fixed], 1-d)
                    self.assertGreater(gaps[part]["nearest_service"], 77)
                self.assertEqual(gaps[rail]["Panel"], 1-2*d)
            self.assertEqual(gaps["Panel"]["Rod"], 335-21-297-d)
            self.assertEqual(gaps["Panel"]["Cover"], 446-297-d)

    def test_obstructions(self):
        blocked = R["blocked_overlap_mm3"]
        opening = 240*266 - (4-math.pi)*12**2
        self.assertEqual(blocked["panel_offset_y_2"], 1367*3)
        for side in ("L", "R"):
            self.assertEqual(blocked["panel_offset_z_minus_2_"+side], 1367*16)
            self.assertEqual(blocked["lower_still_present_"+side], 1359*(136-122)*(291-281))
        for name in ("original_gauge_to_panel", "lower_lift_after_panel"):
            self.assertEqual(blocked[name], 1359*272*3)
        self.assertAlmostEqual(blocked["panel_insertion_after_cover"], (1367*276-opening)*18, places=5)
        self.assertAlmostEqual(blocked["upper_lift_after_cover"], (1359*272-opening)*18, places=5)


if __name__ == "__main__":
    unittest.main()
