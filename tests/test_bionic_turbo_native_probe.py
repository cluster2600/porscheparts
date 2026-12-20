"""Recheck synthetic G04 observations without launching OpenFOAM or Docker."""
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import unittest

PROBE = Path(__file__).resolve().parents[1] / "twins/bionic-turbo-f1/native-probe-20261220"
check = runpy.run_path(str(PROBE / "check.py"))


class NativeProbeTests(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((PROBE / "observations.json").read_text())

    def test_frozen_inputs_and_all_observations(self):
        with tempfile.TemporaryDirectory() as root:
            controls = Path(root) / "synthetic"
            subprocess.run([sys.executable, "-IB", str(PROBE / "prepare.py"), str(controls)], check=True)
            self.assertEqual(check["input_digest"](controls), self.data["inputs"])
            self.assertEqual(len((controls / "values").read_text().splitlines()), 32)
        check["verify"](self.data)

    def test_roundtrip_requires_every_stage_and_bit(self):
        for stage in ("S2", "S3", "S4"):
            values = self.data["roundtrip"][stage]
            original = values[0]
            values[0] = "0.3" if stage == "S3" else "0x3fd5555555555554"
            with self.assertRaisesRegex(ValueError, stage):
                check["verify"](self.data)
            values[0] = original

    def test_missing_refusal_cannot_pass(self):
        del self.data["dictionary_output"]["text-too-long"]
        with self.assertRaisesRegex(ValueError, "token"):
            check["verify"](self.data)

    def test_closed_cell_needs_topology_and_both_openness_checks(self):
        block = self.data["mesh_checks"]["RB-rotated-block-2x2x2"]
        for key, invalid in (("counts", [27, 36, 0, 8]), ("boundary_openness", [1e-6, 0, 0]),
                             ("max_cell_openness", float("nan"))):
            original, block[key] = block[key], invalid
            with self.assertRaisesRegex(ValueError, "RB-rotated"):
                check["verify"](self.data)
            block[key] = original
