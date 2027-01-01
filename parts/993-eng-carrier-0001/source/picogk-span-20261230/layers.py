"""Slice an audited binary carrier STL along one positive axis, in millimetres.

Adapted from picogk-whole-20261216/slices.py at 4a9e1b41. This audit
checks contour connectivity and section quadrature, not support design.
"""

import argparse
import hashlib
import json
import math
import struct
from fractions import Fraction
from pathlib import Path

import numpy as np
import shapely as sh

AXES = {"X": (1, 2, 0), "Y": (2, 0, 1), "Z": (0, 1, 2)}
PHASES = (0.5, 0.500625, 0.499375, 0.50125, 0.49875)


def mesh(source, receipt):
    with source.open("rb") as stream:
        header = stream.read(84)
        if len(header) != 84:
            raise ValueError("Missing binary STL header")
        count = struct.unpack_from("<I", header, 80)[0]
    if (
        not count
        or source.stat().st_size != 84 + 50 * count
        or count != receipt["triangles"]
        or count != receipt["input_triangles"]
        or receipt["input_surface_pass"] is not True
        or receipt["retained_surface_pass"] is not True
        or receipt["removed_repeated_corner_faces"] != 0
    ):
        raise ValueError("Expected a successful CGAL re-read with matching counts")
    return np.memmap(source, mode="r", offset=84, dtype="(3,)<f4,(3,3)<f4,<u2")["f1"]


def audit(tri, signed, area, axis):
    """Independently integrate signed tetrahedra before evaluating the layers."""
    volumes, areas, projected = [], [], []
    origin = tri[0, 0].astype(float)
    for i in range(0, len(tri), 100000):
        a, b, c = tri[i : i + 100000].astype(float).transpose(1, 0, 2)
        normals = np.cross(b - a, c - a)
        magnitudes = np.linalg.norm(normals, axis=1)
        if not np.all(magnitudes > 0):
            raise ValueError("Collapsed triangle")
        areas.append(magnitudes.sum() / 2)
        volumes.append(np.einsum("ij,ij->", a - origin, normals) / 6)
        projected.append(np.abs(normals[:, axis]).sum() / 2)
    if not (
        signed > 0
        and math.isclose(math.fsum(volumes), signed, rel_tol=1e-9)
        and math.isclose(math.fsum(areas), area, rel_tol=1e-9)
    ):
        raise ValueError("STL signed volume or area differs from the re-read")
    return math.fsum(projected)


def intersection(a, b, z):
    """Interpolate from low to high so shared edges agree bit for bit."""
    t = (z - a[:, 2]) / (b[:, 2] - a[:, 2])
    return a[:, :2] + (b[:, :2] - a[:, :2]) * t[:, None]


def section(tri, z):
    """Walk directed segments and assign holes to their smallest containing shell."""
    high = tri[:, :, 2] > z
    later = np.roll(high, -1, axis=1)
    rows, a = np.nonzero(high & ~later)
    _, b = np.nonzero(later & ~high)
    if len(rows) != len(tri) or np.any(tri[:, :, 2] == z):
        raise ValueError("Expected transverse plane intersections")
    start = intersection(tri[rows, (a + 1) % 3], tri[rows, a], z)
    stop = intersection(tri[rows, b], tri[rows, (b + 1) % 3], z)
    i, j = np.lexsort(start.T), np.lexsort(stop.T)
    if not np.array_equal(start[i], stop[j]) or np.any(
        np.all(start[i[1:]] == start[i[:-1]], axis=1)
    ):
        raise ValueError("Open or branched contour")
    link = np.empty(len(start), dtype=np.int64)
    link[j] = i
    unseen = np.ones(len(start), dtype=bool)
    shells, holes = [], []
    while unseen.any():
        k = int(unseen.argmax())
        cycle = []
        while unseen[k]:
            unseen[k] = False
            cycle.append(k)
            k = link[k]
        if len(cycle) < 3 or k != cycle[0]:
            raise ValueError("Degenerate cycle")
        ring = sh.Polygon(start[cycle])
        (shells if ring.exterior.is_ccw else holes).append(ring)
    interiors = [[] for _ in shells]
    for h in holes:
        parents = [i for i, p in enumerate(shells) if p.contains(h)]
        if not parents:
            raise ValueError("Hole outside positive contours")
        interiors[min(parents, key=lambda i: shells[i].area)].append(h.exterior)
    shape = sh.MultiPolygon(
        [sh.Polygon(p.exterior, hs) for p, hs in zip(shells, interiors)]
    )
    if not shape.is_valid or shape.area <= 0:
        raise ValueError("Inconsistent slice topology")
    return shape, len(holes)


