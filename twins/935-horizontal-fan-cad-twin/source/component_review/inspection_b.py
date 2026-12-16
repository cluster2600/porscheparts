"""Publish only the separate private inspection model after checking the B receipts."""
import argparse
import json
from pathlib import Path

import numpy as np
from pxr import Gf, Usd, UsdGeom, Vt

from assemble import solid
from spin import digest, ingredients


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    for key in ("base","trial","output"):
        cli.add_argument(key,type=Path)
    a = cli.parse_args()
    original = a.base/"scene/935-components.usdc"
    if digest(original)!="63e40b58775bbed824e7155a0dafc739f4c2205ba7fc452436b72d58b0b82602":
        raise ValueError("wrong base scene")
    spin = json.loads((a.trial/"spin.json").read_text())
    if spin["bearing_sha256"]!=digest(a.trial/"bearing/bearing-screen.json"):
        raise ValueError("different B geometry")
    stage = Usd.Stage.Open(str(original))
    root = stage.GetDefaultPrim()
    root.ClearCustomDataByKey("routeSha256")
    root.SetCustomDataByKey("trialSha256",spin["bearing_sha256"])
    root.SetCustomDataByKey("spinSha256",digest(a.trial/"spin.json"))
    root.SetDocumentation("935 B. Unfastened cover, plain nut, clearance envelopes. Inspection only.")
    root.SetCustomDataByKey("manufacturingAuthorized",False)
    poses = root.GetVariantSets().GetVariantSet("inspectionPose")
    changed = {}
    for name,path,row in ingredients(a.base,a.trial):
        if row["sha256"]!=spin["geometry"]["parts"][name]["sha256"]:
            raise ValueError("mismatched spin model")
        if path.parent!=a.trial/"bearing":
            continue
        model = solid(path)[0].to_mesh64()
        mesh = UsdGeom.Mesh.Define(stage,"/Fan935/"+name)
        pts = Vt.Vec3fArray.FromNumpy(np.ascontiguousarray(model.vert_properties[:,:3]*.001,np.float32))
        ind = Vt.IntArray.FromNumpy(np.ascontiguousarray(model.tri_verts.flatten(),np.int32))
        mesh.CreatePointsAttr().Set(pts)
        mesh.CreateExtentAttr().Set(UsdGeom.PointBased.ComputeExtent(pts))
        mesh.CreateFaceVertexCountsAttr().Set(Vt.IntArray.FromNumpy(np.full(len(model.tri_verts),3,np.int32)))
        mesh.CreateFaceVertexIndicesAttr().Set(ind)
        mesh.CreateSubdivisionSchemeAttr().Set("none")
        changed[name] = len(model.tri_verts)
        if name=="Cover":
            mesh.CreateDisplayColorAttr([Gf.Vec3f(.29,.13,.41)])
            cover = mesh.AddTranslateOp()
            mesh.GetPrim().SetDocumentation("Outer race keeper. Attachment unresolved.")
    if len(changed)!=5:
        raise ValueError("missing revision")
    for pose in poses.GetVariantNames():
        poses.SetVariantSelection(pose)
        with poses.GetVariantEditContext():
            cover.Set(Gf.Vec3d(0,0,.077 if pose=="exploded" else 0))
    poses.SetVariantSelection("assembled")
    a.output.mkdir(mode=0o700,exist_ok=False)
    path = a.output/"935-B.usdc"
    stage.GetRootLayer().Export(str(path))
    verify = Usd.Stage.Open(str(path))
    scope = verify.GetDefaultPrim()
    if (len(scope.GetChildren())!=45 or UsdGeom.GetStageMetersPerUnit(verify)!=1
            or scope.GetVariantSets().GetVariantSet("inspectionPose").GetVariantSelection()!="assembled"):
        raise ValueError("failed scene verification")
    for child in scope.GetChildren():
        geom = UsdGeom.Mesh(child)
        if geom.GetLocalTransformation()!=Gf.Matrix4d(1):
            raise ValueError("lost assembly pose")
        if child.GetName() in changed and len(geom.GetFaceVertexCountsAttr().Get())!=changed[child.GetName()]:
            raise ValueError("changed topology")
    (a.output/"scene.json").write_text(json.dumps(dict(source_sha256=digest(Path(__file__)),
        base_sha256=digest(original),bearing_sha256=spin["bearing_sha256"],stage_sha256=digest(path),
        spin_sha256=digest(a.trial/"spin.json"),changed_faces=changed,manufacturing_authorized=False),indent=2))


if __name__=="__main__":
    main()
