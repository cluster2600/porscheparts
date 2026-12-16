"""Verify F3 lower cell receipts and the topology at panel intersections offline."""
import importlib.util
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
HERE = ROOT/"twins/964-chassis/cell-f3-20261216/mechanics/lower_cell"
SPEC = importlib.util.spec_from_file_location("lower_cell", HERE/"cell.py")
cell = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(cell)
REPORT = json.loads((HERE/"result.json").read_text())
RUNS = REPORT["runs"]


class LowerCellTest(unittest.TestCase):
    def test_receipt_and_work(self):
        self.assertEqual(cell.audit()["qualified_scan_contacts"], 0)
        self.assertFalse(REPORT["vehicle_stiffness_admitted"])
        self.assertFalse(REPORT["local_peak_stress_admitted"])
        self.assertEqual(cell.sha(HERE/"cell.py"), REPORT["script_sha256"])
        self.assertEqual(cell.base.IMAGE, REPORT["image"])
        self.assertEqual(len(RUNS), 21)
        self.assertEqual(len(set(v["dat_sha256"] for v in RUNS.values())), 21)
        for key, row in RUNS.items():
            with self.subTest(key=key):
                args = [row[n] for n in ("pitch_mm","lid","divider","walls","locked","theta_rad")]
                inp, pts, elems, groups, grips = cell.deck(*args)
                self.assertEqual(cell.sha256(inp).hexdigest(), row["inp_sha256"])
                self.assertEqual((len(pts),len(elems),len(grips)), (row["nodes"],row["elements"],row["grips"]))
                self.assertEqual(sum(g[2] for g in groups.values()),row["area_mm2"])
                theta, torque = row["theta_rad"], row["rear_torque_N_mm"]
                self.assertAlmostEqual(2*row["ELSE_N_mm"]/(torque*theta),1,delta=1e-5)
                self.assertAlmostEqual(torque*1369e-6/theta,row["equivalent_N_m2"],places=3)
                self.assertLess(max(row["relative_residuals"]),1e-5)
                self.assertEqual(row["max_axial_end_displacement_mm"] < 1e-6,row["locked"])
                self.assertTrue(all(x in (449,1818) and abs(y)>=632 and z<=376.5
                                    for x,y,z,_,_ in grips.values()))

    def test_shared_edges_and_holes(self):
        for pitch in (52,38,30):
            pts, elems, groups = cell.mesh(pitch,"opening",True,"ported")
            self.assertEqual(groups["front"][2],678136)
            self.assertEqual(groups["rear"][2],698432)
            self.assertEqual(groups["lid"][2],327*1369-240*266)
            self.assertNotIn((1818,0,335),pts)
            by_panel = {k:{n for e in elems[a-1:b] for n in e} for k,(a,b,_) in groups.items()}
            for name, pos, z in (("floor",163.5,198.5),("divider",163.5,295.5),("lid",163.5,462.5),
                                 ("floor",632,198.5)):
                for sign, side in ((-1,"R"),(1,"L")):
                    other = ("inner" if pos==632 else "web")+side
                    shared = {n for (x,y,h),n in pts.items() if y==sign*pos and h==z}
                    self.assertEqual(by_panel[name] & by_panel[other],shared)
                    self.assertGreater(len(shared),2*1369/pitch)
            for y in (-163.5,163.5):
                self.assertIn(pts[1818,y,295.5],by_panel["rear"] & by_panel["divider"])
            for x in (449,1818):
                self.assertIn(pts[x,632,376.5],by_panel["innerL"] & by_panel["front" if x==449 else "rear"])

    def test_fixture_sensitivity(self):
        self.assertLess(REPORT["largest_38_to_30_change_pct"],1)
        for name, gain in REPORT["divider_gain_pct"].items():
            a,b = [RUNS[name.replace("_0_",f"_{n}_")] for n in (0,1)]
            self.assertAlmostEqual(gain,100*(b["equivalent_N_m2"]/a["equivalent_N_m2"]-1),places=5)
            self.assertEqual(b["area_mm2"]-a["area_mm2"],327*1369)
        self.assertAlmostEqual(REPORT["divider_gain_pct"]["ported_opening_0_30_free"],14.448,places=3)
        self.assertAlmostEqual(REPORT["divider_gain_pct"]["ported_opening_0_30_fixed"],.066,places=3)
        for wall, expected in (("ported",.97),("none",.08)):
            a,b,c,d = RUNS[wall+"_opening_0_38_free"]["crown_chord"]
            self.assertAlmostEqual(d-a,expected,delta=.01)
            self.assertLess(a,b)
            self.assertLess(b,c)
            self.assertLess(c,d)
        fwd,rev = (RUNS["ported_opening_0_38_free"+suffix] for suffix in ("","_reverse"))
        self.assertAlmostEqual(fwd["rear_torque_N_mm"]/rev["rear_torque_N_mm"],-2,delta=1e-5)
        self.assertAlmostEqual(fwd["ELSE_N_mm"]/rev["ELSE_N_mm"],4,delta=1e-5)
