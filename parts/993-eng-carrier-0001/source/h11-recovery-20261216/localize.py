"""Classify full-field energy increments and interior jump scores for mixed plans.

python -B localize.py DATA_ROOT WORK PLAN.npz NEW.json --level 13 \
    --comparison-sha256 DIGEST --marking-sha256 DIGEST

Use the target level's verified mixed plan and published receipt digests.
WORK contains the corresponding serialized fields and indicator vectors.
"""

import argparse
import hashlib
import json
import math
from pathlib import Path

import full_compare as fc

# isort: split
import numpy as np
from energy_map import checked, volume_exact

REPORT = (
    Path(__file__).resolve().parents[4] / "docs/reports/carrier-h11-recovery-20261216"
)


def published(name, digest):
    return json.loads(checked(REPORT / (name + ".json"), digest).read_text())


def classify(data, work, plan, source, level):
    geo = work / f"geo{level}"
    mesh = source[f"H{level}"]
    v, cells = [
        np.load(geo / f"decoded/{k}.npy", mmap_mode="r") for k in ("vertices", "cells")
    ]
    fc.require(
        v.shape == (mesh["vertex_count"], 3)
        and v.dtype == np.float64
        and cells.shape == (mesh["element_count"], 4)
        and cells.dtype == np.int64
        and hashlib.sha256(v).hexdigest() == mesh["serialized_vertex_bytes_sha256"]
        and hashlib.sha256(cells).hexdigest() == mesh["connectivity_i8_bytes_sha256"],
        "Different fine geometry",
    )
    boundary = published(f"h{level}-assembly", source["assembly_sha256"])["frames"][
        "serialized"
    ]
    path = data / "geometry-h10-selection-004/serialized-source.mesh64"
    with checked(path, boundary["boundary_sha256"]).open("rb") as f:
        count, faces = map(int, next(f).split())
        fc.require(
            np.array_equal(v[:count], np.loadtxt(f, max_rows=count)),
            "Exterior numbering",
        )
        triangles = np.loadtxt(f, dtype=np.int32)
        fc.require(
            triangles.shape == (faces, 3)
            and np.array_equal(np.unique(triangles), np.arange(count)),
            "Exterior roster",
        )
        del triangles
    fixed, loaded, _ = fc.loads(data, geo, "gravity", len(v))
    other = fc.loads(data, geo, "combined", len(v))
    fc.require(
        np.array_equal(fixed, other[0]) and np.array_equal(loaded, other[1]),
        "Changing patch",
    )
    patch = np.zeros(len(v), bool)
    patch[fixed] = patch[loaded] = True
    protected = np.load(checked(work / "protected.npy", source["protected_npy_sha256"]))
    coarse = source[f"H{level - 1}"]["element_count"]
    nesting = source["nested_connectivity"]
    with np.load(checked(plan, source["plan_sha256"])) as db:
        parents, added, edges = (
            db["parents"],
            db["appended_parents"],
            int(db["offsets"][-1]),
        )
    fc.require(
        len(parents) == nesting["split_parents"]
        and coarse + len(added) == len(cells)
        and hashlib.sha256(added).hexdigest() == nesting["appended_parents_sha256"]
        and np.array_equal(added[:edges], parents[:edges])
        and np.array_equal(added[edges:], np.repeat(parents[edges:], 2)),
        "Changed parent map",
    )
    kind = np.zeros(len(cells), np.uint8)
    kind[parents[:edges]], kind[parents[edges:]] = 1, 2
    kind[coarse:] = kind[added]
    flags = {
        k: np.empty(len(cells), bool)
        for k in (
            "touches_patch",
            "touches_exterior",
            "condition_le_100",
            "condition_gt_100000",
        )
    }
    volume = np.empty(len(cells))
    for i in range(0, len(cells), fc.BLOCK):
        sl = slice(i, i + fc.BLOCK)
        ids = cells[sl]
        flags["touches_patch"][sl] = patch[ids].any(1)
        flags["touches_exterior"][sl] = (ids < count).any(1)
        x = v[ids]
        jac = x[:, 1:] - x[:, :1]
        vol = volume[sl]
        vol[:] = np.linalg.det(jac) / 6
        for j in np.union1d(
            protected[(protected >= i) & (protected < i + len(ids))] - i,
            np.flatnonzero(~np.isfinite(vol) | (vol <= 0)),
        ):
            vol[j] = volume_exact(x[j])
        cond = np.linalg.cond(jac)
        flags["condition_le_100"][sl] = cond <= 100
        flags["condition_gt_100000"][sl] = cond > 100000
    fc.require((volume > 0).all() and np.isfinite(volume).all(), "Invalid volume")
    flags.update(edge_children=kind == 1, face_children=kind == 2, unchanged=kind == 0)
    return volume, flags, added


