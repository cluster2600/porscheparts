"""Independent analytical and mesh checks for the tunnel aperture study."""
from hashlib import sha256
import json
import unittest

import importlib.util
from pathlib import Path

HERE = Path(__file__).resolve().parents[1] / "twins/964-chassis/cell-f3-20261216/mechanics/aperture"
NATIVE = importlib.util.find_spec("scipy") and importlib.util.find_spec("numpy")
if NATIVE:
    spec = importlib.util.spec_from_file_location("aperture", HERE / "aperture.py")
    a = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(a)


class F3ApertureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r = json.loads((HERE/"result.json").read_bytes())
        cls.c = cls.r["cases"]

    def test_replay_and_limits(self):
        self.assertEqual(self.r["inputs_sha256"], sha256((HERE/"inputs.json").read_bytes()).hexdigest())
        self.assertEqual(self.r["script_sha256"], sha256((HERE/"aperture.py").read_bytes()).hexdigest())
        self.assertFalse(self.r["manufacture_or_fit_verified"])
        self.assertIsNone(self.r["vehicle_stiffness"])
        inputs = json.loads((HERE / "inputs.json").read_bytes())
        self.assertEqual(inputs["F3_usdc_sha256"], sha256((HERE.parents[1] / "F3.usdc").read_bytes()).hexdigest())
        ref = json.loads((HERE.parent / "fea/result.json").read_bytes())
        for k, v in inputs["reference"].items():
            self.assertEqual(ref[k], v)

    @unittest.skipUnless(NATIVE, "FE replay requires SciPy and NumPy")
    def test_replay_solver(self):
        replay = a.report()
        for key,case in self.c.items():
            for stored, new in zip(case["GJ_N_m2"], replay["cases"][key]["GJ_N_m2"]):
                self.assertAlmostEqual(stored/new,1,places=8)
            for k in ("relative_residual","relative_gap_identity_error","relative_work_error","normalised_net_shear"):
                self.assertTrue(0 <= case[k] < 1e-8)

    def test_material_and_holes(self):
        expected = {"closed":(330*267-324*261,[324*261]), "bare":(330*249-324*246,[]),
                    "strips":(330*267-324*261-266*3,[]), "same_height_U":(330*267-324*264,[]),
                    "lower_box": (330*249-324*(249-100)-324*94,[324*94]),
                    "cells":(330*249-278*246-2*20*243,[20*243,20*243])}
        for k,(area,holes) in expected.items():
            self.assertEqual(self.c[k]["area_mm2"],area)
            self.assertEqual(self.c[k]["holes_mm2"],holes)
        # Independent distance-to-wall stress trial for each sealed side cell.
        integral = 26*249*3 - (26+249)*9 + 4*27/3
        self.assertGreater(self.c["cells"]["lower_J_mm4"],2*4*integral**2/(26*249-20*243))
        self.assertEqual(self.r["side_cells_transverse_gaps_to_mesh_boxes_mm"]["Gearshift/Tower"],14)

    def test_lower_cell_trial_bound_and_interference(self):
        case = self.c["lower_box"]
        # Extend a distance-to-wall trial function by zero through the upper ears.
        integral = 330*100*3 - (330+100)*9 + 4*27/3
        self.assertGreater(case["lower_J_mm4"],4*integral**2/(330*100-324*94))
        self.assertLess(case["upper_J_mm4"],self.c["closed"]["lower_J_mm4"])
        plate = self.r["lower_box_C2_only"]
        self.assertEqual(plate["partition_z_mm"],[294,297])
        self.assertEqual(plate["vertical_gaps_mm"]["Gearshift/Rod"],17)
        self.assertEqual(plate["intersects_centred_envelopes"],["Tooling/Mandrel","Transmission/Tube"])
        self.assertFalse(plate["tooling_resolved"])

    @unittest.skipUnless(NATIVE, "FE replay requires SciPy and NumPy")
    def test_open_strip_control_and_nested_bounds(self):
        s = self.r["strip_36x3_control"]
        self.assertLess(s["lower_J_mm4"],306.98328)
        self.assertGreater(s["upper_J_mm4"],306.98328)
        for key in ("bare","strips"):
            fine = self.c[key]
            coarse = a.solve(330, fine["height_mm"],3,key,.5)
            self.assertLess(coarse["lower_J_mm4"],fine["lower_J_mm4"])
            self.assertGreater(coarse["upper_J_mm4"],fine["upper_J_mm4"])
            # Thin-strip limit of the same uniform section, allowing for corners.
            estimate = fine["area_mm2"] * 3**2 / 3
            self.assertLess(fine["lower_J_mm4"],estimate)
            self.assertGreater(fine["upper_J_mm4"],estimate)

    @unittest.skipUnless(NATIVE, "FE replay requires SciPy and NumPy")
    def test_reject_invalid_mesh_and_topology(self):
        for args in ((330,249,3,'missing',.5),(330,267,3,'strips',.3),(310,249,3,'cells',.5)):
            with self.assertRaises(ValueError):
                a.solve(*args)


if __name__ == "__main__":
    unittest.main()
