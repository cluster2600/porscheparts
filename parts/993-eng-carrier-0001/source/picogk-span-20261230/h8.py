"""Screen a nominal unmachined blank with fully integrated trilinear bricks.

Build on macOS in this directory. Run against the 0.5 mm nominal PicoGK run.
clang++ -std=c++17 -O3 -dynamiclib h8.cpp -framework Accelerate -o h8.dylib
python -B h8.py RUN_DIRECTORY h8.dylib NEW_REPORT.json [--fine FINE_RUN_DIRECTORY]

A 3 mm voxel solid is subdivided exactly once. A second 1.5 mm solid is
independently scanned on the same fine grid. All analyses use identical
exposed patches, clamps and piecewise constant tractions. Work means F dot u
under the full load, twice the strain energy. The nested increment measures
one resolved correction only. The rescan measures geometry sensitivity at a
fixed pitch. Neither estimates the remaining error against an exact solution.
With --fine, also scan the 0.25 mm surface. Compare including and excluding
all detected centre ties at 1.5 mm, without treating either rule as exact.

Copyright (c) 2026 Maxime Grenu. All rights reserved. Scanning, connectivity,
Q1 integration and prolongation adapted from this project's hexa.py and
nested.py in picogk-whole-20261216 at 4a9e1b41.
"""

import argparse
import ctypes as ct
import hashlib
import itertools
import json
from pathlib import Path

import numpy as np
import reactions
from scipy import ndimage, sparse

CORNERS = np.array(list(itertools.product((0, 1), repeat=3)))
SURFACE_SHA = "4b7b159d66edf1a4a4d0980673e0197d35f2e4941e930b4b9be6da5af48cf2e0"
FINE_SHA = "bfc1f2d058e26481f8468504418d90fbe3a58efd0eee85eff39655af71779fcf"
E, NU = 70000.0, 0.33
SHIFT = np.array([1.5, 0.0, 0.0])
H = 3.0


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def scan(lib, data, axes):
    dims = [len(v) for v in axes]
    events = np.zeros((dims[0], dims[1], dims[2] + 1), np.int32)
    lib.scan.argtypes = [ct.c_void_p, *([ct.c_int] * 4), *([ct.c_void_p] * 4)]
    require(
        data.size % 50 == 0
        and data.dtype == np.uint8
        and data.flags.c_contiguous
        and all(
            v.dtype == np.float64 and v.flags.c_contiguous and np.all(np.diff(v) > 0)
            for v in axes
        ),
        "Invalid scan",
    )
    code = lib.scan(
        data.ctypes.data,
        data.size // 50,
        *dims,
        *(v.ctypes.data for v in axes),
        events.ctypes.data,
    )
    require(code == 0, "Inconsistent oriented ray intersections")
    return events[:, :, :-1].astype(bool)


def topology(a):
    labels, count = ndimage.label(a)
    sizes = np.bincount(labels.ravel())[1:]
    # Occupied cells isolated across one direction indicate one-cell sections.
    thin = np.zeros_like(a)
    for d in range(3):
        thin |= a & ~np.roll(a, 1, d) & ~np.roll(a, -1, d)
    return {
        "components": int(count),
        "cells_outside_largest": int(a.sum() - sizes.max(initial=0)),
        "one_cell_thick_count": int(thin.sum()),
    }


def connectivity(a, limit, h):
    """Split edge-only and vertex-only contacts at each ambiguous grid node."""
    corner_cells = np.flatnonzero(a)
    indices = np.column_stack(np.unravel_index(corner_cells, a.shape))
    shape = np.array(a.shape) + 1
    stride = np.array([shape[1] * shape[2], shape[2], 1])
    local = indices @ stride
    ids = local[:, None] + (CORNERS @ stride)
    # A bit tracks the incident cell lying at each octant.
    pattern = np.zeros(shape.prod(), np.uint8)
    for i in range(8):
        pattern[ids[:, i]] |= 1 << i
    split = np.zeros((256, 8), np.int32)
    count = np.zeros(256, np.int32)
    for k in np.unique(pattern):
        groups, nc = ndimage.label(((int(k) >> np.arange(8)) & 1).reshape((2,) * 3))
        split[k] = groups.ravel() - 1
        count[k] = nc
    reps = count[pattern]
    start = np.cumsum(reps, dtype=np.int32) - reps
    nodes = np.repeat(np.arange(len(pattern)), reps)
    xyz = (np.column_stack(np.unravel_index(nodes, shape)) - limit) * h
    cells = start[ids] + split[pattern[ids], np.arange(8)]
    return xyz, cells, indices, int((reps > 1).sum())


