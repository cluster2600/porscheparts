"""Contour check on the audited 0.25 mm carrier, with Z as the build direction."""

import argparse
import hashlib
import json
from fractions import Fraction
from pathlib import Path

import numpy as np
import shapely as sh
from measure import mesh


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


def planes(tri, levels):
    """Group triangles by their first and last intersected sample."""
    begin = np.searchsorted(levels, tri[:, :, 2].min(axis=1))
    end = np.searchsorted(levels, tri[:, :, 2].max(axis=1))
    # Each pair of adjacent offsets bounds triangles starting in one layer.
    ids = np.argsort(begin, kind="stable")
    offsets = np.r_[0, np.cumsum(np.bincount(begin, minlength=len(levels) + 1))]
    live = np.empty(0, dtype=int)
    for i, z in enumerate(levels):
        live = np.r_[live, ids[offsets[i] : offsets[i + 1]]]
        live = live[end[live] > i]
        yield len(live), *section(tri[live].astype(float), z)


def supported(shape, previous):
    """Use positive overlap in XY. Point and line contacts do not count."""
    return sh.relate_pattern(sh.get_parts(shape), previous, "T********")


def region(p):
    return {"area_mm2": p.area, "xy_bounds_mm": list(p.bounds)}


def scan(tri):
    """Sample a rigidly oriented (n,3,3) triangle array with Z as build axis.

    The first layer is seeded by definition. A connected polygon in layer k
    inherits that seed if its interior overlaps a seeded polygon in layer k−1.
    """
    zmin, zmax = map(float, (tri[:, :, 2].min(), tri[:, :, 2].max()))
    step = 0.04
    edges = np.r_[
        zmin + step * np.arange(int(np.ceil((zmax - zmin - 1e-10) / step))), zmax
    ]
    widths = np.diff(edges)
    if not len(widths):
        raise ValueError("Missing build height")
    levels = edges[:-1] + 0.500625 * widths  # Shift nominal midplanes by 25 nm.
    # Equal sample/vertex heights would make on-plane edge ownership ambiguous.
    unique = np.unique(tri[:, :, 2])
    distances = (
        unique[np.searchsorted(unique, levels)[:, None] + [-1, 0]] - levels[:, None]
    )
    margin = float(np.abs(distances).min())
    if margin == 0:
        raise ValueError("A sample coincides with an STL vertex")
    prev = seeded = None
    islands, unlinked, rows, tops = [], [], [], []
    pictures = {}
    for k, (n, shape, holes) in enumerate(planes(tri, levels), 1):
        gap = 0.0
        if prev is not None:
            extra = shape.difference(prev)
            gap = extra.area
            if len(tops) < 3 or gap > tops[-1]["area_mm2"]:
                parts = sorted(sh.get_parts(extra), key=lambda p: p.area, reverse=True)
                tops.append(
                    {
                        "layer": k,
                        "z_mm": levels[k - 1],
                        "area_mm2": gap,
                        "largest_regions": [
                            region(p) for p in parts[:2] if p.area > 1e-8
                        ],
                    }
                )
                tops.sort(key=lambda item: item["area_mm2"], reverse=True)
                del tops[3:]
            overlaps = supported(shape, prev)
            connected = overlaps if seeded is prev else supported(shape, seeded)
            if not overlaps.all():
                islands.append(
                    {
                        "layer": k,
                        "z_mm": levels[k - 1],
                        "regions": [region(p) for p in sh.get_parts(shape)[~overlaps]],
                    }
                )
            if not connected.all():
                unlinked.append(k)
                seeded = sh.MultiPolygon(sh.get_parts(shape)[connected].tolist())
            else:
                seeded = shape
            if k in (151, 451, 1063):
                pictures[k] = (shape, extra)
        else:
            seeded = shape
        rows.append((n, len(shape.geoms), holes, shape.area, gap))
        prev = shape
    values = np.array(rows)
    segments, outer, holes = values[:, :3].sum(axis=0).astype(int).tolist()
    breaks = np.flatnonzero(np.diff(unlinked) > 1) + 1
    groups = np.split(np.array(unlinked, dtype=int), breaks)
    report = {
        "layer_height_mm": step,
        "layers": len(levels),
        "build_z_span_mm": [zmin, zmax],
        "sample_fraction": 0.500625,
        "first_z_mm": levels[0],
        "last_z_mm": levels[-1],
        "minimum_vertex_clearance_z_mm": margin,
        "segments": segments,
        "outer_ccw": outer,
        "holes_cw": holes,
        "all_layers_closed_unbranched_valid": True,
        "volume_mm3": widths @ values[:, 3],
        "base_components": rows[0][1],
        "new_islands_above_base": islands,
        "unlinked_layer_ranges": [[int(g[0]), int(g[-1])] for g in groups if g.size],
        "largest_added_footprints": tops,
    }
    return report, values, pictures


