"""Independent geometry checks for the stock carrier orientation screen."""

import importlib.util
import json
import struct
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import numpy as np

SOURCE = (
    Path(__file__).resolve().parents[1]
    / "parts/993-eng-carrier-0001/source/picogk-span-20261230/orientation.py"
)
SPEC = importlib.util.spec_from_file_location("span_orientation", SOURCE)
orientation = importlib.util.module_from_spec(SPEC)
with (
    patch.object(sys, "path", [str(SOURCE.parent), *sys.path]),
    patch.dict(sys.modules),
):
    SPEC.loader.exec_module(orientation)


def tetra():
    vertices = np.array([[0, 0, 0], [8, 0, 0], [0, 2, 0], [0, 0, 3]], dtype=float)
    return vertices[[[0, 2, 1], [0, 1, 3], [0, 3, 2], [1, 2, 3]]] + [7, -9, 2]


class OrientationTests(unittest.TestCase):
    def test_all_frames_and_bounds(self):
        tri = tetra()
        rows = orientation.sweep(tri)
        self.assertEqual(len({r["label"] for r in rows}), len(rows))
        for row in rows:
            matrix = np.array(row["part_to_build"])
            np.testing.assert_allclose(matrix @ matrix.T, np.eye(3), atol=1e-14)
            self.assertAlmostEqual(np.linalg.det(matrix), 1)
            actual = np.ptp(tri.reshape(-1, 3) @ matrix.T, axis=0)
            np.testing.assert_allclose(row["envelope_mm"], actual)
        by_label = {r["label"]: r for r in rows}
        self.assertEqual(by_label["+X"]["envelope_mm"], [2, 3, 8])
        self.assertEqual(by_label["+Y"]["envelope_mm"], [3, 8, 2])
        self.assertEqual(by_label["+Z"]["envelope_mm"], [8, 2, 3])
        np.testing.assert_allclose(
            by_label["+Z_yaw+45"]["envelope_mm"], [10 / np.sqrt(2), 8 / np.sqrt(2), 3]
        )

    def test_downward_sign_and_cutoff(self):
        areas = {r["label"]: r["projected_mm2"] for r in orientation.sweep(tetra())}
        self.assertEqual(areas["+Z"], 8)
        self.assertEqual(areas["+Z_yaw+45"], 8)
        self.assertEqual(areas["-Z"], 0)
        self.assertEqual(areas["+Y"], 12)
        self.assertEqual(areas["+X"], 3)
        self.assertAlmostEqual(areas["roll+0_tilt+30"], 8 * np.sqrt(0.75))
        self.assertEqual(areas["roll+0_tilt+45"], 0)
        self.assertAlmostEqual(areas["roll+0_tilt+60"], 3 * np.sqrt(0.75))

    def test_machine_fit_and_invalid_inputs(self):
        rows = orientation.sweep(tetra())
        summary = orientation.fit(rows, [("short", 7.1, 5.7, 3), ("tiny", 1, 1, 1)])
        machines = {r["label"]: r["machines"]["short"] for r in rows}
        self.assertFalse(machines["+Z"]["fits"])
        self.assertTrue(machines["+Z_yaw+45"]["fits"])
        self.assertAlmostEqual(machines["+Z"]["spare_mm"][0], -0.9)
        self.assertTrue(machines[summary["short"]["best_fit"]]["fits"])
        self.assertIsNone(summary["tiny"]["best_fit"])
        for bad in [0, -1, float("nan"), float("inf")]:
            with self.assertRaises(ValueError):
                orientation.fit(rows, [("invalid", 1, bad, 1)])
        with self.assertRaises(ValueError):
            orientation.fit(rows, [("same", 1, 2, 3)] * 2)
        with self.assertRaises(ValueError):
            orientation.sweep(np.zeros((1, 3, 3)))

    def test_receipt(self):
        with TemporaryDirectory() as tmp:
            source, surface = Path(tmp) / "test.stl", Path(tmp) / "surface.json"
            data = np.zeros(4, dtype="(3,)<f4,(3,3)<f4,<u2")
            data["f1"] = tetra()
            source.write_bytes(bytes(80) + struct.pack("<I", 4) + data.tobytes())
            receipt = {
                "input_surface_pass": True,
                "retained_surface_pass": True,
                "removed_repeated_corner_faces": 0,
                "input_triangles": 4,
                "triangles": 4,
                "exact_signed_volume_mm3": "8",
                "signed_volume_mm3": 8,
                "surface_area_mm2": 23 + np.sqrt(217),
            }
            machine = [("box", "8", "2", "3")]
            surface.write_text(json.dumps(receipt))
            result = orientation.check(source, surface, machine)
            self.assertGreater(result["machines"]["box"]["fitting_rows"], 0)
            self.assertFalse(result["manufacturing_authorized"])
            json.dumps(result, allow_nan=False)
            for key, value in [
                ("input_surface_pass", False),
                ("surface_area_mm2", 6),
                ("stl_sha256", "wrong"),
            ]:
                surface.write_text(json.dumps({**receipt, key: value}))
                with self.assertRaises(ValueError):
                    orientation.check(source, surface, machine)