def prolongation(parent, cells, subcells, n):
    """Map each new node to the face-connected coarse nodes supporting it."""
    slots = np.full((n, 8), -1, np.int32)
    for offset in itertools.product(range(3), repeat=3):
        idx = np.array(offset)
        old = np.all((idx == 1) | (2 * CORNERS == idx), axis=1)
        support = parent[:, old]
        inside = np.all((idx - CORNERS >= 0) & (idx - CORNERS <= 1), axis=1)
        for child in np.flatnonzero(inside):
            corner = (idx - CORNERS[child]) @ np.array([4, 2, 1])
            nodes = cells[subcells[:, child], corner]
            slots[nodes, : support.shape[1]] = support
    # Check every child restriction against its parent, including split nodes.
    for i, d in enumerate(CORNERS):
        for k, c in enumerate(CORNERS):
            idx = c + d
            old = np.all((idx == 1) | (2 * CORNERS == idx), axis=1)
            child = cells[subcells[:, i], k]
            require(
                np.array_equal(slots[child, : old.sum()], parent[:, old]),
                "Changed coarse support",
            )
    width = (slots >= 0).sum(1, dtype=np.int32)
    require(np.isin(width, [1, 2, 4, 8]).all(), "Invalid shape row")
    P = sparse.csr_matrix(
        (np.repeat(1.0 / width, width), slots[slots >= 0], np.r_[0, np.cumsum(width)]),
        shape=(n, int(parent.max()) + 1),
    )
    return P


def brick(h, E, nu):
    """Q1 shape gradients in mm and fully integrated stiffness in N/mm."""
    mu = E / (2 * (1 + nu))
    lam = 2 * mu * nu / (1 - 2 * nu)
    sign = 2 * CORNERS - 1
    at = 1 + sign[:, None, :] * sign[None, :, :] / np.sqrt(3)
    grad = sign[None, :, :] * np.roll(at, 1, axis=2) * np.roll(at, 2, axis=2) / (4 * h)
    k = np.zeros((8, 3, 8, 3))
    for g in grad:
        k += mu * np.einsum("ij,ab->iajb", g @ g.T, np.eye(3))
        k += lam * np.einsum("ia,jb->iajb", g, g) + mu * np.einsum("ib,ja->iajb", g, g)
    return k.reshape(24, 24) * (h**3 / 8), grad, lam, mu


def solve(lib, ke, cells, fixed, forces):
    dof = np.full(len(fixed), -1, np.int32)
    n = int((~fixed).sum())
    dof[~fixed] = np.arange(n)
    blocks = np.ascontiguousarray(dof[cells], dtype=np.int32)
    rhs = np.ascontiguousarray(forces[:, ~fixed], dtype="d")
    sizes = np.zeros(3, np.int64)
    require(
        blocks.shape == (len(cells), 8)
        and rhs.shape == (len(forces), n, 3)
        and ke.shape in ((24, 24), (len(cells), 24, 24))
        and ke.dtype == np.float64
        and ke.flags.c_contiguous,
        "Invalid assembly",
    )
    kernel = lib.solve if ke.ndim == 2 else lib.solve_variable
    kernel.argtypes = [ct.c_int, ct.c_int, *([ct.c_void_p] * 4), ct.c_int]
    status = kernel(
        n,
        len(cells),
        blocks.ctypes.data,
        ke.ctypes.data,
        rhs.ctypes.data,
        sizes.ctypes.data,
        len(forces),
    )
    if status == 5:
        raise MemoryError(sizes.tolist())
    require(
        status == 0 and np.isfinite(rhs).all(),
        f"Cholesky refused: code {status}, bytes {sizes}",
    )
    u = np.zeros_like(forces)
    u[:, ~fixed] = rhs
    return u, sizes.tolist()


