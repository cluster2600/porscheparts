"""Exact projection controls for the regular-reference condition ceiling."""

import os
import sys
import unittest
from pathlib import Path
from types import ModuleType
from unittest.mock import patch

try:
    import numpy as np
except ImportError as exc:
    raise unittest.SkipTest("NumPy required for carrier condition controls") from exc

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
    import condition_bound as bound


class ConditionBound(unittest.TestCase):
    def test_six_edge_adjugate_against_normalized_svd(self):
        rng = np.random.default_rng(993)
        regular = np.array(
            [
                [1.0, 0.0, 0.0],
                [0.5, np.sqrt(0.75), 0.0],
                [0.5, np.sqrt(1.0 / 12.0), np.sqrt(2.0 / 3.0)],
            ]
        )
        for _ in range(100):
            a, b, c = rng.integers(-24, 25, (3, 3))
            m = np.stack([a, b, c, a - b, b - c, c - a])
            p = np.stack([a, b, c])
            cof = np.stack(
                [
                    bound.cross(b.tolist(), c.tolist()),
                    bound.cross(c.tolist(), a.tolist()),
                    bound.cross(a.tolist(), b.tolist()),
                ]
            )
            det = int(a @ cof[0])
            if not det:
                continue
            adj = np.vstack([cof, cof.sum(axis=0)])
            self.assertAlmostEqual(
                np.linalg.norm(m, 2) * np.linalg.norm(adj, 2) / (2 * abs(det)),
                np.linalg.cond(np.linalg.solve(regular, p)),
                delta=1.0e-8,
            )
            np.testing.assert_array_equal(
                (m.T @ m) @ (adj.T @ adj), 4 * det**2 * np.eye(3, dtype=np.int64)
            )

    def test_serialized_condition_exclusion_and_cutoffs(self):
        frame = np.array(
            [
                [0.0, 0.0, 0.0],
                [1.0, 0.0, 0.0],
                [0.0, 1.0, 0.0],
                [0.0, 0.0, 1.0],
                [0.0, 0.0, -1.0],
            ]
        )
        self.assertFalse(bound.certify(frame, 8, 500)[0])
        frame[-1, -1] = -(2.0**-21)
        self.assertTrue(bound.certify(frame, 8, 500)[0])
        self.assertFalse(bound.certify(frame, 8, 0)[0])
        self.assertTrue(bound.certify(frame[[1, 0, 2, 4, 3]] * 2.0**-200, 8, 500)[0])
        self.assertTrue(bound.certify(frame + [2.0**25, 2.0**25, 2.0**25], 8, 500)[0])

    def test_positive_tiles_never_remove_a_witness(self):
        rng = np.random.default_rng(993)
        for _ in range(25):
            frame = rng.integers(-30, 31, (5, 3)).astype(float)
            p = np.array([2.0, 3.0, 3.0]) @ frame[:3] / 8.0
            for apex in frame[3:]:
                for j in range(3):
                    corners = frame[:3].copy()
                    corners[j] = p
                    self.assertLess(np.linalg.cond(corners - apex), bound.LIMIT / 2)
            self.assertFalse(bound.certify(frame, 4, 100)[0])

    def test_strict_guard_and_optimistic_unknown(self):
        s = 2**30

        # Orthogonal legs with a short last leg give normalized kappa
        # asymptotic to sqrt(2)*s/h. Test both sides of the margin.
        def tile(h):
            return [((s, 0, 0), (0, s, 0), (0, 0, h), (0, 0, 0))] * 3

        self.assertFalse(bound.impossible(tile(s)))
        self.assertFalse(bound.impossible(tile(2000)))
        self.assertTrue(bound.impossible(tile(1000)))
        self.assertFalse(bound.impossible([((0, 0, 0),) * 4] * 3))
