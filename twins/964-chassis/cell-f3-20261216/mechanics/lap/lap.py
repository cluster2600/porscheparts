"""Independent C2 plate and lap rail clearance experiment."""
import argparse
from hashlib import sha256
import json
import math
from pathlib import Path

import build123d as cad
from OCP.BRepAlgoAPI import BRepAlgoAPI_Common
from OCP.BRepCheck import BRepCheck_Analyzer
from OCP.BRepGProp import BRepGProp
from OCP.GProp import GProp_GProps

SOURCES = {
    "cell.step": "e866918293959519aee06588d50d54721130cf703e6986f3fd74f99bdb89f714",
    "tools.step": "70af9692447fd12559a9ee8fdec9aa9260a54460d70c0b3e46ebf822e4e6af50",
    "drive_c2.step": "59e3800b13ecc256374a81db08b012a7cb2a40cbe908d334d330e6d46ada850b",
    "services.step": "0d2f1e9664eda3d0c3358f869ed12578d197548ba0fec022733e50f71d06a70f",
}
LIFT = 1300
EPS = 1e-6


def require(value, why):
    if not value:
        raise ValueError(why)


def read(path):
    parts = cad.import_step(path).children
    require(len({p.label for p in parts}) == len(parts) > 0, "Invalid component identifiers")
    for p in parts:
        require(p.label and p.is_valid and len(p.solids()) == 1 and p.volume > 0, "Bad solid")
    return {p.label: p for p in parts}


def write(file, title, parts):
    for name, part in parts.items():
        part.label = name
    obj = cad.Compound(children=list(parts.values()), label=title)
    require(cad.export_step(obj, file, write_pcurves=False, timestamp="2026-12-16T00:00:00"),
            "Cannot export STEP")
    reopened = read(file)
    require(reopened.keys() == parts.keys(), "Lost component")
    for name, part in parts.items():
        a, b = part.bounding_box(), reopened[name].bounding_box()
        require(math.dist(a.min, b.min) < EPS and math.dist(a.max, b.max) < EPS
                and math.isclose(part.volume, reopened[name].volume, rel_tol=1e-8),
                f"Changed bounds or volume for {name}")
    return reopened


def overlap(a, b):
    op = BRepAlgoAPI_Common(a.wrapped, b.wrapped)
    require(op.IsDone() and not op.Shape().IsNull() and BRepCheck_Analyzer(op.Shape()).IsValid(),
            "Common volume failed")
    props = GProp_GProps()
    BRepGProp.VolumeProperties_s(op.Shape(), props)
    return abs(props.Mass())


def box(x0, x1, y0, y1, z0, z1):
    return cad.Solid.make_box(x1-x0, y1-y0, z1-z0, cad.Plane((x0, y0, z0)))


def envelope(shape, delta=0, rise=0):
    """Exact union of a box, arbitrary shifts in ±delta per axis, and a straight lift."""
    b = shape.bounding_box()
    require(len(shape.faces()) == 6 and math.isclose(shape.volume, math.prod(b.size), rel_tol=1e-9),
            "Only axis-aligned boxes")
    a, c = b.min, b.max
    return box(a.X-delta, c.X+delta, a.Y-delta, c.Y+delta, a.Z-delta, c.Z+delta+rise)


def gaps(a, fixed):
    values = {}
    for key, b in fixed.items():
        d = a.distance_to(b)
        require(math.isfinite(d) and d > EPS, f"Expected separation from {key}")
        if not a.bounding_box().wrapped.IsOut(b.bounding_box().wrapped):
            require(overlap(a, b) < 1e-5, f"Overlap with {key}")
        values[key] = round(d, 6)
    return values


def sequence(base, parts, lower, upper, delta):
    fixed = dict(base)
    stages = {}
    for name, item in [("Lower", lower), *parts.items(), ("Upper", upper)]:
        # Gauges and existing cell are fixed-size references. Only the new parts vary.
        body = envelope(item, delta if name in parts else 0)
        sweep = envelope(body, rise=LIFT)
        distances = gaps(sweep, fixed)
        above = body.bounding_box().min.Z + LIFT - max(b.bounding_box().max.Z for b in fixed.values())
        require(above > 0, "Vertical stroke too short")
        stages[name] = dict(objects=len(fixed), min_mm=min(distances.values()),
                            endpoint_above_obstacles_mm=round(above, 6))
        if name in parts:
            fixed[name] = body
    return stages


