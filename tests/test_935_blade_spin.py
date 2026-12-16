"""Synthetic cantilever and annular sector checks for the 935 blade screen."""
from pathlib import Path
import sys
import unittest

import numpy as np

SOURCE = Path(__file__).resolve().parents[1]/"twins/935-horizontal-fan-cad-twin/source"
sys.path.insert(0, str(SOURCE/"component_review"))
try:
    import blade_spin
finally:
    sys.path.pop(0)


class BladeSpin(unittest.TestCase):
    def test_uniform_cantilever_and_rotating_line_load(self):
        n = 12
        radius, span = .05, .1
        rho, young, area, inertia = 2700., 70e9, 1e-4, 8e-10
        k, m, spin, load = blade_spin.beam(
            np.linspace(radius, radius+span, n+1), np.full(n, area),
            np.tile(np.diag([4*inertia, inertia]), (n, 1, 1)), rho, young)
        exact = 1.875104068711961**2*np.sqrt(young*inertia/(rho*area))/(2*np.pi*span**2)
        freq, _ = blade_spin.modes(k, m, spin, 0)
        np.testing.assert_allclose(freq, [exact, 2*exact], rtol=1e-5)
        self.assertAlmostEqual(load, rho*area*span*(radius+span/2))
        self.assertGreater(blade_spin.modes(k, m, spin, 9000)[0][0], freq[0])

    def test_section_at_wrapped_angles(self):
        # An unwrapped 4 x 6 rectangle at radius 10, centred at the polar seam.
        angle = np.pi+np.array([-.2, .2, .2, -.2])
        z = np.array([-3., -3., 3., 3.])
        v = np.vstack([np.c_[r*np.cos(angle), r*np.sin(angle), z] for r in (9, 11)])
        a = np.arange(4)
        b = (a+1)%4
        faces = np.vstack([np.c_[a, b, b+4], np.c_[a, b+4, a+4]])
        area, moment = blade_spin.cut_properties(v, faces, [10.])
        self.assertAlmostEqual(area[0], 24.)
        np.testing.assert_allclose(moment[0], np.diag([32., 72.]), atol=1e-12)
        with self.assertRaises(ValueError):
            blade_spin.cut_properties(v, faces[:-1], [10.])
