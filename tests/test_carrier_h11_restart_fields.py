"""Exercise the restarted carrier series without private meshes or solver output."""

import os
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from types import ModuleType, SimpleNamespace
from unittest.mock import patch

try:
    import numpy as np
except ImportError as exc:
    raise unittest.SkipTest("NumPy required for the restart controls") from exc

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "parts/993-eng-carrier-0001/source/h11-recovery-20261216"
with (
    patch.dict(os.environ),
    patch.object(sys, "path", [str(SOURCE), str(ROOT / "scripts"), *sys.path]),
    patch.dict(sys.modules, {"repack": ModuleType("repack")}),
):
    sys.modules["repack"].compile_helper = sys.modules["repack"].screen = None
    import restart_fields as fields


class RestartControls(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)

    def test_graph_counts_each_free_pair_once(self):
        t = np.array([[0, 1, 2, 3], [1, 0, 2, 4]], dtype=np.int64)
        graph = fields.graph_info(t, 5, [0])
        self.assertEqual(graph["lower_blocks"], 9)
        self.assertEqual(graph["free_nodes"], 4)
        self.assertEqual(graph["symmetric_full_scalar_pattern"], 126)
        self.assertEqual(graph["lower_block_bytes"], 648)

    def test_threshold_strict_and_baseline_excluded(self):
        state = {
            "external_work_Nmm": 2.0,
            "displacement_max_mm": 1.0,
            "VM_volume_weighted_p95_MPa": 1.0,
            "VM_peak_MPa": 1.0,
        }
        delta = fields.fc.increment(state, state, 1e-4)
        sample = {"R0": state, "R1": state, "R0_to_R1": delta}
        self.assertFalse(fields.verified_increment(sample, 1))
        with self.assertRaisesRegex(ValueError, "no increment"):
            fields.verified_increment(sample, 0)
        delta["measured_increment_below_one_percent"] = True
        with self.assertRaisesRegex(ValueError, "Inconsistent"):
            fields.verified_increment(sample, 1)

    def test_two_full_increments_and_changed_displacement(self):
        # Constant vertical strain in a tetrahedron clamped at z=0. Splitting
        # a tetrahedron at its centroid preserves this exact affine field.
        fc = fields.fc
        xyz = np.array([[0, 0, 0], [1, 0, 0], [0, 1, 0], [0, 0, 1]], float)
        cells = np.array([[0, 1, 2, 3]], dtype=np.int64)
        fixed = np.arange(3)
        force = (fc.LAM + 2 * fc.MU) / 6
        load = fixed, np.array([3]), np.array([[0.0, 0.0, force]])
        solver = {"work_Nmm": {"gravity": force}}
        prior = coarse = parents = None
        with patch.object(fc, "loads", return_value=load):
            for n in range(3):
                args = SimpleNamespace(restart=self.root, data=self.root, step=n)
                run = self.root / f"solve{n}"
                out = self.root / f"compare{n}"
                run.mkdir()
                out.mkdir()
                fc.write_npy(out / "fixed.npy", fixed)
                u = np.zeros_like(xyz)
                u[:, 2] = xyz[:, 2]
                u.tofile(run / "ugravity.bin")
                fine = xyz, cells
                case = fields.measure_case(
                    args,
                    "gravity",
                    fine,
                    np.empty(0, np.int64),
                    solver,
                    out,
                    prior,
                    coarse,
                    parents,
                )
                self.assertTrue(case["packet_global_checks_passed"])
                self.assertEqual(
                    case["two_successive_increments_below_one_percent"], n == 2
                )
                if n == 0:
                    self.assertFalse(any("_to_" in key for key in case))
                else:
                    self.assertTrue(fields.verified_increment(case, n))
                if n == 2:
                    previous = self.root / "solve1/ugravity.bin"
                    previous.write_bytes(bytes(previous.stat().st_size))
                    with self.assertRaisesRegex(ValueError, "Changed coarse"):
                        fields.measure_case(
                            args,
                            "gravity",
                            fine,
                            np.empty(0, np.int64),
                            solver,
                            out,
                            prior,
                            coarse,
                            parents,
                        )
                    break
                prior = {"cases": {"gravity": case}}
                coarse = fine
                children = np.tile(cells[0], (4, 1))
                np.fill_diagonal(children, len(xyz))
                xyz = np.vstack((xyz, xyz[cells[0]].mean(0)))
                cells = np.vstack((children[:1], cells[1:], children[1:]))
                parents = np.zeros(3, dtype=np.int64)

    def test_marking_index_and_legacy_reader(self):
        root = self.root
        self.assertEqual(fields.ranking_dir(root, 2), root / "jumps-h102-1")
        geo = root / "geo0"
        cmp = root / "compare0"
        geo.mkdir()
        cmp.mkdir()
        (geo / "assembly.json").write_text("{}")
        (cmp / "result.json").write_text("{}")
        mesh = {"vertex_count": 5, "element_count": 2}
        assembly = {
            "contract": mesh,
            "frames": {
                k: {"audit": {"oppositely_oriented_interior_faces": 1}}
                for k in ("original", "serialized")
            },
        }
        result = {
            "source": {
                "assembly_sha256": fields.sha(geo / "assembly.json"),
                "graph": {"lower_blocks": 7},
            },
            "cases": {},
        }
        for case in fields.fc.CASES:
            path = cmp / f"stress-{case}.npy"
            fields.fc.write_npy(path, np.ones((2, 6)))
            result["cases"][case] = {
                "R0": {"stress_npy_sha256": fields.sha(path), "external_work_Nmm": 2}
            }
        counts = {"boundary_faces": 5764688, "interior_faces": 1}
        fine = np.zeros((5, 3)), np.zeros((2, 4), np.int64)
        with (
            patch.object(fields.jumps, "sources", return_value={}),
            patch.object(
                fields.jumps,
                "pair",
                return_value=([np.ones(2), np.full(2, 3.0)], None, counts),
            ),
        ):
            fields.mark(root, 0, fine, assembly, result, {}, "verified")
        dest = fields.ranking_dir(root, 0)
        record, _, _, lower = fields.h12probe.source_info(dest, 100)
        self.assertEqual(record["step"], "R0")
        self.assertEqual(record["vectors"]["joint"]["total"], 4.0)
        self.assertEqual(lower, 7)
        with self.assertRaisesRegex(ValueError, "Unverified"):
            fields.h12probe.source_info(dest, 101)

    def test_replayed_baseline_preserves_both_frames_and_deck(self):
        import json
        from hashlib import sha256

        folder = ROOT / "docs/reports/carrier-h11-recovery-20261216/restart"
        first = (folder / "r0-assembly.json").read_bytes()
        replay = (folder / "r0-replay.json").read_bytes()
        self.assertEqual(
            {sha256(b).hexdigest() for b in (first, replay)}, fields.BASELINES
        )
        old, new = json.loads(first), json.loads(replay)
        old.pop("builder_sha256")
        self.assertEqual(
            new.pop("builder_sha256"),
            sha256((SOURCE / "restart.py").read_bytes()).hexdigest(),
        )
        self.assertEqual(old, new)
