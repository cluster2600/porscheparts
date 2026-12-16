"""Screen two shoulder hypotheses against an audited rotor. No accepted mate."""
import argparse
import json
from pathlib import Path

import numpy as np

import fan_common as fc
from check_rotor_mesh import binary_triangles


def rigid(matrix):
    t = np.asarray(matrix, dtype=float)
    if (t.shape != (4, 4) or not np.isfinite(t).all()
            or not np.allclose(t[3], (0, 0, 0, 1), atol=1e-9, rtol=0)
            or not np.allclose(t[:3, :3].T @ t[:3, :3], np.eye(3), atol=1e-8, rtol=0)
            or abs(np.linalg.det(t[:3, :3]) - 1) > 1e-8):
        raise ValueError("expected a proper rigid transform")
    return t


def local_drive(obj, report):
    if (report["source_sha256"] != fc.DRIVE_SCAN_SHA256 or report["mm_per_source_unit"] != 1
            or report["schema"] != "935-horizontal-fan-cad-twin/drive-datum/1"
            or report["features"]["shoulder"]["z_mm"] != 0):
        raise ValueError("unexpected drive source, unit or datum")
    t = rigid(report["source_to_local"])
    v, f = fc.load_obj(obj, fc.DRIVE_SCAN_SHA256)
    return v @ t[:3, :3].T + t[:3, 3], f


def checked_rotor(folder):
    audit = json.loads((folder / "audit.json").read_text())
    path = folder / "rotor.stl"
    if (audit["mesh_pass"] is not True or any(audit["errors"].values())
            or audit["stl_sha256"] != fc.sha256(path) or audit["bodies"] != 1):
        raise ValueError("expected matching passed single-body audit")
    xyz = binary_triangles(path.read_bytes())
    v, ids = np.unique(xyz.reshape(-1, 3), axis=0, return_inverse=True)
    if len(xyz) != audit["faces"] or len(v) != audit["vertices"]:
        raise ValueError("audit counts differ")
    return v, ids.reshape(-1, 3).astype(np.int64)


def pose(rotor, rear):
    # Align the 13..15 mm annulus to the drive shoulder without assuming a key angle.
    r = np.hypot(*rotor[:, :2].T)
    z = rotor[:, 2]
    pick = (r >= 13) & (r <= 15) & (abs(z - (-26 if rear else 0)) < 1)
    if pick.sum() < 100:
        raise ValueError("insufficient annular support")
    sign = 1 if rear else -1
    t = np.diag([1., sign, sign, 1.])
    t[2, 3] = -sign * np.median(z[pick])
    return rigid(t), int(pick.sum())


def spin(points, angles_deg):
    a = np.deg2rad(angles_deg)
    x, y, z = points.T
    c, s = np.cos(a)[:, None], np.sin(a)[:, None]
    return np.stack((c*x - s*y, s*x + c*y, np.broadcast_to(z, (len(a), len(z)))), axis=2)


def clock_screen(points, t, vertices, faces):
    import igl
    if not len(points):
        raise ValueError("empty witness set")
    # Rotate drive points into rotor coordinates. The relative clocking sign is arbitrary.
    p = spin(points, np.arange(360)).reshape(-1, 3)
    p = (p - t[:3, 3]) @ t[:3, :3]
    distances = igl.signed_distance(p, vertices, faces, igl.SIGNED_DISTANCE_TYPE_PSEUDONORMAL)[0]
    if not np.isfinite(distances).all():
        raise ValueError("invalid signed distance")
    depth = -distances.reshape(360, -1)
    worst = depth.max(axis=1)
    # From the closest clock sample, any point moves by at most this chord.
    chord = 2 * np.hypot(*points[:, :2].T).max() * np.sin(np.deg2rad(.25))
    return dict(witnesses=len(points), phases_with_inside_vertex=int((worst > 0).sum()),
                min_over_phases_of_max_depth_mm=float(worst.min()),
                max_half_step_motion_mm=float(chord),
                nominal_lower_bound_mm=float(worst.min() - chord),
                deepest_by_degree_mm=worst.tolist())


def offset_screen(drive, t, reach, vertices, faces):
    """Screen a through-shaft hypothesis with trimmed, axially distributed samples."""
    import igl
    if not 0 < reach <= 20:
        raise ValueError("unexpected shaft reach")
    radius = np.hypot(*drive[:, :2].T)
    z = drive[:, 2]
    mask = (radius > 8) & (radius < 15)
    selected = []
    for k in range(1, 19):
        band = np.flatnonzero(mask & (z >= k) & (z < k+1))
        if len(band) < 20:
            raise ValueError("missing axial band")
        order = band[np.argsort(radius[band], kind="stable")]
        selected.extend(order[np.floor((len(order)-1)*np.arange(.75, .91, .05)).astype(int)])
    pts = drive[selected]
    p = spin(pts, np.arange(360)).reshape(-1, 3)
    offsets = np.linspace(0, reach, int(np.ceil(reach/.5))+1)
    q = (p[None, :, :] - t[:3, 3] - offsets[:, None, None]*np.array([0., 0., 1.]))
    q = q.reshape(-1, 3) @ t[:3, :3]
    dist = igl.signed_distance(q, vertices, faces, igl.SIGNED_DISTANCE_TYPE_PSEUDONORMAL)[0]
    if not np.isfinite(dist).all():
        raise ValueError("invalid signed distance")
    worst = -dist.reshape(len(offsets), 360, -1).min(axis=2)
    motion = np.hypot(2*max(radius[selected])*np.sin(np.deg2rad(.25)), offsets[1]/2)
    return dict(witnesses=len(selected), offsets_mm=offsets.tolist(), phases=360,
                total_poses=worst.size, poses_with_inside_vertex=int((worst > 0).sum()),
                best_max_depth_by_offset_mm=worst.min(axis=1).tolist(),
                max_half_step_motion_mm=float(motion),
                nominal_lower_bound_mm=float(worst.min()-motion))


