"""Independent element, load transfer and work checks for the 993 stock study."""

import ctypes as ct
import importlib.util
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
SPEC = importlib.util.spec_from_file_location("span_h8", SOURCE / "h8.py")
h8 = importlib.util.module_from_spec(SPEC)
with patch.object(sys, "path", [str(SOURCE), *sys.path]):
    SPEC.loader.exec_module(h8)


def small_block():
    # Four applied squares, one clamped square on an orthogonal face.
    a = np.pad(np.ones((3, 5, 1), bool), 1)
    groups = [(2, np.array([[x, y, 1]])) for x in (1, 3) for y in (1, 3)]
    groups.append((1, np.array([[2, 5, 1]])))
    return a, groups


def fields():
    a, groups = small_block()
    targets = np.eye(6)
    for factor in (1, 2, 4):
        grid = a.repeat(factor, 0).repeat(factor, 1).repeat(factor, 2)
        xyz, cells, ids, _ = h8.connectivity(grid, 0, h8.H / factor)
        fixed, force = h8.loads(grid, cells, xyz, factor, groups, np.zeros(3), targets)
        yield grid, xyz, cells, ids, fixed, force


class CarrierSpanH8(unittest.TestCase):
    def test_affine_uniaxial_patch_and_rigid_modes(self):
        h = 3.0
        ke, grad, lam, mu = h8.brick(h, h8.E, h8.NU)
        x = h * h8.CORNERS
        eps = 0.001
        u = x * eps * np.array([1, -h8.NU, -h8.NU])
        expected = h8.E * eps**2 * h**3
        self.assertEqual(np.count_nonzero(abs(np.linalg.eigvalsh(ke)) < 1e-7), 6)
        np.testing.assert_allclose(ke, ke.T, atol=1e-10)
        self.assertAlmostEqual(u.ravel() @ ke @ u.ravel(), expected, places=12)
        self.assertAlmostEqual(
            h8.increment(u, np.arange(8)[None], grad, lam, mu, h), expected, places=12
        )

    def test_edge_contact_keeps_two_independent_node_sets(self):
        a = np.zeros((2, 2, 1), bool)
        a[0, 0, 0] = a[1, 1, 0] = True
        xyz, cells, _, splits = h8.connectivity(a, 0, 1.0)
        self.assertEqual((len(xyz), splits), (16, 2))
        self.assertFalse(set(cells[0]).intersection(cells[1]))

    def test_all_six_wrenches_preserve_virtual_work_through_two_splits(self):
        parent = None
        for grid, xyz, cells, ids, fixed, f in fields():
            np.testing.assert_allclose(f.sum(axis=1), np.eye(6)[:, :3], atol=1e-10)
            np.testing.assert_allclose(
                np.cross(xyz, f).sum(axis=1), 100 * np.eye(6)[:, 3:], atol=1e-10
            )
            self.assertFalse(f[:, fixed].any())
            if parent is not None:
                old, points, elements, clamp, forces = parent
                P = h8.refine_map(old, elements, cells, ids, len(xyz))
                np.testing.assert_array_equal(P @ points, xyz)
                self.assertTrue(np.all((P @ clamp.astype(float))[fixed] == 1))
                for coarse, fine in zip(forces, f, strict=True):
                    np.testing.assert_allclose(P.T @ fine, coarse, atol=1e-12)
            parent = grid, xyz, cells, fixed, f

    def test_refuses_covered_face_and_wrong_balance(self):
        grid, groups = small_block()
        grid[1, 1, 2] = True
        xyz, cells, _, _ = h8.connectivity(grid, 0, 3.0)
        with self.assertRaisesRegex(ValueError, "Changed boundary"):
            h8.loads(grid, cells, xyz, 1, groups, np.zeros(3), np.eye(6))
        _, xyz, cells, _, fixed, f = next(fields())
        _, grad, lam, mu = h8.brick(3.0, h8.E, h8.NU)
        with self.assertRaisesRegex(ValueError, "Elastic balance failed"):
            h8.recover(xyz, cells, fixed, f[0], f[0], grad, lam, mu, 3.0)

    def test_multi_load_matches_independent_dense_assembly(self):
        _, xyz, cells, _, fixed, f = next(fields())
        ke, grad, lam, mu = h8.brick(3.0, h8.E, h8.NU)
        matrix = np.zeros((xyz.size, xyz.size))
        for cell in cells:
            indices = (3 * cell[:, None] + np.arange(3)).ravel()
            matrix[np.ix_(indices, indices)] += ke
        free = np.repeat(~fixed, 3)
        rhs = f[:, ~fixed].reshape(len(f), -1)
        expected = np.linalg.solve(matrix[np.ix_(free, free)], rhs.T).T
        u = np.zeros_like(f)
        u[:, ~fixed] = expected.reshape(len(f), -1, 3)
        if sys.platform == "darwin" and shutil.which("clang++"):
            with TemporaryDirectory() as folder:
                library = Path(folder) / "h8.dylib"
                subprocess.run(
                    [
                        "clang++",
                        "-std=c++17",
                        "-O3",
                        "-dynamiclib",
                        str(SOURCE / "h8.cpp"),
                        "-framework",
                        "Accelerate",
                        "-o",
                        str(library),
                    ],
                    check=True,
                )
                u, _ = h8.solve(ct.CDLL(str(library)), ke, cells, fixed, f)
            np.testing.assert_allclose(
                u[:, ~fixed].reshape(len(f), -1), expected, rtol=1e-9, atol=1e-12
            )
        for i in range(6):
            row = h8.recover(xyz, cells, fixed, u[i], f[i], grad, lam, mu, 3.0)
            self.assertAlmostEqual(
                row["work_Nmm"], 2 * row["strain_energy_Nmm"], places=11
            )
            np.testing.assert_allclose(row["reaction_N"], -np.eye(6)[i, :3], atol=1e-9)
            np.testing.assert_allclose(
                row["reaction_moment_about_O_Nmm"], -100 * np.eye(6)[i, 3:], atol=1e-9
            )
