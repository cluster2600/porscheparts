#!/usr/bin/env python3
"""Step 1: K33 datum frame from scan facets.

This is the code that produced the committed records of the 2026-11-24 run; only
its path handling changed since. Its known defects are listed in
docs/k33-digital-twin/README.md ("Review findings"): read them first.

Fits geometric datums from acquired scan facets only — no hypotheses, no
assumed planes, no invented coordinates.  Every fitted feature carries
residuals (RMS, p95, max) so you know how well the scan actually supports it.

Outputs (private):
  work/k33-twin/private/scan-twin-xyz.npy   scan in twin frame
Outputs (committed):
  work/k33-twin/params/frame.json           datum frame + fits + rods
  docs/k33-digital-twin/frames/frame.json   copy for the evidence tree

Usage:
    python3 scripts/k33-twin/step1_frame.py \
        --scan original_scans/point25mmK33borgwarner.obj \
        --normalized work/k33-twin/private/pose-normalized-open-scan.obj \
        --intake-record work/k33-twin/params/intake-record.json \
        --params-dir work/k33-twin/params \
        --out-dir work/k33-twin/private \
        --frames-dir docs/k33-digital-twin/frames
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
from scipy import ndimage

try:
    import trimesh
except ImportError as exc:
    raise SystemExit("trimesh is required (pip install trimesh)") from exc

sys.path.insert(0, str(Path(__file__).resolve().parent))
from step0_intake import require_files, scan_argument, sha256_file  # noqa: E402

# ---------------------------------------------------------------------------
# Root gate: scan SHA-256 from Step 0
# ---------------------------------------------------------------------------
SCAN_SHA256 = "6b6a16846bf1028269c4e808159896fa66994eb1c1de0fcd78fb7bd73907a1c1"


def load_intake_record(path: Path) -> dict:
    return json.loads(path.read_text())


def face_geometry(v: np.ndarray, f: np.ndarray):
    """Centroids, unit normals, areas per triangle."""
    tri = v[f]
    n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    dbl = np.linalg.norm(n, axis=1)
    area = 0.5 * dbl
    n = n / np.where(dbl > 0, dbl, 1.0)[:, None]
    cen = tri.mean(axis=1)
    return cen, n, area


def fit_plane(points: np.ndarray, weights: np.ndarray):
    """Weighted least-squares plane. Returns (unit normal, point, residuals)."""
    w = weights / weights.sum()
    mu = (points * w[:, None]).sum(axis=0)
    _, _, vt = np.linalg.svd((points - mu) * np.sqrt(w)[:, None], full_matrices=False)
    normal = vt[2]
    res = (points - mu) @ normal
    return normal, mu, res


def fit_circle_2d(xy: np.ndarray):
    """Algebraic (Kasa) fit refined by Gauss-Newton on geometric distance."""
    x, y = xy[:, 0], xy[:, 1]
    a = np.column_stack((x, y, np.ones_like(x)))
    b = x * x + y * y
    c = np.linalg.lstsq(a, b, rcond=None)[0]
    cx, cy = c[0] / 2, c[1] / 2
    r = np.sqrt(c[2] + cx * cx + cy * cy)
    p = np.array([cx, cy, r])
    for _ in range(200):
        dx, dy = x - p[0], y - p[1]
        d = np.hypot(dx, dy)
        d = np.where(d == 0, 1e-12, d)
        res = d - p[2]
        j = np.column_stack((-dx / d, -dy / d, -np.ones_like(d)))
        step = np.linalg.lstsq(j, -res, rcond=None)[0]
        p = p + step
        if np.abs(step).max() < 1e-12:
            break
    dx, dy = x - p[0], y - p[1]
    d = np.hypot(dx, dy)
    d = np.where(d == 0, 1e-12, d)
    res = d - p[2]
    return p[:2], float(p[2]), res


def stats(x: np.ndarray) -> dict:
    x = np.abs(np.asarray(x, dtype=float))
    return {
        "n": int(x.size),
        "rms_mm": round(float(np.sqrt(np.mean(x * x))), 4),
        "p95_mm": round(float(np.percentile(x, 95)), 4),
        "max_mm": round(float(x.max()), 4),
    }


def orthonormal(c: np.ndarray, b_hint: np.ndarray):
    """Build right-handed orthonormal frame from axis C and hint B."""
    a = np.cross(b_hint, c)
    a /= np.linalg.norm(a)
    b = np.cross(c, a)
    b /= np.linalg.norm(b)
    return a, b, c


def plane_record(name: str, cen: np.ndarray, n: np.ndarray, area: np.ndarray,
                 mask: np.ndarray, axis: np.ndarray, sign: float):
    """Fit a plane to masked facets, align normal with axis, return record."""
    nrm, pt, res = fit_plane(cen[mask], area[mask])
    if np.dot(nrm, axis) * sign < 0:
        nrm = -nrm
    return {
        "name": name,
        "normal_scan": np.round(nrm, 6).tolist(),
        "point_scan": np.round(pt, 4).tolist(),
        "area_mm2": round(float(area[mask].sum()), 1),
        "facets": int(mask.sum()),
        "residual": stats(res),
    }, nrm, pt


def rods_beyond(points: np.ndarray, axis_index: int, limit: float, outward: float,
                origin_scale: float = 0.5, clearance: float = 6.0):
    """Cluster vertices beyond a face along one axis → hardware rod candidates.

    Only points more than `clearance` mm beyond the face are clustered, so low
    pads and bosses on the face do not merge with the rods standing on them.
    """
    sel = points[:, axis_index] * outward > limit * outward + clearance
    q = points[sel]
    if len(q) == 0:
        return []
    other = [i for i in range(3) if i != axis_index]
    lo = q[:, other].min(axis=0)
    ij = np.floor((q[:, other] - lo) / origin_scale).astype(int)
    if ij.size == 0:
        return []
    grid_shape = ij.max(axis=0) + 1
    grid = np.zeros(grid_shape, dtype=bool)
    grid[ij[:, 0], ij[:, 1]] = True
    grid = ndimage.binary_dilation(grid, iterations=2)
    lab, nlab = ndimage.label(grid)
    pl = lab[ij[:, 0], ij[:, 1]]
    rods = []
    for k in range(1, nlab + 1):
        p = q[pl == k]
        if len(p) < 200:
            continue
        mu = p.mean(axis=0)
        _, s, vt = np.linalg.svd(p - mu, full_matrices=False)
        ax = vt[0] if abs(vt[0][axis_index]) > 0.5 else np.eye(3)[axis_index]
        if ax[axis_index] * outward < 0:
            ax = -ax
        e1 = np.cross(ax, [1.0, 0.0, 0.0] if abs(ax[0]) < 0.9 else [0.0, 1.0, 0.0])
        e1 /= np.linalg.norm(e1)
        e2 = np.cross(ax, e1)
        xy = np.column_stack(((p - mu) @ e1, (p - mu) @ e2))
        c2, r, res = fit_circle_2d(xy)
        centre = mu + c2[0] * e1 + c2[1] * e2
        t = (p - centre) @ ax
        tip = centre + t.max() * ax
        base_t = (limit - centre[axis_index]) / ax[axis_index]
        rods.append({
            "points": int(len(p)),
            "axis": np.round(ax, 5).tolist(),
            "point_on_axis": np.round(centre, 4).tolist(),
            "radius_mm": round(float(r), 4),
            "radial_residual": stats(res),
            "base_point": np.round(centre + base_t * ax, 4).tolist(),
            "tip_point": np.round(tip, 4).tolist(),
            "protrusion_mm": round(float(t.max() - base_t), 3),
            "pca_extent_mm": np.round(2 * s / np.sqrt(len(p)) * np.sqrt(3), 2).tolist(),
        })
    return rods


def select_studs(rods: dict) -> list:
    """Accept rods matching M8-class hardware geometry."""
    accepted = []
    for group, rod_list in rods.items():
        for r in rod_list:
            ok = (
                3.0 <= r["radius_mm"] <= 4.5
                and r["radial_residual"]["rms_mm"] <= 1.0
                and r["protrusion_mm"] >= 12.0
                and abs(max(r["axis"], key=abs)) > 0.99
            )
            accepted.append({"group": group, "accepted": bool(ok), **r})
    return accepted


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    scan_argument(ap)
    ap.add_argument("--normalized", type=Path, required=True,
                    help="Path to pose-normalized-open-scan.obj (private)")
    ap.add_argument("--intake-record", type=Path, required=True,
                    help="Step 0 intake-record.json")
    ap.add_argument("--params-dir", type=Path, required=True,
                    help="Directory for committed parameter JSONs")
    ap.add_argument("--out-dir", type=Path, required=True,
                    help="Private output directory (git-ignored work/)")
    ap.add_argument("--frames-dir", type=Path, required=True,
                    help="Directory for committed frame JSONs (docs/)")
    args = ap.parse_args()

    scan: Path = args.scan.resolve()
    normalized: Path = args.normalized.resolve()
    intake_record_path: Path = args.intake_record.resolve()
    params_dir: Path = args.params_dir.resolve()
    out_dir: Path = args.out_dir.resolve()
    frames_dir: Path = args.frames_dir.resolve()
    require_files(scan=scan, normalized=normalized, intake_record=intake_record_path)

    # --- Root gate: verify scan SHA-256 ------------------------------------
    got = sha256_file(scan)
    if got != SCAN_SHA256:
        raise SystemExit(
            f"scan hash mismatch: expected {SCAN_SHA256}, got {got}\n"
            "Aborting — do not proceed with an unverified scan."
        )
    intake = load_intake_record(intake_record_path)
    if intake["sha256"] != SCAN_SHA256:
        raise SystemExit("intake_record sha256 does not match scan SHA-256")
    print(f"Gate OK: scan SHA-256 {got}")

    params_dir.mkdir(parents=True, exist_ok=True)
    out_dir.mkdir(parents=True, exist_ok=True, mode=0o700)
    frames_dir.mkdir(parents=True, exist_ok=True)

    # --- Load normalized scan ----------------------------------------------
    mesh = trimesh.load(normalized, process=False, force="mesh")
    v = np.asarray(mesh.vertices, dtype=np.float64)
    f = np.asarray(mesh.faces, dtype=np.int64)
    n_vertices = len(v)
    n_faces = len(f)
    print(f"Loaded normalized scan: {n_vertices} vertices, {n_faces} faces")

    cen, n, area = face_geometry(v, f)

    # --- Hint frame from PCA of full scan (pose already aligned) -----------
    centred = v - v.mean(axis=0)
    cov = centred.T @ centred / len(v)
    eigenvalues, eigenvectors = np.linalg.eigh(cov)
    order = np.argsort(eigenvalues)[::-1]
    eigenvalues = eigenvalues[order]
    eigenvectors = eigenvectors[:, order]
    # Pose normalization already ordered axes as [Z, Y, X] eigenvectors.
    # Use the smallest-variance axis as the primary (deck/flange normal) hint.
    c_hint = eigenvectors[:, 2]  # smallest variance = most likely normal
    b_hint = eigenvectors[:, 1]

    # --- Primary datum plane (largest planar region normal to c_hint) ------
    abc = cen @ np.vstack((b_hint, c_hint)).T  # (B, C) coords for masking
    nc = n @ c_hint
    nb = n @ b_hint
    deck_mask = (np.abs(nc) > 0.995) & (np.abs(abc[:, 1]) < 5.0)
    deck_count = int(deck_mask.sum())
    if deck_count < 100:
        # Fallback: broadest planar band
        deck_mask = np.abs(nc) > 0.99
        deck_count = int(deck_mask.sum())
    deck, c_fit, deck_pt = plane_record("deck", cen, n, area, deck_mask, c_hint, +1.0)
    print(f"Deck plane: {deck_count} facets, RMS {deck['residual']['rms_mm']} mm")

    # Rebuild frame around the fitted deck normal
    a, b, c = orthonormal(c_fit, b_hint)
    frame_abc = np.vstack((a, b, c))
    abc = cen @ frame_abc.T
    nb, nc = n @ b, n @ c
    vabc = v @ frame_abc.T
    deck_c = float(deck_pt @ c)

    # --- Flange planes (transverse to deck normal) -------------------------
    planes = [deck]
    # High-B flange: facets normal to B, on the +B side
    high_b_mask = (nb > 0.99) & (abc[:, 1] > np.percentile(abc[:, 1], 90))
    if int(high_b_mask.sum()) >= 100:
        rec, p_int_norm, p_int_pt = plane_record(
            "flange_high_B", cen, n, area, high_b_mask, b, +1.0
        )
        planes.append(rec)
        p_int = p_int_pt
    else:
        p_int = None

    # Low-B flange: facets normal to -B, on the -B side
    low_b_mask = (nb < -0.99) & (abc[:, 1] < np.percentile(abc[:, 1], 10))
    if int(low_b_mask.sum()) >= 100:
        rec, p_exh_norm, p_exh_pt = plane_record(
            "flange_low_B", cen, n, area, low_b_mask, b, -1.0
        )
        planes.append(rec)
        p_exh = p_exh_pt
    else:
        p_exh = None

    # Cam / opposite face: facets normal to -C (away from deck)
    cam_mask = (nc < -0.995) & (abc[:, 2] < deck_c - 10.0)
    if int(cam_mask.sum()) >= 100:
        rec, p_cam_norm, p_cam_pt = plane_record(
            "cam_face_region", cen, n, area, cam_mask, c, -1.0
        )
        planes.append(rec)
    else:
        p_cam_pt = None
    cam_z = float((p_cam_pt - deck_pt) @ c) if p_cam_pt is not None else None

    # --- Cylindrical bands near the deck (register / shoulder) -------------
    wall = (np.abs(nc) < 0.15) & (abc[:, 2] < deck_c) & (abc[:, 2] > deck_c - 10.0)
    deck_ab = abc[deck_mask][:, :2]
    guess = deck_ab.mean(axis=0) if deck_count > 0 else np.array([0.0, 0.0])
    rings = []
    for name, r0 in (("register", 50.0), ("shoulder", 40.0)):
        sel = wall & (np.abs(np.hypot(abc[:, 0] - guess[0], abc[:, 1] - guess[1]) - r0) < 2.0)
        if int(sel.sum()) < 50:
            rings.append({"name": name, "note": "insufficient facets", "facets": int(sel.sum())})
            continue
        ctr, r, res = fit_circle_2d(abc[sel][:, :2])
        sel2 = wall & (np.abs(np.hypot(abc[:, 0] - ctr[0], abc[:, 1] - ctr[1]) - r) < 0.5)
        ctr, r, res = fit_circle_2d(abc[sel2][:, :2])
        cz = abc[sel2, 2]
        rings.append({
            "name": name,
            "centre_ab": np.round(ctr, 4).tolist(),
            "diameter_mm": round(2 * r, 4),
            "radial_residual": stats(res),
            "c_band": [round(float(cz.min()), 3), round(float(cz.max()), 3)],
            "depth_below_deck_mm": round(float(deck_c - cz.min()), 3),
            "facets": int(sel2.sum()),
        })
        guess = ctr

    # --- Twin frame origin --------------------------------------------------
    if rings:
        reg = rings[0]
        origin = a * reg["centre_ab"][0] + b * reg["centre_ab"][1] + c * deck_c
    else:
        origin = deck_pt

    ex, ez = a, -c  # Z points into the part (away from deck)
    ey = np.cross(ez, ex)
    rot = np.vstack((ex, ey, ez))
    xyz = (v - origin) @ rot.T

    def z_of(point_scan):
        return float((np.asarray(point_scan) - origin) @ ez)

    def y_of(point_scan):
        return float((np.asarray(point_scan) - origin) @ ey)

    cam_z_twin = z_of(p_cam_pt) if p_cam_pt is not None else None
    y_high = y_of(p_int) if p_int is not None else None
    y_low = y_of(p_exh) if p_exh is not None else None

    # --- Hardware rods beyond each face -------------------------------------
    rods = {
        "beyond_cam_face": rods_beyond(xyz, 2, cam_z_twin if cam_z_twin is not None else xyz[:, 2].max(), +1.0) if cam_z_twin is not None else [],
        "beyond_flange_y_max": rods_beyond(xyz, 1, y_high if y_high is not None else xyz[:, 1].max(), +1.0) if y_high is not None else [],
        "beyond_flange_y_min": rods_beyond(xyz, 1, y_low if y_low is not None else xyz[:, 1].min(), -1.0) if y_low is not None else [],
    }

    studs = select_studs(rods)
    n_accepted = sum(1 for s in studs if s["accepted"])
    n_rejected = len(studs) - n_accepted
    print(f"Rods: {len(studs)} total, {n_accepted} accepted, {n_rejected} rejected")

    # --- Build frame record --------------------------------------------------
    frame = {
        "schema": "k33-cad-twin-frame/1",
        "scan_sha256": SCAN_SHA256,
        "units": "mm",
        "definition": (
            "origin on deck plane at register centre; Z = bore axis into the part; "
            "X = orthogonalised transverse axis; Y = Z x X"
        ),
        "origin_scan": np.round(origin, 6).tolist(),
        "rotation_scan_to_twin_rows": np.round(rot, 9).tolist(),
        "hint_eigenvalues": np.round(eigenvalues, 4).tolist(),
        "planes": planes,
        "rings": rings,
        "levels_twin": {
            "deck_z": 0.0,
            "cam_face_z": round(cam_z_twin, 4) if cam_z_twin is not None else None,
            "flange_y_high_B": round(y_high, 4) if y_high is not None else None,
            "flange_y_low_B": round(y_low, 4) if y_low is not None else None,
        },
        "rods": rods,
        "studs_accepted": n_accepted,
        "studs_rejected": n_rejected,
        "bounds_twin": {
            "min": np.round(xyz.min(axis=0), 3).tolist(),
            "max": np.round(xyz.max(axis=0), 3).tolist(),
        },
        "evidence": "acquired scan facets only; fits are geometric, not metrological calibration",
    }

    # --- Write frame.json (committed) ----------------------------------------
    params_dir.mkdir(parents=True, exist_ok=True)
    frame_path = params_dir / "frame.json"
    frame_path.write_text(json.dumps(frame, indent=2) + "\n")
    print(f"Frame written: {frame_path}")

    # Copy to docs evidence tree
    frames_dir.mkdir(parents=True, exist_ok=True)
    docs_frame_path = frames_dir / "frame.json"
    docs_frame_path.write_text(json.dumps(frame, indent=2) + "\n")
    print(f"Frame copied to docs: {docs_frame_path}")

    # --- Write scan in twin frame (private) ----------------------------------
    twin_xyz_path = out_dir / "scan-twin-xyz.npy"
    np.save(twin_xyz_path, xyz)
    print(f"Scan in twin frame written: {twin_xyz_path}")

    # --- Sanity checks -------------------------------------------------------
    print("\n=== Step 1 summary ===")
    print(f"Deck plane RMS: {deck['residual']['rms_mm']} mm, p95: {deck['residual']['p95_mm']} mm")
    for p in planes:
        print(f"  Plane '{p['name']}': {p['facets']} facets, RMS {p['residual']['rms_mm']} mm")
    for r in rings:
        if "diameter_mm" in r:
            print(f"  Ring '{r['name']}': Ø{r['diameter_mm']} mm, radial RMS {r['radial_residual']['rms_mm']} mm")
        else:
            print(f"  Ring '{r['name']}': {r.get('note', '')}")
    print(f"Accepted studs: {n_accepted}, rejected: {n_rejected}")
    print(f"Twin bounds: {frame['bounds_twin']['min']} to {frame['bounds_twin']['max']}")
    print("Frame definition documented for exact reproduction by downstream steps.")


if __name__ == "__main__":
    main()
