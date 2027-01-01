"""Recheck shortlisted orientations using real layers and a range of overhang cones."""

import argparse
import hashlib
import json
import math
from pathlib import Path

import numpy as np

import layers


def screen(tri, frame, volume, height, *, starts=None):
    if not (
        np.allclose(frame @ frame.T, np.eye(3), rtol=0, atol=1e-12)
        and abs(np.linalg.det(frame) - 1) < 1e-12
    ):
        raise ValueError("Expected proper rotation")
    # Uniform summation order is essential for bit-identical shared edge points.
    rotated = np.einsum("ijk,lk->ijl", tri.astype(float), frame, optimize=False)
    out = layers.scan(rotated, "Z", height, starts=starts)
    out["part_axes_in_build_frame"] = None
    out["axis"] = "build Z"
    out["part_to_build"] = frame.tolist()
    projected = {angle: 0.0 for angle in (40, 45, 50)}
    total = 0.0
    for i in range(0, len(tri), 100000):
        a, b, c = tri[i : i + 100000].astype(float).transpose(1, 0, 2)
        normals = np.cross(b - a, c - a) / 2
        area = np.linalg.norm(normals, axis=1)
        # Classify ties in the original frame before subtracting rotated vertices.
        down = -(normals @ frame[2])
        total += np.abs(down).sum()
        for angle in projected:
            cutoff = math.cos(math.radians(angle)) + 8 * np.finfo(float).eps
            projected[angle] += down[down > area * cutoff].sum()
    bound = height * max(out["sample_fraction"], 1 - out["sample_fraction"]) * total
    if abs(out["volume_mm3"] - volume) > bound + 1e-9 * volume:
        raise ValueError("Layer volume outside quadrature bound")
    out.update(
        projected_mm2_by_cone_degrees=projected,
        quadrature_bound_mm3=bound,
        relative_error_pct=100 * (out["volume_mm3"] / volume - 1),
    )
    return out


def run(folder, label, *, starts=None):
    source = folder / "retained.stl"
    receipt = json.loads((folder / "reread.json").read_bytes())
    data = json.loads((folder / "orientation.json").read_bytes())
    with source.open("rb") as f:
        digest = hashlib.file_digest(f, "sha256").hexdigest()
    if digest != data["stl_sha256"]:
        raise ValueError("Stale orientation study")
    (row,) = [r for r in data["rows"] if r["label"] == label]
    tri = layers.mesh(source, receipt)
    volume = receipt["signed_volume_mm3"]
    layers.audit(tri, volume, receipt["surface_area_mm2"], 2)
    out = screen(tri, np.asarray(row["part_to_build"]), volume, 0.06, starts=starts)
    out.update(label=label, stl_sha256=digest)
    if not np.allclose(
        np.diff(out["bounds_mm"], axis=0)[0], row["envelope_mm"], rtol=1e-10
    ):
        raise ValueError("Projected dimensions disagree")
    if not math.isclose(
        out["projected_mm2_by_cone_degrees"][45], row["projected_mm2"], abs_tol=1e-6
    ):
        raise ValueError("Projection disagrees with orientation sweep")
    return out


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    p.add_argument("label")
    p.add_argument("output", type=Path)
    args = p.parse_args()
    result = run(args.folder, args.label)
    with args.output.open("x") as stream:
        json.dump(result, stream, indent=2, allow_nan=False)
        stream.write("\n")
