"""Compare a diagonal family and inverted inclinations close to island onset."""

import argparse
import json
from pathlib import Path

import layers
import numpy as np
import shapely as sh
import support_map
import tilt
from face_check import NEW_SHA
from h8 import require, sha


def describe(shape, z, frame):
    """A point of large clearance inside the section, not a support contact."""
    circle = sh.maximum_inscribed_circle(shape, tolerance=0.001)
    centre, edge = np.asarray(circle.coords)
    require(shape.contains(sh.Point(centre)), "Invalid slice witness")
    build = np.r_[centre, z]
    return {
        "section_area_mm2": shape.area,
        "in_section_radius_mm": float(np.linalg.norm(centre - edge)),
        "section_point_build_mm": build.tolist(),
        "section_point_part_mm": (build @ frame).tolist(),
    }


def rotation(degrees, inverted=False):
    roll, angle = np.deg2rad([180 if inverted else -135, degrees])
    across = np.array([0, np.cos(roll), -np.sin(roll)])
    up = np.array(
        [np.sin(angle), np.sin(roll) * np.cos(angle), np.cos(roll) * np.cos(angle)]
    )
    along = np.cross(across, up)
    if inverted:
        return np.stack([along, across, up])
    return np.array([(along - across) / np.sqrt(2), (along + across) / np.sqrt(2), up])


def run(folder, degrees=0, inverted=False):
    require(not inverted or degrees > 0, "Expected nonzero inverted tilt")
    starts = []
    if degrees == 0:
        result = tilt.run(folder, "roll-135_tilt+0_yaw+45", starts=starts)
    else:
        stl = folder / "retained.stl"
        require(sha(stl) == NEW_SHA, "Unexpected surface")
        audit = json.loads((folder / "reread.json").read_bytes())
        tri = layers.mesh(stl, audit)
        volume = audit["signed_volume_mm3"]
        layers.audit(tri, volume, audit["surface_area_mm2"], 2)
        frame = rotation(degrees, inverted)
        result = tilt.screen(tri, frame, volume, 0.06, starts=starts)
        span = np.diff(result["bounds_mm"], axis=0)[0]
        result.update(
            stl_sha256=NEW_SHA,
            envelope_mm=span.tolist(),
            label=f"roll+180_tilt+{degrees}"
            if inverted
            else f"roll-135_tilt+{degrees}_yaw+45",
            projected_mm2=result["projected_mm2_by_cone_degrees"][45],
        )
        require(np.all(span <= [650, 650, 780]), "Outside study box")
        result["vertical_paths"], _ = support_map.probe(tri, result, frame, volume)
        result["ray_pitch_mm"] = support_map.PITCH
        result["ray_phase"] = support_map.PHASE.tolist()
    require(
        result["stl_sha256"] == NEW_SHA
        and len(starts) == result["base_components"] + result["new_island_count"],
        "Wrong stock or incomplete record",
    )
    frame = np.asarray(result["part_to_build"])
    result["starts"] = [
        dict(layer=k, **describe(part, z, frame)) for k, z, part in starts
    ]
    result["scope"] = (
        "First-layer regions and new islands only. Coordinates are witnesses "
        "inside sampled sections, not attachment points or machine instructions."
    )
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--tilt", type=int, default=0, choices=[0, 46, 49, 60, 71, 72, 73])
    p.add_argument("--inverted", action="store_true")
    args = p.parse_args()
    out = run(args.folder, args.tilt, args.inverted)
    with args.output.open("x") as stream:
        json.dump(out, stream, indent=2, allow_nan=False)
        stream.write("\n")
