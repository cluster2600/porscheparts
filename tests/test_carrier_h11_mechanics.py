"""Synthetic checks for the 993 carrier's restricted and full P1 increments."""
import importlib.util
import os
from pathlib import Path
import unittest
from unittest.mock import patch

try:
    import numpy as np
except ImportError:
    np = None


SOURCE = Path(__file__).resolve().parents[1] / 'parts/993-eng-carrier-0001/source/h11-recovery-20261216'


def load_module(name):
    spec = importlib.util.spec_from_file_location('carrier_h11_' + name, SOURCE / (name + '.py'))
    module = importlib.util.module_from_spec(spec)
    with patch.dict(os.environ):
        spec.loader.exec_module(module)
    return module


@unittest.skipIf(np is None, 'NumPy is required for the H11 mechanics controls')
class CarrierH11MechanicsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.full = load_module('full_compare')
        cls.local = load_module('local_increment')

    def test_independent_child_operators_and_dense_nested_solve(self):
        checks = self.local.controls()
        self.assertEqual(checks['independent_12x12_child_assemblies'], 64)
        self.assertTrue(checks['affine_closed_patch'] and checks['rigid_translation'])
        reference = self.full.controls()
        jump = reference['dense_nested_increment']
        self.assertGreater(jump['compliance_increment_Nmm'], 0.)
        self.assertAlmostEqual(jump['compliance_increment_Nmm'],
                               2 * jump['stress_difference_compliance_energy_Nmm'], places=14)
        self.assertTrue(reference['zero_prolongation_energy'])
        self.assertGreater(reference['unequilibrated_prolongation_residual_N'], .1)
        self.assertTrue(reference['doubled_displacement_rejected'])

    def test_restricted_star_squares_load_and_refuses_foreign_child(self):
        v = np.array([[0., 0., 0.], [0., 0., 1.], [1., 0., .5], [0., 1., .5], [-1., -1., .5]])
        cells = np.array([[0, 1, 2, 3], [0, 1, 3, 4], [0, 1, 4, 2]])
        children = np.repeat(cells, 2, axis=0)
        children[::2, 1] = children[1::2, 0] = 5
        plan = dict(edges=np.array([[0, 1]]), parents=np.arange(3), offsets=np.array([0, 3]),
                    numerators=np.array([3]), denominators=np.array([8]),
                    serialized_points=np.array([[0., 0., .375]]), children=children)
        u = np.zeros_like(v)
        u[1] = [.001, .002, -.005]
        cases = self.local.evaluate(v, cells, plan, [u, -2*u])['cases']
        gain = cases['gravity']['squared_energy_norm_Nmm']
        self.assertGreater(gain, 0.)
        self.assertAlmostEqual(cases['combined']['strain_energy_Nmm'], 2*gain)
        children[0, 2] = 4
        with self.assertRaisesRegex(ValueError, 'Child binding'):
            self.local.evaluate(v, cells, plan, [u, -2*u])

    def test_equilibrium_and_energy_are_independent_checks(self):
        # Unit tetrahedron, one free node and a unit axial load.
        v = np.vstack([np.zeros(3), np.eye(3)])
        u = np.zeros_like(v)
        u[1, 0] = 6 / (self.full.LAM + 2*self.full.MU)
        args = (v, np.arange(4)[None], u, np.array([0]), np.array([0, 2, 3]),
                np.array([1]), np.array([[1., 0., 0.]]), np.empty((1, 6)))
        result, _, reactions = self.full.measure(*args)
        self.assertTrue(result['global_equilibrium_and_energy_passed'])
        np.testing.assert_allclose(reactions.sum(axis=0), [-1., 0., 0.], atol=1e-14)
        self.assertAlmostEqual(result['strain_energy_Nmm'], u[1, 0]/2)
        density = self.full.density
        with patch.object(self.full, 'density', lambda s: 2*density(s)):
            wrong_energy, _, _ = self.full.measure(*args)
        self.assertTrue(wrong_energy['force_moment_passed'])
        self.assertFalse(wrong_energy['global_equilibrium_and_energy_passed'])
        # A transverse force adds no work to the axial displacement.
        wrong_load = np.array([[1., 0., 1.]])
        wrong_force, _, _ = self.full.measure(*args[:-2], wrong_load, args[-1])
        self.assertFalse(wrong_force['force_moment_passed'])
        self.assertAlmostEqual(wrong_force['strain_work_relative_defect'], 0.)
        self.assertFalse(wrong_force['global_equilibrium_and_energy_passed'])
        u[0, 0] = .1
        with self.assertRaisesRegex(ValueError, 'Prescribed'):
            self.full.measure(*args)

    def test_stress_map_before_across_and_after_append_boundary(self):
        stress = np.arange(30).reshape(5, 6)
        parents = np.array([3, 0, 2])
        expected = stress[[0, 1, 2, 3, 4, 3, 0, 2]]
        for start, end in [(0, 5), (4, 7), (5, 8), (6, 8)]:
            actual = self.full.mapped_stress(stress, parents, start, end)
            np.testing.assert_array_equal(actual, expected[start:end])

    def test_increment_uses_fine_work_and_strict_one_percent(self):
        metrics = dict(displacement_max_mm=1., VM_volume_weighted_p95_MPa=1., VM_peak_MPa=1.)
        coarse = dict(metrics, external_work_Nmm=9999.)
        fine = dict(metrics, external_work_Nmm=10000.)
        jump = self.full.increment(coarse, fine, .5)
        self.assertEqual(jump['increment_percent'], 1.)
        self.assertEqual(jump['Galerkin_identity_defect_Nmm'], 0.)
        self.assertFalse(jump['measured_increment_below_one_percent'])
        self.assertTrue(self.full.increment(coarse, fine, .49)['measured_increment_below_one_percent'])
        for invalid in (-1., float('nan'), float('inf')):
            with self.assertRaisesRegex(ValueError, 'Invalid increment energy'):
                self.full.increment(coarse, fine, invalid)
