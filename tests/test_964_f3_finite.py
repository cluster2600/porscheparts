"""Regenerate the 35 F3 input decks and check retained torsion results without Docker."""
import hashlib
import importlib.util
import json
from pathlib import Path
import unittest

HERE = Path(__file__).resolve().parents[1] / "twins/964-chassis/cell-f3-20261216/mechanics/finite"
SPEC = importlib.util.spec_from_file_location("f3_finite", HERE / "solve.py")
SOLVER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(SOLVER)
REPORT = json.loads((HERE / "result.json").read_bytes())
RUNS = REPORT["runs"]


class FiniteTunnel(unittest.TestCase):
    def test_bindings_and_scope(self):
        for name, key in (("solve.py", "script_sha256"), ("../aperture/inputs.json", "inputs_sha256")):
            self.assertEqual(hashlib.sha256((HERE / name).read_bytes()).hexdigest(), REPORT[key])
        self.assertEqual(REPORT["image"], SOLVER.IMAGE)
        self.assertIsNone(REPORT["vehicle_torsion_Nm_per_degree"])
        self.assertFalse(REPORT["strength_evaluated"])
        self.assertFalse(REPORT["manufacturing_authorised"])
        with self.assertRaises(ValueError):
            SOLVER.deck("opening", 24, 0, False)
        with self.assertRaises(ValueError):
            SOLVER.mesh("invalid", 24)

    def test_decks_work_and_dimensions(self):
        cases = ("closed", "opening", "opening_divider", "open", "open_divider")
        keys = {f"{c}_{p}_{m}" for m in ("free","locked") for c in cases
                for p in (55,35,24,18) if p != 18 or c.startswith("opening")}
        self.assertEqual(set(RUNS), keys | {"opening_35_free_reverse"})
        for key, row in RUNS.items():
            rev = key.endswith("_reverse")
            case, pitch, mode = key.removesuffix("_reverse").rsplit("_", 2)
            theta = -0.0005 if rev else 0.001
            data, n, e, area, _ = SOLVER.deck(case, int(pitch), theta, mode == "locked")
            self.assertEqual(hashlib.sha256(data).hexdigest(), row["inp_sha256"])
            self.assertEqual((row["nodes"], row["elements"], row["area_mm2"]), (n, e, area))
            span = 2*264 + 327*(1 + (case in cases[:3]) + case.endswith("divider"))
            self.assertEqual(area, span*1369 - (240*266 if case.startswith("opening") else 0))
            k = row["equivalent_N_m2"]
            self.assertGreater(k, 0)
            self.assertAlmostEqual(2*row["ELSE_N_mm"]*1369/(theta**2*1e6*k), 1, places=5)
            self.assertAlmostEqual(row["rear_torque_N_mm"]*1369/(theta*1e6*k), 1, places=8)
            self.assertLess(max(row["relative_residuals"]), 1e-5)
            if mode == "locked":
                self.assertLess(row["max_axial_end_displacement_mm"], 1e-9)

    def test_sensitivity_and_reversal(self):
        def k(key):
            return RUNS[key]["equivalent_N_m2"]

        self.assertAlmostEqual(k("opening_35_free_reverse") / k("opening_35_free"), 1, places=5)
        ref = json.loads((HERE.parent / "fea/result.json").read_bytes())["bredt_GJ_N_m2"]
        self.assertLess(abs(k("closed_24_free") / ref - 1), 0.01)
        self.assertLess(k("open_24_free"), 0.001*ref)
        for mode in ("free", "locked"):
            gain = 100*(k("opening_divider_18_"+mode) / k("opening_18_"+mode)-1)
            self.assertAlmostEqual(gain, REPORT["sensitivity"][mode]["divider_gain_at_18_pct"], places=4)
            for case in ("opening", "opening_divider"):
                self.assertLess(abs(k(case+"_18_"+mode) / k(case+"_24_"+mode) - 1), .01)