def series(drive, features):
    r = np.hypot(*drive[:, :2].T)
    z = drive[:, 2]
    samples = {}
    for key in ("lobed", "ring"):
        f = features[key]
        lo, hi = f["r_window_mm"]
        a, b = f["z_window_mm"]
        pts = drive[(r >= lo) & (r <= hi) & (z >= a) & (z <= b)]
        # All ring vertices. Deterministic subset of lobed crests for a one-sided screen.
        if key == "lobed":
            pts = pts[np.argsort(np.hypot(*pts[:, :2].T), kind="stable")[-512:]]
        samples[key] = pts
    return samples


def figure(path, r, d, poses, samples):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    profile = np.array(json.loads((fc.PARAMS / "hub-profile.json").read_text())["profile_rz_mm"])
    fig, axes = plt.subplots(1, 2, figsize=(11, 6.3), sharey=True)
    for ax, (key, item) in zip(axes, poses.items()):
        t = np.asarray(item["rotor_to_drive_mm"])
        q = r @ t[:3, :3].T + t[:3, 3]
        for v, color, label in [(q, "#156688", "Rotor scan"), (d, "#ed9134", "Drive scan")]:
            radius = np.hypot(*v[:, :2].T)
            pick = (radius < 42) & (v[:, 2] > -23) & (v[:, 2] < 39)
            ax.scatter(radius[pick], v[pick, 2], s=1, color=color, alpha=.36, label=label)
        ax.plot(profile[:, 0], t[2, 2]*profile[:, 1]+t[2, 3], color="#07324c",
                lw=1.2, label="Revolved hub profile")
        for name, pts in samples.items():
            ax.scatter(np.hypot(*pts[:, :2].T), pts[:, 2], s=3, color="#c83f29")
        ax.axhline(0, color="#6a737a", ls="--", lw=.8)
        ax.set(xlim=(0, 42), ylim=(-23, 39), xlabel="Radius from axis (mm)")
        ax.set_title("Rear pads toward drive" if key == "rear" else "Front face toward drive")
        ax.set_aspect("equal")
        ax.grid(alpha=.15)
        ax.spines[["top", "right"]].set_visible(False)
    axes[0].set_ylabel("Height from shaft shoulder (mm)")
    fig.legend(*axes[0].get_legend_handles_labels(), loc="upper center", ncol=3, markerscale=5)
    fig.text(.5, .025, "Red points are 3D test samples. All angles projected together. Both poses are hypothetical.",
             fontsize=10, ha="center")
    fig.tight_layout(rect=(0, .05, 1, .94))
    fig.savefig(path, dpi=175)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("rotor_obj", "drive_obj", "datum", "mesh_folder", "output"):
        parser.add_argument(name, type=Path)
    a = parser.parse_args()
    a.output.mkdir(parents=True, exist_ok=False)
    r = fc.to_fan(fc.load_obj(a.rotor_obj, fc.ROTOR_SCAN_SHA256)[0], fc.load_frame())
    report = json.loads(a.datum.read_text())
    d, _ = local_drive(a.drive_obj, report)
    v, f = checked_rotor(a.mesh_folder)
    selected = series(d, report["features"])
    poses = {}
    for key in ("rear", "front"):
        t, count = pose(r, key == "rear")
        tests = {k: clock_screen(pts, t, v, f) for k, pts in selected.items()}
        poses[key] = dict(rotor_to_drive_mm=t.tolist(), annular_points=count, tests=tests)
    span = sum(p["rotor_to_drive_mm"][2][3] for p in poses.values())
    reach = report["features"]["end"]["z_mm"] - span
    for item in poses.values():
        item["through_shaft_trial"] = offset_screen(
            d, np.array(item["rotor_to_drive_mm"]), reach, v, f)
    features = json.loads((fc.PARAMS / "features.json").read_text())["features"]
    radii = {k: [i["r_mm"] for i in features[k]["items"]] for k in ("front_heads", "back_tails")}
    radii["posts"] = [i["radius_from_axis_mm"] for i in report["features"]["posts"]]
    result = dict(schema="935/joint-screen/1", status="hypotheses_only", accepted_transform=None,
                  manufacturing_authorized=False, scale_verified=False, mm_per_unit=1,
                  rotor_obj_sha256=fc.ROTOR_SCAN_SHA256, drive_obj_sha256=fc.DRIVE_SCAN_SHA256,
                  drive_datum_sha256=fc.sha256(a.datum), stl_sha256=fc.sha256(a.mesh_folder/"rotor.stl"),
                  params_sha256={k: fc.sha256(fc.PARAMS / k) for k in
                                 ("frame.json", "features.json", "hub-profile.json")},
                  program_sha256=fc.sha256(Path(__file__)), radii_mm=radii, poses=poses)
    figure(a.output / "joint.png", r, d, poses, selected)
    (a.output / "joint.json").write_text(json.dumps(result, indent=2, allow_nan=False)+"\n")


if __name__ == "__main__":
    main()
