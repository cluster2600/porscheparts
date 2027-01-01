"""Read-only bracket view of the existing USD. All probe solids are virtual."""

import os
import csv
import hashlib
import itertools
from pathlib import Path

import fcl
import numpy as np
import trimesh
from PIL import Image, ImageDraw, ImageFont
from pxr import Usd, UsdGeom

p = Path(__file__).resolve().parent.parent / "993-turbo-mounts-20261230/EngineInBody.usdc"
assert (
    hashlib.sha256(p.read_bytes()).hexdigest()
    == "c95aa382bf222ee32783df6ad84e1851923fac26f043f14ac1587b705b8a5c5a"
)
s = Usd.Stage.Open(str(p.resolve()))
cache = UsdGeom.XformCache(Usd.TimeCode(0))
scale = UsdGeom.GetStageMetersPerUnit(s) * 1000
engine = np.array(cache.GetLocalToWorldTransform(s.GetPrimAtPath("/Turbo/Engine")))
assert np.allclose(engine[:3, :3], np.eye(3))
offset = engine[3, :3] * scale
geoms = {}
for q in s.Traverse():
    if not q.IsA(UsdGeom.Gprim):
        continue
    path = str(q.GetPath()).removeprefix("/Turbo/Engine/").removeprefix("/Turbo/")
    xf = np.array(cache.GetLocalToWorldTransform(q))
    if q.IsA(UsdGeom.Mesh):
        v = np.asarray(UsdGeom.Mesh(q).GetPointsAttr().Get(0), float)
    else:
        v = np.array(list(itertools.product(*np.asarray(UsdGeom.Boundable(q).ComputeExtent(0)).T)))
    v = (v @ xf[:3, :3] + xf[3, :3]) * scale - offset
    lo, hi = v.min(0), v.max(0)
    if (hi < [-420, -170, -200]).any() or (lo > [-100, 170, 125]).any():
        continue
    if not q.IsA(UsdGeom.Mesh):
        print("nonmesh", path)
        continue
    m = UsdGeom.Mesh(q)
    assert np.all(np.asarray(m.GetFaceVertexCountsAttr().Get(0)) == 3)
    f = np.asarray(m.GetFaceVertexIndicesAttr().Get(0)).reshape(-1, 3)
    geoms[path] = trimesh.Trimesh(v, f, process=False)
with open(p.parent / "step_sites.csv") as f:
    sites = [
        tuple(int(float(r[k])) for k in ("local_y_mm", "local_z_mm", "axial_max_mm"))
        for r in csv.DictReader(f)
        if r["interface"] == "bracket_to_engine"
    ]
assert len(sites) == 4


def keys_for(y, z, x0, x1, width=0):
    for k, g in geoms.items():
        if k.startswith(("SupportStudy/", "Chassis/SupportReferences")):
            continue
        if (g.bounds[0] > [x1, y + width, z + width]).any() or (
            g.bounds[1] < [x0, y - width, z - width]
        ).any():
            continue
        yield k, g


def xrays(y, z, x0, x1):
    results = []
    for k, g in keys_for(y, z, x0, x1):
        points, _, t = g.ray.intersects_location([[x0, y, z]], [[1, 0, 0]])
        results.extend((float(np.round(x[0], 3)), k, int(i)) for x, i in zip(points, t) if x[0] <= x1)
    return sorted(results)


Y, Z = np.meshgrid(np.arange(-155, 156), np.arange(-195, 111))


def nearest(groups, x0=-364, x1=-100):
    out = np.full(Y.shape, np.inf)
    label = np.zeros(Y.shape, int)
    for i, k in enumerate(geoms, 1):
        if k.startswith(("SupportStudy/", "Chassis/SupportReferences")) or not groups(k):
            continue
        g = geoms[k]
        v = g.triangles
        use = (v.max(1) >= [x0, Y.min(), Z.min()]).all(1) & (v.min(1) <= [x1, Y.max(), Z.max()]).all(1)
        for t in v[use]:
            a, b, c = t
            d, e = b - a, c - a
            det = d[1] * e[2] - d[2] * e[1]
            if abs(det) < 1e-9:
                continue
            y, z = t.min(0)[1:]
            j, l = t.max(0)[1:]
            yi = max(0, int(np.ceil(y - 1e-4)) + 155)
            yj = min(311, int(np.floor(j + 1e-4)) + 156)
            zi = max(0, int(np.ceil(z - 1e-4)) + 195)
            zj = min(306, int(np.floor(l + 1e-4)) + 196)
            if yi >= yj or zi >= zj:
                continue
            idx = np.s_[zi:zj, yi:yj]
            y0, z0 = Y[idx] - a[1], Z[idx] - a[2]
            u = (y0 * e[2] - z0 * e[1]) / det
            w = (z0 * d[1] - y0 * d[2]) / det
            x = a[0] + u * d[0] + w * e[0]
            inside = (
                (u >= -1e-7) & (w >= -1e-7) & (u + w <= 1 + 1e-7) & (x >= x0) & (x <= x1) & (x < out[idx])
            )
            out[idx][inside] = x[inside]
            label[idx][inside] = i
    return out, label


