"""Rebuild the edge-band decks and check integrated response without Docker."""
import hashlib
import importlib.util
import json
from pathlib import Path
import unittest

HERE = Path(__file__).resolve().parents[1] / "twins/964-chassis/cell-f3-20261216/mechanics/seams"
SPEC = importlib.util.spec_from_file_location("seams", HERE / "solve.py")
SOLVER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(SOLVER)
SOURCE, BASE = SOLVER.preflight()
REPORT = json.loads((HERE / "result.json").read_bytes())
RUNS = REPORT["runs"]


class TunnelBands(unittest.TestCase):
    def test_bindings_and_scope(self):
        self.assertEqual(SOURCE.sha(HERE / "solve.py"), REPORT["script_sha256"])
        self.assertEqual(REPORT["pins"], SOLVER.PINS)
        self.assertEqual(REPORT["image"], SOURCE.IMAGE)
        self.assertEqual(REPORT["inputs_sha256"], SOURCE.INPUT_SHA)
        self.assertIsNone(REPORT["vehicle_torsion_Nm_per_degree"])
        for key in ("strength_evaluated", "joint_stiffness_measured", "manufacturing_authorised"):
            self.assertIs(REPORT[key], False)
        for lid, divider in ((.1, None), (0, 1), (1, 1.1)):
            with self.assertRaises(ValueError):
                SOLVER.deck(SOURCE, "opening_divider", 24, False, lid, divider)

    def test_decks_and_work(self):
        self.assertEqual(len(RUNS), 23)
        self.assertEqual(len(set(SOLVER.cases())), len(RUNS))
        for row, args in zip(RUNS, SOLVER.cases()):
            self.assertEqual(tuple(row[key] for key in ("case", "pitch_mm", "axially_locked",
                                                        "lid_ratio", "divider_ratio")), args)
            data, n, m, _, areas = SOLVER.deck(SOURCE, *args)
            self.assertEqual(hashlib.sha256(data).hexdigest(), row["inp_sha256"])
            self.assertEqual((n, m, areas), (row["nodes"], row["elements"], row["area_mm2"]))
            self.assertEqual(areas["LID"], 61*1369)
            if row["case"] == "opening_divider":
                self.assertEqual(areas["DIVIDER"], 61*1369)
                self.assertEqual(sum(areas.values()), 1509*1369 - 240*266)
            else:
                self.assertEqual(sum(areas.values()), 1182*1369)
            k = row["equivalent_N_m2"]
            self.assertAlmostEqual(2*row["ELSE_N_mm"]*1369/k, 1, places=5)
            self.assertAlmostEqual(row["rear_torque_N_mm"]*1.369/k, 1, places=8)
            self.assertLess(max(row["relative_residuals"]), 1e-5)
            if row["axially_locked"]:
                self.assertLess(row["max_axial_end_displacement_mm"], 1e-9)

    def test_benchmarks_and_sensitivity(self):
        ref = 4*(327*264)**2 * 3*SOURCE.parameters() / (1182 + 61*9) / 1e6
        self.assertLess(abs(RUNS[0]["equivalent_N_m2"]/ref - 1), .01)
        k = {(r["axially_locked"], r["pitch_mm"], r["lid_ratio"], r["divider_ratio"]):
             r["equivalent_N_m2"] for r in RUNS[1:]}
        for locked, mode in ((True, "locked"), (False, "free")):
            baseline = BASE["runs"]["opening_divider_24_" + mode]["equivalent_N_m2"]
            self.assertAlmostEqual(k[locked,24,1,1]/baseline, 1, places=5)
            for name, lid, divider in (("lid",.01,1), ("divider",1,.01), ("both",.01,.01)):
                coarse, fine = (k[locked,size,lid,divider] for size in (24,15))
                mid = k[locked,24,max(.1,lid),max(.1,divider)]
                self.assertTrue(coarse < mid < baseline)
                report = REPORT["sensitivity"][mode][name]
                self.assertAlmostEqual(report["change_24_to_15_pct"], 100*(fine/coarse-1), places=4)
                delta = 100*(fine/k[locked,15,1,1]-1)
                self.assertAlmostEqual(report["change_vs_stiff_at_15_pct"], delta, places=4)
            self.assertTrue(k[locked,15,.01,.01] < k[locked,15,.01,1] <
                            k[locked,15,1,.01] < k[locked,15,1,1])
