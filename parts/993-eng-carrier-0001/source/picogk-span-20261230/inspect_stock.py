"""Probe the landing and end stock on an independently audited STL."""

import argparse
from hashlib import file_digest
import json
from pathlib import Path

import numpy as np

import layers
from study import centres, inputs


def section(tri, axis, level):
    a = tri[:, :, axis]
    live = (a.min(1) < level) & (a.max(1) > level)
    if np.any(a == level):
        raise ValueError("Plane through vertex")
    block = tri[live].astype(float)[:, :, layers.AXES["XYZ"[axis]]]
    return layers.section(block, level)[0]


def probe(folder, which):
    nominal, corners = inputs()
    if which != "nominal" and not 0 <= int(which) < len(corners):
        raise ValueError("Unknown case")
    d = nominal if which == "nominal" else corners[int(which)]
    source = folder / "retained.stl"
    receipt = json.loads((folder / "reread.json").read_bytes())
    tri = layers.mesh(source, receipt)
    layers.audit(tri, receipt["signed_volume_mm3"], receipt["surface_area_mm2"], 2)
    with source.open("rb") as stream:
        digest = file_digest(stream, "sha256").hexdigest()
    bounds = np.array([tri.min((0, 1)), tri.max((0, 1))])
    s = d["span"] / 2
    z = d["middle_to_tube_line"]
    ideal = np.array([[-s - 19, -56, -22], [s + 19, 56, z + 19]])
    if abs(bounds - ideal).max() > 0.2:
        raise ValueError("Check design envelope or units")
    rows = []
    for axis, plane, targets in [
        (2, -8.52731, centres(d)),
        (1, 35.91637, [[z, -s], [z, s]]),
    ]:
        pieces = section(tri, axis, plane)
        for target in targets:
            pts = np.array([g.centroid.coords[0] for g in pieces.geoms])
            distances = np.linalg.norm(pts - target, axis=1)
            shortest = int(distances.argmin())
            if distances[shortest] > 0.2:
                raise ValueError("Stock feature missing or shifted")
            rows.append(
                dict(
                    plane="XYZ"[axis],
                    level_mm=plane,
                    coordinates="XY" if axis == 2 else "ZX",
                    expected_mm=target,
                    centroid_mm=pts[shortest].tolist(),
                    centre_difference_mm=distances[shortest],
                )
            )
    return dict(
        stl_sha256=digest,
        corner=which,
        bounds_mm=bounds.tolist(),
        sections=rows,
        scope="Design check only. Slice centroids include fillet and meshing effects. The 0.2 mm diagnostic screen is unrelated to fit tolerances.",
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    p.add_argument("case")
    args = p.parse_args()
    data = probe(args.folder, args.case)
    with (args.folder / "features.json").open("x") as stream:
        json.dump(data, stream, indent=2, allow_nan=False)
        stream.write("\n")
