"""Synthetic Mi contact fixtures. No physical measurements are used."""
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1] / "twins/964-chassis/cell-f3-20261216/survey"


def digest(value):
    return sha256(value.encode()).hexdigest()


@unittest.skipUnless(importlib.util.find_spec("numpy"), "NumPy required")
class SurveyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        spec = importlib.util.spec_from_file_location("survey", ROOT / "check.py")
        cls.module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.module)

    def setUp(self):
        self.plan = json.loads((ROOT / "plan.json").read_bytes())
        self.data = json.loads((ROOT / "observations.json").read_bytes())
        self.plan.update(model_year=1992, gearbox="synthetic", source_and_contact_review_sha256=digest("review"),
                         control_length_mm=1000, control_limit_mm=.3, control_uncertainty_mm=.1,
                         point_limit_mm=.5, survey_uncertainty_mm=.1, source_uncertainty_mm=.1,
                         off_plane="I_right", unused_check="A_left")
        for key in ("specimen_record_sha256", "calibration_sha256"):
            self.plan[key] = self.data[key] = digest(key)
        self.data.update(variant="964_Carrera_2_Coupe", assembly="mounted_bolt_head_centres",
                         frame="right_handed_mm", control_observed_mm=1000.1,
                         independent_review_sha256=digest("second review"))
        self.rows = self.data["contacts"]
        points = {"B_right": (-652, 306, 167), "B_left": (-652, -306, 167),
                  "H_right": (1274, 218, 151), "H_left": (1274, -218, 151),
                  "off_plane": (2604, 320, 542), "unused_check": (-1179, -394, 387)}
        for key, (x, y, z) in points.items():
            self.rows[key].update(id=self.plan.get(key, key), xyz_mm=[y + 20, z - 70, x + 90], record_sha256=digest(key))

    def run_check(self):
        raw = json.dumps(self.plan)
        self.data["plan_sha256"] = digest(raw)
        return self.module.check(raw.encode(), json.dumps(self.data).encode())

    def test_proper_rotation_never_admits_geometry(self):
        result = self.run_check()
        self.assertTrue(result["within_diagnostic_limits"])
        self.assertEqual(result["unit_scale"], 1)
        self.assertAlmostEqual(result["rotation_determinant"], 1)
        self.assertAlmostEqual(result["held_out_signed_height_mm"]["I_right"], 402.0349333481)
        self.assertIsNone(result["source_to_scan_transform"])
        self.assertFalse(result["functional_geometry_admitted"])

    def test_global_mirror_evades_coplanar_fit(self):
        for row in self.rows.values():
            row["xyz_mm"][0] *= -1
        result = self.run_check()
        self.assertFalse(result["within_diagnostic_limits"])
        self.assertAlmostEqual(max(result["fit_residual_mm"].values()), 0)
        self.assertAlmostEqual(result["held_out_residual_mm"]["I_right"], 804.0698666962)
        self.assertLess(result["held_out_signed_height_mm"]["I_right"], 0)

    def test_unused_check_never_fitted(self):
        before = self.run_check()
        self.rows["unused_check"]["xyz_mm"][1] += .4
        result = self.run_check()
        self.assertFalse(result["within_diagnostic_limits"])
        self.assertEqual(before["fit_residual_mm"], result["fit_residual_mm"])
        self.assertAlmostEqual(result["held_out_residual_mm"]["A_left"], .4)

    def test_swapped_contact(self):
        left, right = self.rows["H_left"], self.rows["H_right"]
        left["xyz_mm"], right["xyz_mm"] = right["xyz_mm"], left["xyz_mm"]
        self.assertFalse(self.run_check()["within_diagnostic_limits"])

    def test_no_scale_estimation(self):
        for row in self.rows.values():
            row["xyz_mm"] = [v * 1.01 for v in row["xyz_mm"]]
        self.assertFalse(self.run_check()["within_diagnostic_limits"])
        self.data["control_observed_mm"] = 1010
        with self.assertRaisesRegex(ValueError, "length check"):
            self.run_check()

    def test_blank_plan_unbound_and_duplicate_fields(self):
        with self.assertRaises(ValueError):
            self.module.check((ROOT / "plan.json").read_bytes(), (ROOT / "observations.json").read_bytes())
        self.run_check()
        with self.assertRaisesRegex(ValueError, "Unbound"):
            self.module.check((json.dumps(self.plan) + " ").encode(), json.dumps(self.data).encode())
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            self.module.check(b'{"a":1, "a":2}', b"{}")

    def test_degenerate_pattern(self):
        for i, key in enumerate(self.module.FIT):
            self.rows[key]["xyz_mm"] = [i, 2 * i, 3 * i]
        with self.assertRaisesRegex(ValueError, "Degenerate"):
            self.run_check()

    def test_strict_input(self):
        first = self.rows["B_left"]
        for obj, key, invalid in [
            (self.plan, "model_year", None), (self.plan, "gearbox", "unknown"),
            (self.plan, "survey_uncertainty_mm", 0), (self.plan, "source_uncertainty_mm", .5),
            (self.plan, "nominal_sha256", digest("other")), (self.plan, "unused_check", "I_left"),
            (self.data, "assembly", "bare_frame"), (self.data, "variant", "993"),
            (self.data, "frame", "inches"), (self.data, "calibration_sha256", digest("other")),
            (self.data, "independent_review_sha256", None), (first, "record_sha256", digest("H_left")),
            (first, "id", "H_right"), (first, "xyz_mm", [0, True, 0]), (first, "xyz_mm", [0, float("nan"), 0]),
            (first, "xyz_mm", self.rows["H_left"]["xyz_mm"]), (first, "xyz_mm", None),
            (self.rows, "unused_check", None),
        ]:
            old, obj[key] = obj[key], invalid
            with self.subTest(key=key, value=invalid), self.assertRaises(ValueError):
                self.run_check()
            obj[key] = old
        del self.rows["unused_check"]
        with self.assertRaises(ValueError):
            self.run_check()
