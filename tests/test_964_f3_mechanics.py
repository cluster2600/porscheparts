"""Independent checks of F3 section terms and inert coupon diffusion."""
from hashlib import sha256
import importlib.util
import json
import math
from pathlib import Path
import unittest
from unittest.mock import patch

FOLDER = Path(__file__).resolve().parents[1] / "twins/964-chassis/cell-f3-20261216/mechanics"
SPEC = importlib.util.spec_from_file_location("f3_mechanics", FOLDER / "screen.py")
SCREEN = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(SCREEN)


class F3MechanicsTests(unittest.TestCase):
    def test_replay_and_diffusion_similarity(self):
        result = SCREEN.report()
        self.assertEqual(result, json.loads((FOLDER / "result.json").read_text()))
        self.assertIsNone(result["vehicle_torsion_Nm_per_degree"])
        self.assertFalse(result["physical_laminate_or_process_selected"])
        self.assertFalse(result["manufacturing_authorised"])
        thin, thick = result["diffusion"]
        # Doubling slab thickness at fixed diffusivity quadruples time to the same response.
        a, b = thin["samples"][0], thick["samples"][-1]
        self.assertEqual(b["diffusivity_times_time_mm2"], 4 * a["diffusivity_times_time_mm2"])
        self.assertAlmostEqual(a["centre_fraction"], b["centre_fraction"], delta=0.0002)
        self.assertAlmostEqual(a["series_fraction"], 0.22768839)

    def test_section_by_subtraction_and_unit_torque_energy(self):
        # Check one box in isolation, both with and without the top plate.
        w, h, t = 330, 267, 3
        for lid in (False, True):
            section = SCREEN.section([(w, h, 0, lid)], 1e6, 1e6)
            void_height = h - 2*t
            outer_height = h if lid else h - t
            area = w * outer_height - (w - 2*t) * void_height
            void_z = t + void_height / 2
            z = (w * outer_height**2 / 2 - (w - 2*t) * void_height * void_z) / area
            iy = (w * outer_height**3 - (w - 2*t) * ((void_height+t)**3 - t**3)) / 3 - area * z**2
            self.assertAlmostEqual(section["neutral_z_mm"], z, places=5)
            self.assertAlmostEqual(section["axial_EIy_N_m2"], iy, places=5)
            shear_flow = 1 / (2 * (w-t) * (h-t))
            energy = sum(length * shear_flow**2 / (2*t) for length in [w-t, h-t] * 2)
            self.assertAlmostEqual(section["closed_path_GJ_N_m2"], 0.5 / energy if lid else 0, places=5)

    def test_reject_out_of_scope_dimensions_and_changed_elastic_source(self):
        with self.assertRaisesRegex(ValueError, "thin-wall"):
            SCREEN.section([(100, 5, 0, True)], 1, 1)
        with patch.object(Path, "read_bytes", return_value=b"{}"):
            with self.assertRaisesRegex(ValueError, "elastic reference"):
                SCREEN.report()

    def test_drape_receipt_matches_step_and_aligned_chord_solution(self):
        root = FOLDER.parents[3]
        receipt = json.loads((FOLDER / "drape.json").read_text())
        for key, path in [
                ("step_sha256", root / "parts/964-central-cell-f3/derived/cell.step"),
                ("script_sha256", FOLDER / "drape.py"),
                ("drape_tool_sha256", root / "scripts/kinematic_draping.py")]:
            self.assertEqual(receipt[key], sha256(path.read_bytes()).hexdigest())
        self.assertEqual(receipt["witness_checks_passed"], 24)
        self.assertEqual([r["warp_from_positive_y_deg"] for r in receipt["cases"]], [0, 30])
        for case in receipt["cases"]:
            self.assertEqual((case["crossings"], case["cells"]), (169, 144))
            self.assertLess(case["max_step_face_distance_mm"], 1e-6)
            self.assertLess(case["max_chord_error_mm"], 1e-8)
            self.assertLess(case["max_absolute_shear_deg"], 0.05)
            self.assertLess(case["max_unrolled_error_mm"], 0.01)
        # Six circumferential chords out from the seed, unrolled as arcs.
        r, d = receipt["radius_mm"], receipt["chord_mm"]
        error = 6 * (2*r * math.asin(d/(2*r)) - d)
        self.assertAlmostEqual(receipt["cases"][0]["max_unrolled_error_mm"], error, places=8)
        self.assertFalse(receipt["manufacturing_authorised"])
        self.assertFalse(receipt["whole_mould_draped"])

    def test_female_segment_contact_and_release(self):
        receipt = json.loads((FOLDER / "tool_patch.json").read_text())
        step = FOLDER.parents[3] / "parts/964-central-cell-f3/derived/cell.step"
        self.assertEqual(receipt["input_sha256"], sha256(step.read_bytes()).hexdigest())
        self.assertEqual(receipt["script_sha256"], sha256((FOLDER / "tool_patch.py").read_bytes()).hexdigest())
        (x1, x2), (y1, y2) = receipt["footprint_xy_mm"]
        cx, _ = receipt["cylinder_axis_xz_mm"]
        r = receipt["radius_mm"]
        # Obtain the curved area from the chord joining the contact endpoints.
        height = lambda x: math.sqrt(r*r - (x-cx)**2)
        chord = math.hypot(x2-x1, height(x2)-height(x1))
        area = (y2-y1) * 2*r * math.asin(chord/(2*r))
        self.assertAlmostEqual(receipt["contact_area_mm2"], area, places=5)
        self.assertAlmostEqual(receipt["reverse_0_25_mm_overlap_mm3"], (x2-x1)*(y2-y1)*0.25, places=5)
        self.assertAlmostEqual(receipt["common_volume_with_sill_mm3"], 0, places=5)
        dx, dy, dz = receipt["straight_pull_mm"]
        self.assertEqual(dx, 0)
        self.assertGreater(dy, receipt["sill_y_extent_from_inboard_tool_edge_mm"])
        self.assertGreater(dz, 0)
        for key, count in [("envelope_excluding_contact_part", 19), ("final", 20)]:
            self.assertEqual(receipt[key]["pairs"], count)
            self.assertGreater(receipt[key]["minimum_mm"], 0)
        self.assertFalse(receipt["full_mould"])
        self.assertFalse(receipt["manufacturing_authorised"])
