"""Compare two alternatives with the original reference at the right-hand eye."""

import argparse
import json
from pathlib import Path

import matplotlib
import numpy as np
from measure import mesh
from sections import cut, spans

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection


def render(root, paths, output):
    fig = plt.figure(figsize=(13, 5.5), facecolor="#f6f9fa")
    ink = "#153349"
    teal = "#007780"
    fig.text(
        0.04,
        0.892,
        "Closing the hollow arm at the end eye",
        fontsize=22,
        fontweight="bold",
        color=ink,
    )
    fig.text(
        0.04,
        0.819,
        "Section through Y = 0.031 mm    /    Build along +X    /    Identical bore centres and outside envelope",
        fontsize=11.5,
        color=teal,
    )
    reference = json.loads((root / "0250.json").read_text())
    for i, (name, file) in enumerate(
        zip(("Reference", "Taper", "Ramp"), paths, strict=True)
    ):
        data = (
            json.loads((root / (name.lower() + ".json")).read_text())
            if i
            else reference
        )
        record = (
            data["vertical"]
            if i
            else json.loads((root / "tilt-0-90-report.json").read_text())
        )
        tri = mesh(file)
        if len(tri) != data["measure"]["triangles"]:
            raise ValueError("Wrong mesh")
        x = tri[:, :, 0]
        y = tri[:, :, 1]
        selected = tri[(x.max(1) > 225) & (y.min(1) <= 0.031) & (y.max(1) > 0.031)]
        lines = cut(selected[:, :, [1, 0, 2]].astype(float), 0.031)
        left = 0.04 + 0.32 * i
        ax = fig.add_axes([left, 0.25, 0.284, 0.437])
        ax.set_aspect("equal")
        ax.set_xlim(229, 299)
        ax.set_ylim(-24, 24)
        ax.set_yticks([-20, 0, 20])
        ax.set_xticks([230, 240, 250, 260, 270, 280, 290])
        ax.tick_params(colors="#647888", labelsize=8, length=2)
        ax.set_title(
            name, loc="left", fontsize=13, fontweight="bold", pad=12, color=ink
        )
        for spine in ax.spines.values():
            spine.set_edgecolor("#c9d6dc")
        ax.grid(color="#e6ecef", lw=0.55, zorder=0)
        columns = []
        for abscissa in np.arange(229.021, 297, 0.04):
            for lo, hi in spans(lines, abscissa):
                columns.append([(abscissa, lo), (abscissa, hi)])
        ax.add_collection(
            LineCollection(columns, colors=teal, linewidths=0.46, zorder=2)
        )
        ax.add_collection(LineCollection(lines, colors=ink, linewidths=0.7, zorder=3))
        ax.axvline(260, color="#be4e1c", linestyle="--", lw=1, zorder=4)
        ax.annotate(
            "+X",
            xy=(293, 20),
            xytext=(278, 20),
            arrowprops=dict(arrowstyle="->", color=ink),
            ha="right",
            va="center",
            fontsize=10,
            color=ink,
        )
        peak = record["largest_added_footprints"][0]["area_mm2"]
        fig.text(
            left,
            0.143,
            f"{data['stl_mass_kg']:.4f} kg     /     {peak:,.1f} mm²",
            fontsize=13,
            weight="bold",
            color=ink,
        )
    fig.text(
        0.04,
        0.048,
        "Each caption gives total mass and the largest new area in one 40 μm layer across the entire part. Dashed line at X = 260 mm.",
        fontsize=10.5,
        color=ink,
    )
    fig.savefig(output, dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("report", type=Path)
    p.add_argument("stl", nargs=3, type=Path)
    p.add_argument("output", type=Path)
    args = p.parse_args()
    render(args.report, args.stl, args.output)
