"""Synthetic controls for the 935 inspection study. No source scans or photographs."""
from pathlib import Path
import sys
import unittest

import numpy as np

SOURCE = Path(__file__).resolve().parents[1]/"twins/935-horizontal-fan-cad-twin/source"
sys.path.insert(0, str(SOURCE))
try:
    import mount_scene
    import mount_screen as mount
    import mount_trial as trial
    import photo_mount as photo
    import retention_test
finally:
    sys.path.pop(0)


class Mount(unittest.TestCase):
    def test_sector_wraps_and_rejects_missing_coverage(self):
        a = np.deg2rad(np.tile([155, 165, 175, -175, -165], 12))
        z = np.repeat(np.arange(-14.5, -2.5), 5)
        v = np.c_[11*np.cos(a), 11*np.sin(a), z]
        subset, limits = mount.covered_sector(v)
        self.assertEqual(limits, [150, 200])
        self.assertEqual(len(subset), len(v))
        with self.assertRaises(ValueError):
            mount.covered_sector(v[:-5])

    def test_projection_includes_interior_and_segments(self):
        triangles = np.array([[[2., 0], [-1, -2], [-1, 2]],
                              [[-1, 3], [1, 3], [1, 4]], [[3, 4], [3, 4], [3, 4]]])
        lo, hi = mount.radial_limits(triangles)
        np.testing.assert_allclose(lo, [0, 3, 5])
        np.testing.assert_allclose(hi, [np.sqrt(5), np.sqrt(17), 5])

    def test_envelope_covers_all_touched_cells(self):
        v = np.array([[2., 0., 3.], [0., 2., 4.], [0., 0., 2.]])
        f = np.array([[0, 1, 2]])
        low = mount.envelope(v, f, True, .25)
        high = mount.envelope(v, f, False, .25)
        self.assertTrue(np.all(low[:9] == 2))
        self.assertTrue(np.all(high[:9] == 4))
        self.assertTrue(np.isinf(low[9:]).all())

    def test_alternate_band_spectrum(self):
        a = np.tile(np.arange(144)*np.pi/72, 8)
        z = np.repeat(np.arange(8)+.5, 144)
        r = 11 + .2*np.cos(26*a-.9)+.05*np.sin(a)
        result = mount.spectrum(np.c_[r*np.cos(a), r*np.sin(a), z], 0)
        self.assertEqual(result["top_three"][0], 26)
        self.assertAlmostEqual(result["orders"][26]["mean_rms_mm"], 0)
        with self.assertRaises(ValueError):
            mount.spectrum(np.array([[1., 2., 3.]]), 0)

    def test_two_pair_rotation_and_fixed_square(self):
        a = np.deg2rad([12, 67, 192, 247])
        layout = mount_scene.square_test(27*np.c_[np.cos(a), np.sin(a)])
        self.assertAlmostEqual(abs(layout["relative_rotation_deg"]), 35)
        self.assertAlmostEqual(layout["two_pair_rms_mm"], 0.)
        self.assertGreater(layout["fixed_rms_mm"], 7.)
        self.assertAlmostEqual(mount_scene.square_test(layout["square_xy_mm"])["fixed_rms_mm"], 0.)
        with self.assertRaises(ValueError):
            mount_scene.square_test(np.zeros((4, 2)))

    def test_rectified_square_with_hidden_heads(self):
        a = np.arange(8)*np.pi/4
        outer = np.c_[np.cos(a), np.sin(a)] @ np.array([[10., 5.], [-4., 7.]])+50
        ring = list(outer)
        ring[1:3] = [None, None]
        result = photo.rectify(ring, outer[::2]+[6, -20])
        np.testing.assert_allclose(result["gaps_deg"], 90.)
        with self.assertRaises(ValueError):
            photo.rectify(ring, outer)

    def test_photographic_counter_on_other_order(self):
        yy, xx = np.mgrid[-45:46, -45:46]
        r = np.hypot(xx, yy)
        edge = 30+1.7*np.cos(17*np.arctan2(yy, xx))
        image = np.clip(120*(r-edge)+120, 0, 255)
        row = photo.count(image, [45, 45], 120)
        self.assertEqual((row["dominant_order"], row["peaks"]), (17, 17))
        with self.assertRaises(ValueError):
            photo.count(np.zeros_like(image), [45, 45], 120)

    def test_tip_handedness_with_unrelated_period(self):
        a = np.tile(np.arange(40)*np.pi/20, 35)
        z = np.repeat(np.arange(35)*.2+.1, 40)
        r = 9+.17*np.sin(2*np.pi*z/1.23+a)
        v = np.c_[r*np.cos(a), r*np.sin(a), z]
        data = retention_test.compare_tip(v, 0, 7)
        for parity in (0, 1):
            best = min((x for x in data["fits"] if x["train_parity"] == parity),
                       key=lambda row: row["test_rms_mm"])
            self.assertEqual((best["order"], best["axial_period_mm"]), (-1, 1.23))
            self.assertLess(best["test_rms_mm"], 1e-10)
        with self.assertRaises(ValueError):
            retention_test.compare_tip(v, 0, 1)

    def test_worst_phase_exposes_interference(self):
        theta = np.arange(1500)*2*np.pi/1500
        fit = {"mean_diameter_mm": 22, "cos_sin_mm": [.4, 0., 0., 0.]}
        r = 11+.4*np.cos(theta*22)
        series = trial.profiles(np.c_[r*np.cos(theta), r*np.sin(theta), theta], fit)
        rows = {v["trial"]: v for v in series if v["order"] == 22}
        self.assertLess(rows["indexed"]["rms_mm"], 1e-10)
        self.assertGreater(rows["half_pitch"]["rms_mm"], .5)
        self.assertEqual(rows["best_rms"]["outside"]["0.2"], 0)
