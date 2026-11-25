"""Tests of the whole-body B-rep record of the 935 head twin (#695).

The committed record is judged again from its own numbers against the
acceptance fixed before the attempt; the builder runs on a small synthetic
solid when OCCT is installed. The private scan, the v2 body and the STEP never
reach CI.
"""

import importlib.util
import json
import re
import sys
import tempfile
import unittest
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TWIN = ROOT / "twins" / "935-cylinder-head-cad-twin"
PARAMS = TWIN / "params"
SOURCE = TWIN / "source"
sys.path.insert(0, str(SOURCE))


def has(*mods):
    return all(importlib.util.find_spec(m) is not None for m in mods)


def load(name):
    return json.loads((PARAMS / name).read_text())


class AcceptanceTests(unittest.TestCase):
    def test_acceptance_fixes_every_tolerance_the_record_uses(self):
        import brep_record

        acc = load("brep-acceptance.json")
        tol = acc["scorecard"]["the_brep_may_be_worse_than_the_reference_by_at_most"]
        for key in brep_record.METRICS:
            self.assertIn(key, tol)
            self.assertGreater(tol[key], 0)
        self.assertIn("share_within_0.2_mm_in_each_zone_deck_fin_cam", tol)
        self.assertEqual(tol["scan_to_twin_share_within_0.2_mm"], 0.005)
        self.assertEqual(acc["reference_body"]["label"], "v2-loft-s025")
        ref = load("scorecard-v2-loft-s025.json")
        self.assertEqual(acc["reference_body"]["surface_sha256"], ref["twin_surface_sha256"])
        for key in ("brepcheck", "one_solid", "closed", "volume", "step_round_trip", "not_a_triangle_copy"):
            self.assertIn(key, acc["validity"])


