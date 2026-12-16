"""Public controls for the carrier's mixed edge/face relaxation calibration."""

import os
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

try:
    import numpy as np
except ImportError as exc:
    raise unittest.SkipTest("NumPy required for the carrier gain tests") from exc

SOURCE = (
    Path(__file__).resolve().parents[1]
    / "parts/993-eng-carrier-0001/source/h11-recovery-20261216"
)
with (
    patch.dict(os.environ),
    patch.object(sys, "path", [str(SOURCE), *sys.path]),
    patch.dict(sys.modules),
):
    import mixed_gain as mg


class CarrierMixedGain(unittest.TestCase):
    def test_compare_independent_face_children_and_edge_operators(self):
        self.assertEqual(
            mg.controls(), {"edge_parent_checks": 80, "face_parent_checks": 80}
        )

    def test_two_sided_face_uses_sum_of_reactions_before_solving(self):
        v = np.array(
            [
                [0.0, 0.0, 0.0],
                [1.0, 0.0, 0.0],
                [0.0, 1.0, 0.0],
                [0.0, 0.0, 1.0],
                [0.0, 0.0, -1.0],
            ]
        )
        c = np.array([[0, 1, 2, 3], [1, 0, 2, 4]])
        nodes = np.array([[0, 1, 2]])
        offsets = np.array([0, 2])
        weights = np.array([[0.25, 0.5, 0.25]])
        # A globally affine displacement has zero residual on a conforming face.
        u = np.stack([v, v], axis=2)
        np.testing.assert_allclose(
            mg.gather(v, c, u, offsets, nodes, weights), 0, atol=1e-20
        )
        u[4, 2] = [0.0, 1.0]
        gain = mg.gather(v, c, u, offsets, nodes, weights)
        self.assertGreater(gain[0, 0], 0)
        self.assertAlmostEqual(gain[0, 1] / gain[0, 0], 4.0)
        with self.assertRaisesRegex(ValueError, "Incidence mismatch"):
            mg.gather(v, c, u, offsets, np.array([[0, 1, 3]]), weights)
        with self.assertRaisesRegex(ValueError, "Barycentric weights"):
            mg.gather(v, c, u, offsets, nodes, weights * 0.5)
        with self.assertRaisesRegex(ValueError, "Star ranges"):
            mg.gather(v, c, u, np.array([0, 1]), nodes, weights)

    def test_child_grouping_includes_every_sibling_once(self):
        # Six coarse cells, #2 unchanged. The edge has three parents and
        # the face has two, each of the latter has two appended siblings.
        values = np.arange(1, 14, dtype=float)
        grouped = mg.by_star(values, np.array([5, 0, 4, 3, 1]), np.array([0, 3]), 1)
        np.testing.assert_array_equal(
            grouped, [6 + 1 + 5 + 7 + 8 + 9, 4 + 2 + 10 + 11 + 12 + 13]
        )
        self.assertEqual(grouped.sum(), values.sum() - 3)
        np.testing.assert_array_equal(values, np.arange(1, 14))

    def test_rankings_use_independent_whole_mesh_energy_denominator(self):
        gain = np.arange(1.0, 101.0)
        jump = gain[::-1]
        actual = gain**2
        energy = 2 * actual.sum()
        result = mg.summarize(gain, jump, actual, 95, 10000.0, energy)
        self.assertEqual(result["children_full_correction_share"], 0.5)
        self.assertEqual(
            result["local_to_full_energy_ratio"], gain.sum() / (2 * energy)
        )
        self.assertAlmostEqual(
            result["old_nodes_fixed_norm_percent"],
            100 * np.sqrt(gain.sum() / (10000.0 + gain.sum())),
        )
        high = result["ranking"]["top_1pct_by_gain"]
        low = result["ranking"]["top_1pct_by_jump"]
        self.assertEqual(high["full_correction_share"], 100**2 / energy)
        self.assertEqual(low["full_correction_share"], 1 / energy)
        self.assertEqual(high["local_gain_share"], 100 / gain.sum())
        self.assertEqual(result["ranking"]["top_10pct_by_jump"]["stars"], 10)
        with self.assertRaisesRegex(ValueError, "Invalid totals"):
            mg.summarize(gain, jump, actual, 95, 10000.0, energy / 3)
