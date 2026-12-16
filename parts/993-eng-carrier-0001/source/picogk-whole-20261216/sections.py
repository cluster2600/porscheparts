"""Cut the checked full-size STL at three stations for the mechanic's section sheet."""

import argparse
from pathlib import Path

import matplotlib
import numpy as np
from measure import mesh

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection


def cut(tris, x):
    edge_side = tris[:, :, 0] > x
    r, j = np.where(edge_side != np.roll(edge_side, -1, axis=1))
    a, b = tris[r, j], tris[r, (j + 1) % 3]
    yz = a[:, 1:] + (b - a)[:, 1:] * ((x - a[:, 0]) / (b - a)[:, 0])[:, None]
    return yz.reshape(-1, 2, 2)


def spans(lines, y):
    rows = lines[(lines[:, 0, 0] > y) != (lines[:, 1, 0] > y)]
    a, b = rows[:, 0], rows[:, 1]
    z = a[:, 1] + (b[:, 1] - a[:, 1]) * (y - a[:, 0]) / (b - a)[:, 0]
    return np.sort(z).reshape(-1, 2)


def render(stl, output):
    tri = mesh(stl)
    lo, hi = tri[:, :, 0].min(1), tri[:, :, 0].max(1)
    ink = "#153349"
    teal = "#007780"
    fig = plt.figure(figsize=(14, 5.2), facecolor="#f6f9fa")
    fig.text(
        0.04,
        0.887,
        "Inside the 993 Turbo carrier",
        fontsize=24,
        fontweight="bold",
        color=ink,
    )
    fig.text(
        0.04,
        0.817,
        "Sections through the exported surface   /   Looking along X   /   Y and Z in mm",
        fontsize=12,
        color=teal,
    )
    fig.text(
        0.961,
        0.90,
        "PicoGK     /     0.125 mm",
        ha="right",
        fontsize=12,
        color=teal,
        fontweight="bold",
    )
    stations = [
        (50.031, "A    Central bolt pair"),
        (-160.031, "B    Sleeve and window"),
        (195.031, "C    Hollow arm"),
    ]
    for i, (x, title) in enumerate(stations):
        lines = cut(tri[(lo <= x) & (hi > x)].astype(float), x)
        axis = fig.add_axes([0.032 + i * 0.32, 0.16, 0.296, 0.53])
        axis.set_aspect("equal")
        axis.set_facecolor("white")
        axis.set_xlim(-41, 41)
        axis.set_ylim(-25, 33)
        axis.set_xticks([-30, -15, 0, 15, 30])
        axis.set_yticks([-20, 0, 20])
        axis.tick_params(colors="#617281", labelsize=8, length=2)
        for spine in axis.spines.values():
            spine.set_edgecolor("#dce4e8")
        axis.grid(color="#e6ecef", lw=0.5, zorder=0)
        axis.axhline(0, color="#b8ccd3", ls="--", lw=0.8)
        axis.axvline(0, color="#b8ccd3", ls="--", lw=0.8)
        columns = []
        for y in np.arange(-38.051, 38, 0.05):
            for start, end in spans(lines, y):
                columns.append([(y, start), (y, end)])
        axis.add_collection(
            LineCollection(columns, colors=teal, linewidths=0.5, zorder=2)
        )
        axis.add_collection(
            LineCollection(lines, colors=ink, linewidths=0.75, zorder=3)
        )
        axis.set_title(title, loc="left", fontsize=12, color=ink, pad=11, weight="bold")
        axis.text(
            0.02,
            0.93,
            f"X = {x:+.3f}",
            transform=axis.transAxes,
            color=teal,
            fontsize=9,
        )
        print(
            title,
            len(lines),
            "segments",
            "Z intervals at Y = 0.031",
            spans(lines, 0.031).tolist(),
        )
    fig.text(
        0.04,
        0.046,
        "Teal shows solid material. White shows open space. All views use the same scale.",
        color=ink,
        fontsize=10,
    )
    fig.savefig(output, dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("stl", type=Path)
    p.add_argument("output", type=Path)
    args = p.parse_args()
    render(args.stl, args.output)
