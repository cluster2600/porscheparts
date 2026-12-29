"""Offline checks for the fixed #452 R2e hypothesis. No native build or mesh."""
import json
from pathlib import Path
import runpy
import tempfile
import unittest
from unittest.mock import Mock, patch

import numpy as np

STUDY = Path(__file__).resolve().parents[1] / "twins/993-installed-cooling-f1"
AUDIT = runpy.run_path(str(STUDY / "source/audit_mesh_admission_r2e.py"))
CARD = STUDY / "study-r2e.json"
RIMS = runpy.run_path(str(STUDY / "source/audit_inlet_rims_r2e.py"))
PLANES = runpy.run_path(str(STUDY / "source/audit_cell_planes_r2e.py"))


class InstalledCoolingR2eTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.g = json.loads(CARD.read_text())["geometry"]
        cls.model = AUDIT["bind_r2e_model"](cls.g)

    def test_only_local_blend_added_to_frozen_geometry(self):
        old = json.loads((STUDY / "study-r2d.json").read_text())
        self.assertEqual(self.g, {**old["geometry"], "local_corner_blend_mm": 18})
        self.assertEqual(json.loads(CARD.read_text())["parent_revision"], old["revision"])
        self.assertEqual(AUDIT["sha256"](CARD.read_bytes()), AUDIT["CARD_SHA256"])
        program = runpy.run_path(str(AUDIT["GENERATOR"]))["program"]()
        self.assertEqual(AUDIT["sha256"](program.encode()), AUDIT["PROGRAM_SHA256"])
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            with self.assertRaisesRegex(ValueError, "fixed R2e"):
                AUDIT["run"](path, path / "unused.stl", STUDY / "study-r2d.json", path / "report.json")

    def test_cubic_transition_between_separate_midpoint_means(self):
        distance = np.array([0., 12., 18., 24., 30., 36., 40.])
        u, box, side = (np.full_like(distance, x) for x in (-3, 2, -6))
        means = []
        for width in (12, 18):
            offsets = (np.arange(24) + 0.5) * (2 * width / 24) - width
            means.append(np.mean([AUDIT["R2C"].plane_mean(u, box, side + t, width)
                                  for t in offsets], axis=0))
        low, high = means
        self.assertNotAlmostEqual(low[0], high[0])
        weights = np.array([1., 1., 27/32, 1/2, 5/32, 0., 0.])
        np.testing.assert_allclose(AUDIT["local_mean"](u, box, side, distance),
                                   (1 - weights) * low + weights * high, atol=1e-12, rtol=0)

    def test_both_corners_change_but_outside_and_rims_match(self):
        x = np.sqrt(70**2 - 45**2)
        points = np.array([[sign * (x - dx), -5 + dy, 225 + dz] for sign in (-1, 1)
                           for dx, dy, dz in [(6, 0, 0), (24, 0, 0), (0, 18, 24), (36, 0, 0), (0, 0, 44)]])
        values = self.model.constituents(points, self.g)[0]
        np.testing.assert_allclose(values["corner_distance"], [6, 24, 30, 36, 44] * 2)
        old = AUDIT["R2D"].bind_r2d_model(AUDIT["R2C"], AUDIT["R2"], AUDIT["R2"].load_base(), self.g)
        previous = old.fluid_sdf(old.constituents(points, self.g)[0]).reshape(2, -1)
        current = self.model.fluid_sdf(values).reshape(2, -1)
        np.testing.assert_allclose(current[0], current[1], atol=1e-12)
        self.assertTrue(np.all(np.abs(current[:, :2] - previous[:, :2]) > 1e-6))
        np.testing.assert_array_equal(current[:, 3:], previous[:, 3:])
        rims = AUDIT["check_rims"](self.model, self.g)
        self.assertEqual(rims["points"], 2082)
        self.assertLessEqual(rims["max_mm"], 1e-6)

    def test_retained_r2d_surface_still_fails_the_same_rule(self):
        record = json.loads((STUDY / "results/cfd/r2d-admission-20261118/audit-r2d.json").read_text())
        verdict, hard, creases = AUDIT["R2"].admission(self.model, record["analysis_surface"])
        self.assertFalse(verdict)
        self.assertEqual(hard, record["verdict"]["hard_re_entrant_length_mm"])
        self.assertEqual(creases, record["verdict"]["creases_off_constructive_junctions"])

    def test_recorded_control_and_surface_admission(self):
        folder = STUDY / "results/cfd/r2e-admission-20261220"
        control = json.loads((folder / "generation-r2d.json").read_text())
        previous = json.loads((folder.parent / "r2d-admission-20261118/generation-r2d.json").read_text())
        self.assertEqual(control["outputs"], previous["outputs"])
        generation = json.loads((folder / "generation-r2e.json").read_text())
        prep = json.loads((folder / "preparation-r2e.json").read_text())
        audit = json.loads((folder / "audit-r2e.json").read_text())
        for record in (generation, prep, audit):
            self.assertEqual(record["study"]["sha256"], AUDIT["CARD_SHA256"])
        self.assertEqual(generation["generated_sources"]["Program.cs"], AUDIT["PROGRAM_SHA256"])
        self.assertEqual(generation["program_sha256"], audit["generator"]["program_sha256"])
        self.assertEqual(generation["program_sha256"], AUDIT["PROGRAM_SHA256"])
        self.assertEqual(prep["native_surface_sha256"], generation["outputs"]["delivery-fluid-domain.stl"])
        self.assertEqual(audit["native_surface_sha256"], prep["native_surface_sha256"])
        self.assertEqual(audit["auditor_sha256"], AUDIT["sha256"](Path(AUDIT["__file__"]).read_bytes()))
        self.assertEqual(prep["source_sha256"], AUDIT["PREPARER_SHA256"])
        surface = audit["analysis_surface"]
        self.assertEqual(surface["sha256"], prep["files"]["constant/triSurface/duct.stl"])
        self.assertEqual(surface["triangles"], 918848)
        self.assertEqual(surface["triangles_with_min_angle_below_5_deg"], 0)
        self.assertTrue(AUDIT["R2"].admission(self.model, surface)[0])
        self.assertTrue(audit["verdict"]["input_admissible_for_settings_sweep"])
        self.assertFalse(audit["verdict"]["mesh_admitted"])
        self.assertFalse(audit["verdict"]["flow_solver_started"])

    def test_port_proposal_only_changes_patch_types_and_adds_pressure_history(self):
        folder = STUDY / "results/cfd/r2e-admission-20261220"
        prep = json.loads((folder / "preparation-r2e.json").read_text())
        ports = [name for name in prep["patch_triangles"] if name != "walls"]
        self.assertEqual(len(ports), 7)
        overrides = " regions {\n" + "".join(
            f"  {name} {{level (0 0); patchInfo {{type patch;}}}}\n" for name in ports) + " }"
        pressure = ('\ninletPressure {type surfaceFieldValue; libs ("libfieldFunctionObjects.so");\n'
                    'writeControl timeStep; writeInterval 1; regionType patch; name inlet; '
                    'operation areaAverage; fields (p); writeFields false;}')
        for name, anchor, extra in [
            ("snappyHexMeshDict", "refinementSurfaces {duct {level (0 0); patchInfo {type wall;}", overrides),
            ("controlDict", "name right3; operation sum; fields (phi); writeFields false;}", pressure),
        ]:
            data = (STUDY / "source-r2e/ports" / name).read_bytes()
            self.assertEqual(data.count((anchor + extra).encode()), 1)
            original = data.replace(extra.encode(), b"", 1)
            self.assertEqual(AUDIT["sha256"](original), prep["files"]["system/" + name])

    def test_port_roles_on_written_boundary(self):
        check = runpy.run_path(str(STUDY / "source/audit_port_roles_r2e.py"))["check_boundary"]
        names = ["inlet", "left1", "left2", "left3", "right1", "right2", "right3"]
        boundary = ("FoamFile {version 2.0; format ascii; class polyBoundaryMesh; object boundary;}\n"
                    "8 ( walls {type wall; inGroups 1(wall); nFaces 10; startFace 100;}\n"
                    + "".join(f"{p} {{type patch; nFaces 1; startFace {110+i};}}\n"
                              for i, p in enumerate(names)) + ")")
        check(boundary)
        for old, new in [
            ("type patch;", "type wall; inGroups 1(wall);"), ("type patch;", "type patch; inGroups 1(wall);"),
            ("type wall;", "type patch;"), ("right3", "left2"), ("right3", "outer"),
            ("nFaces 1;", "nFaces 0;"), ("8 (", "7 ("), ("startFace 110", "startFace 111"),
            ("format ascii", "format binary"), ("type patch;", "type wall; type patch;"),
        ]:
            with self.subTest(change=(old, new)), self.assertRaises(ValueError):
                check(boundary.replace(old, new, 1))

    def test_mesh_trials_fail_extended_checks_even_with_zero_exits(self):
        folder = STUDY / "results/cfd/r2e-admission-20261220"
        base = AUDIT["R2"].load_base()
        digest = AUDIT["sha256"]
        expected_ports = set(json.loads((folder / "preparation-r2e.json").read_text())["patch_triangles"])
        first, second, third = [json.loads((folder / f"mesh-{i}.json").read_text()) for i in (1, 2, 3)]
        self.assertEqual(first["changed_input_sha256"], {})
        self.assertEqual(second["changed_input_sha256"], {
            "system/snappyHexMeshDict": digest((folder / "inlet-snappyHexMeshDict").read_bytes())})
        aligned = (folder / "aligned-blockMeshDict").read_bytes()
        self.assertEqual(third["changed_input_sha256"], {"system/blockMeshDict": digest(aligned)})
        self.assertEqual(aligned.count(b" -0.212 "), 4)
        self.assertEqual(aligned.count(b" 0.318 "), 4)
        original = aligned.replace(b" -0.212 ", b" -0.21 ").replace(b" 0.318 ", b" 0.32 ")
        prep = json.loads((folder / "preparation-r2e.json").read_text())
        self.assertEqual(digest(original), prep["files"]["system/blockMeshDict"])
        self.assertEqual(third["plan_revision"], "f4c12ca448b7640dcd1ad529c927e707e47ab8dc")
        self.assertEqual(third["inlet_rims"]["inner"], [96497])
        self.assertEqual(third["inlet_rims"]["outer"], [])
        self.assertEqual(third["inlet_rims"]["off_rim_count"], 2)
        self.assertEqual([cell["cell"] for cell in third["concave_cells"]], [21517, 21544, 96497])
        self.assertEqual(third["extended"]["concave_cells"], len(third["concave_cells"]))
        fourth = json.loads((folder / "mesh-4.json").read_text())
        self.assertEqual(fourth["plan_revision"], "0042547681f76644a061c31c62086d764a1e91dd")
        self.assertEqual(fourth["plan_sha256"], digest((folder / "Z-SHIFT.md").read_bytes()))
        shifted = aligned.replace(b" 0.005)", b" 0.0025)").replace(b" 0.325)", b" 0.3225)")
        self.assertEqual((folder / "shifted-z-blockMeshDict").read_bytes(), shifted)
        ports = STUDY / "source-r2e/ports"
        self.assertEqual(fourth["changed_input_sha256"], {
            "system/blockMeshDict": digest(shifted),
            "system/snappyHexMeshDict": digest((ports / "snappyHexMeshDict").read_bytes()),
            "system/controlDict": digest((ports / "controlDict").read_bytes())})
        self.assertTrue(fourth["boundary_roles_verified"])
        self.assertEqual(fourth["patch_types"], {p: "wall" if p == "walls" else "patch" for p in expected_ports})
        replay = fourth["plane_replay"]
        rejected = [432, 866, 1300, 227121, 237055, 237078]
        self.assertEqual([c["cell"] for c in fourth["concave_cells"]], rejected)
        self.assertEqual(fourth["extended"]["concave_cells"], len(rejected))
        self.assertEqual(fourth["inlet_rims"]["inner"], [227121])
        self.assertEqual(replay["violations"], len(replay["directed_pairs"]))
        self.assertEqual([p[0] for p in replay["directed_pairs"]], [c for c in rejected for _ in range(2)])
        self.assertTrue(all(p[3] > 1e-6 for p in replay["directed_pairs"]))
        receipts = {**RIMS["RECEIPTS"], 4: "2fcf73cc90f13b8643f413bc460fce1ba13f8bb978da9788c7e28df824b8cb97"}
        for i, trial in enumerate((first, second, third, fourth), 1):
            self.assertEqual(trial["tools_sha256"], first["tools_sha256"])
            self.assertEqual(trial["image"], first["image"])
            self.assertEqual(digest((folder / f"mesh-{i}.json").read_bytes()), receipts[i])
            self.assertEqual(trial["input_manifest_sha256"], digest((folder / "preparation-r2e.json").read_bytes()))
            self.assertEqual(trial["surface_audit_sha256"], digest((folder / "audit-r2e.json").read_bytes()))
            self.assertEqual(trial["exit_codes"], dict(block=0, snappy=0, standard=0, extended=0))
            self.assertEqual(set(trial["patch_faces"]), expected_ports)
            self.assertGreater(min(trial["patch_faces"].values()), 0)
            for mode, verdict in (("standard", "Mesh OK."), ("extended", "Failed 1 mesh checks.")):
                log = folder / f"mesh-{i}-{mode}.txt"
                self.assertEqual(trial["checks"][mode], dict(verdict=verdict, excerpt_sha256=digest(log.read_bytes())))
                text = log.read_text()
                self.assertTrue(text.rstrip().endswith(verdict + "\n\nEnd"))
                self.assertIn("Number of regions: 1 (OK).", text)
                metrics = base.parse_check_log(text)
                self.assertEqual(metrics["cells"], trial["extended"]["cells"])
                if mode == "extended":
                    self.assertIn("Enabling all geometry checks.", text)
                    self.assertIn("Enabling all (cell, face, edge, point) topology checks.", text)
                    self.assertEqual(metrics["failed_checks"], 1)
                    for key, value in metrics.items():
                        if key != "build":  # Log excerpts omit the runtime header.
                            self.assertEqual(value, trial["extended"][key])
            self.assertFalse(trial["mesh_admitted"])
            self.assertFalse(trial["flow_solver_started"])
            self.assertFalse(trial["mesh_independence_demonstrated"])
        self.assertEqual(len(first["concave_cells"]), first["extended"]["concave_cells"])
        self.assertGreater(min(c["corner_distance_lower_bound_mm"] for c in first["concave_cells"]), 184)
        groups = second["concave_cell_groups"]
        self.assertEqual(sum(second["cells_per_level"]), second["extended"]["cells"])
        self.assertEqual(sum(g["cells"] for g in groups), second["extended"]["concave_cells"])
        self.assertEqual(sum(g["cells"] for g in groups if g["adjacent_to_level_change"]), 1302)

    def test_rim_contact_needs_a_shared_edge_even_for_neighbour_cells(self):
        # The internal face closes on the inner rim. Cell 3 shares just a point.
        faces = [[0, 5, 1], [0, 1, 4], [2, 3, 5], [1, 6, 7], [1, 0, 8], [3, 2, 9]]
        points = [(70, -192, 180), (0, -192, 250), (129, -188, 180), (0, -192, 306)]
        result = RIMS["classify"](faces, points, {"walls": range(1, 4), "inlet": range(4, 6)},
                                  [0, 0, 2, 3, 4, 2], [1], {0, 1, 2, 3}, self.g)
        self.assertEqual(result, {"inner": [0, 1], "outer": [2], "off_rim_count": 1, "max_rim_error_mm": 5})

    def test_retained_plane_replay_matches_native_cell_counts(self):
        folder = STUDY / "results/cfd/r2e-admission-20261220"
        saved = json.loads((folder / "plane-replay.json").read_text())
        for trial in ("1", "2", "3"):
            mesh = json.loads((folder / f"mesh-{trial}.json").read_text())
            row = saved[trial]
            self.assertEqual(row["cells"], mesh["extended"]["cells"])
            self.assertEqual(row["near_planar"], 0)
            self.assertEqual(row["beyond_band"], mesh["extended"]["concave_cells"])
        self.assertEqual(saved["2"]["coarse_transition_beyond"], 1302)
        pairs = saved["3"]["directed_pairs"]
        self.assertEqual(len(pairs), 6)
        self.assertEqual({p[0] for p in pairs}, {21517, 21544, 96497})
        self.assertEqual({p[1] for p in pairs if p[0] == 96497}, {775385})
        self.assertTrue(all(dot > 1e-6 and mm > 0 for _, _, _, dot, mm in pairs))

    def test_area_weighted_face_centre_and_orientation(self):
        # Trapezoid with bases 4 and 2, height 3. Its vertex mean is not its centroid.
        points = np.array([[0, 0, 0], [4, 0, 0], [3, 3, 0], [1, 3, 0]], dtype=float)
        centres, normals = PLANES["geometry"](points, [[0, 1, 2, 3], [3, 2, 1, 0], [0, 1, 2]])
        np.testing.assert_allclose(centres, [[2, 4 / 3, 0], [2, 4 / 3, 0], [7 / 3, 1, 0]])
        np.testing.assert_allclose(normals, [[0, 0, 1], [0, 0, -1], [0, 0, 1]])

    def test_outward_normals_and_two_sided_coplanar_failure(self):
        # Two adjacent unit cubes. Split the outer end of the second into two triangles.
        points = np.array([(x, y, z) for x in range(3) for y in range(2) for z in range(2)], float)
        faces = [[4, 6, 7, 5], [0, 1, 3, 2], [8, 10, 11], [8, 11, 9]]
        owner = [0, 0, 1, 1]
        for cell in range(2):
            for side in ([0, 4, 5, 1], [2, 3, 7, 6], [0, 2, 6, 4], [1, 5, 7, 3]):
                faces.append([4 * cell + x for x in side])
                owner.append(cell)
        total, pairs = PLANES["violations"](points, faces, np.array(owner), np.array([1]))
        self.assertEqual(total, 6 * 5 + 7 * 6)
        self.assertEqual(pairs, [(1, 2, 3, 0., 0.), (1, 3, 2, 0., 0.)])
        with self.assertRaisesRegex(ValueError, "native"):
            PLANES["groups"](pairs, {0})
        self.assertEqual(PLANES["groups"](pairs, {1}), ({1}, set()))

    def test_largest_dot_classifies_each_failed_cell_once(self):
        pairs = [(7, 1, 2, -0.5e-6, 0.), (8, 2, 1, 1e-6, 0.), (7, 1, 3, 0.05, 0.)]
        self.assertEqual(PLANES["groups"](pairs, {7, 8}), ({8}, {7}))

    def test_rim_audit_passes_verified_geometry_to_classifier(self):
        with tempfile.TemporaryDirectory() as folder:
            mesh = Path(folder)
            (mesh / "boundary").write_text(
                "walls { nFaces 2; startFace 0; } inlet { nFaces 2; startFace 2; }")
            reader = Mock()
            reader.read_vectors.return_value = np.array(
                [[.07, -.192, .18], [0, -.192, .25], [.126, -.192, .18], [0, -.192, .306]])
            reader.read_faces.return_value = [[0, 1, 4], [2, 3, 5], [1, 0, 6], [3, 2, 7]]
            labels = {"owner": [0, 1, 2, 3], "concaveCells": [0, 1]}
            reader.read_label_list.side_effect = lambda path: labels.get(path.name, [])
            receipt = {"extended": {"concave_cells": 2}}
            audit = RIMS["audit"]
            with patch.dict(audit.__globals__, checked_inputs=lambda *_: (reader, receipt, self.g)):
                result = audit(mesh, 1)
            self.assertEqual(result["inner"], [0])
            self.assertEqual(result["outer"], [1])

    def test_substituted_mesh_is_refused_before_parsing(self):
        with tempfile.TemporaryDirectory() as folder:
            mesh = Path(folder)
            (mesh / "boundary").write_text("wrong mesh")
            with self.assertRaisesRegex(ValueError, "boundary"):
                RIMS["audit"](mesh, 1)
            with self.assertRaisesRegex(ValueError, "boundary"):
                PLANES["audit"](mesh, 1)
