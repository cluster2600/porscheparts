"""Contract tests for the 935 head CAD twin (twins/935-cylinder-head-cad-twin).

They run on synthetic geometry and the committed scalar parameters only; the
private scan never reaches CI.
"""

import hashlib
import importlib.util
import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TWIN = ROOT / "twins" / "935-cylinder-head-cad-twin"
SOURCE = TWIN / "source"
SCAN_SHA256 = "4623d5d3b73fe3d03ca988a47543a8dd1be7834d3040e6f7efd1e1e95c766486"


def has(*mods):
    return all(importlib.util.find_spec(m) is not None for m in mods)


class RegisterTests(unittest.TestCase):
    def test_hypotheses_register_is_complete(self):
        reg = json.loads((TWIN / "hypotheses.json").read_text())
        ids = [i["id"] for i in reg["items"]]
        self.assertEqual(len(ids), len(set(ids)))
        for item in reg["items"]:
            for key in ("region", "status", "how", "colour", "retire_with"):
                self.assertTrue(item.get(key), f"{item['id']} lacks {key}")
            self.assertIn(item["colour"], reg["display_colours"])
            self.assertNotIn("measured", item["status"])

    def test_frame_is_bound_to_the_scan_and_orthonormal(self):
        frame = json.loads((TWIN / "params" / "frame.json").read_text())
        self.assertEqual(frame["scan_sha256"], SCAN_SHA256)
        r = frame["rotation_scan_to_twin_rows"]
        for i in range(3):
            for j in range(3):
                dot = sum(r[i][k] * r[j][k] for k in range(3))
                self.assertAlmostEqual(dot, 1.0 if i == j else 0.0, places=6)
        det = (r[0][0] * (r[1][1] * r[2][2] - r[1][2] * r[2][1])
               - r[0][1] * (r[1][0] * r[2][2] - r[1][2] * r[2][0])
               + r[0][2] * (r[1][0] * r[2][1] - r[1][1] * r[2][0]))
        self.assertAlmostEqual(det, 1.0, places=6)
        self.assertEqual(frame["levels_twin"]["deck_z"], 0.0)

    def test_scorecards_report_both_directions_and_pass_the_oracle(self):
        cards = sorted((TWIN / "params").glob("scorecard-*.json"))
        self.assertTrue(cards, "no scorecard committed")
        for card in cards:
            s = json.loads(card.read_text())
            self.assertEqual(s["scan_sha256"], SCAN_SHA256)
            self.assertIn("scan_to_twin", s)
            self.assertIn("twin_to_scan", s)
            self.assertTrue(s["oracle_check"]["passed"], card.name)
            self.assertIn("unobserved", s["limits"])

    def test_no_geometry_bearing_files_are_tracked(self):
        banned = {".obj", ".stl", ".ply", ".step", ".stp", ".3mf", ".usdc", ".usda", ".npz", ".npy", ".frd"}
        for p in TWIN.rglob("*"):
            self.assertNotIn(p.suffix.lower(), banned, f"geometry file in Git: {p}")


@unittest.skipUnless(has("numpy"), "numpy absent")
class FitTests(unittest.TestCase):
    def setUp(self):
        sys.path.insert(0, str(SOURCE))
        import twin_common

        self.tc = twin_common
        import numpy as np

        self.np = np

    def test_circle_fit_recovers_a_noisy_circle(self):
        np = self.np
        rng = np.random.default_rng(1)
        t = rng.uniform(0, 2 * np.pi, 2000)
        xy = np.column_stack((3 + 56.94 * np.cos(t), -2 + 56.94 * np.sin(t))) + rng.normal(0, 0.03, (2000, 2))
        c, r, res = self.tc.fit_circle_2d(xy)
        self.assertAlmostEqual(r, 56.94, delta=0.005)
        self.assertAlmostEqual(c[0], 3, delta=0.005)
        self.assertLess(np.sqrt(np.mean(res ** 2)), 0.04)

    def test_plane_fit_recovers_normal(self):
        np = self.np
        rng = np.random.default_rng(2)
        p = rng.uniform(-50, 50, (5000, 3))
        n = np.array([0.1, -0.8, -0.6])
        n /= np.linalg.norm(n)
        p -= np.outer(p @ n - 7.0, n)
        nrm, pt, res = self.tc.fit_plane(p, np.ones(len(p)))
        self.assertGreater(abs(nrm @ n), 1 - 1e-9)
        self.assertLess(np.abs(res).max(), 1e-9)


@unittest.skipUnless(has("numpy", "shapely"), "numpy/shapely absent")
class BandTests(unittest.TestCase):
    @unittest.skipUnless(has("skimage"), "scikit-image absent")
    def test_slice_region_keeps_holes_and_area(self):
        import numpy as np

        sys.path.insert(0, str(SOURCE))
        import build_brep

        h = 0.25
        x = np.arange(-30, 30, h)
        X, Y = np.meshgrid(x, x, indexing="ij")
        r = np.hypot(X, Y)
        w = ((r < 20) & (r > 8)).astype(np.float32)
        grid = {"pitch_mm": h, "x0": float(x[0]), "y0": float(x[0])}
        region = build_brep.slice_region(w, grid)
        expected = np.pi * (20 ** 2 - 8 ** 2)
        self.assertAlmostEqual(region.area / expected, 1.0, delta=0.01)
        self.assertEqual(len(region.interiors), 1)

    def test_band_merge_tolerance(self):
        sys.path.insert(0, str(SOURCE))
        import build_brep
        from shapely.geometry import Point

        a = Point(0, 0).buffer(20, 256)
        self.assertTrue(build_brep.same_band(a, Point(0, 0).buffer(20.05, 256), 0.2))
        self.assertFalse(build_brep.same_band(a, Point(0, 0).buffer(20.5, 256), 0.2))


@unittest.skipUnless(has("numpy", "shapely", "skimage"), "scikit-image absent")
class NestingTests(unittest.TestCase):
    def test_slice_region_keeps_an_island_inside_a_hole(self):
        # Until 2026-11-10 the even rings were united and the odd ones subtracted
        # in one step, which removed every island standing inside a hole.
        import numpy as np

        sys.path.insert(0, str(SOURCE))
        import build_brep

        w = np.zeros((120, 120), dtype=np.float32)
        w[10:110, 10:110] = 1.0     # body, 100 x 100 cells
        w[30:90, 30:90] = 0.0       # pocket, 60 x 60
        w[50:70, 50:70] = 1.0       # boss standing in the pocket, 20 x 20
        w[57:63, 57:63] = 0.0       # bore in the boss, 6 x 6
        region = build_brep.slice_region(w, {"pitch_mm": 1.0, "x0": 0.0, "y0": 0.0})
        self.assertAlmostEqual(region.area, 100 * 100 - 60 * 60 + 20 * 20 - 6 * 6, delta=12.0)
        from shapely.geometry import Point

        self.assertTrue(region.contains(Point(52.0, 52.0)))     # boss wall
        self.assertFalse(region.contains(Point(59.5, 59.5)))    # bore
        self.assertFalse(region.contains(Point(40.0, 40.0)))    # pocket


@unittest.skipUnless(has("numpy", "shapely", "manifold3d", "trimesh"), "numpy/shapely/manifold3d/trimesh absent")
class LoftTests(unittest.TestCase):
    @staticmethod
    def square(lo, hi, hole=None):
        from shapely.geometry import Polygon, box
        from shapely.geometry.polygon import orient

        holes = [] if hole is None else [box(hole[0], hole[0], hole[1], hole[1]).exterior.coords]
        return orient(Polygon(box(lo, lo, hi, hi).exterior.coords, holes), 1.0)

    def test_bands_put_a_prism_on_each_side_of_a_face(self):
        sys.path.insert(0, str(SOURCE))
        import loft_stack

        bands = loft_stack.plan_bands([0.0, 2.0, 2.3], 0.5)
        self.assertEqual(bands[0], (0.0, 0.25, 0.25, 0.25))                 # prism above the face at 0
        self.assertEqual(bands[-2], (1.75, 2.0, 1.75, 1.75))                # prism below the face at 2
        self.assertEqual([round(b[1] - b[0], 6) for b in bands[1:-2]], [0.5, 0.5, 0.5])
        self.assertTrue(all(b[2] == b[0] and b[3] == b[1] for b in bands[1:-2]))   # ruled between
        self.assertEqual(bands[-1], (2.0, 2.3, 2.15, 2.15))                 # gap too thin: one prism
        self.assertAlmostEqual(sum(b[1] - b[0] for b in bands), 2.3)

    def test_ruled_frustum_has_the_exact_volume_and_an_unpaired_hole_stays_a_prism(self):
        import numpy as np
        import trimesh

        sys.path.insert(0, str(SOURCE))
        import loft_stack

        bottom, top = self.square(0, 10, (4, 6)), self.square(1, 9, (4.5, 5.5))
        partner = loft_stack.pair_rings([bottom], [top], 2.0)
        self.assertEqual(sorted(partner), [(0, 0)])     # the hole's overlap is 0.25: not paired
        plans = loft_stack.ruling_plans(bottom, 0, partner)
        self.assertEqual([(len(p[2]), p[3]) for p in plans], [(0, 1), (1, 1), (0, 0)])
        v, f = loft_stack.polygon_solid(plans[0], 0.0, 2.0)
        self.assertTrue(loft_stack.is_manifold(v, f))
        # The second plan cuts the hole out of the ruled solid: same body.
        v2, f2 = loft_stack.polygon_solid(plans[1], 0.0, 2.0)
        self.assertAlmostEqual(trimesh.Trimesh(v2, f2, process=False).volume, 2.0 / 3.0 * (100 + 64 + 80) - 8.0, places=9)
        mesh = trimesh.Trimesh(v, f, process=False)
        self.assertTrue(mesh.is_watertight and mesh.is_winding_consistent)
        # Square frustum 100 -> 64 over 2 mm, minus a 2 x 2 prism.
        self.assertAlmostEqual(mesh.volume, 2.0 / 3.0 * (100 + 64 + 80) - 8.0, places=9)
        self.assertGreater(np.cross(v[f][:, 1] - v[f][:, 0], v[f][:, 2] - v[f][:, 0])[:, 2].max(), 0)

    def test_stitch_uses_only_the_rings_own_vertices(self):
        import numpy as np
        from shapely import segmentize
        from shapely.geometry import Point

        sys.path.insert(0, str(SOURCE))
        import loft_stack

        a = loft_stack.open_ring(segmentize(Point(0, 0).buffer(10.0, 16), 0.7).exterior)[::-1]
        b = loft_stack.open_ring(Point(0.4, -0.2).buffer(8.0, 5).exterior)[::-1]
        rolled, tris = loft_stack.stitch(a, b)
        self.assertEqual(len(tris), len(a) + len(b))
        self.assertEqual(sorted(map(tuple, rolled.tolist())), sorted(map(tuple, b.tolist())))
        # Every edge of either ring is used by exactly one wall triangle.
        for ring, n in ((0, len(a)), (1, len(b))):
            own = tris[(tris[:, :, 0] == ring).sum(axis=1) == 2]
            self.assertEqual(len(own), n)

    def test_union_of_stacked_bands_is_one_closed_body(self):
        import tempfile

        import numpy as np

        sys.path.insert(0, str(SOURCE))
        import loft_stack

        lower, upper = self.square(0, 10), self.square(2, 6)
        with tempfile.TemporaryDirectory() as tmp:
            files = []
            for k, (poly, z0, z1) in enumerate(((lower, 0.0, 1.0), (upper, 1.0, 3.0))):
                rings = [loft_stack.open_ring(poly.exterior)]
                v, f = loft_stack.polygon_mesh(rings, rings, z0, z1)
                files.append(Path(tmp) / f"band-{k}.npz")
                np.savez(files[-1], v=v, f=f, tri_part=np.zeros(len(f), dtype=np.int64))
            whole, parts = loft_stack.unite(files)
        self.assertEqual(parts, 2)
        self.assertEqual(len(whole.decompose()), 1)
        self.assertAlmostEqual(whole.volume(), 100.0 + 32.0, places=9)
        self.assertAlmostEqual(whole.surface_area(), 2 * 100 + 40 + 4 * 4 * 2, places=9)   # shared face gone


