"""Nested whole-carrier refinement around the boundaries of the two clamp patches."""

import argparse
import ctypes as ct
import json
from hashlib import sha256
from pathlib import Path

import coupled as cp
import cycle
import direct
import fitted as fit
import numpy as np
from h8 import require
from scipy.spatial import cKDTree


def perimeter(cells, fixed):
    """Identify boundary nodes on the union of complete +Y fixed faces."""
    faces = cells[:, [2, 3, 6, 7]]
    faces = faces[fixed[faces].all(1)]
    edges = faces[:, [[0, 1], [1, 3], [2, 3], [0, 2]]].reshape(-1, 2)
    unique, counts = np.unique(np.sort(edges, axis=1), axis=0, return_counts=True)
    require(len(faces) > 0 and (counts <= 2).all(), "Invalid clamp faces")
    _edge, degree = np.unique(unique[counts == 1], return_counts=True)
    require((degree == 2).all(), "Open or branching clamp boundary")
    return unique[counts == 1]


def transfer(P):
    """Compose trilinear rows without treating unequal weights as an average."""
    P.sort_indices()
    width = np.diff(P.indptr).astype(np.int32)
    require(
        (width >= 1).all()
        and (width <= 8).all()
        and np.all(P.data > 0)
        and np.all(P.sum(axis=1).A1 == 1),
        "Invalid multilevel map",
    )
    support = np.full((len(width), 8), -1, np.int32)
    weights = np.zeros_like(support, dtype=float)
    take = np.arange(8) < width[:, None]
    support[take] = P.indices
    weights[take] = P.data
    return support, width, weights


def solve(solver, packed, mid, domain, K, seed):
    x, c, fixed, load, masters, P = domain
    n = len(x) - len(masters)
    C = cp.constraints(len(x), masters)
    require(
        (C @ P[:n] != P).nnz == 0
        and not load[:, n:].any()
        and np.allclose(C @ x[:n], x, atol=1e-12, rtol=0),
        "Trace mismatch",
    )
    ff = fixed.copy()
    ff[n:] = True
    u = seed.copy()
    u[:, n:] = 0
    require(
        u.shape == load.shape
        and not u[:, ff].any()
        and u.dtype == np.float64
        and np.isfinite(u).all(),
        "Invalid initial conditions",
    )
    ids, w, weights = transfer(P)
    fine = (*cp.sorted_blocks(c, K), ids, w, ff)
    trace = cycle.native(solver, packed, mid, fine, load, u, masters, weights)
    require(not u[:, ff].any(), "Unexpected dependent unknown")
    return np.stack([C @ v[:n] for v in u]), trace, C


