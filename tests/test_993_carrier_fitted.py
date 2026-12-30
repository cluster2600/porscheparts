"""Independent references for the carrier mesh deformation and warped H8 solve."""

from pathlib import Path
import sys
import unittest
from unittest.mock import patch
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
T = ROOT / "parts/993-eng-carrier-0001/source/picogk-span-20261230"
with patch.object(sys, "path", [str(T), *sys.path]), patch.dict(sys.modules):
    import fitted as fit
    import h8


class FittedTest(unittest.TestCase):
    def test_background_extension_and_invalid_map(self):
        xyz = h8.CORNERS.astype(float)
        cells = fit.incident(xyz, 1.0)
        self.assertEqual(len(cells), 27)
        delta = np.zeros_like(xyz)
        delta[-1] = [0, 0, -1.3]
        val = fit.lower_bound(np.vstack([delta, np.zeros(3)]), cells, 1.0)
        self.assertLess(val.min(), 0)
        corrected, info = fit.restrict_motion(xyz, delta, 1.0)
        self.assertGreater(info["reductions"], 0)
        self.assertGreaterEqual(info["min_symmetric_eigenvalue"], fit.FLOOR)
        self.assertLess(np.linalg.norm(corrected), np.linalg.norm(delta))
        with self.assertRaises(ValueError):
            fit.incident(np.vstack([xyz, xyz[-1]]), 1.0)

    def test_affine_field_energy_and_rigid_modes_in_warped_cell(self):
        xyz = h8.CORNERS.astype(float)
        xyz[-1] += [0.16, 0.13, -0.19]
        cell = np.arange(8)[None, :]
        k, volume = fit.stiffness(xyz, cell)
        self.assertAlmostEqual(volume, 1 + (0.16 + 0.13 - 0.19) / 4)
        self.assertEqual(np.linalg.matrix_rank(k[0], tol=1e-8), 18)
        np.testing.assert_allclose(k, k.transpose(0, 2, 1), atol=1e-9)
        d = np.array([[2, 1, -3], [0.2, 0.6, 0.5], [2, 2, 0.1]]) * 0.001
        u = (xyz @ d).ravel()
        strain = (d + d.T) / 2
        _, _, lam, mu = h8.brick(1.0, h8.E, h8.NU)
        reference = volume * (lam * np.trace(strain) ** 2 + 2 * mu * (strain**2).sum())
        self.assertAlmostEqual(u @ k[0] @ u, reference)
        spin = (xyz @ (d - d.T)).ravel()
        np.testing.assert_allclose(k[0] @ spin, 0, atol=1e-9)
        with self.assertRaises(ValueError):
            fit.stiffness(-xyz, cell)

    def test_child_energy_transfer_on_warped_parent(self):
        import importlib

        with patch.object(sys, "path", [str(T), *sys.path]), patch.dict(sys.modules):
            importlib.import_module("direct")
            parent = np.ones((1, 1, 1), bool)
            grid = np.ones((2, 2, 2), bool)
            x, c, _, _ = h8.connectivity(parent, 0, 2.0)
            xf, cells, ids, _ = h8.connectivity(grid, 0, 1.0)
            P = h8.refine_map(parent, c, cells, ids, len(xf))
            x[-1] += [0.2, 0.4, -0.6]
            xyz = P @ x
            child, volume = fit.stiffness(xyz, cells)
            projected = fit.submatrix(child, grid, ids)
        Q = np.kron(P.toarray(), np.eye(3))
        assembled = np.zeros((xyz.size, xyz.size))
        for block, indices in zip(child, cells, strict=True):
            idx = (3 * indices[:, None] + np.arange(3)).ravel()
            assembled[np.ix_(idx, idx)] += block
        np.testing.assert_allclose(
            projected[0], Q.T @ assembled @ Q, rtol=1e-12, atol=1e-9
        )
        coarse, vol = fit.stiffness(x, c)
        self.assertAlmostEqual(volume, vol)
        self.assertGreater(abs(coarse - projected).max(), 0.01)
        baseline, vol = fit.stiffness(xf, cells)
        np.testing.assert_allclose(
            baseline, np.tile(h8.brick(1.0, h8.E, h8.NU)[0], (8, 1, 1)), atol=1e-9
        )
        self.assertAlmostEqual(vol, 8.0)

    def test_stress_reintegration_with_arbitrary_point_load(self):
        xyz = h8.CORNERS.astype(float)
        xyz[-1] += [0.2, 0.1, 0.05]
        cells = np.arange(8)[None, :]
        Ke, _ = fit.stiffness(xyz, cells)
        fixed = xyz[:, 0] == 0
        force = np.zeros((2, 8, 3))
        force[:, -1] = [[1, 2, 3], [4, 5, 6]]
        u = np.zeros_like(force)
        u[:, 4:] = np.linalg.solve(
            Ke[0, 12:, 12:], force[:, 4:].reshape(2, -1).T
        ).T.reshape(2, -1, 3)
        cases = fit.recover(xyz, cells, fixed, force, u)
        self.assertLess(max(cases["combined"]["relative_error"].values()), 1e-12)
        with self.assertRaises(ValueError):
            fit.recover(xyz, cells, fixed, force, u * 1.01)

    def test_projected_area_slabs(self):
        with patch.object(sys, "path", [str(T), *sys.path]), patch.dict(sys.modules):
            import footprint
        tri = np.array([[[0.0, 0, 0], [0, 1, 0], [1, 0, 1]]])
        self.assertEqual(footprint.projected_areas(tri, 0, 0.5), (0.375, 0.0))
        self.assertEqual(
            footprint.projected_areas(tri[:, ::-1], 0.5, 1.0), (0.0, 0.125)
        )
        tri[:, :, 2] = 1.0
        with self.assertRaises(ValueError):
            footprint.projected_areas(tri, 0.0, 2.0)

    def test_roll_registration_and_end_coverage(self):
        import json

        folder = ROOT / "docs/reports/carrier-span-20261230"

        def get(name):
            return json.loads((folder / (name + ".json")).read_bytes())

        with patch.object(sys, "path", [str(T), *sys.path]), patch.dict(sys.modules):
            import roll
        s = get("flat")
        self.assertFalse(s["manufacturing_authorized"])
        local = s["local"]
        self.assertEqual(local["reread"]["self_intersection_pairs_capped_64"], 0)
        self.assertEqual(local["patch"]["target_sha256"], fit.NEW_SHA)
        self.assertEqual(
            s["fine"]["build"]["stl_sha256"], local["patch"]["source_sha256"]
        )
        self.assertEqual(s["fine"]["build"]["end_blend_mm"], 5)
        self.assertEqual(local["remesh"]["after"]["quality_below_0_1"], 0)
        self.assertEqual(
            local["remesh"]["after"]["triangles"], local["reread"]["triangles"]
        )
        self.assertLess(local["patch"]["continuous_hausdorff_upper_bound_mm"], 0.001565)
        faces = get("faces")
        for key, hsh in (("original", fit.OLD_SHA), ("corrected", fit.NEW_SHA)):
            d = faces[key]
            self.assertEqual(d["stl_sha256"], hsh)
            self.assertEqual(len(d["faces"]), 4)
            for r in d["faces"]:
                self.assertEqual(
                    r["sample_outward_mm"], r["maximum_absolute_offset_bound_mm"]
                )
                self.assertEqual(r["coplanar_cover"], key == "corrected")
                self.assertEqual(r["sample_outward_mm"] == 0, key == "corrected")
        f = get("footprint")
        self.assertAlmostEqual(f["new_mm2"], f["slab_downward_xy_mm2"])
        self.assertAlmostEqual(f["previous_only_mm2"], f["slab_upward_xy_mm2"])
        self.assertEqual(f["stl_sha256"], fit.NEW_SHA)
        self.assertAlmostEqual(
            f["new_mm2"], local["inverted"]["largest_added_footprints"][0]["area_mm2"]
        )
        for deg in (180, 179, 177, 174, 170):
            d = local["inverted"] if deg == 180 else get("r" + str(deg))
            self.assertEqual(d["stl_sha256"], fit.NEW_SHA)
            self.assertEqual(d["new_island_count"], int(deg < 177))
            self.assertEqual(d["base_components"], 1)
            self.assertTrue(d["all_layers_closed_unbranched_valid"])
            self.assertFalse(d["manufacturing_authorized"])
            self.assertTrue((np.diff(d["bounds_mm"], axis=0) < [650, 650, 780]).all())
            np.testing.assert_allclose(
                d["part_to_build"], roll.rotation(deg), atol=1e-14
            )
            self.assertLess(
                abs(d["volume_mm3"] - local["reread"]["signed_volume_mm3"]),
                d["quadrature_bound_mm3"],
            )

    def test_same_patches_and_nested_work(self):
        import json

        folder = ROOT / "docs/reports/carrier-span-20261230"

        def get(name):
            return json.loads((folder / (name + ".json")).read_bytes())

        n, d = get("fitted-nested"), get("fitted-direct")
        plain = get("flat-regular")
        self.assertEqual(d["fit"]["occupancy_sha256"], plain["occupancy_sha256"])
        self.assertEqual(d["cells"], plain["cells"])
        self.assertEqual(d["fit"]["ties_included"], 0)
        self.assertEqual(n["fit"]["cells"] * 8, n["cells"])
        self.assertLess(n["max_restriction_error_N"], 1e-9)
        for row in (n, d):
            self.assertFalse(row["manufacturing_authorized"])
            self.assertEqual(row["fit"]["retained_stl_sha256"], fit.NEW_SHA)
            self.assertEqual(row["fit"]["study_sha256"], plain["study_sha256"])
            self.assertEqual(
                row["fit"]["fixture_area_mm2"], plain["patch_area_mm2_pads_then_ends"]
            )
            self.assertGreaterEqual(row["fit"]["min_symmetric_eigenvalue"], fit.FLOOR)
            for sample in ("nodes", "face_centres"):
                self.assertLess(
                    row["fit"]["after_" + sample]["rms_mm"],
                    row["fit"]["before_" + sample]["rms_mm"],
                )
            for name in ("gravity", "combined"):
                case = row["cases"][name]
                self.assertLess(max(case["relative_error"].values()), 1e-7)
                ref = plain["cases"][name]
                np.testing.assert_allclose(
                    case["reaction_N"], ref["reaction_N"], rtol=0, atol=1e-4
                )
                np.testing.assert_allclose(
                    case["reaction_moment_about_O_Nmm"],
                    ref["reaction_moment_about_O_Nmm"],
                    rtol=0,
                    atol=0.01,
                )
                if row is n:
                    work = case["work_Nmm"]
                    fraction = case["relative_increment_energy_norm_pct"] / 100
                    self.assertAlmostEqual(
                        fraction**2, 1 - n["coarse_work_Nmm"][name] / work, places=7
                    )
                    self.assertGreater(fraction, 0.01)
                    self.assertLess(abs(d["cases"][name]["work_Nmm"] / work - 1), 0.005)

    def test_correction_and_volume_partitions(self):
        import json

        folder = ROOT / "docs/reports/carrier-span-20261230"
        n = json.loads((folder / "fitted-nested.json").read_bytes())
        loc = json.loads((folder / "localisation.json").read_bytes())
        self.assertEqual(loc["coordinates_sha256"], n["coordinates_sha256"])
        self.assertEqual(loc["elements_sha256"], n["elements_sha256"])
        self.assertEqual(sum(loc["zone_cells"].values()), n["cells"])
        for name in ("gravity", "combined"):
            r = loc["cases"][name]
            ref = n["cases"][name]
            self.assertAlmostEqual(r["fine_Nmm"] / ref["work_Nmm"], 1.0, places=7)
            self.assertEqual(len(loc["bin_edges_mm"]), 1 + len(r["bin_correction_Nmm"]))
            self.assertAlmostEqual(
                sum(r["zone_correction_Nmm"].values()), r["correction_Nmm"]
            )
            self.assertAlmostEqual(sum(r["bin_correction_Nmm"]), r["correction_Nmm"])
            self.assertAlmostEqual(
                (ref["work_Nmm"] - ref["previous_work_Nmm"]) / ref["work_Nmm"],
                r["correction_Nmm"] / r["fine_Nmm"],
                places=7,
            )
            self.assertAlmostEqual(
                100 * np.sqrt(r["correction_27point_Nmm"] / r["fine_27point_Nmm"]),
                r["reintegrated_relative_increment_pct"],
            )
            self.assertEqual(
                list(r["cells_for_correction_pct"].values()),
                sorted(r["cells_for_correction_pct"].values()),
            )

    def test_frozen_cut_and_shared_midpoints(self):
        with patch.object(sys, "path", [str(T), *sys.path]), patch.dict(sys.modules):
            import clamp
        x, c, _, _ = h8.connectivity(np.ones((2, 1, 1), bool), 0, 1.0)
        held = x[:, 0] == 0
        pts, fine, supports, locked = clamp.refine(c, x, held)
        self.assertEqual(len(pts), 45)
        self.assertEqual(len(fine), 16)
        self.assertEqual(int(locked.sum()), 9)
        self.assertEqual(len(np.unique(pts, axis=0)), 45)
        self.assertEqual(len(np.intersect1d(fine[:8], fine[8:])), 9)
        np.testing.assert_array_equal(locked, pts[:, 0] == 0)
        m = np.concatenate([x[ids].mean(1) for ids in supports])
        np.testing.assert_array_equal(pts, m)
        _, vol = fit.stiffness(pts, fine)
        self.assertAlmostEqual(vol, 2.0)

    def test_clamp_relaxation(self):
        import json

        folder = ROOT / "docs/reports/carrier-span-20261230"
        n = json.loads((folder / "fitted-nested.json").read_bytes())
        q = json.loads((folder / "clamp.json").read_bytes())
        self.assertFalse(q["manufacturing_authorized"])
        for key in ("coordinates_sha256", "elements_sha256"):
            self.assertEqual(q[key], n[key])
        self.assertEqual([v["radius_mm"] for v in q["trials"]], [2, 3, 5])
        for t in q["trials"]:
            self.assertEqual(t["children"], 8 * t["parents"])
            self.assertLess(t["parents"], n["cells"])
            for k in ("gravity", "combined"):
                row = t["cases"][k]
                self.assertLess(row["free_residual"], 1e-7)
                self.assertLess(row["relative_energy_error"], 1e-7)
                self.assertGreater(row["correction_Nmm"], 0)
                self.assertAlmostEqual(
                    row["inherited_Nmm"] - row["relaxed_Nmm"], row["correction_Nmm"]
                )
                self.assertTrue(0 < row["previous_squared_increment_share_pct"] < 100)
