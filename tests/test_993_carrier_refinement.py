"""Check the retained adaptive hierarchy and rotated stock evidence."""

import json
import math
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "parts/993-eng-carrier-0001/source/picogk-span-20261230"
with patch.dict(sys.modules), patch.object(sys, "path", [str(SOURCE), *sys.path]):
    import diagonal
    from face_check import NEW_SHA


def get(name):
    path = ROOT / "docs/reports/carrier-span-20261230" / (name + ".json")
    return json.loads(path.read_bytes())


class RefinedStudy(unittest.TestCase):
    def test_energy_and_mesh_chain(self):
        previous = get("fitted-nested")
        for name in ("coupled", "rim", "edge"):
            row = get(name)
            self.assertIs(row["manufacturing_authorized"], False)
            self.assertEqual(row["retained_stl_sha256"], NEW_SHA)
            for field in ("coordinates_sha256", "elements_sha256"):
                self.assertEqual(row["source_" + field], previous[field])
            self.assertAlmostEqual(
                row["volume_mm3"] / previous["volume_mm3"], 1, places=10
            )
            self.assertEqual(row["cells"], previous["cells"] + 7 * row["parents_split"])
            fixed = (
                row["fixed_nodes"]
                if name == "coupled"
                else row["fixed_independent_nodes"]
            )
            self.assertEqual(
                row["free_dofs"], 3 * (row["nodes"] - row["dependent_nodes"] - fixed)
            )
            self.assertEqual(
                row["dependent_nodes"], row["dependent_edges"] + row["dependent_faces"]
            )
            for case in ("gravity", "combined"):
                base = row["composite_reference"][case]
                new = row["cases"][case]
                self.assertAlmostEqual(
                    base["original_work_Nmm"], previous["cases"][case]["work_Nmm"]
                )
                self.assertAlmostEqual(new["previous_work_Nmm"], base["work_Nmm"])
                self.assertGreater(new["work_Nmm"], base["work_Nmm"])
                norm = math.sqrt(1 - base["work_Nmm"] / new["work_Nmm"])
                self.assertAlmostEqual(
                    norm * 100, new["relative_increment_energy_norm_pct"], places=6
                )
                for record in (base, new):
                    self.assertLess(max(record["relative_error"].values()), 1e-7)
                    self.assertLess(record["recursive_residual"], 1e-9)
                    self.assertAlmostEqual(
                        2 * record["strain_energy_Nmm"] / record["work_Nmm"],
                        1,
                        places=7,
                    )
            previous = row

    def test_first_sections_and_ray_lengths(self):
        for name, angle, count in (
            ("diagonal", 0, 4),
            ("d46", 46, 1),
            ("d49", 49, 1),
            ("i60", 60, 1),
            ("i71", 71, 1),
            ("i72", 72, 0),
        ):
            r = get(name)
            frame = diagonal.rotation(angle, name.startswith("i"))
            np.testing.assert_allclose(frame, r["part_to_build"], atol=1e-14)
            self.assertEqual(r["stl_sha256"], NEW_SHA)
            self.assertIs(r["manufacturing_authorized"], False)
            self.assertTrue(r["all_layers_closed_unbranched_valid"])
            self.assertEqual(count, r["new_island_count"])
            self.assertEqual(len(r["starts"]), count + r["base_components"])
            for a in r["starts"]:
                self.assertGreater(a["in_section_radius_mm"], 0)
                p = frame @ a["section_point_part_mm"]
                np.testing.assert_allclose(p, a["section_point_build_mm"], atol=1e-10)
                self.assertAlmostEqual(
                    p[2], r["first_z_mm"] + (a["layer"] - 1) * r["layer_height_mm"]
                )
            if angle:
                v = r["vertical_paths"]
                self.assertLess(abs(v["volume_error_pct"]), 0.1)
                for cone, area in r["projected_mm2_by_cone_degrees"].items():
                    stats = v["screens"][cone]
                    self.assertAlmostEqual(
                        stats["facet_projection_mm2"], area, places=5
                    )
                    self.assertAlmostEqual(
                        stats["sampled_projection_mm2"],
                        stats["stock"]["projected_mm2"]
                        + stats["datum"]["projected_mm2"],
                    )
        poses = get("support")["poses"]
        flat = poses["flat"]["screens"]
        self.assertGreater(
            flat["45_including_ties"]["facet_projection_mm2"],
            15 * flat["45"]["facet_projection_mm2"],
        )
        for key in ("R177", "R180"):
            for s in poses[key]["screens"].values():
                self.assertEqual(s["projected_area_on_fixture_floor_mm2"], 0)
                self.assertEqual(s["projected_area_on_fixture_roof_mm2"], 0)