def lap_area(rail, panel, web, side, delta):
    """Finite orthogonal face projections, worst shifts per rail separately."""
    top = max(rail.faces(), key=lambda f: f.center().Z)
    underside = min(panel.faces(), key=lambda f: f.center().Z)
    edge = max(rail.faces(), key=lambda f: side*f.center().Y)
    inner = min(web.faces(), key=lambda f: side*f.center().Y)
    projected = underside.translate((-2*delta, -side*2*delta, top.center().Z-underside.center().Z))
    flange = edge.translate((delta, inner.center().Y-edge.center().Y, delta))
    return dict(to_panel=round((top & projected).area, 6), to_web=round((flange & inner).area, 6))


def study(source, out):
    for name, expected in SOURCES.items():
        require(sha256((source/name).read_bytes()).hexdigest() == expected, "Unexpected F3 input")
    out.mkdir(exist_ok=False, parents=True)
    cell, old, drive, ducts = (read(source/name) for name in SOURCES)
    file = out/"lap-c2.step"
    loaded = write(file, "C2_Clearance_Only", {
        "Rail_L": box(450, 1817, 122, 138, 281, 293),
        "Rail_R": box(450, 1817, -138, -122, 281, 293),
        "Panel": box(450, 1817, -138, 138, 294, 297)})
    parts = {k: loaded[k] for k in ("Rail_L", "Rail_R", "Panel")}
    left, right, panel = parts.values()
    lower = box(454, 1813, -136, 136, 200, 291)
    upper = box(454, 1813, -136, 136, 300, 443)
    base = {k: v for k, v in cell.items() if k not in
            ("Cover", "Header_F", "Header_R", "Roof_L", "Roof_R")}
    base.update({k: v for k, v in old.items() if k != "Mandrel"})
    trials = {}
    for delta in (0, .25):
        stages = sequence(base, parts, lower, upper, delta)
        finish = {}
        areas = {}
        for key, item in parts.items():
            fixed = cell | drive | ducts | {k: envelope(b, delta) for k, b in parts.items() if k != key}
            distances = gaps(envelope(item, delta), fixed)
            finish[key] = {k: distances[k] for k in
                           ("Front", "Rear", "Side_L", "Side_R", "Cover", "Rod", "Tower", *parts) if k != key}
            finish[key]["nearest_service"] = min(distances[k] for k in ducts)
        for key, side in (("L", 1), ("R", -1)):
            areas[key] = lap_area(parts["Rail_"+key], panel, cell["Side_"+key], side, delta)
        trials[str(delta)] = dict(strokes=stages, static_gaps_mm=finish, projected_areas_per_rail_mm2=areas)

    blocked = {}
    for label, a, b, expected in [
        ("panel_offset_y_2", panel.translate((0, 2, 0)), cell["Side_L"], 1367*3),
        ("panel_offset_z_minus_2_L", panel.translate((0, 0, -2)), left, 1367*16),
        ("panel_offset_z_minus_2_R", panel.translate((0, 0, -2)), right, 1367*16),
        ("panel_insertion_after_cover", envelope(panel, rise=LIFT), cell["Cover"],
         (1367*276-240*266+(4-math.pi)*12**2)*18),
        ("lower_still_present_L", lower, left, 1359*14*10),
        ("lower_still_present_R", lower, right, 1359*14*10),
        ("original_gauge_to_panel", old["Mandrel"], panel, 1359*272*3),
        ("lower_lift_after_panel", envelope(lower, rise=LIFT), panel, 1359*272*3),
        ("upper_lift_after_cover", envelope(upper, rise=LIFT), cell["Cover"],
         (1359*272-240*266+(4-math.pi)*12**2)*18),
    ]:
        amount = overlap(a, b)
        require(math.isclose(amount, expected, rel_tol=1e-8), f"Unexpected control {label}")
        blocked[label] = round(amount, 6)
    return {
        "scope": "C2 packaging only. Free gaps. No joint or load transfer.",
        "build123d": cad.__version__, "source_sha256": SOURCES,
        "script_sha256": sha256(Path(__file__).read_bytes()).hexdigest(),
        "step_sha256": sha256(file.read_bytes()).hexdigest(),
        "fixed_during_initial_lift": sorted(base), "stroke_mm": LIFT,
        "independent_translations_per_axis_mm": trials, "blocked_overlap_mm3": blocked,
        "functional_geometry": False, "manufacturing_release": False,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    result = study(args.source, args.output)
    (args.output/"result.json").write_text(json.dumps(result, indent=2, allow_nan=False)+"\n")
