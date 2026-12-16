"""Generate plan views by projecting solved hexahedra onto the X-Y plane."""

import argparse
from pathlib import Path

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LogNorm


def project(xy, pitch, value):
    origin = xy.min(0)
    ij = np.rint((xy - origin) / pitch).astype(int)
    if not np.allclose(ij * pitch + origin, xy, atol=1e-7, rtol=0):
        raise ValueError("Grid pitch mismatch")
    data = np.full(ij.max(0) + 1, np.nan)
    np.fmax.at(data, tuple(ij.T), value)
    return data.T


def render(folder, pitch, output):
    with np.load(folder / f"fields-{pitch}.npz") as inp:
        cells = inp["cells"]
        xy = inp["xyz_mm"][cells, :2].mean(1)
        views = []
        for name in ("gravity", "combined"):
            disp = np.linalg.norm(inp[name + "_u_mm"], axis=1)[cells].max(1)
            stress = inp[name + "_vm_MPa"].max(1)
            views.append((project(xy, pitch, disp), project(xy, pitch, stress)))
    ink = "#143149"
    teal = "#007780"
    fig = plt.figure(figsize=(12, 8.1), facecolor="white")
    fig.text(
        0.04,
        0.932,
        "Where the carrier moves under load",
        color=ink,
        fontsize=22,
        fontweight="bold",
    )
    fig.text(
        0.04,
        0.884,
        f"Direct PicoGK model    /    {pitch:g} mm brick grid    /    Maximum through each column    /    Undeformed plan view",
        color=teal,
        fontsize=11,
    )
    labels = ["Gravity   ·   2 kN", "Combined   ·   4 kN and 850 N m"]
    for i, (disp, stress) in enumerate(views):
        top = 0.826 - i * 0.387
        for k, values in enumerate((disp, stress)):
            y = top - k * 0.17
            title = (
                labels[i]
                + "    /    "
                + (
                    "Displacement magnitude  (mm)"
                    if k == 0
                    else "Von Mises stress  (MPa)"
                )
            )
            fig.text(0.04, y, title, fontsize=11, fontweight="bold", color=ink)
            ax = fig.add_axes([0.04, y - 0.14, 0.845, 0.126])
            opts = (
                dict(cmap="viridis", vmin=0, vmax=np.nanmax(disp))
                if k == 0
                else dict(cmap="inferno", norm=LogNorm(vmin=1, vmax=1000))
            )
            im = ax.imshow(values, origin="lower", interpolation="nearest", **opts)
            ax.set_axis_off()
            bar = fig.add_axes([0.907, y - 0.14, 0.011, 0.126])
            cb = fig.colorbar(im, cax=bar, extend="both" if k else "neither")
            cb.ax.tick_params(labelsize=8, length=2)
            cb.outline.set_visible(False)
    fig.text(
        0.04,
        0.045,
        "Displacement uses a separate linear scale per load. Stress uses a shared logarithmic scale clipped to 1–1,000 MPa.",
        fontsize=10,
        color=ink,
    )
    fig.text(
        0.04,
        0.018,
        "Study loads, fixed eye walls and a coarse representation of the skins. Local peaks are mesh sensitive.",
        fontsize=10,
        color=ink,
    )
    fig.savefig(output, dpi=170)
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("pitch", type=float)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    render(args.folder, args.pitch, args.output)
