"""One dyadic refinement of the 1.5 mm carrier, preserving its voxel boundaries.

Build nested.cpp as shown in the source. Run with the retained STL, hexa.dylib,
hexa.py output directory, nested.dylib and a new output directory, in this order.
"""

import argparse
import ctypes as ct
import itertools
import json
from pathlib import Path

import hexa as h
import numpy as np
from hexa import CASES, CORNERS, require, sha
from scipy import sparse

H = 1.5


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
    return slots, width, P


def face_transfer(
    x,
    cells,
    subcells,
    fine,
    weights,
    old_loads,
    fixed,
    xyz,
    P,
    geometry,
    occupied,
    indices,
    bores,
):
    """Recover each parent face's consistent traction and integrate it on its four children."""
    selected = []
    nfaces = [0] * len(bores)
    mass = np.zeros(len(x))
    child_fix = np.zeros(len(xyz), bool)
    loads = np.zeros((2, len(xyz), 3))
    for eye in (True, False):
        axis = 1 if eye else 2
        plane = [0, 3 - axis]
        radius = geometry["end_bore_radius_mm" if eye else "central_bore_radius_mm"]
        span = geometry["end_length_mm" if eye else "thickness_mm"] / 2
        centres = (
            [[z, 0] for z in geometry["end_centres_x_mm"]]
            if eye
            else geometry["central_bolt_centres_xy_mm"]
        )
        for i, d in enumerate(plane):
            for bit in (0, 1):
                mask = CORNERS[:, d] == bit
                side = cells[:, mask]
                possible = (fixed if eye else weights > 0)[side].all(1)
                exterior = ~occupied[
                    tuple((indices + (2 * bit - 1) * np.eye(3, dtype=int)[d]).T)
                ]
                ids = np.flatnonzero(possible & exterior)
                mid = x[side[ids]].mean(1)
                for gid, center in enumerate(centres, 0 if eye else 2):
                    r = mid[:, plane] - center
                    rho = np.linalg.norm(r, axis=1)
                    take = (
                        (abs(mid[:, axis]) < span)
                        & (abs(rho - radius) <= H * 0.55)
                        & (r[:, i] * (2 * bit - 1) < 0)
                    )
                    ids_here = ids[take]
                    if not len(ids_here):
                        continue
                    nfaces[gid] += len(ids_here)
                    area = H**2 * abs(r[take, i]) / rho[take]
                    coarse = side[ids_here]
                    children = fine[subcells[ids_here][:, mask]][:, :, mask]
                    if eye:
                        child_fix[children] = True
                    else:
                        np.add.at(mass, coarse, area[:, None] / 4)
                        selected.append((coarse, children, area))
    require(nfaces == [r["faces"] for r in bores], "Changed face count")
    require(
        np.allclose(mass / mass.sum(), weights, rtol=1e-12, atol=1e-16),
        "Changed projected area",
    )
    require(
        np.all((P @ fixed.astype(float))[child_fix] == 1.0)
        and child_fix.sum() > fixed.sum()
        and np.array_equal((P.T @ child_fix.astype(float)) > 0, fixed),
        "Support transfer failed",
    )
    # In 1-D the two linear basis functions have coarse mass [[2,1],[1,2]]/6.
    # Integrating their reconstructed traction against the four half-edge
    # endpoint functions gives the two local 2x2 transfer matrices below.
    M = np.array([[2.0, 1.0], [1.0, 2.0]]) / 6
    halves = [
        0.5 * M @ p @ np.linalg.inv(M)
        for p in (
            np.array([[1.0, 0.0], [0.5, 0.5]]),
            np.array([[0.5, 0.5], [0.0, 1.0]]),
        )
    ]
    maps = np.stack([np.kron(a, b) for a in halves for b in halves])
    for coarse, children, area in selected:
        share = area[:, None] / (4 * mass[coarse])
        for f, old in zip(loads, old_loads, strict=True):
            np.add.at(
                f,
                children,
                np.einsum("kij,ejd->ekid", maps, old[coarse] * share[:, :, None]),
            )
    for f, old in zip(loads, old_loads, strict=True):
        require(
            np.allclose(P.T @ f, old, atol=1e-11, rtol=0) and not np.any(f[child_fix]),
            "Virtual work mismatch",
        )
    return child_fix, loads


