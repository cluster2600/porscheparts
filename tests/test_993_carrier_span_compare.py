"""Binary surface quality and sampled point-to-triangle comparison controls."""

import hashlib
import importlib.util
from pathlib import Path
import struct
from tempfile import TemporaryDirectory
import unittest

import numpy as np

SOURCE = (
    Path(__file__).resolve().parents[1]
    / "parts/993-eng-carrier-0001/source/picogk-span-20261230/compare.py"
)
SPEC = importlib.util.spec_from_file_location("span_compare", SOURCE)
comparison = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(comparison)
PATCH_SPEC = importlib.util.spec_from_file_location(
    "span_patch", SOURCE.with_name("verify_patch.py")
)
patch = importlib.util.module_from_spec(PATCH_SPEC)
PATCH_SPEC.loader.exec_module(patch)


def box(size):
    vertices = np.array(
        [[x, y, z] for z in (0, 1) for y in (0, 1) for x in (0, 1)], dtype=float
    ) * size
    quads = [
        (0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4),
        (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5),
    ]
    return vertices[[t for a, b, c, d in quads for t in ((a, b, c), (a, c, d))]]


class ComparisonTests(unittest.TestCase):
    def setUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)

    def write(self, name, triangles):
        path = self.root / name
        with path.open("wb") as stream:
            stream.write(struct.pack("<80sI", b"synthetic", len(triangles)))
            for a, b, c in triangles:
                n = np.cross(b - a, c - a)
                stream.write(struct.pack("<12fH", *n, *a, *b, *c, 0))
        return path

    def test_coplanar_subdivision(self):
        original = box([24, 6, 2]) + [300, -300, -1]
        a, b, c = original[0]
        midpoint = (a + b + c) / 3
        split = np.concatenate([
            [[a, b, midpoint], [b, c, midpoint], [c, a, midpoint]], original[1:]
        ])
        first = self.write("input.stl", original)
        report = comparison.compare(first, self.write("split.stl", split))
        self.assertEqual(report["retained"]["stl_sha256"], hashlib.sha256(first.read_bytes()).hexdigest())
        self.assertEqual(report["retained"]["signed_volume_mm3"], 288)
        self.assertEqual(report["remeshed"]["surface_area_mm2"], 408)
        self.assertEqual(report["volume_change_percent"], 0)
        angles = report["retained"]["min_angle_deg"]
        self.assertAlmostEqual(angles["minimum"], np.degrees(np.arctan(2 / 24)))
        self.assertAlmostEqual(angles["fraction_below"]["10"], 1 / 3)
        for direction, vertices, faces in (
            ("sampled_retained_to_remeshed", 8, 12),
            ("sampled_remeshed_to_retained", 9, 14),
        ):
            data = report[direction]
            self.assertEqual(data["vertices"]["samples"], vertices)
            self.assertEqual(data["face_centroids"]["samples"], faces)
            for item in data.values():
                self.assertLess(item["max_mm"], 1e-10)
        self.assertIsNone(report["continuous_hausdorff_upper_bound_mm"])

    def test_direction_and_scale(self):
        small = self.write("inner.stl", box(2) - 1)
        large = self.write("outer.stl", box(4) - 2)
        report = comparison.compare(small, large)
        self.assertEqual(report["volume_change_percent"], 700)
        outward = report["sampled_retained_to_remeshed"]
        inward = report["sampled_remeshed_to_retained"]
        self.assertAlmostEqual(outward["vertices"]["max_mm"], 1)
        self.assertAlmostEqual(inward["vertices"]["max_mm"], np.sqrt(3))
        self.assertAlmostEqual(inward["face_centroids"]["p99_mm"], 1)

    def test_local_patch_bounded_motion_and_winding(self):
        # Split the x-directed edge shared by the bottom and front faces.
        original = box(1)
        p = np.array([1 / 256, 0, 0])
        a, b, c = original[1]
        d, e, f = original[4]
        self.assertTrue(np.array_equal([c, a], [e, d]))
        split = np.concatenate([
            np.delete(original, [1, 4], axis=0),
            [[c, p, b], [p, a, b], [d, p, f], [p, e, f]],
        ])
        source = self.write("split.stl", split)
        repaired = original[::-1].copy()
        repaired[np.all(repaired == 0, axis=2)] = p / 2
        target = self.write("reordered.stl", repaired)
        report = patch.verify(source, target, 0.007)
        self.assertEqual(report["collapsed_edges"], 1)
        self.assertEqual(report["removed_faces"], 2)
        self.assertEqual(report["exact_max_squared_motion_mm2"], "1/262144")
        self.assertEqual(report["continuous_hausdorff_upper_bound_mm"], 1 / 512)
        flipped = repaired.copy()
        flipped[0] = repaired[0, ::-1]
        displaced = repaired.copy()
        displaced[0, 0, 1] += 1 / 1024
        for altered in (flipped, displaced):
            with self.assertRaisesRegex(ValueError, "Oriented faces"):
                patch.verify(source, self.write("tampered.stl", altered), 0.007)

    def test_invalid_input(self):
        for bad in (box(2)[:, ::-1], box([0, 1, 1]), box(1) * np.nan):
            with self.assertRaises(ValueError):
                comparison.describe(self.write("bad.stl", bad))
        path = self.write("short.stl", box(1))
        path.write_bytes(path.read_bytes()[:-1])
        with self.assertRaisesRegex(ValueError, "size"):
            comparison.describe(path)


if __name__ == "__main__":
    unittest.main()
