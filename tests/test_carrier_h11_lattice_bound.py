"""Integer exclusions and low-memory input checks for the carrier face bound."""

import hashlib
import io
import math
import os
import random
import sys
import unittest
from fractions import Fraction
from pathlib import Path
from types import ModuleType
from unittest.mock import patch

try:
    import numpy as np
except ImportError as exc:
    raise unittest.SkipTest(
        "NumPy required for carrier lattice bound controls"
    ) from exc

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
    import lattice_bound as bound


class FaceLatticeBound(unittest.TestCase):
    def test_interior_against_square_grid(self):
        for g in range(1, 9):
            for b in range(1, 11):
                d = g * b
                for r in range(b):
                    expected = {
                        (x, y)
                        for x in range(1, d)
                        for y in range(1, d - x)
                        if (g * x + r * y) % d == 0 and b * y % d == 0
                    }
                    self.assertEqual(bound.interior_count(g, r, b), len(expected))
                    self.assertEqual(set(bound.interior(g, r, b)), expected)
        self.assertEqual(bound.interior_count(1, 1, 2**200), 0)

    def test_binary64_against_fraction_roundtrip(self):
        rng = random.Random(993)
        for _ in range(2000):
            n = rng.randint(-(1 << 55), 1 << 55)
            d = (1 << rng.randint(0, 1110)) * rng.choice((1, 1, 1, 3, 9))
            q = Fraction(n, d)
            self.assertEqual(bound.binary64(n, d), Fraction(float(q)) == q)
        self.assertTrue(bound.binary64(1, 1 << 1074))
        self.assertFalse(bound.binary64(1, 1 << 1075))

    def test_clipped_subtriangles_against_enumeration(self):
        rng = random.Random(993)
        for _ in range(1000):
            g, b = rng.randint(1, 20), rng.randint(1, 24)
            r = rng.randrange(b)
            d = g * b
            h, x, y = (rng.randint(1, d // 2 + 1) for _ in range(3))
            count = sum(
                u >= x and v >= y and d - u - v >= h for u, v in bound.interior(g, r, b)
            )
            self.assertEqual(bound.clipped(g, r, b, [h, x, y]), count)
        n = 2**180
        self.assertEqual(bound.clipped(n, 0, n, [1, 1, 1]), (n - 1) * (n - 2) // 2)

    def test_exact_altitude_guard(self):
        tetra = np.array(
            [
                [1.0, 1.0, 2.0],
                [2.0, 1.0, 2.0],
                [1.0, 2.0, 2.0],
                [1.0, 1.0, 3.0],
                [1.0, 1.0, 1.0],
            ]
        )
        self.assertEqual(bound.screen(np.stack([tetra, tetra]), 0), 0)
        other = tetra.copy()
        other[4, 2] = 2.0 - 2.0**-22
        self.assertEqual(bound.screen(np.stack([tetra, other]), 0), -8)
        # Unit right tetrahedron. The base normal for replacing corner 1
        # gives lambda_1 >= 2 / (sqrt(3)*K). Compare the exact ceiling.
        least = [1, 1, 1]
        d = 2**100
        bound.altitude(tetra[:4].tolist(), d, least)
        self.assertEqual(least[1], math.isqrt((4 * d * d - 1) // (3 * 1000010**2)) + 1)

    def test_dyadic_interior_witnesses_survive_in_both_frames(self):
        rng = np.random.default_rng(993)
        for _ in range(100):
            t = rng.integers(1, 1000, size=(2, 5, 3)).astype(float) / 1024.0
            # The shared weights (1,1,2)/4 yield exact points.
            for frame in t:
                point = np.array([1.0, 1.0, 2.0]) @ frame[:3] / 4.0
                for apex in frame[3:]:
                    for i in range(3):
                        child = frame[:3].copy()
                        child[i] = point
                        self.assertLess(np.linalg.cond(child - apex), 1.0e5)
            self.assertEqual(bound.screen(t, 4096), 0)

    def test_rank_shape_and_second_frame(self):
        def make(k):
            x = 1 + k * math.ulp(1.0)
            return np.array([[1.0, 1.0, -1.0], [x, 1.0, 1.0], [1.0, x, 0.0]])

        a = make(2)
        self.assertEqual(bound.screen(np.stack([a, a]), 0), -6)
        a = make(3)
        self.assertEqual(bound.screen(np.stack([a, a]), 9), 0)
        b = a.copy()
        b[2, 2] = 1.0
        # x=y=1/3 is the only dual interior point. z=1/3 is inexact.
        self.assertEqual(bound.screen(np.stack([a, b]), 9), -7)
        self.assertEqual(bound.screen(np.stack([a, b]), 8), 0)
        b[:, 0] = 0.0
        self.assertEqual(bound.screen(np.stack([b, b]), 9), 0)

    def test_streamed_rows_and_digest(self):
        a = np.arange(70000 * 4, dtype=np.int64).reshape(-1, 4)
        ids = np.array([65536, 1, 65535, 65536, 69999])
        stream = io.BytesIO()
        np.save(stream, a)

        def gather(pin):
            stream.seek(0)
            return bound.gather(stream, a.shape, "<i8", ids, pin)

        np.testing.assert_array_equal(gather(hashlib.sha256(a).hexdigest()), a[ids])
        with self.assertRaisesRegex(ValueError, "Changed payload"):
            gather("0" * 64)