is_case = lambda k: k.startswith(("CaseL0/Shell", "CaseR0/Shell", "CaseL0/Ribs", "CaseR0/Ribs"))
target, tlabel = nearest(is_case)
obstacle, olabel = nearest(lambda k: not is_case(k))
accessible = (target < obstacle) & np.isfinite(target)
names = ["none"] + list(geoms)


models = {}


def bvh(k):
    if k not in models:
        g = geoms[k]
        m = fcl.BVHModel()
        m.beginModel(len(g.faces), len(g.vertices))
        m.addSubModel(
            np.ascontiguousarray(g.vertices, dtype=np.float64), np.ascontiguousarray(g.faces, dtype=np.int32)
        )
        m.endModel()
        models[k] = fcl.CollisionObject(m)
    return models[k]


def probe(y, z, x0, x1, rad, skip=None):
    tr = fcl.Transform(
        np.array([[0.0, 0.0, 1.0], [0.0, 1.0, 0.0], [-1.0, 0.0, 0.0]]), np.array([(x0 + x1) / 2, y, z])
    )
    o = fcl.CollisionObject(fcl.Cylinder(rad, x1 - x0), tr)
    out = []
    for k, g in keys_for(y, z, x0 - 30, x1 + 30, rad + 30):
        if skip and skip == k:
            continue
        if fcl.collide(o, bvh(k), fcl.CollisionRequest(), fcl.CollisionResult()):
            out.append((0, k))
            continue
        d = fcl.distance(o, bvh(k), fcl.DistanceRequest(), fcl.DistanceResult())
        if d < 30:
            out.append((round(d, 4), k))
    return sorted(out)


rows = []
for y, z, x0 in sites:
    side = "L" if y > 0 else "R"
    shell = f"Case{side}0/Shell{side}"
    rays = xrays(y, z, x0, -100)
    q = trimesh.proximity.closest_point_naive(geoms[shell], np.array([[x0, y, z]]))
    assert all(not is_case(k) for x, k, f in rays)
    assert bool(rays) == (z == -88)
    for r, length, kind in ((10, 20, "short bracket pad"), (6, -100 - x0, "straight extension")):
        neighbours = probe(y, z, x0, x0 + length, r)
        hits = [k for d, k in neighbours if d == 0]
        assert bool(hits) == (length != 20)
        rows.append(
            [
                side,
                kind,
                x0,
                y,
                z,
                r,
                x0 + length,
                " | ".join(f"{k} at {x} face {t}" for x, k, t in rays if x <= x0 + length),
                " | ".join(hits),
                neighbours[0][1] if neighbours else None,
                neighbours[0][0] if neighbours else None,
                float(q[1][0].round(3)),
                ",".join(str(round(float(a), 3)) for a in q[0][0]),
            ]
        )
for side, y in (("L", 79), ("R", -79)):
    z = 16
    shell = f"Case{side}0/Shell{side}"
    x, k, t = xrays(y, z, -354, -100)[0]
    assert k == shell
    # Exclude the terminal surface from the other-neighbour check. Its projected footprint must lie on that same plane.
    yy, zz = np.meshgrid(np.arange(y - 6, y + 6.1, 0.25), np.arange(z - 6, z + 6.1, 0.25))
    inside = (yy - y) ** 2 + (zz - z) ** 2 <= 36
    lines = np.column_stack([np.full(inside.sum(), x - 15), yy[inside], zz[inside]])
    v, i, _ = geoms[shell].ray.intersects_location(lines, np.tile([1.0, 0.0, 0.0], (len(lines), 1)))
    assert len(np.unique(i[np.abs(v[:, 0] - x) < 1e-4])) == len(lines)
    n = probe(y, z, x - 15, x, 6, shell)
    assert n[0][0] > 0
    rows.append(
        [
            side,
            "isolated case patch",
            x - 15,
            y,
            z,
            6,
            x,
            f"{k} at {x} face {t}",
            "",
            n[0][1],
            n[0][0],
            None,
            None,
        ]
    )
