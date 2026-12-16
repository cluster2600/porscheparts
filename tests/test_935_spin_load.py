"""Analytic checks for isolated modal and linear hub comparisons."""
from pathlib import Path
import sys
import unittest

import numpy as np

SOURCE = Path(__file__).resolve().parents[1]/"twins/935-horizontal-fan-cad-twin/source/component_review"
sys.path.insert(0,str(SOURCE))
try:
    from hub_results import centrifugal, equilibrium, mises
    from spin import integrate, torsion
    from thread_profile import gap
finally:
    sys.path.pop(0)


class Rotor(unittest.TestCase):
    def test_metric_pitch_and_bore(self):
        phase = np.array([0., .375, .75])
        np.testing.assert_allclose(gap(phase,0.,0.,20)*2,[20.,19.026,18.376],atol=.0005)
        np.testing.assert_allclose(gap(phase+1.5,9.,0.,20),gap(phase,9.,0.,20))

    def test_mass_integral_tetrahedron(self):
        xyz = np.vstack((np.zeros(3),np.eye(3)))
        tri = xyz[[[1,2,3],[0,3,2],[0,1,3],[0,2,1]]]
        mass = integrate(tri)
        self.assertAlmostEqual(mass["volume_mm3"],1/6)
        self.assertAlmostEqual(mass["polar_mm5"],1/30)
        np.testing.assert_allclose(mass["centre_mm"],[.25]*3)
        self.assertAlmostEqual(integrate(tri+[1.,0.,0.])["polar_mm5"],1/30+1.5/6)
        with self.assertRaises(ValueError):
            integrate(tri[:,::-1])

    def test_modes_and_disconnected_case(self):
        free,locked = torsion(2,2,4)
        self.assertAlmostEqual(free,1/np.pi)
        self.assertAlmostEqual(locked,1/(np.sqrt(2)*np.pi))
        with self.assertRaises(ValueError):
            torsion(1,2,0)

    def test_quadratic_tetrahedron_body_load(self):
        xyz = np.vstack((np.zeros(3),np.eye(3)))
        edges = np.array([[0,1],[1,2],[0,2],[0,3],[1,3],[2,3]])
        x = np.vstack((xyz,xyz[edges].mean(axis=1)))
        f = centrifugal(x,np.arange(10)[None,:],np.array([1/6]),6.,2.)
        np.testing.assert_allclose(f.sum(axis=0),[1,1,0])
        np.testing.assert_allclose(np.cross(x,f).sum(axis=0),[-.2,.2,0.],atol=1e-14)
        np.testing.assert_allclose(centrifugal(x,np.arange(10)[None,:],np.array([1/6]),6.,4.),4*f)

    def test_reaction_balance_rejects_sign_flip(self):
        x = np.array([[1.,0,0],[-1.,0,0],[2.,0,0],[-2.,0,0]])
        f = np.zeros_like(x)
        f[:,1] = [2,-2,0,0]
        fixed = np.array([2,3])
        r = np.array([[0.,-1,0],[0,1,0]])
        self.assertAlmostEqual(equilibrium(x,f,fixed,r)["reaction_z_Nmm"],-4)
        with self.assertRaises(ValueError):
            equilibrium(x,f,fixed,-r)

    def test_mises_shear_and_hydrostatic(self):
        s = np.array([[7,7,7,0,0,0],[0,0,0,2,0,0],[2,0,0,0,0,0]])
        np.testing.assert_allclose(mises(s),[0,2*np.sqrt(3),2])
