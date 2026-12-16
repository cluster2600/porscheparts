"""Calibrate interior-node relaxation on already verified mixed P1 plans.

python -B mixed_gain.py WORK PLAN.npz NEW_DIR --level 13 \
    --comparison-sha256 DIGEST --verification-sha256 DIGEST

With the old displacements fixed the new-node equations decouple by star.
The score r.T @ solve(K, r) is twice the decrease in potential energy.
The exterior loads do no additional work during this restricted solve.
The old-node-fixed norm is a diagnostic for this particular set of stars.
"""

import argparse
import hashlib
import json
import math
from pathlib import Path

import full_compare as fc
import local_increment as li

# isort: split
import numpy as np

from energy_map import checked, volume_exact


def terms(x, u, slots, weights):
    # At support node j replace N_j by N_j / w_j in the child
    # of volume w_j * V to obtain the new shape function.
    d = x[:, 1:] - x[:, :1]
    vol = np.abs(np.linalg.det(d)) / 6
    fc.require((vol > 0).all(), "Parent volume")
    g = np.linalg.inv(d)
    shape = np.concatenate((-g.sum(2)[:, None], g.swapaxes(1, 2)), axis=1)
    b = shape[np.arange(len(x))[:, None], slots]
    h = b.swapaxes(1, 2) @ (b / weights[:, :, None])
    k = (fc.LAM + fc.MU) * h
    k[:, range(3), range(3)] += fc.MU * np.trace(h, axis1=1, axis2=2)[:, None]
    grad = np.einsum("nji,nick->njck", g, u[:, 1:] - u[:, :1])
    stress = fc.MU * (grad + grad.swapaxes(1, 2))
    stress[:, range(3), range(3)] += fc.LAM * np.einsum("niik->nk", grad)[:, None]
    r = -np.einsum("nijk,ni->njk", stress, b.sum(1))
    return k * vol[:, None, None], r * vol[:, None, None]


def controls():
    rng = np.random.default_rng(1110)
    x = rng.normal(size=(80, 4, 3))
    u = rng.normal(size=(80, 4, 3, 2))
    t = rng.uniform(0.03, 0.97, 80)
    a = terms(x, u, np.tile([0, 1], (80, 1)), np.stack([1 - t, t], axis=1))
    b = li.star_terms(x, u, t)
    for y, z in zip(a, b, strict=True):
        np.testing.assert_allclose(y, z, rtol=1e-10, atol=1e-7)
    w = np.tile([0.25, 0.125, 0.625], (80, 1))
    idx = np.sort(np.argsort(rng.normal(size=(80, 4)), axis=1)[:, :3], axis=1)
    k, r = terms(x, u, idx, w)
    for i in range(len(x)):
        kk = np.zeros((3, 3))
        rr = np.zeros((3, 2))
        for j in idx[i]:
            y, z = x[i].copy(), u[i].copy()
            y[j] = w[i] @ x[i, idx[i]]
            z[j] = np.einsum("i,ick->ck", w[i], u[i, idx[i]])
            d = np.column_stack((np.ones(4), y))
            G = np.linalg.inv(d)[1:, :]
            V = abs(np.linalg.det(d)) / 6
            a = G[:, j]
            kk += ((fc.LAM + fc.MU) * np.outer(a, a) + fc.MU * (a @ a) * np.eye(3)) * V
            for case in range(2):
                grad = G @ z[:, :, case]
                sigma = fc.MU * (grad + grad.T) + fc.LAM * np.trace(grad) * np.eye(3)
                rr[:, case] -= V * (sigma @ a)
        np.testing.assert_allclose(k[i], kk, rtol=1e-8, atol=1e-6)
        np.testing.assert_allclose(r[i], rr, rtol=1e-8, atol=1e-6)
    return {"edge_parent_checks": len(x), "face_parent_checks": len(x)}


def gather(vertices, cells, u, offsets, nodes, weights):
    gain = np.empty((len(nodes), 2))
    fc.require(
        offsets.shape == (len(nodes) + 1,)
        and offsets[0] == 0
        and (np.diff(offsets) > 0).all()
        and len(cells) == offsets[-1],
        "Star ranges",
    )
    fc.require(
        weights.shape == nodes.shape
        and np.all(weights > 0)
        and np.allclose(weights.sum(1), 1, rtol=0, atol=1e-14),
        "Barycentric weights",
    )
    for start in range(0, len(nodes), 4096):
        stop = min(start + 4096, len(nodes))
        local = offsets[start : stop + 1] - offsets[start]
        rep = np.repeat(np.arange(stop - start), np.diff(local))
        c = cells[offsets[start] : offsets[stop]]
        matches = c[:, None, :] == nodes[start:stop][rep, :, None]
        fc.require((matches.sum(2) == 1).all(), "Incidence mismatch")
        k, r = terms(vertices[c], u[c], matches.argmax(2), weights[start:stop][rep])
        K = np.add.reduceat(k, local[:-1], axis=0)
        R = np.add.reduceat(r, local[:-1], axis=0)
        du = np.linalg.solve(K, R)
        gain[start:stop] = (R * du).sum(1)
    fc.require((gain >= 0).all() and np.isfinite(gain).all(), "Invalid gain")
    return gain


