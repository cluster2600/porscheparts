"""Local female mould segment on the C2 sill. Assumed rigid tool, zero offsets."""
import argparse
from hashlib import sha256
import json
import math
from pathlib import Path
import sys

import build123d as cad

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
from check_step import CELL, load, require, screen, volume_common
from drape import STEP, patch


def run(out):
    face = patch()
    parts = load(STEP)
    require(parts.keys() == CELL, "Unexpected C2 cell")
    sill = parts["Sill_L"]
    x, y, width, span, top = 1727, 678, 48, 63, 780
    dy, dz = 200, 24
    centre = face.axis_of_rotation.position
    r = face.radius
    angle = math.asin((x+width-centre.X)/r) - math.asin((x-centre.X)/r)
    expected = r * angle * span
    blank = cad.Solid.make_box(width, span, top-720, cad.Plane((x, y, 720)))
    tool = blank.cut(sill)
    tool.label = "Sill_L_female_patch"
    require(not out.exists(), "Use a new STEP output")
    require(cad.export_step(tool, out, write_pcurves=False, timestamp="2026-12-16T00:00:00"),
            "Tool export failed")

    # Everything below uses the reimported solid.
    tool, = cad.import_step(out).solids()
    cavity, = tool.faces().filter_by(cad.GeomType.CYLINDER)
    area = (cavity & face).area
    require(tool.is_valid and len(tool.faces()) == 6 and
            math.isclose(area, expected, rel_tol=1e-9) and
            math.isclose(area, cavity.area, rel_tol=1e-9) and
            cavity.normal_at().Z < 0, "Missing conformal cavity")
    contact = screen({"tool": tool}, parts)
    require(contact["touches"] == 1 and contact["closest"][1] == "Sill_L", "Contact mismatch")

    # Negative control. A reverse Z penetration must displace the footprint times depth.
    penetration = volume_common(tool.translate((0, 0, -0.25)), sill)
    require(math.isclose(penetration, width * span * 0.25, abs_tol=1e-5),
            "Reverse interference control failed")

    # Superset of the continuous straight pull. At each x the tool spans z from
    # the cylinder to the flat back. Extend both +Y and +Z independently.
    end, = (f for f in tool.faces() if f.normal_at().Y < -0.999999)
    envelope = cad.Solid.extrude(end, (0, span+dy, 0)).fuse(
        cad.Solid.make_box(width, span+dy, dz, cad.Plane((x, y, top))))
    # The cylindrical contact continues to the sill's outboard edge at constant Z(x).
    curve, = envelope.faces().filter_by(cad.GeomType.CYLINDER)
    overlap = face.bounding_box().max.Y - y
    require(0 < overlap < dy and dz > 0 and
            math.isclose((curve & face).area, r * angle * overlap, rel_tol=1e-9),
            "Sill changed along the release direction")
    require(envelope.is_valid and len(envelope.solids()) == 1 and
            math.isclose(envelope.volume, (tool.volume/span + width*dz)*(span+dy), rel_tol=1e-9),
            "Pull envelope mismatch")
    sweep = screen({"envelope": envelope}, parts)
    require(sweep["touches"] == 1 and sweep["closest"][1] == "Sill_L", "Unexpected contact")
    other = screen({"envelope": envelope}, {k: v for k, v in parts.items() if k != "Sill_L"},
                   clearance=True)
    final = screen({"tool": tool.translate((0, dy, dz))}, parts, clearance=True)
    return {
        "scope": "Local rigid female segment on the provisional C2 Sill_L upper rear fillet",
        "input_sha256": sha256(STEP.read_bytes()).hexdigest(),
        "script_sha256": sha256(Path(__file__).read_bytes()).hexdigest(),
        "tool_sha256": sha256(out.read_bytes()).hexdigest(), "build123d": cad.__version__,
        "cylinder_axis_xz_mm": [centre.X, centre.Z], "radius_mm": r,
        "footprint_xy_mm": [[x, x+width], [y, y+span]], "flat_back_z_mm": top,
        "contact_area_mm2": area, "tool_volume_mm3": tool.volume,
        "common_volume_with_sill_mm3": volume_common(tool, sill),
        "reverse_0_25_mm_overlap_mm3": penetration, "initial": contact,
        "sill_y_extent_from_inboard_tool_edge_mm": overlap,
        "straight_pull_mm": [0, dy, dz], "conservative_envelope": sweep,
        "envelope_excluding_contact_part": other, "final": final,
        "full_mould": False, "manufacturing_authorised": False,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output_step", type=Path)
    print(json.dumps(run(parser.parse_args().output_step), indent=2, allow_nan=False))
