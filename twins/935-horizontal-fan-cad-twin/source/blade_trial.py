"""Compare a fixed chord fairing with the 935 specimen fit, privately.

Run blade_trial.py ROTOR.obj NEW_PRIVATE_DIR. The source fit used the same
scan. The comparison is descriptive and confers no dimensional qualification.
"""

from __future__ import annotations

import argparse
import json
import platform
from copy import deepcopy
from importlib.metadata import version
from pathlib import Path

import numpy as np

from fan_common import (BLADE_COUNT, PARAMS, ROTOR_SCAN_SHA256, cylindrical,
                        load_obj, sha256, to_fan, tri_centroids_areas)

WEIGHT = 0.5
SIDES = ("upper", "lower")
PITCH = 2 * np.pi / BLADE_COUNT


def fair(blade):
    """Penalise curvature changes, fixing the four end knots used by the CAD caps."""
    out = deepcopy(blade)
    x = np.array(blade["chord_stations_x"])
    if x.shape != (25,) or not np.all(np.diff(x) > 0) or (x[0], x[-1]) != (0, 1):
        raise ValueError("expected the master's 25 increasing chord stations")
    # A common linear map at every radius commutes with polynomial evaluation.
    # Omit the rounded ends entirely from the objective.
    slope = np.diff(np.eye(len(x)), axis=0) * (0.05 / np.diff(x))[:, None]
    pitch = np.diff(x[3:-3])
    curvature = 0.10 * np.diff(slope[3:-3], axis=0) / (pitch[:-1] + pitch[1:])[:, None]
    bend = np.diff(curvature, axis=0)
    free = slice(4, -4)
    design = bend[:, free]
    system = np.eye(design.shape[1]) + WEIGHT * design.T @ design
    for side in SIDES:
        y = np.array(blade["radial_polynomials"][side], dtype=float)
        y[free] -= np.linalg.solve(system, design.T @ (bend @ y) * WEIGHT)
        out["radial_polynomials"][side] = y.tolist()
    out["trial"] = {"method": "fixed-end chord fairing", "weight": WEIGHT,
                    "sections": "original fit observations retained", "release": False}
    return out


def specimen_phase(theta, blade):
    slot = np.rint(theta / PITCH).astype(int)
    index = slot % BLADE_COUNT
    offset = np.deg2rad(blade["blade_angular_offsets_deg"])[index]
    return theta - slot * PITCH - offset, index


def ripple(blade, radius):
    """RMS change in curvature proxy on actual unwrapped loft input points."""
    from build_cad import SIDE_POINTS, section_points_3d

    points = np.array(section_points_3d(blade, radius))
    r, theta, z = cylindrical(points)
    sz = np.column_stack((r * theta, z))
    changes = []
    for side in (sz[:SIDE_POINTS], np.vstack((sz[0], sz[:SIDE_POINTS-2:-1]))):
        edges = np.diff(side, axis=0)
        length = np.linalg.norm(edges, axis=1)
        heading = np.unwrap(np.arctan2(edges[:, 1], edges[:, 0]))
        curvature = np.diff(heading) * 2 / (length[1:] + length[:-1])
        x = 0.5 * (1 - np.cos(np.linspace(0, np.pi, SIDE_POINTS)))[1:-1]
        changes.extend(np.diff(curvature[(x >= 0.1) & (x <= 0.9)]))
    return float(np.sqrt(np.mean(np.square(changes))))


