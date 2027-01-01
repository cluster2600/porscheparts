"""Compare the coupled H8 operator against dense constraint elimination."""

import ctypes as ct
import sys
import unittest
from unittest.mock import patch

import numpy as np
from carrier_native import SOURCE, library


def transfer(points, parents, indices):
    # Parent supports from Cartesian coordinates, including prescribed ones.
    spacing = np.unique(parents[:, 0])[1]
    mask = (np.abs(points[:, None] - parents) < spacing).all(2)
    i, j = np.nonzero(mask)
    width = mask.sum(1, dtype=np.int32)
    slots = np.full((len(points), 8), -1, np.int32)
    slots[i, np.arange(len(i)) - (width.cumsum() - width)[i]] = indices[j]
    return slots, width


class CoupledStiffness(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Check both interpolation actions directly. A converged solution
        # alone cannot establish which preconditioner produced it.
        cls.lib = library(
            "cycle",
            """
extern "C" void test_transfer(int n, int *p, int *width, unsigned char *fixed,
                              double *weights, double *fine, double *middle,
                              double *restriction, double *prolongation) {
    Fine m{n, 0, nullptr, nullptr, p, width, fixed};
    m.weights = weights;
    m.weighted<true>(fine, restriction);
    m.weighted<false>(middle, prolongation);
}
""",
        )

    def test_weighted_prolongation_and_transpose(self):
        rng = np.random.default_rng(432)
        width = np.arange(1, 9, dtype=np.int32)
        slots = np.full((8, 8), -1, np.int32)
        weights = np.zeros((8, 8))
        fixed = np.arange(8) == 4
        P = np.zeros((8, 15))
        for i, count in enumerate(width):
            s = rng.choice(P.shape[1], size=count, replace=False)
            if i == 6:
                s[1] = -1  # One prescribed middle support.
            slots[i, :count] = s
            weights[i, :count] = 2.0 ** np.arange(count)
            weights[i] /= weights[i].sum()
            if not fixed[i]:
                for slot, weight in zip(s, weights[i]):
                    if slot >= 0:
                        P[i, slot] = weight
        fine, middle = rng.normal(size=(8, 3)), rng.normal(size=(15, 3))
        r, z = np.zeros_like(middle), np.zeros_like(fine)
        buffers = (slots, width, fixed, weights, fine, middle, r, z)
        fn = self.lib.test_transfer
        fn.argtypes = [ct.c_int] + [ct.c_void_p] * len(buffers)
        fn.restype = None
        fn(len(width), *(x.ctypes.data for x in buffers))
        np.testing.assert_allclose(r, P.T @ fine, rtol=1e-14, atol=1e-15)
        np.testing.assert_allclose(z, P @ middle, rtol=1e-14, atol=1e-15)

    def test_condense_edge_and_face_with_fixed_masters(self):
        with (
            patch.dict(sys.modules),
            patch.object(sys, "path", [str(SOURCE), *sys.path]),
        ):
            import cycle
            import h8
        solve = self.lib.three_coupled
        coarse, base, _, _ = h8.connectivity(np.ones((1,) * 3, bool), 0, 4.0)
        mid, cm, _, _ = h8.connectivity(np.ones((2,) * 3, bool), 0, 2.0)
        xyz, cells, _, _ = h8.connectivity(np.ones((4,) * 3, bool), 0, 1.0)
        active = coarse[:, 0] > 0
        packed = cycle.lower_blocks(base, active, h8.brick(4.0, h8.E, h8.NU)[0])
        pm, wm = transfer(mid, coarse, np.where(active, np.cumsum(active) - 1, -1))
        fm = mid[:, 0] == 0
        km = (
            np.linspace(0.7, 1.3, len(cm))[:, None, None]
            * h8.brick(2.0, h8.E, h8.NU)[0]
        )
        k = (
            np.linspace(0.6, 1.4, len(cells))[:, None, None]
            * h8.brick(1.0, h8.E, h8.NU)[0]
        )

        # Condense one edge midpoint and one face centre onto the corners
        # of x=[0,2], y=[0,2], z=2. Two of the corners are clamped.
        ids = np.arange(len(xyz)).reshape(5, 5, 5)
        edge, face = ids[1, 0, 2], ids[1, 1, 2]
        corners = ids[:3:2, :3:2, 2].ravel()
        order = np.r_[np.delete(np.arange(len(xyz)), [edge, face]), edge, face]
        index = order.argsort()
        master = np.full((2, 4), -1, np.int32)
        master[0, :2] = index[corners[::2]]
        master[1] = index[corners]
        ff = xyz[order, 0] == 0
        ff[-2:] = True
        pf, wf = transfer(xyz[order], mid, np.where(fm, -1, np.arange(len(mid))))
        # The dense oracle assembles in the original node order.
        K = np.zeros((xyz.size, xyz.size))
        for cell, block in zip(cells, k, strict=True):
            dof = (3 * cell[:, None] + np.arange(3)).ravel()
            K[np.ix_(dof, dof)] += block
        C = np.eye(len(xyz))
        C[edge, corners[::2]] = 0.5
        C[face, corners] = 0.25
        Q = np.kron(C[:, order[~ff]], np.eye(3))
        reduced = Q.T @ K @ Q

        # The native kernel expects sorted cells, with the same permutation
        # applied to both matrix axes.
        local = index[cells].argsort(axis=1)
        cf = np.sort(index[cells], axis=1).astype(np.int32)
        dof = (3 * local[:, :, None] + np.arange(3)).reshape(len(cells), 24)
        row = cf[:, 0].argsort()
        cf = cf[row]
        kf = k[np.arange(len(cells))[:, None, None], dof[:, :, None], dof[:, None, :]][
            row
        ]
        f = np.zeros((2, len(xyz), 3))
        f[0, index[corners[2]]] = [1.0, 3.0, -2.0]
        f[1, index[ids[4, 4, 4]]] = [-4.0, 1.0, 3.0]
        rhs = f[:, ~ff].reshape(2, -1)
        expected = np.linalg.solve(reduced, rhs.T).T
        u, trace = np.zeros_like(f), np.zeros((2, 2))
        buffers = (*packed, cm, km, pm, wm, fm, cf, kf, pf, wf, ff, f, u, trace)
        self.assertTrue(all(v.flags.c_contiguous for v in buffers))
        solve.argtypes = (
            [ct.c_int] * 5 + [ct.c_void_p] * len(buffers) + [ct.c_int, ct.c_void_p]
        )
        args = (
            int(active.sum()),
            len(mid),
            len(cm),
            len(xyz),
            len(cf),
            *(v.ctypes.data for v in buffers),
            len(master),
            master.ctypes.data,
        )
        saved = master[0, 0]
        for invalid in (len(xyz) - 1, master[0, 1], -1):
            master[0, 0] = invalid
            self.assertEqual(solve(*args), 1)
        master[0, 0] = saved
        f[0, -1, 1] = 1
        self.assertEqual(solve(*args), 1)
        f[0, -1, 1] = 0
        self.assertEqual(solve(*args), 0)
        self.assertFalse(u[:, ff].any())
        actual = u[:, ~ff].reshape(2, -1)
        np.testing.assert_allclose(actual, expected, rtol=1e-7, atol=1e-11)
        residual = np.linalg.norm(actual @ reduced - rhs, axis=1) / np.linalg.norm(
            rhs, axis=1
        )
        self.assertLess(residual.max(), 1e-9)

        # Quarter points and their tensor products replace equal weights.
        weights = np.zeros((len(wf), 8))
        for i, count in enumerate(wf):
            v = np.ones(1)
            for _ in range(int(count).bit_length() - 1):
                v = np.kron(v, [0.75, 0.25])
            weights[i, :count] = v
        weighted = self.lib.three_weighted
        weighted.argtypes = [*solve.argtypes, ct.c_void_p]
        u.fill(0)
        trace.fill(0)
        self.assertEqual(weighted(*args, None), 1)
        self.assertEqual(wf[0], 1)
        saved = weights[0].copy()
        for row in ((np.nan, 0.0), (np.inf, 0.0), (0.0, 0.0), (1.0, -1.0), (0.5, 0.0)):
            weights[0, :2] = row
            self.assertEqual(weighted(*args, weights.ctypes.data), 1)
        weights[0] = saved
        i = np.flatnonzero(wf == 2)[0]
        for row in ((0.0, 1.0), (-0.5, 1.5)):
            weights[i, :2] = row
            self.assertEqual(weighted(*args, weights.ctypes.data), 1)
        weights[i, :2] = [0.75, 0.25]
        self.assertEqual(weighted(*args, weights.ctypes.data), 0)
        self.assertFalse(u[:, ff].any())
        actual = u[:, ~ff].reshape(2, -1)
        np.testing.assert_allclose(actual, expected, rtol=1e-7, atol=1e-11)
        residual = np.linalg.norm(actual @ reduced - rhs, axis=1) / np.linalg.norm(
            rhs, axis=1
        )
        self.assertLess(residual.max(), 1e-9)
