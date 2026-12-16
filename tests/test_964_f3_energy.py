"""Cross-check the lower-cell panel energy partition offline."""
import importlib.util
import json
from pathlib import Path
import unittest

HERE = Path(__file__).resolve().parents[1]/"twins/964-chassis/cell-f3-20261216/mechanics/energy"
SPEC = importlib.util.spec_from_file_location("energy", HERE/"energy.py")
energy = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(energy)
REPORT = json.loads((HERE/"result.json").read_bytes())
RUNS = REPORT["runs"]


class EnergyTests(unittest.TestCase):
    def test_decks_and_panel_groups(self):
        self.assertEqual(REPORT["script_sha256"],energy.cell.sha(HERE/"energy.py"))
        self.assertEqual(REPORT["image"],energy.cell.base.IMAGE)
        self.assertEqual(len(RUNS),16)
        for args in energy.cases():
            key,inp,_,labels,_,ref = energy.deck(*args)
            row = RUNS[key]
            self.assertEqual(row["source_deck"],ref["inp_sha256"])
            self.assertEqual(row["inp_sha256"],energy.sha256(inp).hexdigest())
            self.assertEqual(set(row["by_panel_N_mm"]),set(labels))
            self.assertEqual(inp.count(b"*EL PRINT,"),len(labels)+1)
            self.assertAlmostEqual(row["k_N_m2"]/ref["equivalent_N_m2"],1,delta=1e-6)
            self.assertAlmostEqual(row["total_N_mm"]/ref["ELSE_N_mm"],1,delta=1e-6)
            total = row["total_N_mm"]
            shares = row["shares_pct"]
            self.assertAlmostEqual(sum(row["by_panel_N_mm"].values())/total,1,delta=1e-6)
            # Percent units scale the relative energy residual by 100.
            self.assertAlmostEqual(sum(shares.values()),100,delta=100*row["check_error"]+2.1e-6)
            for name,value in energy.partition(row["by_panel_N_mm"]).items():
                self.assertAlmostEqual(shares[name],100*value/total,places=5)
        with self.assertRaises(ValueError):
            energy.partition({"roof":1.0})

    def test_comparison_and_film(self):
        for key,row in RUNS.items():
            if "_30_" in key:
                fine = row["shares_pct"]
                coarse = RUNS[key.replace("_30_","_38_")]["shares_pct"]
                worst = max(abs(fine[n]-coarse[n]) for n in fine)
                self.assertAlmostEqual(row["max_change_38_to_30_pp"],worst)
                self.assertLess(worst,.42)
        for mode,share in (("free",28.57),("fixed",1.94)):
            row = RUNS["ported_opening_0_30_"+mode]
            self.assertAlmostEqual(row["shares_pct"]["tunnel"],share,places=2)
        self.assertEqual(energy.cell.sha(HERE.parents[1]/"media/lower-cell.mp4"),
                         "e1754d7757f6a39c40aab3c46d2844800b6aff867cc7c4589749d2e0b7e85f26")
