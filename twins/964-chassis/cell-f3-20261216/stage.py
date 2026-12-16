"""Build a self-contained, selectable OpenUSD study and validate the saved data."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

import build123d as cad
import numpy as np
from pxr import Gf, Usd, UsdGeom, UsdUtils, Vt

HERE = Path(__file__).resolve().parent
COLOURS = {"Carbon": (0.065, 0.09, 0.115), "Cover": (0.12, 0.17, 0.20),
           "Drive": (0.99, 0.28, 0.035), "Ducts": (0.02, 0.56, 0.63),
           "Tools": (0.63, 0.71, 0.78)}
SCENES = {"Carrera2": ["C2", "Gearshift", "Services"],
          "Carrera4": ["C4", "Transmission", "Services"],
          "C2open": ["C2", "Gearshift", "Services"],
          "C4open": ["C4", "Transmission", "Services"],
          "ToolRelease": ["C2", "Tooling"]}
GROUPS = {"cell": "C2", "c4": "C4", "drive_c2": "Gearshift",
          "drive_c4": "Transmission", "services": "Services", "tools": "Tooling"}


def tessellate(body):
    points, faces = body.tessellate(0.15, 0.08)
    v = np.array([tuple(p) for p in points], dtype=np.float32)
    f = np.array(faces, dtype=np.int32)
    if not np.isfinite(v).all() or f.min() < 0 or f.max() >= len(v):
        raise ValueError("Invalid vertices or indices")
    a, b, c = v[f].astype(float).transpose(1, 0, 2)
    areas = np.linalg.norm(np.cross(b-a, c-a), axis=1)/2
    signed = np.einsum("ij,ij->", a, np.cross(b, c))/6
    error = abs(signed/body.volume - 1)
    if areas.min() <= 1e-8 or error > 0.001:
        raise ValueError(f"Check STEP tessellation for {body.label}")
    return v, f, float(areas.min()), float(error)


def build(folder, target):
    report = json.loads((HERE / "clearance.json").read_text())
    if target.exists() or target.suffix != ".usdc":
        raise ValueError("Use a new USDC file")
    for name, digest in report["sha256"].items():
        if sha256((folder / name).read_bytes()).hexdigest() != digest:
            raise ValueError(f"Recheck changed STEP before USD export: {name}")
    stage = Usd.Stage.CreateNew(str(target))
    UsdGeom.SetStageUpAxis(stage, UsdGeom.Tokens.z)
    UsdGeom.SetStageMetersPerUnit(stage, 0.001)
    root = UsdGeom.Xform.Define(stage, "/F3").GetPrim()
    stage.SetDefaultPrim(root)
    root.SetDocumentation("Independent packaging concept. No donor registration, physics or release.")
    stage.SetStartTimeCode(0)
    stage.SetEndTimeCode(96)
    stage.SetTimeCodesPerSecond(24)
    stage.SetFramesPerSecond(24)
    meshes = {}
    stats = {}
    for stem, group in GROUPS.items():
        base = "/F3/" + group
        UsdGeom.Xform.Define(stage, base)
        counts, errors, minimum = [], [], []
        for body in cad.import_step(folder / (stem + ".step")).children:
            name = body.label
            path = base + "/" + name
            v, f, area, error = tessellate(body)
            mesh = UsdGeom.Mesh.Define(stage, path)
            mesh.CreatePointsAttr(Vt.Vec3fArray.FromNumpy(v))
            mesh.CreateFaceVertexIndicesAttr(Vt.IntArray.FromNumpy(f.ravel()))
            mesh.CreateFaceVertexCountsAttr(Vt.IntArray(len(f), 3))
            mesh.CreateSubdivisionSchemeAttr("none")
            mesh.CreateExtentAttr([Gf.Vec3f(*v.min(0).tolist()), Gf.Vec3f(*v.max(0).tolist())])
            kind = {"Gearshift": "Drive", "Transmission": "Drive",
                    "Services": "Ducts", "Tooling": "Tools"}.get(group, "Cover" if name == "Cover" else "Carbon")
            mesh.CreateDisplayColorAttr([COLOURS[kind]])
            mesh.GetPrim().SetCustomDataByKey("stepSHA256", report["sha256"][stem+".step"])
            if group == "Tooling":
                op = mesh.AddTranslateOp()
                op.Set(Gf.Vec3d(0))
                op.Set(Gf.Vec3d(0), 0)
                op.Set(Gf.Vec3d(*report["tool_translation_mm"][name]), 96)
            meshes[path] = (v, f)
            counts.append(len(f))
            minimum.append(area)
            errors.append(error)
        stats[group] = {"meshes": len(counts), "triangles": sum(counts),
                        "min_triangle_mm2": min(minimum), "max_relative_volume_error": max(errors)}
    select = root.GetVariantSets().AddVariantSet("configuration")
    excluded = set(report["c2"]["tool_exclusions"])
    for variant, groups in SCENES.items():
        select.AddVariant(variant)
        select.SetVariantSelection(variant)
        with select.GetVariantEditContext():
            for group in GROUPS.values():
                visibility = "inherited" if group in groups else "invisible"
                UsdGeom.Imageable(stage.GetPrimAtPath("/F3/"+group)).CreateVisibilityAttr().Set(visibility)
            if variant.endswith("open") or variant == "ToolRelease":
                for name in excluded:
                    UsdGeom.Imageable(stage.GetPrimAtPath("/F3/"+groups[0]+"/"+name)).MakeInvisible()
    select.SetVariantSelection("Carrera2")
    stage.GetRootLayer().Save()

    # Reopen the persisted layer, exercise every composition and read back the actual buffers.
    stage = Usd.Stage.Open(str(target))
    stage.Reload()
    root = stage.GetDefaultPrim()
    select = root.GetVariantSet("configuration")
    if (root.GetName() != "F3" or select.GetVariantSelection() != "Carrera2"
            or UsdGeom.GetStageUpAxis(stage) != "Z" or UsdGeom.GetStageMetersPerUnit(stage) != .001
            or len(stage.GetUsedLayers()) != 2):
        raise ValueError("Unexpected stage metadata or dependencies")
    for path, (v, f) in meshes.items():
        m = UsdGeom.Mesh.Get(stage, path)
        if not (np.array_equal(v, m.GetPointsAttr().Get())
                and np.array_equal(f.ravel(), m.GetFaceVertexIndicesAttr().Get())
                and list(m.GetFaceVertexCountsAttr().Get()) == [3]*len(f)):
            raise ValueError("USD buffer mismatch")
    for name, delta in report["tool_translation_mm"].items():
        tool = UsdGeom.Xformable(stage.GetPrimAtPath("/F3/Tooling/"+name))
        for time in (0, 48, 96):
            if list(tool.GetLocalTransformation(time).ExtractTranslation()) != [d*time/96 for d in delta]:
                raise ValueError("Tool motion mismatch")
    stage.SetEditTarget(stage.GetSessionLayer())
    visible = {}
    for variant, groups in SCENES.items():
        select.SetVariantSelection(variant)
        actual = {k for k in meshes if UsdGeom.Imageable(stage.GetPrimAtPath(k)).ComputeVisibility() != "invisible"}
        expected = {k for k in meshes if k.split("/")[2] in groups}
        if variant in ("C2open","C4open","ToolRelease"):
            expected = {k for k in expected if k.split("/")[-1] not in excluded}
        if actual != expected:
            raise ValueError("Configuration mismatch")
        visible[variant] = len(actual)
    checker = UsdUtils.ComplianceChecker()
    checker.CheckCompliance(str(target))
    if checker.GetErrors() or checker.GetFailedChecks():
        raise ValueError((checker.GetErrors(), checker.GetFailedChecks()))
    return {"stage": target.name, "sha256": sha256(target.read_bytes()).hexdigest(),
            "source": sha256(Path(__file__).read_bytes()).hexdigest(), "usd": Usd.GetVersion(),
            "groups": stats, "visible_meshes": visible, "checker_warnings": checker.GetWarnings(),
            "scope": "CPU OpenUSD display and tool translations only. No native Omniverse validation."}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--dir", type=Path, required=True)
    cli.add_argument("--output", type=Path, required=True)
    args = cli.parse_args()
    print(json.dumps(build(args.dir, args.output), indent=2, allow_nan=False))
