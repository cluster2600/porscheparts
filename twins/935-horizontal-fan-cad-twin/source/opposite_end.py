"""Describe the other free end of the drive in the original OBJ. No functional role."""
import argparse
import json
from pathlib import Path

import numpy as np
from scipy.optimize import least_squares

import fan_common as fc
from compare_joint import local_drive, rigid


def seed_frame():
    # Broad visual crop. Final direction and centre come from a cylindrical sidewall fit.
    c, s = np.cos(np.deg2rad(47.)), np.sin(np.deg2rad(47.))
    return rigid([[ -s, c, 0., -2.85], [0., 0., 1., 121.25], [c, s, 0., -297.], [0, 0, 0, 1]])


def residual(p, v):
    axis = np.array([p[2], p[3], 1.])
    axis /= np.linalg.norm(axis)
    return np.linalg.norm(np.cross(v-[p[0], p[1], 0.], axis), axis=1) - p[4]


def cylinder(v):
    if len(v) < 100 or not np.isfinite(v).all() or np.ptp(v[:, 2]) < 5.:
        raise ValueError("insufficient shaft support")
    p = [0., 0., 0., 0., 8.35]
    for points in (v, None):
        if points is None:
            points = v[np.abs(residual(p, v)) < .35]
            if len(points) < 100:
                raise ValueError("insufficient circular sidewall")
        fit = least_squares(residual, p, args=(points,), loss="soft_l1", f_scale=.04)
        if not fit.success or fit.x[4] <= 0 or np.linalg.matrix_rank(fit.jac) < 5:
            raise ValueError("unresolved cylinder")
        p = fit.x
    e = np.r_[p[2:4], 1.]
    e /= np.linalg.norm(e)
    y = np.cross(e, [1., 0., 0.])
    y /= np.linalg.norm(y)
    t = np.eye(4)
    t[:3, :3] = np.stack([np.cross(y, e), y, e])
    t[:3, 3] = -t[:3, :3] @ np.r_[p[:2], 0.]
    return rigid(t), float(p[4])


def study(d):
    seed = seed_frame()
    q = d @ seed[:3, :3].T + seed[:3, 3]
    keep = (np.abs(q[:, 2]) < 9.) & (np.hypot(*q[:, :2].T) < 12.)
    even = np.arange(len(d)) % 2 == 0
    fit, radius = cylinder(q[keep & even])
    t = rigid(fit @ seed)
    b = d @ t[:3, :3].T + t[:3, 3]
    test = b[keep & ~even]
    r = np.hypot(*test[:, :2].T)
    a = np.degrees(np.arctan2(test[:, 1], test[:, 0]))
    # 45..115 degrees includes the observed recessed region. Retain it in all-point statistics.
    recess = (a > 45) & (a < 115)
    errors = r - radius
    angles = np.sort(a)
    gap = np.max(np.diff(np.r_[angles, angles[0]+360]))
    axis = t[2, :3]
    origin = np.linalg.inv(t)[:3, 3]
    normal = np.cross(axis, [0., 0., 1.])
    stats = dict(shaft_to_opposite_mm=t.tolist(), axial_reference="seed section only",
                 radius_mm=radius, fit_points=int((keep & even).sum()), held_out=len(r),
                 held_out_largest_angular_gap_deg=float(gap),
                 all_rms_mm=float(np.sqrt(np.mean(errors**2))),
                 all_q05_q95_mm=np.quantile(r, [.05, .95]).tolist(),
                 outside_recess_sector_rms_mm=float(np.sqrt(np.mean(errors[~recess]**2))),
                 recess_sector_q05_radius_mm=float(np.quantile(r[recess], .05)),
                 angle_to_lobed_normal_deg=float(np.degrees(np.arccos(axis[2]))),
                 line_separation_mm=float(abs(normal @ origin)/np.linalg.norm(normal)))
    return stats, b


def plot(b, record, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(1, 3, figsize=(11, 3.9))
    for ax, (lo, hi), label in zip(axes, [(-20, -16), (-9, 9), (15, 24)],
                                    ["Base band", "Recessed band", "Tip band"]):
        v = b[(b[:, 2] > lo) & (b[:, 2] < hi) & (np.hypot(*b[:, :2].T) < 13)]
        ax.scatter(v[:, 0], v[:, 1], s=1, alpha=.55, color="#ac591a")
        if lo == -9:
            ax.add_patch(plt.Circle((0, 0), record["radius_mm"], fill=False,
                                    edgecolor="#126286", lw=1, ls="--"))
        ax.set(aspect="equal", xlim=(-12.5, 12.5), ylim=(-12.5, 12.5), xlabel="Local X (mm)")
        ax.set_title(label)
        ax.grid(alpha=.2)
    axes[0].set_ylabel("Local Y (mm)")
    fig.tight_layout()
    fig.savefig(path, dpi=155)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("drive_obj", "datum", "output"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    datum = json.loads(args.datum.read_text())
    d, _ = local_drive(args.drive_obj, datum)
    stats, b = study(d)
    t = rigid(stats["shaft_to_opposite_mm"]) @ rigid(datum["source_to_local"])
    stats.update(source_sha256=fc.DRIVE_SCAN_SHA256, program_sha256=fc.sha256(Path(__file__)),
                 datum_sha256=fc.sha256(args.datum), source_to_opposite_mm=t.tolist(),
                 scale_verified=False, status="inspection_only", mating_role=None)
    plot(b, stats, args.output/"opposite.png")
    (args.output/"opposite.json").write_text(json.dumps(stats, indent=2, allow_nan=False)+"\n")


if __name__ == "__main__":
    main()
