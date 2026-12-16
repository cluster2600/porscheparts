"""C2 design experiment. Interrupt the tunnel below the linkage, stage the gauges."""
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


def screen(shape, fixed, touches=()):
    contacts, nearest = [], (math.inf, None)
    for name, body in fixed.items():
        gap = shape.distance_to(body)
        require(math.isfinite(gap) and gap >= 0, "Invalid gap")
        if gap <= EPS or not shape.bounding_box().wrapped.IsOut(body.bounding_box().wrapped):
            require(overlap(shape, body) < 1e-5, f"Penetration into {name}")
        if gap <= EPS:
            contacts.append(name)
        nearest = min(nearest, (gap, name))
    require(set(contacts) == set(touches), f"Unexpected contacts {contacts}")
    return dict(count=len(fixed), closest=nearest[1], gap_mm=round(nearest[0], 6), contacts=sorted(contacts))


def box(x, half_y, bottom, top):
    return cad.Solid.make_box(2267-2*x, 2*half_y, top-bottom, cad.Plane((x, -half_y, bottom)))


def path(solid):
    """Exact union for a straight vertical translation of a solid axis-aligned box."""
    b = solid.bounding_box()
    require(len(solid.faces()) == 6 and math.isclose(solid.volume, math.prod(b.size), rel_tol=1e-10),
            "Expected an axis-aligned block")
    return cad.Solid.make_box(b.size.X, b.size.Y, b.size.Z+LIFT, cad.Plane(b.min))


def study(source, out):
    for name, expected in SOURCES.items():
        require(sha256((source/name).read_bytes()).hexdigest() == expected, "Unexpected F3 input")
    out.mkdir(exist_ok=False, parents=True)
    cell, old, drive, ducts = (read(source/name) for name in SOURCES)
    cell["Divider"] = box(449, 139, 294, 297)
    cell = write(out/"cell-lower-c2.step", "C2_Lower_Study", cell)
    tools = write(out/"gauges.step", "Sequential_Gauges", {
        "Lower": box(454, 136, 200, 291), "Upper": box(454, 136, 300, 443)})
    panel = cell["Divider"]
    lower, upper = tools["Lower"], tools["Upper"]
    without = {k: v for k, v in cell.items() if k != "Divider"}
    open_cell = {k: v for k, v in without.items() if k not in
                 ("Cover", "Header_F", "Header_R", "Roof_L", "Roof_R")}
    fixed = open_cell | {k: v for k, v in old.items() if k != "Mandrel"}
    closed = fixed | {"Divider": panel}
    headroom = min(part.bounding_box().min.Z + LIFT for part in (lower, panel, upper)) - max(
        p.bounding_box().max.Z for p in closed.values())
    require(headroom > 0, "Lift ends below obstructions")
    joints = ["Side_L", "Side_R", "Front", "Rear"]
    results = {
        "lower_in_place": screen(lower, fixed),
        "lower_lift_before_divider": screen(path(lower), fixed),
        "divider_insertion_without_gauges": screen(path(panel), fixed, joints),
        "upper_in_place": screen(upper, closed),
        "upper_lift_before_lid": screen(path(upper), closed),
        "divider_in_complete_cell": screen(panel, without, joints),
        "divider_to_c2_drive": screen(panel, drive),
        "divider_to_ducts": screen(panel, ducts),
    }
    # Intersections of the finite rectangular end faces, including the drilled rear wall.
    areas = {}
    for name in joints:
        end, = (f for f in panel.faces() if abs(f.center().Z - 295.5) < EPS
                and without[name].distance_to(f.center()) < EPS)
        seat, = (f for f in without[name].faces() if f.distance_to(end.center()) < EPS)
        areas[name] = (end & seat).area
        require(math.isclose(areas[name], end.area, abs_tol=1e-5), "Partial edge contact")
    checks = {}
    shifted = panel.translate((0, .25, 0))
    positive_web = max((without[n] for n in joints[:2]), key=lambda w: w.center().Y)
    for name, a, b, expected in [
        ("panel_offset_y_025", shifted, positive_web, 1369*.25*3),
        ("old_gauge_in_divider", old["Mandrel"], panel, 1359*272*3),
        ("lower_lift_after_divider", path(lower), panel, 1359*272*3),
        ("upper_lift_after_lid", path(upper), cell["Cover"], (1359*272-240*266+(4-math.pi)*12**2)*18),
    ]:
        vol = overlap(a, b)
        require(math.isclose(vol, expected, rel_tol=1e-8), f"Control mismatch {name}")
        checks[name] = round(vol, 6)
    return {
        "scope": "C2 static packaging study only. Zero panel edge allowance. No joint designed.",
        "build123d": cad.__version__, "source_sha256": SOURCES,
        "output_sha256": {p.name: sha256(p.read_bytes()).hexdigest() for p in sorted(out.glob("*.step"))},
        "script_sha256": sha256(Path(__file__).read_bytes()).hexdigest(),
        "lift_mm": LIFT, "minimum_lift_endpoint_above_obstacles_mm": round(headroom, 6),
        "stationary_during_lower_lift": sorted(fixed), "cell_solids": len(cell),
        "divider_z_mm": [294, 297], "clear_height_above_floor_mm": 97,
        "ideal_edge_contacts_mm2": areas, "checks": results, "blocked_overlap_mm3": checks,
        "functional_geometry": False, "manufacturing_release": False,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    result = study(args.source, args.output)
    (args.output/"result.json").write_text(json.dumps(result, indent=2, allow_nan=False)+"\n")
