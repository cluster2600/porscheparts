"""Synthetic checks for the 935 bearing seat screening study."""
from importlib.util import find_spec
from pathlib import Path
import sys
import unittest

SOURCE = Path(__file__).resolve().parents[1]/"twins/935-horizontal-fan-cad-twin/source/component_review"
sys.path.insert(0, str(SOURCE))
try:
    import bearing_fit as b
finally:
    sys.path.pop(0)


class BearingStudy(unittest.TestCase):
    def test_two_small_bores_break_through_retainer_drillings(self):
        for name in ("6810", "6910"):
            row = b.delta(name)
            self.assertAlmostEqual(row["screw_hole_radial_ligament_mm"], -.51)
            self.assertLess(row["journal_radius_change_mm"], 0)
            self.assertFalse(row["accepted"])
        self.assertFalse(b.delta("6810")["outer_shoulder_below_max"])
        self.assertAlmostEqual(b.delta("6910")["available_minus_width_mm"], -2.35)

    def test_closest_candidate_still_requires_new_shoulders_and_seats(self):
        row = b.delta("6811P6")
        self.assertAlmostEqual(row["journal_radius_change_mm"], .82)
        self.assertAlmostEqual(row["housing_radius_change_mm"], 1.2)
        self.assertAlmostEqual(row["available_minus_width_mm"], .65)
        self.assertFalse(row["inner_shoulder_in_range"])
        self.assertFalse(row["accepted"])

    @unittest.skipUnless(find_spec("manifold3d"), "Manifold")
    def test_radial_coverage_distinguishes_an_interrupted_journal(self):
        import manifold3d as m
        whole = b.tube(3, 4, 0, 6)
        half = whole ^ m.Manifold.cube((10, 20, 8)).translate([0, -10, 0])
        self.assertAlmostEqual(b.coverage(half, 2, 3.1, 3.9), .5)
        self.assertAlmostEqual(b.coverage(whole, 2, 3.1, 3.9), 1.)
        self.assertAlmostEqual(b.volume(whole, b.tube(4, 5, 1, 2)), 0)
        self.assertGreater(b.volume(whole, b.tube(3.9, 5, 1, 2)), 1)
