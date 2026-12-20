"""Render the section and flow comparison from the saved numerical screen."""
import json
from pathlib import Path

import matplotlib.pyplot as plt

folder = Path(__file__).resolve().parents[1] / "evidence"
report = json.loads((folder / "flat-fan-trade.json").read_text())
fig, axes = plt.subplots(1, 3, figsize=(13, 4.6), layout="constrained")
fig.suptitle("993   /   Horizontal fan     •     1D design study at 5.95 kW", fontsize=19)
series = [dict(sections=json.loads((folder / "flat-fan-993-f0.json").read_text())["chosen_design"]["sections"],
               points=report["baseline"])] + report["best_by_size"]
for i, row in enumerate(series):
    name = "F0 · 9 blades" if not i else f'{2*row["radius_mm"]:.1f} mm · {row["blades"]} blades'
    for axis, key in zip(axes[:2], ("chord_mm", "camber_deg")):
        axis.plot([s["radius_mm"] for s in row["sections"]], [s[key] for s in row["sections"]], ".-")
    axes[2].plot([80,100,120], [p["flow_m3_s"] for p in row["points"]], "o-", label=name)
for axis, title in zip(axes, ("Section chord (mm)", "Blade camber (degrees)", "Airflow (m³/s)")):
    axis.set_title(title, pad=12)
    axis.set_xlabel("System resistance (% of reference)" if axis is axes[2] else "Radius (mm)")
    axis.grid(alpha=.2)
    axis.spines[["right","top"]].set_visible(False)
fig.legend(*axes[2].get_legend_handles_labels(), loc="outside lower center", ncols=len(series), frameon=False)
fig.savefig(folder / "flat-fan-trade.png", dpi=130)
