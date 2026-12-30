"""Build the private, self-contained OpenUSD drive replay.

uv run --no-project --offline --with usd-core python make_usd.py
Select /Drive/Car/Follow for the moving camera. All drive attributes use SI
except speed_kmh, rpm and gear. One world unit represents one millimetre.
"""
import csv
import hashlib
import json
import math
from pathlib import Path

from pxr import Gf, Sdf, Usd, UsdGeom

HERE = Path(__file__).resolve().parent
FRAME = HERE.parent / "reference/993-turbo.usda"
PROFILE = HERE.parent / "job/profile.json"
DRIVE = HERE / "drive.csv"
SYSTEMS = HERE / "systems.json"
SETTINGS = HERE / "inputs.json"
FPS = 120
C = 1.94
R = 1000 * C / math.tau
FIELDS = "gear rpm speed_kmh time_s distance_m accel_m_s2 torque_Nm tractive_N drag_N rolling_N".split()


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_drive(records, profile):
    rows = []
    box = profile["transmission"]
    for record in records:
        row = {k: float(record[k]) if record[k] else None for k in FIELDS}
        gear = row["gear"]
        assert gear in range(7)
        row["gear"] = int(gear)
        for k, value in row.items():
            if not gear and k in ("rpm", "torque_Nm"):
                assert value is None
            else:
                assert math.isfinite(value)
        if gear:
            a, b = box["teeth_forward"][int(gear) - 1]
            i, j = box["rear_final"]
            speed = row["rpm"] * C * .06 * b * j / (a * i)
            assert abs(speed - row["speed_kmh"]) < .02, (row["time_s"], speed, row["speed_kmh"])
        if rows:
            prev = rows[-1]
            dt = row["time_s"] - prev["time_s"]
            dx = row["distance_m"] - prev["distance_m"]
            assert dt > 0 and dx > 0
            assert abs(dx - dt * (row["speed_kmh"] + prev["speed_kmh"]) / 7.2) < .002
        else:
            assert row["time_s"] == row["distance_m"] == 0
        rows.append(row)
    assert {r["gear"] for r in rows} == set(range(7))
    return rows


def lines(stage, path, points, counts, width, color):
    curves = UsdGeom.BasisCurves.Define(stage, path)
    curves.CreateTypeAttr("linear")
    curves.CreateWrapAttr("nonperiodic")
    curves.CreatePointsAttr(points)
    curves.CreateCurveVertexCountsAttr(counts)
    curves.CreateWidthsAttr([width])
    curves.SetWidthsInterpolation("constant")
    curves.CreateDisplayColorPrimvar("constant").Set([color])


