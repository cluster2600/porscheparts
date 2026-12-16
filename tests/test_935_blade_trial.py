"""Private-scan-free checks of the 935 chord and projected root trials."""

import json
import sys
import unittest
from pathlib import Path

import numpy as np

SOURCE = Path(__file__).resolve().parents[1] / "twins/935-horizontal-fan-cad-twin/source"
sys.path.insert(0, str(SOURCE))
try:
    import blade_trial as trial
finally:
    sys.path.remove(str(SOURCE))


class BladeTrial(unittest.TestCase):
    def test_caps_placement_and_observations_are_preserved(self):
        path = SOURCE.parent / "params/blade.json"
        original = json.loads(path.read_text())
        candidate = trial.fair(original)
        self.assertEqual(original, json.loads(path.read_text()))
        for key in ("blade_angular_offsets_deg", "tip_radius_mm", "sections"):
            self.assertEqual(original[key], candidate[key])
        for side in trial.SIDES:
            before, after = [blade["radial_polynomials"][side] for blade in (original, candidate)]
            self.assertEqual(before[:4] + before[-4:], after[:4] + after[-4:])
            self.assertNotEqual(before[4:-4], after[4:-4])

    def test_quadratic_camber_survives(self):
        x = np.linspace(0, 1, 25) ** 2
        coefficients = np.c_[x ** 2, 3 * x, x + 1]
        blade = {"chord_stations_x": x, "radial_polynomials": dict.fromkeys(trial.SIDES, coefficients)}
        np.testing.assert_allclose(trial.fair(blade)["radial_polynomials"]["upper"], coefficients)

    def test_area_weighted_distance_keeps_outliers(self):
        row = trial.metrics(np.array([0.3, 0.7, 5.0]), np.array([7.0, 2.0, 1.0]))
        self.assertEqual(row["within_0.5mm"], 0.7)
        self.assertEqual(row["p95_mm"], 5.0)
        self.assertEqual(row["above_3mm"], 0.1)

    def test_known_root_and_missing_drum(self):
        theta = np.linspace(np.pi, 1.5 * np.pi, 90)
        r = np.r_[np.full(80, 89), 93 + 4 * np.cos(theta), np.linspace(93, 100, 80)]
        y = np.r_[np.linspace(11.9, 4, 80), 4 + 4 * np.sin(theta), np.zeros(80)]
        fit = np.arange(len(r)) % 2 == 0
        result = trial.fit_corner(r, y, fit)
        self.assertAlmostEqual(result["trial_radius_mm"], 4, places=4)
        self.assertLess(result["arc_test_rms_mm"], 1e-5)
        self.assertGreater(result["sharp_test_rms_mm"], 0.2)
        self.assertIsNone(trial.fit_corner(r, y, fit & (y < 8))["trial_radius_mm"])
