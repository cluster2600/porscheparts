"""Cross-check the public F3 scene and its source files in the repository."""
import hashlib
import importlib.util
import json
from pathlib import Path
import unittest

STUDY = Path(__file__).resolve().parents[1] / "twins/964-chassis/cell-f3-20261216"
VISIBLE = {"Carrera2": 26, "Carrera4": 29, "C2open": 21, "C4open": 24, "ToolRelease": 19}


def read(name):
    return json.loads((STUDY / name).read_text())


def digest(name):
    return hashlib.sha256((STUDY / name).read_bytes()).hexdigest()


class SceneTest(unittest.TestCase):
    def test_source_and_media(self):
        hashes = read("provenance.json")["sha256"]
        self.assertEqual(set(hashes), {p.name for p in STUDY.glob("*.py")} |
                         {"parameters.json", "media/cell.jpg", "media/tunnel.jpg",
                          "media/driveline.jpg", "media/tools.jpg", "media/review.mp4"})
        for name, expected in hashes.items():
            self.assertEqual(digest(name), expected, name)
        stage = read("stage.json")
        self.assertEqual(digest("stage.py"), stage["source"])
        self.assertEqual(digest("F3.usdc"), stage["sha256"])
        self.assertEqual(stage["visible_meshes"], VISIBLE)
        self.assertEqual(stage["checker_warnings"], [])
        self.assertEqual(sum(g["meshes"] for g in stage["groups"].values()), 55)
        for group in stage["groups"].values():
            self.assertLess(group["max_relative_volume_error"], 0.001)
            self.assertGreater(group["min_triangle_mm2"], 0)
        self.assertIsNone(read("parameters.json")["993_interfaces"])
        self.assertFalse(read("parameters.json")["manufacturing_release"])

    @unittest.skipUnless(importlib.util.find_spec("pxr"), "OpenUSD runtime required")
    def test_select_and_move(self):
        from pxr import Usd, UsdGeom

        stage = Usd.Stage.Open(str(STUDY / "F3.usdc"))
        stage.SetEditTarget(stage.GetSessionLayer())
        self.assertEqual(str(stage.GetDefaultPrim().GetPath()), "/F3")
        self.assertEqual(UsdGeom.GetStageMetersPerUnit(stage), 0.001)
        self.assertEqual(UsdGeom.GetStageUpAxis(stage), "Z")
        self.assertEqual((stage.GetStartTimeCode(), stage.GetEndTimeCode(),
                          stage.GetTimeCodesPerSecond()), (0, 96, 24))
        choice = stage.GetDefaultPrim().GetVariantSet("configuration")
        self.assertEqual(choice.GetVariantSelection(), "Carrera2")
        self.assertEqual(set(choice.GetVariantNames()), set(VISIBLE))
        files = {"C2": "cell", "C4": "c4", "Gearshift": "drive_c2",
                 "Transmission": "drive_c4", "Services": "services", "Tooling": "tools"}
        report = read("clearance.json")
        for variant, count in VISIBLE.items():
            self.assertTrue(choice.SetVariantSelection(variant))
            meshes = [p for p in stage.Traverse() if p.IsA(UsdGeom.Mesh)]
            self.assertEqual(len(meshes), 55)
            visible = [p for p in meshes if UsdGeom.Imageable(p).ComputeVisibility() != "invisible"]
            self.assertEqual(len(visible), count)
            groups = {p.GetParent().GetName() for p in visible}
            expected = ({"C2", "Tooling"} if variant == "ToolRelease" else
                        {"C4", "Transmission", "Services"} if "4" in variant else
                        {"C2", "Gearshift", "Services"})
            self.assertEqual(groups, expected)
            self.assertEqual("Cover" in {p.GetName() for p in visible}, variant.startswith("Carrera"))
            for p in visible:
                group = p.GetParent().GetName()
                self.assertEqual(p.GetCustomDataByKey("stepSHA256"),
                                 report["sha256"][files[group] + ".step"])
                if group == "Tooling":
                    delta = report["tool_translation_mm"][p.GetName()]
                    for t in (0, 24, 72, 96):
                        mat = UsdGeom.Mesh(p).ComputeLocalToWorldTransform(t)
                        self.assertEqual(list(mat.ExtractTranslation()), [d*t/96 for d in delta])
