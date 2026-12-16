"""Test 2-to-3 swaps at rejected H14 faces, without changing the study mesh.

The two old tetrahedra share ABC. Connecting their apices D and E yields
DEAB, DEBC and DECA. To fill the same local volume, all three oriented
determinants must be nonzero with the same sign. Check this necessary
condition exactly on binary64 coordinates. A swap breaks exact nesting.
"""

import argparse
import json
import math
from pathlib import Path

import numpy as np
from condition_bound import cross, diff, dot, face_coordinates
from h12probe import SOURCES, checked, require, sha, source_info


def orientation(xyz):
    """Lift binary64 to a common dyadic scale before forming determinants."""
    rational = [float(x).as_integer_ratio() for row in xyz for x in row]
    scale = max(q for _, q in rational)
    flat = [p * (scale // q) for p, q in rational]
    a, b, c, d, e = [tuple(flat[j : j + 3]) for j in range(0, 15, 3)]
    rays = [diff(x, d) for x in (a, b, c)]
    det = [dot(diff(e, d), cross(rays[j - 1], rays[j])) for j in range(3)]
    original = [dot(diff(z, a), cross(diff(b, a), diff(c, a))) for z in (d, e)]
    require(original[0] * original[1] < 0, "Invalid parents")
    require(abs(sum(det)) == sum(map(abs, original)), "Volume mismatch")
    if not all(det):
        return "zero_volume"
    if min(det) < 0 < max(det):
        return "opposite_signs"
    return "local_signs_pass"


def run(a):
    w = a.work
    mark = w / f"jumps-h{a.level}-1"
    info, pin, assembly, _ = source_info(mark, a.level)
    path = a.condition / "result.json"
    digest = sha(path)
    rec = json.loads(checked(path, digest).read_text())
    source = json.loads(
        checked(a.faces / "result.json", rec["bound_sha256"]).read_text()
    )
    require(
        pin == source["marking_sha256"] == rec["marking_sha256"]
        and rec["source_assembly_sha256"] == assembly
        and rec["level"] == a.level
        and rec["status"] == "mixed_numerical_upper_with_exact_condition_exclusions",
        "Wrong source",
    )
    with np.load(checked(a.faces / "sample.npz", source["sample_sha256"])) as z:
        seeds, neighbors = z["seeds"], z["neighbor"]
    with np.load(
        checked(a.condition / "exclusions.npz", rec["exclusions_sha256"])
    ) as z:
        require(np.array_equal(seeds, z["seeds"]), "Mismatched seed list")
        status = z["status"]
    r, j = np.where(status == -9)
    pairs = np.sort(np.column_stack([seeds[r], neighbors[r, j]]), axis=1)
    require(pairs.min() >= 0 and pairs.max() < info["cells"], "Invalid incidence")
    pairs, take = np.unique(pairs, axis=0, return_index=True)
    require(len(pairs) == rec["excluded_pairs"], "Incomplete pair list")
    frames = face_coordinates(
        w / f"geo{a.level}", info["mesh"], seeds, neighbors, r[take], j[take]
    )
    result = np.array([orientation(frame) for frame in frames])
    row = info["vectors"]["gravity"]
    gravity = np.load(
        checked(mark / "gravity-indicator.npy", row["npy_sha256"]), mmap_mode="r"
    )
    lost = seeds[(status < 0).all(1) & (status == -9).any(1)]
    require(len(lost) == rec["additional_excluded_seeds"], "Wrong exclusions")
    weight = (
        np.where(np.isin(pairs, lost), gravity[pairs], 0).sum(axis=1) / row["total"]
    )
    possible = np.intersect1d(lost, pairs[result == "local_signs_pass"])
    data = {
        "scope": "Exploratory swaps at the rejected faces only. Serialized coordinates. Passing signs alone cannot establish a valid mesh. No carrier vertices, elements or load cases changed.",
        "level": a.level,
        "marking_sha256": pin,
        "condition_sha256": digest,
        "sources": {
            name: sha(SOURCES / name)
            for name in (
                "cavity_probe.py",
                "condition_bound.py",
                "lattice_bound.py",
                "h12probe.py",
            )
        },
        "pairs": len(pairs),
        "counts": {
            k: int((result == k).sum())
            for k in ("zero_volume", "opposite_signs", "local_signs_pass")
        },
        "lost_parents": len(lost),
        "possible_lost_parents": len(possible),
        "possible_gravity_fraction": math.fsum(gravity[possible]) / row["total"],
        "largest_pairs": [
            {
                "zero_based_parents": pairs[i].tolist(),
                "outcome": str(result[i]),
                "lost_parent_gravity_fraction": float(weight[i]),
            }
            for i in np.argsort(-weight, kind="stable")[:5]
        ],
    }
    with a.output.open("x") as stream:
        json.dump(data, stream, indent=2, allow_nan=False)
        stream.write("\n")
    print(data["counts"], data["possible_gravity_fraction"])


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("work", "faces", "condition", "output"):
        p.add_argument(name, type=Path)
    p.add_argument("--level", type=int, required=True)
    run(p.parse_args())
