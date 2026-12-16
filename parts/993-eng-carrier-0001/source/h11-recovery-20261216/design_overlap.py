"""Track low-energy material in 3D through the verified mixed parent map.

For each load, use the design screen's normalization. Count a fine element
only in proportion to the lesser of its selected fraction and its parent's.
This is an accounting diagnostic on the existing geometry and loads.
"""

import argparse
import hashlib
import json
import math
from pathlib import Path

import numpy as np
import design_screen as ds
import energy_map as em


def intersect(coarse, fine, appended):
    n = len(coarse)
    em.check(
        len(fine) == n + len(appended)
        and appended.ndim == 1
        and appended.dtype == np.int64
        and appended.min() >= 0
        and appended.max() < n,
        "Wrong stress parent range",
    )
    common = np.minimum(coarse, fine[:n])
    return np.concatenate([common, np.minimum(coarse[appended], fine[n:])])


def read(work, level, pin):
    folder = work / f"design{level}"
    screen = json.loads((folder / "result.json").read_text())
    root = work / f"compare{level}"
    comparison = json.loads(em.checked(root / "result.json", pin).read_text())
    mesh = work / f"geo{level}/decoded"
    contract = comparison["source"][f"H{level}"]
    em.check(
        screen["comparison_sha256"] == pin
        and screen["material_density_kg_m3"] == ds.RHO_KG_M3
        and comparison["status"]
        == "complete_two_case_reconstruction_global_checks_passed",
        "Mismatched sensitivity study",
    )
    v, c = [
        np.load(mesh / f"{name}.npy", mmap_mode="r") for name in ("vertices", "cells")
    ]
    em.check(
        hashlib.sha256(v).hexdigest() == contract["serialized_vertex_bytes_sha256"]
        and hashlib.sha256(c).hexdigest() == contract["connectivity_i8_bytes_sha256"],
        "Geometry changed",
    )
    protected = np.load(em.checked(work / "protected.npy", em.PROTECTED))
    vol = em.grid(v, c, protected)[0]
    del v, c
    fields = {}
    for name in em.CASES:
        ref = comparison["cases"][name][f"H{level}"]
        stress = np.load(
            em.checked(root / f"stress-{name}.npy", ref["stress_npy_sha256"]),
            mmap_mode="r",
        )
        fields[name] = np.empty_like(vol)
        for i in range(0, len(vol), em.CHUNK):
            sl = slice(i, i + em.CHUNK)
            fields[name][sl] = em.energy_density(
                stress[sl], comparison["E_MPa"], comparison["nu"]
            )
        del stress
    totals, score = ds.normalized_score(vol, fields)
    selected, cut = ds.low_volume(vol, score, np.argsort(score), 0.10)
    em.check(
        cut == screen["low_volume"]["10"]["maximum_normalized_density"],
        "Quantile mismatch",
    )
    return selected / vol, vol, fields, totals, comparison


def run(work, plan, output, level, pin):
    em.check(level >= 13, "Expected a mixed refinement")
    output.mkdir(mode=0o700)
    fine, v, fields, totals, comparison = read(work, level, pin)
    src = comparison["source"]
    coarse_pin = src[f"H{level - 1}_comparison_sha256"]
    coarse, old_v, _, _, old = read(work, level - 1, coarse_pin)
    em.check(
        src[f"H{level - 1}"] == old["source"][f"H{level - 1}"],
        "Different source geometry",
    )
    with np.load(em.checked(plan, src["plan_sha256"])) as p:
        appended = p["appended_parents"]
    em.check(
        hashlib.sha256(appended).hexdigest()
        == src["nested_connectivity"]["appended_parents_sha256"],
        "Wrong map",
    )
    common = intersect(coarse, fine, appended)
    before = float(old_v @ coarse)
    after = float(v @ fine)
    transferred = float(v[: len(coarse)] @ coarse + v[len(coarse) :] @ coarse[appended])
    em.check(
        math.isclose(before, transferred, rel_tol=1e-9)
        and math.isclose(after, before, rel_tol=1e-9),
        "Volume not conserved",
    )
    overlap = ds.summary(common * v, float(v.sum()), fields, totals)
    em.check(
        0 <= overlap["volume_mm3"] <= min(after, transferred) * (1 + 1e-10),
        "Impossible intersection",
    )
    em.save(
        output / "result.json",
        dict(
            scope="Cell-wise persistence of the low 10% by volume. Ties use the lesser proportional membership. No mass removal inferred.",
            source_level=level - 1,
            fine_level=level,
            source_comparison_sha256=coarse_pin,
            comparison_sha256=pin,
            plan_sha256=src["plan_sha256"],
            script_sha256=em.sha(Path(__file__)),
            screens_sha256={
                str(k): em.sha(work / f"design{k}/result.json")
                for k in (level - 1, level)
            },
            source_low_mm3=before,
            transferred_low_mm3=transferred,
            fine_low_mm3=after,
            retained_fraction=overlap["volume_mm3"] / before,
            common_on_fine=overlap,
        ),
    )
    print(overlap, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("work", "plan", "output"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--level", type=int, required=True)
    parser.add_argument("--comparison-sha256", required=True)
    a = parser.parse_args()
    run(a.work, a.plan, a.output, a.level, a.comparison_sha256)