def check(source, receipt):
    checked = json.loads(receipt.read_text())
    with source.open("rb") as f:
        digest = hashlib.file_digest(f, "sha256").hexdigest()
    if (
        digest != checked["measure"]["stl_sha256"]
        or not checked["reread"]["input_surface_pass"]
    ):
        raise ValueError("Expected the audited retained STL")
    volume = float(Fraction(checked["reread"]["exact_signed_volume_mm3"]))
    report, values, pictures = scan(mesh(source))
    report.update(
        stl_sha256=digest,
        pitch_mm=checked["build"]["pitch_mm"],
        initial_area_mm2=values[0, 3],
        sum_added_mm2=values[:, 4].sum(),
        reference_volume_mm3=volume,
        relative_error_pct=(report["volume_mm3"] / volume - 1) * 100,
        method="Build along +Z. One-based layers. XY overlap by positive area, starting from the first section. Added footprint is current material minus preceding material. No process, bridging or support model.",
    )
    return report, values, pictures


def plot(values, pictures, target):
    """Show the area history and three actual XY footprints of the horizontal build."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from shapely.plotting import patch_from_polygon

    ink, teal, red, grid = "#123349", "#007780", "#cb531b", "#dce4e8"
    fig = plt.figure(figsize=(15, 9), facecolor="#f6f9fa")
    fig.text(
        0.046,
        0.917,
        "Where each layer gains material",
        fontsize=24,
        color=ink,
        weight="bold",
    )
    fig.text(
        0.046,
        0.87,
        "993 Turbo carrier    /    Build axis +Z    /    40 µm per layer    /    Horizontal sections in mm",
        fontsize=13,
        color=teal,
    )
    fig.text(
        0.95,
        0.925,
        "PicoGK     /     0.25 mm",
        ha="right",
        fontsize=13,
        weight="bold",
        color=teal,
    )

    def style(ax):
        ax.set_axisbelow(True)
        ax.grid(color=grid, lw=0.5)
        ax.tick_params(labelsize=9, colors=ink, length=3, pad=5)
        for spine in ax.spines.values():
            spine.set_edgecolor(grid)

    ax = fig.add_axes([0.078, 0.548, 0.865, 0.239])
    style(ax)
    idx = np.arange(1, len(values) + 1)
    ax.fill_between(idx, values[:, 3], color="#d9e9ea")
    ax.plot(idx, values[:, 3], color=teal, lw=1.4, label="Section area")
    ax.plot(
        idx,
        values[:, 4],
        color=red,
        lw=1.2,
        label="Area with no material directly below",
    )
    ax.set(
        xlim=(1, len(idx)),
        ylim=(0, 15800),
        yticks=[0, 4000, 8000, 12000],
        ylabel="Area (mm²)",
    )
    ax.set_xticks([1, 151, 300, 451, 600, 750, 900, 1063, 1200, 1300])
    ax.set_xlabel("Layer", color=ink)
    ax.legend(
        loc="lower left",
        bbox_to_anchor=(0, 1.01),
        ncol=2,
        frameon=False,
        fontsize=11,
        borderaxespad=0,
        labelcolor=ink,
    )
    for k in pictures:
        ax.axvline(k, ls=":", color=red, lw=0.95)
        ax.plot(k, values[k - 1, 4], "o", ms=6, color=red)
    for k, title, left, width, xlo, xhi, ylim in (
        (151, "Right eye", 0.06, 0.16, 241, 295, 29),
        (451, "Centre pad", 0.281, 0.302, -94, 94, 42),
        (1063, "Right arm cap", 0.646, 0.302, 77, 261, 42),
    ):
        ax = fig.add_axes((left, 0.141, width, 0.218))
        ax.set_aspect("equal")
        ax.set(xlim=(xlo, xhi), ylim=(-ylim, ylim))
        style(ax)
        shape, extra = pictures[k]
        for geometry, color in ((shape, teal), (extra, red)):
            ax.add_patch(
                patch_from_polygon(geometry, facecolor=color, edgecolor=color, lw=0.2)
            )
        fig.text(
            left, 0.410, f"{k}    /    {title}", fontsize=13, color=ink, weight="bold"
        )
        fig.text(
            left,
            0.381,
            f"Z = {(-22 + (k - 0.5) * 0.04 + 0.000025):+.2f} mm",
            fontsize=11,
            color=teal,
        )
    fig.text(
        0.046,
        0.054,
        "Orange marks the difference from the preceding layer. The detail views show selected regions at different scales.",
        color=ink,
        fontsize=11,
    )
    fig.savefig(target, dpi=160, pil_kwargs={"optimize": True})
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("retained_stl", type=Path)
    parser.add_argument(
        "report_dir", type=Path, help="Directory containing the audited 0250.json"
    )
    opts = parser.parse_args()
    report, values, pictures = check(opts.retained_stl, opts.report_dir / "0250.json")
    plot(values, pictures, opts.report_dir / "slices.png")
    (opts.report_dir / "slices.json").write_text(
        json.dumps(report, indent=2, allow_nan=False) + "\n"
    )
