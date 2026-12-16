"""Audit the F3 ideal tunnel torsion calculation with analytical trial fields."""
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import unittest
from unittest.mock import patch

FOLDER = Path(__file__).resolve().parents[1] / "twins/964-chassis/cell-f3-20261216/mechanics/fea"
RESULT = json.loads((FOLDER / "result.json").read_text())


class F3SectionTests(unittest.TestCase):
    def test_reference_and_scope(self):
        for key, path in (("script_sha256", FOLDER / "section.py"),
                          ("screen_result_sha256", FOLDER.parent / "result.json")):
            self.assertEqual(RESULT[key], sha256(path.read_bytes()).hexdigest())
        material = FOLDER.parents[2] / "material-reference-20261106/result.json"
        self.assertEqual(RESULT["G_MPa"], json.loads(material.read_bytes())["effective_G_MPa"])
        self.assertIsNone(RESULT["vehicle_torsion_Nm_per_degree"])
        self.assertFalse(RESULT["strength_evaluated"])
        self.assertFalse(RESULT["manufacturing_authorised"])

    def test_ring_bounds_and_units(self):
        w, h, t = 330, 267, 3
        area = w*h - (w-2*t)*(h-2*t)
        ring = RESULT["tunnel"]
        self.assertEqual(ring["area_mm2"], area)
        self.assertEqual(RESULT["pitch_mm"], 0.5)
        # Linear stress potential in the distance to the outer wall, constant in the hole.
        d = w*h*t - (w+h)*t**2 + 4*t**3/3
        lower = 4*d**2 / area
        # Trial warping proportional to y*z with coefficient minimising energy.
        iy = (w*h**3 - (w-2*t)*(h-2*t)**3) / 12
        iz = (h*w**3 - (h-2*t)*(w-2*t)**3) / 12
        upper = 4*iy*iz / (iy+iz)
        self.assertLess(lower, ring["lower_J_mm4"])
        self.assertLess(ring["upper_J_mm4"], upper)
        self.assertLess(ring["upper_J_mm4"]/ring["lower_J_mm4"] - 1, 0.001)
        bredt = 4*(w-t)**2*(h-t)**2*t / (2*(w+h-2*t))
        for name, j in (("bredt", bredt), ("lower", ring["lower_J_mm4"]), ("upper", ring["upper_J_mm4"])):
            self.assertAlmostEqual(RESULT[name+"_GJ_N_m2"], RESULT["G_MPa"]*j/1e6, places=5)

    def test_square_and_balance(self):
        square = RESULT["solid_24_mm_square"]
        exact = RESULT["square_series_J_mm4"]
        self.assertAlmostEqual(exact/24**4, 0.140577014955, places=11)
        self.assertLess(square["lower_J_mm4"], exact)
        self.assertLess(exact, square["upper_J_mm4"])
        for field in (square, RESULT["tunnel"]):
            self.assertLess(0, field["lower_J_mm4"])
            self.assertLess(field["lower_J_mm4"], field["upper_J_mm4"])
            self.assertEqual(field["area_mm2"], field["triangles"] * RESULT["pitch_mm"]**2 / 2)
            for key in ("relative_residual", "normalised_net_shear",
                        "relative_work_error", "relative_gap_identity_error"):
                self.assertGreaterEqual(field[key], 0)
                self.assertLess(field[key], 1e-8)

    @unittest.skipUnless(importlib.util.find_spec("scipy") and importlib.util.find_spec("numpy"),
                         "FE replay requires SciPy and NumPy")
    def test_replay_and_input_guards(self):
        spec = importlib.util.spec_from_file_location("f3_section", FOLDER / "section.py")
        solver = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(solver)
        for invalid in ((330.1, 267, 3), (2, 2, 2)):
            with self.assertRaisesRegex(ValueError, "grid-aligned"):
                solver.section(*invalid)
        with patch.object(solver, "MATERIAL", FOLDER / "section.py"):
            with self.assertRaisesRegex(ValueError, "F3 reference"):
                solver.report()
        replay = solver.report()
        for name in ("tunnel", "solid_24_mm_square"):
            for key in ("nodes", "triangles", "area_mm2"):
                self.assertEqual(RESULT[name][key], replay[name][key])
            for key in ("lower_J_mm4", "upper_J_mm4"):
                self.assertAlmostEqual(RESULT[name][key]/replay[name][key], 1, places=8)