def increment(delta, cells, grad, lam, mu, h):
    total = 0.0
    for start in range(0, len(cells), 8192):
        g = np.einsum("eia,qib->eqab", delta[cells[start : start + 8192]], grad)
        eps = (g + g.swapaxes(2, 3)) * 0.5
        total += (
            2 * mu * np.square(eps).sum()
            + lam * np.square(np.trace(eps, axis1=2, axis2=3)).sum()
        )
    return float(total * h**3 / 8)


def recover(xyz, cells, fixed, u, f, grad, lam, mu, h):
    """Reintegrate constitutive stresses, without using the assembled matrix."""
    require(np.all(u[fixed] == 0), "Nonzero support displacement")
    internal = np.zeros_like(xyz)
    energy = 0.0
    dv = h**3 / 8
    for start in range(0, len(cells), 8192):
        block = cells[start : start + 8192]
        deriv = np.einsum("eia,qib->eqab", u[block], grad)
        strain = (deriv + deriv.swapaxes(2, 3)) * 0.5
        trace = np.trace(strain, axis1=2, axis2=3)
        stress = 2 * mu * strain + lam * trace[:, :, None, None] * np.eye(3)
        energy += 0.5 * dv * np.einsum("eqab,eqab->", strain, stress)
        np.add.at(internal, block, dv * np.einsum("eqab,qib->eia", stress, grad))
    return balance(xyz, fixed, u, f, internal, energy)


def balance(xyz, fixed, u, f, internal, energy):
    require(np.all(u[fixed] == 0), "Nonzero support displacement")
    reaction = internal[fixed]
    residual = f.copy()
    residual[fixed] += reaction
    work = float((f * u).sum())
    require(work > 0, "Invalid field")
    scale = float(np.linalg.norm(f, axis=1).sum())
    err = {
        "energy": abs(2 * energy / work - 1),
        "force": np.linalg.norm(residual.sum(0)) / scale,
        "moment": np.linalg.norm(np.cross(xyz, residual).sum(0))
        / (scale * np.linalg.norm(xyz, axis=1).max()),
        "free_residual": np.linalg.norm((internal - f)[~fixed]) / np.linalg.norm(f),
    }
    require(all(e < 1e-7 for e in err.values()), f"Elastic balance failed {err}")
    return {
        "work_Nmm": work,
        "strain_energy_Nmm": energy,
        "displacement_max_mm": float(np.linalg.norm(u, axis=1).max()),
        "reaction_N": reaction.sum(0).tolist(),
        "reaction_moment_about_O_Nmm": np.cross(xyz[fixed], reaction).sum(0).tolist(),
        "relative_error": err,
    }


def sample(lib, data, limit, h, shift):
    axes = [(np.arange(-n, n) + 0.5) * h + d for n, d in zip(limit, shift, strict=True)]
    a, b = [
        scan(
            lib,
            data,
            [v + sign * e for v, e in zip(axes, (1.1e-7, 1.3e-7, 1.7e-7), strict=True)],
        )
        for sign in (-1, 1)
    ]
    return a, b