with open(Path(__file__).with_name("layout-probes.csv"), "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(
        [
            "side",
            "virtual_probe",
            "start_x_mm",
            "y_mm",
            "z_mm",
            "radius_mm",
            "end_x_mm",
            "central_ray_hits",
            "cylinder_intersections",
            "nearest_non_support_excluding_terminal_if_any",
            "nearest_gap_under_30_mm",
            "origin_to_own_shell_mm",
            "closest_shell_point_mm",
        ]
    )
    w.writerows(rows)
assert not accessible[Z < 0].any()
bg = "#f5f7f9"
ink = "#183144"
accent = "#9e253f"
colors = ["#dee5ec", "#157a74", "#e3b47a", "#6e88b3", "#b49cbb", "#9caaba"]
categories = [
    "No surface in interval",
    "Case shell or rib",
    "Timing cover group",
    "Pump or oil plumbing",
    "A/C, pulley or belt",
    "Other obstructions",
]
image = Image.new("RGB", (1460, 1160), bg)
draw = ImageDraw.Draw(image)


def text(x, y, s, sz=22, col=ink, bold=False, anchor="la"):
    face = "Arial Bold" if bold else "Arial"
    font = ImageFont.truetype(str(Path(os.environ["TWIN_FONT_DIR"]) / (face + ".ttf")), sz)
    draw.text((x, y), s, fill=col, font=font, anchor=anchor)


text(61, 42, "Rear crankcase access from the bracket", 41, bold=True)
text(
    63,
    104,
    "993 Turbo study     /     Looking forward from the rear     /     Crank coordinates in mm     /     Frame 0",
    24,
)
label = np.where(accessible, tlabel, olabel)


def category(k):
    if k == "none":
        return 0
    if is_case(k):
        return 1
    if k.startswith("ChainBoxes0/"):
        return 2
    if k.startswith(("Recovery0/", "Drain0/", "Supply0/")):
        return 3
    if k.startswith(("AC0/", "Belts0/")):
        return 4
    return 5


a = np.array([category(k) for k in names])[label]
print(
    "Nearest case or rib hits", accessible.sum(), "below crank axis", accessible[Z < 0].sum(), "rays", Y.size
)
im = Image.fromarray(a[::-1, ::-1].astype(np.uint8), "P")
im.putpalette([int(c[i : i + 2], 16) for c in colors for i in (1, 3, 5)])
lx = 109
top = 174
image.paste(im.convert("RGB").resize((933, 918), Image.Resampling.NEAREST), (lx, top))


def pt(y, z):
    return lx + 1 + (155 - y) * 3, top + 1 + (110 - z) * 3


for y in range(-150, 151, 50):
    x, _ = pt(y, 0)
    text(x, top - 11, f"{y}", 19, anchor="ms")
for z in range(-175, 101, 25):
    _, yy = pt(0, z)
    text(lx - 15, yy, f"{z}", 19, anchor="rm")
text(46, 148, "Z ↑", 21, bold=True)
text(580, 1115, "← Y positive to vehicle left", 21, anchor="ma")
for sign in (1, -1):
    for y, z, r in ((sign * 119, -88, 10), (sign * 27, -170, 10), (sign * 79, 16, 6)):
        x, yy = pt(y, z)
        color = accent if z < 0 else "#fffffc"
        draw.ellipse((x - 3 * r, yy - 3 * r, x + 3 * r, yy + 3 * r), outline=color, width=4)
        draw.line((x - 9, yy, x + 9, yy), fill=color, width=3)
        draw.line((x, yy - 9, x, yy + 9), fill=color, width=3)
text(1085, 177, "First surface along +X", 27, bold=True)
text(1085, 221, "X = −364 to −100 mm", 22)
text(1085, 258, "1 mm grid, supports hidden", 22)
for i, c in enumerate(colors):
    y0 = 333 + i * 47
    draw.rounded_rectangle((1085, y0, 1112, y0 + 27), 4, fill=c)
    text(1128, y0 + 14, categories[i], 22, anchor="lm")
for n, (col, heading, lines) in enumerate(
    [
        (
            accent,
            "Bracket candidates",
            ["Upper axes meet timing lids.", "Lower axes miss the shell.", "Red rings show 10 mm radii."],
        ),
        (
            "#157a74",
            "Exposed patches",
            ["White rings show two 6 mm", "radii on the case. Neither has", "a matching bracket bore."],
        ),
    ]
):
    y0 = 668 + n * 169
    text(1085, y0, heading, 25, col, True)
    for j, line in enumerate(lines):
        text(1085, y0 + 47 + 32 * j, line, 22)
text(1085, 1040, "Display geometry only", 24, ink, True)
text(1085, 1076, "No surveyed attachment sites", 21)
image.save(Path(__file__).with_name("layout-map.png"))
