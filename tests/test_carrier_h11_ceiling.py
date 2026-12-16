"""Check disjoint-star bounds against small exhaustive reference cases."""

import os
import sys
import unittest
from pathlib import Path
from types import ModuleType
from unittest.mock import patch

try:
    import numpy as np
except ImportError as exc:
    raise unittest.SkipTest("NumPy required for carrier ceiling controls") from exc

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
    import mixed_ceiling as mixed
    from cavity_probe import orientation
    from cavity_boundary import boundary, candidates, incidence, prune


class MixedCeiling(unittest.TestCase):
    def test_shared_free_parent_preserves_edge_conflict(self):
        # The two edges share parent 0. Parents 1 and 3 can only use edges.
        w = np.array([0.01, 0.21, 0.11, 0.19, 0.09])
        mask = np.array([False, True, False, True, False])
        weights = mixed.allocate(w, mask)
        parents = np.array([0, 1, 2, 0, 3, 4], np.int32)
        starts = np.array([0, 3, 6], np.int64)
        prices = np.zeros(5, np.int64)
        prices[0] = int(0.21 * mixed.UNITS)
        proof = mixed.certify(weights, parents, starts, prices)
        bound = mixed.combine(w.sum(), weights.sum(), proof)
        # Free credit for 0, 2, 4 and the more valuable of 1 and 3.
        self.assertGreaterEqual(bound["optimistic_upper"], 0.42)
        self.assertAlmostEqual(bound["optimistic_upper"], 0.42, places=10)
        self.assertTrue(bound["below_half"])

    def test_free_face_substitution_and_bad_price_remain_optimistic(self):
        w = np.array([0.15, 0.25, 0.15, 0.1, 0.2])
        parents = np.array([0, 1, 2, 0, 3, 4], np.int32)
        starts = np.array([0, 3, 6], np.int64)
        # The possible face on 1 and 2 can coexist with edge [0, 3, 4].
        mask = np.array([True, False, False, True, True])
        weights = mixed.allocate(w, mask)
        proof = mixed.certify(weights, parents, starts, np.zeros(5, np.int64))
        result = mixed.combine(w.sum(), weights.sum(), proof)
        self.assertEqual(result["optimistic_upper"], w.sum())
        self.assertFalse(result["below_half"])
        self.assertEqual(proof["stars_with_shortfall"], 2)

    def test_invalid_price_or_mask_refused(self):
        with self.assertRaises(ValueError):
            mixed.allocate(np.ones(4), np.ones(3, bool))
        with self.assertRaises(ValueError):
            mixed.certify(
                np.ones(3) / 4,
                np.arange(3, dtype=np.int32),
                np.array([0, 3], np.int64),
                np.array([0, -1, 2], np.int64),
            )

    def test_swap_signs_inside_on_edge_and_outside(self):
        base = [[0, 0, 0], [1, 0, 0], [0, 1, 0]]
        for x, expected in (
            (0.25, "local_signs_pass"),
            (0.5, "zero_volume"),
            (0.75, "opposite_signs"),
        ):
            apex = [[x, x, 1], [x, x, -1]]
            for order in (base, base[::-1]):
                self.assertEqual(orientation(order + apex), expected)
        with self.assertRaises(ValueError):
            orientation(base + [[0, 0, 1], [0, 0, 2]])

    def test_fixed_boundary_can_accept_a_real_alternative(self):
        # Two tetrahedra with the apices projecting inside the shared face.
        xyz = np.array(
            [[0, 0, 0], [1, 0, 0], [0, 1, 0], [0.25, 0.25, 1], [0.25, 0.25, -1]]
        )
        source = [(0, 1, 2, 3), (0, 2, 1, 4)]
        target = boundary(source)
        self.assertEqual(len(target), 6)
        pool = candidates(list(range(5)), xyz)
        other = {i for i, t in enumerate(pool) if {3, 4}.issubset(t)}
        self.assertEqual(len(other), 3)
        self.assertEqual(boundary([pool[i] for i in other]), target)
        graph = incidence(pool)
        self.assertEqual(prune(graph, target, other)["surviving_candidates"], 3)
        self.assertGreater(
            prune(graph, target, {min(other)})["missing_boundary_faces"], 0
        )

    def test_flat_tetrahedron_is_excluded(self):
        xyz = np.array([[0, 0, 0], [1, 0, 0], [0, 1, 0], [1, 1, 0]])
        self.assertEqual(candidates(list(range(4)), xyz), [])
