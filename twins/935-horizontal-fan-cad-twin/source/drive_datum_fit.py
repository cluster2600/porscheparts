"""Private drive-output inspection, independent of the rotor.

See DRIVE_FIT.md for selection windows, diagnostics and limits. No mating
transform is estimated. All lengths depend on the owner's H-SCALE assumption.
"""
from __future__ import annotations

import argparse
from importlib.metadata import version
import json
from pathlib import Path
import platform

import numpy as np
from scipy.optimize import least_squares

from fan_common import DRIVE_SCAN_SHA256, load_obj, sha256


# Selection windows identified on zero-based even vertices only. They are
# interior samples of surfaces, never the locations of edges or design sizes.
PLANES = {
    "shoulder": ((13, 15), (-1, 1)),
    "ring": ((26.8, 29), (-5, -3)),
    "flange_inner": ((50, 54), (-35, -33)),
    "flange_outer": ((61, 63), (-35, -33)),
    "end": ((5.5, 7.5), (36, 38)),
}
BANDS = {"lobed": ((8, 15), (1, 19)), "tip": ((8, 13), (26, 35))}
POST_Z = (-30, -17)


def rotation(axis):
    """Rows are local unit axes in source coordinates. +X projects source +Y."""
    z = axis / np.linalg.norm(axis)
    y = np.cross(z, [0, 1, 0])
    y /= np.linalg.norm(y)
    return np.array([np.cross(y, z), y, z])


def window(points, radial, axial):
    x, y, z = points.T
    r = np.hypot(x, y)
    return points[(r > radial[0]) & (r < radial[1]) & (z > axial[0]) & (z < axial[1])]


def solve(residual, initial):
    result = least_squares(residual, initial, loss="soft_l1", f_scale=0.1)
    if not result.success or not np.isfinite(result.x).all():
        raise ValueError("Unresolved drive feature")
    return result.x


def shaft_parameters(points, lobed, centre=False):
    """Fit a mean radius, axial slope and circumferential or helical wave."""
    x, y, z = points.T
    theta = np.arctan2(y, x)
    r = np.hypot(x, y)
    if lobed:
        grid = np.arange(2, 61)
        phase = grid[:, None] * theta
    else:
        grid = np.arange(50, 301) / 100
        phase = 2 * np.pi * z / grid[:, None] - theta
    amplitudes = abs(np.exp(1j * phase) @ (r - r.mean())) / len(r)
    period = float(grid[np.argmax(amplitudes)])

    def residual(p):
        dx, dy = p[-2:] if centre else (0, 0)
        a = np.arctan2(y - dy, x - dx)
        u = period * a if lobed else 2 * np.pi * z / p[4] - a
        profile = p[0] + p[1] * (z - z.mean()) + p[2] * np.cos(u) + p[3] * np.sin(u)
        if lobed:
            profile += p[4] * np.cos(2 * u) + p[5] * np.sin(2 * u)
        return np.hypot(x - dx, y - dy) - profile

    initial = [np.median(r), 0, 0, 0] + ([0, 0] if lobed else [period])
    fit = solve(residual, initial + ([0, 0] if centre else []))
    return fit, period


def fit_frame(train):
    # A rough pose for finding the output end on this particular pinned OBJ.
    origin = np.array([103.5, -33.8, 138.7])
    axes = rotation(np.array([0.915, 0.391, -0.1]))
    seed = (train - origin) @ axes.T
    x, y, z = window(seed, *PLANES["flange_inner"]).T
    a, b, _ = solve(lambda p: p[0] * x + p[1] * y + p[2] - z, [0, 0, -34])
    if np.hypot(a, b) > np.tan(np.deg2rad(3)):
        raise ValueError("Flange normal diverged from the inspected region")
    axes = rotation(axes.T @ [-a, -b, 1])
    rough = (train - origin) @ axes.T
    centres = []
    for name, bounds in BANDS.items():
        samples = window(rough, *bounds)
        fit, _ = shaft_parameters(samples, name == "lobed", centre=True)
        centres.append([*fit[-2:], samples[:, 2].mean()])
    dx, dy = centres[0][:2]
    if np.hypot(dx, dy) > 0.5:
        raise ValueError("Shaft centre diverged from the inspected region")
    z0 = np.median(window(rough - [dx, dy, 0], *PLANES["shoulder"])[:, 2])
    origin += axes.T @ [dx, dy, z0]
    transform = np.eye(4)
    transform[:3] = np.column_stack((axes, -axes @ origin))
    delta = np.subtract(*centres)
    return {
        "origin_source": origin.tolist(), "axis_source": axes[2].tolist(),
        "source_to_local": transform.tolist(),
        "basis": "Flange inner annulus normal toward tip, lobed centre, shoulder median, +X projects source +Y",
        "tip_minus_lobed_xy_mm": (-delta[:2]).tolist(),
        "two_centre_vs_flange_deg": np.degrees(np.arctan2(np.linalg.norm(delta[:2]), abs(delta[2]))),
    }