@unittest.skipUnless(has("numpy", "trimesh"), "numpy/trimesh absent")
class LoftOccupancyTests(unittest.TestCase):
    def test_plane_cut_fill_reproduces_a_sphere_and_a_tube(self):
        import numpy as np
        import trimesh

        sys.path.insert(0, str(SOURCE))
        import loft_occupancy

        h, n = 0.25, 96
        x0 = y0 = z0 = -12.0
        sphere = trimesh.creation.icosphere(subdivisions=4, radius=10.0)
        outer = trimesh.creation.cylinder(radius=10.0, height=8.0, sections=96)
        inner = trimesh.creation.cylinder(radius=6.0, height=8.0, sections=96)
        inner.invert()                                    # inward wall of a tube; open ends do not matter here
        for mesh, radius_in in ((sphere, None), (trimesh.util.concatenate([outer, inner]), 6.0)):
            tri = np.asarray(mesh.triangles, dtype=np.float64)
            filled = 0
            for k in range(n):
                z = z0 + k * h + loft_occupancy.SLICE_SHIFT_MM
                mask = loft_occupancy.fill(loft_occupancy.plane_segments(tri, z), (n, n), x0, y0, h)
                filled += int(mask.sum())
                if radius_in is not None and abs(z) < 3.9:
                    self.assertFalse(mask[n // 2, n // 2])          # the bore stays empty (even-odd)
                    self.assertTrue(mask[n // 2 + 32, n // 2])      # the wall at r = 8 mm is solid
            exact = 4.0 / 3.0 * np.pi * 1000.0 if radius_in is None else np.pi * (100.0 - 36.0) * 8.0
            self.assertAlmostEqual(filled * h ** 3 / exact, 1.0, delta=0.01)


class PortAuditTests(unittest.TestCase):
    FIT = {"method": {"station_step_mm": 3.0},
           "ports": [{"name": "p", "stations": 11, "closed_stations": 11, "loft_length_mm": 30.0,
                      "wall_points_observed_share": 0.97}]}

    def test_a_port_needs_closed_sections_observed_walls_and_a_valve(self):
        sys.path.insert(0, str(SOURCE))
        import audit_port_domain

        built = {"items": [{"id": "H05-valve-seats-guides", "status": "modelled_from_specification"}]}
        self.assertEqual(audit_port_domain.audit(self.FIT, built)["verdict"], "admissible")
        for status in ("not_modelled_in_v0", "unknown", None):
            with self.subTest(status=status):
                missing = {"items": [{"id": "H05-valve-seats-guides", "status": status}]}
                self.assertEqual(audit_port_domain.audit(self.FIT, missing)["verdict"], "not_admissible")
        import copy

        for key, value in (("closed_stations", 8), ("loft_length_mm", 27.0), ("loft_station_range", [0, 10]),
                           ("wall_points_observed_share", 0.90), ("wall_points_observed_share", 1.01),
                           ("wall_points_observed_share", True)):
            fit = copy.deepcopy(self.FIT)
            fit["ports"][0][key] = value
            res = audit_port_domain.audit(fit, built)
            self.assertEqual(res["verdict"], "not_admissible")
            self.assertEqual(sum(res["ports"][0]["gates"].values()), 2)

    def test_only_flange_ports_count_as_ducts(self):
        sys.path.insert(0, str(SOURCE))
        import audit_port_domain

        built = {"items": [{"id": "H05-valve-seats-guides", "status": "modelled_from_specification"}]}
        cavity = dict(self.FIT["ports"][0], name="cavity_3", cavity={"port": False}, flange_y_mm=None)
        with self.assertRaisesRegex(ValueError, "no fitted port"):
            audit_port_domain.audit(dict(self.FIT, ports=[cavity]), built)
        mixed = dict(self.FIT, ports=[*self.FIT["ports"], dict(cavity, wall_points_observed_share=0.0)])
        self.assertEqual(audit_port_domain.audit(mixed, built), audit_port_domain.audit(self.FIT, built))

    @unittest.skipUnless(has("numpy"), "numpy required for wall masks")
    def test_gate_two_uses_unrounded_wall_coverage(self):
        import numpy as np

        sys.path.insert(0, str(SOURCE))
        import audit_port_domain

        built = {"items": [{"id": "H05-valve-seats-guides", "status": "modelled_from_specification"}]}
        # At 48 rays per station, 1413/1488 falls short despite rounding to 0.950.
        for n, observed, verdict in ((31, 1413, "not_admissible"), (31, 1414, "admissible"),
                                     (30, 1368, "admissible")):
            with self.subTest(stations=n, observed=observed):
                mask = np.arange(n * 48).reshape(n, 48) < observed
                share = audit_port_domain.wall_share(mask)
                self.assertEqual(share, observed / (n * 48))
                port = dict(self.FIT["ports"][0], stations=n, closed_stations=n, loft_length_mm=3.0 * (n - 1),
                            loft_station_range=[0, n], wall_points_observed_share=share)
                self.assertEqual(audit_port_domain.audit(dict(self.FIT, ports=[port]), built)["verdict"], verdict)

    def test_the_committed_audit_matches_the_register(self):
        sys.path.insert(0, str(SOURCE))
        import audit_port_domain

        fit = json.loads((TWIN / "params" / "port-fit.json").read_text())
        reg = json.loads((TWIN / "hypotheses.json").read_text())
        self.assertEqual(audit_port_domain.audit(fit, reg),
                         json.loads((TWIN / "params" / "port-cfd-audit.json").read_text()))


class DownstreamContractTests(unittest.TestCase):
    """The committed summaries of the v2 body and of what was run on it."""

    def load(self, name):
        return json.loads((TWIN / "params" / name).read_text())

    def test_every_loft_body_is_one_closed_solid(self):
        p95 = []
        for label in ("s100", "s050", "s025"):
            s = self.load(f"v2-loft-{label}-summary.json")
            self.assertEqual(s["union"]["status"], "Error.NoError")
            self.assertEqual(s["bands_failed"], [])
            self.assertTrue(s["body"]["trimesh_watertight"] and s["body"]["trimesh_winding_consistent"])
            self.assertAlmostEqual(s["body"]["volume_mm3"] / s["body"]["trimesh_volume_mm3"], 1.0, places=9)
            p95.append(self.load(f"scorecard-v2-loft-{label}.json")["scan_to_twin"]["p95"])
        self.assertEqual(p95, sorted(p95, reverse=True))      # finer sections never score worse

    def test_the_rasterised_body_keeps_its_volume(self):
        occ = self.load("v2-loft-s025-occupancy.json")
        self.assertLess(abs(occ["relative_difference"]), 2e-3)

    def test_thermal_on_the_cad_body_closes_its_energy_balance(self):
        t = self.load("thermal-screen-cad.json")
        self.assertEqual(t["level"]["solver"]["returncode"], 0)
        self.assertEqual(t["level"]["mesh"]["quality"]["nonpositive"], 0)
        self.assertLess(abs(t["level"]["energy_balance"]["relative_imbalance"]), 0.01)
        self.assertIn("not an engine temperature prediction", t["claims"])
        self.assertIn("mean_nodal_difference_C", t["against_reference"])

    def test_am_screen_passed_its_witnesses_and_claims_nothing(self):
        sup = self.load("am-supports.json")
        self.assertTrue(sup["witness"]["all_within_tolerance"])
        self.assertIn("no orientation choice", sup["scope"])
        cool = self.load("am-cooldown.json")
        self.assertIn("declared-hypothesis", cool["scope"])
        for name in ("hex_4mm", "hex_2mm", "witness_block"):
            self.assertIn(name, cool["levels"])

    def test_simready_summaries_state_what_a_pass_means(self):
        for name in ("simready-deck-plate.json", "simready-ports.json", "simready-validate-t4-stage.json",
                     "simready-validate-cad-stage.json"):
            s = self.load(name)
            self.assertIn("not SimReady-certified", s["claims"])
            self.assertIn(s["status"], ("passed", "validator_findings"))
        # The display surface rebuilt after the stud repair carries one non-manifold vertex.
        t4 = self.load("simready-validate-t4-stage.json")["stage_input"]["validation"]
        self.assertEqual((t4["issues_by_severity"]["FAILURE"], t4["issues_by_severity"]["ERROR"]), (0, 0))
        self.assertEqual([r["rule"] for r in t4["rules_with_issues"]], ["ManifoldChecker"])
        cad = self.load("simready-validate-cad-stage.json")["stage_input"]["validation"]["issues_by_severity"]
        self.assertEqual((cad["FAILURE"], cad["ERROR"]), (0, 0))


@unittest.skipUnless(has("numpy", "shapely", "skimage", "build123d"), "build123d stack absent")
class BandSolidTests(unittest.TestCase):
    def test_band_solid_sits_on_its_interval_whatever_the_contour_orientation(self):
        # Until 2026-11-10 extrude() followed the face normal, so a band built
        # from a clockwise contour sat one thickness below its interval.
        sys.path.insert(0, str(SOURCE))
        import build_brep
        from shapely.geometry import Polygon

        square = [(0, 0), (10, 0), (10, 10), (0, 10)]
        for ring in (square, square[::-1]):
            (solid,) = build_brep.band_solid(Polygon(ring), 41.8, 44.12)
            box = solid.bounding_box()
            self.assertAlmostEqual(box.min.Z, 41.8, places=6)
            self.assertAlmostEqual(box.max.Z, 44.12, places=6)
            self.assertAlmostEqual(solid.volume, 100 * 2.32, places=6)


@unittest.skipUnless(has("numpy"), "numpy absent")
class BoundaryTests(unittest.TestCase):
    CORNERS = [(-60.0, -120.0), (-60.0, 120.0), (60.0, -120.0), (60.0, 120.0)]

    @staticmethod
    def face(z, side, tilt_slope=0.0, rms_level=0.6, rms_plane=0.3):
        import math

        return {"side": side, "z_level_mm": z, "rms_level_mm": rms_level, "rms_plane_mm": rms_plane,
                "plane_z_at_axis_mm": z, "plane_slope_xy": [tilt_slope, 0.0],
                "plane_tilt_deg": math.degrees(math.atan(tilt_slope)),
                "plane_z_span_mm": [z - 60 * tilt_slope, z + 60 * tilt_slope]}

    def test_tilt_needs_a_better_plane_fit_and_a_real_angle(self):
        sys.path.insert(0, str(SOURCE))
        import fin_stack

        faces = [self.face(20.0, "top", 0.009), self.face(30.0, "top", 0.009, rms_plane=0.55),
                 self.face(40.0, "bottom", 0.001)]
        bounds, notes = fin_stack.make_boundaries([], faces, 0.0, 60.0, True, self.CORNERS)
        self.assertEqual([b["plane"] is not None for b in bounds], [False, True, False, False, False])
        self.assertEqual(notes["tilted"], 1)
        flat, _ = fin_stack.make_boundaries([], faces, 0.0, 60.0, False, self.CORNERS)
        self.assertTrue(all(b["plane"] is None for b in flat))

    def test_fine_levels_inside_a_fin_face_are_dropped_and_crossings_demoted(self):
        sys.path.insert(0, str(SOURCE))
        import fin_stack

        faces = [self.face(20.0, "top", 0.009)]
        bounds, notes = fin_stack.make_boundaries([19.8, 20.5, 25.0], faces, 0.0, 60.0, True, self.CORNERS)
        self.assertEqual(notes["fine_levels_dropped"], 2)
        self.assertEqual([round(b["z"], 1) for b in bounds], [0.0, 20.0, 25.0, 60.0])
        # A level 0.45 mm above a plane that rises 0.54 mm over the footprint crosses it.
        bounds, notes = fin_stack.make_boundaries([20.45], [self.face(20.0, "top", 0.009)], 0.0, 60.0, True,
                                                  self.CORNERS)
        self.assertEqual(notes["demoted"], [])  # dropped as inside the face's own span instead
        faces = [self.face(20.0, "top", 0.009), self.face(20.4, "bottom", 0.0)]
        bounds, notes = fin_stack.make_boundaries([], faces, 0.0, 60.0, True, self.CORNERS)
        self.assertEqual(notes["demoted"], [20.0])
        self.assertEqual(notes["tilted"], 0)


@unittest.skipUnless(has("numpy", "shapely"), "numpy/shapely absent")
class ShellTests(unittest.TestCase):
    def test_only_the_uncovered_part_of_a_cap_is_kept(self):
        import numpy as np

        sys.path.insert(0, str(SOURCE))
        import fin_stack
        from shapely.geometry import box

        boundary = {"z": 5.0, "plane": None}
        lower_band_top, upper_band_bottom = box(0, 0, 10, 10), box(4, 0, 10, 10)
        tris, shown = fin_stack.exposed_cap(lower_band_top, upper_band_bottom, boundary)
        self.assertAlmostEqual(shown, 40.0, places=2)   # the 4 x 10 ledge the upper band leaves bare
        self.assertTrue(np.allclose(tris[:, :, 2], 5.0))
        self.assertLessEqual(tris[:, :, 0].max(), 4.001)
        _, hidden_side = fin_stack.exposed_cap(upper_band_bottom, lower_band_top, boundary)
        self.assertAlmostEqual(hidden_side, 0.0, places=6)
        tilted = {"z": 5.0, "plane": (5.0, 0.01, 0.0)}
        tris, _ = fin_stack.exposed_cap(lower_band_top, None, tilted)
        self.assertTrue(np.allclose(tris[:, :, 2], 5.0 + 0.01 * tris[:, :, 0]))

    def test_cap_flags_follow_the_boundary_surface(self):
        import numpy as np

        sys.path.insert(0, str(SOURCE))
        import fin_stack

        v = np.array([[0, 0, 5.0], [10, 0, 5.1], [0, 10, 5.0], [0, 0, 3.0]])
        f = np.array([[0, 1, 2], [0, 1, 3]])
        self.assertEqual(fin_stack.cap_flags(v, f, {"z": 5.0, "plane": (5.0, 0.01, 0.0)}).tolist(), [True, False])
        self.assertEqual(fin_stack.cap_flags(v, f, {"z": 5.0, "plane": None}).tolist(), [False, False])

    def test_thick_band_is_split_at_an_occupancy_step(self):
        import numpy as np

        sys.path.insert(0, str(SOURCE))
        import fin_stack

        grid = {"pitch_mm": 0.25, "x0": 0.0, "y0": 0.0, "z0": 0.0, "shape": [40, 40, 80]}
        wn = np.zeros((40, 40, 80), dtype=np.float32)
        wn[:, :, :] = 1.0                 # a 10 x 10 mm column ...
        wn[20:, :, 40:] = 0.0             # ... that loses half its section above z = 10 mm
        self.assertEqual(fin_stack.split_levels(wn, grid, 0.0, 19.75), [9.875])
        self.assertEqual(fin_stack.split_levels(wn, grid, 0.0, 8.0), [])


@unittest.skipUnless(has("numpy"), "numpy absent")
class FeatureFitTests(unittest.TestCase):
    """fit_features.py and check_features.py on synthetic geometry and on the committed records."""

    def setUp(self):
        sys.path.insert(0, str(SOURCE))
        import check_features
        import fit_features
        import numpy as np

        self.ff, self.cf, self.np = fit_features, check_features, np

    def cone_points(self, radius, half_angle_deg, offset=(0.0, 0.0), n=4000, seed=3):
        np = self.np
        rng = np.random.default_rng(seed)
        t = rng.uniform(-2.0, 2.0, n)
        theta = rng.uniform(0, 2 * np.pi, n)
        rho = radius + np.tan(np.radians(half_angle_deg)) * t
        return np.column_stack((offset[0] + rho * np.cos(theta), offset[1] + rho * np.sin(theta), t))

    def test_about_axis_recovers_angle_diameter_and_eccentricity(self):
        points = self.cone_points(24.5, 45.0, offset=(0.3, -0.4))
        got = self.ff.about_axis(points, [0, 0, 0], [0, 0, 1])
        self.assertAlmostEqual(got["half_angle_deg"], 45.0, delta=0.05)
        # The diameter is the one at the mean station of the points, on a 45 degree cone.
        self.assertAlmostEqual(got["diameter_mm"], 49.0 + 2.0 * got["station_mm"], delta=0.02)
        self.assertAlmostEqual(got["eccentricity_mm"], 0.5, delta=0.01)
        # Read the other way along the axis, the same surface closes instead of opening.
        self.assertAlmostEqual(self.ff.about_axis(points, [0, 0, 0], [0, 0, -1])["half_angle_deg"], -45.0, delta=0.05)

    def test_window_selects_a_tube_by_position_only(self):
        np = self.np
        points = np.array([[4.0, 0, 1.0], [4.0, 0, 9.0], [7.0, 0, 1.0], [0, 4.0, -1.0], [0.5, 0, 1.0]])
        roi = {"seed_point": [0, 0, 0], "seed_axis": [0, 0, 2.0], "t_mm": [0, 5], "rho_mm": [3, 5]}
        self.assertEqual(self.ff.window(points, roi).tolist(), [0])

    def test_split_is_deterministic_disjoint_and_about_half(self):
        np = self.np
        index = np.arange(100000, 140000)
        fitted, held = self.ff.split_halves(index)
        again, _ = self.ff.split_halves(index[::-1])
        self.assertEqual(set(fitted.tolist()), set(again.tolist()))
        self.assertFalse(set(fitted.tolist()) & set(held.tolist()))
        self.assertEqual(len(fitted) + len(held), len(index))
        self.assertAlmostEqual(len(fitted) / len(index), 0.5, delta=0.02)

    def test_choose_keeps_the_stated_kind_and_prefers_a_determined_fit(self):
        axis = {"axis_direction": [0, 0, 1], "side": "concave"}
        bore = {**axis, "type": "cylinder", "determined": True, "points": 300}
        rival = {**axis, "type": "cylinder", "determined": False, "points": 900}
        seat = {**axis, "type": "cone", "half_angle_deg": 45.0, "determined": True, "points": 500}
        boss = {**axis, "type": "cylinder", "side": "convex", "determined": True, "points": 800}
        tilted = {**axis, "axis_direction": [0, 0.5, 0.866], "type": "cylinder", "determined": True, "points": 999}
        face = {"type": "plane", "normal": [0, 0, -1], "determined": True, "points": 50}
        found = [rival, seat, boss, tilted, face, bore]
        roi = {"seed_axis": [0, 0, 1], "side": "concave"}
        self.assertIs(self.ff.choose(found, {**roi, "kind": "bore"}), bore)
        self.assertIs(self.ff.choose(found, {**roi, "kind": "seat"}), seat)
        self.assertIs(self.ff.choose(found, {**roi, "kind": "boss", "side": "convex"}), boss)
        self.assertIs(self.ff.choose(found, {**roi, "kind": "plane", "side": "plane"}), face)
        self.assertIs(self.ff.choose([rival], {**roi, "kind": "bore"}), rival)
        self.assertIsNone(self.ff.choose([face], {**roi, "kind": "bore"}))

    def test_two_centre_datum_points_from_the_first_centre_to_the_second(self):
        by_id = {"a": {"fit": {"axis_point": [0, 0, 0]}}, "b": {"fit": {"axis_point": [0, 30.0, 40.0]}}, "c": {"fit": None}}
        got = self.ff.group_datums({"g": {"line_through": ["a", "b"]}, "h": {"line_through": ["a", "c"]}}, by_id)
        self.assertEqual(list(got), ["g"])
        self.assertEqual(got["g"]["span_mm"], 50.0)
        self.np.testing.assert_allclose(got["g"]["axis_direction"], [0, 0.6, 0.8], atol=1e-6)

    def test_primitive_mesh_lies_on_the_primitive(self):
        np = self.np
        fit = {"type": "cone", "axis_point": [1.0, 2.0, 3.0], "axis_direction": [0, 0, 1], "diameter_mm": 20.0,
               "half_angle_deg": 45.0, "station_range_mm": [-1.0, 2.0]}
        v, f = self.cf.primitive_mesh(fit)
        t = v[:, 2] - 3.0
        np.testing.assert_allclose(np.hypot(v[:, 0] - 1.0, v[:, 1] - 2.0), 10.0 + t, atol=1e-9)
        self.assertEqual((float(t.min()), float(t.max())), (-1.0, 2.0))
        self.assertEqual(len(f), 2 * self.cf.SEGMENTS)
        flat, _ = self.cf.primitive_mesh({"type": "plane", "point": [0, 0, 5.0], "normal": [0, 0, 1]})
        np.testing.assert_allclose(flat[:, 2], 5.0)

    def test_verdict_applies_the_fixed_acceptance(self):
        np = self.np
        good = np.concatenate([np.full(95, 0.05), np.full(5, 0.3), np.full(40, 2.0)])
        poor = np.concatenate([np.full(80, 0.05), np.full(20, 0.3)])
        self.assertTrue(self.cf.verdict(good)["confirmed"])
        self.assertEqual(self.cf.verdict(good)["check_vertices"], 100)
        self.assertFalse(self.cf.verdict(poor)["confirmed"])
        self.assertFalse(self.cf.verdict(np.full(50, 0.01))["confirmed"])

    def test_feature_scripts_start_in_isolated_mode(self):
        # run_twin.sh runs every step with -I, which leaves the script directory out of
        # sys.path: a script that imports twin_common must add that directory itself.
        import subprocess

        for name in ("fit_features.py", "check_features.py", "refit_features.py", "export_simready.py", "assemble_records.py"):
            source = (SOURCE / name).read_text()
            if "twin_common" in source:
                self.assertLess(source.index("sys.path.insert(0, str(Path(__file__).resolve().parent))"),
                                source.index("from twin_common import"), name)
        for name in ("fit_features.py", "check_features.py"):
            run = subprocess.run([sys.executable, "-I", str(SOURCE / name), "--help"], capture_output=True, text=True)
            self.assertEqual(run.returncode, 0, f"{name}: {run.stderr[-300:]}")

    def test_committed_fits_and_check_are_bound_and_consistent(self):
        import hashlib

        params = TWIN / "params"
        fits = json.loads((params / "feature-fits.json").read_text())
        check = json.loads((params / "feature-check.json").read_text())
        self.assertEqual(fits["scan_sha256"], SCAN_SHA256)
        self.assertEqual(fits["rois_sha256"], hashlib.sha256((params / "feature-rois.json").read_bytes()).hexdigest())
        self.assertEqual(check["fits_sha256"], hashlib.sha256((params / "feature-fits.json").read_bytes()).hexdigest())
        self.assertEqual(fits["tool"]["noise_mm"],
                         json.loads((params / "frame.json").read_text())["planes"][0]["residual"]["rms_mm"])
        self.assertEqual(check["acceptance"], {"fixed_before_first_run": True, "band_mm": self.cf.BAND_MM,
                                               "tolerance_mm": self.cf.TOLERANCE_MM, "min_share": self.cf.MIN_SHARE,
                                               "min_vertices": self.cf.MIN_VERTICES})
        self.assertEqual([r["id"] for r in fits["regions"]], [r["id"] for r in check["regions"]])
        self.assertEqual(check["confirmed"], sum(r["confirmed"] for r in check["regions"]))
        for region, row in zip(fits["regions"], check["regions"]):
            fit = region["fit"]
            if fit is None:
                self.assertFalse(row["confirmed"])
                continue
            self.assertEqual(row["determined_by_the_fit"], fit["determined"])
            if not fit["determined"] and fit["type"] != "plane":
                # Detected, not measured: no uncertainty may be quoted for it.
                self.assertIsNone(fit["radius_sigma_mm"])
                self.assertIsNone(fit["axis_direction_sigma_deg"])
            if row["confirmed"]:
                self.assertGreaterEqual(row["share_within_tolerance"], self.cf.MIN_SHARE)
        for group, datum in fits["group_datums"].items():
            rule = datum["rule"]
            if "axis_of" in rule:
                self.assertTrue(next(r for r in fits["regions"] if r["id"] == rule["axis_of"])["fit"]["determined"], group)

    def test_body_cloudcompare_agrees_with_the_scorecard(self):
        body = json.loads((TWIN / "params" / "cloudcompare-v2-body.json").read_text())
        for key in ("p50_mm", "p95_mm"):
            self.assertAlmostEqual(body["cloudcompare"][key], body["scorecard_scan_to_twin"][key], delta=0.005)
        for key in ("share_within_0p1_mm", "share_within_0p2_mm", "share_within_0p5_mm"):
            self.assertAlmostEqual(body["cloudcompare"][key], body["scorecard_scan_to_twin"][key], delta=0.005)


@unittest.skipUnless(has("numpy", "scipy"), "numpy or scipy absent")
class FeatureRefitTests(unittest.TestCase):
    """refit_features.py and feature_confirmation.py (#696) on synthetic geometry and on the committed records."""

    def setUp(self):
        sys.path.insert(0, str(SOURCE))
        import check_features
        import feature_confirmation
        import fit_features
        import refit_features
        import numpy as np

        self.ff, self.cf, self.rf, self.fc, self.np = fit_features, check_features, refit_features, feature_confirmation, np
        self.params = TWIN / "params"

    def load(self, name):
        return json.loads((self.params / name).read_text())

    def test_robust_refit_recovers_an_offset_cylinder_through_outliers(self):
        np = self.np
        rng = np.random.default_rng(5)
        t = rng.uniform(-5.0, 5.0, 3000)
        theta = rng.uniform(0, 2 * np.pi, 3000)
        rho = 6.0 + rng.normal(0.0, 0.03, 3000)
        rho[:300] += 0.4  # a tenth of the points on another surface
        points = np.column_stack((0.15 + rho * np.cos(theta), -0.1 + rho * np.sin(theta), t))
        first = {"type": "cylinder", "axis_point": [0, 0, 0], "axis_direction": [0, 0, 1], "diameter_mm": 12.2}
        rule = {"loss": "soft_l1", "f_scale_mm": 0.1}
        (c, a, r0, k), sigma = self.rf.refit_revolved(first, points, rule)
        # Soft-L1 still feels the outliers a little: plain least squares would sit 0.04 mm out.
        self.assertAlmostEqual(r0, 6.0, delta=0.02)
        self.assertEqual(k, 0.0)
        self.assertLess(self.rf.angle_deg(a, [0, 0, 1]), 0.1)
        offset = c - (c @ a) * a
        np.testing.assert_allclose(offset[:2], [0.15, -0.1], atol=0.02)
        self.assertIsNotNone(sigma)

    def test_shortened_window_keeps_every_vertex_in_its_first_half(self):
        np = self.np
        rng = np.random.default_rng(1)
        points = rng.uniform(-10, 10, (20000, 3))
        roi = {"seed_point": [0, 0, 0], "seed_axis": [0, 0, 1], "t_mm": [-8, 8], "rho_mm": [2, 9]}
        whole = self.ff.window(points, roi)
        short = self.rf.window(points, roi, 1.0)
        self.assertTrue(set(short.tolist()) < set(whole.tolist()))
        self.assertTrue(np.all(np.abs(points[short, 2]) <= 7.0))
        _, held_whole = self.ff.split_halves(whole)
        fitted_short, held_short = self.rf.split_halves(short)
        self.assertTrue(set(held_short.tolist()) <= set(held_whole.tolist()))
        self.assertFalse(set(fitted_short.tolist()) & set(held_whole.tolist()))

    def test_richer_surface_takes_out_an_ovality(self):
        np = self.np
        theta = np.linspace(0, 2 * np.pi, 2000, endpoint=False)
        t = np.tile(np.linspace(-3, 3, 20), 100)
        residual = 0.3 * np.cos(2 * theta)  # an oval the cylinder cannot follow
        self.assertLess(float((np.abs(residual) < 0.2).mean()), 0.9)
        self.assertEqual(self.rf.richer_surface_share("revolved", residual, t, theta, 0.2), 1.0)

    def test_declaration_scope_and_unchanged_acceptance(self):
        first_check = self.load("feature-check.json")
        declaration = self.load("feature-refit-declaration.json")
        unconfirmed = [r["id"] for r in first_check["regions"] if not r["confirmed"]]
        self.assertEqual(declaration["scope"], unconfirmed)
        self.assertEqual(declaration["unchanged"]["acceptance"], first_check["acceptance"])
        self.assertEqual(self.load("feature-check-refit.json")["acceptance"], first_check["acceptance"])
        self.assertEqual(declaration["changes"]["guard"]["min_points"], self.cf.MIN_VERTICES)

    def test_committed_refits_are_bound_and_respect_the_guard(self):
        import hashlib

        def digest(name):
            return hashlib.sha256((self.params / name).read_bytes()).hexdigest()

        refits = self.load("feature-refits.json")
        guard = self.load("feature-refit-declaration.json")["changes"]["guard"]
        self.assertEqual(refits["declaration_sha256"], digest("feature-refit-declaration.json"))
        self.assertEqual(refits["first_fits_sha256"], digest("feature-fits.json"))
        self.assertEqual(refits["first_check_sha256"], digest("feature-check.json"))
        self.assertEqual(refits["scan_sha256"], SCAN_SHA256)
        check = self.load("feature-check-refit.json")
        self.assertEqual(check["fits_sha256"], digest("feature-refits.json"))
        self.assertEqual([r["id"] for r in refits["regions"]], [r["id"] for r in check["regions"]])
        for row, checked in zip(refits["regions"], check["regions"]):
            if not row["guard_passed"]:
                self.assertIsNone(row["fit"])
                self.assertFalse(checked["confirmed"])
                self.assertTrue(row["reason"])
                continue
            change = row["change_from_first_fit"]
            if row["fit"]["type"] == "plane":
                self.assertLessEqual(change["normal_deg"], guard["max_axis_change_deg"])
            else:
                self.assertLessEqual(change["axis_deg"], guard["max_axis_change_deg"])
                self.assertLessEqual(abs(change["half_angle_deg"]), guard["max_half_angle_change_deg"])
                self.assertLessEqual(abs(change["diameter_mm"]), guard["max_diameter_change_mm"])
            if checked["confirmed"]:
                self.assertGreaterEqual(checked["share_within_tolerance"], self.cf.MIN_SHARE)
        self.assertEqual(refits["rejected_by_guard"], [r["id"] for r in refits["regions"] if not r["guard_passed"]])

    def test_standing_is_reproduced_from_its_inputs(self):
        standing = self.load("feature-confirmation.json")
        rows = self.fc.standing(self.load("feature-check.json"), self.load("feature-refits.json"),
                                self.load("feature-check-refit.json"), self.load("feature-refit-declaration.json"))
        self.assertEqual(rows, standing["rows"])
        self.assertEqual(standing["confirmed"], sum(r["status"] == "confirmed" for r in rows))
        self.assertEqual(standing["features"], 32)
        self.assertEqual(set(standing["need_a_contributed_measurement"]),
                         {r["id"] for r in rows if r["status"] != "confirmed"})
        declared = set(self.load("feature-refit-declaration.json")["reasons_if_not_confirmed"])
        for row in rows:
            if row["status"] != "confirmed":
                self.assertIn(row["reason_class"], declared)

    def test_readme_states_the_count_and_the_list(self):
        standing = self.load("feature-confirmation.json")
        readme = " ".join((TWIN / "README.md").read_text().split())
        self.assertIn(f"**{standing['confirmed']} of {standing['features']} features are confirmed**", readme)
        for name in standing["need_a_contributed_measurement"] + standing["confirmed_by_declared_refit"]:
            self.assertIn(f"`{name}`", readme)


@unittest.skipUnless(has("numpy"), "numpy absent")
class AlloyThermalTests(unittest.TestCase):
    def setUp(self):
        sys.path.insert(0, str(SOURCE))
        import alloy_thermal

        self.at = alloy_thermal

    def test_only_the_conductivity_card_changes(self):
        deck = "*MATERIAL,NAME=AL\n*CONDUCTIVITY\n0.15\n*SOLID SECTION,ELSET=EALL,MATERIAL=AL\n*FILM\n1,F1,40,8e-05\n"
        new = self.at.deck_with(deck, 0.173)
        self.assertEqual(new, deck.replace("\n0.15\n", "\n0.173\n"))
        with self.assertRaises(SystemExit):
            self.at.deck_with(deck + "*CONDUCTIVITY\n0.2\n", 0.1)

    def test_fin_efficiency_is_bounded_by_the_isothermal_body(self):
        case = self.at.CASE
        delta = case["chamber_wall_temperature_C"] - case["air_temperature_C"]
        area = 100000.0
        ideal = case["film_coefficient_W_per_mm2K"] * area * delta
        got = self.at.derived(0.8 * ideal, area)
        self.assertAlmostEqual(got["fin_efficiency"], 0.8, places=4)
        self.assertAlmostEqual(got["ideal_heat_W"], ideal, places=1)
        self.assertAlmostEqual(got["thermal_resistance_K_per_W"], delta / (0.8 * ideal), places=5)


@unittest.skipUnless(has("numpy"), "numpy absent")
class AssemblyThermalTests(unittest.TestCase):
    """assembly_thermal.py: hypothesis solids, materials and film groups on the committed fits."""

    def setUp(self):
        sys.path.insert(0, str(SOURCE))
        import assembly_thermal
        import numpy as np

        self.at, self.np = assembly_thermal, np
        self.case = json.loads((TWIN / "params" / "assembly-case.json").read_text())
        self.comps = assembly_thermal.build_components(
            self.case, json.loads((TWIN / "params" / "feature-fits.json").read_text()))

    def point(self, part, station, radius=0.0):
        np = self.np
        a = np.asarray(part["direction"])
        e = np.cross(a, [1.0, 0.0, 0.0])
        return np.asarray(part["origin"]) + station * a + radius * e / np.linalg.norm(e)

    def test_every_number_of_the_case_is_a_declared_hypothesis(self):
        for block in ("valves", "plugs", "materials", "films"):
            for name, item in self.case[block].items():
                self.assertIn("hypothesis", item["status"], f"{block}/{name}")
        self.assertIn("hypothesis", self.case["regions"]["status"])
        for variant in self.case["variants"]:
            self.assertIn("hypothesis", variant["status"], variant["id"])
        self.assertIn(self.case["ranking_variant"], [v["id"] for v in self.case["variants"]])
        self.assertEqual(set(self.case["films"]), set(self.at.GROUPS))

    def test_the_two_valve_faces_sit_at_the_same_height_and_the_inlet_is_larger(self):
        np = self.np
        v = self.comps["valves"]
        z = {n: (np.asarray(x["origin"]) + x["t_face"] * np.asarray(x["direction"]))[2] for n, x in v.items()}
        self.assertAlmostEqual(z["valve_y_minus"], z["valve_y_plus"], delta=0.5)
        self.assertGreater(v["valve_y_minus"]["r_head"], v["valve_y_plus"]["r_head"])
        self.assertEqual({x["role"] for x in v.values()}, {"inlet", "exhaust"})

    def test_materials_follow_the_solids_with_the_valve_first(self):
        np = self.np
        v = self.comps["valves"]["valve_y_minus"]
        p = self.comps["plugs"]["plug_x_plus"]
        middle = 0.5 * (v["guide_stations"][0] + v["guide_stations"][1])
        points = np.array([
            self.point(v, middle),                              # stem inside the guide
            self.point(v, middle, v["r_stem"] + 0.5),           # guide wall
            self.point(v, middle, v["r_guide"] + 2.0),          # head alloy beside the guide
            self.point(v, v["t_face"] - 0.5, v["r_head"] - 0.2),   # rim of the valve head
            self.point(v, v["t_face"] - 0.5, v["r_head"] + 0.2),   # just outside it
            self.point(p, 0.5 * (p["t_tip"] + p["t_seat"])),    # plug thread
        ])
        names = [self.at.MATERIALS[i] for i in self.at.material_of(points, self.comps)]
        self.assertEqual(names, ["valve", "guide", "alloy", "valve", "alloy", "plug"])
        self.assertEqual(self.at.added_solid(points, self.comps).tolist(), [True, False, False, True, False, True])

    def test_faces_are_sorted_into_the_film_groups(self):
        np = self.np
        v_in, v_ex = self.comps["valves"]["valve_y_minus"], self.comps["valves"]["valve_y_plus"]
        ports = {"inlet": [{"centre": [0.0, -90.0, 46.0], "radius_max_mm": 21.0}],
                 "exhaust": [{"centre": [0.0, 70.0, 36.0], "radius_max_mm": 20.0}]}
        centroid = np.array([
            [0.0, 0.0, 20.0],                                   # chamber roof
            self.point(v_in, v_in["t_face"] + 6.0, 10.0),       # back of the inlet valve
            self.point(v_ex, v_ex["t_face"] + 6.0, 10.0),       # back of the exhaust valve
            [20.0, -90.0, 46.0],                                # inlet port wall, looking at its centreline
            [20.0, -90.0, 46.0],                                # same place, looking away: an outside face
            [50.0, 0.0, 2.2],                                   # floor of the register recess
            [60.0, 0.0, 0.0],                                   # deck plane outside the recess
            [50.0, 0.0, 90.0],                                  # cam side, away from the valves
            self.point(v_in, v_in["t_spring_seat"] + 2.0, 10.0),   # floor of the inlet spring pocket
        ])
        normal = np.array([[0, 0, -1.0], [0, 0, 1.0], [0, 0, 1.0], [-1.0, 0, 0], [1.0, 0, 0], [0, 0, -1.0],
                           [0, 0, -1.0], [0, 0, 1.0], [0, 0, 1.0]])
        got = [self.at.GROUPS[i] for i in self.at.classify_faces(centroid, normal, self.comps, self.case, ports)]
        self.assertEqual(got, ["chamber_gas", "cool_port", "hot_port", "cool_port", "air", "cylinder_contact", "air", "air",
                               "oil"])

    def test_heat_by_group_is_film_coefficient_times_area_times_excess(self):
        np = self.np
        tag = np.array([1, 2, 3])
        xyz = np.array([[0, 0, 0], [10.0, 0, 0], [0, 10.0, 0]])
        faces = (np.array([0]), np.array([1]), np.array([[1, 2, 3]]))
        temps = np.array([200.0, 220.0, 240.0])
        films = self.at.variant_films(self.case, {"films": {"oil": None}})
        heat = self.at.heat_by_group(temps, tag, xyz, faces, np.array([self.at.GROUPS.index("air")]), films)
        film = self.case["films"]["air"]
        expected = film["coefficient_W_per_m2K"] * 1e-6 * 50.0 * (220.0 - film["sink_temperature_C"])
        self.assertAlmostEqual(heat["air"]["heat_out_W"], expected, places=2)
        self.assertEqual(heat["chamber_gas"]["area_mm2"], 0.0)
        # A group whose film a variant removes is in air.
        self.assertEqual(self.at.film_of(films, "oil"), self.at.film_of(films, "air"))
        hot = self.at.variant_films(self.case, {"films": {"chamber_gas": {"sink_temperature_C": 621.0}}})
        self.assertEqual(hot["chamber_gas"]["sink_temperature_C"], 621.0)
        self.assertEqual(hot["chamber_gas"]["coefficient_W_per_m2K"], self.case["films"]["chamber_gas"]["coefficient_W_per_m2K"])
        self.assertEqual(self.case["films"]["chamber_gas"]["sink_temperature_C"], 900.0)   # the base case is not altered


@unittest.skipUnless(has("numpy"), "numpy absent")
class AssemblyHeatPathsTests(unittest.TestCase):
    """assembly_heat_paths.py: barrel, joints, node splitting and the case file of #701."""

    def setUp(self):
        sys.path.insert(0, str(SOURCE))
        import assembly_heat_paths
        import numpy as np

        self.hp, self.np = assembly_heat_paths, np
        self.base, self.case, self.comps, self.g = assembly_heat_paths.load(TWIN / "params")

    def test_every_new_value_is_a_fit_a_published_value_or_a_ranged_hypothesis(self):
        hyp = {i["id"] for i in json.loads((TWIN / "hypotheses.json").read_text())["items"]}
        values = [v for v in self.case["barrel"].values() if isinstance(v, dict)]
        values += list(self.case["oil"].values())
        for item in values:
            status = item["status"]
            self.assertTrue(item["source"], item)
            if "hypothesis, declared" in status:
                low, high = item["range"]
                self.assertTrue(low < item["value"] < high, item)
            if "hypothesis" in status or "published" in status:
                self.assertIn(item["hypothesis"], hyp)
        for name, film in self.case["films"].items():
            if film is not None:
                self.assertIn(film["hypothesis"], hyp, name)
                if "range" in film:
                    self.assertTrue(film["range"][0] < film["coefficient_W_per_m2K"] < film["range"][1], name)
        self.assertIn(self.case["joints"]["hypothesis"], hyp)
        self.assertEqual(set(self.case["joints"]["items"]), set(self.hp.JOINTS))
        for name, joint in self.case["joints"]["items"].items():
            self.assertTrue(joint["range"][0] < joint["value"] < joint["range"][1], name)
        # every sensitivity item names a declared range, and every ranged value is swept
        swept = {item["path"] for item in self.case["sensitivity"]["items"]}
        for path in swept:
            value, (low, high) = self.hp.declared_range(self.case, path)
            self.assertTrue(low < value < high, path)
        ranged = {f"joints.items.{n}" for n in self.case["joints"]["items"]}
        ranged |= {f"barrel.{k}" for k, v in self.case["barrel"].items() if isinstance(v, dict) and "range" in v}
        ranged |= {f"oil.{k}" for k, v in self.case["oil"].items() if "range" in v}
        ranged |= {f"films.{k}" for k, v in self.case["films"].items() if v and "range" in v}
        self.assertEqual(swept, ranged)
        self.assertEqual([v["id"] for v in self.case["variants"]], [v["id"] for v in self.base["variants"]])

    def test_the_barrel_stands_on_the_fitted_recess_with_the_published_heights(self):
        g = self.g
        self.assertAlmostEqual(g["r_bore"], self.base["regions"]["chamber_radius_mm"], delta=0.01)
        self.assertEqual(g["r_collar"], self.base["regions"]["register_radius_mm"])
        self.assertAlmostEqual(g["z_top"] - g["z_bottom"], 114.5)
        self.assertAlmostEqual(g["z_top"] - g["z_shoulder"], 77.27)
        self.assertLess(g["r_register"], g["r_collar"])
        np = self.np
        pts = np.array([[51.0, 0, 1.0],       # collar, inside the recess
                        [51.0, 0, -50.0],     # finned length
                        [55.0, 0, -100.0],    # beyond the lower register
                        [50.0, 0, -100.0],    # lower register
                        [40.0, 0, -50.0],     # in the bore
                        [57.2, 0, -0.5],      # just outside the collar at the deck: never grown into
                        [57.2, 0, -10.0]])    # just outside the collar below it: grown into
        self.assertEqual(self.hp.barrel_mask(pts, g).tolist(), [True, True, False, True, False, False, False])
        self.assertEqual(self.hp.barrel_mask(pts, g, 1.0).tolist(), [True, True, False, True, False, False, True])
        # Outside the CAD body the barrel takes its solid; inside, the head alloy wins.
        mat = self.hp.material_of(pts[:2], self.comps, g, np.array([True, False]), 1.0)
        self.assertEqual([self.hp.MATERIALS[i] for i in mat], ["alloy", "barrel"])

    def test_two_tetrahedra_of_two_materials_get_their_own_copies_of_the_shared_face(self):
        np = self.np
        tets = np.array([[0, 1, 2, 3], [1, 2, 3, 4]])
        (b_elem, b_fid), (ea, fa, eb, fb) = self.hp.face_pairs(tets)
        self.assertEqual(len(b_elem), 6)
        self.assertEqual(len(ea), 1)
        shared = sorted(tets[ea[0]][list(self.hp.FACE_NODES[int(fa[0])])])
        self.assertEqual(shared, sorted(tets[eb[0]][list(self.hp.FACE_NODES[int(fb[0])])]))
        self.assertEqual(shared, [1, 2, 3])
        split, source = self.hp.split_nodes(tets, np.array([0, 4]))
        self.assertEqual(split[0].tolist(), [0, 1, 2, 3])
        self.assertEqual(sorted(source[split[1]].tolist()), [1, 2, 3, 4])
        self.assertEqual(len(set(split[0]) & set(split[1])), 0)        # nothing shared after the split
        self.assertEqual(len(source), 8)
        # Within one material nothing is split.
        same, src = self.hp.split_nodes(tets, np.array([0, 0]))
        self.assertEqual(same.tolist(), tets.tolist())
        self.assertEqual(len(src), 5)

    def test_a_stray_island_joins_the_material_around_it(self):
        np = self.np
        chain = np.array([[0, 1, 2, 3], [1, 2, 3, 4], [2, 3, 4, 5], [3, 4, 5, 6]])     # four tetrahedra in a row
        _, (ea, _, eb, _) = self.hp.face_pairs(chain)
        alloy, valve = 0, self.hp.MATERIALS.index("valve")
        # The alloy is cut in two by a valve tetrahedron: its smaller piece is an island and takes the valve.
        material, report = self.hp.merge_islands(4, np.array([alloy, valve, alloy, alloy], dtype=np.int8), (ea, eb))
        self.assertEqual(material.tolist(), [valve, valve, alloy, alloy])
        self.assertEqual(report["tets_relabelled_from"]["alloy"], 1)
        self.assertEqual(report["islands_left"], 0)
        # Two valve pieces are two valves and stay; of two alloy pieces, one joins a valve.
        kept, report = self.hp.merge_islands(4, np.array([valve, alloy, valve, alloy], dtype=np.int8), (ea, eb))
        self.assertEqual(kept.tolist().count(alloy), 1)
        self.assertEqual(report["tets_relabelled_from"], {**{m: 0 for m in self.hp.MATERIALS}, "alloy": 1})

    def test_joint_areas_project_onto_the_part_surface(self):
        np = self.np
        v = self.comps["valves"]["valve_y_minus"]
        a = np.asarray(v["direction"])
        e = np.cross(a, [1.0, 0.0, 0.0])
        e /= np.linalg.norm(e)
        mid = 0.5 * sum(v["guide_stations"])
        beside_stem = np.asarray(v["origin"]) + mid * a + v["r_stem"] * e
        name, normal, dist = self.hp.nearest_segment(beside_stem[None, :], self.hp.profiles(self.comps, self.g)["valve"])
        self.assertEqual(name[0], "stem")
        self.assertAlmostEqual(abs(float(normal[0] @ e)), 1.0, places=6)       # a stem is a cylinder: radial normal
        self.assertLess(dist[0], 1e-6)
        names = self.hp.joint_of(np.array([1, 1, 1, 2, 3, 4]), np.array([0, 0, 2, 0, 0, 0]),
                                 np.array(["seat", "stem", "stem", "od", "thread", "top"], dtype=object))
        self.assertEqual(names.tolist(), ["seat", "stem", "stem", "guide", "plug", "deck"])

    def test_faces_of_the_barrel_and_the_cam_side_are_sorted_into_their_groups(self):
        np = self.np
        g, reg = self.g, self.case["regions"]
        ports = {"inlet": [{"centre": [0.0, -90.0, 46.0], "radius_max_mm": 21.0}],
                 "exhaust": [{"centre": [0.0, 70.0, 36.0], "radius_max_mm": 20.0}]}
        p = self.comps["plugs"]["plug_x_plus"]
        well = np.asarray(p["origin"]) + (p["t_seat"] + 30.0) * np.asarray(p["direction"])
        centroid = np.array([[g["r_bore"], 0.0, -40.0], [g["r_collar"], 0.0, -40.0], [g["r_register"], 0.0, -100.0],
                             [0.0, -20.0, reg["cam_face_z_mm"]], well])
        normal = np.array([[-1.0, 0, 0], [1.0, 0, 0], [1.0, 0, 0], [0, 0, 1.0], [0, 0, 1.0]])
        owner = np.array([4, 4, 4, 0, 0])
        got = [self.hp.GROUPS[i] for i in self.hp.classify(centroid, normal, owner, self.comps, g, self.base, self.case, ports)]
        self.assertEqual(got, ["barrel_gas", "barrel_fins", "crankcase", "cam_housing", "air"])

    def test_calibration_reaches_a_saturating_loading_in_a_few_steps(self):
        # A wall that saturates as its film grows, like the barrel bore nearing its gas temperature.
        def loading(h):
            return 200.0 * h / (h + 2000.0)
        target, history, h = 145.0, [], 400.0
        for _ in range(10):
            history.append((h, loading(h)))
            if abs(history[-1][1] / target - 1.0) <= 0.01:
                break
            h = self.hp.next_coefficient(history, target)
        self.assertLessEqual(len(history), 6)
        self.assertAlmostEqual(history[-1][1], target, delta=1.45)
        # target over achieved alone is still 5 % short after five steps
        h = 400.0
        for _ in range(5):
            h *= target / loading(h)
        self.assertLess(loading(h), 0.97 * target)

    def test_variants_carry_the_heat_paths_and_a_sweep_changes_one_value(self):
        hp = self.hp
        declared = hp.resolve(self.base, self.case, "declared")
        self.assertIsNone(declared["films"]["oil"])
        self.assertIsNone(declared["films"]["cam_housing"])
        self.assertIsNone(declared["films"]["crankcase"])
        self.assertIsNone(declared["films"]["cylinder_contact"])        # the barrel replaces the contact film
        oil = hp.resolve(self.base, self.case, "declared_oil")
        fin = self.case["barrel"]["fin_factor"]["value"]
        self.assertEqual(oil["films"]["barrel_fins"]["coefficient_W_per_m2K"], oil["films"]["air"]["coefficient_W_per_m2K"] * fin)
        self.assertEqual(oil["films"]["cam_housing"]["sink_temperature_C"], oil["films"]["oil"]["sink_temperature_C"])
        self.assertEqual(oil["films"]["barrel_gas"]["sink_temperature_C"], 316.0)
        air = hp.resolve(self.base, self.case, "published_loading_oil_air_233")
        self.assertEqual(air["films"]["barrel_fins"]["coefficient_W_per_m2K"], 233.0 * fin)
        hot = hp.resolve(self.base, self.case, "published_loading_oil", {"oil.sink_temperature_C": 100.0})
        self.assertEqual({hot["films"][n]["sink_temperature_C"] for n in ("oil", "cam_housing", "crankcase")}, {100.0})
        seat = hp.resolve(self.base, self.case, "published_loading_oil", {"joints.items.seat": 1000.0})
        self.assertEqual(seat["joints"]["seat"], 1000.0)
        self.assertEqual(seat["joints"]["deck"], self.case["joints"]["items"]["deck"]["value"])
        self.assertEqual(hot["conductivity"]["barrel"], self.case["barrel"]["conductivity_W_per_mK"]["value"])


class AlloyTradeoffTests(unittest.TestCase):
    def setUp(self):
        sys.path.insert(0, str(SOURCE))
        import alloy_tradeoff

        self.tr = alloy_tradeoff

    def test_hot_yield_is_interpolated_and_never_extrapolated(self):
        points = {"20": 465, "150": 319, "300": 60}
        self.assertEqual(self.tr.yield_at(points, 150.0), 319.0)
        self.assertAlmostEqual(self.tr.yield_at(points, 225.0), 189.5)
        self.assertIsNone(self.tr.yield_at(points, 301.0))          # beyond the last published point
        self.assertIsNone(self.tr.yield_at({"20": 300}, 20.0))      # one point is not a curve
        self.assertIsNone(self.tr.yield_at({"150": 354, "250": 215}, 100.0))

    def test_rows_take_the_peak_at_solved_conductivities_only(self):
        strength = {"rows": [
            {"id": "a", "alloy": "A", "condition": "c", "conductivity_rows": ["a1", "a2"], "condition_match": "same",
             "yield_MPa_by_temperature_C": {"20": 200, "300": 100}, "verification": "v"},
            {"id": "b", "alloy": "B", "condition": "c", "conductivity_rows": [], "condition_match": "none",
             "yield_MPa_by_temperature_C": {"150": 354, "250": 215}, "verification": "v"},
            {"id": "c", "alloy": "C", "condition": "c", "conductivity_rows": ["c1"], "condition_match": "same",
             "yield_MPa_by_temperature_C": {"20": 300}, "verification": "v"}]}
        candidates = {"candidates": [{"id": "a1", "conductivity_W_per_mK": 100.0}, {"id": "a2", "conductivity_W_per_mK": 150.0},
                                     {"id": "c1", "conductivity_W_per_mK": 150.0}]}
        assembly = {"ranking_variant": "v", "variants": {"v": {"by_conductivity": [
            {"alloy_conductivity_W_per_mK": 100.0, "peak_C": {"alloy": 300.0}},
            {"alloy_conductivity_W_per_mK": 150.0, "peak_C": {"alloy": 160.0}}]}}}
        a, b, c = self.tr.tradeoff(strength, candidates, assembly)
        self.assertEqual(a["peak_head_alloy_C"], [160.0, 300.0])
        self.assertEqual(a["peak_C_above_the_coolest_candidate"], [0.0, 140.0])
        self.assertAlmostEqual(a["yield_MPa_at_reference_temperature"], 117.9, places=1)   # 250 C on the 20-300 C line
        self.assertEqual(a["yield_MPa_at_the_computed_peak"], [100.0, 150.0])
        self.assertIsNone(b["peak_head_alloy_C"])
        self.assertIn("no conductivity", b["hot_yield_status"])
        self.assertIsNone(c["yield_MPa_at_the_computed_peak"])
        self.assertIn("not published", c["hot_yield_status"])


@unittest.skipUnless(has("numpy", "scipy"), "numpy/scipy absent")
class PrintBodyTests(unittest.TestCase):
    def setUp(self):
        sys.path.insert(0, str(SOURCE))
        import numpy as np
        import print_body

        self.pb, self.np = print_body, np

    def test_enclosed_air_is_found_and_open_air_is_not(self):
        np = self.np
        solid = np.zeros((12, 12, 12), dtype=bool)
        solid[2:10, 2:10, 2:10] = True
        solid[5:7, 5:7, 5:7] = False            # a closed pocket
        solid[3, 3, 0:6] = False                # a blind hole open to the outside
        air = self.pb.enclosed_air(solid)
        self.assertEqual(int(air.sum()), 8)
        self.assertFalse(air[3, 3, 4])
        self.assertEqual(int(self.pb.enclosed_air(solid | air).sum()), 0)

    def test_stock_grows_downward_only_under_low_faces(self):
        np = self.np
        z = 0.25 * np.arange(40)
        solid = np.zeros((3, 1, 40), dtype=bool)
        solid[0, 0, 8:20] = True                # lowest face at 2.0 mm: inside the deck zone
        solid[1, 0, 20:30] = True               # lowest face at 5.0 mm: a dome, left alone
        add = self.pb.stock_below(solid, z, z_max=3.0, stock=1.0, pitch=0.25)
        self.assertEqual(np.flatnonzero(add[0, 0]).tolist(), [4, 5, 6, 7])
        self.assertFalse(add[1].any() or add[2].any())

    def test_each_accepted_stud_gets_its_cluster_radius(self):
        frame = {"rods": {"a": [{"point_on_axis": [0, 0, 100.0], "radial_residual": {"max_mm": 3.0}},
                                {"point_on_axis": [50.0, 0, 100.0], "radial_residual": {"max_mm": 1.0}}]}}
        summary = {"studs": [
            {"accepted": True, "point_on_axis": [50.0, 0, 100.0], "axis": [0, 0, 2.0], "radius_mm": 3.5, "seat_level_along_axis": -12.0},
            {"accepted": False, "point_on_axis": [0, 0, 100.0], "axis": [0, 0, 1.0], "radius_mm": 2.0, "seat_level_along_axis": 0.0}]}
        got = self.pb.stud_envelopes(frame, summary)
        self.assertEqual(len(got), 1)
        self.assertEqual((got[0]["radius"], got[0]["t_seat"], got[0]["direction"]), (4.5, -12.0, [0.0, 0.0, 1.0]))

    def test_committed_print_body_is_closed_clean_and_only_a_study_object(self):
        record = json.loads((TWIN / "params" / "print-body.json").read_text())
        case = json.loads((TWIN / "params" / "print-body-case.json").read_text())
        surface = record["surface"]
        self.assertTrue(surface["watertight_after_welding"] and surface["winding_consistent"])
        self.assertEqual((surface["edges_used_once"], surface["edges_used_by_more_than_two_faces"],
                          surface["triangles_with_area_below_1e-8_mm2"]), (0, 0, 0))
        self.assertEqual(record["enclosed_voids_remaining"], 0)
        self.assertTrue(record["strict_gate"]["passed"])
        self.assertGreater(record["print_body_volume_mm3"], record["twin_body_volume_mm3"])
        self.assertGreater(record["stud_residue_removed_mm3"], 0.0)
        self.assertIn("not a build file", record["claims"])
        self.assertIn("hypothesis", case["stock"]["status"])
        supports = json.loads((TWIN / "params" / "print-body-supports.json").read_text())
        self.assertAlmostEqual(supports["inputs"]["inside_volume_mm3"], record["print_body_volume_mm3"], delta=5.0)
        self.assertEqual(supports["voids"]["strict_flood_fill_fine"]["enclosed_void_volume_mm3"], 0.0)


    def test_layer_screen_record_keeps_its_failed_attempts_and_its_closed_gates(self):
        record = json.loads((TWIN / "params" / "print-body-layer-screen.json").read_text())
        outcomes = [a["outcome"].split(" ")[0] for a in record["attempts"]]
        self.assertEqual(outcomes, ["killed", "killed", "completed", "killed", "killed", "killed", "completed", "completed"])
        self.assertIn("thickness probe", record["why_the_fine_surface_failed"])
        self.assertTrue(record["driver_witness"]["same_hashes_as_the_run_without_the_driver"])
        self.assertEqual(record["driver_witness"]["manifest"], record["coarser_surface"]["manifest"]["artifacts"])
        for report, layers, triangles in ((record["report"], 4482, 1684604), (record["coarser_surface"]["report"], 4481, 398652)):
            self.assertTrue(report["gates"]["full_piece_layer_slicing_completed"])
            self.assertTrue(report["gates"]["bare_part_machine_envelope_fit"])
            for gate in ("metal_print_authorized", "physical_coupon_qualified", "recoater_clearance_validated",
                         "supplier_supports_validated", "supplier_machine_file_signed"):
                self.assertFalse(report["gates"][gate], gate)
            self.assertEqual(report["full_build_slicing"]["layer_count"], layers)
            self.assertEqual(report["analysis_surface"]["triangles"], triangles)
            self.assertEqual(report["selected_candidate_orientation"], "build_y")
            self.assertEqual(report["powder_escape_screen"]["trapped_void_volume_mm3"], 0.0)
            self.assertEqual(report["machine_candidate"]["model"], "EP-M300")

    def test_wall_check_bounds_the_thickness_probe(self):
        walls = json.loads((TWIN / "params" / "print-body-wall-check.json").read_text())["walls"]
        shares = [walls[k]["share_of_surface_voxels"] for k in ("below_1_mm", "below_1.5_mm", "below_2_mm")]
        self.assertEqual(shares, sorted(shares))
        probe = json.loads((TWIN / "params" / "print-body-layer-screen.json").read_text())["comparison"]
        # the grid sits near the smoother surface's probe and far below the rough one's
        self.assertLess(abs(shares[1] - probe["surface_1p0_mm"]["thickness_probe_mm"]["share_below_1p5"]), 0.03)
        self.assertGreater(probe["surface_0p5_mm"]["thickness_probe_mm"]["share_below_1p5"], 2 * shares[1])

    @unittest.skipUnless(has("numpy", "scipy"), "numpy or scipy absent")
    def test_opening_finds_a_thin_plate_and_keeps_a_thick_one(self):
        sys.path.insert(0, str(SOURCE))
        import numpy as np
        import wall_check

        solid = np.zeros((60, 60, 40), dtype=bool)
        solid[5:55, 5:55, 4:16] = True                     # a plate 3 mm thick at 0.25 mm
        solid[5:55, 28:32, 16:36] = True                   # a fin 1 mm thick standing on it
        shares = wall_check.thin_shares(solid, 0.25, walls=(1.5, 2.0, 3.5))["walls"]
        fin = 50 * 4 * 20 / solid.sum()
        # the whole fin, plus the plate's own edges, which no ball reaches into
        for key, edges in (("below_1.5_mm", 0.05), ("below_2_mm", 0.08)):
            self.assertGreaterEqual(shares[key]["share_of_volume"], fin - 0.005)
            self.assertLess(shares[key]["share_of_volume"], fin + edges)
        self.assertGreater(shares["below_3.5_mm"]["share_of_volume"], 0.95)


@unittest.skipUnless(has("numpy"), "numpy absent")
class BuildWitnessTests(unittest.TestCase):
    def setUp(self):
        sys.path.insert(0, str(SOURCE))
        import am_build
        import numpy as np

        self.ab, self.np = am_build, np

    def test_closed_form_gives_nominal_and_nodal_mixing_temperatures(self):
        rows = self.ab.expected(self.ab.WITNESS)
        self.assertEqual([r["volume_mm3"] for r in rows], [640.0, 1280.0, 1920.0])
        self.assertEqual([r["nominal_mean_K"] for r in rows], [300.0, 400.0, 433.333333])
        # New nodes at 500 K, interface nodes unchanged: half a cell row per layer arrives cold.
        self.assertEqual([r["nodal_mean_K"] for r in rows], [300.0, 375.0, 406.25])

    def test_judge_holds_outputs_to_the_closed_form(self):
        w = self.ab.WITNESS
        good = [{"time_s": 0.5, "volume_mm3": 640.0, "mean_temperature_K": 300.0, "min_temperature_K": 300.0, "max_temperature_K": 300.0},
                {"time_s": 1.0, "volume_mm3": 1280.0, "mean_temperature_K": 380.0, "min_temperature_K": 300.0, "max_temperature_K": 500.0},
                {"time_s": 5.5, "volume_mm3": 1280.0, "mean_temperature_K": 375.0, "min_temperature_K": 375.0, "max_temperature_K": 375.0},
                {"time_s": 11.0, "volume_mm3": 1920.0, "mean_temperature_K": 406.25, "min_temperature_K": 406.2, "max_temperature_K": 406.3}]
        verdict = self.ab.judge(good, w)
        self.assertTrue(verdict["passed"])
        self.assertEqual(verdict["heat_carried_by_a_layer_over_nominal"], 0.75)
        late = [dict(r) for r in good]
        late[2]["volume_mm3"] = 1920.0          # a layer that arrived too early
        self.assertFalse(self.ab.judge(late, w)["passed"])
        cold = [dict(r) for r in good]
        cold[3]["mean_temperature_K"] = 433.33  # the nominal value is not what a nodal solver gives
        self.assertFalse(self.ab.judge(cold, w)["passed"])
        # a solver that stops after the substrate has validated no deposition
        self.assertFalse(self.ab.judge(good[:1], w)["passed"])
        self.assertFalse(self.ab.judge(good[:3], w)["passed"])
        uneven = [dict(r) for r in good]
        uneven[2]["min_temperature_K"], uneven[2]["max_temperature_K"] = 370.0, 380.0   # not settled before the next layer
        self.assertFalse(self.ab.judge(uneven, w)["passed"])

    def test_a_solver_that_exits_with_an_error_fails_the_witness(self):
        held = {"verdict": {"passed": True}, "solver": {"returncode": 0}}
        self.assertTrue(self.ab.passed({"a": held, "b": held}))
        self.assertFalse(self.ab.passed({"a": held, "b": {"verdict": {"passed": True}, "solver": {"returncode": 1}}}))
        self.assertFalse(self.ab.passed({"a": held, "b": {"verdict": {"passed": True}, "solver": {}}}))
        self.assertFalse(self.ab.passed({}))

    def test_hex_mesh_of_a_block_counts_and_tags_the_base(self):
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "mesh.msh"
            got = self.ab.write_hex_mesh(path, self.np.ones((3, 2, 2), dtype=bool), (0.0, 0.0, 0.0), 2.0)
            self.assertEqual(got, {"hexahedra": 12, "nodes": 36, "exterior_faces": 32})
            lines = path.read_text().splitlines()
            quads = [l.split() for l in lines if len(l.split()) == 9 and l.split()[1] == "3"]
            self.assertEqual(sum(q[3] == "4" for q in quads), 6)        # the six faces of the lowest plane
            self.assertEqual(len(quads), 32)

    def test_committed_witness_passed_on_both_meshes(self):
        record = json.loads((TWIN / "params" / "am-build-witness.json").read_text())
        self.assertTrue(record["passed"])
        self.assertEqual(set(record["cases"]), {"built_in_mesh", "imported_mesh"})
        for case in record["cases"].values():
            verdict = case["verdict"]
            self.assertTrue(verdict["passed"])
            self.assertLessEqual(verdict["largest_volume_error_mm3"], record["case"]["tolerance_volume_mm3"])
            self.assertLessEqual(verdict["largest_mean_temperature_error_K"], record["case"]["tolerance_mean_temperature_K"])
            self.assertEqual(case["solver"]["returncode"], 0)
        self.assertEqual(len(record["found_on_the_way"]), 3)
        self.assertIn("no laser", record["claims"])


@unittest.skipUnless(has("numpy"), "numpy absent")
class BuildSimTests(unittest.TestCase):
    """The CalculiX build screen: its bookkeeping on synthetic input, then the committed records."""

    def setUp(self):
        sys.path.insert(0, str(SOURCE))
        import build_sim
        import numpy as np

        self.bs, self.np = build_sim, np
        self.case = json.loads((TWIN / "params" / "build-sim-case.json").read_text())

    def test_a_lump_takes_its_exposure_plus_its_recoating_and_absorbs_its_share(self):
        np = self.np
        mesh = {"pitch": np.float64(4.0), "rows_per_lump": np.int64(2), "kind": np.array([1, 2, 2, 3, 2]),
                "lump": np.array([-1, 0, 0, 0, 1]), "plate_rows": np.int64(1),
                "cells": np.array([[0, 0, 0], [0, 0, 1], [0, 0, 2], [1, 0, 1], [0, 0, 4]])}
        process, fraction = self.case["process"], self.case["supports"]["solid_fraction"]
        first, second = self.bs.schedule(mesh, self.case)
        melted = 2 * 64.0 + fraction * 64.0
        self.assertAlmostEqual(first["melted_mm3"], melted)
        self.assertAlmostEqual(first["real_layers"], 8.0 / process["layer_thickness_mm"])
        exposure = melted * process["volumetric_energy_density_J_mm3"] / (process["laser_power_W"] * process["lasers"])
        self.assertAlmostEqual(first["duration_s"], exposure + 160 * process["recoating_s_per_layer"])
        self.assertAlmostEqual(first["absorbed_J"], process["absorptivity"] * process["volumetric_energy_density_J_mm3"] * melted)
        self.assertAlmostEqual(second["melted_mm3"], 64.0)

    def test_rigid_motion_is_removed_and_a_bend_is_kept(self):
        np = self.np
        rng = np.random.default_rng(3)
        xyz = rng.uniform(-50.0, 50.0, (400, 3))
        spin = np.cross(np.array([1e-4, -2e-4, 3e-4]), xyz) + np.array([0.3, -0.1, 0.2])
        self.assertLess(np.abs(self.bs.remove_rigid(xyz, spin)).max(), 1e-9)
        bend = np.zeros_like(xyz)
        bend[:, 2] = 1e-4 * xyz[:, 0] ** 2
        left = self.bs.remove_rigid(xyz, spin + bend)
        self.assertGreater(np.abs(left).max(), 0.05)
        self.assertLess(np.abs(left - self.bs.remove_rigid(xyz, bend)).max(), 1e-9)

    def test_result_blocks_are_read_up_to_the_next_heading(self):
        import tempfile

        text = ("\n temperatures for set ALLN and time  0.1000000E+01\n\n         1  3.000000E+02\n         2  5.000000E+02\n"
                "\n                        S T E P       2\n\n\n temperatures for set ALLN and time  0.6000000E+01\n\n"
                "         1  3.750000E+02\n")
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "w.dat"
            path.write_text(text)
            blocks = self.bs.dat_blocks(path, "temperatures for set ALLN", 2)
        self.assertEqual([t for t, _ in blocks], [1.0, 6.0])
        self.assertEqual(blocks[0][1].tolist(), [[1.0, 300.0], [2.0, 500.0]])
        self.assertEqual(blocks[1][1].tolist(), [[1.0, 375.0]])

    @unittest.skipUnless(has("scipy"), "scipy absent")
    def test_an_overhang_gets_columns_and_a_45_degree_step_does_not(self):
        import tempfile

        np = self.np
        # Twin axes x, y, z at 0.25 mm; the build runs along -y, so the plate is at the high-y end.
        # A post 8 x 8 mm, 24 mm tall, with a cap that steps out by one 4 mm cell (self-supporting)
        # on one side and by three cells on the other (two of them need a column).
        occ = np.zeros((128, 112, 64), dtype=np.float32)
        y = lambda lo, hi: slice(112 - int(hi / 0.25), 112 - int(lo / 0.25))
        occ[32:64, y(0, 24), 16:48] = 1.0                                   # the post: 2 x 2 cells, 6 cells tall
        occ[16:112, y(24, 28), 16:48] = 1.0                                 # the cap: 1 cell out at low x, 3 at high x
        case = json.loads(json.dumps(self.case))
        case["levels"] = {"t": {"cell_mm": 4.0, "cell_rows_per_lump": 1, "plate_margin_cells": 1,
                                "thermal_increments_per_lump": 2, "memory_cap": "1g"}}
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            np.save(tmp / "occupancy-wn.npy", occ)
            (tmp / "occupancy-grid.json").write_text(json.dumps({"pitch_mm": 0.25, "x0": 0.125, "y0": 0.125, "z0": 0.125,
                                                                   "shape": list(occ.shape), "array": "occupancy-wn.npy"}))
            (tmp / "case.json").write_text(json.dumps(case))
            self.bs.prepare(tmp, tmp / "case.json", "t", tmp / "run")
            report = json.loads((tmp / "run" / "prepare.json").read_text())
            mesh = np.load(tmp / "run" / "mesh.npz")
            kind, lump = mesh["kind"], mesh["lump"]
        self.assertEqual(report["lumps"], 7)
        self.assertEqual(report["hexahedra"]["part"], 2 * 2 * 6 + 6 * 2)
        # the two outer cells of the long side, 2 cells deep, on columns of 6 cells
        self.assertEqual(report["cells_needing_support"], 2 * 2)
        self.assertEqual(report["hexahedra"]["support"], 2 * 2 * 6)
        self.assertEqual(int((kind == 3).sum()), 24)
        self.assertEqual(sorted(set(lump[kind == 3].tolist())), [0, 1, 2, 3, 4, 5])
        self.assertTrue((lump[kind == 1] == -1).all())

    @unittest.skipUnless(has("scipy"), "scipy absent")
    def test_a_subdivided_level_keeps_the_cut_and_splits_its_cells(self):
        import tempfile

        np = self.np
        occ = np.zeros((128, 112, 64), dtype=np.float32)
        y = lambda lo, hi: slice(112 - int(hi / 0.25), 112 - int(lo / 0.25))
        occ[32:64, y(0, 24), 16:48] = 1.0
        occ[16:112, y(24, 28), 16:48] = 1.0
        case = json.loads(json.dumps(self.case))
        level = {"cell_mm": 4.0, "cell_rows_per_lump": 2, "plate_margin_cells": 1, "thermal_increments_per_lump": 2, "memory_cap": "1g"}
        case["levels"] = {"cut": level, "split": {**level, "subdivide": 3, "cell_rows_per_lump": 6, "plate_margin_cells": 3}}
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            np.save(tmp / "occupancy-wn.npy", occ)
            (tmp / "occupancy-grid.json").write_text(json.dumps({"pitch_mm": 0.25, "x0": 0.125, "y0": 0.125, "z0": 0.125,
                                                                   "shape": list(occ.shape), "array": "occupancy-wn.npy"}))
            (tmp / "case.json").write_text(json.dumps(case))
            reports, meshes = {}, {}
            for name in ("cut", "split"):
                self.bs.prepare(tmp, tmp / "case.json", name, tmp / name)
                reports[name] = json.loads((tmp / name / "prepare.json").read_text())
                meshes[name] = {k: v for k, v in np.load(tmp / name / "mesh.npz").items()}
        cut, split = reports["cut"], reports["split"]
        # the same solid, supports and plate, in 27 times as many cells; the same lumps and the same frame
        for kind in ("part", "support", "plate"):
            self.assertEqual(split["hexahedra"][kind], 27 * cut["hexahedra"][kind], kind)
        for key in ("part_volume_mm3", "support_envelope_mm3", "lumps", "lump_height_mm", "build_height_mm", "plate_mm"):
            self.assertAlmostEqual(np.max(np.abs(np.subtract(split[key], cut[key]))), 0.0, places=9, msg=key)
        self.assertEqual(split["subdivided"]["split"], 3)
        self.assertEqual(split["cells_needing_support"], cut["cells_needing_support"])
        self.assertEqual(meshes["split"]["to_twin"].tolist(), meshes["cut"]["to_twin"].tolist())
        # every node of the cut is a node of the split mesh, at the same place
        coarse = {tuple(np.round(p, 6)) for p in meshes["cut"]["xyz"]}
        fine = {tuple(np.round(p, 6)) for p in meshes["split"]["xyz"]}
        self.assertLessEqual(coarse, fine)
        # each split cell lies in the lump of the cut cell it came from
        for name in ("cut", "split"):
            m = meshes[name]
            built = m["kind"] != 1
            top = (m["cells"][built, 2] - m["plate_rows"] + 1) * m["pitch"]
            self.assertTrue((np.ceil(top / 8.0 - 1e-9) - 1 == m["lump"][built]).all(), name)

    def test_witness_record_holds_the_closed_forms_and_keeps_the_pitfall(self):
        record = json.loads((TWIN / "params" / "build-sim-witness.json").read_text())
        self.assertTrue(record["passed"])
        outputs = record["thermal_activation_and_body_flux"]["outputs"]
        self.assertEqual([o["volume_mean_K"] for o in outputs[:3]], [300.0, 375.0, 406.25])
        last = record["bar_elastic"]["steps"][-1]["sxx_MPa_by_cell_row"]
        self.assertEqual([row[0] for row in last], [322.0, 322.0, 483.0, 805.0])
        self.assertEqual(record["bar_perfectly_plastic"]["steps"][-1]["von_mises_MPa"], [200.0, 200.0])
        # the bar whose new nodes were not prescribed is kept, and is wrong
        wrong = record["bar_new_nodes_not_prescribed"]["steps"][-1]["sxx_MPa_by_cell_row"]
        self.assertLess(wrong[-1][0], 200.0)
        self.assertNotIn("passed", record["bar_new_nodes_not_prescribed"])

    def test_record_is_the_committed_case_with_closed_gates_and_finished_solvers(self):
        import hashlib

        record = json.loads((TWIN / "params" / "build-sim.json").read_text())
        self.assertEqual(record["case_sha256"], hashlib.sha256((TWIN / "params" / "build-sim-case.json").read_bytes()).hexdigest())
        self.assertTrue(record["witnesses_passed"])
        self.assertFalse(any(record["gates"].values()))
        self.assertIn("qualifies no process", record["claims"])
        levels = record["levels"]
        self.assertIn("c4-l8", levels)
        self.assertLessEqual(set(levels), set(self.case["levels"]))
        process = self.case["process"]
        for name, level in levels.items():
            thermal, model = level["thermal"], level["model"]
            self.assertTrue(thermal["solver"]["job_finished"], name)
            self.assertEqual(thermal["solver"]["errors_in_log"], 0, name)
            self.assertEqual(thermal["solver"]["threads"], 1, name)
            self.assertLess(thermal["largest_energy_imbalance"], 0.01, name)
            self.assertEqual(len(thermal["lumps"]), model["lumps"], name)
            # the cells hold the volume of the occupancy they were made from, to the half-full rule:
            # +0.04%, -0.24% and +0.66% on 4, 3 and 2 mm cells (the README table prints each)
            self.assertLess(abs(model["part_volume_mm3"] / model["occupancy_volume_mm3"] - 1.0), 0.01, name)
            # absorbed energy is absorptivity x energy density x melted volume, supports included at their fraction
            fraction = model.get("support_solid_fraction", self.case["supports"]["solid_fraction"])
            melted = model["part_volume_mm3"] + fraction * model["support_envelope_mm3"]
            self.assertAlmostEqual(thermal["absorbed_MJ"], process["absorptivity"] * process["volumetric_energy_density_J_mm3"] * melted / 1e6, places=2)
            self.assertAlmostEqual(thermal["build_time_h"], thermal["exposure_h"] + thermal["recoating_h"], places=1)
            if "thermal_only" in self.case["levels"][name]:
                self.assertEqual(level["mechanics"], {}, name)
        # at the declared single laser the rise barely moves with the level; more lasers raise it and shorten the build
        one = [name for name in levels if "process" not in self.case["levels"][name] and "supports" not in self.case["levels"][name]]
        rises = [levels[name]["thermal"]["largest_rise_over_plate_K"] for name in one]
        self.assertLess(max(rises) - min(rises), 5.0)
        # the level on the laid-out supports has more, denser support cells, and runs cooler
        for name in (n for n in levels if self.case["levels"][n].get("supports") == "designed"):
            model, plain = levels[name]["model"], levels["c4-l8"]["model"]
            self.assertGreater(model["hexahedra"]["support"], plain["hexahedra"]["support"], name)
            self.assertGreater(model["support_solid_fraction"], self.case["supports"]["solid_fraction"], name)
            self.assertLess(levels[name]["thermal"]["largest_rise_over_plate_K"], min(rises), name)
            layout = json.loads((TWIN / "params" / "support-design.json").read_text())
            self.assertAlmostEqual(model["support_solid_fraction"], layout["block_support"]["melted_share_of_the_envelope"], places=4)
            self.assertAlmostEqual(model["support_layout"]["envelope_mm3"], layout["supported"]["envelope_volume_mm3"], delta=1.0)
        base = levels["c4-l8"]["thermal"]
        previous = base
        for name in sorted((n for n in levels if "process" in self.case["levels"][n]), key=lambda n: self.case["levels"][n]["process"]["lasers"]):
            thermal = levels[name]["thermal"]
            lasers = self.case["levels"][name]["process"]["lasers"]
            self.assertAlmostEqual(thermal["exposure_h"], base["exposure_h"] / lasers, delta=0.02, msg=name)
            self.assertAlmostEqual(thermal["recoating_h"], base["recoating_h"], places=2, msg=name)
            self.assertGreater(thermal["largest_rise_over_plate_K"], previous["largest_rise_over_plate_K"], name)
            previous = thermal

    def test_a_short_last_lump_recoats_its_own_rows_and_a_level_may_declare_its_lasers(self):
        np = self.np
        # three cell rows above one plate row, two rows per lump: the second lump holds one row
        mesh = {"pitch": np.float64(4.0), "rows_per_lump": np.int64(2), "plate_rows": np.int64(1),
                "kind": np.array([1, 2, 2, 2]), "lump": np.array([-1, 0, 0, 1]),
                "cells": np.array([[0, 0, 0], [0, 0, 1], [0, 0, 2], [0, 0, 3]])}
        first, second = self.bs.schedule(mesh, self.case)
        self.assertAlmostEqual(first["real_layers"], 8.0 / self.case["process"]["layer_thickness_mm"])
        self.assertAlmostEqual(second["real_layers"], 4.0 / self.case["process"]["layer_thickness_mm"])
        two = {**self.case, "process": {**self.case["process"], "lasers": 2}}
        self.assertAlmostEqual(self.bs.schedule(mesh, two)[0]["exposure_s"], first["exposure_s"] / 2)
        self.assertAlmostEqual(self.bs.schedule(mesh, two)[0]["recoating_s"], first["recoating_s"])
        self.assertAlmostEqual(self.bs.schedule(mesh, two)[0]["absorbed_J"], first["absorbed_J"])
        for name, level in self.case["levels"].items():
            if "process" in level:
                self.assertEqual(set(level["process"]), {"lasers"}, name)
                self.assertIn(level["process"]["lasers"], (2, 4), name)

    def test_replay_script_runs_every_level_and_run_of_the_record(self):
        record = json.loads((TWIN / "params" / "build-sim.json").read_text())
        script = (TWIN / "source" / "run_twin.sh").read_text()
        loop = re.search(r"^for level in ([^;]+); do$", script, re.M).group(1).split()
        self.assertEqual(loop, list(self.case["levels"]))
        self.assertEqual(list(record["levels"]), list(self.case["levels"]))
        for name, level in record["levels"].items():
            for run in level["mechanics"]:
                variant = run.removeprefix("mechanics").removeprefix("-")
                line = f'mechanics "$BS/{name}"' + (f" --variant {variant}" if variant else "") + "\n"
                self.assertIn(line, script, run)

    def test_stress_stays_under_the_declared_yield_curve_and_variants_are_what_the_case_says(self):
        record = json.loads((TWIN / "params" / "build-sim.json").read_text())
        material, variants = self.case["material"], self.case["variants"]
        runs = record["levels"]["c4-l8"]["mechanics"]
        self.assertEqual(set(runs), {"mechanics"} | {"mechanics-" + name for name in variants})
        self.assertEqual(runs["mechanics"]["yield_MPa_by_temperature_C"], material["yield_MPa_by_temperature_C"])
        self.assertEqual(runs["mechanics-yield-stress-relieved"]["yield_MPa_by_temperature_C"],
                         variants["yield-stress-relieved"]["yield_MPa_by_temperature_C"])
        self.assertEqual(runs["mechanics-stress-free-673K"]["stress_free_temperature_K"], 673.15)
        for level in record["levels"].values():
            for name, run in level["mechanics"].items():
                self.assertTrue(run["solver"]["job_finished"], name)
                self.assertEqual(run["solver"]["errors_in_log"], 0, name)
                top = max(y for _, y in run["yield_MPa_by_temperature_C"])
                for state in run["states"].values():
                    # cell means cannot pass the yield curve by more than the declared hardening allows
                    self.assertLess(state["von_mises_MPa"]["cell_mean_p95"], top + 0.06 * material["hardening_modulus_MPa"], name)
                spread = run["release"]["distortion_after_release_rigid_motion_and_uniform_shrinkage_removed_mm"]
                self.assertLess(spread["median"], spread["p95"])
                self.assertLess(spread["p95"], spread["largest"])
                self.assertLess(run["release"]["best_fit_uniform_shrinkage"], 0.0)

    def test_median_agrees_between_the_cell_sizes_and_the_worst_corner_does_not(self):
        record = json.loads((TWIN / "params" / "build-sim.json").read_text())
        key = "distortion_after_release_rigid_motion_and_uniform_shrinkage_removed_mm"
        spread = lambda name: record["levels"][name]["mechanics"]["mechanics"]["release"][key]
        rows = [("c4-l12", "c3-l12"), ("c4-l8", "c3-l9"), ("c4-l4", "c3-l3")]      # 4 mm cells, 3 mm cells
        for coarse, fine in rows:
            self.assertEqual((self.case["levels"][coarse]["cell_mm"], self.case["levels"][fine]["cell_mm"]), (4.0, 3.0))
            self.assertLess(abs(spread(fine)["median"] / spread(coarse)["median"] - 1.0), 0.07, fine)
            self.assertLess(abs(spread(fine)["p95"] / spread(coarse)["p95"] - 1.0), 0.05, fine)
        largest = [spread(fine)["largest"] / spread(coarse)["largest"] - 1.0 for coarse, fine in rows]
        # only the 12 mm row changes the cell size alone, and only there do the largest values agree
        lump = lambda name: record["levels"][name]["model"]["lump_height_mm"]
        self.assertEqual([lump(a) == lump(b) for a, b in rows], [True, False, False])
        self.assertLess(abs(largest[0]), 0.05)
        self.assertGreater(min(largest[1:]), 0.10)
        # with the thinnest lumps both cell sizes put the worst point at the same corner, a cell apart at most
        a, b = (spread(name)["largest_at_build_coordinates_mm"] for name in rows[2])
        self.assertLessEqual(max(abs(p - q) for p, q in zip(a, b)), 2.0)
        # the README says so, and no longer says the cell size is settled or that a run is pending
        readme = " ".join((TWIN / "README.md").read_text().split())
        self.assertIn("the value at the worst corner is not settled in cell size", readme)
        self.assertNotIn("settled in cell size at equal lump height", readme)
        self.assertNotIn("still in the solver", readme)
        self.assertNotIn("| in the solver |", readme)


@unittest.skipUnless(has("numpy"), "numpy absent")
class BuildSimDolfinxTests(unittest.TestCase):
    """The second solver of the build screen: its comparison step on synthetic runs, then the committed record."""

    KEY = "distortion_after_release_rigid_motion_and_uniform_shrinkage_removed_mm"

    def setUp(self):
        sys.path.insert(0, str(SOURCE))
        import build_sim_dolfinx
        import numpy as np

        self.dx, self.np = build_sim_dolfinx, np
        self.params = TWIN / "params"

    def fake_run(self, folder, largest, at, solver):
        np = self.np
        folder.mkdir()
        release = {"best_fit_uniform_shrinkage": -0.005, self.KEY: {"median": 0.3, "p95": 0.9, "largest": largest, "largest_at_build_coordinates_mm": at}}
        states = {"room_temperature_on_plate": {"von_mises_MPa": {"cell_mean_median": 220.0, "cell_mean_p95": 310.0}}}
        report = {"level": "c4-l8", "release": release, "states": states}
        if solver == "ccx":
            report["solver"] = {"returncode": 0}
        else:
            report.update(tool="DOLFINx x", processes=2, linear_solver=solver, temperature_increments_per_step=2, wall_seconds=1.0, counts={})
        (folder / "mechanics.json").write_text(json.dumps(report))
        np.savez(folder / "mechanics-fields.npz", released_u=np.full((5, 3), largest, dtype=np.float32))

    def test_the_comparison_passes_inside_the_limits_and_fails_outside(self):
        import contextlib
        import io
        import tempfile

        acceptance = self.params / "build-sim-dolfinx-acceptance.json"
        limit = json.loads(acceptance.read_text())["accept_when"]["distortion_after_release_largest_within"]
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            self.fake_run(tmp / "ccx", 2.0, [8.0, 8.0, 56.0], "ccx")
            self.fake_run(tmp / "near", 2.0 * (1 + 0.5 * limit), [8.0, 8.0, 56.0], "blr")
            self.fake_run(tmp / "far", 2.0 * (1 + 2.0 * limit), [8.0, 8.0, 56.0], "blr")
            self.fake_run(tmp / "elsewhere", 2.0, [8.0, 12.0, 56.0], "blr")
            verdicts = {}
            for name in ("near", "far", "elsewhere"):
                with contextlib.redirect_stdout(io.StringIO()):
                    self.dx.compare(tmp / "ccx", tmp / name, acceptance, tmp / f"{name}.json")
                verdicts[name] = json.loads((tmp / f"{name}.json").read_text())
        self.assertTrue(verdicts["near"]["passed"])
        self.assertFalse(verdicts["far"]["passed"])
        self.assertFalse(verdicts["far"]["checks"]["distortion_largest"])
        self.assertFalse(verdicts["elsewhere"]["checks"]["same_node"])
        self.assertAlmostEqual(verdicts["near"]["node_by_node"]["released_u"]["largest_difference"], limit, places=3)

    def test_the_cell_size_rule_gives_each_verdict_it_names_and_measures_in_twin_coordinates(self):
        rule = json.loads((self.params / "build-sim-convergence-rule.json").read_text())
        self.assertEqual(rule["rule"]["threshold"], 0.05)
        origin = (0.0, 100.0, 0.0)
        point = lambda at, o=origin: self.dx.twin_point(o, at)
        # build (a, b, h) is twin (x, z, -y) from the origin mesh.npz keeps
        self.assertEqual(point([1.0, 2.0, 3.0], (10.0, 100.0, 20.0)), [11.0, 97.0, 22.0])
        value = lambda largest, at=(0.0, 0.0, 50.0), o=origin: {"largest": largest, "largest_at_twin_coordinates_mm": point(at, o)}
        synthetic = {"rule": rule["rule"], "rows": {"three": ["a (X)", "b (X)", "c (X)"], "two": ["a (X)", "b (X)"], "short": ["a (X)", "z (X)"]}}
        judge = lambda values: self.dx.judge_rows(synthetic, values)
        settled = judge({"a": value(2.0), "b": value(2.08), "c": value(2.06, (5.0, 5.0, 50.0))})
        self.assertEqual(settled["three"]["verdict"], "settled")
        self.assertEqual([c["fine_over_coarse"] for c in settled["three"]["changes_of_the_largest"]], [0.04, -0.0096])
        self.assertEqual(settled["three"]["worst_points_of_the_two_finest_apart_mm"], 7.1)
        self.assertEqual(settled["two"]["verdict"], "undecided")               # one pair cannot show a value has stopped
        self.assertIsNone(settled["short"]["verdict"])                         # a level not run: no verdict
        self.assertEqual(settled["short"]["missing"], ["z"])
        moving = judge({"a": value(2.0), "b": value(2.08), "c": value(2.20)})  # +5.8 % on the last change
        self.assertEqual(moving["three"]["verdict"], "not_settled")
        early = judge({"a": value(2.0), "b": value(1.80), "c": value(1.81)})   # -10 % is a change too
        self.assertEqual(early["three"]["verdict"], "not_settled")
        far = judge({"a": value(2.0), "b": value(2.0), "c": value(2.0, (0.0, 12.5, 50.0))})
        self.assertEqual(far["three"]["verdict"], "not_settled")
        self.assertEqual(far["two"]["verdict"], "undecided")
        # 12 mm apart in build coordinates, 11 mm in the twin once the second level's origin is 1 mm further along x
        shifted = judge({"a": value(2.0), "b": value(2.0), "c": value(2.0, (12.0, 0.0, 50.0), (-1.0, 100.0, 0.0))})
        self.assertEqual(shifted["three"]["worst_points_of_the_two_finest_apart_mm"], 11.0)
        self.assertEqual(shifted["three"]["verdict"], "settled")
        # a level missing settles nothing; a change already over the threshold among the last two decides the row
        gap = judge({"a": value(2.0), "b": value(2.15)})                       # +7.5 %, then c never ran
        self.assertEqual(gap["three"]["verdict"], "not_settled")
        self.assertEqual(gap["three"]["missing"], ["c"])
        self.assertEqual([c["fine_over_coarse"] for c in gap["three"]["changes_of_the_largest"]], [0.075])
        self.assertIsNone(judge({"a": value(2.0), "b": value(2.02)})["three"]["verdict"])
        self.assertIsNone(judge({"a": value(2.0), "c": value(2.5)})["three"]["verdict"])   # no change joins two levels present
        # a change before the last two does not decide a row whose finest level is missing
        four = {"rule": rule["rule"], "rows": {"four": ["a (X)", "b (X)", "c (X)", "d (X)"]}}
        self.assertIsNone(self.dx.judge_rows(four, {"a": value(2.0), "b": value(2.5), "c": value(2.5)})["four"]["verdict"])

    def test_the_committed_rows_follow_from_their_numbers_and_the_rule_written_before_them(self):
        import hashlib

        rule_file = self.params / "build-sim-convergence-rule.json"
        rule = json.loads(rule_file.read_text())
        rec = json.loads((self.params / "build-sim-dolfinx.json").read_text())
        ccx = json.loads((self.params / "build-sim.json").read_text())["levels"]
        rows = rec["cell_size_rows"]
        self.assertEqual(rows["rule_sha256"], hashlib.sha256(rule_file.read_bytes()).hexdigest())
        self.assertEqual(set(rows["rows"]), set(rule["rows"]))
        threshold = rule["rule"]["threshold"]
        for name, row in rows["rows"].items():
            levels = [lv["level"] for lv in row["levels"]]
            self.assertEqual(levels, [e.split()[0] for e in rule["rows"][name]], name)
            for lv in row["levels"]:
                # the values are those of the committed runs, from either solver
                source = rec["levels"][lv["level"]]["release"] if lv["solver"] == "DOLFINx" else ccx[lv["level"]]["mechanics"]["mechanics"]["release"]
                self.assertEqual(lv["largest"], source[self.KEY]["largest"], lv["level"])
                a, b, h = lv["largest_at_build_coordinates_mm"]
                o = lv["build_origin_at_twin_coordinates_mm"]
                self.assertEqual(lv["largest_at_twin_coordinates_mm"], [round(o[0] + a, 3), round(o[1] - h, 3), round(o[2] + b, 3)])
            largest = [lv["largest"] for lv in row["levels"]]
            changes = [f / c - 1.0 for c, f in zip(largest, largest[1:])]
            self.assertEqual([c["fine_over_coarse"] for c in row["changes_of_the_largest"]], [round(c, 4) for c in changes])
            p, q = (self.np.array(lv["largest_at_twin_coordinates_mm"]) for lv in row["levels"][-2:])
            apart = float(self.np.linalg.norm(p - q))
            self.assertAlmostEqual(row["worst_points_of_the_two_finest_apart_mm"], apart, places=1)
            moving = any(abs(c) > threshold for c in changes[-2:]) or apart > 12.0
            expected = "not_settled" if moving else ("settled" if len(levels) >= 3 else "undecided")
            self.assertEqual(row["verdict"], expected, name)
        # the README prints each verdict and keeps the worst corner unsettled
        readme = " ".join((TWIN / "README.md").read_text().split())
        self.assertIn("(params/build-sim-convergence-rule.json)", readme)
        for name, row in rows["rows"].items():
            mm = name.split("_")[1]
            self.assertIn(f"| {mm} mm | ", readme)
            self.assertIn(f"| {row['worst_points_of_the_two_finest_apart_mm']:g} mm apart | {row['verdict'].replace('_', ' ')} |", readme)
        # a level run elsewhere than this host names its machine, the pinned image and a witness that passed there
        for name, lv in rec["levels"].items():
            if isinstance(lv["ran_on"], dict):
                self.assertEqual(lv["ran_on"]["image"], self.dx.IMAGE, name)
                self.assertTrue(lv["ran_on"]["witness_on_that_machine_passed"], name)
                self.assertEqual(lv["ran_on"]["processes"], lv["processes"], name)

    def test_the_fixed_solid_rows_follow_from_the_rule_and_keep_the_runs_outside_it_apart(self):
        import hashlib

        rule_file = self.params / "build-sim-fixed-solid-rule.json"
        rule = json.loads(rule_file.read_text())
        rec = json.loads((self.params / "build-sim-dolfinx.json").read_text())
        rows = rec["fixed_solid_rows"]
        self.assertEqual(rows["rule_sha256"], hashlib.sha256(rule_file.read_bytes()).hexdigest())
        self.assertEqual(set(rows["rows"]), set(rule["rows"]))
        threshold = rule["rule"]["threshold"]
        readme = " ".join((TWIN / "README.md").read_text().split())
        for name, row in rows["rows"].items():
            names = [e.split()[0] for e in rule["rows"][name]]
            self.assertEqual([lv["level"] for lv in row["levels"]], names, name)        # no level dropped or added
            present = {lv["level"]: lv for lv in row["levels"] if not lv.get("missing")}
            changes = [present[b]["largest"] / present[a]["largest"] - 1.0
                       for a, b in list(zip(names, names[1:]))[-2:] if a in present and b in present]
            if len(present) < len(names):
                # a level is missing: only a change already over the threshold decides, and only as "not settled"
                expected = "not_settled" if any(abs(c) > threshold for c in changes) else None
                for level in row["missing"]:
                    failed = [w for w in row.get("failed_runs", []) if w["level"] == level]
                    self.assertGreaterEqual(len(failed), 2, level)                    # it failed, and its unchanged rerun too
                    self.assertEqual(len({w["script_sha256_at_launch"] for w in failed}), 1, level)
            else:
                p, q = (self.np.array(present[n]["largest_at_twin_coordinates_mm"]) for n in names[-2:])
                moving = any(abs(c) > threshold for c in changes) or float(self.np.linalg.norm(p - q)) > 12.0
                expected = "not_settled" if moving else ("settled" if len(names) >= 3 else "undecided")
            self.assertEqual(row["verdict"], expected, name)
            for run in row.get("failed_runs", []):
                self.assertNotEqual(run["exit_code"], 0)
                self.assertEqual(run["image"], self.dx.IMAGE)
                self.assertTrue(run["witness_on_that_machine_passed"])
                self.assertNotIn(run["level"], rec["levels"])
            for other in row.get("beside_the_rule", []):
                # another script's run is reported next to the row; the verdict never reads it
                self.assertFalse(other["used_by_the_verdict"])
                self.assertNotIn(other["level"], rec["levels"])
                scripts = {w["script_sha256_at_launch"] for w in row.get("failed_runs", []) if w["level"] == other["level"]}
                self.assertNotIn(other["script_sha256_at_launch"], scripts)
                self.assertIn(f"{other['largest']:.2f} mm", readme)
        # the README prints each row's verdict as the record holds it
        label = {"lumps_12_mm_on_the_4_mm_cut": "| 12 mm |", "lumps_4_mm_on_the_4_mm_cut": "| 4 mm |"}
        text = (TWIN / "README.md").read_text()
        section = text[text.index("**On one fixed solid"):]
        for name, row in rows["rows"].items():
            line = next(l for l in section.splitlines() if l.startswith(label[name]))
            self.assertTrue(line.rstrip(" |").endswith((row["verdict"] or "no verdict").replace("_", " ")), line)

    def test_the_script_needs_no_dolfinx_to_compare_or_to_write_the_record(self):
        source = (SOURCE / "build_sim_dolfinx.py").read_text()
        head = source[:source.index("class Solid")]
        for name in ("dolfinx", "petsc4py", "mpi4py", "ufl", "basix"):
            self.assertNotRegex(head, rf"(?m)^(import|from) {name}\b")

    def test_the_committed_record_holds_its_limits_and_only_the_levels_calculix_did_not_run(self):
        rec = json.loads((self.params / "build-sim-dolfinx.json").read_text())
        accept = json.loads((self.params / "build-sim-dolfinx-acceptance.json").read_text())
        ccx = json.loads((self.params / "build-sim.json").read_text())["levels"]
        limits = accept["accept_when"]
        self.assertEqual(rec["acceptance"], accept)
        self.assertTrue(rec["witness"]["passed"])
        comparison = rec["comparison_with_calculix"]
        self.assertTrue(comparison["passed"])
        self.assertEqual(set(comparison["by_linear_solver"]), {"mumps", "blr", "gamg"})
        reference = ccx[comparison["level"]]["mechanics"]["mechanics"]["release"][self.KEY]
        for solver, c in comparison["by_linear_solver"].items():
            d = c["distortion_after_release_mm"]
            for q in ("median", "p95", "largest"):
                self.assertEqual(d[q]["calculix"], reference[q], solver)            # against the committed CalculiX run
            self.assertLessEqual(max(abs(d[q]["difference"]) for q in ("median", "p95")), limits["distortion_after_release_median_and_p95_within"])
            self.assertLessEqual(abs(d["largest"]["difference"]), limits["distortion_after_release_largest_within"])
            self.assertTrue(all(c["checks"].values()), solver)
        self.assertTrue(rec["levels"])
        for name, lv in rec["levels"].items():
            self.assertFalse(ccx[name]["mechanics"], name)
            self.assertEqual(lv["nodes"], ccx[name]["model"]["nodes"])
        for row in rec["cell_size_at_the_same_lump_height"]:
            for q, v in row["fine_over_coarse"].items():
                self.assertAlmostEqual(v, row["fine"][q] / row["coarse"][q] - 1.0, places=4)

    def test_the_record_states_the_verdict_of_the_upstream_input_audits(self):
        audit = json.loads((self.params / "build-sim-dolfinx.json").read_text())["input_audit"]
        body = json.loads((self.params / "print-body.json").read_text())
        surface = audit["audits"]["twin_surface_it_derives_from"]
        score = json.loads((TWIN / surface["record"]).read_text())
        self.assertEqual(audit["audits"]["print_body"]["strict_watertight_gate_passed"], body["strict_gate"]["passed"])
        self.assertEqual(audit["audits"]["print_body"]["enclosed_voids_remaining"], body["enclosed_voids_remaining"])
        self.assertEqual(surface["share_of_the_area_on_acquired_scan"], score["twin_area_observed_supported_share"])
        closure = f"{1.0 - score['twin_area_observed_supported_share']:.0%}"
        self.assertIn(f"{closure} of the twin surface it derives from is closure", audit["verdict"])
        self.assertIn("not as the specimen", audit["verdict"])
        readme = " ".join((TWIN / "README.md").read_text().split())
        self.assertIn(f"{closure} is closure where the scanner saw nothing", readme)

    def test_the_readme_states_the_2_mm_level_from_the_record(self):
        rec = json.loads((self.params / "build-sim-dolfinx.json").read_text())
        readme = " ".join((TWIN / "README.md").read_text().split())
        self.assertIn("(params/build-sim-dolfinx.json)", readme)
        for name, lv in rec["levels"].items():
            d = lv["release"][self.KEY]
            self.assertIn(f"| {name}, as built, solved in DOLFINx |", readme)
            self.assertIn(f"{d['median']:.2f} / {d['p95']:.2f} / {d['largest']:.2f} mm", readme)
        self.assertNotIn("no run with 2 mm cells has its mechanics", readme)


@unittest.skipUnless(has("numpy", "scipy"), "numpy or scipy absent")
class SupportDesignTests(unittest.TestCase):
    """The support layout: its rules on small shapes, then the committed records."""

    RULES = {"critical_angle_from_plate_deg": 45.0, "self_supporting_width_mm": 2.0, "slenderness_limit": 20.0,
             "block_support": {"hatch_mm": 1.5, "wall_thickness_mm": 0.2, "tooth_contact_share_of_the_wall_line": 0.25}}

    def setUp(self):
        sys.path.insert(0, str(SOURCE))
        import numpy as np
        import support_design

        self.sd, self.np = support_design, np

    def grid(self, lo, hi, pitch=0.5):
        np = self.np
        return np.meshgrid(*[np.arange(a + pitch / 2, b, pitch) for a, b in zip(lo, hi)], indexing="ij")

    def test_a_cap_is_supported_from_the_plate_and_a_closed_cavity_is_hidden(self):
        x, y, z = self.grid((-22, -22, 0), (22, 22, 42))
        tee = ((abs(x) < 10) & (abs(y) < 10) & (z < 30)) | ((abs(x) < 20) & (abs(y) < 20) & (z > 30) & (z < 40))
        rep, kind = self.sd.layout(tee, 0.5, self.RULES)
        self.assertAlmostEqual(rep["supported"]["envelope_volume_mm3"], 36000.0, delta=0.03 * 36000.0)
        self.assertEqual(rep["supported"]["envelope_landing_on_part_mm3"], 0.0)
        self.assertEqual(rep["lateral_access"]["hidden_envelope_volume_mm3"], 0.0)
        self.assertEqual(rep["bodies"]["count"], 1)
        self.assertEqual(set(self.np.unique(kind)), {0, 1})
        share = 2 * 0.2 / 1.5 - (0.2 / 1.5) ** 2
        self.assertAlmostEqual(rep["block_support"]["melted_volume_mm3"], share * rep["supported"]["envelope_volume_mm3"])
        # walls every 1.5 mm in both directions: 2 / 1.5 mm of wall line per mm2, a quarter of it in contact
        self.assertAlmostEqual(rep["block_support"]["tooth_contact_line_on_the_part_mm"],
                               0.25 * rep["supported"]["projected_area_mm2"] * 2 / 1.5)

        box = (abs(x) < 20) & (abs(y) < 20) & (z < 40)
        box &= ~((abs(x) < 10) & (abs(y) < 10) & (z > 10) & (z < 20))
        box &= ~((abs(x) < 2) & (abs(y) < 2) & (z > 15))
        rep, kind = self.sd.layout(box, 0.5, self.RULES)
        self.assertAlmostEqual(rep["supported"]["envelope_volume_mm3"], 3840.0, delta=0.03 * 3840.0)
        self.assertEqual(rep["supported"]["envelope_landing_on_plate_mm3"], 0.0)
        self.assertEqual(rep["lateral_access"]["hidden_share_of_the_envelope"], 1.0)
        self.assertEqual(set(self.np.unique(kind)), {0, 6})

    def test_a_narrow_ledge_is_left_bare_and_a_narrow_island_keeps_its_support(self):
        x, y, z = self.grid((-12, 0, 0), (12, 40, 32))
        wall = (abs(x) < 5) & (z < 30)
        wall |= (x > 0) & (x < 6.5) & (z > 20) & (z < 24)        # a ledge of 1.5 mm, under the 2 mm of the rule
        wall |= (x < 0) & (x > -9) & (z > 20) & (z < 24)         # a ledge of 4 mm
        rep, _ = self.sd.layout(wall, 0.5, self.RULES)
        self.assertEqual(rep["exemption"]["patches_left_bare"], 1)
        self.assertAlmostEqual(rep["supported"]["projected_area_mm2"], 160.0, delta=8.0)
        without = {**self.RULES, "self_supporting_width_mm": None}
        self.assertGreater(self.sd.layout(wall, 0.5, without)[0]["supported"]["projected_area_mm2"],
                           rep["supported"]["projected_area_mm2"] + 40.0)

        x, y, z = self.grid((-20, 0, 0), (20, 40, 36))
        hung = (abs(x) < 20) & (z > 30) & (z < 34)
        hung |= (abs(x) > 16) & (z < 34)
        hung |= (abs(x) < 0.75) & (z > 20) & (z < 34)            # a blade 1.5 mm thick hanging under the slab
        rep, _ = self.sd.layout(hung, 0.5, self.RULES)
        self.assertEqual(rep["exemption"]["narrow_patches_kept_as_island_starts"], 1)
        self.assertEqual(rep["exemption"]["patches_left_bare"], 0)

    def test_committed_layout_follows_its_case_and_the_orientation_screen(self):
        case = json.loads((TWIN / "params" / "support-design-case.json").read_text())
        witness = json.loads((TWIN / "params" / "support-design-witness.json").read_text())
        record = json.loads((TWIN / "params" / "support-design.json").read_text())
        rules = case["rules"]
        self.assertTrue(witness["passed"])
        self.assertLessEqual(witness["largest_relative_error"], witness["tolerance_relative"])
        digest = hashlib.sha256(json.dumps(rules, sort_keys=True).encode()).hexdigest()
        self.assertEqual(witness["rules_sha256"], digest)
        self.assertEqual(record["case_sha256"], hashlib.sha256((TWIN / "params" / "support-design-case.json").read_bytes()).hexdigest())
        self.assertFalse(any(record["gates"].values()))
        check = record["check_against_the_orientation_screen"]
        self.assertTrue(check["agrees_within_0p1_percent"])
        sup, block = record["supported"], record["block_support"]
        self.assertAlmostEqual(sup["envelope_landing_on_plate_mm3"] + sup["envelope_landing_on_part_mm3"], sup["envelope_volume_mm3"], places=3)
        self.assertLessEqual(sup["envelope_volume_mm3"], record["before_exemption"]["air_column_volume_mm3"])
        self.assertAlmostEqual(block["melted_share_of_the_envelope"], self.sd.block_fraction(rules), places=4)
        self.assertAlmostEqual(block["melted_volume_mm3"], self.sd.block_fraction(rules) * sup["envelope_volume_mm3"], delta=1.0)
        self.assertLessEqual(record["lateral_access"]["hidden_envelope_volume_mm3"], sup["envelope_volume_mm3"])
        # every support touches the part at its top; only those standing on the part touch it at their foot
        per_area = 2.0 / rules["block_support"]["hatch_mm"]
        self.assertAlmostEqual(block["wall_line_under_the_supported_surface_mm"], sup["projected_area_mm2"] * per_area, places=3)
        self.assertAlmostEqual(block["wall_line_at_the_foot_of_supports_standing_on_the_part_mm"], sup["landing_area_on_part_mm2"] * per_area, places=3)
        self.assertAlmostEqual(block["tooth_contact_line_on_the_part_mm"],
                               rules["block_support"]["tooth_contact_share_of_the_wall_line"] * block["wall_line_on_the_part_mm"], places=3)
        # every rule names where its value comes from
        for key, value in rules.items():
            if key != "block_support":
                self.assertIn(key, case["sources"], key)
        for key in rules["block_support"]:
            self.assertIn(key, case["sources"]["block_support"], key)
        # the orientation comparison holds this layout as one of its six rows, each checked against the screen
        compare = json.loads((TWIN / "params" / "support-design-orientations.json").read_text())
        self.assertEqual(compare["case_sha256"], record["case_sha256"])
        self.assertEqual(len(compare["orientations"]), 6)
        mine = compare["orientations"][compare["orientation_of_the_build_screen"]]
        self.assertAlmostEqual(mine["envelope_volume_mm3"], sup["envelope_volume_mm3"], places=3)
        self.assertAlmostEqual(mine["wall_line_on_the_part_mm"], block["wall_line_on_the_part_mm"], places=3)
        for name, row in compare["orientations"].items():
            self.assertLess(row["largest_difference_from_the_orientation_screen_before_exemption"], 1e-3, name)
            self.assertLessEqual(row["envelope_landing_on_part_mm3"], row["envelope_volume_mm3"], name)
        self.assertIn("no orientation is chosen", compare["scope"])
        # the occupancy is the one the build screen was prepared on
        build = json.loads((TWIN / "params" / "build-sim.json").read_text())
        self.assertEqual(record["occupancy_sha256"], build["levels"]["c4-l8"]["model"]["occupancy_sha256"])


class MeltPoolCheckTests(unittest.TestCase):
    """The melt-pool check of the declared heat input: its record and the analytic reference it leans on."""

    def setUp(self):
        self.record = json.loads((TWIN / "params" / "melt-pool-check.json").read_text())

    def test_record_uses_the_build_screens_values_and_the_reviewed_kernel(self):
        build = json.loads((TWIN / "params" / "build-sim-case.json").read_text())
        declared = self.record["declared"]
        self.assertEqual(self.record["build_case_sha256"], hashlib.sha256((TWIN / "params" / "build-sim-case.json").read_bytes()).hexdigest())
        self.assertEqual(declared["absorptivity"], build["process"]["absorptivity"])
        self.assertEqual(declared["laser_power_W"], build["process"]["laser_power_W"])
        self.assertEqual(declared["conductivity_W_mK"], build["material"]["conductivity_W_mK"])
        self.assertEqual(declared["plate_temperature_K"], build["plate"]["temperature_K"])
        self.assertIn("1200 mm/s", build["process"]["parameter_source"])
        # the kernel is the revision the repository's GO-MELT witness pins
        smoke = (ROOT / "benchmarks" / "go-melt" / "smoke.py").read_text()
        self.assertIn(self.record["tool"]["kernel_sha256"], smoke)
        # the runs used the driver as first committed; the record keeps that hash and says what changed since
        self.assertRegex(self.record["tool"]["driver_sha256_at_run_time"], r"^[0-9a-f]{64}$")
        self.assertIn("4e6f737a", self.record["tool"]["driver_note"])
        self.assertIn("were not rerun", self.record["tool"]["driver_note"])
        cases = TWIN / "params" / "melt-pool-cases"
        rows = (self.record["witness_against_rosenthal"] + self.record["mesh_study"] + self.record["width_against_absorptivity"])
        self.assertGreaterEqual(len({row["case"] for row in rows}), 9)
        for row in rows:
            case_file = cases / f"{row['case']}.json"
            self.assertEqual(row["case_sha256"], hashlib.sha256(case_file.read_bytes()).hexdigest(), row["case"])
            case = json.loads(case_file.read_text())
            self.assertEqual(row["block_mm"], case["block_mm"], row["case"])
            self.assertEqual(case["laser"]["power_W"], build["process"]["laser_power_W"], row["case"])
            self.assertEqual(case["start_temperature_K"], build["plate"]["temperature_K"], row["case"])
            # a track never stopped short, and never ran more than 5% past the length asked for
            overrun = row["track_length_run_mm"] / row["track_length_asked_mm"] - 1.0
            self.assertGreaterEqual(overrun, -1e-9, row["case"])
            self.assertLess(overrun, 0.05, row["case"])
            self.assertLess(case["track_start_mm"] + row["track_length_run_mm"], case["block_mm"][0], row["case"])
        self.assertTrue(self.record["tool"]["double_precision"])
        self.assertIn("gpu:0", self.record["tool"]["devices"])

    def test_checks_hold_and_the_one_moved_limit_says_so(self):
        self.assertTrue(self.record["passed"])
        for check in self.record["checks"]:
            self.assertEqual(check["passed"], check["value"] <= check["limit"], check["check"])
        moved = [c for c in self.record["checks"] if "limit_set" in c]
        self.assertEqual(len(moved), 1)
        self.assertIn("after the first reading", moved[0]["limit_set"])
        for row in self.record["witness_against_rosenthal"]:
            self.assertAlmostEqual(row["width_um"] / row["rosenthal_width_um"], 1.0, delta=0.02)
        widths = [row["width_um"] for row in self.record["mesh_study"]]
        self.assertLess(max(widths) - min(widths), 1.0)

    def test_width_grows_with_absorptivity_and_the_declared_value_is_wider_than_published(self):
        sweep = self.record["width_against_absorptivity"]
        self.assertEqual([r["absorptivity"] for r in sweep], sorted(r["absorptivity"] for r in sweep))
        self.assertEqual([r["width_um"] for r in sweep], sorted(r["width_um"] for r in sweep))
        for row in sweep:                                      # conduction with a finite spot stays near the point source
            self.assertAlmostEqual(row["width_um"] / row["rosenthal_width_um"], 1.0, delta=0.05)
        reading = self.record["reading"]
        widest_published = max(p["high_um"] for p in self.record["published_widths"])
        self.assertGreater(reading["width_at_the_declared_absorptivity_um"], widest_published)
        self.assertGreater(reading["with_latent_heat"]["width_at_the_declared_absorptivity_um"], widest_published)
        self.assertLess(reading["with_latent_heat"]["width_at_the_declared_absorptivity_um"], reading["width_at_the_declared_absorptivity_um"])
        self.assertLess(reading["absorptivity_for_the_published_widths"]["highest"], self.record["declared"]["absorptivity"])
        self.assertIn("read in the source", reading["with_latent_heat"]["source"])
        self.assertTrue(any("melt flow" in item for item in self.record["not_modelled"]))

    @unittest.skipUnless(has("numpy"), "numpy absent")
    def test_the_analytic_reference_scales_as_a_point_source_must(self):
        sys.path.insert(0, str(SOURCE))
        import melt_pool_summary as mp

        args = dict(power=350.0, speed=1.2, k=105.0, rho=2670.0, cp=900.0, t0=373.15, tm=836.15)
        width, depth = mp.rosenthal_width_depth(0.25, **args)
        self.assertAlmostEqual(depth, width / 2.0)             # a point source on a half-space melts a half-circle
        self.assertAlmostEqual(width * 1e6, 217.5, delta=1.5)
        # the same absorbed power gives the same pool: only eta x P enters
        twice = mp.rosenthal_width_depth(0.125, **{**args, "power": 700.0})[0]
        self.assertAlmostEqual(twice, width, delta=1e-9)
        self.assertLess(mp.rosenthal_width_depth(0.25, **{**args, "speed": 2.4})[0], width)


class PreparedWorkTests(unittest.TestCase):
    """The register of the parts that never ran, and the witness of the drawing tool."""

    def test_register_names_four_parts_and_only_files_that_exist(self):
        register = json.loads((TWIN / "params" / "prepared-work.json").read_text())
        parts = {part["id"]: part for part in register["parts"]}
        self.assertEqual(set(parts), {"port-flow", "fatigue", "valve-train", "drawing"})
        self.assertIn("nothing here is a result", register["scope"])
        for rule in ("contributed_measurements", "what_a_ct_request_must_require", "safety"):
            self.assertTrue((ROOT / register["rules"][rule]).exists(), rule)
        for name, part in parts.items():
            self.assertTrue(part["missing"] and part["held"] and part["first_steps_once_unblocked"], name)
            self.assertTrue(part["a_contribution_must_hold"], name)
            self.assertTrue(any("licence" in item for item in part["a_contribution_must_hold"]), name)
            self.assertTrue((ROOT / part["tool"]["witness"]).exists(), name)
            for held in part["held"]:
                self.assertTrue((ROOT / held["where"]).exists(), held["where"])
        # the count of confirmed features is the standing after the first check and the declared re-fit
        standing = json.loads((TWIN / "params" / "feature-confirmation.json").read_text())
        confirmed = standing["confirmed_by_first_check"] + standing["confirmed_by_declared_refit"]
        self.assertEqual(len(confirmed), standing["confirmed"])
        self.assertIn(f"{len(confirmed)} features confirmed", parts["drawing"]["held"][0]["what"])
        for name in confirmed:
            self.assertIn(name, parts["drawing"]["held"][0]["what"])
        # the load-case contracts it points to still have empty inputs
        contracts = json.loads((ROOT / "twins/engine-simulation-contracts/load-cases-f1.json").read_text())
        cases = {case["load_case_id"]: case for case in contracts["load_cases"]}
        for case_id in ("LC-935-PORT-COLD-FLOW", "LC-993-VALVE-DYNAMIC-CYCLE"):
            self.assertTrue(any(value is None for value in cases[case_id]["required_inputs"].values()), case_id)

    def test_drawing_witness_read_back_every_view(self):
        witness = json.loads((TWIN / "params" / "drawing-witness.json").read_text())
        self.assertTrue(witness["passed"])
        self.assertTrue(all(check["passed"] for check in witness["checks"]))
        self.assertEqual({name: view["size_mm"] for name, view in witness["views"].items()},
                         {"top": [60.0, 40.0], "front": [60.0, 20.0], "side": [40.0, 20.0]})
        self.assertIn("docs/TOOLCHAIN.md assigns the tool", witness["scope"])
        self.assertTrue(any(item.startswith("tolerance, fit and thread annotations") for item in witness["not_checked"]))
        self.assertIn("section views", witness["not_checked"])
        # hidden edges are kept on their own layer in every view
        for name, view in witness["views"].items():
            self.assertTrue(any(key.startswith("hidden:") for key in view["entities"]), name)

    def test_drawing_witness_sheet_shows_what_it_measures(self):
        # #708: every dimension shows its own measurement, legibly, from points on drawn geometry
        witness = json.loads((TWIN / "params" / "drawing-witness.json").read_text())
        sheet = witness["sheet"]
        self.assertEqual((sheet["projection"], sheet["scale"]), ("third angle", "1:1"))
        self.assertEqual(len(sheet["dimensions"]), 7)
        for dim in sheet["dimensions"]:
            self.assertAlmostEqual(dim["measured_mm"], dim["expected_mm"], places=4, msg=dim["dimension"])
            self.assertEqual(dim["displayed"], f"{dim['expected_mm']:.2f}".rstrip("0").rstrip("."), dim["dimension"])
            self.assertGreaterEqual(dim["text_height_mm"], 2.5, dim["dimension"])
            self.assertFalse(dim["text_override"], dim["dimension"])
            self.assertTrue(dim["anchored_on_geometry"], dim["dimension"])
        for tag in ("TITLE", "SCALE", "UNITS", "PROJECTION", "SCALE_STATUS", "EVIDENCE"):
            self.assertTrue(sheet["title_block"][tag], tag)
        # a witness that cannot fail proves nothing: each planted fault must be caught
        controls = [c for c in witness["checks"] if c["check"].startswith("control:")]
        self.assertEqual(len(controls), 5)
        self.assertTrue(all(c["passed"] for c in controls))
        self.assertTrue(any("times 100" in c["check"] for c in controls))
        toolchain = (ROOT / "docs" / "TOOLCHAIN.md").read_text()
        self.assertIn("| Dimensioned drawings |", toolchain)
        self.assertIn("drawing_witness.py", toolchain)

    def test_reference_sheet_draws_only_confirmed_features_as_references(self):
        # #708: the sheet of the confirmed features, read back; every value a reference fitted on a scan
        import hashlib
        import re

        record = json.loads((TWIN / "params" / "reference-sheet.json").read_text())
        standing = json.loads((TWIN / "params" / "feature-confirmation.json").read_text())
        self.assertTrue(record["passed"])
        self.assertTrue(all(check["passed"] for check in record["checks"]))
        for name, digest in record["inputs_sha256"].items():
            self.assertEqual(hashlib.sha256((TWIN / "params" / name).read_bytes()).hexdigest(), digest, name)
        confirmed = standing["confirmed_by_first_check"] + standing["confirmed_by_declared_refit"]
        self.assertEqual([f["id"] for f in record["features"]], confirmed)
        self.assertTrue(all(f["evidence"] == "fitted on a scan" for f in record["features"]))
        # each dimension shows, in parentheses, the fitted number it stands for
        by_label = {(f["group"], f["label"]): f for f in record["features"]}
        for dim in record["dimensions"]:
            self.assertEqual(dim["displayed"], dim["shows"], dim["dimension"])
            self.assertRegex(dim["displayed"], r"^\(\d+(\.\d{1,2})?\)$", dim["dimension"])
            group, rest = dim["dimension"].split(": ", 1)
            if rest.endswith(" diameter at mid-band"):
                feature = by_label[(group, rest[: -len(" diameter at mid-band")])]
                self.assertAlmostEqual(dim["expected_mm"], feature["mid_diameter_mm"], places=3, msg=dim["dimension"])
        self.assertIn("uncalibrated", record["claims"] + " ".join(c["check"] for c in record["checks"]))
        self.assertTrue(any("forgets the 2:1 scale" in c["check"] and c["passed"] for c in record["checks"]))
        self.assertTrue(any(c["check"] == "no tolerance, fit or thread anywhere on the sheet" and c["passed"]
                            for c in record["checks"]))
        image = (TWIN / "media" / record["sheet"]["image"]).read_bytes()
        self.assertEqual(hashlib.sha256(image).hexdigest(), record["sheet"]["image_sha256"])
        self.assertEqual(record["sheet"]["dxf"], "private (work directory)")
        self.assertIsNone(re.search(r"±|H7|\bM\d{1,2}\b", json.dumps(record["dimensions"])))

    def test_a_segment_is_found_only_when_collinear_pieces_cover_it(self):
        sys.path.insert(0, str(SOURCE))
        import drawing_witness as dw

        lines = [(4.0, 0.0, 4.0, 8.0), (4.0, 8.0, 4.0, 20.0), (0.0, 12.0, 30.0, 12.0)]
        self.assertTrue(dw.has_line(lines, 4, 0, 4, 20))
        self.assertTrue(dw.has_line(lines, 5, 12, 25, 12))
        self.assertFalse(dw.has_line(lines[:1], 4, 0, 4, 20))
        self.assertFalse(dw.has_line(lines, 16, 0, 16, 20))


class PublishedDataTests(unittest.TestCase):
    """The record of the published search of 2026-11-16: sources, flags, and the few numbers computed from it."""

    RECORD = ROOT / "docs" / "research" / "935-head-published-data-20261116" / "findings.json"

    def setUp(self):
        self.record = json.loads(self.RECORD.read_text())
        self.topics = self.record["topics"]

    def test_every_value_names_a_source_a_flag_and_whether_it_was_read_twice(self):
        self.assertIn("Nothing here is a measurement of the scanned head", self.record["scope"])
        sources = self.record["sources"]
        flags = set(self.record["how_it_was_read"]["flags"])
        rows = (self.topics["valve-train"]["values"] + self.topics["port-flow"]["values"]
                + self.topics["port-flow"]["method_references"] + self.topics["fatigue"]["sets"])
        self.assertGreater(len(rows), 30)
        for row in rows:
            self.assertIn(row["flag"], flags, row)
            self.assertIn("main_session", row)
            if row["source"] is None:
                self.assertTrue((ROOT / row["held_in"]).exists(), row)
            else:
                self.assertIn(row["source"], sources, row)
                self.assertTrue(row["field"], row)
        for key, source in sources.items():
            self.assertTrue(source["url"].startswith("https://"), key)
            self.assertTrue(source["title"], key)
        # a value from an abstract or a seller is never presented as read in the source
        for item in self.topics["fatigue"]["sets"]:
            if item["source"] in ("di-egidio-2023", "bahl-2026"):
                self.assertEqual(item["flag"], "abstract only")
        # every topic says what was not found, and no topic names a number for a page that was not opened
        for name, topic in self.topics.items():
            self.assertTrue(topic["not_found"], name)
            for lead in topic["leads_not_opened"]:
                self.assertNotRegex(lead, r"\d+ ?(cfm|MPa|lb|mm\b)", lead)
        self.assertIn("None is admitted as material data", self.topics["fatigue"]["standing"])

    def test_numbers_computed_from_the_forms_follow_from_the_forms(self):
        train = self.topics["valve-train"]
        values = {row["quantity"]: row["value"] for row in train["values"]}
        derived = {row["quantity"]: row["value"] for row in train["derived_here"]}
        s_in, t_in, u_in = values["inlet cam lobe S / T / U"]
        s_ex, t_ex, u_ex = values["exhaust cam lobe S / T / U"]
        lifts = derived["cam lift, inlet / exhaust (S − T)"]
        self.assertAlmostEqual(lifts[0], s_in - t_in, places=9)
        self.assertAlmostEqual(lifts[1], s_ex - t_ex, places=9)
        self.assertEqual(derived["base circle check, U − 2 T"], [0.0, 0.0])
        ratio = derived["rocker ratio implied, valve lift over cam lift, inlet / exhaust"]
        self.assertAlmostEqual(ratio[0], values["inlet valve, largest lift"] / lifts[0], places=3)
        self.assertAlmostEqual(ratio[1], values["exhaust valve, largest lift"] / lifts[1], places=3)
        opens, closes = values["inlet opens / closes"]
        self.assertEqual(derived["opening period between the stated events, inlet / exhaust"][0], 180 - opens + closes)
        factors = self.topics["port-flow"]["derived_here"][0]["value"]
        self.assertAlmostEqual(factors[0], (28 / 10) ** 0.5, places=3)
        self.assertAlmostEqual(factors[0], factors[1] * factors[2], places=2)

    def test_comparison_with_the_scan_uses_the_fitted_axes(self):
        fits = json.loads((TWIN / "params" / "feature-fits.json").read_text())
        comparison = self.topics["valve-train"]["comparison_with_the_scan"]
        rows = comparison["rows"]
        values = {row["quantity"]: row["value"] for row in self.topics["valve-train"]["values"]}
        inlet, exhaust = values["angle between valve and vertical, inlet / exhaust"]
        self.assertEqual((inlet, exhaust), (25.5, 30.25))
        between = [a["angle_deg"] for a in fits["datum_angles"] if a["between"] == ["valve_y_minus", "valve_y_plus"]][0]
        self.assertEqual(rows[0]["scan"], between)
        self.assertAlmostEqual(rows[0]["published"], inlet + exhaust, places=9)
        self.assertLess(abs(rows[0]["difference"]), 0.02)
        self.assertEqual(rows[1]["scan"], fits["group_datums"]["valve_y_minus"]["angle_to_frame_z_deg"])
        self.assertEqual(rows[2]["scan"], fits["group_datums"]["valve_y_plus"]["angle_to_frame_z_deg"])
        # each axis is off by about the difference the twin found between its two axis constructions
        for row in rows[1:3]:
            self.assertLess(abs(row["difference"]), comparison["construction_check_deg"])
        self.assertLess(rows[3]["difference"], -0.4)
        self.assertIn("does not identify the inlet", comparison["what_it_does_not_show"])
        self.assertIn("H09 stays open", comparison["what_it_does_not_show"])

    def test_the_transcribed_fatigue_table_is_whole(self):
        sets = {item["id"]: item for item in self.topics["fatigue"]["sets"]}
        rows = sets["roveda-2024-table-4"]["rows"]
        self.assertEqual(len(rows), 20)
        by_condition = {}
        for row in rows:
            by_condition.setdefault(row["condition"], []).append(row)
        self.assertEqual({name: len(group) for name, group in by_condition.items()},
                         {"as built": 6, "265 °C for 1 h": 7, "300 °C for 2 h": 7})
        for name, group in by_condition.items():
            self.assertEqual(sum(row["run_out"] for row in group), 1, name)
            failures = [row for row in group if not row["run_out"]]
            # lives rise as the stress range falls
            self.assertEqual(failures, sorted(failures, key=lambda row: -row["stress_range_MPa"]))
            self.assertEqual([row["cycles"] for row in failures], sorted(row["cycles"] for row in failures))
            self.assertEqual(min(row["stress_range_MPa"] for row in group), [row for row in group if row["run_out"]][0]["stress_range_MPa"])
        self.assertIn("stress range", sets["roveda-2024-table-4"]["stress_is"])

    def test_a_set_with_no_stated_test_temperature_is_never_called_room_temperature(self):
        sets = {item["id"]: item for item in self.topics["fatigue"]["sets"]}
        unstated = [name for name, item in sets.items() if str(item.get("conditions", {}).get("test_temperature", "")).startswith("not stated")]
        self.assertEqual(unstated, ["roveda-2024-table-4", "kramer-2025"])
        self.assertIn("temperature not stated", sets["eos-m290-sheet"]["result"]["conditions"])
        note = (self.RECORD.parent / "README.md").read_text()
        rows = [line for line in note.split("\n") if line.startswith("| [roveda-2024]") or line.startswith("| [kramer-2025]") or line.startswith("| machine maker")]
        self.assertEqual(len(rows), 3)
        for row in rows:
            self.assertIn("temperature not stated", row)
            self.assertNotIn("room temperature", row)
        summary = [line for line in note.split("\n") if line.startswith("| Fatigue |")][0]
        self.assertNotIn("room-temperature", summary)
        self.assertIn("none of which states its test temperature", summary)
        register = json.loads((TWIN / "params" / "prepared-work.json").read_text())
        fatigue = [part for part in register["parts"] if part["id"] == "fatigue"][0]
        for held in fatigue["held"]:
            if "fatigue" in held["what"]:
                self.assertNotIn("room temperature", held["what"] + held["standing"], held["what"])

    def test_the_register_points_to_the_search_and_stays_blocked(self):
        register = json.loads((TWIN / "params" / "prepared-work.json").read_text())
        search = register["published_search"]
        self.assertEqual(search["date"], self.record["date"])
        self.assertTrue((ROOT / search["note"]).exists() and (ROOT / search["record"]).exists())
        parts = {part["id"]: part for part in register["parts"]}
        for name in ("port-flow", "fatigue", "valve-train"):
            self.assertTrue(any(held["where"] == search["record"] for held in parts[name]["held"]), name)
            self.assertTrue(parts[name]["state"].startswith("blocked"), name)
        readme = (TWIN / "README.md").read_text()
        self.assertIn("It moved no part out of its blocked state.", readme)
        # the ledger row of the port flow links to the section once, however often the section is regenerated
        row = [line for line in readme.split("\n") if line.startswith("| Port CFD |")]
        self.assertEqual(len(row), 1)
        self.assertEqual(row[0].count("[prepared]("), 1)
        note = (ROOT / search["note"]).read_text()
        self.assertIn("Nothing here is a measurement of the scanned head", note.replace("\n", " "))
        for source in self.record["sources"].values():
            self.assertIn(source["url"], note)


class MediaTests(unittest.TestCase):
    def test_public_images_match_their_provenance_and_stay_small(self):
        import hashlib

        media = TWIN / "media"
        record = json.loads((media / "provenance.json").read_text())
        self.assertEqual(record["scan_sha256"], SCAN_SHA256)
        self.assertIn("#462", record["scan_licence"])
        self.assertIn("no geometry file", record["kind"])
        for name, entry in record["images"].items():
            data = (media / name).read_bytes()
            self.assertEqual(hashlib.sha256(data).hexdigest(), entry["sha256"], name)
            self.assertLess(len(data), 1 << 20, name)
        readme = (TWIN / "README.md").read_text()
        for name in record["images"]:
            self.assertIn(f"](media/{name})", readme)


class AlloyRecordTests(unittest.TestCase):
    """The committed alloy candidates, both rankings and the surveys."""

    def load(self, name):
        return json.loads((TWIN / "params" / name).read_text())

    def test_every_candidate_names_a_source_and_how_far_it_was_verified(self):
        cand = self.load("alloy-candidates.json")
        for row in cand["candidates"]:
            self.assertTrue(row["verification"] and row["method"], row["id"])
            if row["source"] != "none":
                self.assertTrue(cand["sources"][row["source"]]["url"].startswith("https://"), row["id"])
        self.assertEqual(len({r["id"] for r in cand["candidates"]}), len(cand["candidates"]))

    def test_bare_head_ranking_is_monotonic_bounded_and_reproduces_the_cad_screen(self):
        rank = self.load("alloy-thermal.json")["ranking_by_heat_rejected"]
        by_k = sorted({(r["conductivity_W_per_mK"], r["heat_W"], r["fin_efficiency"]) for r in rank})
        heats = [h for _, h, _ in by_k]
        self.assertEqual(heats, sorted(heats))
        self.assertTrue(all(0.0 < e < 1.0 for _, _, e in by_k))
        self.assertTrue(all(r["relative_imbalance"] < 0.005 for r in rank))
        cad = self.load("thermal-screen-cad.json")["level"]["energy_balance"]["chamber_inflow_W"]
        self.assertAlmostEqual(next(h for k, h, _ in by_k if k == 150.0), cad, places=2)

    def test_assembly_variants_cool_with_conductivity_and_conserve_energy(self):
        asm = self.load("assembly-thermal.json")
        case = self.load("assembly-case.json")
        self.assertFalse(asm["exploratory_single_variant"])
        self.assertEqual(set(asm["variants"]), {v["id"] for v in case["variants"]})
        solved = {c["conductivity_W_per_mK"] for c in self.load("alloy-candidates.json")["candidates"]}
        for name, variant in asm["variants"].items():
            rows = sorted(variant["by_conductivity"], key=lambda r: r["alloy_conductivity_W_per_mK"])
            self.assertGreaterEqual(len(rows), 3, name)
            self.assertLessEqual({r["alloy_conductivity_W_per_mK"] for r in rows}, solved, name)
            for zone in ("alloy", "valve_bridge"):
                peaks = [r["peak_C"][zone] for r in rows]
                self.assertEqual(peaks, sorted(peaks, reverse=True), (name, zone))
            for r in rows:
                self.assertLess(r["energy_imbalance_relative"], 1e-3)
                self.assertLess(r["heat_out_W_by_group"]["chamber_gas"], 0.0)       # gas heats the assembly
                self.assertGreater(r["heat_out_W_by_group"]["air"], 0.0)            # air cools it
                self.assertGreater(r["valve_peak_C"]["exhaust"], r["valve_peak_C"]["inlet"])
        ranking = asm["variants"][asm["ranking_variant"]]
        self.assertEqual({r["alloy_conductivity_W_per_mK"] for r in ranking["by_conductivity"]}, solved)
        self.assertEqual({r["alloy_conductivity_W_per_mK"] for r in asm["ranking_by_peak_alloy_temperature"]}, solved)
        self.assertTrue(all(n > 100 for n in asm["zone_nodes"].values()))
        self.assertIn("hypothesis", asm["claims"])
        ids = {i["id"][:3] for i in json.loads((TWIN / "hypotheses.json").read_text())["items"]}
        self.assertTrue({"H09", "H10", "H11", "H12"} <= ids)

    def test_a_calibrated_variant_carries_its_target_wall_loading_at_the_reference_conductivity(self):
        asm = self.load("assembly-thermal.json")
        reference = self.load("assembly-case.json")["reference_conductivity_W_per_mK"]
        calibrated = {name: v for name, v in asm["variants"].items() if v["calibration"]}
        self.assertTrue(calibrated)
        for name, variant in calibrated.items():
            row = next(r for r in variant["by_conductivity"] if r["alloy_conductivity_W_per_mK"] == reference)
            for group in ("chamber_gas", "hot_port"):
                target = variant["calibration"][-1][group]["target_kW_per_m2"]
                self.assertAlmostEqual(row["wall_loading_kW_per_m2"][group] / target, 1.0, delta=0.02, msg=(name, group))
                # the film the solves used is the last scaled one, not the declared start
                self.assertGreater(variant["films"][group]["coefficient_W_per_m2K"],
                                   variant["calibration"][0][group]["coefficient_W_per_m2K"])
        # an uncalibrated variant keeps its declared films: no oil film means none
        self.assertIsNone(asm["variants"]["declared"]["films"]["oil"])
        self.assertEqual(asm["variants"]["declared"]["calibration"], [])

    def test_heat_paths_conserve_energy_part_by_part_and_carry_their_loadings(self):
        rec = self.load("assembly-heat-paths.json")
        case = self.load("assembly-heat-paths-case.json")
        self.assertEqual(rec["case_file"], "params/assembly-heat-paths-case.json")
        self.assertEqual(list(rec["variants"]), [v["id"] for v in case["variants"]])
        reference = self.load("assembly-case.json")["reference_conductivity_W_per_mK"]
        for name, variant in rec["variants"].items():
            rows = variant["by_conductivity"]
            self.assertGreaterEqual(len(rows), 3, name)
            self.assertEqual([r["peak_C"]["alloy"] for r in rows], sorted((r["peak_C"]["alloy"] for r in rows), reverse=True))
            for r in rows:
                self.assertLess(r["energy_imbalance_relative"], 1e-3, r["label"])
                # each part's films and joints balance: what a joint carries is what CalculiX carried
                worst = max(abs(v) for v in r["part_balance_residual_W"].values())
                self.assertLess(worst, 0.01 * r["heat_into_the_assembly_W"], r["label"])
                self.assertGreater(r["heat_out_W_by_group"]["barrel_fins"], 0.0)
            targets = next(v for v in case["variants"] if v["id"] == name).get("calibrate_wall_loading_kW_per_m2", {})
            row = next(r for r in rows if r["alloy_conductivity_W_per_mK"] == reference)
            tolerance = case["calibration"]["tolerance_relative"]
            for group, target in targets.items():
                self.assertAlmostEqual(row["wall_loading_kW_per_m2"][group] / target, 1.0, delta=tolerance, msg=(name, group))
            if targets:
                self.assertTrue(variant["calibration"][-1]["converged"], name)
                self.assertLessEqual(len(variant["calibration"]), case["calibration"]["max_steps"])
        self.assertIsNone(rec["variants"]["declared"]["films"]["cam_housing"])
        self.assertEqual(rec["mesh"]["islands"]["islands_left"], 0)
        self.assertEqual(set(rec["joints"]) - {"other"}, set(case["joints"]["items"]))
        for name, joint in rec["joints"].items():
            if name != "other":
                self.assertTrue(0.5 < joint["area_factor"] < 0.8, name)

    def test_heat_paths_sweep_every_declared_range_and_witness_their_joints(self):
        rec = self.load("assembly-heat-paths.json")
        case = self.load("assembly-heat-paths-case.json")
        sens = rec["sensitivity"]
        self.assertEqual({i["id"] for i in sens["items"]}, {i["id"] for i in case["sensitivity"]["items"]})
        centre = next(r for r in rec["variants"][sens["variant"]]["by_conductivity"]
                      if r["alloy_conductivity_W_per_mK"] == sens["alloy_conductivity_W_per_mK"])
        self.assertEqual(sens["centre"]["peak_alloy_C"], centre["peak_C"]["alloy"])
        for item in sens["items"]:
            self.assertEqual(item["peak_alloy_C"][1], centre["peak_C"]["alloy"], item["id"])
            self.assertLess(item["energy_imbalance_relative"], 1e-3, item["id"])
        spans = [abs(i["peak_alloy_C"][2] - i["peak_alloy_C"][0]) for i in sens["items"]]
        self.assertEqual(spans, sorted(spans, reverse=True))
        # a joint at a thousand times its declared conductance is perfect contact through shared nodes
        self.assertLess(rec["perfect_contact_witness"]["max_peak_difference_C"], 1.0)
        rows = rec["joint_witness"]["rows"]
        self.assertEqual(len(rows), 12)
        for r in rows:
            if r["contact"] == "node to surface":
                self.assertLess(abs(r["relative_error"]), 0.01, r)
            else:
                self.assertLess(r["relative_error"], -0.03, r)       # why surface to surface is not used
        mesh = rec["mesh_comparison"]
        self.assertLess(mesh["finer_surface"]["surface_pitch_mm"], mesh["base"]["surface_pitch_mm"])
        self.assertGreater(mesh["finer_surface"]["tets"], mesh["base"]["tets"])
        for name in ("finer_surface", "second_mesh_same_surface"):
            self.assertEqual(set(mesh[name]["difference_from_base_C"]), set(mesh["base"]["peak_C"]))
            self.assertLess(mesh[name]["energy_imbalance_relative"], 1e-3)
        # What the README claims: a second mesh of the same surface moves no zone by 3 °C or more, and the finer
        # surface agrees within 3 °C at the base peak's zone, the bridge and the plug bosses. Its own peak sits on
        # the thin alloy edge at the inlet valve rim, which does not converge: that difference is reported, not tested.
        self.assertTrue(all(abs(d) < 3.0 for d in mesh["second_mesh_same_surface"]["difference_from_base_C"].values()))
        for zone in ("exhaust_seat", "valve_bridge", "plug_bosses"):
            self.assertLess(abs(mesh["finer_surface"]["difference_from_base_C"][zone]), 3.0, zone)
        self.assertEqual(mesh["base"]["peak_C"]["alloy"], mesh["base"]["peak_C"]["exhaust_seat"])
        self.assertEqual(set(rec["first_screen"]["peak_alloy_C_by_conductivity"]), set(rec["variants"]))
        self.assertTrue((TWIN / "media" / "heat-paths.png").stat().st_size < (1 << 20))
        self.assertIn("hypothesis", rec["claims"])
        ids = {i["id"][:3] for i in json.loads((TWIN / "hypotheses.json").read_text())["items"]}
        self.assertTrue({"H13", "H14", "H15"} <= ids)

    def test_strength_rows_name_their_source_and_the_tradeoff_selects_nothing(self):
        strength = self.load("alloy-strength.json")
        ids = {c["id"] for c in self.load("alloy-candidates.json")["candidates"]}
        for row in strength["rows"]:
            self.assertTrue(row["source"] and row["verification"] and row["condition_match"], row["id"])
            self.assertLessEqual(set(row["conductivity_rows"]), ids, row["id"])
            self.assertTrue(row["yield_MPa_by_temperature_C"], row["id"])
        trade = self.load("alloy-tradeoff.json")
        asm = self.load("assembly-thermal.json")
        self.assertEqual(trade["ranking_variant"], asm["ranking_variant"])
        self.assertEqual([r["id"] for r in trade["rows"]], [r["id"] for r in strength["rows"]])
        peaks = [r["peak_C"]["alloy"] for r in asm["variants"][asm["ranking_variant"]]["by_conductivity"]]
        for row in trade["rows"]:
            if row["peak_head_alloy_C"] is None:
                self.assertIn("no conductivity", row["hot_yield_status"])
                continue
            self.assertTrue(set(row["peak_head_alloy_C"]) <= set(peaks), row["id"])
            # every computed peak lies beyond the published strength of its alloy: nothing is extrapolated
            self.assertGreater(row["peak_head_alloy_C"][0], row["yield_MPa_published_up_to_C"], row["id"])
            self.assertIsNone(row["yield_MPa_at_the_computed_peak"], row["id"])
        self.assertIn("no alloy", trade["claims"])
        self.assertIn("never extrapolated", trade["rule"])
        # The same reading on the heat-path case (#701): which peaks fall inside a published strength range.
        paths = trade["heat_paths"]
        self.assertEqual(paths["ranking_variant"], self.load("assembly-heat-paths.json")["ranking_variant"])
        self.assertEqual([r["id"] for r in paths["rows"]], [r["id"] for r in strength["rows"]])
        inside = [r["id"] for r in paths["rows"]
                  if r["peak_head_alloy_C"] and r["peak_head_alloy_C"][0] <= r["yield_MPa_published_up_to_C"]]
        self.assertEqual(paths["inside_a_published_strength_range"], inside)
        self.assertEqual(paths["statement"].startswith("no computed peak"), not inside)
        self.assertTrue((TWIN / "media" / "alloy-ranking.png").stat().st_size < (1 << 20))

    def test_surveys_say_what_was_not_found(self):
        self.assertTrue(self.load("thermal-literature-bounds.json")["not_found"])
        machines = self.load("lpbf-machine-survey.json")
        self.assertTrue(machines["not_published_by_any_maker_read"])
        self.assertIn("not a calibration", self.load("published-993-comparison.json")["verdict"])


class SimReadyAssetTests(unittest.TestCase):
    """export_simready.py on a synthetic stage, and the committed asset records."""

    @unittest.skipUnless(has("numpy", "pxr", "trimesh"), "numpy/usd-core/trimesh absent")
    def test_asset_adds_collider_material_and_package_without_touching_geometry(self):
        import tempfile

        import trimesh
        from pxr import Sdf, Usd, UsdGeom, Vt

        sys.path.insert(0, str(SOURCE))
        import export_simready

        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            box = trimesh.creation.box(extents=(20.0, 30.0, 10.0))
            stage = Usd.Stage.CreateNew(str(tmp / "cad.usdc"))
            UsdGeom.SetStageUpAxis(stage, UsdGeom.Tokens.z)
            UsdGeom.SetStageMetersPerUnit(stage, 0.001)
            root = UsdGeom.Xform.Define(stage, "/Head935")
            stage.SetDefaultPrim(root.GetPrim())
            Usd.ModelAPI(root.GetPrim()).SetKind("component")
            root.GetPrim().SetCustomDataByKey("porscheparts:claims", "synthetic")
            mesh = UsdGeom.Mesh.Define(stage, "/Head935/BareHead")
            mesh.CreatePointsAttr(Vt.Vec3fArray.FromNumpy(box.vertices.astype("float32")))
            mesh.CreateFaceVertexCountsAttr([3] * len(box.faces))
            mesh.CreateFaceVertexIndicesAttr(Vt.IntArray.FromNumpy(box.faces.astype("int32").ravel()))
            mesh.CreateSubdivisionSchemeAttr(UsdGeom.Tokens.none)
            mesh.CreateExtentAttr([(-10, -15, -5), (10, 15, 5)])
            mesh.CreateNormalsAttr(Vt.Vec3fArray.FromNumpy(box.face_normals.astype("float32")))
            mesh.SetNormalsInterpolation(UsdGeom.Tokens.uniform)
            UsdGeom.PrimvarsAPI(mesh).CreatePrimvar("displayColor", Sdf.ValueTypeNames.Color3fArray,
                                                    UsdGeom.Tokens.constant).Set([(0.7, 0.7, 0.7)])
            stage.GetRootLayer().Save()
            box.export(tmp / "collider.stl")

            # usd-core 25 cannot resolve the preview shaders: its registry rule fires on any
            # UsdPreviewSurface and its shader discovery can raise. The validators are
            # exercised from OpenUSD 26 on; everything else is checked on both.
            import contextlib
            from unittest import mock

            legacy = Usd.GetVersion() < (0, 26, 0)
            stub = {"validators_run": 0, "findings_by_type": {}, "error_count": 0}
            with (mock.patch.object(export_simready, "findings", return_value=stub) if legacy
                  else contextlib.nullcontext()):
                export_simready.main(tmp / "cad.usdc", tmp / "collider.stl", tmp / "asset", tmp / "summary.json")
            got = json.loads((tmp / "summary.json").read_text())
            self.assertTrue(got["geometry_layer_is_source_stage"])
            self.assertTrue(got["package_reads_back_identically"])
            self.assertAlmostEqual(got["collider_volume_over_render_volume"], 1.0, places=4)
            st = got["stage"]
            self.assertEqual((st["default_prim"], st["up_axis"], st["meters_per_unit"]), ("/Head935", "Z", 0.001))
            self.assertEqual((st["collider_purpose"], st["collider_approximation"]), ("guide", "convexDecomposition"))
            self.assertTrue(st["collider_has_collision_api"])
            self.assertEqual(st["gprims_with_bound_material"], 1)
            self.assertFalse(st["rigid_body_or_mass_authored"])
            for name in ("part.usda", "part.usdz"):
                self.assertEqual(got["openusd_validation"][name]["error_count"], 0, name)
                self.assertEqual(got["openusd_validation"][name]["validators_run"] > 0, not legacy)
            package = Usd.Stage.Open(str(tmp / "asset" / "part.usdz"))
            self.assertEqual(package.GetDefaultPrim().GetCustomDataByKey("porscheparts:claims"), "synthetic")
            del package
            with self.assertRaises(SystemExit):
                export_simready.main(tmp / "cad.usdc", tmp / "collider.stl", tmp / "asset", tmp / "again.json")

    def test_committed_asset_record_is_consistent_and_claims_no_physics(self):
        params = TWIN / "params"
        asset = json.loads((params / "simready-asset.json").read_text())
        st = asset["stage"]
        self.assertTrue(asset["geometry_layer_is_source_stage"] and asset["package_reads_back_identically"])
        self.assertEqual(st["render_triangles"], json.loads((params / "usd-cad-summary.json").read_text())["surface_triangles"])
        self.assertEqual((st["up_axis"], st["meters_per_unit"], st["kilograms_per_unit"]), ("Z", 0.001, 1.0))
        self.assertTrue(st["collider_has_collision_api"])
        self.assertFalse(st["rigid_body_or_mass_authored"])
        self.assertAlmostEqual(asset["collider_volume_over_render_volume"], 1.0, delta=0.001)
        self.assertIn("no physics was run", asset["claims"])
        for name in ("part.usda", "part.usdz"):
            self.assertEqual(asset["openusd_validation"][name]["error_count"], 0)
            nvidia = json.loads((params / f"simready-validate-asset-{name[-4:]}.json").read_text())
            self.assertEqual(nvidia["stage_input"]["sha256"], asset["files"][name]["sha256"])
            severity = nvidia["stage_input"]["validation"]["issues_by_severity"]
            self.assertEqual((severity["FAILURE"], severity["ERROR"]), (0, 0))
            # The two warnings are the ones the CAD stage already carries; the asset adds none.
            self.assertEqual(sorted(r["rule"] for r in nvidia["stage_input"]["validation"]["rules_with_issues"]),
                             ["WeldChecker", "ZeroAreaFaceChecker"])
        body = json.loads((params / "v2-body-visual-check.json").read_text())
        self.assertFalse(body["strict_gate_passed"])
        self.assertTrue(body["as_built"]["watertight"])
        self.assertEqual(body["as_built"]["triangles"], st["render_triangles"])
        # The stud repair must have removed what the first reading saw.
        self.assertLess(body["readings"][-1]["top_of_the_body_mm"], body["readings"][0]["top_of_the_body_mm"] - 15.0)
        occ = json.loads((params / "occupancy-summary.json").read_text())
        self.assertGreater(sum(x.get("removed_facets_beyond_the_cylinder", 0) for x in occ["studs"]), 8000)


@unittest.skipUnless(has("numpy"), "numpy absent")
class ScorecardTests(unittest.TestCase):
    @unittest.skipUnless(has("warp", "trimesh"), "warp/trimesh absent")
    def test_warp_distances_match_analytic_cube(self):
        import numpy as np
        import trimesh

        sys.path.insert(0, str(SOURCE))
        import score_twin

        box = trimesh.creation.box(extents=(10, 10, 10))
        pts = np.array([[0, 0, 7.0], [0, 0, 5.0], [8.0, 0, 0], [0, 0, 0]])
        d = score_twin.warp_distances(pts, np.asarray(box.vertices), np.asarray(box.faces))
        np.testing.assert_allclose(d, [2.0, 0.0, 3.0, 5.0], atol=1e-5)

    def test_hardware_mask_takes_the_whole_rod_cluster_above_its_fit_height(self):
        import numpy as np

        sys.path.insert(0, str(SOURCE))
        import score_twin

        rod = {"axis": [0, 0, 1.0], "point_on_axis": [0, 0, 30.0], "base_point": [0, 0, 10.0], "radius_mm": 3.5,
               "protrusion_mm": 50.0, "radial_residual": {"rms_mm": 0.7, "max_mm": 3.0}}
        frame = {"rods": {"beyond_cam_face": [rod]}}
        cen = np.array([
            [4.0, 0, 12.0],    # within 0.8 mm of the cylinder, just above the base: hardware
            [5.5, 0, 12.0],    # a boss beside the base, below the fit height: head
            [5.5, 0, 30.0],    # a smeared shell of the stud above the fit height: hardware
            [6.6, 0, 30.0],    # outside the cluster envelope (3.5 + 3.0 + 0.05): head
            [5.5, 0, 15.9],    # still below base + 6 mm: head
        ])
        self.assertEqual(score_twin.hardware_mask(cen, frame).tolist(), [True, False, True, False, False])
        rod["protrusion_mm"] = 8.0          # too short to be accepted as a stud: nothing is removed
        self.assertFalse(score_twin.hardware_mask(cen, frame).any())

    def test_weighted_percentiles_follow_area(self):
        import numpy as np

        sys.path.insert(0, str(SOURCE))
        import score_twin

        d = np.array([0.0, 1.0])
        w = np.array([99.0, 1.0])
        self.assertEqual(score_twin.weighted_percentiles(d, w, (95,))["p95"], 0.0)


if __name__ == "__main__":
    unittest.main()
