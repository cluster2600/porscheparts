"""Render the carrier convergence history from the public, complete comparisons."""

import json
from pathlib import Path

import matplotlib as mpl
import numpy as np

mpl.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent
past = json.loads(
    (ROOT.parent / "carrier-h10-native-results-20261107/figure-inputs.json").read_text()
)["data"]
h11 = json.loads((ROOT / "results.json").read_text())
h12 = json.loads((ROOT / "h12-results.json").read_text())
if any(
    row["status"] != "complete_two_case_reconstruction_global_checks_passed"
    for row in (h11, h12)
):
    raise ValueError("Both complete comparisons are required")
# Previous H7–H8 values from carrier-h9-native-results-20261107.md, table 1.
cases = [
    ("gravity", "Gravity", 0.81168514, "#086b78"),
    ("combined", "Combined", 1.47583589, "#ba4921"),
]
ink, subtle = "#132f44", "#475f72"
mpl.rcParams.update(
    {
        "text.color": ink,
        "axes.labelcolor": subtle,
        "font.size": 12,
        "font.family": "DejaVu Sans",
    }
)
fig, ax = plt.subplots(figsize=(13.3, 5.8), dpi=150)
fig.subplots_adjust(left=0.081, right=0.969, bottom=0.235, top=0.752)
fig.text(
    0.05,
    0.92,
    "993 TURBO    /    ENGINE CARRIER                                   16 DEC 2026",
    color=subtle,
    size=10,
    weight="bold",
)
fig.text(0.05, 0.83, "Full-field change after each refinement", size=21, weight="bold")
ax.set_axisbelow(True)
ax.spines[:].set_visible(False)
ax.grid(axis="y", color="#dfe7eb", lw=0.8)
ax.tick_params(length=0, labelcolor=subtle, pad=8)
ax.set(
    ylim=(0, 3.85),
    xlim=(-0.53, 4.53),
    yticks=np.arange(4),
    yticklabels=[f"{i}%" for i in range(4)],
)
ax.set_xticks(range(5), [f"H{k}  →  H{k + 1}" for k in range(7, 12)])
ax.axhspan(0, 1, color="#e9f4ed")
for i, (case, label, initial, color) in enumerate(cases):
    values = [initial] + [100 * x["normalized_energy_difference"] for x in past[case]]
    values.append(h11["cases"][case]["H10_to_H11"]["increment_percent"])
    values.append(h12["cases"][case]["H11_to_H12"]["increment_percent"])
    bars = ax.bar(
        np.arange(5) + (i - 0.5) * 0.33, values, width=0.283, color=color, label=label
    )
    ax.bar_label(
        bars,
        fmt="%.3f%%",
        padding=5,
        fontsize=11,
        weight="bold",
        color=color,
        bbox={"boxstyle": "square,pad=0.12", "fc": "white", "ec": "none"},
    )
ax.axhline(1, lw=1.25, ls=(0, (4, 3)), color="#326048")
ax.legend(
    loc="upper right",
    bbox_to_anchor=(1.02, 1.2),
    ncol=2,
    frameon=False,
    fontsize=11,
    handlelength=0.9,
)
fig.text(
    0.05,
    0.102,
    "Target    Both loads below 1% for two consecutive steps in the relative energy norm.",
    size=11,
    weight="bold",
)
fig.text(
    0.05,
    0.042,
    "Historical steps use 7-digit fields. H9 to H10 uses 17 digits. H11 and H12 use a local double-precision solver.",
    size=10.5,
    color=subtle,
)
fig.savefig(
    ROOT / "increments.png",
    facecolor="white",
    metadata={"Software": "Carrier analysis"},
)