def patches(a, limit, d):
    """Select complete 3 mm squares on each flat. Preserve these squares for every study."""
    span, rise = d["span"], d["middle_to_tube_line"]
    x, y = d["group_sideways"], d["group_above_tube_middle"]
    c = np.array([x, y, 0.0])
    pads = [
        [x + side * d[key] / 2, y + row * d["rows_apart"] / 2, 0.0]
        for row, key in ((1, "upper_pair_apart"), (-1, "lower_pair_apart"))
        for side in (-1, 1)
    ]
    ends = [[side * span / 2, 36.0, rise] for side in (-1, 1)]
    ijk = np.argwhere(a)
    xyz = (ijk - limit + 0.5) * H + SHIFT
    patch_list = []
    for axis, centres, radius in [(2, pads, 12.0), (1, ends, 15.0)]:
        # The support disk sits inside the R19 blank's rounded edge.
        step = np.eye(3, dtype=int)[axis]
        exposed = ~a[tuple((ijk + step).T)]
        p = xyz + step * H / 2
        for target in centres:
            r = (abs(p - target) + H / 2) * (1 - step)
            take = (
                exposed
                & (p[:, axis] == target[axis])
                & (np.sum(r * r, axis=1) <= radius**2)
            )
            require(take.any(), "Missing patch")
            patch_list.append((axis, ijk[take]))
    return c, patch_list


def face_forces(points, weights, targets):
    """Minimum weighted norm of face forces reproducing the prescribed wrenches at P."""
    x, y, z = points.T / 100
    A = np.zeros((len(x), 3, 6))
    A[:, :, :3] = np.eye(3)
    A[:, 0, 4], A[:, 0, 5] = z, -y
    A[:, 1, 3], A[:, 1, 5] = -z, x
    A[:, 2, 3], A[:, 2, 4] = y, -x
    W = A * weights[:, None, None]
    coeff = np.linalg.solve(np.einsum("nij,nik->jk", A, W), targets.T)
    return (W @ coeff).transpose(2, 0, 1)


def loads(a, cells, xyz, factor, patches, origin, targets):
    """Integrate constant traction on each parent square or its subfaces."""
    require(factor in (1, 2, 4), "Use dyadic face subdivisions")
    subcells = np.array(list(itertools.product(range(factor), repeat=3)))
    rank = np.full(a.shape, -1, np.int32)
    rank[a] = np.arange(len(cells))
    fixed = np.zeros(len(xyz), bool)
    used = np.zeros_like(fixed)
    loaded, weights = [], []
    for axis, ijk in patches:
        step = np.eye(3, dtype=int)[axis]
        positive = CORNERS[:, axis] == 1
        offsets = subcells[subcells[:, axis] == factor - 1]
        ids = ijk[:, None, :] * factor + offsets
        rows = rank[tuple(np.moveaxis(ids, -1, 0))]
        require(
            (rows >= 0).all() and not a[tuple((ids + step).reshape(-1, 3).T)].any(),
            "Changed boundary",
        )
        faces = cells[rows][:, :, positive]
        require(not used[faces].any(), "Overlapping patches")
        used[faces] = True
        if axis == 1:
            fixed[faces] = True
        else:
            loaded.append(faces)
            weights.extend([1.0 / len(ijk)] * len(ijk))
    faces = np.concatenate(loaded)
    points = xyz[faces].mean(axis=(1, 2)) - origin
    force = face_forces(points, np.asarray(weights), targets)
    rhs = np.zeros((len(targets), len(xyz), 3))
    for f, total in zip(rhs, force, strict=True):
        np.add.at(f, faces, total[:, None, None, :] / (4 * factor**2))
        require(not f[fixed].any(), "Load on clamp")
    result = np.column_stack((rhs.sum(1), np.cross(xyz - origin, rhs).sum(1) / 100))
    require(np.max(abs(result - targets)) < 1e-8, "Wrench transfer")
    return fixed, rhs


