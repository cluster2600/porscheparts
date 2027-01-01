"""Couple the refined end volumes to the complete carrier on a fixed geometry.

The two compared fields are re-equilibrated using the same quadrature on the
same set of leaves. The support of each hanging node is checked as a whole.
"""

import argparse
import ctypes as ct
import json
from hashlib import sha256
from pathlib import Path

import clamp
import cycle
import direct
import fitted as fit
import h8 as h
import numpy as np
import rescan
from h8 import CORNERS, require
from scipy import sparse
from scipy.spatial import cKDTree


def mesh(x, cells, fixed, take, regular, prior=None):
    """Split marked bricks and identify edge/face neighbours on the original mesh."""
    require(
        take.dtype == bool and take.shape == (len(cells),) and take.any(),
        "Invalid refinement mask",
    )
    n = len(x)
    _, child, supports, lock = clamp.refine(cells[take], x, fixed)
    original = supports[0].ravel()
    untouched = cells[~take]
    marked = np.zeros(n, bool)
    marked[original] = True
    adjacent = untouched[marked[untouched].sum(1) >= 2]
    # An edge or face must actually belong to a single untouched brick.
    # Testing each of its corners separately overconstrains concave cuts.
    hanging = np.zeros(n + len(lock) - len(original), bool)
    start = n
    for width, rows in zip((2, 4), supports[1:3], strict=True):
        exterior = set()
        for axis in range(3):
            if width == 2:
                pairs = [
                    [i, i ^ (4 >> axis)] for i in range(8) if CORNERS[i, axis] == 0
                ]
            else:
                pairs = [np.flatnonzero(CORNERS[:, axis] == side) for side in (0, 1)]
            for pair in pairs:
                face = adjacent[:, pair]
                exterior.update(map(tuple, np.sort(face[marked[face].all(1)], axis=1)))
        hanging[start : start + len(rows)] = [tuple(row) in exterior for row in rows]
        start += len(rows)
    ids = np.concatenate(
        [np.arange(n, dtype=np.int32), *(a.ravel() for a in supports[1:])]
    )
    w = np.concatenate(
        [
            np.ones(n, np.int32),
            *(np.full(len(a), a.shape[1], np.int32) for a in supports[1:]),
        ]
    )
    P = sparse.csr_matrix(
        (np.repeat(1.0 / w, w), ids, np.r_[0, np.cumsum(w)]), shape=(len(w), n)
    )
    # Keep the independent nodes in spatial order for disjoint parallel slabs.
    if prior is not None:
        # Refine strictly inside the previous patch. This keeps a 2:1 interface
        # and prevents an old dependent row becoming a master of a new row.
        require(original.max() < n - len(prior), "Unbalanced refinement")
        hanging[n - len(prior) : n] = True
    perm = np.lexsort((*reversed((P @ regular).T), hanging))
    index = np.empty(len(w), np.int32)
    index[perm] = np.arange(len(w))
    nc = len(original)
    local = np.r_[original, np.arange(n, len(w), dtype=np.int32)]
    conn = index[np.vstack((untouched, local[child]))]
    locked = np.r_[fixed, lock[nc:]][perm]
    P = P[perm]
    count = int(hanging.sum())
    new = np.flatnonzero(perm[len(w) - count :] >= n)
    rows = P[len(w) - count + new]
    masters = np.full((count, 4), -1, np.int32)
    slots = np.arange(4) < np.diff(rows.indptr)[:, None]
    masters[new[np.nonzero(slots)[0]], np.nonzero(slots)[1]] = index[rows.indices]
    if prior is not None:
        inherited = index[n - len(prior) : n] - (len(w) - count)
        masters[inherited] = np.where(prior < 0, -1, index[prior])
    require(np.all(masters < len(w) - count), "Recursive constraint")
    return P @ x, conn, locked, P, masters, index[:n]


def constraints(n, masters):
    """Return C, mapping the independent displacement vector to the full grid."""
    m = n - len(masters)
    widths = (masters >= 0).sum(1)
    require(
        np.isin(widths, [2, 4]).all() and np.all((masters >= -1) & (masters < m)),
        "Invalid support",
    )
    rows = sparse.csr_matrix(
        (
            np.repeat(1.0 / widths, widths),
            masters[masters >= 0],
            np.r_[0, np.cumsum(widths)],
        ),
        shape=(len(masters), m),
    )
    return sparse.vstack([sparse.eye(m, format="csr"), rows], format="csr")


