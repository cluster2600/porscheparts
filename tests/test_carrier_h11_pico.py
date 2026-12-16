"""Independent controls for the PicoGK interior point trial."""

import hashlib
import io
import json
import os
from pathlib import Path
import sys
from types import ModuleType
import unittest
from unittest.mock import patch

try:
    import numpy as np

    __import__("scipy.ndimage")
except ImportError as exc:
    raise unittest.SkipTest(
        "NumPy and SciPy required for PicoGK point controls"
    ) from exc

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "parts/993-eng-carrier-0001/source/h11-recovery-20261216"
REPORT = ROOT / "docs/reports/carrier-h11-recovery-20261216"
DATA = json.loads((REPORT / "pico/result.json").read_text())
with (
    patch.dict(os.environ),
    patch.object(sys, "path", [str(SOURCE), str(ROOT / "scripts"), *sys.path]),
    patch.dict(sys.modules, {"repack": ModuleType("repack")}),
):
    # A 935 test also imports an unrelated file named assemble.py.
    sys.modules.pop("assemble", None)
    sys.modules["repack"].compile_helper = sys.modules["repack"].screen = None
    from pico import probe
    import restart


class PicoPointChecks(unittest.TestCase):
    def test_interior_requires_four_positive_volumes(self):
        tet = np.vstack([np.zeros(3), np.eye(3)])
        p = np.full(3, 0.25)
        result = probe.split(tet[None], p)
        self.assertEqual(result["minimum_barycentric_coordinate"], 0.25)
        for bad in (np.array([0, 0.25, 0.25]), np.array([-0.1, 0.25, 0.25]), tet[1]):
            with self.assertRaises(ValueError):
                probe.split(tet[None], bad)
        with self.assertRaises(ValueError):
            probe.split(np.stack([tet, tet]), p)

    def test_height_argument_is_scale_independent(self):
        tet = np.vstack([np.zeros(3), np.eye(3)])
        self.assertFalse(probe.allocation(tet)["excluded"])
        tet[3] = [0.3, 0.3, 1.2e-6]
        for order in (tet, tet[::-1], np.roll(tet, 1, axis=0)):
            for scale in (0.125, 8):
                self.assertTrue(probe.allocation(scale * order)["excluded"])

    def test_published_points_match_patch_constructor(self):
        self.assertEqual(
            probe.sha(REPORT / "h15-cavities.json"), DATA["cavities_sha256"]
        )
        stream = io.BytesIO()
        np.save(stream, restart.PICKS)
        self.assertEqual(
            hashlib.sha256(stream.getvalue()).hexdigest(), DATA["points_sha256"]
        )
        self.assertEqual(restart.PICKS.tolist(), DATA["points_mm"])
        for level, filename in (("H11", "assembly.json"), ("H14", "h14-assembly.json")):
            record = DATA[level]
            self.assertEqual(record["assembly_sha256"], probe.sha(REPORT / filename))
            self.assertEqual(record["patch_sha256"], probe.PATCHES[level])
            self.assertEqual(len({r["index"] for r in record["splits"]}), 2)
            for row in record["splits"]:
                self.assertTrue(row["positive_exact_partition"])
                self.assertGreater(row["minimum_barycentric_coordinate"], 0)
                self.assertLess(row["children"]["normalized_max"], 1e6)
                self.assertLess(row["children"]["raw_max"], 1e6)

    def test_boundary_and_height_receipts(self):
        excluded = set()
        for point, group in zip(DATA["points_mm"], DATA["H14"]["groups"], strict=True):
            self.assertEqual(
                [row["pitch_mm"] for row in group["native"]], [1 / 64, 1 / 128]
            )
            self.assertEqual(point, group["native"][-1]["sample_mm"])
            for row in group["native"]:
                self.assertFalse(row["exact_face_set_match"])
                self.assertEqual(row["exact_face_matches_ignoring_orientation"], 0)
                self.assertAlmostEqual(
                    row["volume_difference_percent"],
                    100 * (row["native_volume_mm3"] / group["volume_mm3"] - 1),
                )
            for cell, x in group["direct_bounds"].items():
                total = sum(x["lower_numerators"])
                self.assertEqual(total / x["denominator"], x["lower_sum"])
                self.assertEqual(total > x["denominator"], x["excluded"])
                if x["excluded"]:
                    excluded.add(cell)
        self.assertEqual(excluded, {"18698912", "18698913", "20083512"})
