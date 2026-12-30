"""Cross-check the saved carrier runs against the declared design and load cases."""

import hashlib
import importlib.util
import json
import math
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "parts/993-eng-carrier-0001/source/picogk-span-20261230"
REPORT = ROOT / "docs/reports/carrier-span-20261230"


def module(name):
    spec = importlib.util.spec_from_file_location(
        "span_" + name, SOURCE / (name + ".py")
    )
    m = importlib.util.module_from_spec(spec)
    with patch.object(sys, "path", [str(SOURCE), *sys.path]):
        spec.loader.exec_module(m)
    return m


def receipt(name):
    return json.loads((REPORT / (name + ".json")).read_bytes())


class CarrierEvidence(unittest.TestCase):
    def test_range_and_reversed_rows(self):
        study = module("study")
        self.assertEqual(study.report(), receipt("domain"))
        nominal, corners = study.inputs()
        self.assertEqual(len(set(tuple(p.values()) for p in corners)), 256)
        self.assertEqual(study.centres(nominal)[0], [-69.75, 32.25])
        self.assertGreater(
            corners[62]["lower_pair_apart"], corners[62]["upper_pair_apart"]
        )
        with self.assertRaises(ValueError):
            study.coverage(dict(nominal, group_sideways=20))
        surfaces = receipt("surfaces")
        for name, point in (
            ("coarse", nominal),
            ("fine", nominal),
            ("reverse", corners[62]),
            ("extreme", corners[255]),
        ):
            d = surfaces[name]
            self.assertEqual(d["build"]["inputs_mm"], point)
            self.assertEqual(
                d["surface"]["exact_signed_volume_mm3"],
                d["reread"]["exact_signed_volume_mm3"],
            )
            self.assertFalse(d["build"]["manufacturing_authorized"])
            self.assertEqual(d["build"]["input_sha256"], study.INPUT_SHA)
            self.assertEqual(len(d["features"]["sections"]), 6)

    def test_patch_matches_mechanical_and_layer_sources(self):
        s = receipt("surfaces")
        p = s["local"]["patch"]
        self.assertEqual(p["source_sha256"], s["fine"]["retained_stl_sha256"])
        self.assertEqual(p["target_sha256"], s["local"]["retained_stl_sha256"])
        self.assertEqual(p["removed_faces"], 2 * p["collapsed_edges"])
        self.assertLess(p["continuous_hausdorff_upper_bound_mm"], 0.0035)
        self.assertTrue(p["oriented_triangle_multiset_matches"])
        self.assertTrue(p["collapsed_segments_on_surviving_edges"])
        self.assertEqual(s["local"]["remesh"]["after"]["quality_below_0_1"], 0)
        for case in s.values():
            self.assertTrue(case["reread"]["input_surface_pass"])
            if "inverted" in case:
                row = case["inverted"]
                self.assertEqual(row["stl_sha256"], case["retained_stl_sha256"])
                self.assertEqual(row["new_island_count"], 0)
                self.assertEqual(row["unlinked_layer_ranges"], [])
                self.assertEqual(row["label"], "roll+180_tilt+75")
                self.assertEqual(
                    row["layers"], math.ceil(np.ptp(row["build_z_span_mm"]) / 0.06)
                )
                self.assertLess(
                    abs(row["volume_mm3"] - case["reread"]["signed_volume_mm3"]),
                    row["quadrature_bound_mm3"],
                )
        occupancy = receipt("occupancy")
        self.assertEqual(occupancy["target_sha256"], p["target_sha256"])
        self.assertEqual([r["changed"] for r in occupancy["levels"]], [0, 0, 0])
        for policy in ("exclude", "include"):
            self.assertEqual(
                occupancy["levels"][1][policy + "_sha256"],
                receipt("h8")["levels"]["fine_" + policy]["occupancy_sha256"],
            )

    def test_energy_and_reference(self):
        anchor = receipt("h8")
        self.assertEqual(
            receipt("rescan")["reference_h8_sha256"],
            hashlib.sha256((REPORT / "h8.json").read_bytes()).hexdigest(),
        )
        for name, source in (("cycle", "parent"), ("rescan", "rescan")):
            result = receipt(name)
            self.assertFalse(result["manufacturing_authorized"])
            self.assertEqual(
                result["retained_stl_sha256"], anchor["retained_stl_sha256"]
            )
            levels = result["levels"]
            for load in ("gravity", "combined"):
                first = levels[0]["cases"][load]["work_Nmm"]
                base = anchor["levels"][source]["cases"][load]["work_Nmm"]
                self.assertAlmostEqual(first / base, 1, places=7)
                for left, right in zip(levels, levels[1:]):
                    self.assertEqual(right["cells"], left["cells"] * 8)
                    r = right["cases"][load]
                    ratio = 1 - left["cases"][load]["work_Nmm"] / r["work_Nmm"]
                    self.assertAlmostEqual(
                        (r["relative_increment_energy_norm_pct"] / 100) ** 2,
                        ratio,
                        places=6,
                    )
                    self.assertLess(max(r["relative_error"].values()), 1e-7)
                    self.assertGreater(r["relative_increment_energy_norm_pct"], 1)
        for level in anchor["levels"].values():
            for key, case in level["cases"].items():
                force = anchor["wrenches_at_P"][key]
                delta = np.subtract(
                    anchor["load_origin_P_mm"], anchor["support_midpoint_O_mm"]
                )
                moment = force["local_moment_Nmm"] + np.cross(delta, force["force_N"])
                np.testing.assert_allclose(
                    case["reaction_N"], -np.array(force["force_N"]), atol=1e-4, rtol=0
                )
                np.testing.assert_allclose(
                    case["reaction_moment_about_O_Nmm"], -moment, atol=1e-2, rtol=0
                )

    def test_transformed_sections_refuse_mirror(self):
        tilt = module("tilt")
        v = np.array([[0, 0, 0], [8, 0, 0], [0, 2, 0], [0, 0, 3]], float)
        faces = v[[[0, 2, 1], [0, 1, 3], [0, 3, 2], [1, 2, 3]]]
        with self.assertRaises(ValueError):
            tilt.screen(faces, -np.eye(3), 8, 0.06)
        R = np.array(receipt("surfaces")["local"]["inverted"]["part_to_build"])
        self.assertTrue(
            tilt.screen(faces, R, 8, 0.06)["all_layers_closed_unbranched_valid"]
        )