def samples(z, height):
    """Choose the same fractional sample height for every layer, including the last."""
    if not (math.isfinite(height) and height > 0 and np.isfinite(z).all()):
        raise ValueError("Invalid height or vertex")
    unique = np.unique(z).astype(float)
    start, end = unique[0], unique[-1]
    if not 0 < (end - start) / height <= 1_000_000:
        raise ValueError("Invalid build span or excessive layer count")
    n = math.ceil((end - start) / height)
    edges = start + height * np.arange(n)
    edges = np.r_[edges[edges < end], end]
    widths = np.diff(edges)
    # Reject numerically coincident planes, including one-ULP rounding residuals.
    clearance = 64 * np.spacing(max(1.0, abs(start), abs(end)))
    for phase in PHASES:
        levels = edges[:-1] + phase * widths
        if np.any(levels <= edges[:-1]) or np.any(levels >= edges[1:]):
            continue
        idx = np.searchsorted(unique, levels)
        margin = np.minimum(levels - unique[idx - 1], unique[idx] - levels).min()
        if margin > clearance:
            return levels, widths, phase, float(margin)
    raise ValueError("No global phase avoids STL vertices")


def planes(tri, levels, axes):
    """Keep active triangles and an entry/exit index instead of storing cross sections."""
    z = tri[:, :, axes[2]]
    begin = np.searchsorted(levels, z.min(axis=1))
    end = np.searchsorted(levels, z.max(axis=1))
    ids = np.argsort(begin, kind="stable")
    offsets = np.r_[0, np.cumsum(np.bincount(begin, minlength=len(levels) + 1))]
    del begin
    live = np.empty(0, dtype=int)
    for i, level in enumerate(levels):
        live = np.r_[live, ids[offsets[i] : offsets[i + 1]]]
        live = live[end[live] > i]
        if not len(live):
            raise ValueError(f"Empty section at layer {i + 1}")
        # Cyclic permutations preserve the orientation of all triangle normals.
        yield len(live), *section(tri[live][:, :, axes].astype(float), level)


