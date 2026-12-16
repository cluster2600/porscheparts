"""Reopen F3 STEP assemblies and check packaging, independently of the generator."""
import argparse
import hashlib
import itertools
import json
import math
from pathlib import Path

import build123d as cad
from OCP.BRepAlgoAPI import BRepAlgoAPI_Common
from OCP.BRepCheck import BRepCheck_Analyzer
from OCP.BRepGProp import BRepGProp
from OCP.GProp import GProp_GProps

from interfaces import audit


# Fixtures taken from the September concept in design millimetres. Each entry
# specifies centre, full dimensions and cylinder axis (None for a box).
C2 = {"Rod": ((1360, 0, 335), (1300, 42, 42), 0),
      "Tower": ((980, 0, 430), (220, 250, 180), None)}
C4 = {"Tube": ((905, 0, 310), (2150, 150, 150), 0),
      "Shaft": ((905, 0, 310), (2150, 105, 105), 0),
      "Guide": ((905, 92, 392), (1890, 32, 32), 0),
      "Diff": ((-120, 0, 285), (330, 430, 240), None),
      "Axle": ((0, 0, 310), (90, 1510, 90), 1)}
DUCTS = {name: ((1200, y, 252), (1320, 28, 28), 0) for name, y in
         zip(("BrakeFuel", "Wiring", "Park_L", "Park_R"), (225, -225, 265, -265))}
TOOLS = {"Mandrel": ((1133.5, 0, 321.5), (1359, 272, 243), None),
         "Platen": ((1135, 0, 128), (1610, 1264, 70), None),
         "Cheek_L": ((1085, 814.5, 270.5), (930, 55, 195), None),
         "Cheek_R": ((1085, -814.5, 270.5), (930, 55, 195), None)}
PULL = {"Mandrel": (0, 0, 1300), "Platen": (0, 0, -300),
        "Cheek_L": (0, 300, 0), "Cheek_R": (0, -300, 0)}
CELL = {"Floor", "Front", "Rear", "Cover", "Header_F", "Header_R"} | {
    f"{label}_{side}" for side in "LR"
    for label in ("Sill", "Side", "Foot", "Support1", "Support2", "Ramp", "Roof")}
EXCLUDE = {"Cover", "Header_F", "Header_R", "Roof_L", "Roof_R"}
EPS = 1e-6  # Numerical screen in mm, never an engineering allowance.
VOLUME_EPS = 1e-5  # mm³


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def load(path):
    raw = path.read_bytes().strip()
    require(raw.startswith(b"ISO-10303-21;") and raw.endswith(b"END-ISO-10303-21;"),
            f"Incomplete STEP input: {path.name}")
    assembly = cad.import_step(path)
    parts = {p.label: p for p in assembly.children}
    require(parts and len(parts) == len(assembly.children) == len(assembly.solids()),
            f"{path.name}: missing solids or duplicate labels")
    require(assembly.location == cad.Location(), f"{path.name}: displaced root")
    for name, part in parts.items():
        require(name and part.is_valid and len(part.solids()) == 1,
                f"{path.name}: invalid component {name}")
        solid = part.solids()[0]
        solid.label = name
        volume = solid.volume
        box = solid.bounding_box()
        require(volume > 0 and all(math.isfinite(x) for x in (*box.min, *box.max, volume)),
                f"{path.name}: invalid volume or bounds for {name}")
        parts[name] = solid
    return parts


def check_box(solid):
    faces = solid.faces()
    box = solid.bounding_box()
    require(len(faces) == 6 and all(f.geom_type == cad.GeomType.PLANE and
            not f.inner_wires() and len(f.edges()) == 4 and
            max(map(abs, f.normal_at())) > 1 - 1e-12 for f in faces) and
            math.isclose(solid.volume, math.prod(box.size), rel_tol=1e-10),
            f"{solid.label}: expected one complete plane on each side of an axis-aligned box")
    return box


def check_fixture(group, expected):
    require(group.keys() == expected.keys(), f"Unexpected fixtures {list(group)}")
    for name, solid in group.items():
        centre, size, axis = expected[name]
        box = solid.bounding_box()
        require(math.dist(box.center(), centre) < EPS and math.dist(box.size, size) < EPS,
                f"{name}: fixture moved or resized")
        if axis is None:
            check_box(solid)
        else:
            area = math.pi * (size[2] / 2) ** 2
            require(len(solid.faces()) == 3 and len(solid.faces().filter_by(cad.GeomType.CYLINDER)) == 1
                    and math.isclose(solid.volume, area * size[axis], rel_tol=1e-10),
                    f"{name}: expected a solid cylindrical envelope")


def volume_common(a, b):
    op = BRepAlgoAPI_Common(a.wrapped, b.wrapped)
    require(op.IsDone() and not op.Shape().IsNull() and BRepCheck_Analyzer(op.Shape()).IsValid(),
            f"Boolean failed on {a.label} and {b.label}")
    props = GProp_GProps()
    BRepGProp.VolumeProperties_s(op.Shape(), props)
    return props.Mass()


