"""Independent arithmetic and receipt checks for the packaged C2 experiment."""
import hashlib
import json
import math
from pathlib import Path
import unittest

HERE = Path(__file__).resolve().parents[1] / "twins/964-chassis/cell-f3-20261216/mechanics/lower"
CAD = HERE / "cad"
R = json.loads((CAD / "result.json").read_bytes())


class F3Lower(unittest.TestCase):
    def test_receipts(self):
        self.assertEqual(R["script_sha256"], hashlib.sha256((HERE / "lower.py").read_bytes()).hexdigest())
        self.assertEqual(sorted(R["output_sha256"]), ["cell-lower-c2.step", "gauges.step"])
        for name, digest in R["output_sha256"].items():
            self.assertEqual(hashlib.sha256((CAD / name).read_bytes()).hexdigest(), digest)
        baseline = json.loads((HERE.parents[1]/"clearance.json").read_bytes())["sha256"]
        self.assertEqual(set(R["source_sha256"]), {"cell.step","drive_c2.step","services.step","tools.step"})
        for name, digest in R["source_sha256"].items():
            self.assertEqual(baseline[name], digest)
        self.assertFalse(R["manufacturing_release"])
        self.assertFalse(R["functional_geometry"])
        self.assertEqual(R["cell_solids"], 21)

    def test_contacts(self):
        self.assertEqual(R["divider_z_mm"], [294, 297])
        self.assertEqual(R["clear_height_above_floor_mm"], 294 - 197)
        faces = {"Side_L": 1369*3, "Side_R": 1369*3, "Front": 278*3, "Rear": 278*3}
        self.assertEqual(R["ideal_edge_contacts_mm2"], faces)
        for key in ("divider_insertion_without_gauges", "divider_in_complete_cell"):
            self.assertEqual(R["checks"][key]["contacts"], sorted(faces))
            self.assertEqual(R["checks"][key]["gap_mm"], 0)
        self.assertEqual(R["checks"]["divider_to_c2_drive"]["gap_mm"], 335 - 21 - 297)
        self.assertGreater(R["checks"]["divider_to_ducts"]["gap_mm"], 0)

    def test_lifts(self):
        self.assertGreater(R["minimum_lift_endpoint_above_obstacles_mm"], 0)
        for name, count in (("lower_lift_before_divider", 18), ("upper_lift_before_lid", 19)):
            result = R["checks"][name]
            self.assertEqual(result["count"], count)
            self.assertEqual(result["gap_mm"], 139 - 136)
            self.assertEqual(result["contacts"], [])

    def test_blocked_controls(self):
        volumes = R["blocked_overlap_mm3"]
        gauge_area = (1813 - 454) * 2 * 136
        lid_hole = 240 * 266 - (4 - math.pi) * 12**2
        self.assertAlmostEqual(volumes["upper_lift_after_lid"], (gauge_area - lid_hole) * 18, places=5)
        self.assertEqual(volumes["old_gauge_in_divider"], gauge_area * 3)
        self.assertEqual(volumes["lower_lift_after_divider"], gauge_area * 3)
        self.assertEqual(volumes["panel_offset_y_025"], (1818 - 449) * .25 * 3)


if __name__ == "__main__":
    unittest.main()
