"""Generate section drawings from the repaired STL and compare three H8 grids."""

import argparse
import hashlib
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
from matplotlib import pyplot as plt
import numpy as np

from inspect_stock import section
from layers import mesh

INK = "#112f43"
TEAL = "#007a73"
RUST = "#bd5321"
SLATE = "#536c7c"
BG = "#f3f7f8"
plt.rcParams.update(
    {
        "text.color": INK,
        "axes.labelcolor": SLATE,
        "xtick.color": SLATE,
        "ytick.color": SLATE,
        "font.size": 11,
    }
)


def page(title, subtitle):
    fig = plt.figure(figsize=(13.5, 7.3), facecolor=BG)
    fig.text(0.045, 0.934, title, size=23, weight="bold")
    fig.text(0.045, 0.883, subtitle, size=12, color=SLATE)
    fig.text(
        0.045,
        0.034,
        "993 TURBO     /     993 115 021 53                                          UNMACHINED CONCEPT     /     31 DEC 2026",
        weight="bold",
        size=10,
        color=SLATE,
    )
    return fig


def sections(folder, out, data):
    path = folder / "retained.stl"
    with path.open("rb") as f:
        if hashlib.file_digest(f, "sha256").hexdigest() != data["retained_stl_sha256"]:
            raise ValueError("Unexpected source")
    tri = mesh(path, data["reread"])
    fig = page(
        "One field, three sections",
        "Cuts through the repaired surface    /    dimensions in mm    /    end stock and four bolt landings remain solid",
    )
    ax = fig.add_axes([0.04, 0.535, 0.92, 0.32])
    for g in section(tri, 1, 0.01821).geoms:
        z, x = g.exterior.xy
        ax.fill(x, z, color=TEAL)
    ax.set(xlim=(-412, 412), ylim=(-40, 88), aspect="equal")
    ax.axis("off")
    ax.plot([-374, 374], [60, 60], color=SLATE, lw=0.9)
    for x in [-374, 374]:
        ax.plot([x, x], [10, 67], ls="--", color=RUST, lw=1.3)
        ax.scatter(x, 19, s=30, c="white", edgecolor=RUST, zorder=4)
    ax.text(
        0,
        60,
        "  748 assumed span  ",
        ha="center",
        va="center",
        backgroundcolor=BG,
        size=13,
        weight="bold",
    )
    ax.text(0, 22, "Flat pad     Z = 0", ha="center")
    ax.text(-287, -28, "19 offset at each end", ha="center", color=SLATE)
    ax.text(268, -28, "Bend starts at |X| = 130", ha="center", color=SLATE)
    for left, x, title, caption in [
        (
            0.045,
            69.7481,
            "Through the right landings",
            "6 web   /   9 at the landing   /   22 depth",
        ),
        (
            0.52,
            266.0171,
            "Through the open arm",
            "4 web   /   4 lip   /   62 overall width",
        ),
    ]:
        ax = fig.add_axes([left, 0.126, 0.433, 0.348])
        for g in section(tri, 0, x).geoms:
            y, z = np.asarray(g.exterior.coords).T
            ax.fill(y, z - z.max(), color=INK)
        ax.set(xlim=(-65, 65), ylim=(-28, 9), aspect="equal")
        ax.axis("off")
        ax.text(-64, 5, f"X = {x:.2f}", color=TEAL, size=11, weight="bold")
        fig.text(left, 0.476, title, weight="bold", size=16)
        fig.text(left, 0.431, caption, color=SLATE)
        fig.text(
            left,
            0.141,
            "Y  →     |     Local Z measured from the outer face",
            size=10,
            color=SLATE,
        )
    fig.savefig(out / "sections.png", dpi=155)
    plt.close(fig)


