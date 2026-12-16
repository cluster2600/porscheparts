"""Known geometry controls for the private drive study. No OBJ needed."""
from __future__ import annotations

from importlib.util import find_spec
from pathlib import Path
import sys
import tempfile
import unittest

import numpy as np

FAN_SOURCE = Path(__file__).resolve().parents[1] / "twins/935-horizontal-fan-cad-twin/source"
sys.path.insert(0, str(FAN_SOURCE))
try:
    import drive_datum_fit as drive
finally:
    sys.path.remove(str(FAN_SOURCE))


def specimen():
    rng = np.random.default_rng(935)
    layers = []

    def wrap(t, r, z, x=0, y=0):
        layers.append(np.column_stack((x + r * np.cos(t), y + r * np.sin(t), z)))

    for r, z in ((14, 0), (28, -4.1), (52, -34), (62, -34), (6, 36.5)):
        wrap(rng.uniform(-np.pi, np.pi, 300), r, np.full(300, z))
    t = rng.uniform(-np.pi, np.pi, 1800)
    wrap(t, 11.4 + 0.35 * np.sin(17 * t), rng.uniform(2, 18, len(t)))
    z = rng.uniform(26.2, 34.8, len(t))
    wrap(t, 9.45 + 0.25 * np.cos(2 * np.pi * z / 1.73 - t), z)
    for a in np.arange(8) * np.pi / 4:
        wrap(t[:500], 2.6, rng.uniform(-30, -14, 500), 58 * np.cos(a), 58 * np.sin(a))

    origin = np.array([103.58, -33.74, 138.72])
    axis = np.array([0.916, 0.390, -0.099])
    axis /= np.linalg.norm(axis)
    transverse = np.cross(axis, [0, 1, 0])
    transverse /= np.linalg.norm(transverse)
    matrix = np.column_stack((np.cross(transverse, axis), transverse, axis))
    return np.vstack(layers) @ matrix.T + origin, origin, axis


class DriveDatum(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.vertices, cls.origin, cls.axis = specimen()
        cls.report, cls.local = drive.measure(cls.vertices)
        cls.features = cls.report["features"]

    def test_orthonormal_proper_frame_maps_shoulder_and_tip(self):
        transform = np.array(self.report["source_to_local"])
        axes = transform[:3, :3]
        np.testing.assert_allclose(axes @ axes.T, np.eye(3), atol=1e-10)
        self.assertAlmostEqual(np.linalg.det(axes), 1)
        np.testing.assert_allclose(transform @ np.r_[self.origin, 1], [0, 0, 0, 1], atol=1e-6)
        np.testing.assert_allclose(axes @ self.axis, [0, 0, 1], atol=1e-6)
        self.assertAlmostEqual(self.features["end"]["z_mm"], 36.5)

    def test_detects_non_scan_orders_pitch_and_post_centres(self):
        lobed = self.features["lobed"]
        self.assertEqual(lobed["angular_order"], 17)
        self.assertAlmostEqual(lobed["mean_diameter_mm"], 22.8, places=5)
        self.assertFalse(lobed["held_out_mean_cylinder"]["screen_pass"])
        self.assertLess(lobed["held_out_radial"]["rms_mm"], 1e-6)
        self.assertAlmostEqual(self.features["tip"]["helical_pitch_signal_mm"], 1.73, places=5)
        self.assertEqual(len(self.features["posts"]), 8)
        for post in self.features["posts"]:
            self.assertAlmostEqual(post["radius_from_axis_mm"], 58, places=5)
            self.assertAlmostEqual(post["diameter_mm"], 5.2, places=5)

    def test_held_out_fault_rejects_plane_without_refitting(self):
        shifted = self.vertices.copy()
        shifted[1:300:2] += 0.35 * self.axis
        result, local = drive.measure(shifted)
        self.assertEqual(result["source_to_local"], self.report["source_to_local"])
        check = result["features"]["shoulder"]["held_out_axial"]
        self.assertFalse(check["screen_pass"])
        self.assertAlmostEqual(check["rms_mm"], 0.35)

    def test_large_angular_gap_fails_despite_zero_residual(self):
        t = np.linspace(-1, 1, 100)
        stats = drive.check(np.c_[np.cos(t), np.sin(t)], np.zeros(len(t)))
        self.assertFalse(stats["screen_pass"])

    def test_refuses_substituted_input(self):
        with self.assertRaisesRegex(SystemExit, "pinned"):
            drive.load_obj(Path(__file__), drive.DRIVE_SCAN_SHA256)

    @unittest.skipUnless(find_spec("build123d"), "Requires the local CAD runtime")
    def test_occt_round_trip_open_planes_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            receipt = drive.export_planes(Path(tmp) / "planes.step", self.features, self.local[1::2])
        self.assertEqual(receipt["open_planes"], 5)
        self.assertEqual(receipt["solids"], 0)
        self.assertLess(max(receipt["max_occt_minus_axial_distance_abs_mm"].values()), 1e-6)
