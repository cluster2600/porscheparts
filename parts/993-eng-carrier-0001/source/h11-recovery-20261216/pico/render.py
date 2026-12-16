"""Plot real slices of the two native occupancy fields and source boundaries."""

import argparse
import hashlib
import json
from pathlib import Path

import matplotlib as mpl
import numpy as np
from scipy.ndimage import distance_transform_edt

mpl.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.lines import Line2D


def cut(triangles, axis, point):
    """Intersect triangles with the selected plane, relative to the sample."""
    lines = []
    for t in triangles - point:
        hits = []
        for a, b in zip(t, np.roll(t, 1, axis=0)):
            if a[axis] == 0:
                hits.append(a)
            if a[axis] * b[axis] < 0:
                hits.append(a + (b - a) * (a[axis] / (a[axis] - b[axis])))
        if len(hits) >= 2:
            if len(hits) == 3:
                hits.append(hits[0])
            lines.append(np.delete(hits, axis, axis=1))
    return lines


def render(root, dest):
    ink, gray, red = "#132f44", "#49627a", "#ca431d"
    shading = LinearSegmentedColormap.from_list(
        "depth", ["#d3efed", "#54beb9", "#086b78"]
    )
    fig, axes = plt.subplots(1, 2, figsize=(12.6, 6.8), dpi=150)
    fig.subplots_adjust(0.07, 0.22, 0.95, 0.75, 0.25)
    fig.text(
        0.04,
        0.916,
        "993 Turbo   /   Two interior points from PicoGK",
        color=ink,
        size=20,
        weight="bold",
    )
    fig.text(
        0.04,
        0.858,
        "Sections through the selected samples   ·   1/128 mm grid   ·   axes show distance from each sample",
        color=gray,
        size=12,
    )
    info = json.loads((root / "result.json").read_text())
    for i, (ax, k) in enumerate(zip(axes, [1, 2]), 1):
        file = root / f"zone{i}-128"
        source = json.loads(file.with_suffix(".json").read_text())
        data = info["H14"]["groups"][i - 1]["native"][-1]
        half = source["half"]
        h = source["step"]
        raw = (file / "inside.bin").read_bytes()
        if hashlib.sha256(raw).hexdigest() != data["occupancy_sha256"]:
            raise ValueError("Unexpected occupancy grid")
        vol = np.frombuffer(raw, np.uint8).reshape((2 * half + 1,) * 3)
        dist = distance_transform_edt(vol) * h
        idx = np.array(np.unravel_index(dist.argmax(), vol.shape))
        q = (idx - half) * h
        triangles = np.array(source["vertices"])[source["triangles"]]
        shape = np.ma.masked_equal(dist.take(idx[k], axis=k).T, 0)
        limits = np.column_stack((-idx - 0.5, 2 * half - idx + 0.5)) * h
        ax.set_facecolor("#f5f8fa")
        im = ax.imshow(
            shape,
            extent=np.delete(limits, k, axis=0).ravel(),
            origin="lower",
            interpolation="none",
            cmap=shading,
            vmin=0,
            vmax=0.06,
        )
        ax.add_collection(
            LineCollection(cut(triangles, k, q), linewidths=1.4, colors=ink)
        )
        ax.scatter(
            [0], [0], s=65, edgecolor="white", linewidth=1.3, color=red, zorder=4
        )
        horiz, vert = np.delete(list("XYZ"), k)
        ax.set_xlabel(f"Δ{horiz}  (mm)", color=gray)
        ax.set_ylabel(f"Δ{vert}  (mm)", color=gray)
        y, x = np.nonzero(~shape.mask)
        xlim, ylim = np.delete(idx, k)
        ax.set_xlim(((x.min() + x.max()) * 0.5 - xlim) * h + np.array([-0.54, 0.54]))
        ax.set_ylim(((y.min() + y.max()) * 0.5 - ylim) * h + np.array([-0.485, 0.485]))
        ax.set_title(
            f"Zone {i}     /     {horiz}{vert} section",
            color=ink,
            weight="bold",
            size=13,
            pad=10,
        )
        ax.tick_params(colors=gray, length=3)
        for edge in ax.spines.values():
            edge.set_color("#d4dde3")
    fig.legend(
        handles=[
            Line2D([], [], color=ink, label="H14 boundary"),
            Line2D([], [], color=red, marker="o", ls="", label="Selected point"),
        ],
        ncols=2,
        loc="center",
        bbox_to_anchor=(0.235, 0.075),
        frameon=False,
        labelcolor=ink,
        fontsize=11,
    )
    cb = fig.colorbar(
        im,
        cax=fig.add_axes([0.54, 0.088, 0.39, 0.021]),
        orientation="horizontal",
        ticks=[0, 0.01, 0.02, 0.03, 0.04, 0.05, 0.06],
    )
    cb.outline.set_visible(False)
    cb.ax.tick_params(colors=gray, length=2)
    cb.ax.set_title(
        "3D distance to nearest unoccupied grid sample  (mm)", color=ink, fontsize=11
    )
    fig.savefig(dest)
    plt.close(fig)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("root", type=Path)
    p.add_argument("dest", type=Path)
    a = p.parse_args()
    render(a.root, a.dest)
