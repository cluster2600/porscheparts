"""Private OpenUSD inspection of the audited meshes. Colours and lifts are illustrative."""
import argparse
import json
from pathlib import Path

import numpy as np
from pxr import Gf, Usd, UsdGeom, Vt

from insertion import fc, load_case

# Surface colour (sRGB) and Z displacement (nominal mm) for the exploded view.
DISPLAY = {
    "Drive": ("b48153", -140), "Bolt": ("728497", -60), "Carrier": ("86a5b7", 0),
    "Screw": ("949fb4", 60), "Retainer": ("44838c", 90), "Bearing": ("417579", 115),
    "Wheel": ("27799a", 222), "ClampRing": ("64869b", 302), "Lock": ("d5dadc", 338),
    "Hub": ("cc823a", 389), "Washer": ("e4a955", 420), "Nut": ("c7cfd5", 436),
    "Stud": ("73849a", 460), "Sleeve": ("dfaa61", 502), "Coupling": ("344451", 536),
    "StrapBD": ("b8c9d3", 555), "StrapAC": ("b8c9d3", 577), "Cap": ("9aafc0", 602),
}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    for key in ("inputs", "folder", "checks", "route", "output"):
        cli.add_argument(key, type=Path)
    a = cli.parse_args()
    route = json.loads(a.route.read_text())
    if route["checks_sha256"] != fc.sha256(a.checks) or route["blocked"]:
        raise ValueError("check the route first")
    a.output.mkdir(mode=0o700, parents=True, exist_ok=False)
    path = a.output/"935-components.usdc"
    stage = Usd.Stage.CreateNew(str(path))
    root = UsdGeom.Xform.Define(stage, "/Fan935").GetPrim()
    stage.SetDefaultPrim(root)
    UsdGeom.SetStageMetersPerUnit(stage, 1.)
    UsdGeom.SetStageUpAxis(stage, UsdGeom.Tokens.z)
    root.SetDocumentation("Conditional mount. Drive is an open scan. No physical fit, materials or joint.")
    root.SetCustomDataByKey("routeSha256", fc.sha256(a.route))
    meshes, counts = {}, {}
    for name, _, v, f in load_case(a.inputs, a.folder, a.checks):
        mesh = UsdGeom.Mesh.Define(stage, "/Fan935/"+name)
        points = Vt.Vec3fArray.FromNumpy(np.ascontiguousarray(v*.001, np.float32))
        mesh.CreatePointsAttr(points)
        mesh.CreateExtentAttr(UsdGeom.PointBased.ComputeExtent(points))
        mesh.CreateFaceVertexCountsAttr(Vt.IntArray.FromNumpy(np.full(len(f), 3, np.int32)))
        mesh.CreateFaceVertexIndicesAttr(Vt.IntArray.FromNumpy(np.ascontiguousarray(f.flatten(), np.int32)))
        mesh.CreateSubdivisionSchemeAttr("none")
        mesh.CreateDoubleSidedAttr(name == "Drive")
        color, lift = next(style for key, style in DISPLAY.items() if name.startswith(key))
        mesh.CreateDisplayColorAttr([Gf.Vec3f(*((n/255)**2.2 for n in bytes.fromhex(color)))])
        meshes[name] = mesh, mesh.AddTranslateOp(), lift
        counts[name] = [len(v), len(f)]
    variants = root.GetVariantSets().AddVariantSet("inspectionPose")
    for pose in ("assembled", "detail", "exploded"):
        variants.AddVariant(pose)
        variants.SetVariantSelection(pose)
        with variants.GetVariantEditContext():
            for name, (mesh, op, lift) in meshes.items():
                op.Set(Gf.Vec3d(0, 0, .001*lift if pose == "exploded" else 0))
                hidden = pose == "detail" and name in ("Drive", "Wheel")
                mesh.CreateVisibilityAttr().Set("invisible" if hidden else "inherited")
    variants.SetVariantSelection("assembled")
    stage.GetRootLayer().Save()
    check = Usd.Stage.Open(str(path), Usd.Stage.LoadAll)
    root = check.GetDefaultPrim()
    poses = root.GetVariantSets().GetVariantSet("inspectionPose")
    if (UsdGeom.GetStageMetersPerUnit(check) != 1 or UsdGeom.GetStageUpAxis(check) != "Z"
            or poses.GetVariantSelection() != "assembled" or len(root.GetChildren()) != 44):
        raise ValueError("invalid stage")
    for child in root.GetChildren():
        mesh = UsdGeom.Mesh(child)
        actual = [len(mesh.GetPointsAttr().Get()), len(mesh.GetFaceVertexCountsAttr().Get())]
        if actual != counts[child.GetName()] or mesh.GetLocalTransformation() != Gf.Matrix4d(1):
            raise ValueError("changed topology or pose")
    receipt = dict(source_sha256=fc.sha256(Path(__file__)), stage_sha256=fc.sha256(path),
                   route_sha256=fc.sha256(a.route), vertices_faces=counts,
                   variants=poses.GetVariantNames(), physical_fit=False, manufacturing_authorized=False)
    (a.output/"stage.json").write_text(json.dumps(receipt, indent=2))


if __name__ == "__main__":
    main()
