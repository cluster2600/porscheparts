"""Rebuild the lower-cell sensitivity decks and compare archived integrated responses."""
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import unittest

HERE = Path(__file__).resolve().parents[1]/"twins/964-chassis/cell-f3-20261216/mechanics/coupled"
SPEC = importlib.util.spec_from_file_location("coupled", HERE/"solve.py")
SOLVER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(SOLVER)
CELL = SOLVER.load()
BASE = json.loads((SOLVER.PARENT/"result.json").read_bytes())
REPORT = json.loads((HERE/"result.json").read_bytes())
RUNS = REPORT["runs"]


class CoupledLowerCell(unittest.TestCase):
    def test_bindings_and_scope(self):
        self.assertEqual(CELL.sha(HERE/"solve.py"), REPORT["script_sha256"])
        self.assertEqual(CELL.sha(SOLVER.PARENT/"result.json"), REPORT["baseline_result_sha256"])
        self.assertEqual(CELL.sha(SOLVER.PARENT/"cell.py"), REPORT["baseline_script_sha256"])
        self.assertEqual(REPORT["image"], CELL.base.IMAGE)
        for flag in ("vehicle_stiffness_admitted", "joint_stiffness_measured",
                     "strength_evaluated", "manufacturing_authorised"):
            self.assertIs(REPORT[flag], False)
        with self.assertRaises(ValueError):
            SOLVER.deck(CELL, 38, False, 0, .01)

    def test_paired_decks_and_work(self):
        self.assertEqual(len(RUNS), 12)
        self.assertEqual(len(set(SOLVER.cases())), 12)
        for row, args in zip(RUNS, SOLVER.cases()):
            pitch, locked, lid, divider = args
            self.assertEqual(tuple(row[k] for k in ("pitch_mm","grips_locked","lid_ratio","divider_ratio")), args)
            data, nodes, grips, groups, digest = SOLVER.deck(CELL,*args)
            old = BASE["runs"][row["baseline"]]
            self.assertEqual(sha256(data).hexdigest(), row["inp_sha256"])
            self.assertEqual(digest, old["inp_sha256"])
            self.assertEqual((nodes,len(grips),sum(groups.values())),
                             (old["nodes"],old["grips"],old["elements"]))
            # Each X interval covers two edges, one element across at 38 mm and two at 30.
            nx = len(CELL.grid([449,860,1100,1818], pitch))-1
            self.assertEqual(groups["lid"], 2*nx*(1 if pitch == 38 else 2))
            self.assertEqual(groups.get("divider",0), 0 if divider is None else groups["lid"])
            self.assertEqual(row["elements"], groups)
            k = row["equivalent_N_m2"]
            self.assertAlmostEqual(2*row["ELSE_N_mm"]*1369/k, 1, places=5)
            self.assertAlmostEqual(row["rear_torque_N_mm"]*1.369/k, 1, places=8)
            self.assertLess(max(row["relative_residuals"]), 1e-5)
            self.assertAlmostEqual(row["change_vs_uniform_pct"], 100*(k/old["equivalent_N_m2"]-1), places=5)
            if lid == divider == 1:
                self.assertAlmostEqual(k/old["equivalent_N_m2"], 1, places=6)
            else:
                self.assertLess(k, old["equivalent_N_m2"])

    def test_paired_divider_effect(self):
        k = {(r["pitch_mm"], r["lid_ratio"], r["divider_ratio"]):r["equivalent_N_m2"]
             for r in RUNS if not r["grips_locked"]}
        for pitch in (38,30):
            gains = REPORT["divider_gain_free_pct"][str(pitch)]
            plain = k[pitch,.01,None]
            for label, divider in (("soft_lid",1), ("soft_lid_and_divider",.01)):
                self.assertAlmostEqual(gains[label], 100*(k[pitch,.01,divider]/plain-1), places=5)
            base = BASE["runs"][f"ported_opening_0_{pitch}_free"]["equivalent_N_m2"]
            self.assertAlmostEqual(gains["soft_divider"], 100*(k[pitch,1,.01]/base-1), places=5)
            self.assertTrue(0 < gains["soft_lid_and_divider"] < gains["uniform"] < gains["soft_lid"])
            self.assertLess(k[pitch,.01,1], base)
            self.assertTrue(k[pitch,.01,.01] < k[pitch,.01,1] < k[pitch,1,.01])
        for label, lid, divider in (("lid",.01,1), ("divider",1,.01), ("both",.01,.01),
                                     ("lid_without_divider",.01,None)):
            change = 100*(k[30,lid,divider]/k[38,lid,divider]-1)
            self.assertAlmostEqual(change, REPORT["change_38_to_30_free_pct"][label], places=5)
