"""Small controls for the fixed-geometry carrier sensitivity diagnostic."""

import os
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

try:
    import numpy as np
except ImportError:
    np = None

SOURCE = (
    Path(__file__).resolve().parents[1]
    / "parts/993-eng-carrier-0001/source/h11-recovery-20261216"
)


@unittest.skipIf(np is None, "NumPy required for the design screen")
class DesignScreen(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with (
            patch.object(sys, "path", [str(SOURCE), *sys.path]),
            patch.dict(os.environ),
        ):
            import design_screen as screen

            import design_overlap as overlap

            cls.screen = screen
            cls.overlap = overlap

    def test_low_volume_intersection_uses_each_fine_parent(self):
        coarse = np.array([0.25, 1.0, 0.0])
        fine = np.array([0.5, 0.0, 1.0, 1.0, 0.5, 1.0])
        extra = np.array([1, 0, 0], dtype=np.int64)
        shared = self.overlap.intersect(coarse, fine, extra)
        np.testing.assert_array_equal(shared, [0.25, 0.0, 0.0, 1.0, 0.25, 0.25])
        with self.assertRaisesRegex(ValueError, "parent"):
            self.overlap.intersect(coarse, fine, np.array([1, -1, 0]))

    def test_conjugate_displacement_includes_all_load_components(self):
        force = np.array([3.0, 4.0])
        motion = np.array([2.0, 1.0])
        a = self.screen.response(force, motion, 4)
        self.assertEqual(a["compliance_fTu_Nmm"], 10.0)
        self.assertEqual(a["generalized_displacement_mm"], 2.5)
        self.assertEqual(a["generalized_compliance_mm_per_N"], 0.625)
        self.assertEqual(a["generalized_stiffness_N_per_mm"], 1.6)
        b = self.screen.response(2 * force, 2 * motion, 8)
        self.assertEqual(b["generalized_stiffness_N_per_mm"], 1.6)
        with self.assertRaises(ValueError):
            self.screen.response(-force, motion, 4)

    def test_minimax_volume_cutoff_and_ties(self):
        # The first and last cells are weakly loaded in just one case.
        volume = np.array([1.0, 3.0, 6.0, 10.0])
        density = {
            "gravity": np.array([50.0, 1.0, 1.0, 0.0]),
            "combined": np.array([0.0, 1.0, 1.0, 5.0]),
        }
        totals, score = self.screen.normalized_score(volume, density)
        v, cap = self.screen.low_volume(volume, score, np.argsort(score), 0.1)
        np.testing.assert_allclose(v, [0.0, 2.0 / 3.0, 4.0 / 3.0, 0.0])
        self.assertAlmostEqual(cap, 20.0 / 59.0)
        stats = self.screen.summary(v, 20.0, density, totals)
        self.assertAlmostEqual(stats["mass_kg"], 2.0 * 4420e-9)
        self.assertAlmostEqual(stats["energy_share"]["gravity"], 2.0 / 59.0)
        self.assertAlmostEqual(stats["energy_share"]["combined"], 2.0 / 59.0)
        _, scaled = self.screen.normalized_score(
            volume, dict(density, combined=density["combined"] * 3)
        )
        np.testing.assert_allclose(score, scaled)

    def test_projected_regions_form_a_partition(self):
        codes = np.array([0, 0, 3, 7])
        volume = np.array([1.0, 2.0, 4.0, 8.0])
        low = np.array([0.5, 1.0, 0.0, 0.0])
        density = {"gravity": np.ones(4), "combined": np.array([1.0, 0.0, 2.0, 3.0])}
        totals, _ = self.screen.normalized_score(volume, density)
        regions, grid = self.screen.project(
            codes, (2, 4), [-4, 4, -2, 2], volume, low, density, totals
        )
        self.assertEqual(grid["volume_mm3"][0][0], 3.0)
        self.assertEqual(grid["low_volume_mm3"][0][0], 1.5)
        self.assertEqual(sum(r["volume_mm3"] for r in regions), 15.0)
        self.assertAlmostEqual(sum(r["energy_share"]["combined"] for r in regions), 1.0)

    def test_invalid_energy_and_volume_refused(self):
        density = dict(gravity=np.array([1.0, 2.0]), combined=np.zeros(2))
        with self.assertRaises(ValueError):
            self.screen.normalized_score(np.ones(2), density)
        with self.assertRaises(ValueError):
            self.screen.normalized_score(np.array([1.0, 0.0]), density)


if __name__ == "__main__":
    unittest.main()