def screen(left, right=None, *, clearance=False, connected=False):
    pairs = (itertools.combinations(left.items(), 2) if right is None
             else itertools.product(left.items(), right.items()))
    # Run a Boolean for every overlapping pair of bounding boxes, including
    # full containment. A distance between boundaries alone can miss nesting.
    boxes = {id(s): s.bounding_box().wrapped for group in (left, right or {}) for s in group.values()}
    count = booleans = 0
    contacts = []
    best = math.inf
    for (key, a), (other, b) in pairs:
        count += 1
        gap = a.distance_to(b)
        require(math.isfinite(gap) and gap >= 0, f"Invalid distance for {key}, {other}")
        if gap < best:
            best, closest = gap, [key, other]
        if gap <= EPS or not boxes[id(a)].IsOut(boxes[id(b)]):
            booleans += 1
            common = volume_common(a, b)
            require(abs(common) <= VOLUME_EPS, f"{key} / {other} overlap {common} mm3")
        if gap <= EPS:
            contacts.append({key, other})
            require(not clearance, f"{key} / {other} clearance {gap} mm")
    require(count, "Empty pair screen")
    if connected:
        # Even a single-point contact counts here. This cannot verify joints.
        reached = {next(iter(left))}
        while reached != left.keys():
            prior = len(reached)
            for pair in contacts:
                if pair & reached:
                    reached.update(pair)
            require(len(reached) > prior, f"Disconnected components {sorted(left.keys() - reached)}")
    return {"pairs": count, "booleans": booleans, "touches": len(contacts),
            "minimum_mm": round(best, 6), "closest": closest}


def sweep(tools):
    """For a box moving along a principal axis the union is itself a box."""
    check_fixture(tools, TOOLS)
    swept = {}
    for name, solid in tools.items():
        box = solid.bounding_box()
        shift = cad.Vector(*PULL[name])
        size = box.size + cad.Vector(*(abs(v) for v in shift))
        swept[name] = (cad.Pos(box.center() + shift * 0.5) * cad.Box(*size)).solids()[0]
    return swept


def controls():
    """Known September clashes, plus touching and separated boxes."""
    cover = cad.Pos(1205, 0, 455) * cad.Box(1550, 330, 18)
    tower = cad.Pos(980, 0, 430) * cad.Box(220, 250, 180)
    closure = cad.Pos(430, 0, 317.5) * cad.Box(38, 330, 275)
    tube = cad.Pos(905, 0, 310) * cad.Cylinder(75, 2150, rotation=(0, 90, 0))
    for a, b, expected in [(cover, tower, 220 * 250 * 18), (tube, closure, math.pi * 75**2 * 38),
                           (cad.Box(10, 10, 10), cad.Box(2, 3, 4), 24)]:
        require(math.isclose(volume_common(a, b), expected, rel_tol=1e-10), "Collision control failed")
        try:
            screen({"a": a, "b": b})
        except ValueError as error:
            if "overlap" not in str(error):
                raise
        else:
            raise ValueError("Missed collision")
    for gap in (0, 2):
        result = screen({"lid": cover, "copy": cad.Pos(0, 0, 18 + gap) * cover}, clearance=gap > 0)
        require(result["minimum_mm"] == gap, "Contact control failed")


def check(folder):
    controls()
    references = audit()
    names = ("cell", "c4", "drive_c2", "drive_c4", "services", "tools")
    files = {k: folder / f"{k}.step" for k in names}
    parts = {k: load(p) for k, p in files.items()}
    ducts, tools = parts["services"], parts["tools"]
    check_fixture(ducts, DUCTS)
    pulls = sweep(tools)
    report = {
        "scope": "Assumed static packages and continuous tool paths. No physical qualification.",
        "clearance_numerical_floor_mm": EPS,
        "boolean_numerical_limit_mm3": VOLUME_EPS,
        "build123d": cad.__version__,
        "sha256": {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in files.values()},
        "controls_passed": True,
        "duct_pairs": screen(ducts, clearance=True),
        "tool_translation_mm": PULL,
        "tool_pairs": screen(tools),
        "sweep_pairs": screen(pulls, clearance=True),
    }
    for variant, cell, fixtures in [("c2", parts["cell"], C2), ("c4", parts["c4"], C4)]:
        drive = parts["drive_" + variant]
        check_fixture(drive, fixtures)
        require(cell.keys() == CELL, f"Check components: {sorted(cell.keys() ^ CELL)}")
        check_fixture({"Floor": cell["Floor"]}, {"Floor": ((1135, 0, 180), (1610, 1264, 34), None)})
        horizontal = [f for f in cell["Floor"].faces() if abs(f.normal_at().Z) > 1 - 1e-12]
        areas = [f.area for f in horizontal]
        heights = sorted(round(f.center().Z, 6) for f in horizontal)
        require(heights == [163, 197] and all(abs(area - 1610 * 1264) < 1e-5 for area in areas),
                "Incomplete upper or lower floor plane")
        before_lid = {k: v for k, v in cell.items() if k not in EXCLUDE}
        report[variant] = {
            "floor_faces_z_mm": heights,
            "floor_face_area_each_mm2": round(areas[0], 6),
            "cell_pairs": screen(cell, connected=True),
            "drive_cell": screen(drive, cell, clearance=True),
            "duct_cell": screen(ducts, cell, clearance=True),
            "duct_drive": screen(ducts, drive, clearance=True),
            "tool_exclusions": sorted(cell.keys() - before_lid.keys()),
            "tools_cell": screen(tools, before_lid),
            "sweeps_cell": screen(pulls, before_lid),
        }
    gauge = cad.Edge.make_line(*references["gauge"]["endpoints_mm"])
    for group in ("cell", "drive_c2", "services"):
        gaps = [gauge.distance_to(s) for s in parts[group].values()]
        require(all(math.isfinite(v) and v > EPS for v in gaps), "C2 gauge obstructed")
        report["c2"][f"assumed_gauge_to_{group}_mm"] = round(min(gaps), 6)
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dir", type=Path, required=True)
    print(json.dumps(check(parser.parse_args().dir), indent=2, allow_nan=False))
