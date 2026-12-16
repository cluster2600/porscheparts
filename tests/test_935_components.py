"""Synthetic controls for the private horizontal fan component study."""
from importlib.util import find_spec
from pathlib import Path
import sys
import unittest

import numpy as np

SOURCE = Path(__file__).resolve().parents[1]/"twins/935-horizontal-fan-cad-twin/source"
HAVE_PROFILE = find_spec("scipy") and find_spec("shapely")
HAVE_MESH = find_spec("manifold3d") and find_spec("fcl") and find_spec("scipy")
sys.path[:0] = [str(SOURCE/"component_review"), str(SOURCE)]
try:
    if HAVE_PROFILE:
        import prepare as profile
    if HAVE_MESH:
        import insertion
        import seats
        import sweep
finally:
    del sys.path[:2]


@unittest.skipUnless(HAVE_PROFILE, "SciPy and Shapely")
class Profile(unittest.TestCase):
    def test_wrap_and_partial_coverage(self):
        n = 704
        t = np.arange(n)*2*np.pi/n
        r = 11.3+.48*np.cos(22*t)
        xy = np.c_[np.cos(t), np.sin(t)]*r[:, None]
        v = np.vstack([np.c_[xy, np.zeros(n)], np.c_[xy, 2*np.ones(n)]])
        i = np.arange(n)
        j = (i+1)%n
        f = np.vstack([np.c_[i, j, j+n], np.c_[i, j+n, i+n]])
        base = profile.swept_profile(v, f, n=n)
        self.assertTrue(np.all(base >= r))
        relief = profile.buffered(base, .125)
        self.assertTrue(np.all(relief > base))
        self.assertEqual(profile.lobes(relief), 22)
        with self.assertRaisesRegex(ValueError, "coverage"):
            profile.swept_profile(v, f[f[:, 0] > 10], n=n)
        with self.assertRaisesRegex(ValueError, "no shaft"):
            profile.swept_profile(v, f, start=4)


@unittest.skipUnless(HAVE_MESH, "Manifold, FCL and SciPy")
class Components(unittest.TestCase):
    def test_approach_catches_midcourse_blockage_from_both_sides(self):
        f = np.array([[0, 1, 2]])
        a = np.array([[-1., 0, -.2], [1., 0, -.2], [0, 0, .2]])
        moving = insertion.surface(a, f)
        for sign in (-1, 1):
            b = np.array([[-1., -1, 0], [1., -1, 0], [0., 1, 0]])+[0, 0, sign*3]
            fixed = {"plate": insertion.surface(b, f)}
            result = insertion.approach(moving, fixed, sign, .25)
            self.assertEqual(result["first_hits_mm"], {"plate": sign*3})
            self.assertFalse(insertion.approach(moving, fixed, -sign, .25)["first_hits_mm"])
            np.testing.assert_allclose(moving[0].getTranslation(), np.zeros(3))

    def test_route_has_unique_bodies_and_retains_access(self):
        order = [name for name, _ in insertion.sequence()]
        self.assertEqual(len(order), 44)
        self.assertEqual(len(set(order)), 44)
        for a, b in (("Hub", "Bearing"), ("Bearing", "Retainer"), ("Retainer", "Drive"),
                     ("Drive", "Washer"), ("Nut", "Coupling"), ("StrapBD", "StrapAC")):
            self.assertLess(order.index(a), order.index(b))

    def test_seats_preserve_clear_side_and_non_contact(self):
        xyz = np.array([[21., 0, 14.246], [21., 0, 14.265], [19., 0, 19.4],
                        [14., 0, 26.275], [12., 0, 26.24]], dtype=np.float32)
        original = xyz.copy()
        seats.project("Hub", xyz, {})
        np.testing.assert_array_equal(xyz[:, :2], original[:, :2])
        np.testing.assert_allclose(xyz[:, 2], [14.25, 14.265, 19.4, 26.27, 26.24])

    def test_radial_bound_reports_obstruction_and_empty_bins(self):
        low = np.array([.5, 2., 1., np.inf])
        high = np.array([1., .3, 1.25, .2])
        result = sweep.bound(low, high, ["a", "b", "c", "d"], .1, .1)
        self.assertEqual(result["lower_bound_mm"], -.25)
        self.assertEqual(result["limiting_part"], "c")
        with self.assertRaisesRegex(ValueError, "no common"):
            sweep.bound(low, high, ["a", "b", "c", "d"], .1, .3)
