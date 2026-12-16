"""Make a two-panel figure from the carrier's published H15 selection checks."""

import json
from pathlib import Path

import matplotlib as mpl

mpl.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent


def get(name):
    return json.loads((ROOT / f"h15-{name}.json").read_text())


ink, grey, teal, rust = "#132f44", "#475f72", "#086b78", "#b34422"
mpl.rcParams.update({"font.family": "DejaVu Sans", "text.color": ink, "font.size": 11})
union = get("union")
rows = [
    ("Edges with a point", "witness", "edge_only"),
    ("Plus located face points", "witness", "with_probes"),
    ("Plus unresolved edges", "continuous", "with_probes"),
]
labels = [
    "Geometry screen",
    "Integer grids",
    "Child shapes",
    "Edge conflicts",
    "Grid and conflicts",
]
upper = [
    get(k)["coverage"]["gravity"]["optimistic_upper"] * 100
    for k in ("all-faces", "full-lattice", "condition")
]
upper += [get(k)["gravity"]["optimistic_upper"] * 100 for k in ("relaxed", "ceiling")]
fig = plt.figure(figsize=(14, 6.7), dpi=140)
fig.text(
    0.038,
    0.91,
    "993 Turbo   /   Can the H14 mesh support the next refinement?",
    fontsize=20,
    weight="bold",
)
fig.text(
    0.039,
    0.847,
    "A new mesh needs at least half of each traction-jump indicator. All values below are upper bounds.",
    color=grey,
    fontsize=13,
)
left = fig.add_axes([0.047, 0.195, 0.47, 0.48])
left.axis("off")
fig.text(
    0.04, 0.738, "01    Candidate inventories", color=teal, fontsize=15, weight="bold"
)
fig.text(
    0.556,
    0.738,
    "02    Gravity, including unresolved faces",
    color=teal,
    fontsize=15,
    weight="bold",
)
for x, label in zip([0.54, 0.74, 0.93], ["Gravity", "Combined", "Joint"], strict=True):
    left.text(x, 0.89, label, ha="center", color=grey)
for idx, (label, src, col) in enumerate(rows):
    y = 0.68 - idx * 0.245
    left.axhline(y + 0.136, color="#e0e8ee")
    left.text(0, y, label, va="center")
    for x, name in zip(
        [0.54, 0.74, 0.93], ["gravity", "combined", "joint"], strict=True
    ):
        val = union[src]["cases"][name][col]["upper"]
        left.text(
            x,
            y,
            f"{val:.3%}",
            ha="center",
            va="center",
            color=rust if val < 0.5 else ink,
            weight="bold",
        )
left.set_ylim(0, 1)
ax = fig.add_axes([0.701, 0.222, 0.231, 0.456])
for y, (value, label) in enumerate(zip(upper, labels, strict=True)):
    color = rust if value < 50 else teal
    ax.hlines(y, 50, value, color=color, lw=3)
    ax.plot(value, y, "o", color=color, ms=9)
    ax.text(value + 0.31, y, f"{value:.4f}%", va="center", color=color, weight="bold")
ax.set_yticks(range(5), labels)
ax.set_ylim(4.6, -0.6)
ax.set_xlim(49.5, 59.7)
ax.set_xticks([50, 52, 54, 56, 58], ["50%", "52%", "54%", "56%", "58%"])
ax.tick_params(length=0, colors=grey, pad=8)
ax.spines[:].set_visible(False)
ax.axvline(50, ls="--", color=grey, lw=1.25, zorder=0)
fig.text(
    0.04,
    0.07,
    "Refinement feasibility only. H14 remains the last complete solution. The separate energy convergence target is below 1% twice.",
    fontsize=12,
    color=grey,
)
fig.savefig(ROOT / "h15-selection.png", facecolor="white")
