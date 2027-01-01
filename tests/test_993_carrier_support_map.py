"""Verify complete support-ray intervals, tilt thresholds and fixture coordinates."""

import importlib.util
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np

SOURCE = (
    Path(__file__).resolve().parents[1]
    / "parts/993-eng-carrier-0001/source/picogk-span-20261230"
)
SPEC = importlib.util.spec_from_file_location("span_support", SOURCE / "support_map.py")
support = importlib.util.module_from_spec(SPEC)
with patch.object(sys, "path", [str(SOURCE), *sys.path]):
    SPEC.loader.exec_module(support)


def block(a, b):
    """One square prism with CCW outside winding."""
    base = np.array([[0, 0, a], [1, 0, a], [1, 1, a], [0, 1, a]], float)
    other = np.roll(base, -1, axis=0)
    dz = np.array([0, 0, b - a])
    cap = base[[[0, 1, 2], [0, 2, 3]]]
    walls = np.stack([base, other, other + dz], axis=1)
    more = np.stack([base, other + dz, base + dz], axis=1)
    return np.concatenate([cap[:, ::-1], cap + dz, walls, more])


class SupportMapTests(unittest.TestCase):
    def test_stacked_bodies_and_free_intervals(self):
        # An upper roof stops at the previous exit, even when the
        # intermediary material is only one tenth of a millimetre thick.
        tri = np.concatenate([block(2, 3), block(5, 5.1), block(7, 8)])[::-1]
        code, _ = support.classify(tri, np.array([0, 0, 1]))
        events = support.crossings(tri, code, support.PHASE * 0.25, 4, 0.25)
        bottom, first, gap, depth = support.intervals(events, 0)
        self.assertEqual(len(bottom), 48)
        self.assertAlmostEqual(depth / 16, 2.1)
        np.testing.assert_allclose(gap, np.tile([2, 2, 1.9], 16))
        self.assertTrue((bottom["code"] == 5).all())
        r = support.summarize(gap, first, bottom["code"] >= 4, 1 / 16)
        self.assertEqual(r["datum"]["projected_mm2"], 1)
        self.assertEqual(r["stock"]["projected_mm2"], 2)
        self.assertAlmostEqual(r["stock"]["packed_gap_cm3"], 0.0039)

    def test_refuse_unpaired_or_disordered_rays(self):
        for malformed in (
            [(0, 1, 5)],
            [(0, 1, 5), (1, 2, -1)],
            [(0, 2, 5), (0, 1, -1)],
            [(0, 1, 5), (0, 2, -1), (0, 2, 5), (0, 3, -1)],
        ):
            with self.assertRaises(ValueError):
                support.intervals(np.array(malformed, dtype=support.EVENT), 0)

    def test_edge_ambiguity_refused(self):
        tri = block(0, 1)
        codes, _ = support.classify(tri, np.array([0, 0, 1]))
        with self.assertRaisesRegex(ValueError, "Ambiguous ray"):
            support.crossings(tri, codes, np.array([0.25, 0.25]), 2, 0.5)

    def test_flat_ties_and_vertical_facets(self):
        tri = block(0, 1)
        codes, _ = support.classify(tri, np.array([0, -1, -1]) / np.sqrt(2))
        # Top and positive Y walls are exactly tied, X faces are parallel.
        self.assertEqual((codes == 3).sum(), 4)
        self.assertEqual((codes >= 4).sum(), 0)
        self.assertEqual((codes == 0).sum(), 4)

    def test_fixture_masks_in_build_frame(self):
        frame = support.rotation(177)
        local = np.array(
            [[374, 36, 19], [-374, -36, 19], [68, -26.25, 0], [-69.75, 32.25, 0.001]]
        )
        actual = support.fixture_contacts(*(local @ frame.T).T, frame)
        np.testing.assert_array_equal(actual, [True, False, True, False])