def check(xy, residual):
    if len(residual) < 30 or not np.isfinite(residual).all():
        raise ValueError("Insufficient finite validation support")
    angle = np.sort(np.degrees(np.arctan2(xy[:, 1], xy[:, 0])))
    gap = np.diff(np.r_[angle, angle[0] + 360]).max()
    share = float((abs(residual) <= 0.2).mean())
    return {
        "vertices": len(residual), "largest_gap_deg": gap,
        "rms_mm": np.sqrt(np.mean(residual ** 2)),
        "abs_p95_mm": np.percentile(abs(residual), 95),
        "within_0p2_mm": share, "screen_pass": bool(share >= 0.9 and gap <= 90),
    }


def inspect_band(train, test, name):
    lobed = name == "lobed"
    bounds = BANDS[name]
    sample, held = [window(v, *bounds) for v in (train, test)]
    fit, peak = shaft_parameters(sample, lobed)
    z0 = sample[:, 2].mean()
    x, y, z = held.T
    r = np.hypot(x, y)
    # Independent complex powers on withheld vertices, no call to the fitter.
    direction = (x + 1j * y) / r
    u = direction ** int(peak) if lobed else np.exp(2j * np.pi * z / fit[4]) / direction
    profile = fit[0] + fit[1] * (z - z0) + ((fit[2] - 1j * fit[3]) * u).real
    if lobed:
        profile += ((fit[4] - 1j * fit[5]) * u ** 2).real
    return {
        "r_window_mm": bounds[0], "z_window_mm": bounds[1],
        "r_q05_q95_mm": np.percentile(r, [5, 95]).tolist(),
        "fit_vertices": len(sample), "mean_diameter_mm": 2 * fit[0], "z_ref_mm": z0,
        "dr_dz": fit[1], "cos_sin_mm": fit[2:6 if lobed else 4].tolist(),
        "angular_order": int(peak) if lobed else None,
        "helical_pitch_signal_mm": None if lobed else fit[4],
        "held_out_radial": check(held, r - profile),
        "held_out_mean_cylinder": check(held, r - fit[0]),
    }


def posts(train, test):
    fit_points, held = [window(v, (53, 63), POST_Z) for v in (train, test)]
    tips = window(test, (53, 63), (-18, -10))
    result = []
    for angle in np.arange(8) * np.pi / 4:
        def sector(points):
            return points[np.cos(np.arctan2(points[:, 1], points[:, 0]) - angle) > 0.98]

        sample = sector(fit_points)
        x, y, _ = sample.T
        cx, cy, radius = solve(
            lambda p: np.hypot(x - p[0], y - p[1]) - p[2], [x.mean(), y.mean(), 3]
        )
        xy = sector(held)[:, :2] - [cx, cy]
        result.append({
            "xy_mm": [cx, cy], "angle_deg": np.degrees(np.arctan2(cy, cx)) % 360,
            "radius_from_axis_mm": np.hypot(cx, cy), "diameter_mm": 2 * radius,
            "z_window_mm": POST_Z, "z_top_q99_mm": np.percentile(sector(tips)[:, 2], 99),
            "fit_vertices": len(sample),
            "held_out_radial": check(xy, np.linalg.norm(xy, axis=1) - radius),
        })
    return result


def measure(vertices):
    report = fit_frame(vertices[::2])
    matrix = np.asarray(report["source_to_local"])
    local = vertices @ matrix[:3, :3].T + matrix[:3, 3]
    train, test = local[::2], local[1::2]
    features = {}
    for name, bounds in PLANES.items():
        sample, held = [window(v, *bounds) for v in (train, test)]
        z = np.median(sample[:, 2])
        features[name] = {
            "r_window_mm": bounds[0], "z_window_mm": bounds[1], "z_mm": z,
            "fit_vertices": len(sample), "held_out_axial": check(held, held[:, 2] - z),
        }
    for name in BANDS:
        features[name] = inspect_band(train, test, name)
    features["posts"] = posts(train, test)
    report["features"] = features
    return report, local



