"""Synthetic controls for the 993 carrier's H11 refinement plan verifier."""
from contextlib import redirect_stdout
import importlib.util
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

try:
    import numpy as np
except ImportError:
    np = None


ROOT = Path(__file__).resolve().parents[1]
VERIFIER = ROOT / 'parts/993-eng-carrier-0001/source/h11-recovery-20261216/verify_plan.py'


@unittest.skipIf(np is None, 'NumPy is required for the H11 plan controls')
class CarrierH11PlanTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        spec = importlib.util.spec_from_file_location('carrier_h11_plan', VERIFIER)
        cls.verifier = importlib.util.module_from_spec(spec)
        with patch.dict(os.environ):
            spec.loader.exec_module(cls.verifier)

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        # The first three tetrahedra surround edge 0–1. Cell 3 stays protected.
        self.vertices = np.array([[0., 0., 0.], [0., 0., .75], [1., 0., .25],
                                  [0., 1., .25], [-1., -1., .25], [0., 0., -.25]])
        self.cells = np.array([[0, 1, 2, 3], [0, 1, 3, 4], [0, 1, 4, 2], [0, 3, 2, 5]])
        self.protected = np.array([3])
        self.plan = dict(edges=np.array([[0, 1]]), offsets=np.array([0, 3]),
                         parents=np.arange(3), numerators=np.array([1]), denominators=np.array([3]),
                         points=np.array([[0., 0., .25]]), serialized_points=np.array([[0., 0., .25]]),
                         children=np.array([[0, 6, 2, 3], [6, 1, 2, 3], [0, 6, 3, 4],
                                            [6, 1, 3, 4], [0, 6, 4, 2], [6, 1, 4, 2]]))

    def verify(self, partial=False, undercovered=False):
        # Substitute only the H10 intake. Exercise the actual indicator files,
        # array checks, geometry, and command-line refusal receipt.
        base = self.root / 'h10-print17-joint-marking-001'
        base.mkdir()
        gravity = np.array([1., 1., 1., 1. if undercovered else 3.])
        combined = np.array([2., 2., 2., 7. if undercovered else 6.])
        marking = {'cases': {}}
        for name, data in zip(self.verifier.CASES, (gravity, combined, gravity + combined)):
            path = base / (name + '-indicator.npy')
            np.save(path, data)
            if name == 'joint':
                marking['joint_indicator_file_sha256'] = self.verifier.sha(path)
            else:
                marking['cases'][name] = {'indicator_file_sha256': self.verifier.sha(path)}
        refs = dict(marking=marking, source_geometry={'volume_sha256': 'synthetic'})
        intake = (refs, [self.vertices, self.vertices.copy()], self.cells, self.protected)
        file = self.root / 'plan.npz'
        np.savez(file, **self.plan)
        output = self.root / 'result'
        argv = [str(VERIFIER), str(self.root/'source'), str(file), str(output)]
        if partial:
            argv.append('--partial')
        with patch.multiple(self.verifier, NODES=len(self.vertices), CELLS=len(self.cells)), \
                patch.object(self.verifier, 'source_data', return_value=intake), \
                patch.object(sys, 'argv', argv), redirect_stdout(io.StringIO()):
            code = self.verifier.main()
        report = json.loads((output/'verification.json').read_text())
        self.assertFalse(report['convergence_claimed'])
        self.assertFalse(report['complete_mesh_accepted'])
        return code, report

    def test_exact_third_with_swapped_child_pair_and_even_permutation(self):
        children = self.plan['children']
        children[:2] = children[[1, 0]][:, [1, 0, 3, 2]]
        code, report = self.verify()
        self.assertEqual(code, 0, report)
        self.assertEqual(report['status'], 'plan_verified_for_assembly')
        self.assertEqual(report['exact_nonmidpoints'], 1)
        self.assertTrue(report['complete_closed_connected_stars'])
        self.assertTrue(report['coverage_target_met'])
        self.assertEqual(report['indicators']['joint']['fraction'], .5)

    def test_partial_reports_geometry_but_refuses_one_undercovered_load(self):
        code, report = self.verify(partial=True, undercovered=True)
        self.assertEqual(code, 2)
        self.assertEqual(report['status'], 'refused')
        self.assertTrue(report['local_geometry_checks_passed'])
        self.assertFalse(report['coverage_target_met'])
        self.assertFalse(report['indicators']['combined']['half_reached'])
        self.assertTrue(report['indicators']['joint']['half_reached'])
        self.assertIn('below 50%', report['reason'])

    def test_single_ulp_error_only_in_serialized_frame(self):
        self.plan['serialized_points'][0, 2] = np.nextafter(.25, 1.)
        code, report = self.verify()
        self.assertEqual(code, 2)
        self.assertTrue(report['original']['exact_fractional_volume_partition'])
        self.assertIn('Inexact point', report['reason'])

    def test_int32_pattern_limit_is_strict(self):
        with patch.object(self.verifier, 'BOUND', self.verifier.LIMIT - 144*3):
            code, report = self.verify(partial=True)
        self.assertEqual(code, 2)
        self.assertFalse(report['below_int32_limit'])
        self.assertIn('int32', report['reason'])

    def test_sliver_exceeds_condition_limit(self):
        self.vertices[:, 0] *= 1e-8
        code, report = self.verify()
        self.assertEqual(code, 2)
        self.assertIn('condition limit', report['reason'])

    def test_reversed_or_foreign_child(self):
        for row, reason in (([6, 0, 2, 3], 'orientation'), ([0, 6, 2, 5], 'partition')):
            with self.subTest(row=row), self.assertRaisesRegex(ValueError, reason):
                self.plan['children'][0] = row
                self.verifier.topology(self.cells, len(self.vertices), self.plan)

    def test_duplicate_protected_or_noncanonical_parent_selection(self):
        for change, reason in ((dict(parents=np.array([0, 0, 1])), 'Repeated'),
                               (dict(parents=np.array([0, 1, 3])), 'Protected'),
                               (dict(numerators=np.array([2]), denominators=np.array([6])), 'fraction')):
            with self.subTest(reason=reason), self.assertRaisesRegex(ValueError, reason):
                self.verifier.validate_arrays(self.plan | change, 6, 4, self.protected)

    def test_int32_connectivity_still_uses_64_bit_edge_keys(self):
        nodes = 5_469_004
        cells = (self.cells[:3] + 3_200_000).astype(np.int32)
        edge = np.array([3_200_000 * nodes + 3_200_001], dtype=np.int64)
        self.verifier.check_incidence(cells, edge, self.plan['offsets'], nodes)
        with self.assertRaisesRegex(ValueError, 'incident'):
            self.verifier.check_incidence(cells[:-1], edge, self.plan['offsets'], nodes)

    def test_omitted_incident_cell(self):
        extra = np.vstack((self.cells, [0, 1, 2, 5]))
        with self.assertRaisesRegex(ValueError, 'incident'):
            self.verifier.check_incidence(extra, np.array([1]), self.plan['offsets'], 6)

    def test_two_disconnected_cycles_both_have_degree_two(self):
        links = np.array([[2, 3], [3, 4], [4, 2], [5, 6], [6, 7], [7, 5]])
        with self.assertRaisesRegex(ValueError, 'Disconnected'):
            self.verifier.check_cycles(links, np.array([0, 6]), np.zeros(6, dtype=int), 8)
