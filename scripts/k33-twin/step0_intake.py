#!/usr/bin/env python3
"""Step 0: K33 scan intake & provenance — reversible rigid pose normalization.

Verifies the scan SHA-256, records instrument/accuracy/licence provenance,
and pose-normalizes the scan with a rigid PCA alignment (no scaling, no hole
filling, no component registration).  Raw scan never enters Git; derivatives
live in work/k33-twin/private/ (git-ignored).

The raw scan is private and lives outside Git (for example in the git-ignored
original_scans/). Pass it with --scan or set K33_SCAN; a missing input stops
the script with a message. Records and known defects of the 2026-11-24 run:
docs/k33-digital-twin/README.md.

Usage:
    python3 scripts/k33-twin/step0_intake.py \
        --scan "$K33_SCAN" \
        --out-dir work/k33-twin/private \
        --params-dir work/k33-twin/params \
        --provenance-dir docs/k33-digital-twin/provenance

All outputs:
  <out-dir>/pose-normalized-open-scan.obj      (private, mode 0o600)
  <out-dir>/transform-and-cleanup.json         (private, mode 0o600)
  <params-dir>/intake-record.json              (SHA-256 of scan; read by later steps)
  <provenance-dir>/intake-record.json          (committed copy)
  <provenance-dir>/scan-provenance.json        (committed)
"""

from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import os
import sys
from pathlib import Path

import numpy as np

try:
    import trimesh
except ImportError as exc:
    raise SystemExit("trimesh is required (pip install trimesh)") from exc

# ---------------------------------------------------------------------------
# Scan identity (recorded at intake; every downstream script re-verifies this)
# ---------------------------------------------------------------------------
SCAN_PATH = Path("original_scans/point25mmK33borgwarner.obj")
EXPECTED_SHA256 = "6b6a16846bf1028269c4e808159896fa66994eb1c1de0fcd78fb7bd73907a1c1"
REPO = Path(__file__).resolve().parents[2]


def scan_argument(ap: argparse.ArgumentParser) -> None:
    """--scan, defaulting to $K33_SCAN; required when the variable is unset."""
    env = os.environ.get("K33_SCAN")
    ap.add_argument("--scan", type=Path, default=Path(env) if env else None,
                    required=not env,
                    help="Path to the raw scan OBJ (default: $K33_SCAN)")


def require_files(**paths: Path) -> None:
    """Stop with a clear message when an input file is missing."""
    missing = [f"{name} ({path})" for name, path in paths.items() if not path.is_file()]
    if missing:
        raise SystemExit(
            "missing input: " + ", ".join(missing) + ". The raw scan and work/ outputs "
            "are private and live outside Git; see docs/k33-digital-twin/README.md."
        )


def repo_path(path: Path) -> str:
    """Repository-relative path for committed records; no host paths."""
    try:
        return str(path.resolve().relative_to(REPO))
    except ValueError:
        return path.name


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def face_area2(v: np.ndarray, f: np.ndarray) -> np.ndarray:
    """Squared triangle area * 2 (no sqrt), per face."""
    tri = v[f]
    cross = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    return np.einsum("ij,ij->i", cross, cross)


