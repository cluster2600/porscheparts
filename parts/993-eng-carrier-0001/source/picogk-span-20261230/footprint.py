"""Reproduce the corrected stock's largest new section and test local sampling.

All cuts use the build frame of tilt.py. The phase and spacing study covers
only the 0.36 mm window centred on the recorded peak. Distances refer to
projected geometry and cannot prescribe process settings or supports.
"""

import argparse
import hashlib
import itertools
import json
import math
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import layers
import numpy as np
import shapely as sh
from face_check import NEW_SHA
from matplotlib import pyplot as plt
from matplotlib.patches import Patch, Rectangle


def projected_areas(tri, bottom, top):
    """Integrate signed XY projections inside a slab without polygon subtraction.

    For three sorted vertex heights a, b, c the area below a cut is
    a similar triangle at the low end, or the complement of one at the
    high end. The masks avoid divisions by zero at tied vertex heights.
    """
    a, b, c = np.sort(tri[:, :, 2], axis=1).T
    if (c <= a).any():
        raise ValueError("Horizontal facet in the layer pair")

    def fraction(z):
        v = (z >= c).astype(float)
        m = (a < z) & (z < b)
        v[m] = (z - a[m]) ** 2 / ((b[m] - a[m]) * (c[m] - a[m]))
        m = (b <= z) & (z < c)
        v[m] = 1 - (c[m] - z) ** 2 / ((c[m] - b[m]) * (c[m] - a[m]))
        return v

    projected = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])[:, 2] / 2
    part = projected * (fraction(top) - fraction(bottom))
    return float(-part[part < 0].sum()), float(part[part > 0].sum())


