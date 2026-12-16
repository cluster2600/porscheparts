"""Compare the last full-field correction with the next marking distribution."""

import hashlib
import json
import sys
from pathlib import Path

import matplotlib as mpl

mpl.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent
INK, MUTED = "#132f44", "#475f72"
BLUE, RUST = "#086b78", "#ba4921"


def render(level, output):
    d = json.loads((ROOT / f"h{level}-location.json").read_text())
    for key, file in [
        ("comparison", f"h{level}-results"),
        ("marking", f"jumps-h{level}"),
    ]:
        if (
            d[f"{key}_sha256"]
            != hashlib.sha256((ROOT / (file + ".json")).read_bytes()).hexdigest()
        ):
            raise ValueError(f"Wrong {key} for H{level}")
    groups = [
        ("edge_children", "Edges"),
        ("face_children", "Faces"),
        ("unchanged", "Unchanged"),
        ("condition_le_100", "κ ≤ 100"),
        ("condition_gt_100000", "κ > 100,000"),
        ("touches_patch", "Support or load"),
    ]
    mpl.rcParams.update(
        {"text.color": INK, "font.family": "DejaVu Sans", "font.size": 12}
    )
    fig, axes = plt.subplots(1, 2, figsize=(15.5, 7.4), dpi=150)
    fig.subplots_adjust(left=0.185, right=0.948, top=0.741, bottom=0.194, wspace=0.15)
    fig.text(
        0.04,
        0.927,
        f"993 TURBO    /    ENGINE CARRIER                       H{level - 1}  →  H{level}",
        color=MUTED,
        weight="bold",
        size=10,
    )
    fig.text(
        0.04,
        0.847,
        "Where the solution changed and where the mesh points next",
        size=20,
        weight="bold",
    )
    for ix, (case, label) in enumerate(
        [("gravity", "Gravity"), ("combined", "Combined")]
    ):
        ax = axes[ix]
        ax.set_xlim(0, 109)
        ax.set_ylim(-0.47, 5.47)
        ax.axis("off")
        ax.set_title(label, fontsize=15, weight="bold", loc="left", pad=12)
        ax.axhline(2.5, color="#cbd8df", lw=1)
        for i, (key, text) in enumerate(groups):
            y = 5 - i
            if ix == 0:
                ax.text(-4, y, text, ha="right", va="center", weight="bold", size=12)
            for name, dy, color in [("increment", 0.15, BLUE), ("jump", -0.15, RUST)]:
                pct = 100 * d["cases"][case]["shares"][key][name]
                ax.barh(y + dy, 100, height=0.21, color="#edf2f4")
                ax.barh(y + dy, pct, height=0.21, color=color)
                form = f"{pct:.2f}%" if pct < 1 else f"{pct:.1f}%"
                ax.text(
                    pct + 1.3,
                    y + dy,
                    form,
                    va="center",
                    size=10.5,
                    color=color,
                    weight="bold",
                )
    fig.text(0.041, 0.788, "■   Correction energy", color=BLUE, weight="bold", size=12)
    fig.text(0.041, 0.753, "■   Jump indicator", color=RUST, weight="bold", size=12)
    fig.text(
        0.04,
        0.113,
        "The first three rows partition the mesh by how each cell was formed. The remaining groups can overlap.",
        size=11,
        weight="bold",
    )
    fig.text(
        0.04,
        0.056,
        "Each track spans 0–100% of one total. κ is the condition number of the cell Jacobian. The last row includes cells touching a prescribed or loaded node.",
        size=10.1,
        color=MUTED,
    )
    fig.savefig(output, facecolor="white", metadata={"Software": "Carrier analysis"})
    plt.close(fig)


if __name__ == "__main__":
    render(int(sys.argv[1]), Path(sys.argv[2]))
