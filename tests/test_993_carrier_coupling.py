"""Synthetic compatibility and energy tests for local H8 refinement."""

import sys
import unittest
from itertools import product
from pathlib import Path
from unittest.mock import patch

import numpy as np

SOURCE = (
    Path(__file__).resolve().parents[1]
    / "parts/993-eng-carrier-0001/source/picogk-span-20261230"
)
with patch.dict(sys.modules), patch.object(sys, "path", [str(SOURCE), *sys.path]):
    import coupled
    import fitted
    import rim

BITS = np.array(list(product((0, 1), repeat=3)))
PITCH = 0.75


def box(shape):
    size = np.array(shape) + 1
    nodes = np.indices(size).reshape(3, -1).T * PITCH
    starts = np.indices(shape).reshape(3, -1).T
    cells = np.ravel_multi_index((starts[:, None] + BITS).transpose(2, 0, 1), size)
    return nodes, cells.astype(np.int32)


class CouplingTests(unittest.TestCase):
    def split(self, shape, flags):
        x, cells = box(shape)
        take = np.array(flags, bool)
        fixed = x[:, 0] == 0
        xyz, conn, lock, P, masters, _ = coupled.mesh(x, cells, fixed, take, x)
        # Independently form the child corners by translation and scaling.
        sub = x[cells[take, 0], None, None, :] + PITCH / 2 * (BITS[:, None] + BITS)
        expected = np.vstack((x[cells[~take]], sub.reshape(-1, 8, 3)))
        np.testing.assert_array_equal(xyz[conn], expected)
        self.assertEqual(len(xyz), len(np.unique(expected.reshape(-1, 3), axis=0)))
        np.testing.assert_array_equal(lock, xyz[:, 0] == 0)
        # On a Cartesian box the nodal basis is a product of 1-D tents.
        weights = np.maximum(1 - abs(xyz[:, None] - x) / PITCH, 0).prod(2)
        np.testing.assert_array_equal(P.toarray(), weights)
        n = len(xyz) - len(masters)
        # A new point on a closed, unrefined box must follow its Q1 trace.
        lo = x[cells[~take, 0]]
        delta = xyz[:, None] - lo
        on_coarse = ((delta >= 0) & (delta <= PITCH)).all(2).any(1)
        original = (xyz % PITCH == 0).all(1)
        np.testing.assert_array_equal(on_coarse & ~original, np.arange(len(xyz)) >= n)
        for child, ids in enumerate(masters, n):
            indices = ids[ids >= 0]
            self.assertIn(len(indices), (2, 4))
            self.assertTrue((ids[len(indices) :] == -1).all())
            self.assertTrue((indices < n).all())
            np.testing.assert_array_equal(weights[indices].mean(0), weights[child])
        C = coupled.constraints(len(xyz), masters)
        np.testing.assert_array_equal(C @ weights[:n], weights)
        return xyz, n

    def test_second_split_and_nonuniform_transfer(self):
        x, c = box((2, 1, 1))
        y, corners, fixed, p, m, _ = coupled.mesh(
            x, c, x[:, 1] == PITCH, np.array([True, False]), x
        )
        take = np.zeros(len(corners), bool)
        take[1] = True
        z, _, _, q, masters, idx = coupled.mesh(y, corners, fixed, take, y, m)
        n1, n2 = len(y) - len(m), len(z) - len(masters)
        C1 = coupled.constraints(len(y), m)
        C2 = coupled.constraints(len(z), masters)
        np.testing.assert_array_equal(C2 @ z[:n2], z)
        self.assertTrue((idx[:n1] < n2).all())
        nested = q @ C1
        self.assertEqual((C2 @ nested[:n2] != nested).nnz, 0)
        support, widths, weights = rim.transfer(q @ p)
        self.assertTrue(np.any(weights == 0.75))
        self.assertTrue(np.all(weights.sum(1) == 1))
        self.assertTrue(np.all((support >= 0).sum(1) == widths))
        np.testing.assert_array_equal((x[support] * weights[:, :, None]).sum(1), z)
        take[:] = False
        take[-1] = True
        with self.assertRaisesRegex(ValueError, "Unbalanced"):
            coupled.mesh(y, corners, fixed, take, y, m)

    def test_pair_shares_four_edge_midpoints_and_one_face_centre(self):
        x, n = self.split((2, 1, 1), [True, False])
        self.assertEqual((len(x), n), (31, 26))
        self.assertEqual((x[:, 0] == 0).sum(), 9)
        self.assertTrue((x[n:, 0] == PITCH).all())

    def test_opposite_neighbours_do_not_lock_other_edges_or_faces(self):
        # All eight corners are shared. Each axial edge spans two neighbours.
        x, n = self.split((3, 1, 1), [False, True, False])
        self.assertEqual(len(x) - n, 10)
        self.assertTrue(np.isin(x[n:, 0], [PITCH, 2 * PITCH]).all())
        self.assertEqual((x[:n, 0] == 1.5 * PITCH).sum(), 9)

    def test_three_intersecting_faces_share_dependent_edges(self):
        # The cell diagonally opposite the unrefined cube meets it at a point.
        x, n = self.split((2, 2, 2), [True] * 7 + [False])
        self.assertEqual(len(x) - n, 12)  # nine distinct edges, three faces
        self.assertTrue((x[n:] >= PITCH).all())
        self.assertEqual(np.all(x[:n] == PITCH, axis=1).sum(), 1)

    def test_all_mixed_refinement_patterns_in_eight_bricks(self):
        for mask in range(1, 255):
            with self.subTest(mask=mask):
                self.split((2, 2, 2), [bool(mask >> i & 1) for i in range(8)])

    def test_coincident_but_disconnected_corner_or_edge_stays_split(self):
        cells = np.arange(16, dtype=np.int32).reshape(2, 8)
        for shift in [(1, 1, 1), (1, 1, 0)]:
            with self.subTest(shift=shift):
                x = PITCH * np.vstack((BITS, BITS + shift))
                xyz, c, _, _, masters, _ = coupled.mesh(
                    x, cells, x[:, 0] == 0, np.array([True, False]), x
                )
                self.assertEqual(masters.shape, (0, 4))
                self.assertEqual(np.all(xyz == PITCH, axis=1).sum(), 2)
                self.assertFalse(set(c[0]).intersection(c[1:].ravel()))

    def test_distorted_volume_and_affine_energy(self):
        regular, cells = box((2, 2, 1))
        x = regular.copy()
        x[:, 0] += 0.125 * x[:, 1] * x[:, 2]
        x[:, 2] += 0.0625 * regular[:, 0] * x[:, 1]
        take = np.array([False, True, True, False])
        xyz, c, _, P, masters, _ = coupled.mesh(
            x, cells, regular[:, 0] == 0, take, regular
        )
        np.testing.assert_array_equal(P @ x, xyz)
        K, volume = fitted.stiffness(xyz, c)
        _, original = fitted.stiffness(x, cells)
        self.assertAlmostEqual(volume, original, places=12)
        projected = coupled.project(K, take)
        # Check arbitrary parent nodal fields on the same leaf quadrature.
        u = np.random.default_rng(93).normal(size=x.shape)

        def work(k, v):
            return np.einsum("ei,eij,ej->", v, k, v)

        a = work(K, (P @ u)[c].reshape(-1, 24))
        b = work(projected, u[cells].reshape(-1, 24))
        np.testing.assert_allclose(a, b, rtol=1e-12)
        # Affine physical displacement with free transverse contraction.
        E, nu = fitted.h.E, fitted.h.NU
        strain = 0.001
        u = x * strain * [1, -nu, -nu]
        C = coupled.constraints(len(xyz), masters)
        v = C @ (P @ u)[: C.shape[1]]
        np.testing.assert_allclose(v, xyz * strain * [1, -nu, -nu], atol=1e-15)
        np.testing.assert_allclose(
            work(K, v[c].reshape(-1, 24)), E * strain**2 * volume, rtol=1e-12
        )
