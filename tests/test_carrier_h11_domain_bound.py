"""Independent checks for the 993 carrier's H11 marking bounds."""
from collections import defaultdict
from fractions import Fraction
import importlib.util
from itertools import combinations
import os
from pathlib import Path
import sys
from types import ModuleType
import unittest
from unittest.mock import patch

if importlib.util.find_spec('numpy') is None:
    raise unittest.SkipTest('NumPy required for H11 marking checks')
import numpy as np

SOURCE = (Path(__file__).resolve().parents[1] / 'parts/993-eng-carrier-0001'
          / 'source/h11-recovery-20261216/domain_bound.py')
spec = importlib.util.spec_from_file_location('carrier_h11_domain_bound', SOURCE)
bound = importlib.util.module_from_spec(spec)
# Only the private replay's RSS monitor uses psutil. Keep the numerical tests
# independent of that optional package and isolate the script's thread settings.
with patch.dict(os.environ), patch.dict(sys.modules, {'psutil': ModuleType('psutil')}):
    spec.loader.exec_module(bound)


class CarrierH11DomainBound(unittest.TestCase):
    def test_incidence_matches_sets_over_complete_stars(self):
        tets = np.array([[0, 1, 2, 3], [4, 0, 1, 3], [1, 0, 4, 2], [5, 6, 7, 8],
                         [0, 2, 9, 10], [2, 9, 11, 12], [2, 0, 13, 14],
                         [10, 9, 15, 16], [8, 7, 6, 17]], dtype=np.int64)
        n = 18
        stars = defaultdict(set)
        for i, tet in enumerate(tets):
            for edge in combinations(sorted(tet), 2):
                stars[edge].add(i)
        pool = {0, 4, 8}
        selected = stars[0, 1]
        blocked = selected | {3}
        attempted = {(9, 10)}
        original = {edge for edge, cells in stars.items() if cells & pool}
        eligible = {edge for edge, cells in stars.items() if not cells & blocked} - attempted

        def keys(edges):
            return np.array(sorted(a * n + b for a, b in edges), dtype=np.int64)

        args = (tets, n, np.array([i in blocked for i in range(len(tets))]),
                keys(attempted), keys(original), keys({(0, 1)}))
        same, expanded, prior, counts = bound.incidence(*args, np.array([0]), np.array(sorted(pool)))
        self.assertEqual(set(np.flatnonzero(prior)), selected)
        for actual, edges in [(same, eligible & original), (expanded, eligible)]:
            expected = set().union(*(stars[e] for e in edges))
            self.assertEqual(set(np.flatnonzero(actual)), expected)
        self.assertEqual(counts['available_edges_inside_pool'], len(eligible & original))
        self.assertEqual(counts['unseen_unblocked_seeds'], 2)
        with self.assertRaisesRegex(ValueError, 'Unseen and all-edge pools differ'):
            bound.incidence(*args, np.array([0, 4]), np.array(sorted(pool)))

    def test_upper_rounding_against_exhaustive_rational_coverage(self):
        vectors = {'gravity': np.array([.11, .2, .1, .3, 2.**-55, .19, .27]),
                   'combined': np.array([.33, .2, .4, .02, .15, .25, 2.**-47])}
        vectors['joint'] = vectors['gravity'] + vectors['combined']
        selected = np.arange(7) == 0
        same = np.arange(7) >= 4
        expanded = np.arange(7) >= 2
        for budget in (1, 2, 3, 4):
            rows = bound.upper_bounds(vectors, selected, same, expanded, budget)
            mixed = bound.joint_necessity(vectors, selected, expanded, budget, rows)
            for mask, field in [(same, 'same_pool_fraction_upper'), (expanded, 'any_seed_fraction_upper')]:
                options = np.flatnonzero(mask)
                for subset in combinations(options, min(len(options), budget)):
                    chosen = selected.copy()
                    chosen[list(subset)] = True
                    exact = {k: sum(map(Fraction, v[chosen])) / sum(map(Fraction, v))
                             for k, v in vectors.items()}
                    for k, value in exact.items():
                        self.assertGreaterEqual(Fraction(rows[k][field]), value)
                    for weight, limit in mixed.items():
                        g = Fraction(weight)
                        blend = g * exact['gravity'] + (1 - g) * exact['combined']
                        self.assertGreaterEqual(Fraction(limit), blend)

    def test_mixture_rules_out_incompatible_individual_maxima(self):
        vectors = {'gravity': np.array([10., 40., 45., 5.]),
                   'combined': np.array([10., 15., 10., 65.])}
        selected = np.arange(4) == 0
        eligible = np.arange(4) >= 2
        rows = bound.upper_bounds(vectors, selected, eligible, eligible, 1)
        self.assertTrue(all(row['any_seed_fraction_upper'] > .5 for row in rows.values()))
        mixed = bound.joint_necessity(vectors, selected, eligible, 1, rows)
        self.assertAlmostEqual(mixed['0.75'], .4625)
        self.assertLess(mixed['0.75'], .5)