def export_planes(path, features, test):
    """Export and independently re-read the five open faces using the CI OCCT runtime."""
    from OCP.BRep import BRep_Builder
    from OCP.BRepAdaptor import BRepAdaptor_Surface
    from OCP.BRepBuilderAPI import (BRepBuilderAPI_MakeEdge, BRepBuilderAPI_MakeFace,
                                    BRepBuilderAPI_MakeVertex, BRepBuilderAPI_MakeWire)
    from OCP.BRepCheck import BRepCheck_Analyzer
    from OCP.BRepExtrema import BRepExtrema_DistShapeShape
    from OCP.BRepGProp import BRepGProp
    from OCP.GeomAbs import GeomAbs_Plane
    from OCP.GProp import GProp_GProps
    from OCP.IFSelect import IFSelect_RetDone
    from OCP.STEPControl import STEPControl_AsIs, STEPControl_Reader, STEPControl_Writer
    from OCP.TopAbs import TopAbs_FACE, TopAbs_SOLID, TopAbs_WIRE
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopoDS import TopoDS, TopoDS_Compound
    from OCP.gp import gp_Ax2, gp_Circ, gp_Dir, gp_Pnt

    def children(item, kind):
        explorer = TopExp_Explorer(item, kind)
        while explorer.More():
            yield explorer.Current()
            explorer.Next()

    builder = BRep_Builder()
    rings = TopoDS_Compound()
    builder.MakeCompound(rings)
    for name, (radial, _) in PLANES.items():
        feature = features[name]
        if not feature["held_out_axial"]["screen_pass"]:
            raise ValueError(f"Plane {name} failed the axial screen")
        axis = gp_Ax2(gp_Pnt(0, 0, feature["z_mm"]), gp_Dir(0, 0, 1))
        inner, outer = [BRepBuilderAPI_MakeWire(
            BRepBuilderAPI_MakeEdge(gp_Circ(axis, radius)).Edge()).Wire() for radius in radial]
        ring = BRepBuilderAPI_MakeFace(outer, True)
        inner.Reverse()
        ring.Add(inner)
        builder.Add(rings, ring.Face())

    writer = STEPControl_Writer()
    if (writer.Transfer(rings, STEPControl_AsIs) != IFSelect_RetDone
            or writer.Write(str(path)) != IFSelect_RetDone):
        raise ValueError("STEP export failed")
    reader = STEPControl_Reader()
    if reader.ReadFile(str(path)) != IFSelect_RetDone or not reader.TransferRoots():
        raise ValueError("STEP import failed")
    shape = reader.OneShape()
    faces = []
    for raw in children(shape, TopAbs_FACE):
        face = TopoDS.Face_s(raw)
        props = GProp_GProps()
        BRepGProp.SurfaceProperties_s(face, props)
        faces.append((props.CentreOfMass().Z(), props.Mass(), face))
    if (not BRepCheck_Analyzer(shape).IsValid() or TopExp_Explorer(shape, TopAbs_SOLID).More()
            or len(faces) != len(PLANES)):
        raise ValueError("Expected only valid open plane patches")
    errors = {}
    for name in PLANES:
        radial, axial = PLANES[name]
        target_area = np.pi * (radial[1] ** 2 - radial[0] ** 2)
        z, area, face = min(faces, key=lambda x: abs(x[1]-target_area))
        if (BRepAdaptor_Surface(face).GetType() != GeomAbs_Plane
                or len(list(children(face, TopAbs_WIRE))) != 2
                or abs(z-features[name]["z_mm"]) > 1e-6
                or not np.isclose(area, target_area, atol=1e-6, rtol=0)):
            raise ValueError(f"Unexpected STEP face for {name}")
        faces.remove((z, area, face))
        points = window(test, radial, axial)
        distances = []
        for point in points:
            query = BRepExtrema_DistShapeShape(BRepBuilderAPI_MakeVertex(gp_Pnt(*point)).Vertex(), face)
            if not query.IsDone():
                raise ValueError("OCCT distance query failed")
            distances.append(query.Value())
        axial_error = abs(points[:, 2] - features[name]["z_mm"])
        if not np.allclose(distances, axial_error, atol=1e-6, rtol=0):
            raise ValueError(f"STEP deviation mismatch for {name}")
        errors[name] = float(np.max(abs(distances - axial_error)))
    return {
        "file": path.name, "sha256": sha256(path), "open_planes": len(errors), "solids": 0,
        "max_occt_minus_axial_distance_abs_mm": errors,
        "limits": "Trim radii delimit sampling windows. No shaft, thread, posts or solid exported.",
    }