def project(K, take):
    """Project the same leaf stiffness blocks back onto the 0.75 mm grid."""
    parent = np.zeros((len(take), 24, 24))
    offset = int((~take).sum())
    require(len(K) == offset + 8 * int(take.sum()), "Child count")
    parent[~take] = K[:offset]
    dst = np.flatnonzero(take)
    for i, corner in enumerate(CORNERS):
        B = np.kron(direct.basis(corner), np.eye(3))
        for begin in range(0, len(dst), 2048):
            sl = slice(begin, begin + 2048)
            parent[dst[sl]] += B.T @ K[offset + i :: 8][sl] @ B
    return parent


def slots(P, oldfixed=None):
    width = np.diff(P.indptr).astype(np.int32)
    require(
        np.isin(width, [1, 2, 4, 8]).all()
        and np.all(P.data == np.repeat(1.0 / width, width)),
        "Invalid prolongation",
    )
    support = np.full((len(width), 8), -1, np.int32)
    ids = P.indices
    if oldfixed is not None:
        ids = np.where(oldfixed, -1, np.cumsum(~oldfixed) - 1)[ids]
    support[np.arange(8) < width[:, None]] = ids
    return support, width


def sorted_blocks(cells, K):
    """Put each brick and its stiffness in the order required by the native kernel."""
    sorted_cells = np.sort(cells, axis=1)
    perm = np.argsort(sorted_cells[:, 0], kind="stable")
    result = np.empty_like(K)
    for start in range(0, len(perm), 2048):
        sl = slice(start, start + 2048)
        which = perm[sl]
        order = np.argsort(cells[which], axis=1)
        d = (3 * order[:, :, None] + np.arange(3)).reshape(-1, 24)
        result[sl] = K[which[:, None, None], d[:, :, None], d[:, None, :]]
    return sorted_cells[perm], result


def baseline(root, library, reference):
    study = json.loads(reference.read_bytes())
    require(
        study["mode"] == "nested"
        and study["fit"]["retained_stl_sha256"] == fit.NEW_SHA
        and study["E_MPa"] == h.E
        and study["nu"] == h.NU,
        "Incorrect baseline",
    )
    lib = ct.CDLL(str(library.resolve()))
    base, c0, x0, oldfixed, _, info, fixture = fit.setup(root, lib, 2)
    grid = base.repeat(2, 0).repeat(2, 1).repeat(2, 2)
    regular, c, ids, split = h.connectivity(grid, fit.LIMIT * 4, 0.75)
    prolong = h.refine_map(base, c0, c, ids, len(regular))
    x = prolong @ x0
    fixed, rhs = h.loads(grid, c, x, 4, *fixture)
    require(
        not split
        and sha256(x).hexdigest() == study["coordinates_sha256"]
        and sha256(c).hexdigest() == study["elements_sha256"]
        and info["study_sha256"] == study["fit"]["study_sha256"]
        and np.array_equal(prolong.T @ fixed.astype(float) > 0, oldfixed)
        and (prolong @ oldfixed.astype(float))[fixed].min() == 1,
        "Changed carrier or fixture",
    )
    return study, c0, oldfixed, grid, regular, c, ids, prolong, x, fixed, rhs