class RecordTests(unittest.TestCase):
    def setUp(self):
        self.acc = load("brep-acceptance.json")
        self.ref = load("scorecard-v2-loft-s025.json")
        self.rec = load("brep-body.json")

    def test_every_attempt_was_built_after_the_acceptance_was_committed(self):
        committed = datetime.fromisoformat(self.rec["acceptance"]["committed"])
        self.assertRegex(self.rec["acceptance"]["commit"], r"^[0-9a-f]{40}$")
        self.assertGreaterEqual(len(self.rec["attempts"]), 1)
        for run in self.rec["attempts"]:
            started = datetime.fromisoformat(run["build"]["started_utc"])
            self.assertGreater(started, committed, run["attempt"])
            self.assertTrue(run["built_after_acceptance"])

    def test_control_decides_which_reference_judges(self):
        import brep_record

        rescore = load("scorecard-v2-loft-s025-rescore.json")
        ctl = brep_record.control(self.ref, rescore)
        self.assertEqual(ctl, self.rec["reference"]["control_result"])
        self.assertTrue(ctl["same_surface"])
        self.assertEqual(rescore["twin_surface_sha256"], self.acc["reference_body"]["surface_sha256"])
        moved = json.loads(json.dumps(rescore))
        moved["scan_to_twin"]["area_share_within_mm"]["0.2"] += 0.001
        self.assertEqual(brep_record.control(self.ref, moved)["reference_used"], "re-scored")

    def test_verdicts_follow_from_the_numbers(self):
        import brep_record

        vol = self.acc["reference_body"]["volume_mm3"]
        rescore = load("scorecard-v2-loft-s025-rescore.json")
        ref = self.ref if brep_record.control(self.ref, rescore)["reference_used"] == "committed" else rescore
        for run in self.rec["attempts"]:
            card = run.get("scorecard")
            new = json.loads((TWIN / card).read_text()) if card else None
            ev = brep_record.evaluate(self.acc, ref, new, run["build"], run.get("export"), vol)
            self.assertEqual(ev, run["evaluation"], run["attempt"])
        last = self.rec["attempts"][-1]
        self.assertEqual(self.rec["verdict"]["attempt"], last["attempt"])
        self.assertEqual(self.rec["verdict"]["accepted"], last["evaluation"]["accepted"])
        self.assertEqual(self.rec["verdict"]["failed_items"], last["evaluation"]["failed"])

    def test_a_negative_result_names_what_failed_and_what_could_not_run(self):
        verdict = self.rec["verdict"]
        last = self.rec["attempts"][-1]
        if verdict["accepted"]:
            self.assertEqual(verdict["failed_items"], [])
            self.assertEqual(verdict["not_executed_items"], [])
            return
        self.assertTrue(verdict["failed_items"] or verdict["not_executed_items"])
        for item in verdict["failed_items"]:
            group, key = item.split(":", 1)
            if group == "validity":
                row = last["evaluation"]["validity"][key]
                self.assertFalse(row["passed"])
                self.assertIn("value", row)
        if any(i.startswith("scorecard:") for i in verdict["not_executed_items"]):
            why = verdict["why_not_executed"]
            self.assertIsNotNone(why)
            rule = self.acc["scorecard"]["tessellation"]
            self.assertIn("at most 0.01 mm", rule)
            self.assertIn("at most 0.1 rad", rule)
            self.assertEqual(why["most_lenient_admitted_setting"], [0.01, 0.1])
            by_kind = why["estimated_triangles_by_kind"]
            self.assertLessEqual(abs(why["estimated_triangles"] - sum(by_kind.values())), len(by_kind))
            probe = last["tessellation_probe"]
            admitted = [x for x in probe["settings"] if x["admitted_by_acceptance"]]
            self.assertEqual(len(admitted), 1)
            self.assertEqual(admitted[0]["estimated_triangles"], why["estimated_triangles"])

    def test_scored_attempts_point_at_their_own_tessellation(self):
        for run in self.rec["attempts"]:
            card = run.get("scorecard")
            if not card:
                continue
            s = json.loads((TWIN / card).read_text())
            self.assertEqual(s["twin_surface_sha256"], run["build"]["tessellation"]["sha256"])
            self.assertEqual(s["twin_triangles"], run["build"]["tessellation"]["triangles"])
            self.assertLessEqual(run["build"]["tessellation"]["linear_deflection_mm"], 0.01)
            self.assertLessEqual(run["build"]["tessellation"]["angular_deflection_rad"], 0.1)

    def test_the_step_is_private_and_only_its_hash_is_committed(self):
        for run in self.rec["attempts"]:
            exp = run.get("export")
            if exp:
                self.assertRegex(exp["step"]["sha256"], r"^[0-9a-f]{64}$")
        for p in TWIN.rglob("*"):
            self.assertNotIn(p.suffix.lower(), {".step", ".stp", ".stl", ".brep", ".bin", ".npy", ".npz"}, p)

    def test_differing_regions_are_listed_for_a_scored_attempt(self):
        for run in self.rec["attempts"]:
            cmp = run.get("comparison")
            if not cmp:
                continue
            cl = cmp["clusters"]
            self.assertLessEqual(len(cl["listed"]), 30)
            areas = [r["area_mm2"] for r in cl["listed"]]
            self.assertEqual(areas, sorted(areas, reverse=True))
            self.assertTrue(all(a >= 1.0 for a in areas))
            self.assertIn("all", cmp["by_zone_and_class"])
            ev = cmp["evidence_classes"]
            self.assertEqual(sum(ev["faces"].values()), run["build"]["faces"]["total"])

    def test_readme_cites_the_record(self):
        text = (TWIN / "README.md").read_text()
        self.assertIn("params/brep-body.json", text)
        self.assertIn("params/brep-acceptance.json", text)


def synthetic_body(tmp):
    """Two ruled bands between three rings of different vertex counts, closed by fans."""

    import numpy as np

    def ring(n, r, z, phase):
        t = phase + 2 * np.pi * np.arange(n) / n
        return np.column_stack((r * np.cos(t), r * (0.8 + 0.1 * np.sin(3 * t)) * np.sin(t), np.full(n, z)))

    rings = [ring(40, 10.0, 0.0, 0.0), ring(33, 9.0, 1.0, 0.05), ring(27, 8.5, 2.0, 0.11)]
    v = np.vstack(rings + [np.array([[0.0, 0.0, 0.0], [0.0, 0.0, 2.0]])])
    off = np.cumsum([0] + [len(r) for r in rings])
    faces = []
    for k in range(2):
        a, b = rings[k], rings[k + 1]
        n, m = len(a), len(b)
        ta = np.unwrap(np.arctan2(a[:, 1], a[:, 0]))
        tb = np.unwrap(np.arctan2(b[:, 1], b[:, 0]))
        ta, tb = ta - ta[0], tb - ta[0]
        i = j = 0
        while i < n or j < m:
            na = ta[i + 1] if i + 1 < n else 2 * np.pi
            nb = tb[j + 1] if j + 1 < m else tb[0] + 2 * np.pi
            if (na <= nb and i < n) or j >= m:
                faces.append((off[k] + i % n, off[k] + (i + 1) % n, off[k + 1] + j % m))
                i += 1
            else:
                faces.append((off[k] + i % n, off[k + 1] + (j + 1) % m, off[k + 1] + j % m))
                j += 1
    c0, c1 = len(v) - 2, len(v) - 1
    for i in range(40):
        faces.append((c0, off[0] + (i + 1) % 40, off[0] + i))
    for i in range(27):
        faces.append((c1, off[2] + i, off[2] + (i + 1) % 27))
    f = np.array(faces, dtype=np.int64)
    path = Path(tmp) / "synthetic.npz"
    np.savez(path, v=v, f=f)
    t = v[f]
    vol = float(np.einsum("ij,ij->i", t[:, 0], np.cross(t[:, 1], t[:, 2])).sum() / 6.0)
    return path, vol