def measure(work, case, record, marked, volume, groups, added, level):
    n = len(volume)

    def field(level, count):
        src = work / f"compare{level}/stress-{case}.npy"
        a = np.load(
            checked(src, record[f"H{level}"]["stress_npy_sha256"]), mmap_mode="r"
        )
        fc.require(
            a.dtype == np.float64 and a.flags.c_contiguous and a.shape == (count, 6),
            "Stress layout",
        )
        return a

    old = field(level - 1, n - len(added))
    fine = field(level, n)
    delta = np.empty(n)
    # Read the fine field sequentially to keep the working set bounded.
    with Path(fine.filename).open("rb") as stream:
        stream.seek(fine.offset)
        for i in range(0, n, fc.BLOCK):
            j = min(n, i + fc.BLOCK)
            s = np.fromfile(stream, dtype="<f8", count=(j - i) * 6).reshape(-1, 6)
            delta[i:j] = volume[i:j] * fc.density(
                s - fc.mapped_stress(old, added, i, j)
            )
    expected = record[f"H{level - 1}_to_H{level}"][
        "stress_difference_compliance_energy_Nmm"
    ]
    fc.require(
        (delta >= 0).all() and math.isclose(delta.sum(), expected, rel_tol=1e-12),
        "Energy mismatch",
    )
    del old, fine
    peak = record[f"H{level}"]["peak_element_one_based"] - 1
    worst = int(delta.argmax())
    jumps = np.load(
        checked(work / f"jumps-h{level}-1/{case}-indicator.npy", marked["npy_sha256"])
    )
    fc.require(
        jumps.shape == (n,)
        and (jumps >= 0).all()
        and math.fsum(jumps) == marked["total"],
        "Marking mismatch",
    )

    def cell(k):
        return {
            "element_one_based": int(k + 1),
            "volume_mm3": float(volume[k]),
            "increment_share": float(delta[k] / expected),
            "memberships": [key for key, mask in groups.items() if mask[k]],
        }

    return {
        "increment_Nmm": float(delta.sum()),
        "jump_total": marked["total"],
        "von_mises_peak": cell(peak),
        "largest_increment": cell(worst),
        "shares": {
            key: {
                "increment": float(delta[mask].sum() / expected),
                "jump": float(jumps[mask].sum() / marked["total"]),
            }
            for key, mask in groups.items()
        },
    }


def run(data, work, plan, output, level, comparison_sha256, marking_sha256):
    fc.require(level >= 13, "Target must use a mixed parent map")
    record = published(f"h{level}-results", comparison_sha256)
    marking = published(f"jumps-h{level}", marking_sha256)
    fc.require(
        record["status"] == "complete_two_case_reconstruction_global_checks_passed"
        and marking["status"] == f"complete_H{level}_interior_ranking"
        and marking["source_assembly_sha256"] == record["source"]["assembly_sha256"]
        and record["stress_order"] == ["xx", "yy", "zz", "xy", "xz", "yz"]
        and record["stress_units"] == "MPa"
        and marking["comparison_sha256"] == comparison_sha256
        and marking["mesh"] == record["source"][f"H{level}"]
        and (record["E_MPa"], record["nu"]) == (fc.E, fc.NU),
        "Incomplete reference",
    )
    volume, groups, added = classify(data, work, plan, record["source"], level)
    fc.require(
        sum(groups[k].sum() for k in ("edge_children", "face_children", "unchanged"))
        == len(volume),
        "Incomplete partition",
    )
    print("Classified", len(volume), f"H{level} cells", flush=True)
    cases = {}
    for key in fc.CASES:
        data_case = record["cases"][key]
        fc.require(
            data_case["packet_global_checks_passed"]
            and data_case[f"H{level}"]["stress_npy_sha256"]
            == marking["stress_sha256"][key],
            "Wrong case",
        )
        cases[key] = measure(
            work, key, data_case, marking["vectors"][key], volume, groups, added, level
        )
    fc.save(
        output,
        {
            "level": level,
            "scope": f"H{level - 1} to H{level} full stress difference and H{level} interior traction jumps. These are separate diagnostics. Neither estimates absolute discretization error.",
            "groups": "Edge children, face children and unchanged cells partition the fine mesh. Other groups overlap. Touching means sharing at least one node. Patch includes prescribed or loaded nodes. Condition uses the serialized raw Jacobian 2-norm condition number in stored vertex order.",
            "script_sha256": fc.sha(Path(__file__)),
            "comparison_sha256": comparison_sha256,
            "marking_sha256": marking_sha256,
            "cells": len(volume),
            "counts": {key: int(mask.sum()) for key, mask in groups.items()},
            "cases": cases,
        },
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("data", "work", "plan", "output"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--level", type=int, required=True)
    parser.add_argument("--comparison-sha256", required=True)
    parser.add_argument("--marking-sha256", required=True)
    run(**vars(parser.parse_args()))