def analyse(folder):
    raw = (folder / "inverted.json").read_bytes()
    record = json.loads(raw)
    source = folder / "retained.stl"
    with source.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    peak = record["largest_added_footprints"][0]
    frame = np.asarray(record["part_to_build"])
    c, s = math.cos(math.radians(75)), math.sin(math.radians(75))
    if not (
        digest == record["stl_sha256"] == NEW_SHA
        and np.allclose(frame, [[c, 0, s], [0, -1, 0], [s, 0, -c]], atol=1e-14, rtol=0)
        and record["layer_height_mm"] == 0.06
        and record["sample_fraction"] == 0.5
        and peak["layer"] == 12043
    ):
        raise ValueError("Unexpected surface, rotation or sampling")
    tri = layers.mesh(source, json.loads((folder / "reread.json").read_bytes()))
    rotated = np.einsum("ijk,lk->ijl", tri.astype(float), frame, optimize=False)
    z = rotated[:, :, 2]
    base = float(z.min())
    # Use the same midpoint arithmetic as layers.samples.
    levels = base + 0.06 * np.arange(peak["layer"] - 2, peak["layer"] + 1)
    bottom, top = (levels[:-1] + 0.5 * np.diff(levels)).tolist()
    if not math.isclose(top, peak["z_mm"], abs_tol=1e-10, rel_tol=0):
        raise ValueError("Stale layer height")
    lo, hi = z.min(1), z.max(1)
    keep = (lo <= top + 0.18) & (hi >= top - 0.18)
    local, lo, hi = rotated[keep], lo[keep], hi[keep]
    del rotated, z

    def cut(level):
        if (
            not top - 0.18 <= level <= top + 0.18
            or np.min(np.abs(local[:, :, 2] - level)) < 1e-10
        ):
            raise ValueError("Cut outside window or too close to a vertex")
        shape, holes = layers.section(local[(lo < level) & (hi > level)], level)
        if holes or len(shape.geoms) != 1:
            raise ValueError("Unexpected section topology")
        return shape.geoms[0]

    p, q = cut(bottom), cut(top)
    gain, common, loss = q - p, p & q, p - q
    if not math.isclose(gain.area, peak["area_mm2"], abs_tol=1e-8, rel_tol=0):
        raise ValueError("Replayed footprint mismatch")
    active = (lo <= top) & (hi >= bottom)
    vertical = float((hi - lo)[active].min())
    down, up = projected_areas(local[active], bottom, top)
    # Projections count multiplicity. Agreement with the difference sets
    # is a check on this slab only, not an identity for arbitrary solids.
    if max(abs(down - gain.area), abs(up - loss.area)) > 1e-8:
        raise ValueError("Projected triangle coverage differs from contour changes")
    phase_rows = []
    for step in (0.06, 0.03, 0.015, 0.0075):
        for phase in (0.25, 0.5, 0.75):
            start = math.ceil((top - 0.18 - base) / step - phase)
            end = math.floor((top + 0.18 - base) / step - phase)
            levels = base + (np.arange(start, end + 1) + phase) * step
            levels = levels[(levels >= top - 0.18) & (levels <= top + 0.18)]
            slices = [cut(v) for v in levels]
            areas = [(b - a).area for a, b in itertools.pairwise(slices)]
            i = int(np.argmax(areas))
            phase_rows.append(
                {
                    "step_mm": step,
                    "phase": phase,
                    "pairs": len(areas),
                    "peak_mm2": areas[i],
                    "z_mm": float(levels[i + 1]),
                }
            )

    # The ideal R19 cylinder extends along build Y. Its tangent is a
    # reference for the blended and discretized end, not a fit to the STL.
    cx, _, cz = frame @ [374, 0, 19]
    chord = sh.LineString([(90, 0), (125, 0)])
    x0, x1 = [(g & chord).bounds[2] for g in (p, q)]
    if not bottom < cz - 19 < top or not x0 < x1:
        raise ValueError("Unexpected end geometry")
    report = {
        "scope": "Adjacent contours of nominal unmachined stock. Local sampling sensitivity only.",
        "manufacturing_authorized": False,
        "stl_sha256": digest,
        "inverted_sha256": hashlib.sha256(raw).hexdigest(),
        "build_z_mm": [bottom, top],
        "layers": [12042, 12043],
        "section_areas_mm2": [p.area, q.area],
        "overlap_mm2": common.area,
        "new_mm2": gain.area,
        "previous_only_mm2": loss.area,
        "new_components_mm2": sorted(
            (part.area for part in sh.get_parts(gain)), reverse=True
        ),
        "build_x_at_y_zero_mm": [x0, x1],
        "advance_at_y_zero_mm": x1 - x0,
        "unblended_r19_tangent_z_mm": cz - 19,
        "unblended_cylinder_front_at_second_cut_mm": cx
        + math.sqrt(19**2 - (top - cz) ** 2),
        "slab_downward_xy_mm2": down,
        "slab_upward_xy_mm2": up,
        "intersecting_triangles": int(active.sum()),
        "min_triangle_z_span_mm": vertical,
        "sensitivity_window_z_mm": [top - 0.18, top + 0.18],
        "local_peaks": phase_rows,
    }
    return report, p, q


