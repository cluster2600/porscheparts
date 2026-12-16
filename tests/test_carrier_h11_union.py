"""Exact binary64 summation and mixed parent-union certificate checks."""

import hashlib
import json
import math
import sys
import tempfile
import unittest
from fractions import Fraction
from pathlib import Path
from unittest.mock import patch

try:
    import numpy as np
except ImportError as exc:
    raise unittest.SkipTest("NumPy required for carrier union bounds") from exc

SOURCE = (
    Path(__file__).resolve().parents[1]
    / "parts/993-eng-carrier-0001/source/h11-recovery-20261216"
)
with patch.object(sys, "path", [str(SOURCE), *sys.path]), patch.dict(sys.modules):
    import union_bound as ub


class CarrierUnion(unittest.TestCase):
    def test_exact_units_across_binary64_exponents(self):
        rng = np.random.default_rng(538)
        values = np.r_[
            0.0,
            -0.0,
            math.ulp(0.0),
            np.finfo(float).tiny,
            np.finfo(float).max,
            np.ldexp(rng.uniform(1.0, 2.0, 256), rng.integers(-1074, 1024, 256)),
        ]
        self.assertEqual(
            Fraction(ub.units(values), ub.SCALE), sum(map(Fraction, values))
        )
        self.assertEqual(ub.units(np.empty(0)), 0)
        for bad in [-1.0, np.nan, np.inf]:
            with self.assertRaisesRegex(ValueError, "Invalid weights"):
                ub.units(np.array([bad]))

    def test_exact_half_decision_survives_display_rounding(self):
        close = ub.bound(2**60 - 1, 2**61)
        self.assertEqual(close["upper"], 0.5)
        self.assertTrue(close["below_half"])
        self.assertFalse(ub.bound(1, 2)["below_half"])

    def test_all_probe_rows_and_unique_parents_for_both_edge_sets(self):
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            mark = work / "jumps-h14-1"
            mark.mkdir()
            v = np.arange(1.0, 11.0)
            vectors = {}
            for key in ("gravity", "combined", "joint"):
                path = mark / f"{key}-indicator.npy"
                np.save(path, v)
                vectors[key] = {
                    "npy_sha256": ub.sha(path),
                    "total": v.sum(),
                    "array_sha256": hashlib.sha256(v).hexdigest(),
                }
            ub.save(
                mark / "result.json",
                {
                    "cells": 10,
                    "mesh": {"element_count": 10},
                    "vectors": vectors,
                    "source_assembly_sha256": "assembly",
                    "status": "complete_H14_interior_ranking",
                },
            )
            pin = ub.sha(mark / "result.json")
            common = {
                "input_inventory_sha256": "grid",
                "source_assembly_sha256": "assembly",
                "protected_sha256": ub.PROTECTED,
                "status": "H15_domain_probe_only",
                "union_seed_cells": 10,
                "marking_sha256": pin,
            }
            domains = [
                "H14_full_screened_witnesses",
                "complete_H14_relaxed_continuous_condition",
            ]
            for i, tag in enumerate(("witness", "continuous")):
                folder = work / f"{tag}14"
                folder.mkdir()
                path = folder / "inventory.npz"
                np.savez(
                    path,
                    parents=np.array([0, 1, 2, 1, 2, 3][: 3 * (i + 1)], np.int32),
                    offsets=np.arange(i + 2, dtype=np.int64) * 3,
                    seeds=np.arange(10, dtype=np.int32),
                )
                digest = ub.sha(path)
                ub.save(
                    folder / "result.json",
                    {
                        **common,
                        "domain": domains[i],
                        "eligible_edges": i + 1,
                        "inventory_sha256": digest,
                        "full_no_budget_upper": dict.fromkeys(
                            vectors, v[: 3 + i].sum() / v.sum()
                        ),
                    },
                )
                common.update(
                    witness_sha256=digest,
                    grid_sha256="grid",
                    input_inventory_sha256="grid",
                )
            probe = work / "faces"
            probe.mkdir()
            rows = np.zeros((3, 7), np.int32)
            rows[:, :2] = [[2, 4], [4, 5], [2, 4]]
            path = probe / "probe.npz"
            np.savez(path, rows=rows, chosen=np.array([0]))
            ub.save(
                probe / "result.json",
                {
                    "level": 14,
                    "marking_sha256": pin,
                    "eligible": 3,
                    "inventory_sha256": digest,
                    "probe_sha256": ub.sha(path),
                },
            )
            ub.run(work, work / "result", [probe], 14)
            report = json.loads((work / "result/result.json").read_text())
            for label, expected in [("witness", 17), ("continuous", 21)]:
                for key in vectors:
                    bound = report[label]["cases"][key]["with_probes"]
                    self.assertEqual(
                        bound["exact_fraction"], str(Fraction(expected, 55))
                    )
                    self.assertTrue(bound["below_half"])
            with self.assertRaises(FileExistsError):
                ub.run(work, work / "result", [probe], 14)
            with self.assertRaisesRegex(ValueError, "Wrong probe source"):
                ub.face_mask([probe], 10, 14, "other", digest)
            path.write_bytes(b"changed")
            with self.assertRaisesRegex(ValueError, "Changed"):
                ub.face_mask([probe], 10, 14, pin, digest)
