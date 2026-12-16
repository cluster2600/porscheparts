"""Synthetic checks for the carrier's disjoint-star coverage bounds."""

import ctypes
import math
import os
import random
import shutil
import subprocess
import sys
import tempfile
import unittest
from fractions import Fraction
from itertools import combinations
from pathlib import Path
from types import ModuleType
from unittest.mock import patch

try:
    import numpy as np
except ImportError as exc:
    raise unittest.SkipTest("NumPy required for the carrier coverage tests") from exc

SOURCE = (
    Path(__file__).resolve().parents[1]
    / "parts/993-eng-carrier-0001/source/h11-recovery-20261216"
)
# The numerical bounds do not use the candidate packer's SciPy or orjson dependencies.
with (
    patch.dict(os.environ),
    patch.object(sys, "path", [str(SOURCE), *sys.path]),
    patch.dict(sys.modules, {"repack": ModuleType("repack")}),
):
    sys.modules["repack"].compile_helper = sys.modules["repack"].screen = None
    import compare_mixed as cm
    import h12all
    import leveldual
    import verify_plan


class CarrierCoverage(unittest.TestCase):
    def test_edge_keys_do_not_overflow_32_bits(self):
        n = 6_567_243
        cells = [[0, 2, 100, n - 1], [n - 1, n - 2, 100, 2]]
        expected = {
            i * n + j for cell in cells for i, j in combinations(sorted(cell), 2)
        }
        actual = h12all.all_edges(np.array(cells, dtype=np.int32), n)
        np.testing.assert_array_equal(actual, sorted(expected))

    def test_dual_dominates_exhaustive_exact_packing(self):
        # Enumerate disjoint subsets independently of the optimizer. Deliberately
        # use bad prices to exercise the separate allowance for every shortfall.
        rng = random.Random(841)
        for _ in range(40):
            n = rng.randrange(6, 14)
            vectors = [
                [rng.random() * 2 ** rng.randint(-25, 25) for _ in range(n)]
                for _ in range(2)
            ]
            alpha = Fraction(rng.randrange(65537), 65536)
            exact = [Fraction(0)] * n
            weights = np.zeros(n)
            for v, ratio in zip(vectors, (alpha, 1 - alpha)):
                total = sum(map(Fraction, v))
                exact = [x + ratio * Fraction(y) / total for x, y in zip(exact, v)]
                weights += float(ratio) * (np.array(v) / math.fsum(v))
            stars = [
                set(rng.sample(range(n), rng.randrange(3, 6)))
                for _ in range(rng.randrange(1, 7))
            ]
            parents = np.array(
                [i for star in stars for i in sorted(star)], dtype=np.int32
            )
            offsets = np.cumsum([0, *map(len, stars)], dtype=np.int64)
            feasible = []
            for k in range(len(stars) + 1):
                for chosen in combinations(stars, k):
                    union = set().union(*chosen)
                    if len(union) == sum(map(len, chosen)):
                        feasible.append((len(union), sum(exact[i] for i in union)))
            for budget in (0, rng.randrange(n + 1), n):
                prices = np.array(
                    [
                        rng.randrange(1 << 44) if rng.random() < 0.6 else 0
                        for _ in range(n)
                    ],
                    dtype=np.int64,
                )
                for fee in (0, rng.randrange(1, 1 << 44)):
                    result = leveldual.certify(
                        weights, parents, offsets, prices, fee, budget
                    )
                    upper = Fraction(result["upper_units"], result["units"])
                    best = max(v for size, v in feasible if size <= budget)
                    self.assertGreaterEqual(upper, best)
                    self.assertEqual(
                        result["both_half_impossible"], upper < Fraction(1, 2)
                    )
                    if fee:
                        needed = result["necessary_parents_for_half"]
                        self.assertTrue(
                            all(
                                size >= needed
                                for size, v in feasible
                                if v >= Fraction(1, 2)
                            )
                        )

    def test_exact_half_is_never_refused(self):
        parents = np.arange(3, dtype=np.int32)
        offsets = np.array([0, 3], dtype=np.int64)
        prices = np.zeros(4, dtype=np.int64)
        for amount, impossible in ((0.5, False), (0.49, True)):
            weights = np.array([0.125, 0.125, amount - 0.25, 1.0 - amount])
            bound = leveldual.certify(weights, parents, offsets, prices, budget=4)
            self.assertEqual(bound["both_half_impossible"], impossible)
            self.assertEqual(bound["stars_with_shortfall"], 1)