def geometry(work, level, mesh):
    folder = work / f"geo{level}/decoded"
    v, c = (
        np.load(folder / (name + ".npy"), mmap_mode="r")
        for name in ("vertices", "cells")
    )
    fc.require(
        v.shape == (mesh["vertex_count"], 3)
        and c.shape == (mesh["element_count"], 4)
        and v.dtype == np.float64
        and c.dtype == np.int64
        and hashlib.sha256(v).hexdigest() == mesh["serialized_vertex_bytes_sha256"]
        and hashlib.sha256(c).hexdigest() == mesh["connectivity_i8_bytes_sha256"],
        "Geometry mismatch",
    )
    return v, c


def volumes(work, level, source):
    v, c = geometry(work, level, source[f"H{level}"])
    protected = np.load(checked(work / "protected.npy", source["protected_npy_sha256"]))
    vol = np.empty(len(c))
    for i in range(0, len(c), fc.BLOCK):
        x = v[c[i : i + fc.BLOCK]]
        a = vol[i : i + fc.BLOCK]
        a[:] = np.linalg.det(x[:, 1:] - x[:, :1]) / 6
        for j in np.union1d(
            protected[(protected >= i) & (protected < i + len(x))] - i,
            np.flatnonzero((a <= 0) | ~np.isfinite(a)),
        ):
            a[j] = volume_exact(x[j])
    fc.require((vol > 0).all() and np.isfinite(vol).all(), "Fine cell volume")
    return vol


def measured(work, case, level, record, volume, added):
    def stress(k, n):
        p = work / f"compare{k}/stress-{case}.npy"
        a = np.load(checked(p, record[f"H{k}"]["stress_npy_sha256"]), mmap_mode="r")
        fc.require(
            a.shape == (n, 6) and a.dtype == np.float64 and a.flags.c_contiguous,
            "Stress layout",
        )
        return a

    n = len(volume)
    old = stress(level - 1, n - len(added))
    fine = stress(level, n)
    delta = np.empty(n)
    with Path(fine.filename).open("rb") as stream:
        stream.seek(fine.offset)
        for i in range(0, n, fc.BLOCK):
            j = min(n, i + fc.BLOCK)
            s = np.fromfile(stream, dtype="<f8", count=(j - i) * 6).reshape(-1, 6)
            delta[i:j] = volume[i:j] * fc.density(
                s - fc.mapped_stress(old, added, i, j)
            )
    total = record[f"H{level - 1}_to_H{level}"][
        "stress_difference_compliance_energy_Nmm"
    ]
    fc.require(
        (delta >= 0).all()
        and total > 0
        and math.isclose(delta.sum(), total, rel_tol=1e-12),
        "Complete energy mismatch",
    )
    return delta


def by_star(delta, parents, offsets, n_faces):
    """Group first children in parent slots and all their appended siblings."""
    k = offsets[-1]
    n = len(delta) - k - 4 * n_faces
    extra = delta[n:]
    per_parent = delta[parents]
    per_parent[:k] += extra[:k]
    per_parent[k:] += extra[k:].reshape(-1, 2).sum(1)
    return np.add.reduceat(per_parent, np.r_[offsets[:-1], k + 2 * np.arange(n_faces)])


def summarize(gain, jump, actual, edge_count, work, energy):
    total = gain.sum()
    fc.require(
        total > 0 and jump.sum() > 0 and actual.sum() <= energy * (1 + 1e-12),
        "Invalid totals",
    )
    top = {}
    for name, score in [("gain", gain), ("jump", jump)]:
        order = np.argsort(-score, kind="stable")
        for q in (1, 10):
            ids = order[: max(1, round(len(order) * q / 100))]
            top[f"top_{q}pct_by_{name}"] = {
                "stars": len(ids),
                "local_gain_share": float(gain[ids].sum() / total),
                "full_correction_share": float(actual[ids].sum() / energy),
            }
    return {
        "work_gain_Nmm": float(total),
        "edge_gain_Nmm": float(gain[:edge_count].sum()),
        "face_gain_Nmm": float(gain[edge_count:].sum()),
        "old_nodes_fixed_norm_percent": 100 * math.sqrt(total / (work + total)),
        "full_correction_energy_Nmm": energy,
        "local_to_full_energy_ratio": float(total / (2 * energy)),
        "selected_jump_share_edges": float(jump[:edge_count].sum() / jump.sum()),
        "children_full_correction_share": float(actual.sum() / energy),
        "ranking": top,
    }


