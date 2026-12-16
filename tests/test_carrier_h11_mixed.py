"""Control the fine-to-coarse stress map for edge and face stars together."""

import importlib
import os
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

try:
    import numpy as np
except ImportError:
    np = None

SOURCE = (
    Path(__file__).resolve().parents[1]
    / "parts/993-eng-carrier-0001/source/h11-recovery-20261216"
)


@unittest.skipIf(np is None, "Requires NumPy")
class MixedMapTests(unittest.TestCase):
    def setUp(self):
        with (
            patch.dict(os.environ),
            patch.object(sys, "path", [str(SOURCE), *sys.path]),
            patch.dict(sys.modules),
        ):
            self.check = importlib.import_module("mixed").check_map
        self.source = np.array(
            [
                [0, 1, 2, 3],
                [0, 1, 3, 4],
                [0, 1, 4, 2],
                [5, 6, 7, 8],
                [5, 7, 6, 9],
                [8, 7, 6, 10],
            ]
        )
        self.plan = dict(
            edges=np.array([[0, 1]]),
            faces=np.array([[5, 6, 7]]),
            points=np.zeros((2, 3)),
            serialized_points=np.zeros((2, 3)),
            offsets=np.array([0, 3]),
            parents=np.arange(5),
            appended_parents=np.array([0, 1, 2, 3, 3, 4, 4]),
        )
        first = self.source[:5].copy()
        first[:3, 0] = 11
        first[3:, 0] = 12
        appended = self.source[self.plan["appended_parents"]]
        appended[:3, 1] = 11
        appended[[3, 5], 1] = 12
        appended[[4, 6], 2] = 12
        self.fine = np.vstack([first, self.source[5:], appended])
        self.plan["children"] = np.vstack([first, appended])

    def test_mixed_map_tail_and_pivots(self):
        self.fine[0] = self.plan["children"][0] = self.fine[0, [1, 0, 3, 2]]
        m = self.check(self.source, self.fine, self.plan, 11)
        self.assertEqual((m["unchanged_cells"], m["appended_cells"]), (1, 7))

    def test_refuse_overlapping_face_children_even_if_plan_agrees(self):
        self.fine[-1] = self.plan["children"][-1] = self.fine[-2]
        with self.assertRaisesRegex(ValueError, "partition"):
            self.check(self.source, self.fine, self.plan, 11)

    def test_refuse_swapped_stress_parent(self):
        self.plan["appended_parents"][-1] = 3
        with self.assertRaisesRegex(ValueError, "Appended parent"):
            self.check(self.source, self.fine, self.plan, 11)

    def test_refuse_unplanned_edit(self):
        self.fine[5, 0] = 9
        with self.assertRaisesRegex(ValueError, "Unplanned"):
            self.check(self.source, self.fine, self.plan, 11)
