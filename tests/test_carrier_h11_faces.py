"""Synthetic controls for the 993 carrier mixed edge and face refinement."""

import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from types import ModuleType
from unittest.mock import patch

try:
    import numpy as np
except ImportError as exc:
    raise unittest.SkipTest("NumPy required for carrier face controls") from exc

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
    import altface
    import altverify
    import facebound
    import verify_plan


EIGEN = next(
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


class MixedCarrierFaces(unittest.TestCase):
    def setUp(self):
        self.vertices = np.array(
            [
                [0.0, 0.0, 0.0],
                [1.0, 0.0, 0.0],
                [0.0, 1.0, 0.0],
                [0.0, 0.0, 1.0],
                [0.0, 0.0, -1.0],
            ]
        )
        self.cells = np.array([[0, 1, 2, 3], [0, 2, 1, 4]], np.int32)
        self.faces = np.array([[0, 1, 2]], np.int64)
        self.parents = np.array([0, 1], np.int64)
        self.coeffs = np.array([[1, 1, 2]], np.int64)
        self.point = np.array([[0.25, 0.5, 0.0]])
        self.children = np.stack(
            [np.where(self.cells == i, 5, self.cells) for i in range(3)], axis=1
        )

    def test_exact_frame_and_interior_gate(self):
        self.assertEqual(len(altface.barycentrics(18)), 712)
        self.assertEqual(len(altface.barycentrics(32)), 4267)

        def check(point, num):
            altverify.exact_faces(self.vertices, self.faces, num, point)

        check(self.point, self.coeffs)
        check(self.point, self.coeffs * 3)
        bad = self.point.copy()
        bad[0, 1] = np.nextafter(bad[0, 1], 1.0)
        with self.assertRaisesRegex(ValueError, "Inexact"):
            check(bad, self.coeffs)
        with self.assertRaisesRegex(ValueError, "Noninterior"):
            check(self.point, np.array([[1, 1, 0]]))

    def test_children_match_each_face_corner_and_positive_orientation(self):
        def check(children):
            return altverify.partition(
                self.cells, self.parents, children, self.faces, 5
            )

        np.testing.assert_array_equal(check(self.children), [3, 4])
        verify_plan.quality(self.vertices, self.point, self.children.reshape(-1, 4))
        wrong = self.children.copy()
        wrong[1, 0] = wrong[1, 1]
        with self.assertRaisesRegex(ValueError, "Bad face child"):
            check(wrong)
        flipped = self.children.copy()
        flipped[0, 0] = flipped[0, 0, [1, 0, 2, 3]]
        with self.assertRaisesRegex(ValueError, "orientation"):
            verify_plan.quality(self.vertices, self.point, flipped.reshape(-1, 4))

    @unittest.skipUnless(
        shutil.which("clang++") and EIGEN,
        "Native face bound needs clang++ and Eigen",
    )
    def test_relaxed_face_bound(self):
        with tempfile.TemporaryDirectory() as tmp:
            lib = facebound.native(Path(tmp) / "facebound.dylib", EIGEN)
            controls = facebound.controls(lib)
            self.assertEqual(controls["dyadic_valid"], 121)
            self.assertTrue(controls["continuous"])

    @unittest.skipUnless(shutil.which("clang++"), "Native incidence needs clang++")
    def test_actual_face_incidence(self):
        with tempfile.TemporaryDirectory() as tmp:
            altverify.face_incidence(self.cells, self.faces, Path(tmp))
            # Same triangle, now incident to only one tetrahedron.
            with self.assertRaisesRegex(ValueError, "incidence"):
                altverify.face_incidence(self.cells[:1], self.faces, Path(tmp))
