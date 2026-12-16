"""Test a five-DOF rear registration on the private 935 fan. Never alter the OBJ."""

from __future__ import annotations

import argparse
import json
import platform
from pathlib import Path

import numpy as np
import scipy
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation

from fan_common import PARAMS, ROTOR_SCAN_SHA256, cylindrical, load_frame, load_obj, sha256, to_fan

# Fixed masks in the existing fan frame. Each sector contains one putative pair.
# Front and rear windows are (min radius, max radius, min Z, max Z) in declared mm.
WINDOWS = {
    "annulus": ((45, 55, -1, 1), (45, 55, -21.5, -18.5)),
    "drum": ((88, 90.5, 12, 22), (87.5, 90, -33, -25)),
    "fastener": ((46, 58, 1.3, 9), (46, 58, -26.5, -22.2)),
    "bore": ((9, 13, -9, -3), (9, 13, -20, -15)),
}
TRAIN = (0, 2, 4, 6)
CHECK = (1, 3, 5, 7)


def split(points):
    r, angle, z = cylindrical(points)
    degrees = (np.degrees(angle) + 15) % 360
    sector = (degrees // 45).astype(int)
    gap = abs(degrees % 45 - 22.5)
    groups = {}
    for name, windows in WINDOWS.items():
        for side, (a, b, lo, hi) in enumerate(windows):
            mask = (r > a) & (r < b) & (z > lo) & (z < hi)
            if name == "annulus":
                mask &= gap > 11
            if name == "fastener":
                mask &= gap < 11
            for i in range(8):
                q = points[mask & (sector == i)]
                if len(q) < 10:
                    raise ValueError(f"Insufficient support for {name}, side {side}, sector {i}")
                groups[name, side, i] = q
    return groups


def robust(residual, seed):
    fit = least_squares(residual, seed, loss="soft_l1", f_scale=0.1)
    if not fit.success or np.linalg.matrix_rank(fit.jac) < len(seed):
        raise ValueError("Underdetermined datum fit")
    return fit.x


def datum(groups, side, sectors):
    # Short bands cannot determine tilt. Fit the face normal first and allow
    # each drum band its own radius and draft in the resulting local basis.
    face = np.vstack([groups["annulus", side, i] for i in sectors])
    design = np.column_stack((face[:, :2], np.ones(len(face))))
    a, b, c = robust(lambda p: design @ p - face[:, 2], [0, 0, np.median(face[:, 2])])
    normal = np.array([-a, -b, 1.0])
    normal /= np.linalg.norm(normal)
    level = Rotation.align_vectors([0, 0, 1], normal)[0].as_matrix()
    drum = np.vstack([groups["drum", side, i] for i in sectors])
    x, y, z = ((drum - [0, 0, c]) @ level.T).T
    z0 = np.median(z)
    cx, cy, radius, draft = robust(
        lambda p: np.hypot(x - p[0], y - p[1]) - p[2] - p[3] * (z - z0),
        [0, 0, 89, 0],
    )
    origin = level.T @ [cx, cy, 0] + [0, 0, c]
    return origin, level, (radius, draft, z0)


def fit(groups, sectors=TRAIN, *, clock=True, level=True, centre=True):
    front, f, _ = datum(groups, 0, sectors)
    rear, r, profile = datum(groups, 1, sectors)
    # Circular phase of the paired offsets, assuming head and tail are coaxial.
    phase = []
    for i in sectors:
        head = f @ (groups["fastener", 0, i].mean(0) - front)
        tail = r @ (groups["fastener", 1, i].mean(0) - rear)
        phase.append(np.angle(complex(*head[:2]) / complex(*tail[:2])))
    yaw = np.median(phase)
    tilt = np.degrees(np.arccos(np.clip(f[2] @ r[2], -1, 1)))
    if tilt > 3 or max(abs(np.asarray(phase))) >= np.pi / 8:
        raise ValueError("Tilt or pairing ambiguous")
    if not clock:
        yaw = 0.0
    if not level:
        tilt = 0.0
        r = f
    rotation = f.T @ Rotation.from_euler("z", yaw).as_matrix() @ r
    # Axial travel is unobservable. Preserve rear centre depth along the front normal.
    depth = (rear - front) @ f[2]
    target = front + depth * f[2]
    matrix = np.eye(4)
    matrix[:3, :3] = rotation
    pivot = target if centre else rear
    matrix[:3, 3] = pivot - rotation @ rear
    return matrix, target, f, profile, {
        "tilt_deg": tilt, "yaw_deg": np.degrees(yaw), "phase_samples_deg": np.degrees(phase).tolist(),
        "front_centre_mm": front.tolist(), "rear_centre_mm": rear.tolist(),
        "target_mm": pivot.tolist(), "centre_displacement_mm": (pivot - rear).tolist(),
        "rear_radius_draft_depth": list(profile),
    }


def moved(points, matrix):
    return np.asarray(points) @ matrix[:3, :3].T + matrix[:3, 3]


def check(groups, model, train=TRAIN, holdout=CHECK):
    """Raw held-out rear vertices. Dot products and distances, no fitting on the check set."""
    matrix, target, basis, (radius, draft, z0), _ = model
    # Separate bore control. No bore points contributed to the transform.
    bore = np.vstack([groups["bore", 0, i] for i in train])
    x, y, _ = ((bore - target) @ basis.T).T
    u, v, w = np.linalg.lstsq(np.column_stack((2*x, 2*y, np.ones_like(x))), x*x + y*y, rcond=None)[0]
    bore_radius = np.sqrt(w + u*u + v*v)
    results = {}
    for name in WINDOWS:
        before, after, rows = [], [], []
        for i in holdout:
            q = groups[name, 1, i]
            pair = []
            for cloud in (q, moved(q, matrix)):
                x, y, z = ((cloud - target) @ basis.T).T
                if name == "annulus":
                    err = z
                elif name == "drum":
                    err = np.sqrt(x*x + y*y) - radius - draft * (z - z0)
                elif name == "bore":
                    err = np.sqrt((x - u)**2 + (y - v)**2) - bore_radius
                else:
                    head = groups[name, 0, i].mean(0)
                    err = np.array([np.linalg.norm((basis @ (head - cloud.mean(0)))[:2])])
                pair.append(err)
            before.extend(pair[0])
            after.extend(pair[1])
            rows.append([i, len(q), *[float(np.median(e)) for e in pair]])
        rms = [np.sqrt(np.mean(np.square(e))) for e in (before, after)]
        results[name] = {
            "rms_mm": rms,
            "p95_abs_mm": [np.percentile(np.abs(e), 95) for e in (before, after)],
            "sectors_id_n_median_before_after_mm": rows,
            "improves": bool(rms[0] - rms[1] > 1e-9),
        }
    return results


def pad_motion(dogs, matrix, alternatives=()):
    reports = []
    for dog in dogs:
        xy = np.asarray(dog["outline_xy_mm"])
        if np.array_equal(xy[0], xy[-1]):
            xy = xy[:-1]
        p = np.column_stack((xy, np.full(len(xy), dog["face_z_mm"])))
        q = moved(p, matrix)
        delta = q - p
        reports.append({
            "outline_mean_before_mm": p.mean(0).tolist(),
            "outline_mean_after_mm": q.mean(0).tolist(),
            "mean_shift_mm": delta.mean(0).tolist(),
            "mean_point_displacement_mm": np.linalg.norm(delta.mean(0)),
            "vertex_displacement_range_mm": np.percentile(np.linalg.norm(delta, axis=1), [0, 100]).tolist(),
            "max_vertex_change_across_omissions_mm": max(
                np.linalg.norm(moved(p, m) - q, axis=1).max() for m in alternatives
            ) if alternatives else None,
        })
    return reports



def ablations(groups, dogs):
    """Exploratory only. The same sectors have already been examined."""
    results = {}
    for name, options in {
        "tilt_only": {"clock": False, "centre": False},
        "clock_only": {"level": False, "centre": False},
        "centre_only": {"clock": False, "level": False},
        "tilt_clock": {"centre": False},
        "tilt_centre": {"clock": False},
        "clock_centre": {"level": False},
        "all": {},
    }.items():
        model = fit(groups, **options)
        reverse = fit(groups, CHECK, **options)
        folds = {}
        for label, scores in (
            ("original", check(groups, model)),
            ("swapped", check(groups, reverse, CHECK, TRAIN)),
        ):
            folds[label] = {
                "rms_mm": {k: v["rms_mm"] for k, v in scores.items()},
                "failed_checks": [k for k, v in scores.items() if not v["improves"]],
            }
        results[name] = {
            "matrix": model[0].tolist(), "inverse": np.linalg.inv(model[0]).tolist(),
            "pad_mean_displacements_mm": [
                pad["mean_point_displacement_mm"] for pad in pad_motion(dogs, model[0])
            ],
            **folds,
        }
    return results


def analyse(points, dogs):
    groups = split(points)
    model = fit(groups)
    matrix, *_, candidate = model
    candidate.update(matrix=matrix.tolist(), inverse=np.linalg.inv(matrix).tolist())
    alternatives, omissions = [], []
    for omitted in TRAIN:
        alt, *_, info = fit(groups, [i for i in TRAIN if i != omitted])
        alternatives.append(alt)
        omissions.append({"sector": omitted, "tilt_deg": info["tilt_deg"], "yaw_deg": info["yaw_deg"],
                          "centre_displacement_mm": info["centre_displacement_mm"]})
    scores = check(groups, model)
    failed = [name for name, result in scores.items() if not result["improves"]]
    return {
        "schema": "935-horizontal-fan-cad-twin/back-pass/1",
        "status": "rejected" if failed else "hypothesis_only",
        "failed_checks": failed,
        "exploratory_ablations": ablations(groups, dogs),
        "counterhypothesis": "The two patterns may be distinct features. Shared fasteners and pass membership are unproved.",
        "criterion": "All four held-out RMS values must strictly decrease. This screen cannot authorize registration.",
        "hypotheses": ["H-SCALE", "H-BACK-REGISTRATION", "H-FASTENERS", "H-DRIVE-DOGS"],
        "coordinate_system": "params/frame.json, column vectors, rear to front, declared mm only",
        "axial_offset_mm": None, "pass_labels_known": False, "calibrated": False,
        "applied_to_source": False, "registration_authorized": False, "manufacturing_authorized": False,
        "windows_mm": WINDOWS, "fit_sectors": TRAIN, "check_sectors": CHECK,
        "sector_start_deg": -15, "sector_width_deg": 45, "soft_l1_scale_mm": 0.1,
        "candidate": candidate,
        "held_out_before_after": scores, "omit_one_fit_sector": omissions,
        "pad_outline_sensitivity": pad_motion(dogs, matrix, alternatives),
    }


def draw(data, dogs, path):
    from matplotlib.figure import Figure

    ink, raw, trial, danger = "#172e42", "#23627e", "#c27a12", "#af372b"
    fig = Figure(figsize=(13, 7), dpi=160, facecolor="#f8f9f7")
    fig.text(.045, .915, "935   /   Rear pass registration", color=ink, fontsize=23, weight="bold")
    fig.text(.945, .922, data["status"].replace("_", " ").upper(),
             color=danger, fontsize=15, weight="bold", ha="right")
    fit_info = data["candidate"]
    fig.text(.045, .855, f"Tilt {fit_info['tilt_deg']:.3f}°    •    Clocking {fit_info['yaw_deg']:+.3f}°"
             "    •    Rear annulus depth held fixed    •    Scan units declared as mm", color=ink, fontsize=12)
    fig.text(.045, .755, "Held-out sectors   /   RMS in mm", color=ink, weight="bold", fontsize=15)
    for i, (name, metric) in enumerate(zip(
        ("Annulus height", "Drum radius", "Head–tail offset", "Bore radius"),
        data["held_out_before_after"].values(),
    )):
        a, b = metric["rms_mm"]
        y = .66 - i * .125
        fig.text(.045, y, name, color=ink, weight="bold", fontsize=12)
        fig.text(.25, y, f"{a:.3f}", color=raw, fontsize=13, ha="right")
        fig.text(.273, y, "→", color=ink, fontsize=13)
        fig.text(.36, y, f"{b:.3f}", color=trial, fontsize=13, ha="right")
        fig.text(.515, y, f"{(b / a - 1):+.1%}" if a else "—", ha="right",
                 color=ink if metric["improves"] else danger, weight="bold", fontsize=13)
        bars = fig.add_axes([.045, y - .05, .47, .032])
        bars.barh([1, 0], [a, b], color=[raw, trial], height=.68)
        bars.set_axis_off()
    fig.text(.045, .165, "Each pair of bars has its own scale. Four sectors were held out.", color=ink, fontsize=10)
    ax = fig.add_axes([.555, .18, .4, .555], aspect="equal", facecolor="white")
    ax.set_title("Rear pad outlines   /   XY in mm", color=ink, weight="bold", fontsize=14, pad=12)
    for index, dog in enumerate(dogs):
        xy = np.asarray(dog["outline_xy_mm"])
        p = np.column_stack((xy, np.full(len(xy), dog["face_z_mm"])))
        q = moved(p, np.asarray(fit_info["matrix"]))
        for points, color, label in ((p, raw, "Original"), (q, trial, "Candidate")):
            ax.fill(*points[:, :2].T, color=color, alpha=.08)
            ax.plot(*points[:, :2].T, color=color, lw=1.4, label=label if not index else None)
        motion = data["pad_outline_sensitivity"][index]["mean_point_displacement_mm"]
        ax.text(-40 if index else 22, 28 if index else -30, f"Pad {index+1}\n{motion:.2f} mm",
                color=ink, fontsize=10, weight="bold")
    ax.set(xlim=(-44, 44), ylim=(-44, 44))
    ax.spines[:].set_visible(False)
    ax.grid(color=ink, alpha=.09)
    ax.tick_params(colors=ink, labelsize=9, length=0)
    ax.legend(loc="upper center", bbox_to_anchor=(.5, -.07), ncol=2, frameon=False)
    fig.text(.045, .058, "Pad labels show displacement of each outline’s mean point. Pass membership and axial offset are unknown. No scan correction applied.",
             color=ink, fontsize=10)
    fig.savefig(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("obj", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    vertices, triangles = load_obj(args.obj, ROTOR_SCAN_SHA256)
    frame = load_frame()
    features = json.loads((PARAMS / "features.json").read_text())
    if any(record["scan_sha256"] != ROTOR_SCAN_SHA256 for record in (frame, features)):
        raise SystemExit("Wrong rotor frame or feature provenance")
    dogs = features["features"]["drive_dogs"]["items"]
    data = analyse(to_fan(vertices, frame), dogs)
    data.update(scan_sha256=ROTOR_SCAN_SHA256, vertices=len(vertices), faces=len(triangles),
                frame_sha256=sha256(PARAMS / "frame.json"), features_sha256=sha256(PARAMS / "features.json"),
                script_sha256=sha256(Path(__file__)), python=platform.python_version(),
                numpy=np.__version__, scipy=scipy.__version__)
    args.output.mkdir(parents=True, exist_ok=True)
    draw(data, dogs, args.output / "back_pass.png")
    (args.output / "back_pass.json").write_text(json.dumps(data, indent=1, allow_nan=False) + "\n")
    print(data["status"], data["failed_checks"])


if __name__ == "__main__":
    main()
