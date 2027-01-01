"""Positive-axis contour and overlap controls for the corrected carrier study."""

import importlib.util
import json
from pathlib import Path
import struct
from tempfile import TemporaryDirectory
import unittest

import numpy as np

SOURCE = (
    Path(__file__).resolve().parents[1]
    / "parts/993-eng-carrier-0001/source/picogk-span-20261230/layers.py"
)
SPEC = importlib.util.spec_from_file_location("span_layers", SOURCE)
layers = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(layers)


def walls(lo=0, hi=1):
    p = np.array([[0.0, 0.0, lo], [1.0, 0.0, lo], [1.0, 1.0, lo], [0.0, 1.0, lo]])
    q = np.roll(p, -1, axis=0)
    dz = [0.0, 0.0, hi - lo]
    return np.concatenate(
        [np.stack([p, q, q + dz], axis=1), np.stack([p, q + dz, p + dz], axis=1)]
    )


def cube():
    caps = np.array(
        [
            [[0.0, 0.0, 0.0], [1.0, 1.0, 0.0], [1.0, 0.0, 0.0]],
            [[0.0, 0.0, 0.0], [0.0, 1.0, 0.0], [1.0, 1.0, 0.0]],
        ]
    )
    return np.concatenate([walls(), caps, caps[:, ::-1] + [0, 0, 1]])


class LayerTests(unittest.TestCase):
    def test_axes_and_partial_layer(self):
        tri = cube() * [2.0, 3.0, 4.0] + [7.0, -8.0, -12.0]
        for axis, n, a in [("X", 4, 12), ("Y", 5, 8), ("Z", 7, 6)]:
            r = layers.scan(tri, axis, 0.6)
            self.assertEqual(r["layers"], n)
            self.assertAlmostEqual(r["initial_area_mm2"], a)
            self.assertAlmostEqual(r["volume_mm3"], 24)
            self.assertAlmostEqual(r["sum_added_mm2"], 0)
            self.assertEqual(r["unlinked_layer_ranges"], [])
            self.assertEqual(r["new_island_count"], 0)

    def test_hole_and_island(self):
        tri = np.concatenate(
            [
                walls() * [5, 5, 1],
                walls()[:, ::-1] * [3, 3, 1] + [1, 1, 0],
                walls() + [2, 2, 0],
            ]
        )
        r = layers.scan(tri, "Z", 0.2)
        self.assertEqual(r["base_components"], 2)
        self.assertEqual(r["holes_cw"], 5)
        self.assertAlmostEqual(r["volume_mm3"], 17)

    def test_phase_and_invalid_geometry(self):
        tri = np.concatenate([walls(0, 0.125), walls(0.125, 1.0)])
        r = layers.scan(tri, "Z", 0.25)
        self.assertEqual(r["sample_fraction"], layers.PHASES[1])
        self.assertGreater(r["minimum_vertex_clearance_z_mm"], 0)
        self.assertEqual(
            layers.samples(np.array([0.0, np.nextafter(0.5, 1.0), 1.0]), 1.0)[2],
            layers.PHASES[1],
        )
        with self.assertRaisesRegex(ValueError, "global phase"):
            layers.samples(np.r_[0.0, layers.PHASES, 1.0], 1.0)
        for bad in (walls()[1:], walls()[:, ::-1], np.concatenate([walls(), walls()])):
            with self.assertRaises(ValueError):
                layers.scan(bad, "Z", 0.25)
        for step in (0, -1, float("nan")):
            with self.assertRaises(ValueError):
                layers.scan(walls(), "Z", step)

    def test_disconnected_then_rejoined(self):
        # A boundary-only contact in successive layers is not a link.
        tri = np.concatenate([walls(0, 0.25), walls(0.25, 0.75) + [1.0, 0.0, 0.0]])
        starts = []
        r = layers.scan(tri, "Z", 0.25, starts=starts)
        self.assertEqual([(k, z) for k, z, _ in starts], [(1, 0.125), (2, 0.375)])
        self.assertEqual(starts[1][2].area, 1)
        self.assertEqual(r["unlinked_layer_ranges"], [[2, 3]])
        self.assertEqual(r["new_island_count"], 1)
        self.assertEqual(r["largest_added_footprints"][0]["area_mm2"], 1)
        tri = np.concatenate(
            [
                walls(0, 0.75),
                walls(0.25, 0.75) + [2.0, 0.0, 0.0],
                walls(0.75, 1.0) * [3, 1, 1],
            ]
        )
        r = layers.scan(tri, "Z", 0.25)
        self.assertEqual(r["unlinked_layer_ranges"], [[2, 3]])
        self.assertEqual(r["new_island_count"], 1)
        self.assertAlmostEqual(r["sum_added_mm2"], 2)

    def test_readback_validation(self):
        with TemporaryDirectory() as temp:
            stl = Path(temp) / "cube.stl"
            report = Path(temp) / "check.json"
            tri = cube()
            data = np.zeros(len(tri), dtype="(3,)<f4,(3,3)<f4,<u2")
            data["f1"] = tri
            stl.write_bytes(bytes(80) + struct.pack("<I", len(tri)) + data.tobytes())
            fields = dict(
                input_surface_pass=True,
                retained_surface_pass=True,
                removed_repeated_corner_faces=0,
                input_triangles=12,
                triangles=12,
                signed_volume_mm3=1,
                exact_signed_volume_mm3="1",
                surface_area_mm2=6,
                bounds_mm=[[0, 0, 0], [1, 1, 1]],
            )
            report.write_text(json.dumps(fields))
            result = layers.check(stl, report, "X", 0.2)
            self.assertAlmostEqual(result["relative_error_pct"], 0)
            json.dumps(result, allow_nan=False)
            for key, value in [
                ("triangles", 11),
                ("bounds_mm", [[0, 0, 0], [1, 2, 1]]),
                ("input_surface_pass", False),
                ("surface_area_mm2", 4),
                ("exact_signed_volume_mm3", "2"),
                ("stl_sha256", "0" * 64),
            ]:
                report.write_text(json.dumps({**fields, key: value}))
                with self.assertRaises(ValueError):
                    layers.check(stl, report, "X", 0.2)
