"""Extract per-configuration USD buffers for the CPU studio, without importing CAD again."""
from hashlib import sha256
import json
from pathlib import Path
import sys

from pxr import Usd, UsdGeom

source, output = map(Path, sys.argv[1:])
receipt = json.loads((source.parent / "stage.json").read_text())
if sha256(source.read_bytes()).hexdigest() != receipt["sha256"]:
    raise ValueError("Unreviewed stage")
stage = Usd.Stage.Open(str(source))
stage.SetEditTarget(stage.GetSessionLayer())
choice = stage.GetDefaultPrim().GetVariantSet("configuration")
data = {"stage": receipt["sha256"], "scenes": {}, "meshes": {}}
for name, count in receipt["visible_meshes"].items():
    choice.SetVariantSelection(name)
    scene = []
    for prim in stage.Traverse():
        if not prim.IsA(UsdGeom.Mesh):
            continue
        mesh = UsdGeom.Mesh(prim)
        if mesh.ComputeVisibility() == "invisible":
            continue
        key = str(prim.GetPath())
        scene.append(key)
        if key not in data["meshes"]:
            data["meshes"][key] = {
                "points": [list(v) for v in mesh.GetPointsAttr().Get()],
                "indices": list(mesh.GetFaceVertexIndicesAttr().Get()),
                "travel": list(mesh.ComputeLocalToWorldTransform(96).ExtractTranslation()),
            }
    if len(scene) != count:
        raise ValueError("Variant visibility changed")
    data["scenes"][name] = scene
output.write_text(json.dumps(data, allow_nan=False))
