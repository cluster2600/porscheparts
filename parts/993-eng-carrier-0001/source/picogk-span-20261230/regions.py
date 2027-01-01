"""Compare three partial 0.375 mm refinements of the same 0.75 mm carrier."""

import argparse
import json
from hashlib import sha256
from pathlib import Path

import numpy as np
from figures import INK, RUST, SLATE, TEAL, page, plt
from h8 import require
from matplotlib.colors import ListedColormap


def read_mesh(folder, row):
    x, c = [
        np.load(folder / (key + ".npy"), allow_pickle=False, mmap_mode="r")
        for key in ("xyz", "cells")
    ]
    require(
        sha256(x).hexdigest() == row["coordinates_sha256"]
        and sha256(c).hexdigest() == row["elements_sha256"],
        "Mesh mismatch",
    )
    return x, c


def project(x, c):
    centre = np.column_stack([x[c, axis].mean(1) for axis in (0, 1)])
    counts, _, _ = np.histogram2d(
        *centre.T, bins=(1600, 240), range=((-400, 400), (-60, 60))
    )
    require(counts.sum() == len(c), "Clipped centres")
    return counts.T > 0


def draw(results, baseline, folders):
    base = json.loads((results / "fitted-nested.json").read_bytes())
    x, _ = read_mesh(baseline, base)
    # Dots on a 0.5 mm grid would hide the unrefined material. Show all
    # parent nodes as a background, then overlay only the new child centres.
    fig = page(
        "Which regions change the answer?",
        "Three independent solves from the same 0.75 mm model    /    orange marks 0.375 mm children in plan view",
    )
    fig.texts[-1].set_text(
        fig.texts[-1].get_text().replace("31 DEC 2026", "01 JAN 2027")
    )
    for left, title, color in (
        (0.048, "REGION REFINED", SLATE),
        (0.25, "PROJECTED H8 CELLS", SLATE),
        (0.807, "GRAVITY", TEAL),
        (0.891, "COMBINED", INK),
    ):
        fig.text(left, 0.78, title, color=color, size=10, weight="bold")
    labels = ["Ends only", "Tapers and arms", "Energy selection"]
    for i, (name, label, folder) in enumerate(
        zip(("coupled", "arms", "adaptive"), labels, folders, strict=True)
    ):
        row = json.loads((results / (name + ".json")).read_bytes())
        xf, cf = read_mesh(folder, row)
        n = row["parents_split"]
        require(
            row["source_coordinates_sha256"] == base["coordinates_sha256"]
            and row["source_elements_sha256"] == base["elements_sha256"]
            and len(cf) == base["cells"] + 7 * n,
            "Mixed refinement levels",
        )
        y = 0.663 - 0.201 * i
        ax = fig.add_axes([0.24, y - 0.085, 0.545, 0.17])
        ax.scatter(x[:, 0], x[:, 1], s=0.28, linewidths=0, color="#b6c9d2")
        mask = project(xf, cf[-8 * n :])
        ax.imshow(
            mask,
            extent=(-400, 400, -60, 60),
            origin="lower",
            cmap=ListedColormap(["none", RUST]),
            interpolation="nearest",
            zorder=3,
        )
        ax.set(xlim=(-400, 400), ylim=(-60, 60), aspect="equal")
        ax.set_axis_off()
        fig.text(0.048, y + 0.009, label, color=INK, size=14, weight="bold")
        fig.text(0.048, y - 0.026, f"{n:,} parents split", color=SLATE, size=11)
        for case, left, color in (("gravity", 0.807, TEAL), ("combined", 0.891, INK)):
            value = row["cases"][case]["relative_increment_energy_norm_pct"]
            fig.text(
                left, y - 0.011, f"{value:.2f}%", color=color, size=15, weight="bold"
            )
    fig.text(
        0.048,
        0.106,
        "Each percentage is the relative energy increment for one mesh. Overlapping projections show any refined layer.",
        color=SLATE,
        size=11,
    )
    fig.savefig(results / "regions.png", dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("results", type=Path)
    p.add_argument("baseline", type=Path)
    p.add_argument("folders", type=Path, nargs=3, metavar="FIELDS")
    a = p.parse_args()
    draw(a.results, a.baseline, a.folders)