def run(root, library, kernel, reference, fields=None):
    solver = ct.CDLL(str(kernel.resolve()))
    study, c0, oldfixed, grid, regular, c, ids, prolong, x, fixed, rhs = baseline(
        root, library, reference
    )
    dist = cKDTree(x[fixed]).query(x[c].mean(1))[0]
    take = dist < 5
    require(
        not rhs[:, c[take]].any() and np.all(abs(x[c[take], 0]) > 340),
        "Central loads affected",
    )
    xf, cf, locked, P, masters, orig = mesh(x, c, fixed, take, regular)
    n = len(xf) - len(masters)
    C = constraints(len(xf), masters)
    f = np.zeros((2, len(xf), 3))
    f[:, orig] = rhs
    require(
        np.all(orig < n)
        and not locked[n:].any()
        and (C @ P[:n] != P).nnz == 0
        and np.array_equal(locked[orig], fixed)
        and np.all((P @ fixed.astype(float))[locked] == 1)
        and all(np.array_equal(P.T @ a, b) for a, b in zip(f, rhs, strict=True)),
        "Trace or virtual work changed",
    )
    ff = locked.copy()
    ff[n:] = True
    report = {
        "scope": "Whole carrier. One 5 mm patch refinement on the nominal fitted blank. No continuum, strength or release claim.",
        "manufacturing_authorized": False,
        "retained_stl_sha256": fit.NEW_SHA,
        "source_coordinates_sha256": study["coordinates_sha256"],
        "source_elements_sha256": study["elements_sha256"],
        "coordinates_sha256": sha256(xf).hexdigest(),
        "elements_sha256": sha256(cf).hexdigest(),
        "E_MPa": h.E,
        "nu": h.NU,
        "radius_mm": 5,
        "nominal_pitches_mm": [0.75, 0.375],
        "parents_split": int(take.sum()),
        "cells": len(cf),
        "nodes": len(xf),
        "dependent_nodes": len(masters),
        "dependent_edges": int((masters[:, 2] < 0).sum()),
        "dependent_faces": int((masters[:, 2] >= 0).sum()),
        "fixed_nodes": int(locked.sum()),
        "free_dofs": 3 * int((~ff).sum()),
    }
    print("Mesh", report, flush=True)
    require(
        (report["parents_split"], len(masters), int(locked.sum()), report["free_dofs"])
        == (23224, 17398, 7842, 5090838),
        "Unexpected patch",
    )
    K, volume = fit.stiffness(xf, cf)
    require(abs(volume / study["volume_mm3"] - 1) < 1e-10, "Volume changed")
    report["volume_mm3"] = volume
    km = project(K, take)
    coarse = fit.submatrix(km, grid, ids)
    packed = direct.assemble(c0, np.arange(len(c0)), ~oldfixed, coarse)
    del coarse
    print("Composite 0.75 mm reference", flush=True)
    seed = np.load(root / "flat/fields/u.npy", allow_pickle=False)
    require(
        seed.dtype == np.float64
        and seed.shape == rhs.shape
        and not seed[:, fixed].any()
        and np.isfinite(seed).all(),
        "Invalid initial guess",
    )
    u0, trace0 = rescan.native(
        solver, packed, c, km, prolong, oldfixed, fixed, rhs, seed
    )
    guess = np.stack([P @ v for v in u0])
    parent = fit.recover(xf, cf, locked, f, guess, constraints=P, original=orig)
    report["composite_reference"] = parent
    print("Reference", parent, flush=True)
    sorted_cells, kf = sorted_blocks(cf, K)
    del K
    mid = (c, km, *slots(prolong, oldfixed), fixed)
    fine = (sorted_cells, kf, *slots(P), ff)
    u = guess.copy()
    u[:, n:] = 0
    print("Coupled solve", flush=True)
    trace = cycle.native(solver, packed, mid, fine, f, u, masters)
    require(not u[:, ff].any(), "Constrained unknown")
    del packed, mid, fine, km, kf
    u = np.stack([C @ v[:n] for v in u])
    report["cases"] = fit.recover(xf, cf, locked, f, u, guess, constraints=C)
    for i, key in enumerate(fit.NAMES):
        r = report["cases"][key]
        before = parent[key]
        before.update(
            iterations=int(trace0[i, 0]),
            recursive_residual=trace0[i, 1],
            original_work_Nmm=study["cases"][key]["work_Nmm"],
        )
        r.update(
            iterations=int(trace[i, 0]),
            recursive_residual=trace[i, 1],
            work_change_pct=100 * (r["work_Nmm"] / before["work_Nmm"] - 1),
        )
        require(
            abs(r["previous_work_Nmm"] / before["work_Nmm"] - 1) < 1e-12
            and r["work_change_pct"] > 0,
            "Unexpected work sequence",
        )
        print(key, r, flush=True)
    if fields:
        fields.mkdir()
        for key, arr in {
            "u": u,
            "guess": guess,
            "xyz": xf,
            "cells": cf,
            "fixed": locked,
            "rhs": f,
            "masters": masters,
        }.items():
            np.save(fields / (key + ".npy"), arr, allow_pickle=False)
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for k in ("root", "library", "kernel", "reference", "output"):
        parser.add_argument(k, type=Path)
    parser.add_argument("--fields", type=Path)
    a = parser.parse_args()
    result = run(a.root, a.library, a.kernel, a.reference, a.fields)
    with a.output.open("x") as stream:
        json.dump(result, stream, indent=2, allow_nan=False)
        stream.write("\n")