def render(report, p, q, dest):
    ink, teal, orange, slate = "#102f43", "#087c79", "#da581e", "#466478"
    paper, grid = "#f4f8fa", "#dce8ed"
    fig = plt.figure(figsize=(13, 7.6), facecolor=paper)

    def label(x, y, title, size=11, color=ink, bold=False):
        fig.text(
            x, y, title, fontsize=size, color=color, weight="bold" if bold else "normal"
        )

    label(0.046, 0.925, "Where the end stock widens", 24, bold=True)
    label(
        0.047,
        0.873,
        "993 TURBO     /     BUILD XY     /     180° ROLL   +   75° TILT     /     60 µm STEP",
        11,
        slate,
        True,
    )
    label(0.746, 0.928, f"+{report['new_mm2']:.3f} mm²", 23, orange, True)
    label(0.747, 0.877, "Outside the previous section", 11, slate)
    left = fig.add_axes([0.085, 0.205, 0.24, 0.565])
    right = fig.add_axes([0.437, 0.205, 0.522, 0.565])
    zoom = (105.5, 118, 26, 35.5)
    for ax, limits, title in [
        (left, (89, 125, -36, 36), "01   Whole section"),
        (right, zoom, "02   Upper edge"),
    ]:
        ax.set(xlim=limits[:2], ylim=limits[2:], aspect="equal")
        ax.set_axisbelow(True)
        ax.grid(color=grid, linewidth=0.75)
        ax.set_title(title, loc="left", pad=14, fontsize=14, weight="bold", color=ink)
        ax.spines[:].set_visible(False)
        ax.tick_params(length=0, pad=6, colors=slate)
        ax.set_xlabel("Build X (mm)", labelpad=7, color=slate)
        ax.set_ylabel("Build Y (mm)", labelpad=7, color=slate)
        for geom, col in ((p, ink), (q, orange), (p & q, teal)):
            for g in sh.get_parts(geom):
                ax.fill(*g.exterior.xy, facecolor=col, edgecolor="none")
        ax.plot(*p.exterior.xy, linewidth=0.85, color=ink, linestyle=(0, (4, 2)))
    x1, x2, y1, y2 = zoom
    left.add_patch(
        Rectangle((x1, y1), x2 - x1, y2 - y1, fill=False, edgecolor=ink, linewidth=1.3)
    )
    left.text(x2 + 1, y2 - 4, "02", color=ink, fontsize=10, weight="bold")
    left.text(
        110,
        0,
        f"{report['overlap_mm2']:.2f} mm² overlap",
        ha="center",
        va="center",
        rotation=90,
        color="white",
        fontsize=12,
        weight="bold",
    )
    # The right front at Y=28 coincides with the centreline on both cuts.
    a, b = [(g & sh.LineString([(90, 28), (125, 28)])).bounds[2] for g in (p, q)]
    right.annotate(
        "",
        xy=(a, 28),
        xytext=(b, 28),
        arrowprops={
            "arrowstyle": "<->",
            "color": "white",
            "lw": 1.7,
            "shrinkA": 0,
            "shrinkB": 0,
        },
    )
    right.text(
        a - 0.28,
        28,
        f"{b - a:.3f} mm",
        color="white",
        va="center",
        ha="right",
        fontsize=13,
        weight="bold",
    )
    right.text(106.1, 34.45, "Layer 12,043", weight="bold", size=12, color=orange)
    right.text(106.1, 33.85, "Layer 12,042", weight="bold", size=12, color=ink)
    right.annotate(
        "",
        xy=(114.8, 34.2),
        xytext=(109.95, 34.52),
        arrowprops={"arrowstyle": "->", "lw": 1.3, "color": orange},
    )
    right.annotate(
        "",
        xy=(112.1, 32.3),
        xytext=(109.95, 33.9),
        arrowprops={"arrowstyle": "->", "lw": 1.3, "color": ink},
    )
    fig.legend(
        handles=[
            Patch(color=teal, label="Shared area"),
            Patch(color=orange, label="New area"),
            Patch(
                color=ink,
                label=f"Previous only   {report['previous_only_mm2']:.3f} mm²",
            ),
        ],
        loc="lower center",
        bbox_to_anchor=(0.5, 0.062),
        ncol=3,
        frameon=False,
        labelcolor=ink,
        fontsize=11,
    )
    label(
        0.043,
        0.029,
        "UNMACHINED CONCEPT     /     GEOMETRIC OVERLAP ONLY",
        9,
        slate,
        True,
    )
    label(
        0.647,
        0.029,
        f"Build Z     {report['build_z_mm'][0]:.5f} → {report['build_z_mm'][1]:.5f} mm",
        10,
        slate,
    )
    fig.savefig(dest, dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("folder", "output", "image"):
        parser.add_argument(key, type=Path)
    args = parser.parse_args()
    if args.output.exists() or args.image.exists():
        raise FileExistsError("Choose new output names")
    data, prior, current = analyse(args.folder)
    render(data, prior, current, args.image)
    with args.output.open("x") as f:
        json.dump(data, f, indent=2, allow_nan=False)
        f.write("\n")
    print("New footprint (mm²)", data["new_mm2"])
