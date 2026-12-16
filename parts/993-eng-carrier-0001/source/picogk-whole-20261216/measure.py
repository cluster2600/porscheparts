"""Read back the exported binary STL in mm. No calls to the geometry generator."""

import argparse
import hashlib
import json
import struct
from pathlib import Path

import numpy as np


def mesh(path):
    with path.open("rb") as f:
        f.seek(80)
        (count,) = struct.unpack("<I", f.read(4))
    if count == 0 or path.stat().st_size != 84 + 50 * count:
        raise ValueError("Invalid binary STL")
    return np.memmap(path, dtype="u1", mode="r", offset=84).view(
        "(3,)<f4,(3,3)<f4,<u2"
    )["f1"]


def cross(a, b):
    return a[..., 0] * b[..., 1] - a[..., 1] * b[..., 0]


def radii(tris, height, count=128, axial=False):
    """Intersect triangles with a plane then cast rays in that plane."""
    tri = tris[(tris[:, :, 2].min(1) <= height) & (tris[:, :, 2].max(1) > height)]
    i, j = np.where(
        (tri[:, :, 2] > height) != (np.roll(tri[:, :, 2], -1, axis=1) > height)
    )
    if not len(i) or len(i) != 2 * len(tri):
        raise ValueError("No complete plane section")
    a, b = tri[i, j], tri[i, (j + 1) % 3]
    xy = a[:, :2] + (b - a)[:, :2] * ((height - a[:, 2]) / (b - a)[:, 2])[:, None]
    start, end = xy[::2], xy[1::2]
    d = end - start
    theta = (np.arange(count) + 0.137) * 2 * np.pi / count
    rays = np.stack((np.cos(theta), np.sin(theta)), axis=-1)
    if axial:
        rays = np.array([[0.0, 1.0], [0.0, -1.0]])
    denom = cross(rays[:, None], d)
    with np.errstate(divide="ignore", invalid="ignore"):
        ratio = cross(start, rays[:, None]) / denom
        t = cross(start, d) / denom
    dist = np.where((ratio >= 0) & (ratio <= 1) & (t > 0), t, np.inf).min(axis=1)
    if not np.isfinite(dist).all():
        raise ValueError("Missing bore wall")
    return dist, rays


def sections(tris, heights, radius):
    rows = []
    for z in heights:
        dist, rays = radii(tris, z)
        diam = dist[:64] + dist[64:]
        pts = dist[:, None] * rays
        rhs = np.einsum("ij,ij->i", pts, pts)
        a = np.column_stack((2 * pts, np.ones(len(pts))))
        fit, _, rank, _ = np.linalg.lstsq(a, rhs, rcond=None)
        if rank != 3:
            raise ValueError("Circle fit is singular")
        rows.append(
            [diam.min(), diam.max(), abs(dist - radius).max(), np.linalg.norm(fit[:2])]
        )
    m = np.array(rows)
    return dict(
        sections_mm=heights,
        nominal_diameter_mm=2 * radius,
        diameter_min_mm=m[:, 0].min(),
        diameter_max_mm=m[:, 1].max(),
        max_radial_error_mm=m[:, 2].max(),
        max_centre_offset_mm=m[:, 3].max(),
    )


def axial_clearance(tri, r):
    """Minimum planar distance to any projected facet within a local box."""
    if not len(tri):
        return r
    pts = tri[:, :, :2]
    delta = np.roll(pts, -1, axis=1) - pts
    sign = cross(pts, delta)
    inside = (sign.min(axis=1) >= 0) | (sign.max(axis=1) <= 0)
    if np.any(inside & (sign.sum(axis=1) != 0)):
        return 0.0
    dd = np.einsum("ijk,ijk->ij", delta, delta)
    dot = np.einsum("ijk,ijk->ij", pts, delta)
    alpha = np.clip(-dot / np.where(dd == 0, 1, dd), 0, 1)
    nearest = pts + alpha[:, :, None] * delta
    return min(r, float(np.sqrt(np.einsum("ijk,ijk->ij", nearest, nearest).min())))


