"""Check F3 axial supports and work accounting without a solver installation."""
import hashlib
import importlib.util
import json
from pathlib import Path
import unittest

HERE = Path(__file__).resolve().parents[1] / "twins/964-chassis/cell-f3-20261216/mechanics/restraint"
SPEC = importlib.util.spec_from_file_location("f3_restraint", HERE / "restraint.py")
MODEL = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODEL)
REPORT = json.loads((HERE / "result.json").read_bytes())
RUNS = REPORT["runs"]


class EndRestraint(unittest.TestCase):
    def check_input(self, key, data):
        self.assertEqual(hashlib.sha256(data).hexdigest(), RUNS[key]["inp_sha256"])
        self.assertRegex(RUNS[key]["dat_sha256"], "^[a-f0-9]{64}$")

    def test_bindings_and_controls(self):
        self.assertEqual(REPORT["script_sha256"], MODEL.fe.sha(HERE / "restraint.py"))
        self.assertEqual(REPORT["reference_sha256"], MODEL.REFERENCE)
        self.assertEqual(REPORT["image"], MODEL.fe.IMAGE)
        self.assertIsNone(REPORT["vehicle_torsion_Nm_per_degree"])
        self.assertFalse(REPORT["strength_evaluated"])
        self.assertFalse(REPORT["manufacturing_authorised"])
        self.check_input("series_load", MODEL.FIXTURE.encode())
        control = REPORT["controls"]
        self.assertAlmostEqual(control["travel_mm"], 3*(1/150+1/300))
        self.assertAlmostEqual(control["ground_N"], -3.)
        self.assertAlmostEqual(control["A_N_mm"], 3**2/(2*150))
        self.assertAlmostEqual(control["direct_spring_ELSE_N_mm"] /
                               RUNS["35_1_opening"]["springs_N_mm"], 1, places=5)
        with self.assertRaises(ValueError):
            MODEL.deck("opening", 35, 0)

    def test_end_weights_and_work(self):
        self.assertEqual(len(RUNS), 50)
        for p in (35,24,18):
            for k in (.0001,.1,1,10,100,10000,1000000):
                for case in ("opening","opening_divider","perimeter"):
                    outer = case == "perimeter"
                    if outer and k not in (1,10):
                        continue
                    key = f"{p}_{k}_{case}"
                    row = RUNS[key]
                    data,n,bc,t = MODEL.deck("opening_divider" if outer else case,p,k,outer)
                    self.check_input(key,data)
                    if key == "35_1_opening":
                        self.check_input("independent",MODEL.spring_print(data))
                    self.assertEqual(len(t),row["anchors"])
                    self.assertEqual(set(t),set(range(n+1,n+len(t)+1)))
                    for x in (449,1818):
                        total = sum(stiff for node,stiff in t.values() if bc[node][0]==x)
                        expected = 1509 if case=="opening_divider" else 1182
                        self.assertAlmostEqual(total/(k*REPORT["unit_factor_N_mm2"]),expected,places=5)
                    torque = row["rear_N_mm"]
                    work = row["shell_N_mm"]+row["springs_N_mm"]
                    self.assertAlmostEqual(torque*.001/(2*work), 1, places=5)
                    self.assertAlmostEqual(torque*1.369/row["equivalent_N_m2"], 1, places=8)
                    self.assertLess(row["max_residual"],1e-5)

    def test_sensitivity_and_rejection(self):
        ref = MODEL.audit()
        rows = MODEL.summary(RUNS,ref)
        self.assertEqual(rows, REPORT["sensitivity_at_18_mm"])
        for row in rows:
            for case in MODEL.CASES:
                self.assertLess(abs(row[case+"_24_18_pct"]),1)
        bad = dict(RUNS)
        bad["18_1_opening"] = RUNS["18_10_opening"]
        with self.assertRaises(ValueError):
            MODEL.summary(bad,ref)
