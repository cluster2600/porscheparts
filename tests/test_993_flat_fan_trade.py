import json
import math
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "parts/993-eng-flat-fan-rotor-we43-f0-0001/evidence"


class FlatTrade(unittest.TestCase):
    def test_budget_and_frontier(self):
        r = json.loads((DATA / "flat-fan-trade.json").read_text())
        hot = json.loads((ROOT / "twins/993-intercooler/750-hp/hot-weather/results/study.json").read_text())
        self.assertAlmostEqual(r["power_w"] + hot["selected"]["design_point"]["cooler_shaft_power_w"],
                               hot["assumptions"]["total_shaft_budget_w"])
        self.assertEqual(sum(r["counts"].values()), 4860)
        self.assertTrue(r["frontier"])
        for a, b in zip(r["frontier"], r["frontier"][1:]):
            self.assertLess(a["blade_set_cm3"], b["blade_set_cm3"])
            self.assertLess(a["worst_m3_s"], b["worst_m3_s"])
        for d in r["frontier"] + r["best_by_size"]:
            self.assertLessEqual(d["axial_mm"], 50)
            self.assertEqual(len(d["points"]), 3)
            for k, p in zip(r["resistance_factors"], d["points"]):
                self.assertAlmostEqual(p["pa"], 2155*k*(p["flow_m3_s"]/2.34)**2, delta=0.1)
                self.assertAlmostEqual(p["torque_nm"]*math.tau*p["rpm"]/60, r["power_w"])
                self.assertAlmostEqual(p["efficiency"]*r["power_w"], p["pa"]*p["flow_m3_s"], delta=0.1)
            self.assertAlmostEqual(d["blade_set_g"]["WE43"], d["blade_set_cm3"]*1.84)
