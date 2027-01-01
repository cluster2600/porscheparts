"""Coverage and height checks for the four nominal end-stock faces."""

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
SPEC = importlib.util.spec_from_file_location("span_faces", SOURCE / "face_check.py")
faces = importlib.util.module_from_spec(SPEC)
with patch.object(sys, "path", [str(SOURCE), *sys.path]):
    SPEC.loader.exec_module(faces)


def square(side=1, sign=1):
    x, y = 374 * side, 36 * sign
    corners = np.array(
        [[x - 16, y, 3], [x - 16, y, 35], [x + 16, y, 35], [x + 16, y, 3]], float
    )
    return corners[[[0, 1, 2], [0, 2, 3]]][:, ::sign]


class EndFaceTests(unittest.TestCase):
    def test_both_ends_and_directions(self):
        for side in (-1, 1):
            tri = np.concatenate([square(side, s) for s in (-1, 1)])
            for sign in (-1, 1):
                row = faces.face(tri, side, sign)
                self.assertEqual(row["sample_xyz_mm"], [side * 369, sign * 36, 16.5])
                self.assertEqual(row["maximum_absolute_offset_bound_mm"], 0)
                self.assertTrue(row["coplanar_cover"])
                self.assertAlmostEqual(
                    row["coplanar_projected_area_mm2"], faces.FOOTPRINT.area
                )

    def test_tilt_detected_even_with_all_corners_outside_disk(self):
        tri = square()
        tri[:, :, 1] += (tri[:, :, 0] - 358) / 32
        row = faces.face(tri, 1, 1)
        self.assertEqual(row["sample_outward_mm"], 11 / 32)
        self.assertEqual(row["maximum_absolute_offset_bound_mm"], 1)
        self.assertFalse(row["coplanar_cover"])

    def test_refuse_partial_duplicate_reversed_or_multiple_sheets(self):
        tri = square()
        for invalid in (
            tri[:1],
            np.repeat(tri, 2, axis=0),
            tri[:, ::-1],
            np.concatenate([tri, tri + [0, 1, 0]]),
        ):
            with self.assertRaises(ValueError):
                faces.face(invalid, 1, 1)

    def test_refuse_another_surface(self):
        with (
            patch.object(faces, "read", return_value=(square(), faces.OLD_SHA)),
            self.assertRaisesRegex(ValueError, "SHA-256"),
        ):
            faces.inspect(Path("replaced.stl"), faces.NEW_SHA)

    def test_reject_residual_bulge_away_from_sample(self):
        original = square() + [0, 0.04, 0]
        changed = square()
        changed[1, 2, 1] += 0.01
        rows = [{"faces": [faces.face(tri, 1, 1)]} for tri in (original, changed)]
        self.assertEqual(rows[1]["faces"][0]["sample_outward_mm"], 0)
        with (
            patch.object(faces, "inspect", side_effect=rows),
            self.assertRaisesRegex(ValueError, "entirely planar"),
        ):
            faces.compare("a", "b")