class CarrierMixedCoverage(unittest.TestCase):
    def test_face_prolongation_and_repeated_appended_parents(self):
        # Opposite apices have different strains. Each face parent contributes
        # one replacement and two appended children in a nontrivial order.
        v = np.array(
            [
                [0.0, 0.0, 0.0],
                [1.0, 0.0, 0.0],
                [0.0, 1.0, 0.0],
                [0.0, 0.0, 1.0],
                [0.0, 0.0, -1.0],
            ]
        )
        t = np.array([[0, 1, 2, 3], [0, 2, 1, 4]])
        x = np.array([[0.25, 0.5, 0.0]])
        refined = np.vstack([v, x])
        parents = np.array([1, 0])
        extra = np.repeat(parents, 2)
        first = np.where(t == 0, 5, t)
        rest = np.array([np.where(t[i] == j, 5, t[i]) for i in parents for j in (1, 2)])
        cells = np.vstack([first, rest])
        plan = {
            "parents": parents,
            "appended_parents": extra,
            "children": np.vstack([first[parents], rest]),
            "edges": np.empty((0, 2), dtype=np.int64),
            "offsets": np.array([0]),
            "numerators": np.array([], dtype=np.int64),
            "denominators": np.array([], dtype=np.int64),
            "faces": np.array([[0, 1, 2]]),
            "face_numerators": np.array([[1, 1, 2]]),
            "points": x,
            "serialized_points": x,
        }
        info = cm.bind_plan(
            (v, t), (refined, cells), plan, np.array([], dtype=np.int64)
        )
        self.assertEqual(info["appended_cells"], 4)
        u = np.eye(5, 3)
        uf = np.vstack([u, [0.25, 0.25, 0.5]])
        old = cm.fc.cell_terms(v[t], u[t], [])[1]
        new = cm.fc.cell_terms(refined[cells], uf[cells], [])[1]
        self.assertFalse(np.array_equal(old[0], old[1]))
        for i, j in ((0, 6), (1, 4), (2, 5)):
            np.testing.assert_allclose(
                cm.fc.mapped_stress(old, extra, i, j), new[i:j], atol=1e-10
            )
        with self.assertRaisesRegex(ValueError, "Appended parent map"):
            cm.bind_plan(
                (v, t), (refined, cells), plan | {"appended_parents": extra[::-1]}, []
            )
        with self.assertRaisesRegex(ValueError, "protected"):
            cm.bind_plan((v, t), (refined, cells), plan, [1])
        x[0, 0] = np.nextafter(x[0, 0], 1.0)
        refined[-1] = x[0]
        with self.assertRaisesRegex(ValueError, "Inexact point"):
            cm.bind_plan((v, t), (refined, cells), plan, [])


class CarrierNativeCoverage(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        eigen = next(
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
        if not eigen or not shutil.which("clang++"):
            raise unittest.SkipTest("Native split checks need clang++ and Eigen")
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        target = Path(tmp.name) / "bounds.so"
        # The continuous screen includes the complete rational screen.
        subprocess.run(
            [
                "clang++",
                "-std=c++20",
                "-O1",
                "-ffp-contract=off",
                "-fPIC",
                "-dynamiclib" if sys.platform == "darwin" else "-shared",
                f"-I{eigen}",
                str(SOURCE / "h12continuous.cpp"),
                "-o",
                str(target),
            ],
            check=True,
        )
        cls.lib = ctypes.CDLL(str(target))
        i = np.ctypeslib.ndpointer(np.int32, flags="C_CONTIGUOUS")
        d = np.ctypeslib.ndpointer(np.float64, flags="C_CONTIGUOUS")
        prefix = [i, d, d, i, i, i, ctypes.c_int]
        cls.lib.rational.argtypes = [*prefix, ctypes.c_int, i]
        cls.lib.continuous.argtypes = [*prefix, i]
        cls.lib.rational.restype = cls.lib.continuous.restype = None
        cls.lib.test_grid.argtypes = [d, d]
        cls.lib.test_grid.restype = ctypes.c_int

    def test_odd_grid_both_frames_and_near_limit_child(self):
        # Exactly three ulps at x=1 allow 1/3 and 2/3. The second frame
        # reverses the sign and doubles the spacing. Test both child shapes
        # independently in NumPy before challenging either pruning kernel.
        cells = np.array([[0, 1, 2, 3], [0, 1, 3, 4], [0, 1, 4, 2]], dtype=np.int32)
        edges = np.array([[0, 1]], dtype=np.int32)
        offsets = np.array([0, 3], dtype=np.int32)
        parents = np.arange(3, dtype=np.int32)
        children = np.vstack((cells, cells))
        children[:3, 1], children[3:, 0] = 5, 5
        for h in (0.5, 3.464102e-6, 1e-8):
            eps = np.spacing(1.0)
            v = np.array(
                [
                    [1.0, 0.0, 0.0],
                    [1.0 + 3 * eps, 0.0, 0.75],
                    [2.0, 0.0, 0.25],
                    [1.0, h, 0.25],
                    [0.0, -h, 0.25],
                ]
            )
            u = -v * 2.0
            u[:, 1] *= -1
            point = np.array([[1.0 + eps, 0.0, 0.25]])
            left, right = np.r_[v[0], u[0]], np.r_[v[1], u[1]]
            self.assertEqual(self.lib.test_grid(left, right), 3)
            if h > 1e-8:
                for frame, p in ((v, point), (u, -point * 2)):
                    verify_plan.exact_points(
                        frame, edges, np.array([1]), np.array([3]), p
                    )
                    verify_plan.quality(frame, p, children)
            args = cells, v, u, edges, offsets, parents, 1
            answer, visits = np.zeros(2, np.int32), np.zeros(1, np.int32)
            self.lib.rational(*args, 512, answer)
            self.lib.continuous(*args, visits)
            if h > 1e-8:
                self.assertGreater(answer[0], 0)
                self.assertGreater(visits[0], 0)
            else:
                self.assertEqual(answer[0], -1)
                self.assertLess(visits[0], 0)
            self.lib.rational(*args, 2, answer)
            self.assertEqual(
                answer.tolist(), [0, 0], "Unresolved large grid must retain credit"
            )
