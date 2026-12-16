"""Public controls for the non-nested interior patch reconstruction."""

import os
import sys
import unittest
from pathlib import Path
from types import ModuleType
from unittest.mock import patch

try:
    import numpy as np
    __import__("scipy.optimize")
except ImportError as exc:
    raise unittest.SkipTest("NumPy and SciPy required for patch controls") from exc

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "parts/993-eng-carrier-0001/source/h11-recovery-20261216"
with (
    patch.dict(os.environ),
    patch.object(sys, "path", [str(SOURCE), str(ROOT / "scripts"), *sys.path]),
    patch.dict(sys.modules, {"repack": ModuleType("repack")}),
):
    # A 935 test also imports an unrelated file named assemble.py.
    sys.modules.pop("assemble", None)
    sys.modules["repack"].compile_helper = sys.modules["repack"].screen = None
    import rebuild


def fixture():
    """Insert three interior points in a unit simplex, using positive children."""
    p = np.array([[0, 0, 0], [1, 0, 0], [0, 1, 0], [0, 0, 1]], float)
    tets = [[3, 4, 5, 6]]
    for i in range(3):
        row = tets.pop(0)
        lookup = np.vstack((p[4:], np.zeros((3 - i, 3)), p[:4]))
        p = np.vstack((p, lookup[row].mean(0)))
        for corner in range(4):
            child = row.copy()
            child[corner] = i
            tets.append(child)
    p = np.vstack((p[4:], p[:4]))
    return p, np.array(tets)


class RebuildControls(unittest.TestCase):
    def test_split_and_relocation_keep_fixed_faces_and_volume(self):
        p, cells = fixture()
        rows, points, labels = rebuild.split(cells, p, 5)
        self.assertGreater(len(rows), len(cells))
        self.assertEqual(set(labels.tolist()), set(range(len(cells))))
        regular, raw = rebuild.conditions(points[rows])
        target = np.arange(len(rows))
        weights = np.maximum(regular[target], raw.min(0)[target]) / 1e6
        # This control exercises the real optimizer with no private payload.
        moved = rebuild.optimize(rows, points, target, weights)
        result = rebuild.validate_patch(moved, rows, p, cells)
        self.assertEqual(result["boundary_faces"], 4)
        self.assertEqual(result["exact_positive_cells"], len(rows))
        self.assertTrue(result["exact_volume_unchanged"])
        self.assertEqual(result["pair_checks"], len(rows) * (len(rows) - 1) // 2)
        self.assertTrue(np.array_equal(moved[4:], p[3:]))

    def test_fixed_face_motion_and_bad_orientation_fail(self):
        p, cells = fixture()
        rows, xyz, _ = rebuild.split(cells, p, 5)
        moved = xyz.copy()
        moved[4, 0] = np.nextafter(0.0, 1.0)
        with self.assertRaisesRegex(ValueError, "Boundary moved"):
            rebuild.validate_patch(moved, rows, p, cells)
        rows[0, [1, 2]] = rows[0, [2, 1]]
        with self.assertRaisesRegex(ValueError, "Oriented boundary changed"):
            rebuild.validate_patch(xyz, rows, p, cells)

    def test_missing_or_duplicate_row_fails(self):
        p, cells = fixture()
        rows, xyz, _ = rebuild.split(cells, p, 5)
        for bad in (rows[:-1], np.vstack((rows, rows[0]))):
            with self.assertRaises(ValueError):
                rebuild.validate_patch(xyz, bad, p, cells)

    def test_shared_face_edge_vertex_and_separation(self):
        t = [(0, 0, 0), (4, 0, 0), (0, 4, 0), (0, 0, 4)]
        for other in (
            [*t[:3], (0, 0, -4)],
            [*t[:2], (0, -4, 0), (0, 0, -4)],
            [t[0], (-4, 0, 0), (0, -4, 0), (0, 0, -4)],
            [(x + 6, y, z) for x, y, z in t],
        ):
            self.assertTrue(rebuild.separate(t, other))

    def test_overlap_hanging_vertex_and_duplicate_rejected(self):
        t = [(0, 0, 0), (4, 0, 0), (0, 4, 0), (0, 0, 4)]
        self.assertFalse(rebuild.separate(t, [*t[:3], (1, 1, 1)]))
        self.assertFalse(
            rebuild.separate(t, [(1, 1, 0), (2, 1, -1), (1, 2, -1), (1, 1, -1)])
        )
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            rebuild.separate(t, t[::-1])