def distances(blade, points):
    """Point-to-triangle distances to all nine independent OCC blade copies."""
    from build_cad import blade_solid
    from vtkmodules.util.numpy_support import numpy_to_vtk, numpy_to_vtkIdTypeArray, vtk_to_numpy
    from vtkmodules.vtkCommonCore import vtkDoubleArray, vtkPoints
    from vtkmodules.vtkCommonDataModel import vtkCellArray, vtkPolyData
    from vtkmodules.vtkFiltersCore import vtkImplicitPolyDataDistance

    solid = blade_solid(blade)
    if len(solid.solids()) != 1 or not solid.is_valid:
        raise ValueError("invalid single-blade loft")
    vertices, faces = solid.tessellate(0.015, 0.1)
    xyz = np.array([tuple(v) for v in vertices])
    copies = []
    for i, offset in enumerate(blade["blade_angular_offsets_deg"]):
        angle = i * PITCH + np.deg2rad(offset)
        c, s = np.cos(angle), np.sin(angle)
        copies.append(xyz @ np.array([[c, s, 0], [-s, c, 0], [0, 0, 1]]))
    triangles = np.vstack([np.asarray(faces) + i * len(xyz) for i in range(len(copies))])
    pts, cells = vtkPoints(), vtkCellArray()
    pts.SetData(numpy_to_vtk(np.vstack(copies), deep=True))
    cells.SetData(3, numpy_to_vtkIdTypeArray(triangles.ravel(), deep=True))
    mesh = vtkPolyData()
    mesh.SetPoints(pts)
    mesh.SetPolys(cells)
    probe = vtkImplicitPolyDataDistance()
    probe.SetInput(mesh)
    output = vtkDoubleArray()
    output.SetNumberOfTuples(len(points))
    probe.EvaluateFunction(numpy_to_vtk(points, deep=True), output)
    d = np.abs(vtk_to_numpy(output))
    if not np.all(np.isfinite(d)) or mesh.GetNumberOfCells() != len(triangles):
        raise ValueError("invalid VTK distance query")
    return d, len(triangles)


def metrics(d, area):
    order = np.argsort(d)
    cumulative = np.cumsum(area[order])
    if not len(cumulative) or cumulative[-1] <= 0:
        raise ValueError("empty scan band")
    p50, p95 = d[order[np.searchsorted(cumulative, cumulative[-1] * np.array([0.5, 0.95]))]]
    return {"facets": len(area), "area_mm2": float(area.sum()),
            "p50_mm": float(p50), "p95_mm": float(p95),
            "rms_all_mm": float(np.sqrt(np.average(d**2, weights=area))),
            "within_0.5mm": float(np.average(d <= 0.5, weights=area)),
            "within_1mm": float(np.average(d <= 1.0, weights=area)),
            "above_3mm": float(np.average(d > 3.0, weights=area))}


def compare(blade, c, r, a):
    d, count = distances(blade, c)
    bands = []
    for source in blade["sections"]:
        radius = source["r_mm"]
        m = abs(r - radius) < 0.35
        bands.append({"r_mm": radius, "ripple_per_mm": ripple(blade, radius),
                      **metrics(d[m], a[m])})
    m = (r >= 93) & (r < 134)
    return {"blades": metrics(d[m], a[m]), "tips": metrics(d[r >= 134], a[r >= 134]),
            "stations": bands, "mean_ripple_per_mm": float(np.mean([b["ripple_per_mm"] for b in bands])),
            "triangles": count, "valid_single_blade": True}


def corner_distance(r, y, hub, slope, intercept, radius):
    """Distance to two tangent rays and the arc joining them in a local section."""
    norm = np.hypot(1, slope)
    cx = hub + radius
    cy = slope * cx + intercept + radius * norm
    dx, dy = r - cx, y - cy
    drum = np.where(dy >= 0, abs(r - hub), np.inf)
    flank = np.where(dx + slope * dy >= 0, abs(y - slope * r - intercept) / norm, np.inf)
    return np.where((dy < 0) & (dx + slope * dy < 0),
                    abs(np.hypot(dx, dy) - radius), np.minimum(drum, flank))


