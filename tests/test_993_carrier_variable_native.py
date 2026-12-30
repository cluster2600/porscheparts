"""Check shared and cell-specific native stiffness against dense assembly."""

import ctypes as ct
import shutil
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import numpy as np

SOURCE = (
    Path(__file__).resolve().parents[1]
    / "parts/993-eng-carrier-0001/source/picogk-span-20261230"
)


@unittest.skipUnless(
    sys.platform == "darwin" and shutil.which("clang++"), "Apple Accelerate"
)
class VariableStiffness(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        folder = TemporaryDirectory()
        cls.addClassCleanup(folder.cleanup)
        for name in ("h8", "cycle"):
            lib = Path(folder.name) / (name + ".dylib")
            subprocess.run(
                [
                    "clang++",
                    "-std=c++17",
                    "-O3",
                    "-dynamiclib",
                    str(SOURCE / (name + ".cpp")),
                    "-framework",
                    "Accelerate",
                    "-o",
                    str(lib),
                ],
                check=True,
            )
            setattr(cls, name, ct.CDLL(str(lib)))

    def check_solvers(self, variable):
        with (
            patch.dict(sys.modules),
            patch.object(sys, "path", [str(SOURCE), *sys.path]),
        ):
            import cycle
            import h8

        coarse = np.ones((1, 1, 1), bool)
        parent, elements, _, _ = h8.connectivity(coarse, 0, 2.0)
        xyz, cells, ids, _ = h8.connectivity(np.ones((2, 2, 2), bool), 0, 1.0)
        fixed = xyz[:, 0] == 0
        free = np.repeat(~fixed, 3)
        f = np.zeros((2, len(xyz), 3))
        f[0, -1] = [2, -4, 3]
        f[1, -3] = [-1, 3, 2]
        ke = h8.brick(1.0, h8.E, h8.NU)[0]
        # The stiffer last cell also detects accidental use of the first
        # cell's diagonal in the Jacobi smoother.
        scale = np.geomspace(0.35, 2.2, len(cells)) if variable else np.ones(len(cells))
        blocks = scale[:, None, None] * ke
        k = blocks if variable else ke
        matrix = np.zeros((xyz.size, xyz.size))
        for cell, block in zip(cells, blocks, strict=True):
            dof = (3 * cell[:, None] + np.arange(3)).ravel()
            matrix[np.ix_(dof, dof)] += block
        rhs = np.ascontiguousarray(f[:, ~fixed])
        K = matrix[np.ix_(free, free)]
        expected = np.linalg.solve(K, rhs.reshape(2, -1).T).T.reshape(rhs.shape)

        indices = np.where(fixed, -1, np.cumsum(~fixed) - 1)[cells].astype(np.int32)
        sizes = np.zeros(3, np.int64)
        direct = self.h8.solve_variable if variable else self.h8.solve
        direct.argtypes = [ct.c_int] * 2 + [ct.c_void_p] * 4 + [ct.c_int]
        status = direct(
            len(rhs[0]),
            len(cells),
            indices.ctypes.data,
            k.ctypes.data,
            rhs.ctypes.data,
            sizes.ctypes.data,
            len(f),
        )
        self.assertEqual(status, 0)
        np.testing.assert_allclose(rhs, expected, rtol=1e-10, atol=1e-13)

        # The same uniform coarse preconditioner must work with both fine grids.
        active = parent[:, 0] != 0
        packed = cycle.lower_blocks(elements, active, h8.brick(2.0, h8.E, h8.NU)[0])
        P = h8.refine_map(coarse, elements, cells, ids, len(xyz))
        width = np.diff(P.indptr).astype(np.int32)
        slots = np.full((len(xyz), 8), -1, np.int32)
        slots[np.arange(8) < width[:, None]] = np.where(
            active, np.cumsum(active) - 1, -1
        )[P.indices]
        u, trace = np.zeros_like(f), np.zeros((2, 2))
        buffers = (*packed, cells, k, slots, width, fixed, f, u, trace)
        self.assertTrue(all(a.flags.c_contiguous for a in buffers))
        solve = self.cycle.two_variable if variable else self.cycle.two_level
        solve.argtypes = [ct.c_int] * 3 + [ct.c_void_p] * len(buffers)
        status = solve(
            int(active.sum()), len(xyz), len(cells), *(a.ctypes.data for a in buffers)
        )
        self.assertEqual(status, 0)
        self.assertFalse(u[:, fixed].any())
        self.assertLess(trace[:, 1].max(), 1e-9)
        np.testing.assert_allclose(u[:, ~fixed], expected, rtol=1e-7, atol=1e-11)
        residual = u.reshape(2, -1)[:, free] @ K - f.reshape(2, -1)[:, free]
        self.assertLess(np.linalg.norm(residual) / np.linalg.norm(f), 1e-9)

    def test_shared_stiffness(self):
        self.check_solvers(False)

    def test_distinct_stiffness(self):
        self.check_solvers(True)
