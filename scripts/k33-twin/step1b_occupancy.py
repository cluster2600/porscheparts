#!/usr/bin/env python3
"""Step 1b: K33 occupancy field & hardware removal.

This is the code that produced the committed records of the 2026-11-24 run; only
its path handling changed since. Its known defects are listed in
docs/k33-digital-twin/README.md ("Review findings"): read them first.

Builds an inside/outside field from the bare scan using Open3D's
RaycastingScene.compute_signed_distance (efficient embree-backed ray casting,
substitute for libigl FastWindingNumberBVH not installed on this host).
Removes hardware facets (studs/bolts beyond their seating face).  Voxels near
the surface (ambiguous band) are counted as inferred, never observed.

Outputs (private):
  work/k33-twin/private/occupancy-grid.npy     (float32 memmap, x,y,z order)
  work/k33-twin/private/bare-scan-twin.npz     (scan with hardware removed)
  work/k33-twin/private/hardware-twin.npz      (removed hardware facets)
Outputs (committed):
  work/k33-twin/params/occupancy-grid.json     (pitch, origin, shape)
  work/k33-twin/params/occupancy-summary.json  (volumes, counts, timing)
  docs/k33-digital-twin/occupancy/occupancy-grid.json
  docs/k33-digital-twin/occupancy/occupancy-summary.json

Usage:
    python3 scripts/k33-twin/step1b_occupancy.py \
        --scan original_scans/point25mmK33borgwarner.obj \
        --frame work/k33-twin/params/frame.json \
        --intake-record work/k33-twin/params/intake-record.json \
        --twin-xyz work/k33-twin/private/scan-twin-xyz.npy \
        --params-dir work/k33-twin/params \
        --out-dir work/k33-twin/private \
        --occupancy-dir docs/k33-digital-twin/occupancy
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from pathlib import Path

import numpy as np

try:
    import open3d as o3d
except ImportError as exc:
    raise SystemExit("open3d is required (pip install open3d-cpu or open3d)") from exc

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

# Hardware selection thresholds (match Step 1)
STUD_RADIUS_RANGE = (3.0, 4.5)       # mm; M8-class threaded rods
STUD_MAX_RADIAL_RMS = 1.0            # mm
STUD_MIN_PROTRUSION = 12.0           # mm
CLEAR = 0.8                          # mm radial clearance to collect stud facets
ROD_CLUSTER_CLEARANCE = 6.0          # mm axial clearance beyond seat
ENVELOPE_MARGIN = 0.05               # mm
AMBIGUOUS_BAND_MM = 0.5              # voxels within this distance of surface = ambiguous

# Query batching for memory safety
BATCH_POINTS = 200_000               # query points per Open3D batch


def load_frame(path: Path) -> dict:
    return json.loads(path.read_text())


def select_studs(rods: dict) -> list:
    """Accept rods matching M8-class hardware geometry."""
    accepted = []
    for group, rod_list in rods.items():
        for r in rod_list:
            ok = (
                STUD_RADIUS_RANGE[0] <= r["radius_mm"] <= STUD_RADIUS_RANGE[1]
                and r["radial_residual"]["rms_mm"] <= STUD_MAX_RADIAL_RMS
                and r["protrusion_mm"] >= STUD_MIN_PROTRUSION
                and abs(max(r["axis"], key=abs)) > 0.99
            )
            accepted.append({"group": group, "accepted": bool(ok), **r})
    return accepted


def local_seat(cen, n, area, axis, centre, r):
    """Seating level along the stud axis: weighted median of annulus facets."""
    d = cen - centre
    t = d @ axis
    radial = np.linalg.norm(d - np.outer(t, axis), axis=1)
    sel = (radial > r + 1.0) & (radial < r + 5.0) & ((n @ axis) > 0.97)
    if sel.sum() < 20:
        return None
    w = area[sel]
    order = np.argsort(t[sel])
    cw = np.cumsum(w[order]) / w.sum()
    return float(t[sel][order][np.searchsorted(cw, 0.5)])


def face_geometry(v, f):
    tri = v[f]
    cross = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    dbl = np.linalg.norm(cross, axis=1)
    area = 0.5 * dbl
    normals = cross / np.where(dbl > 0, dbl, 1.0)[:, None]
    cen = tri.mean(axis=1)
    return cen, normals, area


def signed_distance_batched(scene, points: np.ndarray, batch: int = BATCH_POINTS) -> np.ndarray:
    """Compute signed distance in batches to limit memory."""
    n = len(points)
    out = np.empty(n, dtype=np.float32)
    for i in range(0, n, batch):
        chunk = points[i : i + batch].astype(np.float32)
        sd = scene.compute_signed_distance(
            o3d.core.Tensor(chunk, device=o3d.core.Device("CPU:0"))
        )
        sd_np = sd.numpy() if hasattr(sd, "numpy") else np.asarray(sd)
        out[i : i + batch] = sd_np.reshape(-1).astype(np.float32)
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    scan_argument(ap)
    ap.add_argument("--frame", type=Path, required=True, help="Step 1 frame.json")
    ap.add_argument("--intake-record", type=Path, required=True,
                    help="Step 0 intake-record.json")
    ap.add_argument("--twin-xyz", type=Path, required=True,
                    help="Step 1 scan-twin-xyz.npy (private)")
    ap.add_argument("--params-dir", type=Path, required=True,
                    help="Directory for committed parameter JSONs")
    ap.add_argument("--out-dir", type=Path, required=True,
                    help="Private output directory (git-ignored work/)")
    ap.add_argument("--occupancy-dir", type=Path, required=True,
                    help="Directory for committed occupancy JSONs (docs/)")
    ap.add_argument("--pitch", type=float, default=0.25,
                    help="Grid pitch in mm (default 0.25 = scan point spacing)")
    args = ap.parse_args()

    scan: Path = args.scan.resolve()
    frame_path: Path = args.frame.resolve()
    intake_path: Path = args.intake_record.resolve()
    twin_xyz_path: Path = args.twin_xyz.resolve()
    params_dir: Path = args.params_dir.resolve()
    out_dir: Path = args.out_dir.resolve()
    occ_dir: Path = args.occupancy_dir.resolve()
    pitch = float(args.pitch)
    require_files(scan=scan, frame=frame_path, intake_record=intake_path,
                  twin_xyz=twin_xyz_path)

    # --- Root gates ---------------------------------------------------------
    got = sha256_file(scan)
    if got != SCAN_SHA256:
        raise SystemExit(
            f"scan hash mismatch: expected {SCAN_SHA256}, got {got}\n"
            "Aborting — do not proceed with an unverified scan."
        )
    intake = json.loads(intake_path.read_text())
    if intake["sha256"] != SCAN_SHA256:
        raise SystemExit("intake_record sha256 does not match scan SHA-256")
    frame = load_frame(frame_path)
    if frame["scan_sha256"] != SCAN_SHA256:
        raise SystemExit("frame scan_sha256 does not match scan SHA-256")
    print(f"Gates OK: scan SHA-256 {got}")

    params_dir.mkdir(parents=True, exist_ok=True)
    out_dir.mkdir(parents=True, exist_ok=True, mode=0o700)
    occ_dir.mkdir(parents=True, exist_ok=True)

    t0 = time.time()

    # --- Load scan in twin frame -------------------------------------------
    xyz = np.load(twin_xyz_path)
    mesh = trimesh.load(scan, process=False, force="mesh")
    v = np.asarray(mesh.vertices, dtype=np.float64)
    f = np.asarray(mesh.faces, dtype=np.int64)
    rot = np.array(frame["rotation_scan_to_twin_rows"])
    origin = np.array(frame["origin_scan"])
    xyz = (v - origin) @ rot.T

    cen, n, area = face_geometry(xyz, f)

    # --- Select and remove hardware ----------------------------------------
    studs = select_studs(frame["rods"])
    n_accepted = sum(1 for s in studs if s["accepted"])
    remove = np.zeros(len(f), dtype=bool)
    stud_records = []

    for s in studs:
        if not s["accepted"]:
            continue
        ax = np.array(s["axis"], dtype=float)
        ax /= np.linalg.norm(ax)
        c0 = np.array(s["point_on_axis"], dtype=float)
        seat = local_seat(cen, n, area, ax, c0, s["radius_mm"])
        base = np.array(s["base_point"], dtype=float)
        t_seat = seat if seat is not None else float((base - c0) @ ax)
        d = cen - c0
        t = d @ ax
        radial = np.linalg.norm(d - np.outer(t, ax), axis=1)
        sel = (radial < s["radius_mm"] + CLEAR) & (t > t_seat + 0.15)
        t_base = float((base - c0) @ ax)
        envelope = s["radius_mm"] + s["radial_residual"]["max_mm"] + ENVELOPE_MARGIN
        cluster = (radial < envelope) & (t > t_base + ROD_CLUSTER_CLEARANCE) & ~sel
        s["removed_facets_beyond_cylinder"] = int(cluster.sum())
        sel |= cluster
        remove |= sel
        s["seat_level_along_axis"] = round(t_seat, 4)
        s["seat_from"] = "annulus facets" if seat is not None else "fitted face plane"
        s["removed_facets"] = int(sel.sum())
        stud_records.append({k: s[k] for k in (
            "group", "accepted", "radius_mm", "protrusion_mm",
            "axis", "point_on_axis", "seat_level_along_axis", "seat_from",
            "removed_facets", "removed_facets_beyond_cylinder"
        ) if k in s})

    keep_f = f[~remove]
    n_hw = int(remove.sum())
    n_kept = int(len(keep_f))
    print(f"Hardware facets removed: {n_hw}; kept: {n_kept}; accepted studs: {n_accepted}")

    # --- Save bare scan + hardware (private) --------------------------------
    np.savez(out_dir / "bare-scan-twin.npz", v=xyz, f=keep_f)
    np.savez(out_dir / "hardware-twin.npz", v=xyz, f=f[remove])

    # --- Build occupancy grid with Open3D RaycastingScene -------------------
    used = np.unique(keep_f)
    lo = np.floor((xyz[used].min(axis=0) - 1.5) / pitch) * pitch
    hi = np.ceil((xyz[used].max(axis=0) + 1.5) / pitch) * pitch
    xs = np.arange(lo[0], hi[0] + pitch / 2, pitch)
    ys = np.arange(lo[1], hi[1] + pitch / 2, pitch)
    zs = np.arange(lo[2], hi[2] + pitch / 2, pitch)
    nx, ny, nz = len(xs), len(ys), len(zs)
    print(f"Grid: {nx} x {ny} x {nz} voxels at {pitch} mm pitch ({nx*ny*nz:,} total)")

    # Memmap output array (doesn't consume RAM until written)
    wn_path = out_dir / "occupancy-grid.npy"
    wn = np.lib.format.open_memmap(wn_path, mode="w+", dtype=np.float32,
                                   shape=(nx, ny, nz))

    # Build Open3D scene from bare mesh (embree acceleration structure)
    mesh_bare = o3d.t.geometry.TriangleMesh(
        o3d.core.Tensor(xyz[used].astype(np.float32), device=o3d.core.Device("CPU:0")),
        o3d.core.Tensor(keep_f.astype(np.int32), device=o3d.core.Device("CPU:0")),
    )
    scene = o3d.t.geometry.RaycastingScene()
    scene.add_triangles(mesh_bare)
    print(f"Open3D scene built with {len(keep_f):,} triangles")

    # Query grid points in Z-slice batches, with sub-batching for memory
    gx, gy = np.meshgrid(xs, ys, indexing="ij")  # (nx, ny)
    q2 = np.column_stack((gx.ravel(), gy.ravel()))  # (nx*ny, 2)
    n_xy = len(q2)
    inside_voxels = 0
    ambiguous_voxels = 0

    for k, z in enumerate(zs):
        q = np.column_stack((q2, np.full(n_xy, z, dtype=np.float32)))  # (nx*ny, 3)
        sd = signed_distance_batched(scene, q, batch=BATCH_POINTS)
        slice_sd = sd.reshape((nx, ny))
        # Inside = negative signed distance
        slice_inside = slice_sd < 0
        # Ambiguous = near surface (|sd| < AMBIGUOUS_BAND_MM)
        slice_amb = np.abs(slice_sd) < AMBIGUOUS_BAND_MM
        wn[:, :, k] = (-slice_sd).astype(np.float32)  # store negative-of-signed-distance: positive = inside
        inside_voxels += int(slice_inside.sum())
        ambiguous_voxels += int(slice_amb.sum())
        if k % 50 == 0:
            print(f"slice {k}/{nz} z={z:.2f}  inside={inside_voxels:,} ambiguous={ambiguous_voxels:,}  {time.time() - t0:.0f}s", flush=True)

    wn.flush()
    inside_volume = inside_voxels * pitch ** 3
    ambiguous_volume = ambiguous_voxels * pitch ** 3

    # --- Save grid metadata --------------------------------------------------
    grid = {
        "pitch_mm": pitch,
        "x0": float(xs[0]),
        "y0": float(ys[0]),
        "z0": float(zs[0]),
        "shape": [nx, ny, nz],
        "array": "occupancy-grid.npy",
        "order": "x,y,z",
        "method": (
            "Open3D RaycastingScene.compute_signed_distance (embree-backed) "
            "on bare scan (stud facets removed); inside = negative distance. "
            "libigl FastWindingNumberBVH not installed on this host — "
            "Open3D RaycastingScene is the substitute."
        ),
        "ambiguous_band_mm": AMBIGUOUS_BAND_MM,
    }
    grid_path = params_dir / "occupancy-grid.json"
    grid_path.write_text(json.dumps(grid, indent=2) + "\n")
    docs_grid_path = occ_dir / "occupancy-grid.json"
    docs_grid_path.write_text(json.dumps(grid, indent=2) + "\n")

    # --- Summary -------------------------------------------------------------
    summary = {
        "schema": "k33-cad-twin-occupancy/1",
        "method": grid["method"],
        "grid": {k: grid[k] for k in ("pitch_mm", "x0", "y0", "z0", "shape")},
        "scan_facets": int(len(f)),
        "hardware_facets_removed": n_hw,
        "kept_facets": n_kept,
        "studs": stud_records,
        "studs_accepted": n_accepted,
        "inside_voxels": inside_voxels,
        "inside_volume_mm3": round(inside_volume, 1),
        "ambiguous_voxels": ambiguous_voxels,
        "ambiguous_volume_mm3": round(ambiguous_volume, 1),
        "seconds": round(time.time() - t0, 1),
        "scan_sha256": SCAN_SHA256,
        "frame_sha256": hashlib.sha256(frame_path.read_bytes()).hexdigest(),
    }
    summary_path = params_dir / "occupancy-summary.json"
    summary_path.write_text(json.dumps(summary, indent=2) + "\n")
    docs_summary_path = occ_dir / "occupancy-summary.json"
    docs_summary_path.write_text(json.dumps(summary, indent=2) + "\n")

    print(f"\n=== Step 1b complete ===")
    print(f"Inside voxels: {inside_voxels:,}, volume: {inside_volume:.1f} mm³")
    print(f"Ambiguous voxels: {ambiguous_voxels:,}, volume: {ambiguous_volume:.1f} mm³")
    print(f"Seconds: {time.time() - t0:.0f}")
    print("Ambiguous voxels = within 0.5 mm of surface, reported as inferred.")


if __name__ == "__main__":
    main()