def fit_corner(r, y, train):
    from scipy.optimize import minimize_scalar

    drum = train & (y > 8) & (y < 12) & (r < 90.5)
    flank = train & (r > 96) & (r < 100) & (abs(y) < 3)
    corner = (y > -2) & (y < 7) & (r < 95.5)
    fit, test = corner & train, corner & ~train
    result = dict(zip(("drum", "flank", "fit", "test"),
                      [int(m.sum()) for m in (drum, flank, fit, test)]))
    if min(result.values()) < 12 or np.ptp(r[flank]) < 2:
        return dict(result, trial_radius_mm=None, reason="insufficient flank or arc coverage")
    hub = float(np.median(r[drum]))
    slope, intercept = np.polyfit(r[flank], y[flank], 1)

    def error(radius, mask):
        d = corner_distance(r[mask], y[mask], hub, slope, intercept, radius)
        return float(np.sqrt(np.mean(d ** 2)))

    optimum = minimize_scalar(error, args=(fit,), bounds=(0, 8), method="bounded")
    if not optimum.success or not 0.01 < optimum.x < 7.99:
        return dict(result, trial_radius_mm=None, reason="unresolved optimum")
    return dict(result, trial_radius_mm=float(optimum.x), hub_r_mm=hub,
                flank_slope=float(slope), flank_intercept_mm=float(intercept),
                sharp_test_rms_mm=error(0, test), arc_test_rms_mm=error(optimum.x, test))


def root_probe(blade, vertices):
    """Examine a narrow mid-chord window on each blade independently."""
    from build_cad import smoothed_section

    r, theta, z = cylindrical(vertices)
    phase, index = specimen_phase(theta, blade)
    section = smoothed_section(blade, 93)
    chord = section["te"] - section["le"]
    delta = np.c_[r * phase, z] - section["le"]
    x = delta @ chord / (chord @ chord)
    height = delta @ np.array([-chord[1], chord[0]]) / np.linalg.norm(chord)
    train = np.arange(len(r)) % 2 == 0
    window = (abs(x - 0.5) < 0.025) & (r > 87.5) & (r < 100)
    results = {}
    for side, sign in zip(SIDES, (1, -1)):
        y = sign * (height - np.interp(x, blade["chord_stations_x"], section[side]))
        rows = []
        for k in range(BLADE_COUNT):
            mask = window & (index == k)
            rows.append(dict(blade=k, **fit_corner(r[mask], y[mask], train[mask])))
        results[side] = rows
    return {"method": "projected mid-chord 0.475–0.525 at r93, even OBJ indices fit, odd check (zero-based)",
            "radius_mm": None, "determined": False, "sections": results,
            "limit": "Only local 2D tangent-circle trials. No full chord, normal or 3D tangency validation."}


