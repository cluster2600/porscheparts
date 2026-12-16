"""No private geometry required for these checks of the 935 disc witness."""
from pathlib import Path
import sys
import unittest

import numpy as np

SOURCE = Path(__file__).resolve().parents[1]/"twins/935-horizontal-fan-cad-twin/source"
sys.path.insert(0, str(SOURCE/"component_review"))
try:
    import disc_load
finally:
    sys.path.pop(0)


class DiscLoad(unittest.TestCase):
    def test_affine_patch_uniaxial_and_rigid_rotation(self):
        # A 4 x 2 mm patch of thickness 3 mm in uniaxial plane stress.
        x = np.array([[0., 0.], [4., 0.], [4., 2.], [0., 2.], [2., 1.]])
        f = np.array([[0, 1, 4], [1, 2, 4], [2, 3, 4], [3, 0, 4]])
        k, b, dofs, area = disc_load.stiffness(x, f, 3., 10., .49)
        self.assertAlmostEqual(area.sum(), 8.)
        u = (x*[.01, -.0049]).ravel()
        reactions = (k@u).reshape(-1, 2)
        self.assertAlmostEqual(reactions[[1, 2], 0].sum(), 10*.01*3*2)
        np.testing.assert_allclose(reactions[:, 1], 0, atol=1e-12)
        np.testing.assert_allclose(reactions[4], 0, atol=1e-12)
        self.assertAlmostEqual(.5*u@(k@u), .5*10*.01**2*8*3)
        spin = np.c_[-x[:, 1], x[:, 0]].ravel()
        np.testing.assert_allclose(k@spin, 0, atol=1e-12)
        np.testing.assert_allclose(b@spin[dofs, None], 0, atol=1e-12)
        with self.assertRaises(ValueError):
            disc_load.stiffness(x, f[:, ::-1], 3., 10., .49)

    def test_gap_is_per_pair_and_angles_are_in_degrees(self):
        self.assertEqual(disc_load.takeup(25, 0), 0)
        self.assertAlmostEqual(disc_load.takeup(25, 50*np.sin(np.pi/24)), 30.)
        with self.assertRaises(ValueError):
            disc_load.takeup(25, -1)

    def test_dual_pair_stiffness_scales_linearly_with_modulus(self):
        # Four symmetric, fully constrained corners around one free vertex.
        x = np.array([[2., 0.], [0., 2.], [-2., 0.], [0., -2.], [0., 0.]])
        f = np.array([[0, 1, 4], [1, 2, 4], [2, 3, 4], [3, 0, 4]])
        groups = [np.array([i]) for i in range(4)]
        one = disc_load.solve(x, f, groups, 1., 10.)[0]
        two = disc_load.solve(x, f, groups, 1., 20.)[0]
        self.assertAlmostEqual(two["stiffness_Nm_rad"], 2*one["stiffness_Nm_rad"])
        self.assertLess(one["relative_moment_error"], 1e-10)
        case = disc_load.scenarios(one, 25)[0]
        self.assertAlmostEqual(case["equivalent_force_per_pin_N"], 100.)
