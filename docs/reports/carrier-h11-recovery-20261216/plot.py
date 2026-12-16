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
last = 13
records = {
    level: json.loads(
        (
            ROOT / ("results.json" if level == 11 else f"h{level}-results.json")
        ).read_text()
    )
    for level in range(11, last + 1)
}
if any(
    row["status"] != "complete_two_case_reconstruction_global_checks_passed"
    for row in records.values()
):
    raise ValueError("Only complete comparisons are accepted")
count = last - 7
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
fig, ax = plt.subplots(figsize=(15.5, 6.2), dpi=150)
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
    xlim=(-0.53, count - 0.47),
    yticks=np.arange(4),
    yticklabels=[f"{i}%" for i in range(4)],
)
ax.set_xticks(range(count), [f"H{k}  →  H{k + 1}" for k in range(7, last)])
ax.axhspan(0, 1, color="#e9f4ed")
for i, (case, label, initial, color) in enumerate(cases):
    values = [initial] + [100 * x["normalized_energy_difference"] for x in past[case]]
    for level, record in records.items():
        values.append(
            record["cases"][case][f"H{level - 1}_to_H{level}"]["increment_percent"]
        )
    bars = ax.bar(
        np.arange(count) + (i - 0.5) * 0.33,
        values,
        width=0.283,
        color=color,
        label=label,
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
    "Historical steps use 7-digit fields. H9 to H10 uses 17 digits. From H11 onward the local solver uses double precision.",
    size=10.5,
    color=subtle,
)
fig.savefig(
    ROOT / "increments.png",
    facecolor="white",
    metadata={"Software": "Carrier analysis"},
)