def run(root, library, kernel, reference, parent_path, folder, fields=None, level=2):
    solver = ct.CDLL(str(kernel.resolve()))
    study, c0, oldfixed, grid, regular, c, ids, prolong, x, fixed, rhs = cp.baseline(
        root, library, reference
    )
    first = cKDTree(x[fixed]).query(x[c].mean(1))[0] < 5
    x1, c1, b1, P1, m1, i1 = cp.mesh(x, c, fixed, first, regular)
    f1 = np.zeros((2, len(x1), 3))
    f1[:, i1] = rhs
    segments = x1[perimeter(c1[-8 * int(first.sum()) :], b1)]
    require(
        len(segments) == 576 and np.all(segments[:, :, 1] == 36), "Changed perimeter"
    )
    masks = [first]
    for step in range(2, level + 1):
        edge = np.unique(segments.reshape(-1, 3), axis=0)
        require(
            len(edge) == len(segments) and np.all(cKDTree(x1[b1]).query(edge)[0] == 0),
            "Missing perimeter node",
        )
        # Subdivide the actual clamp boundary. Edges of the refined volume
        # inside the fixed patch must never be added to this perimeter.
        radius = 1.5 / 2 ** (step - 2)
        take = np.zeros(len(c1), bool)
        ends = np.flatnonzero(np.abs(x1[c1[:, 0], 0]) > 340)
        take[ends] = cKDTree(edge).query(x1[c1[ends]].mean(1))[0] < radius
        require(
            not take[: -8 * int(masks[-1].sum())].any()
            and not np.isin(c1[take], m1).any()
            and not f1[:, c1[take]].any(),
            "Changed edge region or insufficient transition width",
        )
        x2, c2, b2, P2, m2, i2 = cp.mesh(x1, c1, b1, take, P1 @ regular, m1)
        f2 = np.zeros((2, len(x2), 3))
        f2[:, i2] = f1
        if step < level:
            masks.append(take)
            x1, c1, b1, P1, m1, f1 = x2, c2, b2, P2 @ P1, m2, f2
            half = segments.mean(1)
            segments = np.concatenate(
                [np.stack([segments[:, j], half], axis=1) for j in (0, 1)]
            )
    parent = json.loads(parent_path.read_bytes())
    require(
        parent["retained_stl_sha256"] == fit.NEW_SHA
        and parent["coordinates_sha256"] == sha256(x1).hexdigest()
        and parent["elements_sha256"] == sha256(c1).hexdigest()
        and parent["E_MPa"] == study["E_MPa"]
        and parent["nu"] == study["nu"],
        "Unverified parent",
    )
    n1, n2 = len(x1) - len(m1), len(x2) - len(m2)
    C1 = cp.constraints(len(x1), m1)
    C2 = cp.constraints(len(x2), m2)
    nested = P2 @ C1
    require(
        (C2 @ nested[:n2] != nested).nnz == 0
        and np.all(i2[:n1] < n2)
        and np.array_equal(b2[i2], b1)
        and np.all((nested @ b1[:n1].astype(float))[b2] == 1)
        and all(
            np.array_equal(nested.T @ a, b[:n1]) for a, b in zip(f2, f1, strict=True)
        ),
        "Non-nested fields or loads",
    )
    out = {
        "scope": f"Whole carrier, {radius:g} mm band by cell-centre distance to a fixed perimeter node. Partial refinement only.",
        "manufacturing_authorized": False,
        "retained_stl_sha256": fit.NEW_SHA,
        "source_coordinates_sha256": parent["coordinates_sha256"],
        "source_elements_sha256": parent["elements_sha256"],
        "coordinates_sha256": sha256(x2).hexdigest(),
        "elements_sha256": sha256(c2).hexdigest(),
        "nominal_pitches_mm": [0.75 / 2**j for j in range(level + 1)],
        "perimeter_nodes": len(edge),
        "parents_split": int(take.sum()),
        "cells": len(c2),
        "nodes": len(x2),
        "dependent_nodes": len(m2),
        "dependent_edges": int((m2[:, 2] < 0).sum()),
        "dependent_faces": int((m2[:, 2] >= 0).sum()),
        "fixed_independent_nodes": int(b2[:n2].sum()),
        "fixed_dependent_nodes": int(b2[n2:].sum()),
        "free_dofs": 3 * int((~b2[:n2]).sum()),
        "E_MPa": parent["E_MPa"],
        "nu": parent["nu"],
    }
    print("Rim", out, flush=True)
    K2, vol = fit.stiffness(x2, c2)
    require(abs(vol / study["volume_mm3"] - 1) < 1e-10, "Volume mismatch")
    out["volume_mm3"] = vol
    K1 = cp.project(K2, take)
    km = K1
    for mask in reversed(masks):
        km = cp.project(km, mask)
    coarse = fit.submatrix(km, grid, ids)
    packed = direct.assemble(c0, np.arange(len(c0)), ~oldfixed, coarse)
    del coarse
    mid = (c, km, *cp.slots(prolong, oldfixed), fixed)
    seed = np.load(folder / "u.npy", allow_pickle=False)
    print("Re-equilibrating parent", flush=True)
    u1, trace1, _ = solve(solver, packed, mid, (x1, c1, b1, f1, m1, P1), K1, seed)
    del K1
    guess = np.stack([P2 @ v for v in u1])
    before = fit.recover(x2, c2, b2, f2, guess, constraints=nested, original=i2[:n1])
    out["composite_reference"] = before
    print("Solving fine", before, flush=True)
    u, trace, _ = solve(solver, packed, mid, (x2, c2, b2, f2, m2, P2 @ P1), K2, guess)
    del km, mid, K2, packed
    out["cases"] = fit.recover(x2, c2, b2, f2, u, guess, constraints=C2)
    for i, key in enumerate(fit.NAMES):
        r = out["cases"][key]
        prior = before[key]
        prior.update(
            iterations=int(trace1[i, 0]),
            recursive_residual=trace1[i, 1],
            original_work_Nmm=parent["cases"][key]["work_Nmm"],
        )
        r.update(
            iterations=int(trace[i, 0]),
            recursive_residual=trace[i, 1],
            work_change_pct=100 * (r["work_Nmm"] / prior["work_Nmm"] - 1),
        )
        require(
            abs(r["previous_work_Nmm"] / prior["work_Nmm"] - 1) < 1e-12
            and r["work_change_pct"] > 0,
            "Unexpected work sequence",
        )
        print(key, r, flush=True)
    if fields:
        fields.mkdir()
        for key, arr in {
            "u": u,
            "guess": guess,
            "xyz": x2,
            "cells": c2,
            "fixed": b2,
            "masters": m2,
        }.items():
            np.save(fields / (key + ".npy"), arr, allow_pickle=False)
    return out


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in (
        "root",
        "library",
        "kernel",
        "reference",
        "parent",
        "folder",
        "output",
    ):
        p.add_argument(name, type=Path)
    p.add_argument("--fields", type=Path)
    p.add_argument("--level", type=int, choices=[2, 3], default=2)
    a = p.parse_args()
    d = run(
        a.root, a.library, a.kernel, a.reference, a.parent, a.folder, a.fields, a.level
    )
    with a.output.open("x") as stream:
        json.dump(d, stream, indent=2, allow_nan=False)
        stream.write("\n")
