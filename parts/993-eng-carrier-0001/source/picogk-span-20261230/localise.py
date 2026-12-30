"""Locate the nested H8 correction and reintegrate both fields with extra points."""

import argparse
from hashlib import sha256
import json
from pathlib import Path

import numpy as np
from fitted import integration, NAMES, NEW_SHA
import h8 as h
from h8 import require

ZONE_LIMITS = [94.0, 215.0, 342.0]
ZONES = ["centre", "taper", "arm", "end"]
BINS = np.arange(-396, 397, 6)


def densities(grad, dv, u):
    _, _, lam, mu = h.brick(1.0, h.E, h.NU)
    du = u.transpose(0, 2, 1)[:, None] @ grad
    strain = (du + du.swapaxes(2, 3)) * 0.5
    w = (
        2 * mu * np.square(strain).sum(axis=(2, 3))
        + lam * np.trace(strain, axis1=2, axis2=3) ** 2
    )
    return (dv * w).sum(axis=1)


def measure(xyz, cells, u, guess, order):
    values = np.empty((2, 2, len(cells)))
    for k in range(0, len(cells), 2048):
        sl = slice(k, k + 2048)
        block = cells[sl]
        grad, dv = integration(xyz[block], order)
        for i in range(2):
            v = u[i, block]
            values[0, i, sl] = densities(grad, dv, v)
            values[1, i, sl] = densities(grad, dv, v - guess[i, block])
    require(np.isfinite(values).all() and np.min(values) >= 0, "Invalid energy")
    return values


def analyse(folder, authority):
    record = json.loads(authority.read_bytes())
    require(
        record["mode"] == "nested"
        and record["fit"]["retained_stl_sha256"] == NEW_SHA
        and record["E_MPa"] == h.E
        and record["nu"] == h.NU,
        "Mismatched run",
    )
    xyz, cells, u, guess = [
        np.load(folder / (key + ".npy"), mmap_mode="r", allow_pickle=False)
        for key in ("xyz", "cells", "u", "guess")
    ]
    require(
        sha256(xyz).hexdigest() == record["coordinates_sha256"]
        and sha256(cells).hexdigest() == record["elements_sha256"]
        and u.shape == guess.shape == (2, len(xyz), 3),
        "Mismatched fields",
    )
    mid = xyz[cells, 0].mean(1)
    zone = np.searchsorted(ZONE_LIMITS, abs(mid), side="right")
    out = dict(
        scope="Squared energy norm by element-centre X. Reintegrated fixed fields only. No re-solve, stress or local error bound.",
        manufacturing_authorized=False,
        coordinates_sha256=record["coordinates_sha256"],
        elements_sha256=record["elements_sha256"],
        bin_edges_mm=BINS.tolist(),
        absolute_x_breaks_mm=ZONE_LIMITS,
        zone_cells=dict(zip(ZONES, np.bincount(zone).tolist(), strict=True)),
        cases={},
    )
    original = measure(xyz, cells, u, guess, 2)
    print("Finished eight-point integration", flush=True)
    high = measure(xyz, cells, u, guess, 3)
    for i, name in enumerate(NAMES):
        row = record["cases"][name]
        full, correction = original[:, i]
        fine = full.sum()
        inc = correction.sum()
        require(
            abs(fine / row["work_Nmm"] - 1) < 1e-7
            and abs(inc / fine - (row["relative_increment_energy_norm_pct"] / 100) ** 2)
            < 1e-7,
            "Field energy mismatch",
        )
        bins = np.histogram(mid, bins=BINS, weights=correction)[0]
        require(abs(bins.sum() / inc - 1) < 1e-10, "Incomplete coverage")
        totals = np.bincount(zone, weights=correction)
        ordered = np.sort(correction)[::-1].cumsum()
        by_energy = dict()
        for target in (50, 80, 95):
            by_energy[str(target)] = int(
                1 + np.searchsorted(ordered, inc * target / 100)
            )
        out["cases"][name] = dict(
            fine_Nmm=fine,
            correction_Nmm=inc,
            zone_correction_Nmm=dict(zip(ZONES, totals.tolist(), strict=True)),
            cells_for_correction_pct=by_energy,
            bin_correction_Nmm=bins.tolist(),
            fine_27point_Nmm=high[0, i].sum(),
            correction_27point_Nmm=high[1, i].sum(),
            reintegrated_relative_increment_pct=100
            * np.sqrt(high[1, i].sum() / high[0, i].sum()),
        )
    return out


def draw(data, path):
    from figures import page, plt, TEAL, RUST, INK, SLATE

    fig = page(
        "Where refinement changes the solution",
        "Share of the squared energy correction per 6 mm band    /    fixed 1.5 mm boundary refined to 0.75 mm",
    )
    ax = fig.add_axes([0.085, 0.258, 0.86, 0.50])
    ax.set_facecolor("#ffffff")
    bins = np.array(data["bin_edges_mm"])
    for k, name in enumerate(NAMES):
        r = data["cases"][name]
        y = 100 * np.asarray(r["bin_correction_Nmm"]) / r["correction_Nmm"]
        ax.stairs(
            y, bins, color=(TEAL, RUST)[k], lw=2, label=name.capitalize(), fill=False
        )
    ax.set(xlim=(-396, 396), xticks=[-374, -215, -94, 0, 94, 215, 374])
    ax.set_xlabel("Position along the carrier, X (mm)", labelpad=10, color=SLATE)
    ax.set_ylabel("Share (%)", labelpad=12)
    ax.tick_params(length=0, pad=6)
    ax.spines[:].set_visible(False)
    for a, b in [(-396, -342), (-215, -94), (94, 215), (342, 396)]:
        ax.axvspan(a, b, facecolor="#e5eff1", zorder=-2)
    ax.grid(axis="y", color="#d6e1e6", lw=0.8)
    for x, name in zip(
        [-369, -278, -155, 0, 155, 278, 369],
        ["End", "Arm", "Taper", "Centre", "Taper", "Arm", "End"],
        strict=True,
    ):
        ax.text(
            x,
            1.035,
            name,
            transform=ax.get_xaxis_transform(),
            color=INK,
            weight="bold",
            ha="center",
        )
    fig.legend(
        *ax.get_legend_handles_labels(),
        ncol=2,
        frameon=False,
        loc="lower center",
        bbox_to_anchor=(0.5, 0.066),
    )
    fig.savefig(path, dpi=155)
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("fields", "reference", "output", "image"):
        parser.add_argument(name, type=Path)
    a = parser.parse_args()
    d = analyse(a.fields, a.reference)
    draw(d, a.image)
    with a.output.open("x") as stream:
        json.dump(d, stream, indent=2, allow_nan=False)
        stream.write("\n")
