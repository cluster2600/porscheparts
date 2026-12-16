"""Private, metre-based OpenUSD comparison. No joints, collision or physics."""
import argparse
import json
from pathlib import Path

import numpy as np

import fan_common as fc
from compare_joint import checked_rotor, local_drive, rigid


def write_scene(path, meshes, trials):
    from pxr import Gf, Usd, UsdGeom, Vt
    if path.exists() or path.suffix != ".usdc":
        raise ValueError("choose an unused .usdc destination")
    stage = Usd.Stage.CreateNew(str(path))
    UsdGeom.SetStageMetersPerUnit(stage, 1.0)
    UsdGeom.SetStageUpAxis(stage, UsdGeom.Tokens.z)
    root = UsdGeom.Xform.Define(stage, "/Inspection")
    stage.SetDefaultPrim(root.GetPrim())
    root.GetPrim().SetDocumentation("935 scan comparison only. Uncalibrated. No accepted mate.")
    root.GetPrim().SetCustomDataByKey("manufacturingAuthorized", False)
    root.GetPrim().SetCustomDataByKey("scaleVerified", False)
    root.GetPrim().SetCustomDataByKey("hypotheses", "H-SCALE H-DATUM-A-FUNCTION H-DRIVE-DOGS")
    rotor = UsdGeom.Xform.Define(stage, "/Inspection/Rotor")
    rotor.GetPrim().SetCustomDataByKey(
        "hypotheses", "H-HUB-INTERIOR H-BACK-REGISTRATION H-FASTENERS H-DRIVE-DOGS")
    for name, (v, f, color, digest) in meshes.items():
        if f.min() < 0 or f.max() >= len(v) or not np.isfinite(v).all():
            raise ValueError("bad mesh")
        obj = UsdGeom.Mesh.Define(stage, "/Inspection/"+name)
        obj.GetPrim().SetCustomDataByKey("sourceSHA256", digest)
        p = Vt.Vec3fArray.FromNumpy(np.ascontiguousarray(v*.001, dtype=np.float32))
        obj.CreatePointsAttr(p)
        obj.CreateFaceVertexCountsAttr(Vt.IntArray.FromNumpy(np.full(len(f), 3, np.int32)))
        obj.CreateFaceVertexIndicesAttr(Vt.IntArray.FromNumpy(f.ravel().astype(np.int32)))
        obj.CreateSubdivisionSchemeAttr(UsdGeom.Tokens.none)
        obj.CreateDoubleSidedAttr(True)
        obj.CreateExtentAttr(UsdGeom.PointBased.ComputeExtent(p))
        obj.CreateDisplayColorAttr([color])
    choices = root.GetPrim().GetVariantSets().AddVariantSet("inspectionPose")
    for label, matrix in trials.items():
        t = rigid(matrix).copy()
        t[:3, 3] *= .001
        choices.AddVariant(label)
        choices.SetVariantSelection(label)
        with choices.GetVariantEditContext():
            rotor.MakeMatrixXform().Set(Gf.Matrix4d(t.T.tolist()))
    choices.SetVariantSelection("exploded")
    stage.GetRootLayer().Save()
    del stage
    check = Usd.Stage.Open(str(path))
    if UsdGeom.GetStageMetersPerUnit(check) != 1 or UsdGeom.GetStageUpAxis(check) != "Z":
        raise ValueError("unit or axis mismatch")
    variants = check.GetDefaultPrim().GetVariantSet("inspectionPose")
    if variants.GetVariantSelection() != "exploded":
        raise ValueError("unexpected default")
    for name, (v, f, _, _) in meshes.items():
        obj = UsdGeom.Mesh.Get(check, "/Inspection/"+name)
        if (not np.allclose(np.asarray(obj.GetPointsAttr().Get()), v*.001, rtol=0, atol=3e-8)
                or not np.array_equal(np.asarray(obj.GetFaceVertexIndicesAttr().Get()), f.ravel())):
            raise ValueError("geometry readback mismatch")
    check.SetEditTarget(check.GetSessionLayer())
    for label, target in trials.items():
        variants.SetVariantSelection(label)
        x = UsdGeom.Xform.Get(check, "/Inspection/Rotor").GetLocalTransformation()
        m = np.asarray(x).T.copy()
        m[:3, 3] *= 1000
        if not np.allclose(m, target, atol=1e-9, rtol=0):
            raise ValueError("pose readback mismatch")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("drive_obj", "datum", "mesh_folder", "joint", "scene"):
        parser.add_argument(key, type=Path)
    a = parser.parse_args()
    joint = json.loads(a.joint.read_text())
    if (joint["drive_datum_sha256"] != fc.sha256(a.datum)
            or joint["stl_sha256"] != fc.sha256(a.mesh_folder/"rotor.stl")
            or joint["accepted_transform"] is not None or joint["status"] != "hypotheses_only"):
        raise ValueError("expected matching trial data")
    d, df = local_drive(a.drive_obj, json.loads(a.datum.read_text()))
    v, f = checked_rotor(a.mesh_folder)
    offsets = {"exploded": np.eye(4)}
    offsets["exploded"][2, 3] = 120.
    for key in ("rear", "front"):
        offsets[key+"_trial"] = joint["poses"][key]["rotor_to_drive_mm"]
    write_scene(a.scene, {
        "DriveOpenScan": (d, df, (.56, .32, .10), fc.DRIVE_SCAN_SHA256),
        "Rotor/SpecimenHypothesis": (v, f, (.09, .38, .54), joint["stl_sha256"]),
    }, offsets)


if __name__ == "__main__":
    main()
