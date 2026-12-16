"""Independent geometry readback for the full-size PicoGK carrier."""

import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "parts/993-eng-carrier-0001/source/picogk-whole-20261216"
SPEC = importlib.util.spec_from_file_location("carrier_measure", SRC / "measure.py")
measure = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(measure)


def wall(n):
    angles = np.arange(n) * (2 * np.pi / n)
    pts = np.c_[np.cos(angles), np.sin(angles), np.full(n, -1.0)]
    a, b = pts, np.roll(pts, 1, axis=0)
    c, d = a + [0, 0, 2], b + [0, 0, 2]
    return np.concatenate([np.stack([a, b, c], axis=1), np.stack([b, c, d], axis=1)])


class CarrierReadback(unittest.TestCase):
    def test_polygon_radial_error_and_centre(self):
        report = measure.sections(wall(32), [-0.5, 0.5], 1)
        self.assertAlmostEqual(report["max_centre_offset_mm"], 0)
        self.assertLessEqual(
            report["max_radial_error_mm"], 1 - np.cos(np.pi / 32) + 1e-13
        )
        self.assertGreater(report["max_radial_error_mm"], 0.004)
        offset = measure.sections(wall(128) + [0.15, 0.2, 0], [0.1], 1)
        self.assertAlmostEqual(offset["max_centre_offset_mm"], 0.25, places=4)

    def test_missing_wall_and_invalid_mesh(self):
        with self.assertRaisesRegex(ValueError, "Missing bore"):
            measure.sections(wall(32)[:32], [0.2], 1)
        with tempfile.TemporaryDirectory() as temp:
            target = Path(temp) / "bad.stl"
            target.write_bytes(bytes(84))
            with self.assertRaisesRegex(ValueError, "Invalid binary STL"):
                measure.mesh(target)

    def test_axial_distance(self):
        dist, _ = measure.radii(wall(32), 0.124, axial=True)
        np.testing.assert_allclose(dist, [1.0, 1.0])

    def test_published_surfaces(self):
        results = ROOT / "docs/reports/carrier-picogk-whole-20261216"
        last = None
        for pitch in ["0500", "0250", "0125"]:
            data = json.loads((results / f"{pitch}.json").read_text())
            audit, report = data["surface"], data["measure"]
            self.assertTrue(audit["retained_surface_pass"])
            self.assertTrue(data["reread"]["input_surface_pass"])
            self.assertEqual(
                audit["exact_signed_volume_mm3"],
                data["reread"]["exact_signed_volume_mm3"],
            )
            self.assertEqual(audit["input_triangles"], data["build"]["triangles"])
            self.assertEqual(audit["triangles"], report["triangles"])
            self.assertEqual(audit["edge_connected_shells"], 1)
            self.assertEqual(audit["self_intersection_pairs_capped_64"], 0)
            self.assertEqual(len(report["bores"]), 10)
            if last is not None:
                self.assertLess(report["max_radial_error_mm"], last)
            last = report["max_radial_error_mm"]
