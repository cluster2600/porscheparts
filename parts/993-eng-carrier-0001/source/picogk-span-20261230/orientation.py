"""Screen an audited stock STL against usable machine boxes, in millimetres.

Rows of each rotation are the machine axes in part coordinates. Positive
tilt raises the carrier's +X end. Positive yaw turns its plate projection
toward machine +Y. The carrier length, gravity and pad normal follow X, -Y
and Z respectively. Build orientation does not change the load cases.
"""

import argparse
import hashlib
import json
import math
from fractions import Fraction
from pathlib import Path

import numpy as np
from layers import AXES, audit, mesh


def directions():
    """Use the same right-handed axial frames as layers.py, then roll about X and raise one end."""
    for axis, order in AXES.items():
        frame = np.eye(3)[list(order)]
        yield "+" + axis, frame
        yield "-" + axis, frame * [[1], [-1], [-1]]
    for roll in range(-135, 181, 45):
        for tilt in range(-75, 76, 15):
            if tilt == 0 and roll % 90 == 0:
                continue
            r, t = np.deg2rad([roll, tilt])
            across = np.array([0, np.cos(r), -np.sin(r)])
            up = np.array([np.sin(t), np.sin(r) * np.cos(t), np.cos(r) * np.cos(t)])
            yield (
                f"roll{roll:+d}_tilt{tilt:+d}",
                np.stack([np.cross(across, up), across, up]),
            )


def sweep(tri):
    """Project every vertex, never the corners of an axis-aligned bounding box."""
    labels, frames = zip(*directions())
    x, y, z = np.stack(frames).transpose(1, 0, 2)
    a, b = (x - y) / np.sqrt(2), (x + y) / np.sqrt(2)
    # Four plate yaws share the same upward direction and five projection axes.
    axes = np.vstack((x, y, z, a, b))
    low = np.full(len(axes), np.inf)
    high = -low
    projected = np.zeros(len(z))
    for start in range(0, len(tri), 4096):
        block = tri[start : start + 4096].astype(float)
        p, q, r = block.transpose(1, 0, 2)
        normals = np.cross(q - p, r - p) / 2
        area = np.linalg.norm(normals, axis=1)
        if not (np.isfinite(block).all() and np.all(area > 0)):
            raise ValueError("Invalid stock triangle")
        down = -(normals @ z.T)
        # Strictly inside the 45 degree cone. Exclude numerical ties.
        threshold = area[:, None] * (math.sqrt(0.5) + 8 * np.finfo(float).eps)
        projected += down.sum(axis=0, where=down > threshold)
        coordinates = block.reshape(-1, 3) @ axes.T
        np.minimum(low, coordinates.min(axis=0), out=low)
        np.maximum(high, coordinates.max(axis=0), out=high)
        del coordinates
    spans = (high - low).reshape(5, -1)
    rows = []
    for i, label in enumerate(labels):
        for yaw, j, k, first, second in [
            (0, 0, 1, x, y),
            (45, 3, 4, a, b),
            (90, 1, 0, -y, x),
            (-45, 4, 3, b, -a),
        ]:
            # For +90 degrees, plate X = -y and plate Y = x.
            matrix = np.stack([first[i], second[i], z[i]])
            rows.append(
                {
                    "label": label if yaw == 0 else f"{label}_yaw{yaw:+d}",
                    "part_to_build": matrix.tolist(),
                    "envelope_mm": spans[[j, k, 2], i].tolist(),
                    "projected_mm2": float(projected[i]),
                }
            )
    return rows


def fit(rows, machines):
    summary = {}
    for name, *dimensions in machines:
        box = np.array(dimensions, dtype=float)
        if (
            not name.strip()
            or name in summary
            or box.shape != (3,)
            or not np.isfinite(box).all()
            or not np.all(box > 0)
        ):
            raise ValueError(
                "Expected a unique machine name and three positive usable spans"
            )
        valid = []
        for row in rows:
            margin = box - row["envelope_mm"]
            fits = bool(np.all(margin >= 0))
            row.setdefault("machines", {})[name] = {
                "fits": fits,
                "spare_mm": margin.tolist(),
            }
            if fits:
                valid.append(row)
        best = min(
            valid, key=lambda r: (r["projected_mm2"], r["envelope_mm"][2]), default=None
        )
        summary[name] = {
            "usable_mm": box.tolist(),
            "fitting_rows": len(valid),
            "best_fit": best["label"] if best else None,
        }
    return summary


def check(source, surface, machines):
    data = surface.read_bytes()
    receipt = json.loads(data)
    tri = mesh(source, receipt)
    with source.open("rb") as f:
        digest = hashlib.file_digest(f, "sha256").hexdigest()
    if "stl_sha256" in receipt and receipt["stl_sha256"] != digest:
        raise ValueError("STL digest mismatch")
    volume = float(Fraction(receipt["exact_signed_volume_mm3"]))
    if not math.isclose(receipt["signed_volume_mm3"], volume, rel_tol=1e-12):
        raise ValueError("Inconsistent reference volume")
    audit(tri, volume, receipt["surface_area_mm2"], 2)
    if "bounds_mm" in receipt and not np.array_equal(
        receipt["bounds_mm"], [tri.min((0, 1)), tri.max((0, 1))]
    ):
        raise ValueError("STL bounds mismatch")
    rows = sweep(tri)
    return {
        "stl_sha256": digest,
        "surface_json_sha256": hashlib.sha256(data).hexdigest(),
        "triangles": len(tri),
        "scope": "Stock only, freely translated inside each usable box. Spare spans are total, not per side. No added support or clearance. Projected area sums down-facing facets strictly within 45 degrees of machine -Z, including base and overlapping projections. Lowest sampled fitting area wins, then shortest build height.",
        "machines": fit(rows, machines),
        "rows": rows,
        "manufacturing_authorized": False,
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("stl", type=Path)
    p.add_argument("surface_json", type=Path)
    p.add_argument("output_json", type=Path)
    p.add_argument(
        "--machine",
        nargs=4,
        action="append",
        required=True,
        metavar=("NAME", "X", "Y", "Z"),
        help="Usable machine spans in mm",
    )
    args = p.parse_args()
    result = check(args.stl, args.surface_json, args.machine)
    with args.output_json.open("x") as out:
        json.dump(result, out, indent=2, allow_nan=False)
        out.write("\n")