def run(work, plan, output, level, comparison_sha256, verification_sha256):
    fc.require(level >= 13, "Mixed target level")
    coarse, fine = f"H{level - 1}", f"H{level}"
    cmp = json.loads(
        checked(work / f"compare{level}/result.json", comparison_sha256).read_text()
    )
    src = cmp["source"]
    rec = json.loads(
        checked(plan.with_name("verification.json"), verification_sha256).read_text()
    )
    jdir = work / f"jumps-h{level - 1}-1"
    mark = json.loads(
        checked(jdir / "result.json", src[coarse + "_marking_sha256"]).read_text()
    )
    fc.require(
        rec["status"] == "plan_verified_for_assembly"
        and rec["marking_sha256"] == src[coarse + "_marking_sha256"]
        and rec["plan_sha256"] == src["plan_sha256"]
        and verification_sha256 == src["verification_sha256"]
        and mark["comparison_sha256"] == src[coarse + "_comparison_sha256"]
        and mark["mesh"] == src[coarse]
        and rec["source_assembly_sha256"]
        == mark["source_assembly_sha256"]
        == src[coarse + "_assembly_sha256"]
        and mark["status"] == f"complete_{coarse}_interior_ranking"
        and cmp["status"] == "complete_two_case_reconstruction_global_checks_passed"
        and cmp["stress_order"] == ["xx", "yy", "zz", "xy", "xz", "yz"]
        and cmp["stress_units"] == "MPa"
        and (cmp["E_MPa"], cmp["nu"]) == (fc.E, fc.NU)
        and all(cmp["cases"][key]["packet_global_checks_passed"] for key in fc.CASES),
        "Incomplete verification",
    )
    output.mkdir(mode=0o700)
    checks = controls()
    v, c = geometry(work, level - 1, src[coarse])
    with np.load(checked(plan, rec["plan_sha256"])) as p:
        parents, added, offsets = p["parents"], p["appended_parents"], p["offsets"]
        edges, faces = p["edges"], p["faces"]
        t = p["numerators"] / p["denominators"]
        coeff = p["face_numerators"]
    k = offsets[-1]
    fc.require(
        hashlib.sha256(added).hexdigest()
        == src["nested_connectivity"]["appended_parents_sha256"]
        and len(parents) == k + 2 * len(faces)
        and len(c) + len(added) == src[fine]["element_count"]
        and np.array_equal(added[:k], parents[:k])
        and np.array_equal(added[k:], np.repeat(parents[k:], 2)),
        "Parent mapping",
    )
    fc.require(len(v) < 2**31, "Vertex index range")
    tets = c[parents].astype(np.int32)
    del c
    u = np.empty((len(v), 3, 2))
    for i, key in enumerate(fc.CASES):
        u0, dig = fc.read_solver(work / f"solve{level - 1}", key, len(v))
        fc.require(
            dig == cmp["cases"][key][coarse + "_u_sha256"], "Displacement mismatch"
        )
        u[:, :, i] = u0
        del u0
    eg = gather(v, tets[:k], u, offsets, edges, np.stack([1 - t, t], axis=1))
    fg = gather(
        v,
        tets[k:],
        u,
        2 * np.arange(len(faces) + 1),
        faces,
        coeff / coeff.sum(1)[:, None],
    )
    gains = np.concatenate((eg, fg))
    del v, tets, u, eg, fg, edges, coeff, t
    print("Calibrating", len(gains), "stars", flush=True)
    vol = volumes(work, level, src)
    cases = {}
    for i, key in enumerate(fc.CASES):
        record = cmp["cases"][key]
        delta = measured(work, key, level, record, vol, added)
        actual = by_star(delta, parents, offsets, len(faces))
        del delta
        indicator = np.load(
            checked(jdir / f"{key}-indicator.npy", mark["vectors"][key]["npy_sha256"])
        )
        jump = np.add.reduceat(
            indicator[parents], np.r_[offsets[:-1], k + 2 * np.arange(len(faces))]
        )
        del indicator
        fc.require(
            math.isclose(jump.sum(), rec["indicators"][key]["selected"], rel_tol=1e-11),
            "Marking score",
        )
        change = record[coarse + "_to_" + fine]
        cases[key] = summarize(
            gains[:, i],
            jump,
            actual,
            len(offsets) - 1,
            record[coarse]["external_work_Nmm"],
            change["stress_difference_compliance_energy_Nmm"],
        )
        cases[key]["full_norm_percent"] = change["increment_percent"]
        print(
            key,
            cases[key]["old_nodes_fixed_norm_percent"],
            change["increment_percent"],
            flush=True,
        )
    fc.save(
        output / "result.json",
        {
            "scope": "Old nodes fixed. Work-equivalent gain is twice the potential energy decrease. The norm uses gain divided by prior external work plus gain, then the square root. No convergence claim.",
            "ranking": "Selected stars only, sorted separately for each load. Top counts rounded to nearest. Full correction shares include all children of those stars divided by the whole-mesh energy increment.",
            "level": level,
            "script_sha256": fc.sha(Path(__file__)),
            "controls": checks,
            "comparison_sha256": comparison_sha256,
            "verification_sha256": verification_sha256,
            "marking_sha256": rec["marking_sha256"],
            "plan_sha256": rec["plan_sha256"],
            "stars": {"edges": len(offsets) - 1, "faces": len(faces)},
            "cases": cases,
        },
    )


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    for name in ("work", "plan", "output"):
        ap.add_argument(name, type=Path)
    ap.add_argument("--level", type=int, required=True)
    ap.add_argument("--comparison-sha256", required=True)
    ap.add_argument("--verification-sha256", required=True)
    run(**vars(ap.parse_args()))
