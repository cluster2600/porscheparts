"""Render both load cases in carrier projections from portable JSON only."""

import argparse
import hashlib
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
from matplotlib import pyplot as plt
from matplotlib.colors import PowerNorm
import numpy as np


def render(folder, output):
    data = json.loads((folder / "energy-map.json").read_text())
    coarse, fine = data["coarse_level"], data["fine_level"]
    grids = {}
    for name, case in data["cases"].items():
        for plane, view in case["projections"].items():
            raw = (folder / view["filename"]).read_bytes()
            if hashlib.sha256(raw).hexdigest() != view["sha256"]:
                raise ValueError("Map digest differs")
            values = np.asarray(json.loads(raw))
            if (
                list(values.shape) != data["grid_shapes"][plane]
                or not np.all(np.isfinite(values))
                or np.min(values) < 0
                or abs(values.sum() - 1) > 1e-12
            ):
                raise ValueError("Incomplete or invalid energy projection")
            grids[name, plane] = 100 * values
    top = max(float(x.max()) for x in grids.values())
    norm = PowerNorm(0.25, vmin=0, vmax=top)
    dark, muted, accent = "#10243B", "#44566B", "#116260"
    fig = plt.figure(figsize=(13, 10.5), facecolor="white")
    fig.text(
        0.068,
        0.952,
        f"993 TURBO    /    ENGINE CARRIER                                       {coarse}  →  {fine}    /    FULL-FIELD COMPARISON",
        color=accent,
        fontsize=11,
        weight="bold",
    )
    fig.text(
        0.068,
        0.901,
        "Where the mesh refinement changed the solution",
        color=dark,
        fontsize=23,
        weight="bold",
    )
    fig.text(
        0.068,
        0.867,
        "Each 2 × 2 mm square sums correction energy through the part. Each view contains 100% of one load case.",
        color=muted,
        fontsize=12,
    )
    axis_width = 0.882
    for row, (name, title) in enumerate(
        (("gravity", "Gravity"), ("combined", "Combined loading"))
    ):
        record = data["cases"][name]
        y = 0.813 - row * 0.356
        fig.text(0.068, y, title, color=dark, weight="bold", fontsize=15)
        fig.text(
            0.95,
            y,
            f"{record['energy_Nmm']:.5g} N mm total     /     {100 * record['children_of_split_parents']['share']:.2f}% in refined cells     /     {record['minimum_cells_for_percent']['50']:,} cells for 50%",
            color=muted,
            fontsize=11,
            ha="right",
        )
        for plane, offset in (("XZ", 0.019), ("XY", 0.143)):
            left, right, low, high = data["extents_mm"][plane]
            height = axis_width * 13 / 10.5 * (high - low) / (right - left)
            ax = fig.add_axes([0.068, y - offset - height, axis_width, height])
            ax.set_facecolor("#EEF3F6")
            values = grids[name, plane]
            im = ax.imshow(
                np.ma.masked_equal(values, 0),
                cmap="inferno",
                norm=norm,
                interpolation="nearest",
                origin="lower",
                extent=(left, right, low, high),
            )
            ax.set_ylabel(f"{plane[1]} (mm)", fontsize=10, color=muted)
            ax.set_yticks([-20, 0, 20] if plane == "XZ" else [-30, 0, 30])
            ax.set_xticks(np.arange(-250, 251, 50))
            ax.tick_params(
                labelsize=9, colors=muted, length=2.5, pad=4, labelbottom=plane == "XY"
            )
            if plane == "XY":
                ax.text(
                    1,
                    -0.18,
                    "X (mm)",
                    ha="right",
                    va="top",
                    transform=ax.transAxes,
                    color=muted,
                    fontsize=9,
                )
            for side in ax.spines.values():
                side.set_visible(False)
    fig.text(0.068, 0.106, "Share per square", color=dark, fontsize=11, weight="bold")
    fig.text(0.068, 0.079, "Fourth-root color scale", color=muted, fontsize=9.5)
    bar = fig.colorbar(
        im, cax=fig.add_axes([0.275, 0.096, 0.675, 0.019]), orientation="horizontal"
    )
    bar.set_ticks([0, 0.0001, 0.001, 0.01, 0.1, 0.25, 0.5])
    bar.set_ticklabels(["0", "0.0001%", "0.001%", "0.01%", "0.1%", "0.25%", "0.5%"])
    bar.ax.tick_params(labelsize=9, colors=muted, length=3, pad=4)
    bar.outline.set_visible(False)
    fig.text(
        0.068,
        0.028,
        f"All {data['fine_cells']:,} tetrahedra contribute by centroid. Bright regions mark changes between meshes. No strength limit is shown.",
        fontsize=10.5,
        color=muted,
    )
    with output.open("xb") as f:
        fig.savefig(
            f,
            format="png",
            dpi=170,
            metadata={
                "Title": f"993 Turbo engine carrier • {coarse} to {fine} energy change"
            },
        )
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    render(args.folder, args.output)