def build(rows, profile):
    stage = Usd.Stage.CreateInMemory()
    stage.SetDefaultPrim(UsdGeom.Xform.Define(stage, "/Drive").GetPrim())
    UsdGeom.SetStageMetersPerUnit(stage, .001)
    UsdGeom.SetStageUpAxis(stage, "Z")
    stage.SetTimeCodesPerSecond(FPS)
    stage.SetFramesPerSecond(FPS)
    stage.SetStartTimeCode(0)
    stage.SetEndTimeCode(FPS * rows[-1]["time_s"])
    source = Sdf.Layer.FindOrOpen(str(FRAME))
    assert Sdf.CopySpec(source, "/TurboReference", stage.GetRootLayer(), "/Drive/Car")
    car = stage.GetPrimAtPath("/Drive/Car")
    assert car.GetAttribute("vehicle:profile").Get() == profile["id"]
    car.SetDocumentation("Straight-line simulation. Four equal no-slip rotation gauges use a 1.94 m rolling circumference. "
                         "Their display centres do not locate installed hubs. Gear zero denotes a shift with unknown engine state.")
    camera = UsdGeom.Camera.Define(stage, "/Drive/Car/Follow")
    camera.CreateFocalLengthAttr(22)
    camera.AddTransformOp().Set(Gf.Matrix4d().SetLookAt(
        Gf.Vec3d(3100, -5200, 3400), Gf.Vec3d(-1200, 0, 600), Gf.Vec3d(0, 0, 1)).GetInverse())

    marker = stage.CreateClassPrim("/RollingGauge")
    marker.SetTypeName("Xform")
    spin = UsdGeom.Xformable(marker).AddRotateYOp(UsdGeom.XformOp.PrecisionDouble)
    spin.Set(0.)
    ring = [(R * math.sin(n * math.tau/64), 0, R * math.cos(n * math.tau/64)) for n in range(65)]
    lines(stage, "/RollingGauge/Ring", ring, [65], 20, (.06, .60, .67))
    lines(stage, "/RollingGauge/Index", [(0, 0, 0), (0, 0, R)], [2], 32, (1., .28, .04))
    for axle in ("Front", "Rear"):
        track = car.GetChild(axle + "TrackProjection").GetAttribute("points").Get()[:2]
        for side, point in zip(("Right", "Left"), track):
            path = "/Drive/Car/" + axle + side
            UsdGeom.Xform.Define(stage, path).AddTranslateOp().Set((point[0], point[1], R))
            UsdGeom.Xform.Define(stage, path + "/Gauge").GetPrim().GetInherits().AddInherit(marker.GetPath())

    move = UsdGeom.Xformable(car).AddTranslateOp()
    move.Set((0, 0, 0))
    types = Sdf.ValueTypeNames
    attrs = {k: car.CreateAttribute("drive:" + k, types.Int if k == "gear" else types.Double) for k in FIELDS}
    # Keep documentary systems inspectable without assigning unmeasured transforms.
    registry = UsdGeom.Scope.Define(stage, "/Drive/Systems").GetPrim()
    channels = {"engine": ["rpm", "torque_Nm"], "transmission": ["gear"],
                "wheels": ["tractive_N", "rolling_N"], "body": ["drag_N"],
                "performance": ["speed_kmh", "time_s", "distance_m", "accel_m_s2"]}
    for item in json.loads(SYSTEMS.read_text()):
        prim = UsdGeom.Scope.Define(stage, registry.GetPath().AppendChild(item["id"])).GetPrim()
        prim.SetDisplayName(item["name"])
        for key in ("status", "known", "missing", "source"):
            prim.CreateAttribute("evidence:" + key, types.String).Set(item[key])
        for field in channels.get(item["id"], []):
            prim.CreateRelationship("simulation:channels").AddTarget(attrs[field].GetPath())
    cfg = json.loads(SETTINGS.read_text())
    assert cfg["profile"] == profile["id"] and cfg["grid"]["circ_m"][1] == C
    for key, values in cfg["grid"].items():
        kind = types.String if isinstance(values[1], str) else types.Double
        car.CreateAttribute("nominal:" + key, kind).Set(values[1])
    for row in rows:
        t = FPS * row["time_s"]
        move.Set((1000 * row["distance_m"], 0, 0), t)
        spin.Set(360 * row["distance_m"] / C, t)
        for k, attr in attrs.items():
            attr.Set(Sdf.ValueBlock() if row[k] is None else row[k], t)
    # At clutch boundaries guard against USD blending drive force into neutral.
    for a, b in zip(rows, rows[1:]):
        if a["gear"] == b["gear"]:
            continue
        edge, coast = (a, b) if a["gear"] else (b, a)
        t = math.nextafter(FPS * edge["time_s"], FPS * coast["time_s"])
        attrs["gear"].Set(0, t)
        attrs["tractive_N"].Set(0., t)
        attrs["rpm"].Set(Sdf.ValueBlock(), t)
        attrs["torque_Nm"].Set(Sdf.ValueBlock(), t)
        load = edge["rolling_N"] + edge["drag_N"]
        attrs["accel_m_s2"].Set(coast["accel_m_s2"] * load / (coast["rolling_N"] + coast["drag_N"]), t)
    return stage


