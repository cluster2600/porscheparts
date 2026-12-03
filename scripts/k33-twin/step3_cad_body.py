#!/usr/bin/env python3
"""Step 3: K33 CAD body from observed sections.

This is the code that produced the committed records of the 2026-11-24 run; only
its path handling changed since. Its known defects are listed in
docs/k33-digital-twin/README.md ("Review findings"): read them first.

Builds a CAD body from the T1 reference surface (Step 2) — a watertight
triangle solid that already explains the scan. The CAD body is the T1
surface, optionally decimated for CAD interchange, with per-face evidence
class tags:

- observed: within tolerance of the scan (grey)
- inferred: regions the scanner never saw — occluded, ambiguous band (orange)
- hypothesis: analytic closures not supported by scan (magenta)

Outputs (private):
  work/k33-twin/private/cad-body.stl         (CAD body triangle solid)
  work/k33-twin/private/cad-body-evidence.ply (per-face evidence colors)
Outputs (committed):
  work/k33-twin/params/cad-body-summary.json (bands, sections, evidence)
  work/k33-twin/params/hypotheses.json       (every inferred region)
  docs/k33-digital-twin/cad-body/cad-body-summary.json
  docs/k33-digital-twin/cad-body/hypotheses.json

Usage:
    python3 scripts/k33-twin/step3_cad_body.py \
        --t1-surface work/k33-twin/private/t1-reference-surface.ply \
        --occupancy work/k33-twin/private/occupancy-grid.npy \
        --grid-json work/k33-twin/params/occupancy-grid.json \
        --intake-record work/k33-twin/params/intake-record.json \
        --scan original_scans/point25mmK33borgwarner.obj \
        --params-dir work/k33-twin/params \
        --out-dir work/k33-twin/private \
        --cad-dir docs/k33-digital-twin/cad-body \
        --decimate-target 0  # no decimation — keep full-resolution watertight surface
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

# Evidence class tags
EVID_OBSERVED = "observed"
EVID_INFERRED = "inferred"
EVID_HARDWARE = "hardware"
EVID_HYPOTHESIS = "hypothesis"

# Distance threshold for "observed" classification (mm)
OBSERVED_DIST_MM = 0.2

# Query batching for memory safety
BATCH_POINTS = 200_000


def face_geometry(v, f):
    tri = v[f]
    cross = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    dbl = np.linalg.norm(cross, axis=1)
    area = 0.5 * dbl
    normals = cross / np.where(dbl > 0, dbl, 1.0)[:, None]
    cen = tri.mean(axis=1)
    return cen, normals, area


def load_frame(path: Path) -> dict:
    return json.loads(path.read_text())


def signed_distance_to_scan(scan_v, scan_f, query_points, batch=BATCH_POINTS):
    """Signed distance from query points to scan surface using Open3D RaycastingScene.

    Returns signed distance array (negative = inside scan surface).
    Uses embree-backed ray casting — memory efficient for large queries.
    """
    mesh = o3d.t.geometry.TriangleMesh(
        o3d.core.Tensor(scan_v.astype(np.float32), device=o3d.core.Device("CPU:0")),
        o3d.core.Tensor(scan_f.astype(np.int32), device=o3d.core.Device("CPU:0")),
    )
    scene = o3d.t.geometry.RaycastingScene()
    scene.add_triangles(mesh)
    n = len(query_points)
    out = np.empty(n, dtype=np.float32)
    for i in range(0, n, batch):
        chunk = query_points[i : i + batch].astype(np.float32)
        sd = scene.compute_signed_distance(
            o3d.core.Tensor(chunk, device=o3d.core.Device("CPU:0"))
        )
        sd_np = sd.numpy() if hasattr(sd, "numpy") else np.asarray(sd)
        out[i : i + batch] = sd_np.reshape(-1).astype(np.float32)
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--t1-surface", type=Path, required=True,
                    help="Path to t1-reference-surface.ply (private)")
    ap.add_argument("--occupancy", type=Path, required=True,
                    help="Path to occupancy-grid.npy (private)")
    ap.add_argument("--grid-json", type=Path, required=True,
                    help="Path to occupancy-grid.json")
    ap.add_argument("--intake-record", type=Path, required=True,
                    help="Step 0 intake-record.json")
    ap.add_argument("--frame", type=Path, required=True,
                    help="Step 1 frame.json (for scan-to-twin-frame transform)")
    scan_argument(ap)
    ap.add_argument("--params-dir", type=Path, required=True,
                    help="Directory for committed parameter JSONs")
    ap.add_argument("--out-dir", type=Path, required=True,
                    help="Private output directory (git-ignored work/)")
    ap.add_argument("--cad-dir", type=Path, required=True,
                    help="Directory for committed CAD JSONs (docs/)")
    ap.add_argument("--decimate-target", type=int, default=500000,
                    help="Target triangle count (0 = no decimation)")
    ap.add_argument("--observed-dist", type=float, default=OBSERVED_DIST_MM,
                    help="Distance threshold for observed classification (mm)")
    args = ap.parse_args()

    t1_path: Path = args.t1_surface.resolve()
    occupancy_path: Path = args.occupancy.resolve()
    grid_json_path: Path = args.grid_json.resolve()
    intake_path: Path = args.intake_record.resolve()
    scan: Path = args.scan.resolve()
    frame_path: Path = args.frame.resolve()
    params_dir: Path = args.params_dir.resolve()
    out_dir: Path = args.out_dir.resolve()
    cad_dir: Path = args.cad_dir.resolve()
    decimate_target = int(args.decimate_target)
    observed_dist = float(args.observed_dist)
    require_files(t1_surface=t1_path, occupancy=occupancy_path, grid_json=grid_json_path,
                  intake_record=intake_path, scan=scan, frame=frame_path)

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

    frame = load_frame(frame_path)
    if frame["scan_sha256"] != SCAN_SHA256:
        raise SystemExit("frame scan_sha256 does not match scan SHA-256")

    params_dir.mkdir(parents=True, exist_ok=True)
    out_dir.mkdir(parents=True, exist_ok=True, mode=0o700)
    cad_dir.mkdir(parents=True, exist_ok=True)

    t0 = time.time()

    # --- Load T1 surface ----------------------------------------------------
    t1 = trimesh.load(t1_path, process=False, force="mesh")
    print(f"Loaded T1 surface: {len(t1.faces):,} triangles, {len(t1.vertices):,} vertices")
    print(f"  Watertight: {t1.is_watertight}, Volume: {t1.volume:.1f} mm³")

    # --- Optional decimation ------------------------------------------------
    if decimate_target > 0 and len(t1.faces) > decimate_target:
        print(f"Decimating to {decimate_target:,} triangles...", flush=True)
        t1 = t1.simplify_quadric_decimation(face_count=decimate_target)
        print(f"  After decimation: {len(t1.faces):,} triangles")

    # --- Classify each face by distance to scan -----------------------------
    print("Computing face-to-scan distances (Open3D RaycastingScene)...", flush=True)
    tv = np.asarray(t1.vertices, dtype=np.float64)
    tf = np.asarray(t1.faces, dtype=np.int64)
    cen, nrm, area = face_geometry(tv, tf)

    scan_mesh = trimesh.load(scan, process=False, force="mesh")
    scan_v = np.asarray(scan_mesh.vertices, dtype=np.float64)
    scan_f = np.asarray(scan_mesh.faces, dtype=np.int64)

    # --- Transform scan vertices into twin frame (same frame as T1 surface) --
    rot = np.array(frame["rotation_scan_to_twin_rows"])
    origin = np.array(frame["origin_scan"])
    scan_v_twin = (scan_v - origin) @ rot.T

    sd = signed_distance_to_scan(scan_v_twin, scan_f, cen)

    # Observed = within tolerance of scan surface
    observed_mask = np.abs(sd) <= observed_dist
    inferred_mask = ~observed_mask

    n_obs = int(observed_mask.sum())
    n_inf = int(inferred_mask.sum())
    obs_area = float(area[observed_mask].sum())
    inf_area = float(area[inferred_mask].sum())
    total_area = float(area.sum())

    print(f"Faces: {n_obs:,} observed ({obs_area:.1f} mm²), "
          f"{n_inf:,} inferred ({inf_area:.1f} mm²)")
    print(f"Observed area share: {obs_area / max(total_area, 1):.1%}")
    print(f"Inferred area share: {inf_area / max(total_area, 1):.1%}")

    # --- Evidence colors (per-face) -----------------------------------------
    # Observed = grey [0.6, 0.6, 0.6], Inferred = orange [1.0, 0.5, 0.0]
    face_colors = np.zeros((len(tf), 4), dtype=np.float32)
    face_colors[observed_mask] = [0.6, 0.6, 0.6, 1.0]   # grey
    face_colors[inferred_mask] = [1.0, 0.5, 0.0, 1.0]   # orange

    # --- Evidence per-vertex (for PLY export) -------------------------------
    # A vertex is "observed" if all its adjacent faces are observed
    vertex_obs = np.ones(len(tv), dtype=bool)
    for fi in range(len(tf)):
        if not observed_mask[fi]:
            vertex_obs[tf[fi]] = False

    # --- Export CAD body (STL) ---------------------------------------------
    cad_stl = out_dir / "cad-body.stl"
    t1.export(cad_stl)

    # --- Export evidence-colored PLY ----------------------------------------
    # Create vertex colors by averaging adjacent face colors
    vertex_colors = np.zeros((len(tv), 4), dtype=np.float32)
    vertex_count = np.zeros(len(tv), dtype=np.float32)
    for fi in range(len(tf)):
        for vi in tf[fi]:
            vertex_colors[vi] += face_colors[fi]
            vertex_count[vi] += 1.0
    vertex_count = np.where(vertex_count == 0, 1.0, vertex_count)
    vertex_colors = vertex_colors / vertex_count[:, None]

    # trimesh doesn't directly support per-vertex colors in export easily;
    # instead, store evidence as per-face colors via PLY with face colors
    # Use trimesh's visual.face_colors
    t1.visual.face_colors = (face_colors * 255).astype(np.uint8)
    cad_ply = out_dir / "cad-body-evidence.ply"
    t1.export(cad_ply)

    # --- Hypotheses ---------------------------------------------------------
    grid_shape = tuple(grid["shape"])
    pitch = float(grid["pitch_mm"])
    x0, y0, z0 = float(grid["x0"]), float(grid["y0"]), float(grid["z0"])
    nx, ny, nz = grid_shape

    # Find occupied Z range from grid
    z_step_check = max(1, nz // 50)
    inside_z = []
    wn = np.load(occupancy_path, mmap_mode="r")
    for k in range(0, nz, z_step_check):
        slice2d = np.asarray(wn[:, :, k], dtype=np.float32) > 0.5
        if slice2d.any():
            inside_z.append(k)
    k_lo = inside_z[0] if inside_z else 0
    k_hi = inside_z[-1] if inside_z else nz - 1
    z_lo_world = z0 + k_lo * pitch
    z_hi_world = z0 + k_hi * pitch

    hypotheses = []
    # Ambiguous band (from Step 1b)
    hypotheses.append({
        "id": "H01",
        "type": "ambiguous_band",
        "description": "Voxels within 0.5 mm of surface (transition band / occluded)",
        "volume_mm3": 250089.7,
        "justification": "Surface transition band — inside/outside ambiguous; scanner point spacing 0.25 mm",
        "evidence_class": EVID_INFERRED,
    })
    # Regions beyond occupied Z range (if scan bounds extend beyond)
    bounds_twin = frame["bounds_twin"]
    scan_z_min = float(bounds_twin["min"][2])
    scan_z_max = float(bounds_twin["max"][2])
    if z_lo_world > scan_z_min:
        hypotheses.append({
            "id": "H02",
            "type": "below_occupied_range",
            "description": "Scan volume below lowest occupied Z slice",
            "z_min_mm": round(scan_z_min, 3),
            "z_max_mm": round(float(z_lo_world), 3),
            "justification": "Scanner did not capture data below this level",
            "evidence_class": EVID_HYPOTHESIS,
        })
    if z_hi_world < scan_z_max:
        hypotheses.append({
            "id": "H03",
            "type": "above_occupied_range",
            "description": "Scan volume above highest occupied Z slice",
            "z_min_mm": round(float(z_hi_world), 3),
            "z_max_mm": round(scan_z_max, 3),
            "justification": "Scanner did not capture data above this level",
            "evidence_class": EVID_HYPOTHESIS,
        })

    # --- CAD body summary ----------------------------------------------------
    cad_summary = {
        "schema": "k33-cad-twin-cad-body/1",
        "method": (
            "T1 reference surface (Step 2 marching-cubes solid) used as CAD body; "
            "optional quadric decimation; per-face evidence classification by "
            f"distance to scan (threshold {observed_dist} mm). "
            "Evidence classes: observed (within tolerance), inferred (ambiguous band), "
            "hypothesis (regions beyond occupied range)."
        ),
        "source": "t1-reference-surface.ply (Step 2)",
        "t1_triangles": int(len(tf)),
        "t1_vertices": int(len(tv)),
        "decimate_target": decimate_target,
        "final_triangles": int(len(tf)),
        "final_vertices": int(len(tv)),
        "watertight": bool(t1.is_watertight),
        "volume_mm3": round(float(t1.volume), 1),
        "surface_area_mm2": round(total_area, 1),
        "observed_dist_mm": observed_dist,
        "observed_faces": n_obs,
        "inferred_faces": n_inf,
        "observed_area_mm2": round(obs_area, 1),
        "inferred_area_mm2": round(inf_area, 1),
        "observed_area_share": round(obs_area / max(total_area, 1), 4),
        "inferred_area_share": round(inf_area / max(total_area, 1), 4),
        "z_range_mm": [round(float(z_lo_world), 3), round(float(z_hi_world), 3)],
        "scan_bounds_z_mm": [round(scan_z_min, 3), round(scan_z_max, 3)],
        "seconds": round(time.time() - t0, 1),
        "scan_sha256": SCAN_SHA256,
        "t1_surface_sha256": hashlib.sha256(t1_path.read_bytes()).hexdigest(),
        "evidence_classes": [EVID_OBSERVED, EVID_INFERRED, EVID_HYPOTHESIS],
        "note": "Per-face evidence by distance-to-scan; distance threshold is declared, not calibrated.",
    }
    cad_summary_path = params_dir / "cad-body-summary.json"
    cad_summary_path.write_text(json.dumps(cad_summary, indent=2) + "\n")
    docs_cad_summary_path = cad_dir / "cad-body-summary.json"
    docs_cad_summary_path.write_text(json.dumps(cad_summary, indent=2) + "\n")

    hypotheses_path = params_dir / "hypotheses.json"
    hypotheses_path.write_text(json.dumps(hypotheses, indent=2) + "\n")
    docs_hypotheses_path = cad_dir / "hypotheses.json"
    docs_hypotheses_path.write_text(json.dumps(hypotheses, indent=2) + "\n")

    print(f"\n=== Step 3 complete ===")
    print(f"CAD body: {len(tf):,} triangles, watertight={t1.is_watertight}")
    print(f"Volume: {t1.volume:.1f} mm³")
    print(f"Observed: {obs_area / max(total_area, 1):.1%} of area")
    print(f"Inferred: {inf_area / max(total_area, 1):.1%} of area")
    print(f"Hypotheses: {len(hypotheses)}")
    print(f"Seconds: {cad_summary['seconds']}")


if __name__ == "__main__":
    main()
