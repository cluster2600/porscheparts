"""Show the actual fixed-face mesh at the right clamp and nested energy increments."""

import argparse
import itertools
import json
from hashlib import sha256
from pathlib import Path

import numpy as np
from figures import INK, RUST, SLATE, TEAL, page, plt
from h8 import require
from matplotlib.collections import PolyCollection


def render(results, fields):
    data = [
        json.loads((results / (name + ".json")).read_bytes())
        for name in ("fitted-nested", "coupled", "rim", "edge")
    ]
    x, c, b = [
        np.load(fields / (key + ".npy"), mmap_mode="r", allow_pickle=False)
        for key in ("xyz", "cells", "fixed")
    ]
    require(
        sha256(x).hexdigest() == data[-1]["coordinates_sha256"]
        and sha256(c).hexdigest() == data[-1]["elements_sha256"],
        "Wrong mesh",
    )
    for coarse, fine in itertools.pairwise(data):
        require(
            coarse["coordinates_sha256"] == fine["source_coordinates_sha256"]
            and coarse["elements_sha256"] == fine["source_elements_sha256"],
            "Wrong hierarchy",
        )
    fig = page(
        "What changes at the engine mounts",
        "One fitted blank    /    global displacement solves    /    the last three steps only refine the ends",
    )
    fig.texts[-1].set_text(
        "993 TURBO     /     993 115 021 53                                          UNMACHINED CONCEPT     /     01 JAN 2027"
    )
    ax = fig.add_axes([0.065, 0.208, 0.38, 0.538])
    faces = c[(x[c[:, 2], 0] > 355) & (x[c[:, 2], 1] == 36)][:, [2, 3, 7, 6]]
    faces = faces[(x[faces, 1] == 36).all(1)]
    polys = x[faces][:, :, [0, 2]]
    fixed = b[faces].all(1)
    a = polys[fixed, 1] - polys[fixed, 0]
    b = polys[fixed, 3] - polys[fixed, 0]
    area = np.abs(a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]).sum()
    require(abs(area - 531) < 1e-8, "Clamp area")
    for mask, color, line in ((~fixed, "#e1eaed", "#92a4af"), (fixed, "#cdf1e6", TEAL)):
        ax.add_collection(
            PolyCollection(
                polys[mask],
                closed=True,
                facecolors=color,
                edgecolors=line,
                linewidths=0.28,
            )
        )
    ax.set(
        xlim=(358, 392), ylim=(2, 36), aspect="equal", xlabel="X (mm)", ylabel="Z (mm)"
    )
    ax.set_title(
        "Right mount   /   Y = 36 mm", pad=14, loc="left", weight="bold", color=INK
    )
    ax.set_xticks([360, 365, 370, 375, 380, 385, 390])
    ax.text(
        0.50,
        0.5,
        "Fixed area\n531 mm²",
        ha="center",
        va="center",
        color=INK,
        transform=ax.transAxes,
        weight="bold",
        bbox={"facecolor": "white", "edgecolor": "none", "pad": 7},
    )
    ax2 = fig.add_axes([0.51, 0.208, 0.437, 0.538])
    ax2.set_title(
        "Relative energy increment (%)", pad=14, loc="left", weight="bold", color=INK
    )
    for j, (key, name, color) in enumerate(
        [("gravity", "Gravity", TEAL), ("combined", "Combined", RUST)]
    ):
        vals = [row["cases"][key]["relative_increment_energy_norm_pct"] for row in data]
        bars = ax2.bar(
            np.arange(len(data)) + (j - 0.5) * 0.38, vals, 0.35, color=color, label=name
        )
        ax2.bar_label(bars, fmt="%.2f", padding=4, size=10, weight="bold")
    ax2.set(ylim=(0, 14.4), yticks=[0, 2, 4, 6, 8, 10, 12, 14])
    ax2.set_xticks(
        np.arange(len(data)),
        [
            "Full grid\n0.75 mm",
            "End zones\n0.375 mm",
            "Rims\n0.1875 mm",
            "Rims\n0.09375 mm",
        ],
    )
    ax2.axhline(1, color=INK, lw=1.35, ls="--", label="1% target")
    ax2.legend(ncol=1, loc="upper right", frameon=False)
    for panel in (ax, ax2):
        for spine in panel.spines.values():
            spine.set_visible(False)
        panel.tick_params(length=0, pad=6)
    fig.text(
        0.51,
        0.08,
        "Pitch is local. The centre and arms stay at 0.75 mm.",
        size=10.5,
        color=SLATE,
    )
    fig.savefig(results / "refinement.png", dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("results", type=Path)
    p.add_argument("fields", type=Path)
    a = p.parse_args()
    render(a.results, a.fields)