def check(stage, rows):
    assert not stage.GetCompositionErrors()
    car = stage.GetPrimAtPath("/Drive/Car")
    assert car.GetAttribute("vehicle:fitmentClaim").Get() is False
    assert car.GetAttribute("xformOp:translate").GetNumTimeSamples() == len(rows)
    systems = stage.GetPrimAtPath("/Drive/Systems").GetChildren()
    assert len(systems) == 20 and all(p.GetAttribute("evidence:missing").Get() for p in systems)
    links = [path for p in systems for rel in p.GetRelationships()
             if rel.GetName() == "simulation:channels" for path in rel.GetTargets()]
    assert len(links) == len(FIELDS) and all(stage.GetPropertyAtPath(path) for path in links)
    n = 0
    for a, b in zip(rows, rows[1:]):
        if a["gear"] and b["gear"]:
            continue
        n += 1
        mid = FPS * (a["time_s"] + b["time_s"]) / 2
        assert car.GetAttribute("drive:gear").Get(mid) == car.GetAttribute("drive:tractive_N").Get(mid) == 0
        assert car.GetAttribute("drive:accel_m_s2").Get(mid) < 0
        assert all(car.GetAttribute("drive:" + k).Get(mid) is None for k in ("rpm", "torque_Nm"))
    assert n == 50
    for row in rows:
        t = FPS * row["time_s"]
        for key, value in row.items():
            actual = car.GetAttribute("drive:" + key).Get(t)
            assert actual is None if value is None else math.isclose(actual, value, abs_tol=1e-8)
        cache = UsdGeom.XformCache(t)
        for name, x, y in (("FrontLeft", 0, 705.5), ("FrontRight", 0, -705.5),
                           ("RearLeft", -2272, 752), ("RearRight", -2272, -752)):
            gauge = car.GetChild(name).GetChild("Gauge")
            assert gauge.GetChild("Index")
            world = cache.GetLocalToWorldTransform(gauge)
            centre = Gf.Vec3d(1000 * row["distance_m"] + x, y, R)
            phase = math.tau * row["distance_m"] / C
            tip = centre + Gf.Vec3d(R * math.sin(phase), 0, R * math.cos(phase))
            assert Gf.IsClose(world.ExtractTranslation(), centre, .001)
            assert Gf.IsClose(world.Transform(Gf.Vec3d(0, 0, R)), tip, .001)


if __name__ == "__main__":
    assert __debug__, "Verification requires assertions"
    assert digest(FRAME) == "7b71a904291c76891ce66348acb474924d2046a2c1e7865a47ae041b37baf2b0"
    assert digest(PROFILE) == "f4f5b6274e4cb48b7aa2b0ba3f79485a8e5a2cea3b2a6124420813e95de45da0"
    profile = json.loads(PROFILE.read_text())
    with DRIVE.open(newline="") as f:
        rows = read_drive(csv.DictReader(f), profile)
    model = build(rows, profile)
    model.GetDefaultPrim().SetCustomDataByKey("driveSha256", digest(DRIVE))
    path = HERE / "vehicle.usda"
    model.GetRootLayer().Export(str(path))
    check(Usd.Stage.Open(str(path)), rows)
    receipt = dict(openusd=Usd.GetVersion(), samples=len(rows), duration_s=rows[-1]["time_s"],
                   distance_m=rows[-1]["distance_m"], sha256={p.name: digest(p) for p in (PROFILE, FRAME, DRIVE, SYSTEMS, SETTINGS, path)},
                   gears=[1, 2, 3, 4, 5, 6], rolling_gauges=4, composition_errors=0,
                   system_records=20, shift_intervals_checked=50, physical_correlation=False)
    (HERE / "usd-check.json").write_text(json.dumps(receipt, indent=2) + "\n")
