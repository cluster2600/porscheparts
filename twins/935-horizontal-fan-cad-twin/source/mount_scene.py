"""Author a private OpenUSD study with visible evidence classes. No physical joint."""
import argparse
import json
from pathlib import Path

import numpy as np

import fan_common as fc
from compare_joint import checked_rotor, local_drive
from inspection_scene import write_scene
from mount_screen import polar


def square_test(points):
    """Compare a fixed four-point fit with one free opposed pair. No dimensions imposed."""
    xy = np.asarray(points, dtype=float)
    if xy.shape != (4, 2) or not np.isfinite(xy).all():
        raise ValueError("expected four centres")
    a = np.argsort(np.arctan2(xy[:, 1], xy[:, 0]))
    z = xy[a, 0]+1j*xy[a, 1]
    if np.min(abs(z)) <= 0:
        raise ValueError("invalid point")
    unit = np.exp(1j*np.arange(4)*np.pi/2)
    fixed = unit*np.mean(z/unit)
    adjusted = z.copy()
    change = np.angle(np.mean(z[::2]/unit[::2])/np.mean(z[1::2]/unit[1::2]))
    adjusted[1::2] *= np.exp(1j*change)
    ideal = unit*np.mean(adjusted/unit)
    return dict(fixed_rms_mm=float(np.sqrt(np.mean(abs(z-fixed)**2))),
                two_pair_rms_mm=float(np.sqrt(np.mean(abs(adjusted-ideal)**2))),
                relative_rotation_deg=float(np.degrees(change)),
                square_xy_mm=np.stack([ideal.real, ideal.imag], axis=1).tolist())


def main():
    import igl
    from pxr import Usd, UsdGeom, Vt
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("drive", "datum", "mount", "trial", "output"):
        parser.add_argument(key, type=Path)
    a = parser.parse_args()
    a.output.mkdir(mode=0o700, exist_ok=False)
    m = json.loads(a.mount.read_text())
    trial = json.loads((a.trial/"trial.json").read_text())
    if (m["datum_sha256"] != fc.sha256(a.datum) or trial["mount_sha256"] != fc.sha256(a.mount)
            or m["accepted_transform"] is not None):
        raise ValueError("unrelated trial")
    drive, df = local_drive(a.drive, json.loads(a.datum.read_text()))
    folder = a.trial/"order22_plus_0.0"
    v, f = checked_rotor(folder)
    radius, _, z = polar(drive)
    shaft = drive[(radius > 8) & (radius < 15) & (z >= 1) & (z < 19)]
    depth = -igl.signed_distance(shaft, v, f, igl.SIGNED_DISTANCE_TYPE_PSEUDONORMAL)[0]
    bad = shaft[depth > .2]
    if len(bad) != trial["full_scan"]["order22_plus_0.0"]["shaft"][0]["above_0p2"]:
        raise ValueError("different trial witnesses")

    name = "935-mount.usdc"
    scene = a.output/name
    explode = np.eye(4)
    explode[2, 3] = 115
    write_scene(scene, {
        "DriveOpenScan": (drive, df, (.62, .32, .09), fc.DRIVE_SCAN_SHA256),
        "Rotor/Relief22Trial": (v, f, (.06, .34, .51), fc.sha256(folder/"rotor.stl")),
    }, {"exploded": explode, "trial": np.eye(4)})
    stage = Usd.Stage.Open(str(scene))
    stage.GetDefaultPrim().SetDocumentation(
        "935 inspection only. Blue experimental relief, ochre open scan, red trial conflicts, "
        "green schematic coupling landmarks. Dimensions and rotation unverified.")
    variants = stage.GetDefaultPrim().GetVariantSet("inspectionPose")
    variants.SetVariantSelection("trial")
    with variants.GetVariantEditContext():
        dots = UsdGeom.Points.Define(stage, "/Inspection/ConflictsAbove0p2mm")
        dots.CreatePointsAttr(Vt.Vec3fArray.FromNumpy((bad*.001).astype(np.float32)))
        dots.CreateWidthsAttr([.0005])
        dots.SetWidthsInterpolation(UsdGeom.Tokens.constant)
        dots.CreateDisplayColorAttr([(1., .025, .012)])
    phase = np.deg2rad(m["candidate_phase_deg"])
    c, s = np.cos(phase), np.sin(phase)
    raw = np.array(m["rear"]["sections"][1]["centres_mm"]) @ np.array([[c, s], [s, -c]])
    result = square_test(raw)
    ideal = np.array(result["square_xy_mm"])
    # Display only. Lines above the fitted pad planes indicate topology, not hardware.
    lines = UsdGeom.BasisCurves.Define(stage, "/Inspection/Rotor/GuiboConceptOnly")
    lines.GetPrim().SetDocumentation("Schematic four-bush linkage and cross lines. Height for display only.")
    lines.CreateTypeAttr(UsdGeom.Tokens.linear)
    trace = np.vstack([ideal, ideal[0], ideal[[0, 2, 1, 3]]])
    path = np.column_stack((trace, np.full(len(trace), 54.)))
    lines.CreatePointsAttr(Vt.Vec3fArray.FromNumpy((path*.001).astype(np.float32)))
    lines.CreateCurveVertexCountsAttr([5, 2, 2])
    lines.CreateWidthsAttr([.00085])
    lines.SetWidthsInterpolation(UsdGeom.Tokens.constant)
    lines.CreateDisplayColorAttr([(.06, .72, .42)])
    stage.GetRootLayer().Save()
    check = Usd.Stage.Open(str(scene))
    if (len(UsdGeom.Points.Get(check, "/Inspection/ConflictsAbove0p2mm").GetPointsAttr().Get()) != len(bad)
            or check.GetDefaultPrim().GetVariantSet("inspectionPose").GetVariantSelection() != "trial"):
        raise ValueError("scene readback failed")
    result.update(observed_xy_mm=raw.tolist(), status="schematic_only", phase_verified=False,
                  conflicts=len(bad), stage_sha256=fc.sha256(scene), script_sha256=fc.sha256(Path(__file__)))
    (a.output/"layout.json").write_text(json.dumps(result, indent=2, allow_nan=False)+"\n")


if __name__ == "__main__":
    main()
