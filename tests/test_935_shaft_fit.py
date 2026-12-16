"""Angular holdouts and retention envelopes on synthetic surfaces."""
from importlib.util import find_spec
from pathlib import Path
import sys
import unittest

import numpy as np

SOURCE = Path(__file__).resolve().parents[1]/"twins/935-horizontal-fan-cad-twin/source"
sys.path.insert(0, str(SOURCE/"component_review"))
try:
    if find_spec("scipy"):
        import shaft_fit
finally:
    sys.path.pop(0)


@unittest.skipUnless(find_spec("scipy"), "SciPy")
class ShaftFit(unittest.TestCase):
    def test_sector_holdout(self):
        rng = np.random.default_rng(935)
        angle = rng.uniform(-np.pi, np.pi, 600)
        z = rng.uniform(26., 35., len(angle))
        for threaded, k in [(True, -1), (True, 1), (True, 0), (False, 22)]:
            phase = (2*np.pi*z/1.5 if threaded else 0)-k*angle
            r = 10+.2*np.cos(phase)+.01*np.cos(angle)
            xyz = np.c_[r*np.cos(angle), r*np.sin(angle), z]
            fit = shaft_fit.fit_band(xyz, threaded)
            for fold in fit["folds"]:
                winner = fold["winner"]
                self.assertEqual(winner["order"], k)
                self.assertEqual(winner["period_mm"], 1.5 if threaded else None)
                self.assertLess(winner["test_rms_mm"], 1e-9)
        with self.assertRaisesRegex(ValueError, "coverage"):
            shaft_fit.fit_band(xyz[angle < 0], False)

    def test_radial_envelope_uses_edge_and_includes_spanning_triangles(self):
        part = np.array([[[2., -1, 0], [2, 1, 0], [2, 0, 1]]])
        shaft = np.array([[1., 0, -1], [1.2, 0, 2], [1., .1, -1]])
        faces = np.array([[0, 1, 2]])
        gap = shaft_fit.clearance(part, shaft, faces)
        self.assertAlmostEqual(gap["lower_gap_mm"], .8)
        with self.assertRaisesRegex(ValueError, "axial"):
            shaft_fit.clearance(part, shaft+[0, 0, 4], faces)

    @unittest.skipUnless(find_spec("shapely"), "Shapely")
    def test_nominal_face_overlap(self):
        face = np.array([[[0., 0, 1], [2, 0, 1], [0, 2, 1]]])
        self.assertAlmostEqual(shaft_fit.common_flat(face, face+[1, 0, 0], 1.), .5)
        with self.assertRaisesRegex(ValueError, "coplanar"):
            shaft_fit.common_flat(face, face+[0, 0, .1], 1.)
