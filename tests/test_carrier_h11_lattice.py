"""Exact integer and native controls for the carrier face lattice."""

import math
import os
import random
import shutil
import sys
import tempfile
import unittest
from itertools import combinations
from pathlib import Path
from types import ModuleType
from unittest.mock import patch

try:
    import numpy as np
except ImportError as exc:
    raise unittest.SkipTest("NumPy required for carrier lattice controls") from exc

SOURCE = (
    Path(__file__).resolve().parents[1]
    / "parts/993-eng-carrier-0001/source/h11-recovery-20261216"
)
with (
    patch.dict(os.environ),
    patch.object(sys, "path", [str(SOURCE), *sys.path]),
    patch.dict(sys.modules, {"repack": ModuleType("repack")}),
):
    sys.modules["repack"].compile_helper = sys.modules["repack"].screen = None
    import lattice


EIGEN = next(
    (
        Path(root)
        for root in (
            "/opt/homebrew/include/eigen3",
            "/usr/include/eigen3",
            "/usr/local/include/eigen3",
        )
        if (Path(root) / "Eigen/Core").is_file()
    ),
    None,
)


class FaceLattice(unittest.TestCase):
    def test_row_hermite_index_and_dual_integrality(self):
        rng = random.Random(993)
        for _ in range(250):
            axes = [
                (rng.randint(-7, 7), rng.randint(-7, 7))
                for _ in range(rng.randint(2, 8))
            ]
            index = math.gcd(
                *(a * d - b * c for (a, b), (c, d) in combinations(axes, 2))
            )
            g, r, b = lattice.hnf(axes)
            if not index:
                self.assertEqual((g, r, b), (0, 0, 0))
                continue
            self.assertEqual(g * b, index)
            self.assertTrue(g > 0 and 0 <= r < b)
            den, x, y = lattice.reduced(g, r, b)
            self.assertEqual(abs(x[0] * y[1] - y[0] * x[1]) * index, den**2)
            for u, v in axes:
                self.assertEqual(u % g, 0)
                self.assertEqual((v - u // g * r) % b, 0)
                for a, c in (x, y):
                    self.assertEqual((u * a + v * c) % den, 0)

    def test_noninterior_and_rank_deficient(self):
        self.assertEqual(lattice.hnf([(-3, 6), (1, -2)]), (0, 0, 0))
        for h in [(1, 0, 17), (3, 1, 1), (1, 1, 17), (0, 0, 0)]:
            self.assertIsNone(lattice.pick(h))

    def test_large_grid_retry(self):
        tri = np.array(
            [
                [1.0, 1.0, 2.0],
                [1 + 65537 / 131072, 1.0, 2.0],
                [1.0, 1 + 65539 / 131072, 2.0],
            ]
        )
        frames = np.stack([tri, tri])
        self.assertIsNone(lattice.basis(frames, False))
        den, *vectors = lattice.basis(frames, True)
        self.assertEqual(den, 2**35)
        for a, b in (vectors[:2], vectors[2:]):
            for u, v in lattice.coeffs(frames):
                self.assertEqual((u * a + v * b) % den, 0)

    @unittest.skipUnless(
        shutil.which("clang++") and EIGEN,
        "Native lattice search needs clang++ and Eigen",
    )
    def test_native_two_frames_and_shape_rejection(self):
        cells = np.array([[0, 1, 2, 3], [0, 2, 1, 4]], np.int32)
        rows = np.array([[0, 1, 0, 1, 2]], np.int32)
        grid = np.array([[8, 1, 0, 0, 1]], np.int64)
        v = np.array(
            [
                [0.0, 0.0, 0.0],
                [1.0, 0.0, 0.0],
                [0.0, 1.0, 0.0],
                [0.0, 0.0, 1.0],
                [0.0, 0.0, -1.0],
            ]
        )
        u = v + [1.0, 1.0, 2.0]
        num = np.zeros((1, 3), np.int64)
        pts = np.zeros((1, 6))
        with tempfile.TemporaryDirectory() as folder:
            fn = lattice.compile_native(Path(folder), EIGEN)
            ptrs = lattice.ptr(cells, rows, v, u, grid, num, pts)
            fn(0, 1, *ptrs, 64)
            self.assertTrue((num > 0).all())
            self.assertTrue(all(map(lattice.acceptable, pts[0, 3:].tolist())))
            for frame, xyz in [(v, pts[:, :3]), (u, pts[:, 3:])]:
                lattice.exact_faces(frame, rows[:, 2:], num, xyz)
            num.fill(0)
            u[3, 2] = 2.0 + 1e-8
            fn(0, 1, *ptrs, 64)
            self.assertFalse(num.any())
