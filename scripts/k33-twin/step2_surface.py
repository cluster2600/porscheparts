#!/usr/bin/env python3
"""Step 2: K33 reference twin surface (memory-efficient).

This is the code that produced the committed records of the 2026-11-24 run; only
its path handling changed since. Its known defects are listed in
docs/k33-digital-twin/README.md ("Review findings"): read them first.

Extracts a watertight, consistently wound triangle surface from the occupancy
field using marching cubes at iso-level 0.5. To avoid loading the full
874M-voxel grid into RAM, the script:

1. Loads the grid as a memmap (no RAM copy)
2. Computes a coarse downsampled mask to find the data bounding box
3. Extracts only the fine-resolution sub-volume containing the surface
4. Pads by 1 voxel and runs marching cubes on that sub-volume

Keeps the largest connected component. This surface explains the scan directly
— no CAD assumptions, no lofts, no primitives. It is the reference twin
against which any CAD body is later compared.

Optionally snaps vertices onto the scan (each vertex whose closest scan point
is within 0.3 mm moves onto it, rejecting triangle turns > 60°, iterate until
convergence) to produce a snapped surface T1s.

Outputs (private):
  work/k33-twin/private/t1-reference-surface.ply    (watertight surface)
  work/k33-twin/private/t1-reference-surface.stl
  work/k33-twin/private/t1s-snapped-surface.ply     (optional, if --snap)
Outputs (committed):
  work/k33-twin/params/t1-surface-summary.json      (surface stats)
  docs/k33-digital-twin/reference-surface/t1-surface-summary.json

Usage:
    python3 scripts/k33-twin/step2_surface.py \
        --occupancy work/k33-twin/private/occupancy-grid.npy \
        --grid-json work/k33-twin/params/occupancy-grid.json \
        --intake-record work/k33-twin/params/intake-record.json \
        --scan original_scans/point25mmK33borgwarner.obj \
        --params-dir work/k33-twin/params \
        --out-dir work/k33-twin/private \
        --surface-dir docs/k33-digital-twin/reference-surface \
        --snap  # optional: run snap-to-scan (T1s)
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
    import trimesh
except ImportError as exc:
    raise SystemExit("trimesh is required (pip install trimesh)") from exc

try:
    from skimage.measure import marching_cubes
except ImportError as exc:
    raise SystemExit("scikit-image is required for marching_cubes (pip install scikit-image)") from exc

sys.path.insert(0, str(Path(__file__).resolve().parent))
from step0_intake import require_files, scan_argument, sha256_file  # noqa: E402

# ---------------------------------------------------------------------------
# Root gate: scan SHA-256 from Step 0
# ---------------------------------------------------------------------------
SCAN_SHA256 = "6b6a16846bf1028269c4e808159896fa66994eb1c1de0fcd78fb7bd73907a1c1"

# Snap-to-scan parameters (T1s)
SNAP_DISTANCE_MM = 0.3     # vertex within this distance of scan point → snap
SNAP_MAX_TURN_DEG = 60.0   # reject triangle turns beyond this
SNAP_MAX_ROUNDS = 20       # iteration cap

# Coarse downsample factor for finding the data bounding box
COARSE_FACTOR = 8          # downsample by 8x in each dimension for bbox search
# Marching-cubes downsample factor (1 = full resolution, 2 = 0.5 mm effective pitch)
MC_DOWNSAMPLE = 2          # reduce 874M voxels to ~109M for memory safety


def face_geometry(v, f):
    tri = v[f]
    cross = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    dbl = np.linalg.norm(cross, axis=1)
    area = 0.5 * dbl
    normals = cross / np.where(dbl > 0, dbl, 1.0)[:, None]
    cen = tri.mean(axis=1)
    return cen, normals, area


def closest_scan_points(scan_v, scan_f, query_v):
    """Closest point on scan mesh to each query vertex (trimesh proximity)."""
    mesh = trimesh.Trimesh(scan_v, scan_f, process=False)
    prox = trimesh.proximity.ProximityQuery(mesh)
    closest, dist, _ = prox.on_surface(query_v)
    return closest, dist


def snap_surface(tv, tf, scan_v, scan_f, max_dist=0.3, max_turn=60.0, max_rounds=20):
    """Snap surface vertices onto scan points where close enough.

    Returns (snapped_vertices, faces, rounds_run, n_snapped_total, folded_faces).
    """
    tv = tv.copy()
    turn_rad = np.radians(max_turn)
    n_snapped_total = 0
    folded_faces = 0

    for rnd in range(max_rounds):
        closest, dist = closest_scan_points(scan_v, scan_f, tv)
        sel = dist < max_dist
        if not sel.any():
            break
        n_snapped = int(sel.sum())
        n_snapped_total += n_snapped

        # Candidate new positions
        new_pos = closest[sel]

        # Check triangle turns: for each face touching a snapped vertex,
        # compute angle before/after; reject if > max_turn
        faces_with_sel = np.unique(tf[np.any(sel[tf], axis=1)])
        reject_vertices = set()

        for fi in faces_with_sel:
            face = tf[fi]
            verts_in_face = face[sel[face]]
            if len(verts_in_face) == 0:
                continue
            # Current face normal
            tri_old = tv[face]
            n_old = np.cross(tri_old[1] - tri_old[0], tri_old[2] - tri_old[0])
            n_old = n_old / np.linalg.norm(n_old)

            # Tentative new normal
            tri_new = np.array([
                new_pos[v] if sel[v] else tv[v] for v in face
            ])
            n_new = np.cross(tri_new[1] - tri_new[0], tri_new[2] - tri_new[0])
            n_new = n_new / np.linalg.norm(n_new)

            cos_ang = float(np.dot(n_old, n_new))
            cos_ang = max(-1.0, min(1.0, cos_ang))
            ang = np.arccos(cos_ang)

            if ang > turn_rad:
                for v in verts_in_face:
                    reject_vertices.add(int(v))

        # Apply snaps only to non-rejected vertices
        apply_mask = sel.copy()
        for v in reject_vertices:
            apply_mask[v] = False
        folded_faces += len(reject_vertices)

        tv[apply_mask] = closest[apply_mask]

        if int(apply_mask.sum()) == 0:
            break

    return tv, tf, rnd + 1, n_snapped_total, folded_faces


def find_data_bbox(wn_memmap, shape, coarse_factor=COARSE_FACTOR):
    """Find the bounding box of inside voxels using numpy striding.

    Takes a strided view (every coarse_factor-th voxel) — no RAM copy — then
    finds the bbox of True voxels and expands to fine resolution.

    Returns (x_lo, x_hi, y_lo, y_hi, z_lo, z_hi) in voxel indices, expanded
    by a margin of coarse_factor voxels on each side.
    """
    nx, ny, nz = shape
    # Strided view: every coarse_factor-th voxel (no memory copy)
    coarse = wn_memmap[::coarse_factor, ::coarse_factor, ::coarse_factor] > 0
    # Find bbox of True voxels
    idx = np.argwhere(coarse)
    if len(idx) == 0:
        return None
    c_lo = idx.min(axis=0)
    c_hi = idx.max(axis=0)
    # Expand to fine resolution with margin
    margin = coarse_factor
    x_lo = max(0, int(c_lo[0]) * coarse_factor - margin)
    x_hi = min(nx, int(c_hi[0] + 1) * coarse_factor + margin)
    y_lo = max(0, int(c_lo[1]) * coarse_factor - margin)
    y_hi = min(ny, int(c_hi[1] + 1) * coarse_factor + margin)
    z_lo = max(0, int(c_lo[2]) * coarse_factor - margin)
    z_hi = min(nz, int(c_hi[2] + 1) * coarse_factor + margin)
    return (x_lo, x_hi, y_lo, y_hi, z_lo, z_hi)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--occupancy", type=Path, required=True,
                    help="Path to occupancy-grid.npy (private)")
    ap.add_argument("--grid-json", type=Path, required=True,
                    help="Path to occupancy-grid.json")
    ap.add_argument("--intake-record", type=Path, required=True,
                    help="Step 0 intake-record.json")
    scan_argument(ap)
    ap.add_argument("--params-dir", type=Path, required=True,
                    help="Directory for committed parameter JSONs")
    ap.add_argument("--out-dir", type=Path, required=True,
                    help="Private output directory (git-ignored work/)")
    ap.add_argument("--surface-dir", type=Path, required=True,
                    help="Directory for committed surface JSONs (docs/)")
    ap.add_argument("--snap", action="store_true",
                    help="Run snap-to-scan (T1s) after marching cubes")
    args = ap.parse_args()

    occupancy_path: Path = args.occupancy.resolve()
    grid_json_path: Path = args.grid_json.resolve()
    intake_path: Path = args.intake_record.resolve()
    scan: Path = args.scan.resolve()
    params_dir: Path = args.params_dir.resolve()
    out_dir: Path = args.out_dir.resolve()
    surface_dir: Path = args.surface_dir.resolve()
    do_snap = args.snap
    require_files(occupancy=occupancy_path, grid_json=grid_json_path,
                  intake_record=intake_path, scan=scan)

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
    grid = json.loads(grid_json_path.read_text())
    print(f"Gates OK: scan SHA-256 {got}")

    params_dir.mkdir(parents=True, exist_ok=True)
    out_dir.mkdir(parents=True, exist_ok=True, mode=0o700)
    surface_dir.mkdir(parents=True, exist_ok=True)

    t0 = time.time()

    # --- Load occupancy grid as memmap -------------------------------------
    shape = tuple(grid["shape"])
    pitch = float(grid["pitch_mm"])
    x0, y0, z0 = float(grid["x0"]), float(grid["y0"]), float(grid["z0"])
    wn = np.load(occupancy_path, mmap_mode="r")  # shape (nx, ny, nz), x,y,z order
    print(f"Loaded occupancy grid (memmap): {shape} at {pitch} mm pitch")

    # --- Find data bounding box (coarse downsample) -------------------------
    print("Computing data bounding box (coarse downsample)...", flush=True)
    bbox = find_data_bbox(wn, shape)
    if bbox is None:
        raise SystemExit("No inside voxels found in occupancy grid")
    x_lo, x_hi, y_lo, y_hi, z_lo, z_hi = bbox
    sub_nx = x_hi - x_lo
    sub_ny = y_hi - y_lo
    sub_nz = z_hi - z_lo
    print(f"Data sub-volume: {sub_nx} x {sub_ny} x {sub_nz} voxels "
          f"(x [{x_lo},{x_hi}), y [{y_lo},{y_hi}), z [{z_lo},{z_hi})")

    # --- Extract sub-volume, downsample for marching cubes ------------------
    pad = 1
    xl = max(0, x_lo - pad)
    xh = min(shape[0], x_hi + pad)
    yl = max(0, y_lo - pad)
    yh = min(shape[1], y_hi + pad)
    zl = max(0, z_lo - pad)
    zh = min(shape[2], z_hi + pad)

    print(f"Extracting sub-volume [{xl}:{xh}, {yl}:{yh}, {zl}:{zh}]...", flush=True)
    vol = np.asarray(wn[xl:xh, yl:yh, zl:zh], dtype=np.float32)

    # Downsample by MC_DOWNSAMPLE in each dimension using max pooling
    # (preserves inside regions in the signed-distance field)
    if MC_DOWNSAMPLE > 1:
        ds = MC_DOWNSAMPLE
        sx, sy, sz = vol.shape
        # Trim to multiple of ds
        tx, ty, tz = sx // ds, sy // ds, sz // ds
        vol = vol[:tx * ds, :ty * ds, :tz * ds]
        vol = vol.reshape(tx, ds, ty, ds, tz, ds).max(axis=(1, 3, 5))
        eff_pitch = pitch * ds
        print(f"Downsampled {ds}x: {vol.shape} voxels at {eff_pitch:.2f} mm effective pitch")
    else:
        eff_pitch = pitch

    # Pad so iso-surface closes on grid boundary
    vol = np.pad(vol, 1, mode="constant", constant_values=0.0)

    # --- Marching cubes at iso-level 0.5 ------------------------------------
    print("Running marching cubes at level 0.5...", flush=True)
    verts, faces, _, _ = marching_cubes(
        vol, level=0.5, spacing=(eff_pitch, eff_pitch, eff_pitch), allow_degenerate=False
    )
    # Shift to world coordinates: sub-volume origin + padding offset
    # Padded array index (0,0,0) = downsampled index (-1,-1,-1) =
    #   original grid index (xl-ds, yl-ds, zl-ds) =
    #   world position (x0 + (xl-ds)*pitch, ...)
    # Marching cubes vertices are at index * eff_pitch from array origin.
    ds = MC_DOWNSAMPLE
    world_origin = np.array([x0, y0, z0]) + pitch * (np.array([xl, yl, zl]) - ds)
    verts += world_origin

    mesh = trimesh.Trimesh(verts, faces, process=True)
    parts = mesh.split(only_watertight=False)
    parts = sorted(parts, key=lambda m: -abs(m.volume))
    body = parts[0]
    if body.volume < 0:
        body.invert()
    trimesh.repair.fix_normals(body)

    n_discarded = len(parts) - 1
    discarded = [
        {"triangles": int(len(p.faces)), "volume_mm3": round(float(abs(p.volume)), 3)}
        for p in parts[1:21]
    ]

    # --- Surface summary -----------------------------------------------------
    edges = body.edges_sorted
    _, counts = np.unique(edges, axis=0, return_counts=True)
    edge_hist = {str(int(k)): int(v) for k, v in zip(*np.unique(counts, return_counts=True))}

    summary = {
        "schema": "k33-cad-twin-t1-surface/1",
        "method": (
            "skimage marching_cubes at stored-value 0.5 (negative signed "
            "distance, positive = inside) on occupancy grid sub-volume; "
            "largest connected component kept; consistent outward winding. "
            f"Grid cropped to data bounding box and downsampled {MC_DOWNSAMPLE}x "
            "for memory efficiency."
        ),
        "pitch_mm": pitch,
        "effective_pitch_mm": eff_pitch,
        "mc_downsample": MC_DOWNSAMPLE,
        "grid_shape": list(shape),
        "grid_origin": [x0, y0, z0],
        "sub_volume_voxels": [xl, xh, yl, yh, zl, zh],
        "sub_volume_shape": [xh - xl, yh - yl, zh - zl],
        "iso_level": 0.5,
        "triangles": int(len(body.faces)),
        "vertices": int(len(body.vertices)),
        "watertight": bool(body.is_watertight),
        "winding_consistent": bool(body.is_winding_consistent),
        "edge_use_histogram": edge_hist,
        "euler_number": int(body.euler_number),
        "genus": int(round(1 - body.euler_number / 2)),
        "volume_mm3": round(float(body.volume), 1),
        "area_mm2": round(float(body.area), 1),
        "bounds": np.round(body.bounds, 3).tolist(),
        "discarded_components": discarded,
        "discarded_component_count": n_discarded,
        "seconds": round(time.time() - t0, 1),
        "scan_sha256": SCAN_SHA256,
        "occupancy_sha256": hashlib.sha256(occupancy_path.read_bytes()).hexdigest(),
    }

    # --- Export private surface ---------------------------------------------
    t1_ply = out_dir / "t1-reference-surface.ply"
    t1_stl = out_dir / "t1-reference-surface.stl"
    body.export(t1_ply)
    body.export(t1_stl)
    print(f"T1 surface exported: {len(body.faces):,} triangles, {len(body.vertices):,} vertices")
    print(f"  Watertight: {body.is_watertight}, Winding consistent: {body.is_winding_consistent}")
    print(f"  Volume: {body.volume:.1f} mm³, Genus: {summary['genus']}")
    print(f"  Discarded components: {n_discarded}")

    # --- Optional snap-to-scan (T1s) -----------------------------------------
    snap_summary = None
    if do_snap:
        print("\nRunning snap-to-scan (T1s)...", flush=True)
        scan_mesh = trimesh.load(scan, process=False, force="mesh")
        scan_v = np.asarray(scan_mesh.vertices, dtype=np.float64)
        scan_f = np.asarray(scan_mesh.faces, dtype=np.int64)

        tv_snapped, tf_snapped, rounds, n_snapped, folded = snap_surface(
            np.asarray(body.vertices), np.asarray(body.faces),
            scan_v, scan_f,
            max_dist=SNAP_DISTANCE_MM, max_turn=SNAP_MAX_TURN_DEG,
            max_rounds=SNAP_MAX_ROUNDS,
        )
        snapped_mesh = trimesh.Trimesh(tv_snapped, tf_snapped, process=False)
        try:
            trimesh.repair.fix_normals(snapped_mesh)
        except Exception:
            pass

        t1s_ply = out_dir / "t1s-snapped-surface.ply"
        snapped_mesh.export(t1s_ply)

        snap_summary = {
            "schema": "k33-cad-twin-t1s-snap/1",
            "max_distance_mm": SNAP_DISTANCE_MM,
            "max_turn_deg": SNAP_MAX_TURN_DEG,
            "max_rounds": SNAP_MAX_ROUNDS,
            "rounds_run": rounds,
            "vertices_snapped": n_snapped,
            "folded_faces_rejected": folded,
            "t1s_triangles": int(len(snapped_mesh.faces)),
            "t1s_watertight": bool(snapped_mesh.is_watertight),
            "t1s_volume_mm3": round(float(snapped_mesh.volume), 1),
        }
        snap_path = params_dir / "t1s-snap-summary.json"
        snap_path.write_text(json.dumps(snap_summary, indent=2) + "\n")
        print(f"T1s snapped: {n_snapped} vertices moved, {rounds} rounds, {folded} faces rejected")
        print(f"T1s exported: {len(snapped_mesh.faces):,} triangles")

    # --- Write summaries -----------------------------------------------------
    t1_path = params_dir / "t1-surface-summary.json"
    t1_path.write_text(json.dumps(summary, indent=2) + "\n")
    docs_t1_path = surface_dir / "t1-surface-summary.json"
    docs_t1_path.write_text(json.dumps(summary, indent=2) + "\n")

    if snap_summary:
        docs_snap_path = surface_dir / "t1s-snap-summary.json"
        docs_snap_path.write_text(json.dumps(snap_summary, indent=2) + "\n")

    print(f"\n=== Step 2 complete ===")
    print(f"T1: {summary['triangles']:,} triangles, watertight={summary['watertight']}, genus={summary['genus']}")
    print(f"Volume: {summary['volume_mm3']:.1f} mm³")
    print(f"Seconds: {summary['seconds']}")
    if snap_summary:
        print(f"T1s: {snap_summary['t1s_triangles']:,} triangles, {snap_summary['vertices_snapped']} vertices snapped")


if __name__ == "__main__":
    main()
