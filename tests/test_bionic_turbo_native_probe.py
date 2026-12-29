"""Recheck synthetic G04 observations without launching OpenFOAM or Docker."""
import hashlib
import json
import math
from pathlib import Path
import runpy
import struct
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

    def test_single_cosine_observation_matches_frozen_argument_and_log(self):
        result = json.loads((PROBE / "cosine.json").read_text())
        base = PROBE.parent / "fp-chain-20261118"
        expected = json.loads((base / "conversion-receipt.json").read_text())["thresholds"]["non_orthogonality_cosine"]
        runtime = json.loads((base / "runtime-readback-20261118.json").read_text())
        self.assertEqual(result["plan_revision"], "c5e06936150d95f25a40d3bf4c36468822c6b6ee")
        self.assertEqual("docker.io/" + result["image"], runtime["reference"])
        self.assertEqual(result["platform"], "linux/arm64")
        self.assertEqual(result["exit_code"], 0)
        plan = (PROBE / "COSINE.md").read_bytes()
        self.assertEqual(hashlib.sha256(plan).hexdigest(),
                         "a2cc6ab5ebf8c46166ddb68902680ba4b890a78d85e634325db7f9ac7ac5ec3d")
        self.assertRegex(result["perl_sha256"], "^[0-9a-f]{64}$")
        self.assertIn(result["perl_sha256"], plan.decode())
        self.assertEqual(result["argument_bits"], "0x" + struct.pack(">d", 70 * math.pi / 180).hex())
        self.assertEqual(result["argument_bits"], expected["argument_bits"])
        self.assertEqual(result["result_bits"], expected["conditional_on_faithful_cos"]["round_to_nearest_bits"])
        with tempfile.TemporaryDirectory() as root:
            controls = Path(root) / "synthetic"
            subprocess.run([sys.executable, "-IB", str(PROBE / "prepare.py"), str(controls)], check=True)
            names = [row.split()[1] for row in (controls / "pins").read_text().splitlines()]
        names.append("/usr/bin/perl")
        self.assertEqual(len(names), result["runtime_files_verified"])
        log = "".join(f"{name}: OK\n" for name in names)
        log += f"COS {result['argument_bits']} {result['result_bits']}\n"
        self.assertEqual(hashlib.sha256(log.encode()).hexdigest(), result["log_sha256"])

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