def figure(blades, report, points, out):
    from build_cad import section_points_3d, smoothed_section
    from matplotlib.figure import Figure

    fig = Figure(figsize=(12, 8), layout="constrained")
    axes = fig.subplots(3, 2, height_ratios=(1.1, 0.8, 1.6))
    fig.suptitle("935  /  Blade sections and root evidence    •    Private trial    •    Owner-declared mm",
                 fontsize=15, fontweight="bold")
    r, theta, z = cylindrical(points)
    phase, _ = specimen_phase(theta, blades[0])
    colors = ("#224968", "#d35719")
    for col, radius in enumerate((113, blades[0]["sections"][-1]["r_mm"])):
        axis, delta = axes[:2, col]
        sec = smoothed_section(blades[0], radius)
        along = sec["te"] - sec["le"]
        along /= np.linalg.norm(along)
        transform = np.array([along, [-along[1], along[0]]]).T
        near = abs(r - radius) < 0.35
        xy = (np.c_[phase[near] * radius, z[near]] - sec["le"]) @ transform
        axis.scatter(*xy.T, s=1, c="#a9b8bf", alpha=0.5)
        for blade, label, color in zip(blades, ("Master", "Trial"), colors):
            _, angle, height = cylindrical(np.array(section_points_3d(blade, radius)))
            xy = (np.c_[angle * radius, height] - sec["le"]) @ transform
            axis.plot(*np.vstack((xy, xy[0])).T, color=color, lw=1.3, label=label)
        axis.set(title=f"r = {radius:g} mm    •    scan centroids in grey",
                 ylabel="Offset (mm)", xlabel="Along chord (mm)")
        axis.set_aspect("equal", adjustable="datalim")
        trial = smoothed_section(blades[1], radius)
        for side, color in zip(SIDES, colors):
            delta.plot(np.array(blades[0]["chord_stations_x"]) * 100,
                       trial[side] - sec[side], ".-", color=color, label=side)
        delta.set(xlabel="Chord (%)", ylabel="Trial − master (mm)")
    axes[0, 0].legend(loc="upper right", ncol=2, fontsize=8)
    axes[1, 0].legend(ncol=2, fontsize=8)
    ripple_ax, root_ax = axes[2]
    for color, key in zip(colors, ("master", "trial")):
        rows = report[key]["stations"]
        ripple_ax.plot([s["r_mm"] for s in rows], [s["ripple_per_mm"] for s in rows],
                       ".-", color=color, label=key.title())
    ripple_ax.set(title="Chordwise ripple over the central 80%", xlabel="Radius (mm)",
                  ylabel="RMS curvature change (1/mm)")
    for side, color in zip(SIDES, colors):
        rows = report["root"]["sections"][side]
        root_ax.scatter([s["blade"] for s in rows], [s["trial_radius_mm"] for s in rows],
                        color=color, label=side)
    root_ax.set(title="Mid-chord tangent arcs  /  2D hypotheses only", xlabel="Blade index",
                ylabel="Projected trial radius (mm)", xticks=range(9))
    for axis in axes.flat:
        axis.grid(alpha=0.2)
        axis.spines[["right", "top"]].set_visible(False)
    for axis in axes[2]:
        axis.legend(fontsize=9)
    fig.savefig(out, dpi=160)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("obj", type=Path)
    parser.add_argument("private_dir", type=Path)
    args = parser.parse_args()
    master = json.loads((PARAMS / "blade.json").read_text())
    frame = json.loads((PARAMS / "frame.json").read_text())
    if any(x["scan_sha256"] != ROTOR_SCAN_SHA256 for x in (frame, master)):
        raise ValueError("inconsistent scan provenance")
    out = args.private_dir.resolve()
    if out.is_relative_to(PARAMS.parents[2]):
        raise ValueError("keep private outputs outside the repository")
    vertices, faces = load_obj(args.obj, ROTOR_SCAN_SHA256)
    vertices = to_fan(vertices, frame)
    c, a, _ = tri_centroids_areas(vertices, faces)
    r = cylindrical(c)[0]
    use = r >= 92.65
    if not np.isfinite(vertices).all() or any(
            not np.any((abs(r - s["r_mm"]) < 0.35) & (a > 0)) for s in master["sections"]):
        raise ValueError("insufficient scan coverage")
    trial = fair(master)
    paths = [PARAMS / "blade.json", PARAMS / "frame.json", Path(__file__)]
    paths.extend(Path(__file__).with_name(name) for name in ("fan_common.py", "build_cad.py"))
    report = {
        "schema": "935-horizontal-fan-cad-twin/blade-trial/1",
        "scan_sha256": ROTOR_SCAN_SHA256,
        "inputs_sha256": {p.name: sha256(p) for p in paths},
        "tools": {"python": platform.python_version(),
                  **{name: version(name) for name in ("build123d", "numpy", "scipy", "vtk", "matplotlib")}},
        "audit": {"verdict": "surface comparison only, no calibrated scale or back-pass correction",
                  "vertices": len(vertices), "facets": len(faces),
                  "zero_area_facets": int((a == 0).sum()), "scale_basis": frame["scale_basis"]},
        "method": "VTK unsigned distance to nine unfused specimen blades, OCC tessellate(0.015, 0.1). "
                  "Area-weighted facet centroids. Stations +/-0.35 mm. No outlier removal. In-sample.",
        "hypotheses": ["H-SCALE", "H-BACK-REGISTRATION", "H-FLOW-DIRECTION"],
        "root": root_probe(master, vertices),
        "master": compare(master, c[use], r[use], a[use]),
        "trial": compare(trial, c[use], r[use], a[use]),
        "master_replacement": False, "manufacturing_authorized": False,
    }
    out.mkdir(parents=True, exist_ok=False)
    figure((master, trial), report, c[use], out / "sections.png")
    (out / "blade.json").write_text(json.dumps(trial, indent=1, allow_nan=False) + "\n")
    report["private_sha256"] = {name: sha256(out / name) for name in ("blade.json", "sections.png")}
    (out / "score.json").write_text(json.dumps(report, indent=1, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
