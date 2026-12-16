"""Verify every layer after a rigid build rotation, using the same retained triangles."""

import argparse
import hashlib
import json

import numpy as np
from pathlib import Path

from orientation import rotation
from slices import mesh, scan


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("stl", type=Path)
    p.add_argument("roll", type=float)
    p.add_argument("tilt", type=float)
    p.add_argument("output", type=Path)
    args = p.parse_args()
    study = (
        Path(__file__).resolve().parents[4]
        / "docs/reports/carrier-picogk-whole-20261216/0250.json"
    )
    reference = json.loads(study.read_text())
    with args.stl.open("rb") as file:
        digest = hashlib.file_digest(file, "sha256").hexdigest()
    if (
        digest != reference["measure"]["stl_sha256"]
        or not reference["reread"]["input_surface_pass"]
    ):
        raise ValueError("Expected the audited retained STL")
    frame = rotation(args.roll, args.tilt)
    # Keep the arithmetic order identical for every copy of each STL vertex.
    # Batched BLAS can otherwise round the final row of a triangle differently.
    tri = mesh(args.stl).astype(float)
    out = np.empty_like(tri)
    for j, (x, y, z) in enumerate(frame):
        out[:, :, j] = tri[:, :, 0] * x + tri[:, :, 1] * y + tri[:, :, 2] * z
    del tri
    record, values, _ = scan(out)
    volume = reference["reread"]["signed_volume_mm3"]
    record.update(
        stl_sha256=digest,
        roll_deg=args.roll,
        tilt_deg=args.tilt,
        part_to_build=frame.tolist(),
        reference_volume_mm3=volume,
        relative_error_pct=(record["volume_mm3"] / volume - 1) * 100,
        initial_area_mm2=values[0, 3],
        sum_added_mm2=values[:, 4].sum(),
    )
    with args.output.open("x") as file:
        json.dump(record, file, indent=2, allow_nan=False)
        file.write("\n")