def plot(path, features, local):
    from matplotlib import pyplot as plt

    fig, axes = plt.subplots(2, 2, figsize=(14, 10), layout="constrained")
    fig.suptitle("935 drive  /  candidate output in independent scan frame"
                 "     •     owner scale, uncalibrated     •     private", fontsize=16)
    blue, red = "#195268", "#cc4a23"
    zone = window(local, (0, 66), (-36, 39))
    x, y, z = zone.T
    a, b = axes[0]
    a.scatter(x, y, c=z, cmap="viridis", s=0.3, alpha=0.55, linewidths=0)
    for i, post in enumerate(features["posts"], 1):
        centre = np.array(post["xy_mm"])
        a.add_patch(plt.Circle(centre, post["diameter_mm"] / 2, fill=False, color=red))
        a.text(*(centre * 1.15), str(i), ha="center", va="center", color=red)
    a.set(title="Flange and post centres  /  viewed from tip", xlabel="X (mm)", ylabel="Y (mm)",
          xlim=(-72, 72), ylim=(-72, 72), aspect="equal")
    b.scatter(np.hypot(x, y), z, c=blue, s=0.25, alpha=0.30, linewidths=0)
    for name, (radial, _) in PLANES.items():
        b.plot(radial, [features[name]["z_mm"]] * 2, lw=3, color=red)
    b.set(title="All azimuths  /  five planar STEP patches in orange",
          xlabel="Radius (mm)", ylabel="Z toward tip (mm)", aspect="equal")
    for ax, name in zip(axes[1], BANDS):
        band = features[name]
        x, y, z = window(local[1::2], *BANDS[name]).T
        radius = np.hypot(x, y)
        theta = np.arctan2(y, x)
        if name == "lobed":
            phase = theta * band["angular_order"]
            label = f"Lobed region  /  {band['angular_order']} cycles per turn"
        else:
            pitch = band["helical_pitch_signal_mm"]
            phase = 2 * np.pi * z / pitch - theta
            label = f"Tip  /  {pitch:.3f} mm helical signal"
        x_phase = np.degrees(phase) % 360
        ax.scatter(x_phase, radius, s=1.3, alpha=0.25, color=blue, linewidths=0)
        u = np.linspace(0, 2 * np.pi, 360)
        model = np.full_like(u, band["mean_diameter_mm"] / 2)
        for k, (c, s) in enumerate(np.reshape(band["cos_sin_mm"], (-1, 2)), 1):
            model += c * np.cos(k * u) + s * np.sin(k * u)
        ax.plot(np.degrees(u), model, color=red, lw=2)
        share = band["held_out_radial"]["within_0p2_mm"]
        ax.set(title=f"{label}  /  {share:.1%} within 0.2 mm", ylabel="Held-out radius (mm)",
               xlabel="Folded phase (degrees)   •   fit at reference Z in orange", xlim=(0, 360))
    for ax in axes.flat:
        ax.set_axisbelow(True)
        ax.grid(alpha=0.2)
    fig.savefig(path, dpi=120)
    plt.close(fig)


def main():
    import OCP

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("obj", type=Path)
    parser.add_argument("private_dir", type=Path)
    args = parser.parse_args()
    out = args.private_dir.resolve()
    if out.is_relative_to(Path(__file__).resolve().parents[3]):
        parser.error("Keep private drive products outside the repository")
    out.mkdir(mode=0o700, parents=True, exist_ok=True)
    paths = [out / f"drive-{file}" for file in ("datum.json", "datum.step", "sections.png")]
    if any(p.exists() or p.is_symlink() for p in paths):
        parser.error("Choose unused private output paths")
    record, step, picture = paths
    vertices, triangles = load_obj(args.obj, DRIVE_SCAN_SHA256)
    if (len(vertices), len(triangles)) != (1256836, 2484656) or not np.isfinite(vertices).all():
        raise ValueError("Unexpected drive input")
    report, local = measure(vertices)
    features = report["features"]
    report.update({
        "schema": "935-horizontal-fan-cad-twin/drive-datum/1",
        "status": "private_scan_diagnostic_only", "source_sha256": DRIVE_SCAN_SHA256,
        "audit": "docs/research/935-horizontal-cooling/scan-summary.json",
        "audit_verdict": "Open surface, 29476 boundary edges. Local inspection only.",
        "vertices": len(vertices), "triangles": len(triangles), "program_sha256": sha256(Path(__file__)),
        "scale_basis": "H-SCALE", "mm_per_source_unit": 1, "scale_verified": False,
        "rotor_to_drive": None, "functional_interfaces_verified": False,
        "solver_ready": False, "manufacturing_authorized": False,
        "split": "Zero-based even OBJ vertices for selection and fit, odd for diagnostics",
        "screen": "At least 90% within 0.2 mm and largest angular gap <= 90 degrees",
        "runtime": {"python": platform.python_version(), "OCP": OCP.__version__, **{
            name: version(name) for name in ("numpy", "scipy", "matplotlib")
        }},
        "step": export_planes(step, features, local[1::2]),
    })
    plot(picture, features, local)
    report["figure_sha256"] = sha256(picture)
    record.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")
    print(record)


if __name__ == "__main__":
    main()
