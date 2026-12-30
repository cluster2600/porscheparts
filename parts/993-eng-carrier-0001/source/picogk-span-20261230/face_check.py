"""Check both sides of both end stocks on the audited nominal 0.25 mm STLs.

The circular R15 clamp envelope contains every selected 3 mm support square.
A circumscribed polygon adds at least 0.001 mm of margin. A projected cover
with no overlaps and outward normals makes each end face single-valued in Y.
Bound its deviation by all corners of all intersecting triangles, including
corners outside the polygon. A point in a selected H8 square witnesses the bulge.
"""

import argparse
import json
import math
from pathlib import Path

import numpy as np
import shapely as sh
from verify_patch import read

OLD_SHA = "0f9d6939b5e90d73da6cc048e89a56506deddc55558c2b0af2339963ecac6842"
NEW_SHA = "75562dbb04f852380d8b029e92f0e8ab6acd00529a59344104ec8f321e249740"
APOTHEM = 15.001
FOOTPRINT = sh.buffer(sh.Point(0, 0), APOTHEM / math.cos(math.pi / 128), quad_segs=32)


def face(tri, side, sign):
    """Input triangles must include the entire end. Coordinates are in mm."""
    xc = side * 374
    xz = tri[:, :, (0, 2)] - [xc, 19]
    projected = sh.polygons(xz)
    mask = (sign * tri[:, :, 1]).max(axis=1) >= 0
    mask &= sh.intersects(projected, FOOTPRINT)
    p, t = projected[mask], tri[mask]
    if not len(t) or not (sign * t[:, :, 1] > 0).all():
        raise ValueError("Missing or ambiguous end")
    normals = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
    if not (sign * normals[:, 1] > 0).all():
        raise ValueError("Reversed or edge-on face")
    if not sh.coverage_is_valid(p) or not sh.covers(
        sh.coverage_union_all(p), FOOTPRINT
    ):
        raise ValueError("Overlapping or incomplete end coverage")

    # Inside the 3 mm square centred at (±369, 16.5) on the clamp grid.
    hit = sh.intersects_xy(p, -5 * side, -2.5)
    if not hit.any():
        raise ValueError("Missing clamp sample")
    n, a = normals[hit], t[hit, 0]
    y = (
        a[:, 1]
        - (n[:, 0] * (side * 369 - a[:, 0]) + n[:, 2] * (16.5 - a[:, 2])) / n[:, 1]
    )
    if np.ptp(y) > 1e-10:
        raise ValueError("Multiple clamp heights")
    dy = sign * t[:, :, 1] - 36
    flat = sh.coverage_union_all(p[(dy == 0).all(axis=1)])
    return {
        "nominal_centre_mm": [xc, sign * 36, 19],
        "triangles": len(t),
        "sample_xyz_mm": [side * 369, float(y[0]), 16.5],
        "sample_outward_mm": float(sign * y[0] - 36),
        "maximum_absolute_offset_bound_mm": float(abs(dy).max()),
        "coplanar_projected_area_mm2": sh.intersection(FOOTPRINT, flat).area,
        "coplanar_cover": bool(sh.covers(flat, FOOTPRINT)),
    }


def inspect(path, expected):
    tri, digest = read(path)
    if digest != expected:
        raise ValueError("Unrecognized end stock SHA-256")
    faces = []
    for side in (-1, 1):
        end = tri[(side * tri[:, :, 0]).max(axis=1) >= 358].astype(float)
        faces.extend(face(end, side, sign) for sign in (-1, 1))
    return {"stl_sha256": digest, "faces": faces}


def compare(original, corrected):
    old = inspect(original, OLD_SHA)
    new = inspect(corrected, NEW_SHA)
    for f in old["faces"]:
        if (
            f["sample_outward_mm"] <= 0
            or f["coplanar_cover"]
            or f["sample_outward_mm"] != f["maximum_absolute_offset_bound_mm"]
        ):
            raise ValueError("Original bulge not reproduced")
    for f in new["faces"]:
        if f["maximum_absolute_offset_bound_mm"] != 0 or not f["coplanar_cover"]:
            raise ValueError("Corrected face is not entirely planar at the datum")
    return {
        "scope": "Four end faces within the nominal clamp envelopes only. Only positive Y is fixed in H8.",
        "manufacturing_authorized": False,
        "clamp_radius_mm": 15,
        "polygon_sides": 128,
        "polygon_apothem_mm": APOTHEM,
        "polygon_area_mm2": FOOTPRINT.area,
        "original": old,
        "corrected": new,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("original", "corrected", "output"):
        parser.add_argument(key, type=Path)
    args = parser.parse_args()
    report = compare(args.original, args.corrected)
    with args.output.open("x") as stream:
        json.dump(report, stream, indent=2, allow_nan=False)
        stream.write("\n")
    for key in ("original", "corrected"):
        rows = report[key]["faces"]
        print(
            key,
            "maximum absolute offset bound (mm)",
            max(f["maximum_absolute_offset_bound_mm"] for f in rows),
        )