def scan(tri, axis, height, *, starts=None):
    axes = AXES[axis]
    box = np.array([tri.min((0, 1)), tri.max((0, 1))], float)
    if not np.isfinite(box).all() or not np.all(box[1] > box[0]):
        raise ValueError("Invalid STL bounds")
    levels, widths, phase, margin = samples(tri[:, :, axes[2]], height)
    segments = outer = holes = islands = 0
    added = volume = 0.0
    unlinked, peaks = [], []
    prev = linked = None
    for k, (n, shape, h) in enumerate(planes(tri, levels, axes), 1):
        segments += n
        holes += h
        outer += len(shape.geoms)
        area = shape.area
        volume += widths[k - 1] * area
        if prev is None:
            initial = area
            base = len(shape.geoms)
            if starts is not None:
                starts.extend((k, levels[k - 1], part) for part in shape.geoms)
            linked = shape
        else:
            extra = shape.difference(prev).area
            added += extra
            if len(peaks) < 3 or extra > peaks[-1]["area_mm2"]:
                peaks.append(dict(layer=k, z_mm=levels[k - 1], area_mm2=extra))
                peaks.sort(key=lambda x: -x["area_mm2"])
                del peaks[3:]
            # Interior overlap of two polygons must have positive area.
            parts = sh.get_parts(shape)
            overlap = sh.relate_pattern(parts, prev, "T********")
            if starts is not None and not overlap.all():
                for part in parts[~overlap]:
                    starts.append((k, levels[k - 1], part))
            islands += int((~overlap).sum())
            live = (
                overlap
                if linked is prev
                else sh.relate_pattern(parts, linked, "T********")
            )
            if live.all():
                linked = shape
            else:
                if unlinked and unlinked[-1][1] == k - 1:
                    unlinked[-1][1] = k
                else:
                    unlinked.append([k, k])
                linked = sh.MultiPolygon(parts[live].tolist())
        prev = shape
    return dict(
        axis=axis,
        bounds_mm=box.tolist(),
        part_axes_in_build_frame=["XYZ"[j] for j in axes],
        build_z_span_mm=box[:, axes[2]].tolist(),
        layers=len(levels),
        layer_height_mm=height,
        final_layer_height_mm=widths[-1],
        first_z_mm=levels[0],
        last_z_mm=levels[-1],
        sample_fraction=phase,
        phase_candidates=PHASES,
        minimum_vertex_clearance_z_mm=margin,
        segments=segments,
        outer_ccw=outer,
        holes_cw=holes,
        all_layers_closed_unbranched_valid=True,
        volume_mm3=volume,
        base_components=base,
        initial_area_mm2=initial,
        new_island_count=islands,
        unlinked_layer_ranges=unlinked,
        largest_added_footprints=peaks,
        sum_added_mm2=added,
        method="One-based layers. Positive-area overlap propagates connectivity to the first section. Added footprint excludes the base. No process or support model.",
        manufacturing_authorized=False,
    )


def check(source, surface, axis, height):
    data = surface.read_bytes()
    receipt = json.loads(data)
    tri = mesh(source, receipt)
    with source.open("rb") as f:
        digest = hashlib.file_digest(f, "sha256").hexdigest()
    if "stl_sha256" in receipt and receipt["stl_sha256"] != digest:
        raise ValueError("STL digest mismatch")
    volume = float(Fraction(receipt["exact_signed_volume_mm3"]))
    if not math.isclose(receipt["signed_volume_mm3"], volume, rel_tol=1e-12):
        raise ValueError("Inconsistent reference volume")
    projected = audit(tri, volume, receipt["surface_area_mm2"], AXES[axis][2])
    result = scan(tri, axis, height)
    if "bounds_mm" in receipt and not np.array_equal(
        receipt["bounds_mm"], result["bounds_mm"]
    ):
        raise ValueError("STL bounds mismatch")
    # Variation of section area is at most the sum of absolute projected
    # facet areas. Each jump contributes at most the longer side of one layer.
    phase = result["sample_fraction"]
    bound = max(phase, 1 - phase) * height * projected
    if abs(result["volume_mm3"] - volume) > bound + 1e-9 * volume:
        raise ValueError("Section volume exceeds the quadrature bound")
    result.update(
        stl_sha256=digest,
        surface_json_sha256=hashlib.sha256(data).hexdigest(),
        triangles=len(tri),
        reference_volume_mm3=volume,
        relative_error_pct=100 * (result["volume_mm3"] / volume - 1),
        quadrature_bound_mm3=bound,
        shapely_version=sh.__version__,
    )
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("stl", type=Path)
    p.add_argument("surface_json", type=Path)
    p.add_argument("output_json", type=Path)
    p.add_argument("--axis", choices=AXES, required=True)
    p.add_argument("--height", type=float, required=True)
    args = p.parse_args()
    result = check(args.stl, args.surface_json, args.axis, args.height)
    with args.output_json.open("x") as out:
        json.dump(result, out, indent=2, allow_nan=False)
        out.write("\n")
