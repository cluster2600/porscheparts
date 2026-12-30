"""Compare nearby rolls with the same STL, tilt and nominal layer thickness."""

import argparse
import json
from pathlib import Path

import numpy as np

from face_check import NEW_SHA
from h8 import require, sha
import layers
import tilt


def rotation(degrees):
    r, t = np.deg2rad([degrees, 75])
    across = np.array([0, np.cos(r), -np.sin(r)])
    up = np.array([np.sin(t), np.sin(r) * np.cos(t), np.cos(r) * np.cos(t)])
    return np.stack([np.cross(across, up), across, up])


def trial(folder, degrees):
    path = folder / "retained.stl"
    audit = json.loads((folder / "reread.json").read_bytes())
    require(
        sha(path) == NEW_SHA and audit["input_surface_pass"] and audit["genus"] == 0,
        "Wrong nominal blank",
    )
    tri = layers.mesh(path, audit)
    volume = audit["signed_volume_mm3"]
    layers.audit(tri, volume, audit["surface_area_mm2"], 2)
    out = tilt.screen(tri, rotation(degrees), volume, 0.06)
    span = np.diff(out["bounds_mm"], axis=0)[0]
    out.update(
        roll_deg=degrees,
        tilt_deg=75,
        stl_sha256=NEW_SHA,
        envelope_mm=span.tolist(),
        spare_mm_small_box=([650, 650, 780] - span).tolist(),
    )
    return out


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("degrees", type=int, choices=[179, 177, 174, 170])
    args = p.parse_args()
    d = trial(args.folder, args.degrees)
    with args.output.open("x") as stream:
        json.dump(d, stream, indent=2, allow_nan=False)
        stream.write("\n")
    print(
        args.degrees,
        d["new_island_count"],
        d["largest_added_footprints"][0],
        d["sum_added_mm2"],
    )
