"""Check the research layout as shipped and after relocating its USD layers."""
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
ASSEMBLY = ROOT / "twins/omniverse-engine-assembly"
MANIFEST = ASSEMBLY / "assembly-engine-v1.json"
SCENE = json.loads(MANIFEST.read_text(encoding="utf-8"))
LAYER = ROOT / SCENE["usd"]
ITEMS = [(zone, item) for zone in SCENE["zones"] for item in zone["items"]]
ASSETS = {item["usd"] for _, item in ITEMS if "usd" in item}

sys.path.insert(0, str(ASSEMBLY / "source"))
import build_engine_scene as builder
import validate_engine_scene as validator


class EngineSceneTests(unittest.TestCase):
    def test_rebuild_and_check_each_item(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            for rel in (MANIFEST.relative_to(ROOT), SCENE["bom_source"], *ASSETS):
                target = root / rel
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(ROOT / rel, target)
            path = builder.build(SCENE, root / MANIFEST.relative_to(ROOT), root / SCENE["usd"])
            self.assertEqual(path.read_bytes(), LAYER.read_bytes())
            text = path.read_text(encoding="utf-8")
            self.assertTrue(validator.check_reference_arcs(text, path)[0]["passed"])
        evidence, references = validator.check_evidence_attributes(text)
        self.assertTrue(evidence["passed"], evidence["issues"])
        self.assertEqual(evidence["items"], len(ITEMS))
        self.assertEqual(references["real_asset_prims"], sum("usd" in i for _, i in ITEMS))
        # A citation containing parentheses used to hide the item from the regex.
        damaged = text.replace("m64:sourceCitation", "missing", 1)
        self.assertFalse(validator.check_evidence_attributes(damaged)[0]["passed"])

    @unittest.skipUnless(importlib.util.find_spec("pxr"), "requires OpenUSD")
    def test_relocated_layout(self):
        from pxr import Usd, UsdGeom

        layers = {SCENE["usd"]} | ASSETS
        with tempfile.TemporaryDirectory() as temp:
            for rel in layers:
                target = Path(temp) / rel
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(ROOT / rel, target)
            path = Path(temp) / SCENE["usd"]
            if checker := shutil.which("usdchecker"):
                subprocess.run([checker, "--strict", str(path)], check=True, stdout=subprocess.PIPE)
            stage = Usd.Stage.Open(str(path))
            self.assertFalse(stage.GetCompositionErrors())
            self.assertEqual({Path(layer.realPath).resolve() for layer in stage.GetUsedLayers() if layer.realPath},
                             {(Path(temp) / rel).resolve() for rel in layers})
            self.assertEqual(UsdGeom.GetStageMetersPerUnit(stage), 0.001)
            self.assertEqual(UsdGeom.GetStageUpAxis(stage), UsdGeom.Tokens.z)
            root = stage.GetDefaultPrim()
            self.assertEqual(root.GetAttribute("m64:status").Get(), "research_layout_not_fitment")
            for zone, item in ITEMS:
                prim = root.GetChild(zone["prim"]).GetChild(item["prim"])
                self.assertEqual(prim.HasAuthoredReferences(), "usd" in item)
                if "usd" in item:
                    source = prim.GetPrimStack()[1].layer
                    self.assertEqual(Path(source.realPath).resolve(), (Path(temp) / item["usd"]).resolve())
                self.assertEqual(prim.GetAttribute("m64:assetKind").Get(), item["asset_kind"])
                self.assertEqual(prim.GetAttribute("m64:positionStatus").Get(), "layout-hypothesis-engine-local")
                self.assertEqual(prim.GetAttribute("m64:sourceCitation").Get(), item["source_citation"])