@unittest.skipUnless(has("numpy", "scipy", "shapely"), "numpy, scipy or shapely absent")
class StripTests(unittest.TestCase):
    def test_longest_increasing_subsequence_and_forced_ruling(self):
        import numpy as np
        import brep_body

        y = [0.1, 0.5, 0.2, 0.3, 0.9, 0.4, 0.6]
        keep = brep_body.lis_strict(y)
        self.assertEqual([y[i] for i in keep], [0.1, 0.2, 0.3, 0.4, 0.6])
        x = np.array([0.0, 1.0, 2.0, 3.0, 4.0])
        yy = np.array([0.0, 2.5, 1.5, 3.0, 4.0])
        xs, ys = brep_body.force_point(x, yy, 2.0, 2.0)
        self.assertTrue(np.all(np.diff(xs) > 0) and np.all(np.diff(ys) > 0))
        self.assertIn(2.0, xs)

    def test_ruling_map_of_two_offset_loops_is_monotone(self):
        import numpy as np
        import brep_body

        t1 = 2 * np.pi * np.arange(50) / 50
        t2 = 0.3 + 2 * np.pi * np.arange(37) / 37
        bp = np.column_stack((10 * np.cos(t1), 7 * np.sin(t1), np.zeros(50)))
        tp = np.column_stack((9 * np.cos(t2), 6.5 * np.sin(t2), np.full(37, 0.25)))
        i0, x, y, La, Lb = brep_body.ruling_map(bp, tp)
        self.assertEqual((x[0], y[0]), (0.0, 0.0))
        self.assertAlmostEqual(x[-1], La)
        self.assertAlmostEqual(y[-1], Lb)
        self.assertTrue(np.all(np.diff(x) > 0) and np.all(np.diff(y) > 0))
        self.assertGreater(len(x), 60)

    def test_slicing_keeps_the_surface_and_cuts_at_every_level(self):
        import numpy as np
        import brep_body

        v = np.array([[0.0, 0, 0], [1, 0, 0], [0, 0, 1.0]])
        f = np.array([[0, 1, 2]])
        v2, f2, n = brep_body.slice_walls(v, f, np.array([0.0, 0.25, 0.5, 1.0]))
        self.assertEqual(n, 1)
        t = v2[f2]
        area = 0.5 * np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1)
        self.assertAlmostEqual(area.sum(), 0.5, places=12)
        self.assertTrue(np.allclose(v2[:, 1], 0.0))
        for tri in t:
            zs = np.unique(np.round(tri[:, 2], 9))
            self.assertTrue(set(zs) <= {0.0, 0.25, 0.5, 1.0})
            self.assertLessEqual(zs.max() - zs.min(), 0.5 + 1e-12)

    def test_synthetic_bands_group_into_two_caps_and_two_strips(self):
        import numpy as np
        import brep_body

        with tempfile.TemporaryDirectory() as tmp:
            path, _ = synthetic_body(tmp)
            d = np.load(path)
            v, f = d["v"], d["f"]
        levels = brep_body.section_levels(v, f)
        self.assertEqual(list(np.round(levels, 9)), [0.0, 1.0, 2.0])
        comp, horiz, _, tw, _ = brep_body.group_triangles(v, f, levels)
        a, b = brep_body.half_edges(f)
        groups = {int(g): np.flatnonzero(comp == g) for g in np.unique(comp)}
        caps = [g for g, t in groups.items() if horiz[t[0]]]
        walls = [g for g, t in groups.items() if not horiz[t[0]]]
        self.assertEqual((len(caps), len(walls)), (2, 2))
        for g in walls:
            st, why = brep_body.strip_of(groups[g], g, f, v, a, b, tw, comp)
            self.assertIsNone(why)
            self.assertEqual(len(st["bottom"]) + len(st["top"]), len(groups[g]))
            halves = brep_body.strip_halves(st, v)
            self.assertEqual(len(halves), 2)
            self.assertEqual(halves[0]["bv"][-1], halves[1]["bv"][0])
            self.assertEqual(halves[1]["tv"][-1], halves[0]["tv"][0])


