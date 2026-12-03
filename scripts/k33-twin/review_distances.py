#!/usr/bin/env python3
"""Review check of the K33 voxel-reconstruction records (issues #744-#750).

Re-measures the recorded T1 surface against the scan it was built from, with
unsigned distances in both directions, and checks which pose the frame was
fitted in. It exists because the Step 4 scorecard used signed distances to an
open scan and its Step 2 surface was extracted at a level that offsets it from
the scan; see docs/k33-digital-twin/README.md#review-findings.

This is still a comparison of a model with its own source scan: it measures how
the reconstruction follows its input, never how close it is to the part.

Inputs stay private (the scan and the meshes are never committed). Only
aggregates are written. Every input is checked against the digest recorded in
the committed scorecard before use.

Usage:
    K33_SCAN=original_scans/point25mmK33borgwarner.obj \\
    K33_WORK=work/k33-twin/private \\
    python3 scripts/k33-twin/review_distances.py \\
        --out docs/k33-digital-twin/review/review-distances-20261203.json

Requires numpy, trimesh and open3d. Peak memory about 6 GB.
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
    import trimesh
except ImportError as exc:
    raise SystemExit(f"{exc.name} is required (pip install open3d trimesh)") from exc

REPO = Path(__file__).resolve().parents[2]
DOCS = REPO / "docs" / "k33-digital-twin"
SCAN_SHA256 = "6b6a16846bf1028269c4e808159896fa66994eb1c1de0fcd78fb7bd73907a1c1"
THRESHOLDS = (0.05, 0.1, 0.2, 0.5, 1.0, 2.0)
BATCH = 1_000_000


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def require(path: Path | None, what: str, hint: str) -> Path:
    if path is None or not path.is_file():
        raise SystemExit(f"missing input: {what} ({path}). {hint}")
    return path


def face_geometry(v: np.ndarray, f: np.ndarray):
    tri = v[f]
    cross = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    return tri.mean(axis=1), 0.5 * np.linalg.norm(cross, axis=1)


def scene_of(v: np.ndarray, f: np.ndarray):
    mesh = o3d.t.geometry.TriangleMesh(
        o3d.core.Tensor(v.astype(np.float32)), o3d.core.Tensor(f.astype(np.int32))
    )
    scene = o3d.t.geometry.RaycastingScene()
    scene.add_triangles(mesh)
    return scene


def query(scene, points: np.ndarray, signed: bool) -> np.ndarray:
    out = np.empty(len(points), dtype=np.float32)
    fn = scene.compute_signed_distance if signed else scene.compute_distance
    for i in range(0, len(points), BATCH):
        out[i:i + BATCH] = fn(o3d.core.Tensor(points[i:i + BATCH].astype(np.float32))).numpy()
    return out


def weighted_percentile(d: np.ndarray, w: np.ndarray, q: float) -> float:
    order = np.argsort(d)
    cw = np.cumsum(w[order]) / w.sum()
    return round(float(d[order][min(len(d) - 1, np.searchsorted(cw, q))]), 4)


def summary(d: np.ndarray, w: np.ndarray) -> dict:
    return {
        "area_mm2": round(float(w.sum()), 1),
        "p05_mm": weighted_percentile(d, w, 0.05),
        "p50_mm": weighted_percentile(d, w, 0.50),
        "p95_mm": weighted_percentile(d, w, 0.95),
        "max_mm": round(float(d.max()), 4),
        "area_share_within_mm": {
            str(t): round(float(w[d <= t].sum() / w.sum()), 4) for t in THRESHOLDS
        },
    }


def env_path(name: str) -> Path | None:
    value = os.environ.get(name)
    return Path(value) if value else None


def main() -> None:
    work = env_path("K33_WORK")
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--scan", type=Path, default=env_path("K33_SCAN"),
                    help="raw scan OBJ (default: $K33_SCAN)")
    ap.add_argument("--t1-surface", type=Path,
                    default=work / "t1-reference-surface.ply" if work else None,
                    help="Step 2 T1 surface PLY (default: $K33_WORK/t1-reference-surface.ply)")
    ap.add_argument("--cad-body", type=Path,
                    default=work / "cad-body.stl" if work else None,
                    help="Step 3 cad-body.stl (default: $K33_WORK/cad-body.stl)")
    ap.add_argument("--frame", type=Path, default=DOCS / "frames" / "frame.json")
    ap.add_argument("--scorecard", type=Path, default=DOCS / "scorecard" / "scorecard-k33.json")
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()

    hint = "Raw scans and meshes are private and live outside git; set K33_SCAN and K33_WORK."
    scan = require(args.scan, "scan", hint)
    t1_path = require(args.t1_surface, "T1 surface", hint)
    cad_path = require(args.cad_body, "CAD body", hint)
    frame = json.loads(require(args.frame, "frame.json", "").read_text())
    scorecard = json.loads(require(args.scorecard, "scorecard", "").read_text())

    t0 = time.time()
    digests = {"scan": sha256_file(scan), "t1": sha256_file(t1_path), "cad": sha256_file(cad_path)}
    expected = {"scan": SCAN_SHA256, "t1": scorecard["twin_surface_sha256"],
                "cad": scorecard["cad_body_sha256"]}
    for key, value in digests.items():
        if value != expected[key]:
            raise SystemExit(f"{key} digest {value} differs from the recorded {expected[key]}")

    rot = np.array(frame["rotation_scan_to_twin_rows"])
    origin = np.array(frame["origin_scan"])
    mesh = trimesh.load(scan, process=False, force="mesh")
    scan_f = np.asarray(mesh.faces, dtype=np.int64)
    # Steps 1b, 3 and 4 apply frame.json to the raw scan, so the T1 surface lives here.
    scan_v = (np.asarray(mesh.vertices, dtype=np.float64) - origin) @ rot.T
    scan_cen, scan_area = face_geometry(scan_v, scan_f)
    _, edge_use = np.unique(np.sort(np.asarray(mesh.edges), axis=1), axis=0, return_counts=True)

    t1 = trimesh.load(t1_path, process=False, force="mesh")
    t1_v = np.asarray(t1.vertices, dtype=np.float64)
    t1_f = np.asarray(t1.faces, dtype=np.int64)
    t1_cen, t1_area = face_geometry(t1_v, t1_f)

    cad = trimesh.load(cad_path, process=False, force="mesh")
    cad_tri = np.asarray(cad.triangles)
    same_count = len(cad_tri) == len(t1_f)
    cad_vs_t1 = float(np.abs(cad_tri - t1_v[t1_f]).max()) if same_count else None
    del cad, cad_tri

    t1_scene = scene_of(t1_v, t1_f)
    s2t_unsigned = query(t1_scene, scan_cen, signed=False)
    s2t_signed = query(t1_scene, scan_cen, signed=True)
    del t1_scene
    scan_scene = scene_of(scan_v, scan_f)
    t2s_unsigned = query(scan_scene, t1_cen, signed=False)
    t2s_signed = query(scan_scene, t1_cen, signed=True)
    del scan_scene

    record = {
        "schema": "k33-review-distances/1",
        "date": "2026-12-03",
        "script": "scripts/k33-twin/review_distances.py",
        "what": (
            "unsigned and signed distances between the recorded T1 surface and the scan it "
            "was extracted from, every facet centroid, area-weighted; a self-consistency "
            "check of the reconstruction, not a measure of the part"
        ),
        "inputs_sha256": {
            "scan": digests["scan"],
            "t1_surface_ply": digests["t1"],
            "cad_body_stl": digests["cad"],
            "frame_json": sha256_file(args.frame),
            "scorecard_json": sha256_file(args.scorecard),
        },
        "frame_pose": {
            "frame_json_bounds_twin": frame["bounds_twin"],
            "raw_scan_in_frame_bounds": {
                "min": np.round(scan_v.min(axis=0), 3).tolist(),
                "max": np.round(scan_v.max(axis=0), 3).tolist(),
            },
            "t1_bounds": {
                "min": np.round(t1_v.min(axis=0), 3).tolist(),
                "max": np.round(t1_v.max(axis=0), 3).tolist(),
            },
            "reading": (
                "frame.json was fitted on the pose-normalized scan (its bounds_twin); steps "
                "1b, 3 and 4 applied it to the raw scan, whose bounds in that frame differ"
            ),
        },
        "scan_boundary_edges": {
            "edges_used_once": int((edge_use == 1).sum()),
            "reading": "the scan is open, so any inside/outside test on it is a guess near its holes",
        },
        "areas_mm2": {
            "scan": round(float(scan_area.sum()), 1),
            "t1": round(float(t1_area.sum()), 1),
            "t1_over_scan": round(float(t1_area.sum() / scan_area.sum()), 3),
        },
        "cad_body_vs_t1": {
            "same_triangle_count": same_count,
            "max_vertex_difference_mm": cad_vs_t1,
        },
        "scan_to_t1_unsigned": summary(s2t_unsigned, scan_area),
        "scan_to_t1_signed": {
            "scan_area_share_inside_t1": round(
                float(scan_area[s2t_signed < 0].sum() / scan_area.sum()), 5),
            "p05_mm": weighted_percentile(s2t_signed, scan_area, 0.05),
            "p50_mm": weighted_percentile(s2t_signed, scan_area, 0.50),
            "p95_mm": weighted_percentile(s2t_signed, scan_area, 0.95),
            "reading": "positive = scan outside T1; T1 is watertight, so the sign is meaningful",
        },
        "t1_to_scan_unsigned": summary(t2s_unsigned, t1_area),
        "t1_to_scan_signed_as_scorecard": {
            "share_signed_at_or_below_0.2_mm": round(
                float(t1_area[t2s_signed <= 0.2].sum() / t1_area.sum()), 4),
            "share_negative": round(float(t1_area[t2s_signed < 0].sum() / t1_area.sum()), 4),
            "reading": (
                "the scan is open, so Open3D's sign is a ray-parity guess; the scorecard's "
                "'within 0.2 mm' share counts every negative value however far"
            ),
        },
        "seconds": round(time.time() - t0, 1),
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(record, indent=2) + "\n")
    print(json.dumps(record, indent=2))


if __name__ == "__main__":
    sys.exit(main())
