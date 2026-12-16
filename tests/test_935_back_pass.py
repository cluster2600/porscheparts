"""Private-scan-free registration, holdout and rejection witnesses."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation

SOURCE = Path(__file__).resolve().parents[1] / "twins/935-horizontal-fan-cad-twin/source"
sys.path.insert(0, str(SOURCE))
try:
    import back_pass
finally:
    sys.path.pop(0)


def fixture(*, fixed_bore=False):
    """Plant a 3-degree phase, half-degree tilt and an XY offset on rear points."""
    turn = Rotation.from_euler("zx", [3, .5], degrees=True).as_matrix()
    pivot = np.array([0., 0., -20.])
    shift = pivot - turn @ pivot + [.25, -.15, 0]
    clouds = []
    for i in range(8):
        theta = np.radians(7.5 + 45*i)
        circle = np.linspace(0, 2*np.pi, 32, endpoint=False)

        def arc(radius, height, phase):
            angle = theta + phase
            return np.column_stack((radius*np.cos(angle), radius*np.sin(angle),
                                    np.full(len(phase), height)))

        sweep = np.radians(np.linspace(-17, 17, 40))
        face = np.radians(np.r_[np.linspace(-18, -14, 15), np.linspace(14, 18, 15)])
        for rear in (False, True):
            drum = (-31, -27) if rear else (14, 20)
            ring = arc(50, -20 if rear else 0, face)
            boss = arc(1, -24 if rear else 4, circle) + [51.6*np.cos(theta), 51.6*np.sin(theta), 0]
            bore = arc(11.3, -17 if rear else -6, sweep)
            points = np.vstack([ring, boss, *[arc((88.7 if rear else 89) + .01*z, z, sweep) for z in drum]])
            if rear:
                points = points @ turn.T + shift
                if not fixed_bore:
                    bore = bore @ turn.T + shift
            clouds.extend((points, bore))
    planted = np.eye(4)
    planted[:3, :3], planted[:3, 3] = turn, shift
    return np.vstack(clouds), planted


class BackPass(unittest.TestCase):
    def test_recovers_known_rigid_mismatch_without_altering_input(self):
        points, planted = fixture()
        original = points.copy()
        result = back_pass.analyse(points, [])
        model = result["candidate"]
        np.testing.assert_allclose(model["inverse"], planted, atol=1e-8)
        np.testing.assert_allclose(np.array(model["matrix"]) @ planted, np.eye(4), atol=1e-8)
        np.testing.assert_array_equal(points, original)
        self.assertEqual(result["status"], "hypothesis_only")
        self.assertIsNone(result["axial_offset_mm"])
        self.assertFalse(result["registration_authorized"])
        self.assertFalse(result["manufacturing_authorized"])

    def test_bore_control_rejects_otherwise_good_alignment(self):
        points, _ = fixture(fixed_bore=True)
        result = back_pass.analyse(points, [])
        self.assertEqual(result["status"], "rejected")
        self.assertEqual(result["failed_checks"], ["bore"])
        self.assertEqual(result["exploratory_ablations"]["all"]["swapped"]["failed_checks"], ["bore"])

    def test_held_out_features_cannot_move_the_fit(self):
        groups = back_pass.split(fixture()[0])
        model = back_pass.fit(groups)
        for i in back_pass.CHECK:
            groups["annulus", 1, i][:, 2] = -20
        np.testing.assert_array_equal(back_pass.fit(groups)[0], model[0])
        self.assertFalse(back_pass.check(groups, model)["annulus"]["improves"])

    def test_missing_sectors_and_wrong_scan_are_refused(self):
        with self.assertRaisesRegex(ValueError, "Insufficient support"):
            back_pass.split(np.zeros((0, 3)))
        with self.assertRaisesRegex(SystemExit, "sha256"):
            back_pass.load_obj(Path(__file__), back_pass.ROTOR_SCAN_SHA256)