@unittest.skipUnless(has("numpy", "scipy", "shapely", "OCP"), "numpy, scipy, shapely or OCP absent")
class BuildTests(unittest.TestCase):
    def test_synthetic_solid_becomes_one_valid_brep_with_its_volume(self):
        import brep_body

        with tempfile.TemporaryDirectory() as tmp:
            path, vol = synthetic_body(tmp)
            out = Path(tmp) / "out"
            brep_body.build(path, out)
            brep_body.check(out)
            brep_body.tessellate(out)
            s = json.loads((out / "brep-body-build.json").read_text())
            self.assertTrue(s["check"]["brepcheck_valid"], s["check"]["brepcheck_problems"])
            self.assertEqual(s["check"]["solids"], 1)
            self.assertEqual(s["check"]["edges_with_one_face"], 0)
            self.assertEqual(s["faces"], {"total": 6, "planar_caps": 2, "ruled_strip_halves": 4,
                                          "ruled_segments": 0, "planar_polygons": 0,
                                          "planar_triangles": 0, "cap_loops": 2})
            self.assertAlmostEqual(s["check"]["volume_mm3"], vol, delta=0.005 * vol)
            self.assertAlmostEqual(s["tessellation"]["volume_mm3"], s["check"]["volume_mm3"], delta=0.001 * vol)
            self.assertTrue(re.fullmatch(r"[0-9a-f]{64}", s["tessellation"]["sha256"]))
            import numpy as np

            np.save(out / "tags.npy", np.array([0, 1, 0, 1, 0, 0], dtype=np.int8))
            rec = brep_body.export(out, out / "tags.npy")
            self.assertEqual(rec["read_back"], {"solids": 1, "faces": 6, "brepcheck_valid": True})
            self.assertEqual(rec["classes"], {"observed": 4, "inferred_closure": 2})
            # the class is in the file as each face's name and as the declared colour
            step = rec["classes_in_step"]
            self.assertTrue(step["passed"], step)
            self.assertEqual(step["faces_named"], {"observed": 4, "inferred_closure": 2})
            hyp = json.loads((TWIN / "hypotheses.json").read_text())["display_colours"]
            for k in ("observed", "inferred_closure"):
                self.assertIn([round(c, 3) for c in hyp[k]], step["colours_rgb"])

    def test_validity_finds_a_missing_and_a_reversed_face(self):
        import brep_body
        import brep_validity
        from OCP.BinTools import BinTools
        from OCP.BRep import BRep_Builder
        from OCP.TopoDS import TopoDS_Shell, TopoDS_Solid

        with tempfile.TemporaryDirectory() as tmp:
            path, _ = synthetic_body(tmp)
            out = Path(tmp) / "out"
            brep_body.build(path, out)
            r = brep_validity.main(out)
            self.assertEqual((r["root_shape_type"], r["solids"], r["faces"]), ("TopAbs_SOLID", 1, 6))
            areas = json.loads((out / "brep-body-build.json").read_text())["area_by_face_kind"]
            self.assertEqual(areas["faces"], {"cap": 2, "strip": 4, "triangle": 0, "segment": 0, "planar": 0})
            self.assertEqual(areas["share"]["triangle"], 0.0)
            self.assertAlmostEqual(areas["share"]["cap"] + areas["share"]["strip"], 1.0, places=4)
            self.assertEqual(areas["faces_with_negative_area"]["cap"], 0)
            self.assertEqual(areas["against_v2_triangles"]["differing"]["cap"], 0)
            self.assertTrue(areas["against_v2_triangles"]["strips_compared_whole"])
            self.assertEqual(r["free_edges_in_closed_wires"] + r["free_edges_in_open_wires"], 0)
            self.assertEqual(r["shell_bad_edges_same_direction_twice"], 0)
            _, faces = brep_body.read_shape(out)
            (out / "brep-body-face-kinds.npy").unlink()      # the perturbed shapes no longer match the face table
            for mode in ("drop", "flip"):
                bb, sh, so = BRep_Builder(), TopoDS_Shell(), TopoDS_Solid()
                bb.MakeShell(sh)
                for i, fc in enumerate(faces):
                    if i == 0 and mode == "drop":
                        continue
                    bb.Add(sh, fc.Reversed() if i == 0 else fc)
                bb.MakeSolid(so)
                bb.Add(so, sh)
                BinTools.Write_s(so, str(out / "brep-body.bin"))
                r = brep_validity.main(out)
                if mode == "drop":
                    self.assertGreater(r["free_edges_in_closed_wires"] + r["free_edges_in_open_wires"], 0)
                else:
                    self.assertGreater(r["shell_bad_edges_same_direction_twice"], 0)


if __name__ == "__main__":
    unittest.main()