def refine_map(a, parent, cells, ids, n):
    """Check that each coarse cell owns exactly eight trilinear children."""
    rank = np.cumsum(a, dtype=np.int32).reshape(a.shape) - 1
    subcells = np.full((len(parent), 8), -1, np.int32)
    subcells[rank[tuple((ids // 2).T)], (ids % 2) @ np.array([4, 2, 1])] = np.arange(
        len(cells)
    )
    require(
        np.array_equal(np.sort(subcells.ravel()), np.arange(len(cells))),
        "Incomplete subdivision",
    )
    return prolongation(parent, cells, subcells, n)


def study(lib, data, audit, volume, fine=None):
    nominal = audit["nominal_mm"]
    O = np.array([0.0, 0.0, nominal["middle_to_tube_line"]])
    cases = audit["cases"]
    targets = np.array(
        [r["force_N"] + r["local_moment_Nmm"] for r in cases.values()], float
    )
    targets[:, 3:] /= 100
    extent = np.array([410, 65, 50])
    limit = np.ceil(extent / H).astype(int)
    ties = {}
    for h in [3.0, 2.0]:
        a, b = sample(lib, data, np.ceil(extent / h).astype(int), h, np.zeros(3))
        ties[str(h)] = int((a != b).sum())
    coarse, other = sample(lib, data, limit, H, SHIFT)
    t0 = int((coarse != other).sum())
    distinct, other = sample(lib, data, limit * 2, H / 2, SHIFT)
    t1 = int((distinct != other).sum())
    require(not (t0 or t1), f"Ambiguous shifted cell centres {t0}, {t1}")
    nested = coarse.repeat(2, 0).repeat(2, 1).repeat(2, 2)
    centre, groups = patches(coarse, limit, nominal)
    results = {
        "E_MPa": E,
        "nu": NU,
        "scope": "Illustrative linear elasticity of one nominal unmachined blank. No stiffness envelope, stress qualification or convergence claim.",
        "manufacturing_authorized": False,
        "input_sha256": audit["input_sha256"],
        "reference_volume_mm3": volume,
        "nominal_mm": nominal,
        "support_midpoint_O_mm": O.tolist(),
        "load_origin_P_mm": centre.tolist(),
        "wrenches_at_P": {
            k: {key: r[key] for key in ("force_N", "local_moment_Nmm")}
            for k, r in cases.items()
        },
        "fixture": "Fully fixed XYZ on +Y stock ends at y=36 inside R15. Apply face tractions on +Z pad footprints at z=0 inside R12. Complete parent faces only, equal weight per pad. Idealized clamps may stiffen the response.",
        "patch_area_mm2_pads_then_ends": [len(ij) * H**2 for _, ij in groups],
        "unshifted_centre_ties_by_pitch_mm": ties,
        "grid_shift_mm": SHIFT.tolist(),
        "shifted_centre_ties_parent_and_rescan": [t0, t1],
        "rescan_changed_cells": int(np.count_nonzero(nested != distinct)),
        "levels": {},
    }
    grids = [
        ("parent", coarse, 1, volume, None),
        ("nested", nested, 2, volume, "parent"),
        ("rescan", distinct, 2, volume, "nested"),
    ]
    if fine is not None:
        finer, fine_volume = fine
        pair = sample(lib, finer, limit, H, SHIFT)
        require(
            all(np.array_equal(u, coarse) for u in pair),
            "Changed parent occupancy on finer STL",
        )
        a, b = sample(lib, finer, 2 * limit, H / 2, SHIFT)
        results["fine_surface"] = {
            "retained_stl_sha256": FINE_SHA,
            "reference_volume_mm3": fine_volume,
            "same_parent_occupancy": True,
            "rescan_centre_ties": int((a != b).sum()),
            "changed_unambiguous_cells_vs_rescan": int(
                ((a == b) & (a != distinct)).sum()
            ),
            "sensitivity": "At 1.5 mm exclude or include all detected centre ties on the finer STL. Compare each against the 1.5 mm rescan of the coarser STL.",
        }
        grids.extend(
            [
                ("fine_exclude", a & b, 2, fine_volume, "rescan"),
                ("fine_include", a | b, 2, fine_volume, "rescan"),
            ]
        )
    parent = None
    for key, grid, factor, reference_volume, reference in grids:
        h = H / factor
        topology_row = topology(grid)
        require(topology_row["components"] == 1, "Disconnected geometry")
        xyz, cells, ids, dup = connectivity(grid, limit * factor, h)
        xyz += SHIFT
        require(
            np.all(ids > 0) and np.all(ids < np.array(grid.shape) - 1),
            "Insufficient padding",
        )
        fixed, f = loads(grid, cells, xyz, factor, groups, centre, targets)
        meta = {
            "pitch_mm": h,
            "cells": len(cells),
            "nodes": len(xyz),
            "split_nodes": dup,
            "free_dofs": 3 * int((~fixed).sum()),
            "volume_mm3": len(cells) * h**3,
            "volume_bias_pct": 100 * (len(cells) * h**3 / reference_volume - 1),
            "occupancy_sha256": hashlib.sha256(grid).hexdigest(),
            **topology_row,
        }
        if key == "nested":
            parent_xyz, parent_cells, parent_fixed, parent_f, parent_u = parent
            P = refine_map(coarse, parent_cells, cells, ids, len(xyz))
            require(np.array_equal(P @ parent_xyz, xyz), "Inexact geometry transfer")
            require(
                np.all((P @ parent_fixed.astype(float))[fixed] == 1),
                "Inexact clamp transfer",
            )
            error = max(
                float(abs(P.T @ new - old).max())
                for old, new in zip(parent_f, f, strict=True)
            )
            require(error < 1e-9, "Inexact virtual work transfer")
            meta["max_load_restriction_error_N"] = error
        ke, grad, lam, mu = brick(h, E, NU)
        u, sizes = solve(lib, ke, cells, fixed, f)
        meta["factor_workspace_matrix_bytes"] = sizes
        meta["cases"] = {}
        for i, name in enumerate(cases):
            row = recover(xyz - O, cells, fixed, u[i], f[i], grad, lam, mu, h)
            if key == "nested":
                trial = P @ parent_u[i]
                correction = increment(u[i] - trial, cells, grad, lam, mu, h)
                old = results["levels"]["parent"]["cases"][name]["work_Nmm"]
                row["correction_energy_norm_squared_Nmm"] = correction
                row["relative_error"]["galerkin"] = (
                    abs(row["work_Nmm"] - old - correction) / old
                )
                require(
                    row["relative_error"]["galerkin"] < 1e-7, "Nested work identity"
                )
            if reference is not None:
                previous = results["levels"][reference]["cases"][name]
                row["work_change_pct_vs_" + reference] = 100 * (
                    row["work_Nmm"] / previous["work_Nmm"] - 1
                )
            meta["cases"][name] = row
        results["levels"][key] = meta
        if key == "parent":
            parent = (
                xyz,
                cells,
                fixed,
                f,
                u,
            )
    return results


def surface(folder, audit, digest, pitch):
    stl = folder / "retained.stl"
    build = json.loads((folder / "build.json").read_bytes())
    check = json.loads((folder / "reread.json").read_bytes())
    require(
        sha(stl) == digest == build["stl_sha256"]
        and build["corner"] == "nominal"
        and not build["manufacturing_authorized"]
        and build["input_sha256"] == audit["input_sha256"]
        and build["inputs_mm"] == audit["nominal_mm"]
        and build["pitch_mm"] == pitch
        and check["input_surface_pass"]
        and check["genus"] == 0
        and build["triangles"] == check["triangles"]
        and check["signed_volume_mm3"] > 0
        and stl.stat().st_size == 84 + 50 * check["triangles"],
        "Check nominal STL and surface audit",
    )
    data = np.memmap(stl, dtype="u1", mode="r", offset=84)
    return data, check["signed_volume_mm3"]


def run(folder, library, fine_folder=None):
    audit = reactions.report()
    data, volume = surface(folder, audit, SURFACE_SHA, 0.5)
    fine = surface(fine_folder, audit, FINE_SHA, 0.25) if fine_folder else None
    result = study(ct.CDLL(str(library.resolve())), data, audit, volume, fine)
    return {"retained_stl_sha256": SURFACE_SHA, **result}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("library", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--fine", type=Path)
    args = parser.parse_args()
    report = run(args.folder, args.library, args.fine)
    with args.output.open("x", encoding="utf8") as out:
        json.dump(report, out, indent=2, allow_nan=False)
        out.write("\n")
