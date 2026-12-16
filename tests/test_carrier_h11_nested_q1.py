"""One parent Q1 cube, affine strain and two independent transfer controls."""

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
    raise unittest.SkipTest("NumPy and SciPy required for Q1 tests") from exc

SOURCE = (
    Path(__file__).resolve().parents[1]
    / "parts/993-eng-carrier-0001/source/picogk-whole-20261216"
)
with patch.dict(sys.modules), patch.object(sys, "path", [str(SOURCE), *sys.path]):
    spec = importlib.util.spec_from_file_location(
        "carrier_nested", SOURCE / "nested.py"
    )
    nested = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(nested)


class Refinement(unittest.TestCase):
    def setUp(self):
        self.coarse = np.arange(8, dtype=np.int32)[None, :]
        self.xyz, self.cells, _, _ = nested.h.connectivity(
            np.ones((2, 2, 2), bool), 0, 0.75
        )
        self.map = np.arange(8)[None, :]
        self.p, self.width, self.P = nested.prolongation(
            self.coarse, self.cells, self.map, len(self.xyz)
        )
        self.k = nested.h.brick(1.5, 107000.0, 0.31)[0]
        self.small, self.grad, self.lam, self.mu = nested.h.brick(0.75, 107000.0, 0.31)

    def test_tensor_product_virtual_work_and_energy(self):
        nodes = nested.CORNERS * 1.5
        np.testing.assert_array_equal(self.P @ nodes, self.xyz)
        f = np.arange(81).reshape(-1, 3)
        u = np.random.default_rng(415).normal(size=(8, 3))
        self.assertAlmostEqual(
            float(((self.P @ u) * f).sum()),
            float((u * (self.P.T @ f)).sum()),
            places=10,
        )
        coarse = u.ravel() @ self.k @ u.ravel()
        fine = nested.increment(
            self.P @ u, self.cells, self.grad, self.lam, self.mu, 0.75
        )
        self.assertAlmostEqual(fine / coarse, 1.0, places=12)

    def test_uniform_wall_traction_and_missing_face(self):
        # Two separated cubes with fixed outer walls, loaded inner walls.
        a = np.zeros((7, 3, 3), bool)
        a[1, 1, 1] = a[5, 1, 1] = True
        origin = np.array([1.0, 1.5, 1.5])
        x, c, indices, _ = nested.h.connectivity(a, origin, 1.5)
        fine = a.repeat(2, 0).repeat(2, 1).repeat(2, 2)
        xyz, t, _, _ = nested.h.connectivity(fine, origin * 2, 0.75)
        sub = np.arange(16).reshape(2, 8)
        _, _, P = nested.prolongation(c, t, sub, len(xyz))
        geom = {
            "end_centres_x_mm": [-2.25, 9.75],
            "end_bore_radius_mm": 2.25,
            "end_length_mm": 1.5,
            "central_bolt_centres_xy_mm": [[3.75, 0.0]],
            "central_bore_radius_mm": 2.25,
            "thickness_mm": 1.5,
        }
        fixed, w, bc = nested.h.fixture(a, indices, x, c, geom, 1.5)
        self.assertEqual([b["faces"] for b in bc], [1, 1, 2])
        f = np.stack([w[:, None] * np.array([0.0, 0.0, -32.0])] * 2)
        args = x, c, sub, t, w, f, fixed, xyz, P, geom, a, indices, bc
        clamp, rhs = nested.face_transfer(*args)
        self.assertEqual(int(clamp.sum()), 18)
        wall = xyz[:, 0] == 1.5
        np.testing.assert_allclose(
            -rhs[0, wall, 2].reshape(3, 3), np.outer([1, 2, 1], [1, 2, 1])
        )
        bc[0]["faces"] = 0
        with self.assertRaisesRegex(ValueError, "face count"):
            nested.face_transfer(*args)

    def test_wrong_parent_rejected(self):
        bad = self.map[:, ::-1]
        with self.assertRaisesRegex(ValueError, "support"):
            nested.prolongation(self.coarse, self.cells, bad, len(self.xyz))

    @unittest.skipUnless(
        sys.platform == "darwin" and shutil.which("clang++"),
        "Requires macOS Accelerate",
    )
    def test_v_cycle_matches_independent_dense_system(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "nested.dylib"
            subprocess.run(
                [
                    "clang++",
                    "-std=c++17",
                    "-O2",
                    "-dynamiclib",
                    str(SOURCE / "nested.cpp"),
                    "-framework",
                    "Accelerate",
                    "-o",
                    str(path),
                ],
                check=True,
            )
            lib = nested.ct.CDLL(str(path))
            fixed = nested.CORNERS[:, 2] == 0
            clamp = self.xyz[:, 2] == 0
            forces = np.zeros((2, 27, 3))
            forces[:, 26, :] = [[1.0, 0.0, -2.0], [0.0, 1.0, 0.0]]
            dest = np.zeros_like(forces)
            nested.solve(
                lib,
                self.coarse,
                self.cells,
                self.k,
                self.small,
                fixed,
                clamp,
                self.p,
                self.width,
                forces,
                dest,
            )
            K = np.zeros((81, 81))
            for cell in self.cells:
                dofs = (3 * cell[:, None] + np.arange(3)).ravel()
                K[np.ix_(dofs, dofs)] += self.small
            free = np.flatnonzero(np.repeat(~clamp, 3))
            for expected, u in zip(forces, dest, strict=True):
                dense = np.linalg.solve(K[np.ix_(free, free)], expected.ravel()[free])
                np.testing.assert_allclose(u.ravel()[free], dense, atol=1e-12)