def lower_blocks(cells, free, k):
    """Pack the coarse free stiffness in symmetric 3×3 lower blocks."""
    n = int(free.sum())
    v = np.where(free, np.cumsum(free) - 1, -1)[cells]
    key = []
    vals = []
    for i in range(8):
        for j in range(i + 1):
            keep = (v[:, j] >= 0) & (v[:, i] >= 0)
            key.append(v[keep, j] * n + v[keep, i])
            vals.append(k[3 * i : 3 * i + 3, 3 * j : 3 * j + 3].T.ravel())
    ids, back = np.unique(np.concatenate(key), return_inverse=True)
    blocks = np.zeros((len(ids), 9))
    start = 0
    for keys, val in zip(key, vals, strict=True):
        np.add.at(blocks, back[start : start + len(keys)], val)
        start += len(keys)
    ptr = np.r_[0, np.cumsum(np.bincount(ids // n, minlength=n))]
    return ptr, (ids % n).astype(np.int32), blocks


def solve(lib, coarse, cells, k0, k1, fixed, clamp, p, width, rhs, u):
    ids = np.where(~fixed, np.cumsum(~fixed) - 1, -1)
    slots = np.where(p < 0, -1, ids[p]).astype(np.int32)
    ptr, row, blocks = lower_blocks(coarse, ~fixed, k0)
    trace = np.zeros((2, 2))
    arrays = (ptr, row, blocks, cells, k1, slots, width, clamp, rhs, u, trace)
    require(
        all(a.flags.c_contiguous for a in arrays)
        and cells.dtype == np.int32
        and width.dtype == np.int32
        and cells.shape[1:] == (8,)
        and all(a.dtype == np.float64 for a in (blocks, k1, rhs, u, trace))
        and u.flags.writeable
        and ptr.dtype == np.int64
        and slots.shape == (len(p), 8)
        and clamp.shape == width.shape == (len(p),)
        and clamp.dtype == np.bool_
        and k1.shape == (24, 24)
        and rhs.shape == u.shape == (2, len(p), 3),
        "Native buffers",
    )
    lib.refine.argtypes = [ct.c_int] * 3 + [ct.c_void_p] * len(arrays)
    code = lib.refine(
        len(ptr) - 1, len(p), len(cells), *(a.ctypes.data for a in arrays)
    )
    require(code == 0 and np.isfinite(u).all(), f"Iterative solver refused ({code})")
    return trace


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


def checked_surface(variant):
    """Select only the reference or a separately audited transition."""
    if variant == "reference":
        return h.SURFACE_SHA
    require(variant in ("ramp", "taper"), "Unknown variant")
    path = (
        h.SOURCE.parents[3]
        / "docs/reports/carrier-picogk-whole-20261216"
        / f"{variant}.json"
    )
    report = json.loads(path.read_text())
    require(
        report["build"]["variant"] == variant
        and report["build"]["input_sha256"] == h.STUDY_SHA
        and report["build"]["pitch_mm"] == 0.25
        and report["unchanged_readback"]
        and report["reread"]["input_surface_pass"]
        and report["measure"]["stl_sha256"] == report["vertical"]["stl_sha256"],
        "Invalid transition record",
    )
    return report["measure"]["stl_sha256"]


def main(args):
    surface = checked_surface(args.variant)
    args.output.mkdir(mode=0o700)
    study = json.loads(h.STUDY.read_text())
    require(sha(h.STUDY) == h.STUDY_SHA and sha(args.stl) == surface, "Wrong study")
    data = np.memmap(args.stl, dtype="u1", mode="r", offset=84)
    a, limit, ties = h.grid(ct.CDLL(str(args.scanner.resolve())), data, H)
    del data
    require(not ties and h.topology(a)["components"] == 1, "Coarse grid refused")
    x, coarse, ind, _ = h.connectivity(a, limit, H)
    fixed, w, bc = h.fixture(a, ind, x, coarse, study["geometry"], H)
    loads = np.stack([h.transfer(x, w, study["load_cases"][name]) for name in CASES])
    path = args.parent / "fields-1.5.npz"
    history = json.loads((args.parent / "result.json").read_text())
    (prior,) = [r for r in history["levels"] if r["pitch_mm"] == H]
    require(
        sha(path) == prior["fields_sha256"]
        and history["retained_stl_sha256"] == surface
        and history.get("variant", "reference") == args.variant
        and history["sources"]["hexa.cpp"] == sha(h.SOURCE / "hexa.cpp")
        and history["sources"]["hexa.py"] == sha(Path(h.__file__))
        and history["library_sha256"] == sha(args.scanner)
        and history["study_sha256"] == h.STUDY_SHA
        and prior["status"] == "balanced_elastic_screen"
        and prior["bores"] == bc,
        "Unverified parent",
    )
    with np.load(path) as old:
        require(
            all(
                np.array_equal(old[k], v)
                for k, v in (("xyz_mm", x), ("cells", coarse), ("fixed", fixed))
            ),
            "Coarse mismatch",
        )
        old_u = np.stack([old[name + "_u_mm"] for name in CASES])
    fine = a.repeat(2, 0).repeat(2, 1).repeat(2, 2)
    xyz, cells, child_ids, dup = h.connectivity(fine, 2 * limit, H / 2)
    subcells = np.empty((len(coarse), 8), np.int32)
    rank = np.cumsum(a, dtype=np.int32).reshape(a.shape) - 1
    parents = rank[tuple((child_ids // 2).T)]
    subcells[parents, (child_ids % 2) @ np.array([4, 2, 1])] = np.arange(len(cells))
    require(
        np.array_equal(np.sort(subcells.ravel()), np.arange(len(cells))),
        "Incomplete subdivision",
    )
    del fine, rank, child_ids
    p, width, P = prolongation(coarse, cells, subcells, len(xyz))
    require(np.array_equal(P @ x, xyz), "Coordinate transfer")
    clamp, rhs = face_transfer(
        x,
        coarse,
        subcells,
        cells,
        w,
        loads,
        fixed,
        xyz,
        P,
        study["geometry"],
        a,
        ind,
        bc,
    )
    E, nu = study["material"]["E_MPa"], study["material"]["nu"]
    k0, g0, la0, mu0 = h.brick(H, E, nu)
    for c, case in enumerate(CASES):
        old_row, _ = h.recover(x, coarse, fixed, old_u[c], loads[c], g0, la0, mu0, H)
        require(
            old_row == prior["cases"][case],
            "Changed parent displacement, load or stress",
        )
    k1, grad, lam, mu = h.brick(H / 2, E, nu)
    u0 = np.stack([P @ v for v in old_u])
    require(not np.any(u0[:, clamp]), "Support mismatch")
    u = u0.copy()
    print(
        "Solving",
        len(cells),
        "nested cells",
        len(xyz),
        "nodes",
        3 * (~clamp).sum(),
        "free DOFs",
        flush=True,
    )
    trace = solve(
        ct.CDLL(str(args.lib.resolve())),
        coarse,
        cells,
        k0,
        k1,
        fixed,
        clamp,
        p,
        width,
        rhs,
        u,
    )
    payload = {"xyz_mm": xyz, "cells": cells, "fixed": clamp}
    report = {
        "source_grid_mm": H,
        "variant": args.variant,
        "retained_stl_sha256": surface,
        "fixed_nodes": int(clamp.sum()),
        "loaded_nodes": int(np.any(rhs != 0, axis=(0, 2)).sum()),
        "coarse_cells": len(coarse),
        "occupied_volume_mm3": float(len(cells) * (H / 2) ** 3),
        "solver": "PCG with symmetric two-grid Jacobi and a direct coarse Cholesky factor. Work and stress checked at all 8 Gauss points.",
        "manufacturing_authorized": False,
        "refined_grid_mm": H / 2,
        "coarse_fields_sha256": sha(path),
        "coarse_results_sha256": sha(args.parent / "result.json"),
        "nodes": len(xyz),
        "cells": len(cells),
        "free_dofs": 3 * int((~clamp).sum()),
        "split_grid_nodes": dup,
        "coarse_bores": bc,
        "cases": {},
        "sources": {
            p.name: sha(p)
            for p in (
                Path(__file__),
                Path(__file__).with_suffix(".cpp"),
                Path(h.__file__),
            )
        },
        "library_sha256": sha(args.lib),
        "converged": False,
        "strength_qualified": False,
        "scope": "One nested increment on the frozen 1.5 mm voxel boundary. Equal supports and bilinear traction integrated over all original wall faces.",
    }
    for c, name in enumerate(CASES):
        row, vm = h.recover(xyz, cells, clamp, u[c], rhs[c], grad, lam, mu, H / 2)
        old = prior["cases"][name]["work_Nmm"]
        require(abs((old_u[c] * loads[c]).sum() / old - 1) < 1e-12, "Coarse work")
        delta = increment(u[c] - u0[c], cells, grad, lam, mu, H / 2)
        error = abs(row["work_Nmm"] - old - delta) / row["work_Nmm"]
        require(error < 1e-7, "Energy identity")
        row.update(
            iterations=int(trace[c, 0]),
            relative_recursive_residual=trace[c, 1],
            coarse_work_Nmm=old,
            increment_strain_energy_Nmm=delta / 2,
            energy_norm_fraction=np.sqrt(delta / row["work_Nmm"]),
            energy_identity_relative_error=error,
            transfer_max_error_N=np.max(abs(P.T @ rhs[c] - loads[c])),
            relative_prolongation_energy_error=abs(
                increment(u0[c], cells, grad, lam, mu, H / 2) / old - 1
            ),
        )
        require(row["relative_prolongation_energy_error"] < 1e-7, "Galerkin mismatch")
        report["cases"][name] = row
        payload[name + "_u_mm"] = u[c]
        payload[name + "_vm_MPa"] = vm
        print(name, row["energy_norm_fraction"], row["relative_error"], flush=True)
    out = args.output / "fields-0.75.npz"
    np.savez(out, **payload)
    report["fields_sha256"] = sha(out)
    (args.output / "result.json").write_text(
        json.dumps(report, indent=2, allow_nan=False) + "\n"
    )


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for item in ("stl", "scanner", "parent", "lib", "output"):
        cli.add_argument(item, type=Path)
    cli.add_argument(
        "--variant", choices=("reference", "ramp", "taper"), default="reference"
    )
    main(cli.parse_args())
