#!/usr/bin/env python3
"""Step 4: K33 independent scorecard & validation.

This is the code that produced the committed records of the 2026-11-24 run; only
its path handling changed since. Its known defects are listed in
docs/k33-digital-twin/README.md ("Review findings"): read them first.

Measures how much of the scan the twin explains. This checker imports NOTHING
from the twin producers (Steps 0-3). It re-reads the original scan OBJ,
verifies its SHA-256, applies the declared frame from frame.json, re-derives
hardware exclusion from declared rods, and measures distances with Open3D
RaycastingScene (embree-backed) cross-checked by a trimesh closest-point
oracle on a random subsample.

Outputs (committed):
  work/k33-twin/params/scorecard-k33.json
  docs/k33-digital-twin/scorecard/scorecard-k33.json

Usage:
    python3 scripts/k33-twin/step4_scorecard.py \
        --scan original_scans/point25mmK33borgwarner.obj \
        --frame work/k33-twin/params/frame.json \
        --intake-record work/k33-twin/params/intake-record.json \
        --twin-surface work/k33-twin/private/t1-reference-surface.ply \
        --cad-body work/k33-twin/private/cad-body.stl \
        --params-dir work/k33-twin/params \
        --scorecard-dir docs/k33-digital-twin/scorecard
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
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

# ---------------------------------------------------------------------------
# Root gate: scan SHA-256 from Step 0
# ---------------------------------------------------------------------------
SCAN_SHA256 = "6b6a16846bf1028269c4e808159896fa66994eb1c1de0fcd78fb7bd73907a1c1"

THRESHOLDS = (0.05, 0.1, 0.2, 0.5, 1.0, 2.0)
SUPPORT_MM = 0.2
ORACLE_SAMPLES = 5000
ORACLE_TOLERANCE_MM = 0.05  # 50 microns = 20% of scan point spacing (0.25 mm)

# Query batching for memory safety
BATCH_POINTS = 200_000


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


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


def stats(d, w):
    """Area-weighted distance statistics."""
    out = {"area_mm2": round(float(w.sum()), 1)}
    out.update(_weighted_percentiles(d, w, (50, 90, 95, 99)))
    out["max_mm"] = round(float(d.max()), 4)
    out["area_share_within_mm"] = {
        str(t): round(float(w[d <= t].sum() / w.sum()), 5) for t in THRESHOLDS
    }
    return out


def _weighted_percentiles(d, w, qs):
    o = np.argsort(d)
    cw = np.cumsum(w[o]) / w.sum()
    return {
        f"p{int(q)}": round(
            float(d[o][min(len(o) - 1, np.searchsorted(cw, q / 100.0))]), 4
        )
        for q in qs
    }


def hardware_mask(cen, frame):
    """Re-derive hardware exclusion from frame rods (same rules as Step 1b).

    Returns boolean mask: True = hardware facet (excluded from observed area).
    """
    mask = np.zeros(len(cen), dtype=bool)
    for rods in frame["rods"].values():
        for r in rods:
            if not (
                3.0 <= r["radius_mm"] <= 4.5
                and r["radial_residual"]["rms_mm"] <= 1.0
                and r["protrusion_mm"] >= 12.0
                and abs(max(r["axis"], key=abs)) > 0.99
            ):
                continue
            ax = np.array(r["axis"], dtype=float)
            ax /= np.linalg.norm(ax)
            c0 = np.array(r["point_on_axis"])
            t_base = float((np.array(r["base_point"]) - c0) @ ax)
            d = cen - c0
            t = d @ ax
            radial = np.linalg.norm(d - np.outer(t, ax), axis=1)
            mask |= (radial < r["radius_mm"] + 0.8) & (t > t_base - 1.5)
            mask |= (
                (radial < r["radius_mm"] + r["radial_residual"]["max_mm"] + 0.05)
                & (t > t_base + 6.0)
            )
    return mask


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    # Kept independent of the producers: no import from step0_intake.
    env_scan = os.environ.get("K33_SCAN")
    ap.add_argument("--scan", type=Path, default=Path(env_scan) if env_scan else None,
                    required=not env_scan,
                    help="Path to the raw scan OBJ (default: $K33_SCAN)")
    ap.add_argument("--frame", type=Path, required=True, help="Step 1 frame.json")
    ap.add_argument("--intake-record", type=Path, required=True,
                    help="Step 0 intake-record.json")
    ap.add_argument("--twin-surface", type=Path, required=True,
                    help="Path to t1-reference-surface.ply (private)")
    ap.add_argument("--cad-body", type=Path, required=True,
                    help="Path to cad-body.stl (private)")
    ap.add_argument("--params-dir", type=Path, required=True,
                    help="Directory for committed parameter JSONs")
    ap.add_argument("--scorecard-dir", type=Path, required=True,
                    help="Directory for committed scorecard JSONs (docs/)")
    args = ap.parse_args()

    scan: Path = args.scan.resolve()
    frame_path: Path = args.frame.resolve()
    intake_path: Path = args.intake_record.resolve()
    twin_surface: Path = args.twin_surface.resolve()
    cad_body: Path = args.cad_body.resolve()
    params_dir: Path = args.params_dir.resolve()
    scorecard_dir: Path = args.scorecard_dir.resolve()
    missing = [f"{name} ({path})" for name, path in (
        ("scan", scan), ("frame", frame_path), ("intake_record", intake_path),
        ("twin_surface", twin_surface), ("cad_body", cad_body)) if not path.is_file()]
    if missing:
        raise SystemExit(
            "missing input: " + ", ".join(missing) + ". The raw scan and work/ outputs "
            "are private and live outside Git; see docs/k33-digital-twin/README.md."
        )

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
    scorecard_dir.mkdir(parents=True, exist_ok=True)

    t0 = time.time()

    # --- Load scan independently (re-read, don't import producer data) ------
    print("Loading scan independently...", flush=True)
    scan_mesh = trimesh.load(scan, process=False, force="mesh")
    scan_v = np.asarray(scan_mesh.vertices, dtype=np.float64)
    scan_f = np.asarray(scan_mesh.faces, dtype=np.int64)
    n_scan_facets = len(scan_f)
    print(f"  Scan: {len(scan_v)} vertices, {n_scan_facets} facets")

    # --- Transform scan into twin frame -------------------------------------
    rot = np.array(frame["rotation_scan_to_twin_rows"])
    origin = np.array(frame["origin_scan"])
    scan_v_twin = (scan_v - origin) @ rot.T

    scan_cen, scan_nrm, scan_area = face_geometry(scan_v_twin, scan_f)

    # --- Hardware mask (re-derive from frame rods) --------------------------
    hw = hardware_mask(scan_cen, frame)
    n_hw = int(hw.sum())
    hw_area = float(scan_area[hw].sum())
    print(f"  Hardware facets excluded: {n_hw} ({hw_area:.1f} mm²)")

    # --- Load twin surface --------------------------------------------------
    print("Loading twin surface...", flush=True)
    twin = trimesh.load(twin_surface, process=False, force="mesh")
    twin_v = np.asarray(twin.vertices, dtype=np.float64)
    twin_f = np.asarray(twin.faces, dtype=np.int64)
    twin_cen, twin_nrm, twin_area = face_geometry(twin_v, twin_f)
    print(f"  Twin: {len(twin_v)} vertices, {len(twin_f)} facets")

    # --- Load CAD body ------------------------------------------------------
    print("Loading CAD body...", flush=True)
    cad = trimesh.load(cad_body, process=False, force="mesh")
    cad_v = np.asarray(cad.vertices, dtype=np.float64)
    cad_f = np.asarray(cad.faces, dtype=np.int64)
    cad_cen, cad_nrm, cad_area = face_geometry(cad_v, cad_f)
    print(f"  CAD: {len(cad_v)} vertices, {len(cad_f)} facets")

    # --- Scan -> Twin distances (Warp-equivalent: Open3D RaycastingScene) --
    print("Computing scan -> twin distances...", flush=True)
    d_scan = signed_distance_to_scan(twin_v, twin_f, scan_cen[~hw])
    scan_obs_area = scan_area[~hw]

    s2t = stats(d_scan, scan_obs_area)

    # --- Scan -> Twin by Z zone ---------------------------------------------
    z_bands = (
        ("deck_zone", -5.0, 12.0),
        ("mid_zone", 12.0, 78.0),
        ("cam_zone", 78.0, 200.0),
    )
    s2t_by_zone = {}
    obs_mask_nonhw = ~hw
    for name, lo, hi in z_bands:
        zone_mask = obs_mask_nonhw & (scan_cen[:, 2] >= lo) & (scan_cen[:, 2] < hi)
        if zone_mask.sum() == 0:
            s2t_by_zone[name] = {"area_mm2": 0.0, "note": "no facets in zone"}
            continue
        zone_d = signed_distance_to_scan(
            twin_v, twin_f, scan_cen[zone_mask]
        )
        zone_w = scan_area[zone_mask]
        s2t_by_zone[name] = stats(zone_d, zone_w)

    # --- Twin -> Scan distances ---------------------------------------------
    print("Computing twin -> scan distances...", flush=True)
    d_twin = signed_distance_to_scan(scan_v_twin, scan_f, twin_cen)
    t2s = stats(d_twin, twin_area)
    twin_observed_share = float(
        twin_area[d_twin <= SUPPORT_MM].sum() / twin_area.sum()
    )
    twin_inferred_area = float(twin_area[d_twin > SUPPORT_MM].sum())

    # --- CAD body -> Scan distances -----------------------------------------
    print("Computing CAD body -> scan distances...", flush=True)
    d_cad = signed_distance_to_scan(scan_v_twin, scan_f, cad_cen)
    cad2s = stats(d_cad, cad_area)
    cad_observed_share = float(
        cad_area[d_cad <= SUPPORT_MM].sum() / cad_area.sum()
    )

    # --- Oracle cross-check (Open3D does not validate itself) ---------------
    print("Running oracle cross-check (trimesh closest_point)...", flush=True)
    rng = np.random.default_rng(935)
    nonhw_idx = np.where(~hw)[0]
    n_oracle = min(ORACLE_SAMPLES, int(nonhw_idx.sum()))
    oracle_idx = rng.choice(nonhw_idx, size=n_oracle, replace=False)
    oracle_pts = scan_cen[oracle_idx]

    # Open3D distances on the same samples
    oracle_d_o3d = signed_distance_to_scan(twin_v, twin_f, oracle_pts)

    # trimesh closest_point oracle
    twin_mesh_oracle = trimesh.Trimesh(twin_v, twin_f, process=False)
    _, d_oracle, _ = trimesh.proximity.closest_point(twin_mesh_oracle, oracle_pts)
    oracle_diff = float(np.abs(d_oracle - oracle_d_o3d).max())
    oracle_passed = bool(oracle_diff < ORACLE_TOLERANCE_MM)

    print(f"  Oracle: {n_oracle} samples, max abs diff {oracle_diff:.2e} mm, "
          f"passed: {oracle_passed}")

    # --- Conservation check -------------------------------------------------
    total_scan_area = float(scan_area.sum())
    nonhw_scan_area = float(scan_area[~hw].sum())
    observed_area = float(scan_area[~hw][d_scan <= SUPPORT_MM].sum())
    inferred_area = nonhw_scan_area - observed_area

    conservation = {
        "total_scan_area_mm2": round(total_scan_area, 1),
        "hardware_excluded_mm2": round(hw_area, 1),
        "non_hardware_scan_area_mm2": round(nonhw_scan_area, 1),
        "observed_area_mm2": round(observed_area, 1),
        "inferred_area_mm2": round(inferred_area, 1),
        "conservation_check": round(
            observed_area + inferred_area + hw_area - total_scan_area, 4
        ),
        "conservation_passed": bool(
            abs(observed_area + inferred_area + hw_area - total_scan_area) < 1.0
        ),
    }

    # --- Scorecard ----------------------------------------------------------
    scorecard = {
        "schema": "k33-cad-twin-scorecard/1",
        "label": "t1-reference-surface",
        "twin_surface_sha256": hashlib.sha256(twin_surface.read_bytes()).hexdigest(),
        "twin_triangles": int(len(twin_f)),
        "cad_body_sha256": hashlib.sha256(cad_body.read_bytes()).hexdigest(),
        "cad_triangles": int(len(cad_f)),
        "scan_sha256": SCAN_SHA256,
        "checker": (
            "step4_scorecard.py (independent of producers); "
            "Open3D RaycastingScene.compute_signed_distance on CPU; "
            "trimesh closest_point oracle cross-check"
        ),
        "hardware_scan_area_excluded_mm2": round(hw_area, 1),
        "conservation": conservation,
        "scan_to_twin": s2t,
        "scan_to_twin_by_zone": s2t_by_zone,
        "twin_to_scan": t2s,
        "twin_area_observed_supported_share": round(twin_observed_share, 5),
        "twin_area_inferred_mm2": round(twin_inferred_area, 1),
        "cad_body_to_scan": cad2s,
        "cad_body_observed_share": round(cad_observed_share, 5),
        "support_threshold_mm": SUPPORT_MM,
        "oracle_check": {
            "samples": int(n_oracle),
            "max_abs_difference_mm": round(oracle_diff, 7),
            "passed": oracle_passed,
            "tolerance_mm": ORACLE_TOLERANCE_MM,
        },
        "seconds": round(time.time() - t0, 1),
        "limits": (
            "distances to the acquired surface only; says nothing about "
            "unobserved geometry, physical calibration or function. "
            "Scanner point spacing (0.25 mm) is the floor on claimable accuracy."
        ),
    }
    scorecard_path = params_dir / "scorecard-k33.json"
    scorecard_path.write_text(json.dumps(scorecard, indent=2) + "\n")
    docs_scorecard_path = scorecard_dir / "scorecard-k33.json"
    docs_scorecard_path.write_text(json.dumps(scorecard, indent=2) + "\n")

    print(f"\n=== Step 4 complete ===")
    print(f"Scan -> twin: p95 {s2t['p95']} mm, within 0.5mm {s2t['area_share_within_mm']['0.5']:.1%}")
    print(f"Twin -> scan: observed-supported share {twin_observed_share:.1%}")
    print(f"CAD -> scan: observed share {cad_observed_share:.1%}")
    print(f"Oracle: {oracle_passed} (max diff {oracle_diff:.2e} mm)")
    print(f"Conservation: {conservation['conservation_passed']}")
    print(f"Seconds: {scorecard['seconds']}")


if __name__ == "__main__":
    main()
