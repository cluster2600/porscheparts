"""Visualize the fixed-shape, two-load low-energy subset by projected volume."""

import argparse
import hashlib
import json
from pathlib import Path

import matplotlib as mpl
import numpy as np

mpl.use("Agg")
from matplotlib import pyplot as plt
from matplotlib.colors import LinearSegmentedColormap


def render(folder, output):
    data = json.loads((folder / "result.json").read_text())
    dark, subtle, teal = "#142d40", "#485e70", "#0a666c"
    fig = plt.figure(figsize=(13, 7.4), dpi=155, facecolor="white")
    fig.text(
        0.07,
        0.934,
        "993 TURBO    /    ENGINE CARRIER                                     "
        + data["level"]
        + "    /    FIXED GEOMETRY",
        color=teal,
        size=11,
        weight="bold",
    )
    fig.text(
        0.07,
        0.86,
        "Where both loads store little elastic energy",
        color=dark,
        size=22,
        weight="bold",
    )
    low = data["low_volume"]["10"]
    shares = low["energy_share"]
    fig.text(
        0.07,
        0.807,
        f"The lowest 10% by volume ({1000 * low['mass_kg']:.1f} g) stores {100 * shares['gravity']:.3f}% of gravity energy and {100 * shares['combined']:.3f}% of combined-load energy.",
        color=subtle,
        size=12,
    )
    cmap = LinearSegmentedColormap.from_list(
        "fraction", ["#19334b", "#116174", "#219992", "#82caaa", "#f6db7b", "#ffac32"]
    )
    for plane, y in (("XZ", 0.58), ("XY", 0.31)):
        record = data["projections"][plane]
        raw = (folder / record["grid_file"]).read_bytes()
        if hashlib.sha256(raw).hexdigest() != record["grid_sha256"]:
            raise ValueError("Changed projection")
        a = json.loads(raw)
        v, b = [np.array(a[k]) for k in ("volume_mm3", "low_volume_mm3")]
        if (
            v.shape != b.shape
            or list(v.shape) != record["grid_shape"]
            or not np.all((b >= 0) & (b <= v + 1e-8))
            or not np.isclose(v.sum(), data["volume_mm3"], rtol=1e-12)
            or not np.isclose(b.sum(), low["volume_mm3"], rtol=1e-12)
        ):
            raise ValueError("Invalid projected volumes")
        extent = record["extent_mm"]
        height = 0.88 * 13 / 7.4 * (extent[3] - extent[2]) / (extent[1] - extent[0])
        ax = fig.add_axes([0.07, y, 0.88, height], facecolor="#edf2f6")
        share = np.divide(b, v, out=np.zeros_like(b), where=v > 0)
        im = ax.imshow(
            np.ma.masked_where(v == 0, 100 * share),
            origin="lower",
            extent=extent,
            vmin=0,
            vmax=100,
            cmap=cmap,
            interpolation="nearest",
        )
        ax.set_ylabel(f"{plane[-1]} (mm)", color=subtle)
        ax.set_yticks([-20, 0, 20] if plane == "XZ" else [-30, 0, 30])
        ax.set_xticks(np.arange(-250, 251, 50))
        ax.tick_params(length=3, colors=subtle, labelsize=9, labelbottom=plane == "XY")
        ax.spines[:].set_visible(False)
        if plane == "XY":
            ax.text(
                1,
                -0.193,
                "X (mm)",
                ha="right",
                va="top",
                transform=ax.transAxes,
                color=subtle,
            )
    fig.text(
        0.07,
        0.178,
        "Low-energy volume in each 2 × 2 mm bin",
        color=dark,
        size=11,
        weight="bold",
    )
    c = fig.colorbar(
        im,
        cax=fig.add_axes([0.47, 0.173, 0.48, 0.027]),
        orientation="horizontal",
        format="%.0f%%",
    )
    c.outline.set_visible(False)
    c.ax.tick_params(length=3, colors=subtle, labelsize=10)
    fig.text(
        0.07,
        0.078,
        "Each view sums through the entire carrier. A yellow bin can contain thin material or a mounting surface.",
        color=subtle,
        size=11,
    )
    fig.text(
        0.07,
        0.04,
        "Use the map to select regions for a new analysis. It does not establish how much material can be removed.",
        color=dark,
        size=11,
        weight="bold",
    )
    with output.open("xb") as f:
        fig.savefig(f, format="png", metadata={"Software": "Carrier analysis"})
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    render(args.folder, args.output)