def rigid_pca_normalize(vertices: np.ndarray):
    """Rigid PCA pose normalization.

    Returns (pose_vertices, transform_4x4, inverse_4x4, report_dict).
    The transform maps source -> normalized; inverse maps normalized -> source.
    No scaling.  Right-handed (det = +1).  Reversible.
    """
    centred = vertices - vertices.mean(axis=0)
    cov = centred.T @ centred / len(vertices)
    eigenvalues, eigenvectors = np.linalg.eigh(cov)
    # Order eigenvalues descending, pick corresponding eigenvectors
    order = np.argsort(eigenvalues)[::-1]
    eigenvalues = eigenvalues[order]
    eigenvectors = eigenvectors[:, order]

    axes = eigenvectors[:, [2, 1, 0]]  # match existing convention (Z,Y,X)
    for i in range(3):
        if axes[np.argmax(np.abs(axes[:, i])), i] < 0:
            axes[:, i] *= -1
    if np.linalg.det(axes) < 0:
        axes[:, 1] *= -1

    pose = centred @ axes
    matrix = np.eye(4)
    matrix[:3, :3] = axes.T
    matrix[:3, :3] = axes.T
    matrix[:3, 3] = -axes.T @ vertices.mean(axis=0)
    inverse = np.linalg.inv(matrix)

    restored = pose @ inverse[:3, :3].T + inverse[:3, 3]
    error = float(np.max(np.linalg.norm(restored - vertices, axis=1)))
    limit = float(128 * np.finfo(float).eps * max(1.0, float(np.abs(vertices).max())))

    orth_ok = bool(np.allclose(axes.T @ axes, np.eye(3), atol=1e-12))
    det_ok = bool(np.isclose(np.linalg.det(axes), 1.0))
    roundtrip_ok = bool(error <= limit)

    report = {
        "method": "global_right_handed_PCA_rigid_pose_only",
        "transform_source_to_normalized": matrix.tolist(),
        "transform_normalized_to_source": inverse.tolist(),
        "source_units": None,
        "scale_factor": 1.0,
        "scale_verified": False,
        "pca_eigenvalues_source_units_squared": eigenvalues.tolist(),
        "maximum_inverse_transform_error_source_units": error,
        "inverse_transform_error_limit_source_units": limit,
        "roundtrip_ok": roundtrip_ok,
        "orthonormal_axes": orth_ok,
        "determinant_plus_one": det_ok,
        "hole_filling_executed": False,
        "component_registration_executed": False,
        "measured_axis_or_datum_established": False,
        "source_identity_verified": False,
        "solver_ready": False,
        "manufacturing_authorized": False,
    }
    return pose, matrix, inverse, report


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    scan_argument(ap)
    ap.add_argument(
        "--out-dir",
        type=Path,
        required=True,
        help="Private output directory (git-ignored work/)",
    )
    ap.add_argument(
        "--params-dir",
        type=Path,
        required=True,
        help="Directory for committed parameter JSONs",
    )
    ap.add_argument(
        "--provenance-dir",
        type=Path,
        required=True,
        help="Directory for committed provenance JSONs",
    )
    args = ap.parse_args()

    scan: Path = args.scan.resolve()
    out_dir: Path = args.out_dir.resolve()
    params_dir: Path = args.params_dir.resolve()
    prov_dir: Path = args.provenance_dir.resolve()
    require_files(scan=scan)

    # --- Root gate: verify scan identity -----------------------------------
    got = sha256_file(scan)
    if got != EXPECTED_SHA256:
        raise SystemExit(
            f"scan hash mismatch: expected {EXPECTED_SHA256}, got {got}\n"
            "Aborting — do not proceed with an unverified scan."
        )
    file_size = scan.stat().st_size
    print(f"Scan verified: {scan}  sha256={got}  size={file_size} bytes")

    out_dir.mkdir(parents=True, exist_ok=True, mode=0o700)
    params_dir.mkdir(parents=True, exist_ok=True)
    prov_dir.mkdir(parents=True, exist_ok=True)

    # --- Provenance record (committed) -------------------------------------
    provenance = {
        "schema": "k33-scan-provenance/1",
        "scan_path": repo_path(scan),
        "sha256": got,
        "file_size_bytes": file_size,
        "instrument": "Einstar Vega, operated by the owner",
        "point_spacing_mm": 0.25,
        "accuracy": (
            "not measured: 0.25 mm is the scanner's point spacing, "
            "not its accuracy; no reference length was scanned"
        ),
        "licence": "the owner's own scan of a part in the owner's possession",
        "published": False,
        "scan_date": "unknown",
        "source_notes": (
            "no vehicle application is claimed; part named K33 BorgWarner "
            "by the owner"
        ),
        "intake_date": datetime.date.today().isoformat(),
        "intake_tool": "scripts/k33-twin/step0_intake.py",
    }
    prov_path = prov_dir / "scan-provenance.json"
    prov_path.write_text(json.dumps(provenance, indent=2) + "\n")
    print(f"Provenance written: {prov_path}")

    # --- Load scan ----------------------------------------------------------
    mesh = trimesh.load(scan, process=False, force="mesh")
    vertices = np.asarray(mesh.vertices, dtype=np.float64)
    faces = np.asarray(mesh.faces, dtype=np.int64)
    n_vertices_in = len(vertices)
    n_faces_in = len(faces)
    print(f"Loaded scan: {n_vertices_in} vertices, {n_faces_in} faces")

    # --- Pose normalization (rigid, no scaling) ----------------------------
    pose, matrix, inverse, report = rigid_pca_normalize(vertices)

    # Remove exactly-zero-area faces only
    area2 = face_area2(pose, faces)
    removed = np.flatnonzero(area2 == 0)
    kept = faces[area2 != 0]
    n_removed = len(removed)
    n_kept = len(kept)
    print(f"Zero-area faces removed: {n_removed}; kept: {n_kept}")

    # --- Write normalized OBJ (private) -------------------------------------
    target = out_dir / "pose-normalized-open-scan.obj"
    # Use 'x' mode to fail if file exists (avoid silent overwrite)
    if target.exists():
        raise SystemExit(f"Output already exists: {target} (refuse to overwrite)")
    target.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    with target.open("x") as stream:
        stream.write(
            "# Private research derivative: units unknown; not registered, "
            "repaired or qualified\n"
        )
        stream.write("# Source: " + repo_path(scan) + "\n")
        stream.write("# Source SHA-256: " + got + "\n")
        for vertex in pose:
            stream.write("v " + " ".join(format(float(v), ".17g") for v in vertex) + "\n")
        for face in kept:
            stream.write("f " + " ".join(str(int(i) + 1) for i in face) + "\n")
    target.chmod(0o600)
    print(f"Normalized OBJ written: {target}  ({n_kept} faces)")

    # --- Round-trip verification -------------------------------------------
    exported, exported_faces, _ = trimesh.load(
        target, process=False, force="mesh"
    ), None, None
    # Re-read to verify export integrity
    reloaded = trimesh.load(target, process=False, force="mesh")
    exported_vertices = np.asarray(reloaded.vertices, dtype=np.float64)
    exported_faces = np.asarray(reloaded.faces, dtype=np.int64)

    if not np.array_equal(exported_faces, kept):
        raise SystemExit("Exported face correspondence changed")
    inverse_mat = np.asarray(report["transform_normalized_to_source"])
    restored = exported_vertices @ inverse_mat[:3, :3].T + inverse_mat[:3, 3]
    roundtrip_error = float(np.max(np.linalg.norm(restored - vertices, axis=1)))
    if roundtrip_error > report["inverse_transform_error_limit_source_units"]:
        raise SystemExit(
            f"Exported coordinate round-trip failed: {roundtrip_error} > limit "
            f"{report['inverse_transform_error_limit_source_units']}"
        )

    # Confirm source unchanged during preparation
    got_again = sha256_file(scan)
    if got_again != EXPECTED_SHA256:
        raise SystemExit("Source file changed during preparation")

    # --- Write transform-and-cleanup.json (private) -------------------------
    report.update(
        {
            "status": "private_pose_normalization_not_registered_or_solver_ready",
            "source_sha256": got,
            "export_sha256": sha256_file(target),
            "exported_vertices": int(len(exported_vertices)),
            "exported_faces": int(len(exported_faces)),
            "maximum_export_roundtrip_error_source_units": roundtrip_error,
            "publication_permission": "unconfirmed_private_only",
            "raw_unchanged": True,
            "source_vertices_in": n_vertices_in,
            "source_faces_in": n_faces_in,
            "zero_area_faces_removed": n_removed,
            "faces_kept": n_kept,
        }
    )
    transform_path = out_dir / "transform-and-cleanup.json"
    transform_path.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")
    transform_path.chmod(0o600)
    print(f"Transform record written: {transform_path}")

    # --- Committed intake record --------------------------------------------
    intake_record = {
        "schema": "k33-intake-record/1",
        "scan_path": repo_path(scan),
        "sha256": got,
        "file_size_bytes": file_size,
        "normalized_obj": repo_path(target),
        "normalized_obj_sha256": sha256_file(target),
        "transform_record": repo_path(transform_path),
        "provenance": repo_path(prov_path),
        "source_vertices": n_vertices_in,
        "source_faces": n_faces_in,
        "zero_area_faces_removed": n_removed,
        "faces_kept": n_kept,
        "roundtrip_error_mm": roundtrip_error,
        "roundtrip_ok": report["roundtrip_ok"],
        "rigid_only": True,
        "no_scaling": True,
        "no_hole_filling": True,
        "no_component_registration": True,
    }
    intake_path = params_dir / "intake-record.json"
    intake_path.write_text(json.dumps(intake_record, indent=2) + "\n")
    (prov_dir / "intake-record.json").write_text(json.dumps(intake_record, indent=2) + "\n")
    print(f"Intake record written: {intake_path} and {prov_dir / 'intake-record.json'}")

    # --- Summary ------------------------------------------------------------
    bounds = vertices.min(axis=0), vertices.max(axis=0)
    print("\n=== Step 0 complete ===")
    print(f"Scan SHA-256: {got}")
    print(f"Vertices: {n_vertices_in} -> {len(exported_vertices)}")
    print(f"Faces: {n_faces_in} -> {n_kept} ({n_removed} zero-area removed)")
    print(f"Bounds (source): {bounds[0]} to {bounds[1]}")
    print(f"Round-trip error: {roundtrip_error:.3e} mm (limit {report['inverse_transform_error_limit_source_units']:.3e})")
    print(f"Round-trip OK: {report['roundtrip_ok']}")
    print("No scaling, no hole filling, no component registration.")


if __name__ == "__main__":
    main()
