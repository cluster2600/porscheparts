"""Contour and adjacent-layer controls for the horizontal PicoGK build."""

import json
import sys
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "parts/993-eng-carrier-0001/source/picogk-whole-20261216"
sys.path.insert(0, str(SRC))
try:
    import slices
finally:
    sys.path.pop(0)


def walls(side, lo=0.0, hi=0.16):
    """Outward vertical side triangles of a square prism."""
    p = np.array([[0.0, 0.0, lo], [side, 0.0, lo], [side, side, lo], [0.0, side, lo]])
    q = np.roll(p, -1, axis=0)
    offset = [0.0, 0.0, hi - lo]
    return np.concatenate(
        (
            np.stack((p, q, p + offset), axis=1),
            np.stack((q, q + offset, p + offset), axis=1),
        )
    )


class CarrierSlices(unittest.TestCase):
    def test_hole_and_partial_top_layer(self):
        prism = np.concatenate(
            (walls(3, hi=0.14), walls(1, hi=0.14)[:, ::-1] + [1.0, 1.0, 0.0])
        )
        report, rows, _ = slices.scan(prism)
        self.assertEqual(report["layers"], 4)
        self.assertEqual(report["outer_ccw"], 4)
        self.assertEqual(report["holes_cw"], 4)
        self.assertAlmostEqual(report["volume_mm3"], 8 * 0.14)
        np.testing.assert_allclose(rows[:, 3], 8)
        self.assertEqual(report["new_islands_above_base"], [])

    def test_open_branched_reversed_sections(self):
        mesh = walls(1)
        for bad in (mesh[1:], np.concatenate([mesh, mesh]), mesh[:, ::-1]):
            with self.assertRaises(ValueError):
                slices.section(bad, 0.03)

    def test_reject_vertex_plane(self):
        z = 0.500625 * 0.04
        mesh = np.concatenate([walls(1, hi=z), walls(1, lo=z)])
        with self.assertRaisesRegex(ValueError, "STL vertex"):
            slices.scan(mesh)

    def test_reject_nested_solid_regions(self):
        mesh = np.concatenate((walls(3), walls(1) + [1.0, 1.0, 0.0]))
        with self.assertRaisesRegex(ValueError, "topology"):
            slices.section(mesh, 0.03)

    def test_side_contact_is_not_an_area_overlap(self):
        # The second square touches only the former footprint's edge.
        tri = np.concatenate([walls(1, hi=0.04), walls(1, lo=0.04) + [1.0, 0.0, 0.0]])
        report, rows, _ = slices.scan(tri)
        self.assertEqual(report["unlinked_layer_ranges"], [[2, 4]])
        self.assertEqual([x["layer"] for x in report["new_islands_above_base"]], [2])
        self.assertAlmostEqual(rows[1, 4], 1.0)
        tri[8:, :, 0] -= 0.2
        report, rows, _ = slices.scan(tri)
        self.assertEqual(report["new_islands_above_base"], [])
        self.assertAlmostEqual(rows[1, 4], 0.8)

    def test_horizontal_receipt(self):
        folder = ROOT / "docs/reports/carrier-picogk-whole-20261216"
        ref = json.loads((folder / "0250.json").read_text())
        report = json.loads((folder / "slices.json").read_text())
        self.assertEqual(report["stl_sha256"], ref["measure"]["stl_sha256"])
        self.assertEqual(report["layers"], 1300)
        self.assertTrue(report["all_layers_closed_unbranched_valid"])
        self.assertGreater(report["minimum_vertex_clearance_z_mm"], 0.0)
        self.assertAlmostEqual(
            report["reference_volume_mm3"], ref["surface"]["signed_volume_mm3"]
        )
        self.assertLess(abs(report["volume_mm3"] - report["reference_volume_mm3"]), 1.0)
        self.assertEqual(report["unlinked_layer_ranges"], [[151, 272]])
        self.assertEqual(len(report["new_islands_above_base"][0]["regions"]), 2)

    def test_rotations_and_vertical_slices(self):
        from unittest.mock import patch

        with patch.dict(sys.modules), patch.object(sys, "path", [str(SRC), *sys.path]):
            from orientation import rotation
        folder = ROOT / "docs/reports/carrier-picogk-whole-20261216"
        readout = json.loads((folder / "angles.json").read_text())
        self.assertEqual(len(readout["rows"]), 129)
        for row in readout["rows"]:
            M = rotation(row["roll_deg"], row["tilt_deg"])
            np.testing.assert_allclose(M @ M.T, np.eye(3), atol=1e-14)
            self.assertAlmostEqual(np.linalg.det(M), 1)
            np.testing.assert_allclose(row["part_to_build"], M, atol=1e-14)
        np.testing.assert_allclose(rotation(0, 90)[2], [1, 0, 0], atol=1e-14)
        for path in folder.glob("tilt-*-report.json"):
            report = json.loads(path.read_text())
            self.assertEqual(report["stl_sha256"], readout["stl_sha256"])
            self.assertTrue(report["all_layers_closed_unbranched_valid"])
            self.assertLess(abs(report["relative_error_pct"]), 0.001)
            self.assertEqual(
                not report["new_islands_above_base"], report["tilt_deg"] == 90
            )

    def test_transitions_and_fixture_invariance(self):
        from hashlib import sha256

        folder = ROOT / "docs/reports/carrier-picogk-whole-20261216"
        ref = json.loads((folder / "0250.json").read_text())
        original = json.loads((folder / "elastic.json").read_text())
        for name in ["ramp", "taper"]:
            source = folder / f"{name}.json"
            data = json.loads(source.read_text())
            v = data["vertical"]
            self.assertTrue(data["unchanged_readback"])
            for key in ref["measure"]:
                if key not in ("stl_sha256", "triangles"):
                    self.assertEqual(data["measure"][key], ref["measure"][key])
            self.assertTrue(data["reread"]["input_surface_pass"])
            self.assertEqual(v["stl_sha256"], data["measure"]["stl_sha256"])
            self.assertEqual(v["layers"], 14800)
            self.assertTrue(v["all_layers_closed_unbranched_valid"])
            self.assertEqual(v["new_islands_above_base"], [])
            self.assertEqual(v["unlinked_layer_ranges"], [])
            self.assertLess(abs(v["relative_error_pct"]), 0.001)
            self.assertAlmostEqual(
                v["largest_added_footprints"][0]["area_mm2"], 88.1326863, places=5
            )
            paired = json.loads((folder / f"{name}-elastic.json").read_text())
            self.assertEqual(
                paired["variant_sha256"], sha256(source.read_bytes()).hexdigest()
            )
            self.assertEqual(
                paired["reference_sha256"],
                sha256((folder / "elastic.json").read_bytes()).hexdigest(),
            )
            self.assertEqual(paired["retained_stl_sha256"], v["stl_sha256"])
            self.assertEqual(paired["library_sha256"], original["library_sha256"])
            base = [
                x
                for x in original["levels"]
                if x["status"] == "balanced_elastic_screen"
            ]
            self.assertEqual(len(paired["levels"]), 5)
            for a, b in zip(base, paired["levels"], strict=True):
                self.assertEqual(a["pitch_mm"], b["pitch_mm"])
                self.assertTrue(b["fixture_coordinates_equal"])
                self.assertLess(b["maximum_absolute_weight_difference"], 1e-13)
                for case, delta in b["change_pct_vs_reference_at_same_pitch"].items():
                    for key, change in delta.items():
                        self.assertAlmostEqual(
                            change,
                            100 * (b["cases"][case][key] / a["cases"][case][key] - 1),
                        )

    def test_fine_transition_and_build_replay(self):
        folder = ROOT / "docs/reports/carrier-picogk-whole-20261216"

        def read(stem):
            return json.loads((folder / (stem + ".json")).read_text())

        replay = read("replay")
        for key, stem in (("ramp", "ramp"), ("reference", "0250")):
            self.assertEqual(
                replay[key]["retained_stl_sha256"], read(stem)["measure"]["stl_sha256"]
            )
            self.assertEqual(
                replay[key]["replay"]["stl_sha256"], read(stem)["build"]["stl_sha256"]
            )
        original = read("vertical-0125")
        self.assertEqual(original["stl_sha256"], read("0125")["measure"]["stl_sha256"])
        self.assertEqual(original["new_islands_above_base"], [])
        self.assertEqual(original["unlinked_layer_ranges"], [])
        d = read("ramp-0125")
        self.assertEqual(original["layers"], d["vertical"]["layers"])
        self.assertAlmostEqual(
            1
            - d["vertical"]["largest_added_footprints"][0]["area_mm2"]
            / original["largest_added_footprints"][0]["area_mm2"],
            0.7862868,
            places=6,
        )
        self.assertTrue(d["unchanged_readback"])
        self.assertTrue(d["reread"]["input_surface_pass"])
        self.assertEqual(
            d["reread"]["exact_signed_volume_mm3"],
            d["surface"]["exact_signed_volume_mm3"],
        )
        self.assertEqual(d["measure"]["stl_sha256"], d["vertical"]["stl_sha256"])
        for key, value in read("0125")["measure"].items():
            if key not in ("stl_sha256", "triangles"):
                self.assertEqual(d["measure"][key], value)
        self.assertAlmostEqual(
            d["stl_mass_kg"], d["surface"]["signed_volume_mm3"] * 4.42e-6
        )
        self.assertLess(abs(d["stl_mass_kg"] / read("ramp")["stl_mass_kg"] - 1), 0.0005)
        self.assertEqual(d["vertical"]["layers"], 14800)
        self.assertEqual(d["vertical"]["new_islands_above_base"], [])
        self.assertEqual(d["vertical"]["unlinked_layer_ranges"], [])
        self.assertEqual(d["vertical"]["largest_added_footprints"][0]["layer"], 4776)
        self.assertTrue(d["vertical"]["all_layers_closed_unbranched_valid"])
        self.assertLess(abs(d["vertical"]["relative_error_pct"]), 0.001)

    def test_nested_results_belong_to_the_right_surface(self):
        from hashlib import sha256

        folder = ROOT / "docs/reports/carrier-picogk-whole-20261216"
        for prefix in ("", "ramp-"):

            def get(stem):
                return (folder / (prefix + stem + ".json")).read_bytes()

            coarse = json.loads(get("elastic"))
            mid = json.loads(get("nested"))
            third = json.loads(get("third"))
            regions = json.loads(get("regions"))
            self.assertEqual(
                mid["coarse_results_sha256"], sha256(get("elastic")).hexdigest()
            )
            self.assertEqual(
                third["coarse_results_sha256"], sha256(get("nested")).hexdigest()
            )
            self.assertEqual(regions["source_sha256"], sha256(get("third")).hexdigest())
            self.assertEqual(mid["fields_sha256"], third["coarse_fields_sha256"])
            self.assertEqual(mid["occupied_volume_mm3"], third["occupied_volume_mm3"])
            for result in [mid, third]:
                self.assertEqual(
                    result["retained_stl_sha256"], coarse["retained_stl_sha256"]
                )
                self.assertEqual(result["cells"], result["coarse_cells"] * 8)
                self.assertFalse(result["converged"])
                for name, case in result["cases"].items():
                    self.assertLess(max(case["relative_error"].values()), 1e-7)
                    self.assertGreater(case["energy_norm_fraction"], 0.01)
                    self.assertAlmostEqual(
                        case["energy_norm_fraction"] ** 2,
                        1 - case["coarse_work_Nmm"] / case["work_Nmm"],
                        delta=1e-7,
                    )
                    self.assertAlmostEqual(sum(regions["cases"][name]["fractions"]), 1)