def response(out):
    fig = page(
        "Original 6 mm blend  /  the boundary changes the answer",
        "Full-load work, F · u in N mm    /    same patch loads and clamps    /    each line follows one fixed voxel boundary",
    )
    pairs = [("cycle", "3 mm boundary", TEAL), ("rescan", "1.5 mm boundary", RUST)]
    for k, (key, label) in enumerate(
        [
            ("gravity", "Gravity   ·   2 kN"),
            ("combined", "Combined   ·   4 kN and 850 N m"),
        ]
    ):
        ax = fig.add_axes([0.085 + k * 0.484, 0.265, 0.38, 0.505])
        ax.set_facecolor(BG)
        for name, legend, color in pairs:
            levels = json.loads((out / (name + ".json")).read_bytes())["levels"]
            x = [np.log2(3 / d["pitch_mm"]) for d in levels]
            y = [d["cases"][key]["work_Nmm"] for d in levels]
            ax.plot(x, y, "o-", lw=2.6, ms=8, label=legend, color=color)
            for i, j in zip(x, y):
                ax.annotate(
                    f"{j:,.1f}",
                    (i, j),
                    xytext=(0, -20 if color == RUST else 13),
                    textcoords="offset points",
                    ha="center",
                    color=color,
                    weight="bold",
                )
        direct = json.loads((out / "direct.json").read_bytes())["cases"][key][
            "work_Nmm"
        ]
        ax.scatter(
            [2],
            [direct],
            color=INK,
            s=74,
            marker="D",
            label="Direct 0.75 mm scan",
            zorder=5,
        )
        ax.annotate(
            f"{direct:,.1f}",
            (2, direct),
            xytext=(-12, 7),
            textcoords="offset points",
            ha="right",
            va="bottom",
            color=INK,
            weight="bold",
        )
        ax.set_title(label, loc="left", weight="bold", size=15, pad=16)
        ax.set_xticks([0, 1, 2], ["3.00", "1.50", "0.75"])
        ax.set_xlabel("H8 element edge (mm)", labelpad=10)
        ax.set(xlim=(-0.22, 2.22), ylim=(800, 1350) if not k else (4700, 7300))
        ax.grid(axis="y", color="#d6e1e6", lw=1)
        ax.spines[:].set_visible(False)
        ax.tick_params(length=0, pad=8)
        if not k:
            fig.legend(
                *ax.get_legend_handles_labels(),
                loc="lower center",
                bbox_to_anchor=(0.5, 0.075),
                ncol=3,
                frameon=False,
            )
    fig.savefig(out / "response.png", dpi=155)
    plt.close(fig)


def updated(out):
    def get(name):
        return json.loads((out / (name + ".json")).read_bytes())

    nested = get("fitted-nested")
    direct = get("fitted-direct")
    fig = page(
        "How much difference does the mesh make?",
        "5 mm end blend    /    0.75 mm nominal bricks    /    identical load squares and fixed ends",
    )
    ax = fig.add_axes([0.086, 0.268, 0.345, 0.48])
    ax.set_facecolor(BG)
    ax.set_title(
        "Surface distance, RMS (mm)", loc="left", weight="bold", size=15, pad=21
    )
    for start, color, title in [(0, RUST, "Regular"), (1, TEAL, "Adjusted")]:
        name = ("before", "after")[start]
        y = [
            direct["fit"][name + "_" + key]["rms_mm"]
            for key in ("nodes", "face_centres")
        ]
        x = np.arange(2) + (start - 0.5) * 0.33
        bars = ax.bar(x, y, 0.3, label=title, color=color)
        ax.bar_label(bars, fmt="%.3f", color=color, padding=6, weight="bold")
    ax.set(ylim=(0, 0.26), xticks=[0, 1], xticklabels=["Nodes", "Face centres"])
    ax.legend(frameon=False, ncol=2, loc="upper center", bbox_to_anchor=(0.5, -0.14))
    ax.spines[:].set_visible(False)
    ax.tick_params(length=0, pad=8)
    ax.grid(axis="y", color="#d6e1e6")
    ax.set_axisbelow(True)
    fig.text(0.501, 0.794, "Combined load", weight="bold", size=15)
    a = nested["cases"]["combined"]
    b = direct["cases"]["combined"]
    lines = [
        (
            "01   Change the boundary sampling",
            f"{100 * abs(b['work_Nmm'] / a['work_Nmm'] - 1):.2f}%",
            "Difference in work across two adjusted grids",
            TEAL,
            0.65,
        ),
        (
            "02   Refine one fixed boundary",
            f"{a['relative_increment_energy_norm_pct']:.2f}%",
            "Energy norm of the correction relative to the fine result",
            RUST,
            0.395,
        ),
    ]
    for title, value, caption, color, y0 in lines:
        fig.text(0.501, y0, title, size=12, weight="bold", color=color)
        fig.text(0.501, y0 - 0.089, value, size=30, weight="bold", color=color)
        fig.text(0.501, y0 - 0.15, caption, size=11, color=SLATE)
    fig.text(
        0.501,
        0.117,
        "The 1% convergence criterion applies to 02 only.",
        weight="bold",
        size=11,
    )
    fig.savefig(out / "fit.png", dpi=155)
    plt.close(fig)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("local_run", type=Path)
    p.add_argument("report_dir", type=Path)
    args = p.parse_args()
    data = json.loads((args.report_dir / "flat.json").read_bytes())
    sections(args.local_run, args.report_dir, data["local"])
    response(args.report_dir)
    updated(args.report_dir)
