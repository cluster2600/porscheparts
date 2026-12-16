"""Compare down-facing projected area at fixed inclinations on the retained STL."""

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from measure import mesh


def rotation(roll, tilt):
    """Rows give the plate axes (at 45 degrees) and build direction in part coordinates."""
    r, t = np.deg2rad([roll, tilt])
    up = np.array([np.sin(t), np.sin(r) * np.cos(t), np.cos(r) * np.cos(t)])
    across = np.array([0.0, np.cos(r), -np.sin(r)])
    along = np.cross(across, up)
    return np.stack(((along - across) / np.sqrt(2), (along + across) / np.sqrt(2), up))


def sweep(tris, pairs):
    frames = np.array([rotation(*p) for p in pairs])
    if not np.allclose(np.linalg.det(frames), 1.0) or not np.allclose(
        frames @ frames.transpose(0, 2, 1), np.eye(3)
    ):
        raise ValueError("Invalid rigid frame")
    cutoffs = [40, 45, 50]
    low = np.full((len(pairs), 3), np.inf)
    high = -low
    projected = np.zeros((len(pairs), len(cutoffs)))
    for start in range(0, len(tris), 120000):
        tri = tris[start : start + 120000].astype(float)
        normals = 0.5 * np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
        area = np.linalg.norm(normals, axis=1)
        if np.any(area <= 0):
            raise ValueError("Use the retained STL")
        limits = np.outer(area, np.cos(np.deg2rad(cutoffs)))
        xyz = tri.reshape(-1, 3)
        for i, frame in enumerate(frames):
            lengths = -(normals @ frame[2])
            for j in range(len(cutoffs)):
                projected[i, j] += np.sum(lengths, where=lengths > limits[:, j])
            for j in range(3):
                value = xyz @ frame[j]
                low[i, j] = min(low[i, j], value.min())
                high[i, j] = max(high[i, j], value.max())
    return [
        dict(
            roll_deg=r,
            tilt_deg=t,
            part_to_build=frames[i].tolist(),
            envelope_mm=(high[i] - low[i]).tolist(),
            projected_mm2=dict(zip(map(str, cutoffs), projected[i].tolist())),
        )
        for i, (r, t) in enumerate(pairs)
    ]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    pairs = [
        (r, t)
        for r in [0, 30, 40, 45, 50, 55, 60, 75, 90, 120, 135, 150, 180, -45, -60, -90]
        for t in [0, 15, 30, 45, 50, 55, 60, 75]
    ] + [(0, 90)]
    with args.file.open("rb") as f:
        pin = hashlib.file_digest(f, "sha256").hexdigest()
    rows = sweep(mesh(args.file), pairs)
    with args.output.open("x") as f:
        json.dump(
            dict(
                stl_sha256=pin,
                scope="Sum projected triangle areas facing down within 40, 45 and 50 degrees of -Z. Multiple surfaces count at overlapping locations. No support volume or thermal calculation.",
                rows=rows,
            ),
            f,
            indent=2,
            allow_nan=False,
        )
        f.write("\n")
