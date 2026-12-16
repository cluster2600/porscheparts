"""Compare unit-density geometric integrals of the closed-section hypothesis.

Integrate the signed tetrahedra formed by each triangle and the bore origin.
Jz = integral (x*x + y*y) dV is geometric and does not assume an alloy.
"""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np


def moments(triangles):
    a, b, c = triangles.transpose(1, 0, 2)
    dv = np.einsum("ij,ij->i", a, np.cross(b, c)) / 6.0
    xy = triangles[:, :, :2]
    factor = ((xy ** 2).sum(axis=(1, 2)) + (xy.sum(axis=1) ** 2).sum(axis=1)) / 20.0
    return float(dv.sum()), float(dv @ factor)


def integrate(path, digest):
    sha = hashlib.sha256()
    record = np.dtype([("normal", "<f4", 3), ("vertices", "<f4", (3, 3)), ("attr", "<u2")])
    vol = jz = 0.
    with path.open("rb") as stream:
        header = stream.read(84)
        count = int.from_bytes(header[80:84], "little")
        if not count or path.stat().st_size != 84 + count * record.itemsize:
            raise ValueError("invalid binary STL length")
        sha.update(header)
        while block := stream.read(100000 * record.itemsize):
            sha.update(block)
            dv, dj = moments(np.frombuffer(block, record)["vertices"].astype(float))
            vol += dv
            jz += dj
    if sha.hexdigest() != digest or not (np.isfinite([vol, jz]).all() and vol > 0 and jz > 0):
        raise ValueError("invalid surface digest, winding or integral")
    return dict(surface_volume_mm3=vol, geometric_Jz_mm5=jz, triangle_count=count)


def compare(root):
    folder = root / "inspection"
    audit = json.loads((folder / "audit.json").read_text())
    if audit["mesh_pass"] is not True:
        raise ValueError("inspection mesh failed")
    ref = integrate(folder / "rotor.stl", audit["stl_sha256"])
    rows = []
    for pitch in (1, 0.5, 0.25):
        parent = root / f"pitch-{pitch}"
        row = json.loads((parent / "voxel.json").read_text())
        if (row["pitch_mm"] != pitch or row["source_sha256"] != audit["stl_sha256"]
                or row["centreline_blocked_samples"] or row["centreline_samples"] != 24
                or not 0 < row["volume_mm3"] < float("inf")):
            raise ValueError("unexpected pitch, rotor, volume or blocked centreline")
        row.update(integrate(parent / "surface.stl", row["surface_sha256"]))
        if row["triangle_count"] != row["triangles"]:
            raise ValueError("voxel surface face count mismatch")
        rows.append(row)
    change = {key: abs(rows[-2][key] / rows[-1][key] - 1) for key in
              ("volume_mm3", "surface_volume_mm3", "geometric_Jz_mm5")}
    return dict(reference=ref, samples=rows, last_relative_change=change,
                below_one_percent=max(change.values()) < .01,
                scale_verified=False, physical_mass_and_inertia=None,
                manufacturing_authorized=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    root = parser.parse_args().root
    results = compare(root)
    with (root / "convergence.json").open("x") as stream:
        json.dump(results, stream, indent=2, allow_nan=False)
        stream.write("\n")
    print(results["last_relative_change"])
    if not results["below_one_percent"]:
        raise SystemExit("unconverged")
