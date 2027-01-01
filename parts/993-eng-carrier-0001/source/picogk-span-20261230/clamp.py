"""Subdivide end cells by two and re-equilibrate the selected volume at frozen trace.

The inherited trace is trilinear on the original elements. Any node whose
entire support is shared with the unrefined region is held fixed. This may
also lock a few additional edges. The result is a restricted energy decrease
for this child integration rule. Global convergence remains open.
"""

import argparse
import ctypes as ct
from hashlib import sha256
import json
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
import h8 as h
from h8 import CORNERS, require
from fitted import NAMES, NEW_SHA, stiffness, integration
from localise import densities


def refine(cells, coords, held):
    # Each global child node is identified by the sorted set of original
    # corner IDs that support it, including midpoints and face centres.
    kinds = np.indices((3, 3, 3)).reshape(3, -1).T
    inverse = np.empty((len(cells), 27), np.int32)
    new = []
    fixed = []
    count = 0
    for width in (1, 2, 4, 8):
        columns = np.flatnonzero((2 ** (kinds == 1).sum(1)) == width)
        supports = []
        for p in kinds[columns]:
            take = np.all((p == 1) | (2 * CORNERS == p), axis=1)
            supports.append(cells[:, take])
        ids, back = np.unique(
            np.sort(np.stack(supports, axis=1).reshape(-1, width), axis=1),
            axis=0,
            return_inverse=True,
        )
        inverse[:, columns] = count + back.reshape(len(cells), len(columns))
        count += len(ids)
        new.append(ids)
        fixed.append(held[ids].all(axis=1))
    pts = np.concatenate([coords[ids].mean(1) for ids in new])
    # Lexicographic parent ordering is preserved after orienting each child.
    selection = (CORNERS[:, None] + CORNERS) @ np.array([9, 3, 1])
    children = inverse[:, selection].reshape(-1, 8)
    lock = np.concatenate(fixed)
    return pts, children, new, lock


def internal(K, cells, U):
    forces = np.zeros_like(U)
    for start in range(0, len(cells), 4096):
        s = slice(start, start + 4096)
        c = cells[s]
        for i in range(2):
            g = U[i, c].reshape(-1, 24, 1)
            np.add.at(forces[i], c, (K[s] @ g).reshape(-1, 8, 3))
    return forces


def region(lib, x, c, fixed, u, dist, radius, delta):
    take = dist < radius
    used = np.unique(c[take])
    interface = np.zeros(len(x), bool)
    interface[c[~take]] = True
    held = fixed | interface
    require(not np.any(abs(x[used, 0]) < 340), "Unexpected central load")
    pts, child, supports, lock = refine(c[take], x, held)
    values = np.concatenate([u[:, ids].mean(2) for ids in supports], axis=1)
    # Sort each connectivity row and permute the stiffness to match the
    # native solver. Stress and energy recovery retain the original order.
    order = np.argsort(child, axis=1)
    sorted_cells = np.take_along_axis(child, order, axis=1)
    K, vol = stiffness(pts, child)
    applied = -internal(K, child, values)
    applied[:, lock] = 0.0
    require(
        np.all(np.linalg.norm(applied.reshape(2, -1), axis=1) > 0),
        "Empty patch residual",
    )
    for start in range(0, len(child), 4096):
        sl = slice(start, start + 4096)
        ids = (order[sl, :, None] * 3 + np.arange(3)).reshape(-1, 24)
        K[sl] = K[sl][
            np.arange(len(ids))[:, None, None], ids[:, :, None], ids[:, None, :]
        ]
    du, _ = h.solve(lib, K, sorted_cells, lock, applied)
    residual = internal(K, sorted_cells, du) - applied
    del K
    out = dict(
        radius_mm=radius,
        parents=int(take.sum()),
        children=len(child),
        nodes=len(pts),
        free_dofs=3 * int((~lock).sum()),
        volume_mm3=vol,
        cases={},
    )
    totals = np.zeros((2, 3))
    for k in range(0, len(child), 2048):
        cells = child[k : k + 2048]
        grad, dv = integration(pts[cells])
        for i in range(2):
            v = values[i, cells]
            corr = du[i, cells]
            for j, field in enumerate((v, v + corr, corr)):
                totals[i, j] += densities(grad, dv, field).sum()
    for i, key in enumerate(NAMES):
        initial, final, drop = totals[i]
        rel = np.linalg.norm(residual[i, ~lock]) / np.linalg.norm(applied[i])
        identity = (
            max(abs(initial - final - drop), abs(drop - (du[i] * applied[i]).sum()))
            / drop
        )
        require(
            rel < 1e-7
            and identity < 1e-7
            and 0 < drop < initial
            and not du[i, lock].any(),
            "Invalid energy decrease",
        )
        out["cases"][key] = dict(
            previous_squared_increment_share_pct=100
            * delta[i, take].sum()
            / delta[i].sum(),
            inherited_Nmm=initial,
            relaxed_Nmm=final,
            correction_Nmm=drop,
            free_residual=rel,
            relative_energy_error=identity,
        )
    return out


def run(folder, ref, lib):
    study = json.loads(ref.read_bytes())
    x, c, fixed, rhs, u, g = [
        np.load(folder / (key + ".npy"), mmap_mode="r", allow_pickle=False)
        for key in ("xyz", "cells", "fixed", "rhs", "u", "guess")
    ]
    require(
        study["mode"] == "nested"
        and study["fit"]["retained_stl_sha256"] == NEW_SHA
        and sha256(x).hexdigest() == study["coordinates_sha256"]
        and sha256(c).hexdigest() == study["elements_sha256"],
        "Mesh mismatch",
    )
    require(
        fixed.dtype == bool
        and fixed.shape == (len(x),)
        and 3 * int((~fixed).sum()) == study["free_dofs"]
        and not u[:, fixed].any()
        and not g[:, fixed].any()
        and not rhs[:, abs(x[:, 0]) > 100].any(),
        "Invalid boundary data",
    )
    dist = cKDTree(x[fixed]).query(x[c].mean(1))[0]
    delta = np.empty((2, len(c)))
    for start in range(0, len(c), 4096):
        sl = slice(start, start + 4096)
        block = c[sl]
        grad, dv = integration(x[block])
        for i in range(2):
            delta[i, sl] = densities(grad, dv, u[i, block] - g[i, block])
    for i, key in enumerate(NAMES):
        r = study["cases"][key]
        require(
            abs(delta[i].sum() / (r["work_Nmm"] - r["previous_work_Nmm"]) - 1) < 1e-6
            and abs((u[i] * rhs[i]).sum() / r["work_Nmm"] - 1) < 1e-8,
            "Invalid fields",
        )
    out = dict(
        scope="End-only 0.375 mm nominal child pitch. Frozen outer trace. Each case compares fields under the same composite quadrature. No global convergence claim.",
        manufacturing_authorized=False,
        coordinates_sha256=study["coordinates_sha256"],
        elements_sha256=study["elements_sha256"],
        trials=[],
    )
    for radius in (2, 3, 5):
        data = region(lib, x, c, fixed, u, dist, radius, delta)
        out["trials"].append(data)
        print(data, flush=True)
    return out


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for k in ("folder", "reference", "library", "output"):
        p.add_argument(k, type=Path)
    a = p.parse_args()
    d = run(a.folder, a.reference, ct.CDLL(str(a.library.resolve())))
    with a.output.open("x") as stream:
        json.dump(d, stream, indent=2, allow_nan=False)
        stream.write("\n")