def inspect(file, geometry):
    tri = mesh(file)
    # A single pass over X bounds keeps each bore query local.
    lo, hi = tri[:, :, 0].min(1), tri[:, :, 0].max(1)
    box = np.stack([tri.min((0, 1)), tri.max((0, 1))]).astype(float)
    if not np.isfinite(box).all():
        raise ValueError("Invalid STL coordinates")

    def local(x, y, r, axis):
        block = tri[(hi >= x - r - 1) & (lo <= x + r + 1)].astype(float)
        if axis == "Y":
            block = block[:, :, [0, 2, 1]]
        block -= [x, y, 0.0]
        return block[
            (block[:, :, 1].min(1) <= r + 1) & (block[:, :, 1].max(1) >= -r - 1)
        ]

    rows = []

    def bore(kind, x, y, r, axis, planes):
        block = local(x, y, r, axis)
        rows.append(
            dict(
                kind=kind,
                axis=axis,
                coordinates_mm=[x, y],
                inscribed_axial_radius_mm=axial_clearance(block, r + 1),
                **sections(block, planes, r),
            )
        )

    pad = [-3.61, -1.03, 0.123, 2.09, 3.61]
    for x in geometry["end_centres_x_mm"]:
        bore(
            "eye",
            x,
            0,
            geometry["end_bore_radius_mm"],
            "Y",
            [-22.37, -11.13, 0.123, 11.13, 22.37],
        )
    for x, y in geometry["central_bolt_centres_xy_mm"]:
        bore("bolt", x, y, geometry["central_bore_radius_mm"], "Z", pad)
    for x in geometry["central_opening_centres_x_mm"]:
        bore("opening", x, 0, geometry["central_opening_radius_mm"], "Z", pad)
    for x, y in geometry["secondary_centres_xy_mm"]:
        bore(
            "secondary",
            x,
            y,
            geometry["secondary_radius_mm"],
            "Z",
            [-21.41, -9.13, 0.123, 9.13, 21.41],
        )

    # Read local thickness along Z at the four seat annuli and along Y on the eyes.
    def length(x, y, axis, r):
        block = local(x, y, r, axis)
        # Two orthogonal axes, use an off-grid plane to avoid vertex hits.
        block = block[:, :, [0, 2, 1]].copy()
        dist, _ = radii(block, 0.031, axial=True)
        return dist.sum()

    seats = [
        length(x + sign * 8, y, "Z", 13)
        for x, y in geometry["central_bolt_centres_xy_mm"]
        for sign in (-1, 1)
    ]
    eyes = [
        length(x + sign * 10, 0, "Y", 13)
        for x in geometry["end_centres_x_mm"]
        for sign in (-1, 1)
    ]
    tools = []
    for x, y in geometry["central_bolt_centres_xy_mm"]:
        # Include all facets reaching the approach zone, including the complete
        # projection of any facet straddling the cutoff (a conservative bound).
        block = local(x, y, 13.0, "Z")
        tools.append(axial_clearance(block[block[:, :, 2].max(axis=1) >= 4.5], 14.0))
    with file.open("rb") as f:
        digest = hashlib.file_digest(f, "sha256").hexdigest()
    return dict(
        stl_sha256=digest,
        triangles=len(tri),
        bounds_mm=box.tolist(),
        spans_mm=(box[1] - box[0]).tolist(),
        rays_per_section=128,
        bores=rows,
        tool_min_z_mm=4.5,
        tool_radius_lower_bounds_capped_at_14_mm=tools,
        max_radial_error_mm=max(row["max_radial_error_mm"] for row in rows),
        max_centre_offset_mm=max(row["max_centre_offset_mm"] for row in rows),
        pad_thickness_range_mm=[min(seats), max(seats)],
        eye_length_range_mm=[min(eyes), max(eyes)],
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("stl", type=Path)
    p.add_argument("result", type=Path)
    args = p.parse_args()
    source = (
        Path(__file__).resolve().parent.parent / "design-20261016/bounded-webs.json"
    )
    result = inspect(args.stl, json.loads(source.read_text())["geometry"])
    with args.result.open("x") as f:
        json.dump(result, f, indent=2, allow_nan=False)
        f.write("\n")
    print({k: v for k, v in result.items() if k != "bores"})
