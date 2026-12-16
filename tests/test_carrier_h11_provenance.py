"""Exercise the public H10–H12 replay chain without large solver files."""

import importlib.util
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "parts/993-eng-carrier-0001/source/h11-recovery-20261216"
spec = importlib.util.spec_from_file_location(
    "carrier_provenance", SOURCE / "provenance.py"
)
pv = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pv)


class CarrierReplay(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.work = Path(tmp.name)

    def put(self, name, path, **updates):
        obj = pv.reference(name)
        if "elapsed_seconds" in obj:
            obj["elapsed_seconds"] += 20
        if "macOS_peak_rss_bytes" in obj:
            obj["macOS_peak_rss_bytes"] += 1024
            for case in obj["cases"].values():
                case["seconds"] += 0.75
        for field, value in updates.items():
            dst = obj
            for key in field.split(".")[:-1]:
                dst = dst[key]
            dst[field.split(".")[-1]] = value
        f = self.work / path
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(json.dumps(obj, sort_keys=True))
        return pv.digest(f)

    def replay(self, changed=None, factor=0):
        w = self.work
        native = self.put("native-h10", "native1/extraction.json")
        j10 = self.put("jumps-h10", "jumps-h10-1/result.json", comparison_sha256=native)
        plan = self.put("plan", "ver1/verification.json", verifier_sha256="1" * 64)
        a = self.put(
            "assembly",
            "geo1/assembly.json",
            verification_sha256=plan,
            checker_sha256="a" * 64,
        )
        c = self.put("results", "compare1/result.json", **{"source.assembly_sha256": a})
        r = self.put(
            "jumps-h11",
            "jumps-h11-1/result.json",
            comparison_sha256=c,
            verification_sha256=j10,
            **(changed or {}),
        )
        v = self.put(
            "h12-verification",
            "ver12b/verification.json",
            marking_sha256=r,
            source_assembly_sha256=a,
        )
        a12 = self.put(
            "h12-assembly",
            "geo12/assembly.json",
            verification_sha256=v,
            checker_sha256="a" * 64,
        )
        (w / "solve12.json").write_text('{"reason":null,"returncode":0,"seconds":42}')
        (w / "solve12.log").write_text(
            "free nodes 6553179 lower blocks 43379576 input double bytes 3123329472\n"
            "assembled 27496678 tetrahedra\n"
            f"factorization status {factor}\n"
            "gravity work 1472.5424757137175\ncombined work 19183.51355896844\n"
        )
        c12 = self.put(
            "h12-results",
            "compare12/result.json",
            **{
                "source.assembly_sha256": a12,
                "source.verification_sha256": v,
                "source.H11_assembly_sha256": a,
                "source.H11_comparison_sha256": c,
                "source.H11_marking_sha256": r,
                "source.solver.guard_sha256": pv.digest(w / "solve12.json"),
                "source.solver.log_sha256": pv.digest(w / "solve12.log"),
            },
        )
        self.put(
            "jumps-h12",
            "jumps-h12-1/result.json",
            comparison_sha256=c12,
            verification_sha256=j10,
            source_assembly_sha256=a12,
        )
        return pv.ranking(w / "jumps-h12-1", 12)

    def test_replay_uses_actual_links(self):
        _, r, a = self.replay()
        self.assertEqual(r, pv.digest(self.work / "jumps-h12-1/result.json"))
        self.assertEqual(a, pv.digest(self.work / "geo12/assembly.json"))
        self.assertNotEqual(a, pv.PINS["h12-assembly"])
        self.assertNotEqual(r, pv.PINS["jumps-h12"])
        self.put("plan", "ver1/verification.json", verifier_sha256="3" * 64)
        with self.assertRaisesRegex(ValueError, "assembly"):
            pv.ranking(self.work / "jumps-h12-1", 12)

    def test_consistently_rehashed_bad_indicator(self):
        with self.assertRaisesRegex(ValueError, "jumps-h11"):
            self.replay({"vectors.gravity.npy_sha256": "0" * 64})

    def test_rehashed_failed_factorization(self):
        with self.assertRaisesRegex(ValueError, "factorization"):
            self.replay(factor=1)

    def test_reject_changed_payloads(self):
        for name, key in (
            ("assembly", "frames.original.archive_sha256"),
            ("results", "cases.combined.H11.stress_npy_sha256"),
            ("jumps-h11", "vectors.gravity.total"),
            ("h12-verification", "graph.lower_blocks"),
            ("h12-results", "cases.gravity.H12_u_sha256"),
            ("h12-witnesses", "inventory_sha256"),
            ("jumps-h12", "comparison_sha256"),
        ):
            with self.subTest(name=name, key=key):
                self.put(name, "bad.json", **{key: "0" * 64})
                with self.assertRaises(ValueError):
                    pv.replay(name, self.work / "bad.json")

    def test_published_reference_must_remain_byte_identical(self):
        self.put("results", "results.json")
        with (
            patch.object(pv, "REPORT", self.work),
            self.assertRaisesRegex(ValueError, "Published"),
        ):
            pv.reference("results")


if __name__ == "__main__":
    unittest.main()
