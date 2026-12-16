"""Contour and adjacent-layer controls for the horizontal PicoGK build."""

import json
import sys
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "parts/993-eng-carrier-0001/source/picogk-whole-20261216"
sys.path.insert(0, str(SRC))
try:
    import slices
finally:
    sys.path.pop(0)


def walls(side, lo=0.0, hi=0.16):
    """Outward vertical side triangles of a square prism."""
    p = np.array([[0.0, 0.0, lo], [side, 0.0, lo], [side, side, lo], [0.0, side, lo]])
    q = np.roll(p, -1, axis=0)
    offset = [0.0, 0.0, hi - lo]
    return np.concatenate(
        (
            np.stack((p, q, p + offset), axis=1),
            np.stack((q, q + offset, p + offset), axis=1),
        )
    )


class CarrierSlices(unittest.TestCase):
    def test_hole_and_partial_top_layer(self):
        prism = np.concatenate(
            (walls(3, hi=0.14), walls(1, hi=0.14)[:, ::-1] + [1.0, 1.0, 0.0])
        )
        report, rows, _ = slices.scan(prism)
        self.assertEqual(report["layers"], 4)
        self.assertEqual(report["outer_ccw"], 4)
        self.assertEqual(report["holes_cw"], 4)
        self.assertAlmostEqual(report["volume_mm3"], 8 * 0.14)
        np.testing.assert_allclose(rows[:, 3], 8)
        self.assertEqual(report["new_islands_above_base"], [])

    def test_open_branched_reversed_sections(self):
        mesh = walls(1)
        for bad in (mesh[1:], np.concatenate([mesh, mesh]), mesh[:, ::-1]):
            with self.assertRaises(ValueError):
                slices.section(bad, 0.03)

    def test_reject_vertex_plane(self):
        z = 0.500625 * 0.04
        mesh = np.concatenate([walls(1, hi=z), walls(1, lo=z)])
        with self.assertRaisesRegex(ValueError, "STL vertex"):
            slices.scan(mesh)

    def test_reject_nested_solid_regions(self):
        mesh = np.concatenate((walls(3), walls(1) + [1.0, 1.0, 0.0]))
        with self.assertRaisesRegex(ValueError, "topology"):
            slices.section(mesh, 0.03)

    def test_side_contact_is_not_an_area_overlap(self):
        # The second square touches only the former footprint's edge.
        tri = np.concatenate([walls(1, hi=0.04), walls(1, lo=0.04) + [1.0, 0.0, 0.0]])
        report, rows, _ = slices.scan(tri)
        self.assertEqual(report["unlinked_layer_ranges"], [[2, 4]])
        self.assertEqual([x["layer"] for x in report["new_islands_above_base"]], [2])
        self.assertAlmostEqual(rows[1, 4], 1.0)
        tri[8:, :, 0] -= 0.2
        report, rows, _ = slices.scan(tri)
        self.assertEqual(report["new_islands_above_base"], [])
        self.assertAlmostEqual(rows[1, 4], 0.8)

    def test_horizontal_receipt(self):
        folder = ROOT / "docs/reports/carrier-picogk-whole-20261216"
        ref = json.loads((folder / "0250.json").read_text())
        report = json.loads((folder / "slices.json").read_text())
        self.assertEqual(report["stl_sha256"], ref["measure"]["stl_sha256"])
        self.assertEqual(report["layers"], 1300)
        self.assertTrue(report["all_layers_closed_unbranched_valid"])
        self.assertGreater(report["minimum_vertex_clearance_z_mm"], 0.0)
        self.assertAlmostEqual(
            report["reference_volume_mm3"], ref["surface"]["signed_volume_mm3"]
        )
        self.assertLess(abs(report["volume_mm3"] - report["reference_volume_mm3"]), 1.0)
        self.assertEqual(report["unlinked_layer_ranges"], [[151, 272]])
        self.assertEqual(len(report["new_islands_above_base"][0]["regions"]), 2)
