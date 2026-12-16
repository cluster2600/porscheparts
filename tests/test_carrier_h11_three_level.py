"""Nested cube checks for the two-stage Q1 prolongation and three-grid solver."""

import importlib.util
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

try:
    import numpy as np
    import scipy.sparse  # noqa: F401
except ImportError as exc:
    raise unittest.SkipTest("Three-grid checks require NumPy and SciPy") from exc

SOURCE = (
    Path(__file__).resolve().parents[1]
    / "parts/993-eng-carrier-0001/source/picogk-whole-20261216"
)
with patch.dict(sys.modules), patch.object(sys, "path", [str(SOURCE), *sys.path]):
    spec = importlib.util.spec_from_file_location(
        "carrier_three", SOURCE / "three_level.py"
    )
    t = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(t)
    import regions


class ThreeLevel(unittest.TestCase):
    def test_energy_replay_with_negative_coordinates(self):
        origin = np.array([2, 1, 1])
        parent = np.ones((1, 1, 1), bool)
        x, c, _, _ = t.h.connectivity(parent, origin, 0.75)
        _, y, d, _, _, _, P, _ = t.split(parent, origin, 0.75, c, x)
        coarse = regions.mesh_keys(x, c, 0.75)
        fine = regions.mesh_keys(y, d, 0.375)
        child = regions.partition(coarse, fine)
        k, grad, lam, mu = t.h.brick(0.375, 107000.0, 0.31)
        u = np.random.default_rng(81).normal(size=x.shape)
        v = P @ u
        v[13, 1] += 0.2
        energy = regions.correction(c, d, child, u, v, k)
        expected = t.nested.increment(v - P @ u, d, grad, lam, mu, 0.375) / 2
        self.assertAlmostEqual(float(energy.sum() / expected), 1.0, places=12)
        region = regions.regions(energy, (fine + 0.5) * 0.375)
        self.assertAlmostEqual(region["fractions"][0], 1.0, places=12)
        fine[0] = fine[1]
        with self.assertRaisesRegex(ValueError, "Incomplete"):
            regions.partition(coarse, fine)

    def test_count_projection(self):
        self.assertEqual(regions.cost(1, 8, 27, 125), 729)
        self.assertEqual(regions.cost(0, 4, 9, 25), 81)
        with self.assertRaisesRegex(ValueError, "Inconsistent"):
            regions.cost(1, 8, 27, 126)

    def test_quarter_traction_and_prescribed_area(self):
        # One Z-bore face at x=45 and one Y-eye face at x=286.5.
        a = np.zeros((166, 3, 3), bool)
        a[1, 1, 1] = a[163, 1, 1] = True
        origin = np.array([-28.0, -12.0, 1.5])
        x, c, ind, _ = t.h.connectivity(a, origin, 1.5)
        b, xm, cm, first, *_ = t.split(a, origin, 1.5, c, x)
        _, xf, cf, second, _, _, P, _ = t.split(b, origin * 2, 0.75, cm, xm)
        fixed = x[:, 0] == 286.5
        w = (x[:, 0] == 45.0) * 0.25
        f = np.stack([w[:, None] * np.array([0.0, 0.0, -64.0])] * 2)
        bores = [{"faces": 1}, {"faces": 0}, {"faces": 1}]
        data = x, c, ind, a, w, f, fixed, bores, cm, first, second, cf, len(xf)
        mask, rhs, counts = t.transfer_quarters(*data)
        self.assertEqual(counts, [1, 1])
        self.assertEqual(int(mask.sum()), 25)
        self.assertTrue(np.all(xf[mask, 0] == 286.5))
        wall = xf[:, 0] == 45.0
        expected = np.array([1.0, 2.0, 2.0, 2.0, 1.0])
        np.testing.assert_allclose(
            -rhs[0, wall, 2].reshape(5, 5), np.outer(expected, expected)
        )
        restricted = P.T @ rhs[0]
        np.testing.assert_allclose(
            -restricted[xm[:, 0] == 45.0, 2].reshape(3, 3),
            np.outer([2, 4, 2], [2, 4, 2]),
        )
        bores[0]["faces"] = 2
        with self.assertRaisesRegex(ValueError, "Different coarse"):
            t.transfer_quarters(*data)

    @unittest.skipUnless(
        sys.platform == "darwin" and shutil.which("clang++"),
        "Requires macOS Accelerate",
    )
    def test_v_cycle_vs_dense(self):
        with tempfile.TemporaryDirectory() as tmp:
            dll = Path(tmp) / "three.dylib"
            subprocess.run(
                [
                    "clang++",
                    "-std=c++17",
                    "-O3",
                    "-dynamiclib",
                    str(SOURCE / "three_level.cpp"),
                    "-framework",
                    "Accelerate",
                    "-o",
                    str(dll),
                ],
                check=True,
            )
            lib = t.ct.CDLL(str(dll))
            a = np.ones((1, 1, 1), bool)
            x, c, _, _ = t.h.connectivity(a, 0, 1.5)
            b, xm, cm, _, pm, wm, _, _ = t.split(a, 0, 1.5, c, x)
            _, xf, cf, _, pf, wf, _, _ = t.split(b, 0, 0.75, cm, xm)
            k, km, kf = [t.h.brick(h, 107000.0, 0.31)[0] for h in (1.5, 0.75, 0.375)]
            fixed = x[:, 2] == 0
            ids = np.where(fixed, -1, np.cumsum(~fixed) - 1)
            slots = np.where(pm < 0, -1, ids[pm]).astype(np.int32)
            root = t.nested.lower_blocks(c, ~fixed, k)
            clamp = xf[:, 2] == 0
            mid = cm, km, slots, wm, xm[:, 2] == 0
            fine = cf, kf, pf, wf, clamp
            f = np.zeros((2, len(xf), 3))
            f[:, -1] = [[1.0, 0.5, -2.0], [0.0, 1.0, 1.0]]
            u = np.zeros_like(f)
            trace = t.native(lib, root, mid, fine, f, u)
            self.assertTrue(np.all(trace[:, 1] < 1e-9))
            m = np.zeros((3 * len(xf),) * 2)
            free = np.flatnonzero(np.repeat(~clamp, 3))
            for cell in cf:
                dofs = (3 * cell[:, None] + np.arange(3)).ravel()
                m[np.ix_(dofs, dofs)] += kf
            for r, s in zip(f, u, strict=True):
                expected = np.linalg.solve(m[np.ix_(free, free)], r.ravel()[free])
                np.testing.assert_allclose(s.ravel()[free], expected, atol=1e-12)
            bad = pf.copy()
            bad[0, 0] = len(xm)
            with self.assertRaisesRegex(ValueError, "V-cycle refused"):
                t.native(lib, root, mid, (cf, kf, bad, wf, clamp), f, u)
