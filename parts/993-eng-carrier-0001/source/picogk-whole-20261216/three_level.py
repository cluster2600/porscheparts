"""Full 0.375 mm refinement with the fixed 1.5 mm geometry and wall tractions.

Run with the original hexa.py folder, the nested.py folder, three.dylib and a
new output directory. The two predecessor receipts and arrays are mandatory.
"""

import argparse
import ctypes as ct
import json
from pathlib import Path

import hexa as h
import nested
import numpy as np
from hexa import CASES, CORNERS, require, sha

H = 1.5


def split(a, origin, pitch, parent, x):
    """Produce a full 2x subdivision and prove every trilinear shape restriction."""
    fine = a.repeat(2, axis=0).repeat(2, axis=1).repeat(2, axis=2)
    xyz, cells, ind, dup = h.connectivity(fine, origin * 2, pitch / 2)
    rank = np.cumsum(a, dtype=np.int32).reshape(a.shape) - 1
    children = np.full((len(parent), 8), -1, np.int32)
    for i in range(0, len(cells), 100000):
        ids = ind[i : i + 100000]
        children[rank[tuple((ids // 2).T)], (ids % 2) @ np.array([4, 2, 1])] = (
            np.arange(i, i + len(ids))
        )
    require(len(cells) == len(parent) * 8 and children.min() >= 0, "Missing child")
    del rank, ind
    slots, width, P = nested.prolongation(parent, cells, children, len(xyz))
    require(np.array_equal(P @ x, xyz), "Coordinate mismatch")
    return fine, xyz, cells, children, slots, width, P, dup


def transfer_quarters(
    x,
    cells,
    indices,
    occupied,
    weights,
    loads,
    fixed,
    bores,
    mid,
    first,
    second,
    fine,
    n,
):
    """Exactly integrate each original wall traction on 4×4 child faces.

    For a bilinear face, the load on a given quarter-edge is h_i M A M⁻¹
    times the original consistent force vector, with A the endpoint map.
    Form the tensor product in the same local ordering as the parent.
    """
    faces = []
    area_sum = np.zeros(len(x))
    clamp = np.zeros(n, bool)
    rhs = np.zeros((2, n, 3))
    counts = [0, 0]
    M = np.array([[2.0, 1.0], [1.0, 2.0]]) / 6
    maps = []
    for i in range(4):
        t = np.array([i, i + 1]) / 4.0
        maps.append(M @ np.column_stack((1 - t, t)) @ np.linalg.inv(M) / 4)
    for axis in range(3):
        for bit in [0, 1]:
            wall = CORNERS[:, axis] == bit
            edge = cells[:, wall]
            exterior = ~occupied[
                tuple((indices + (2 * bit - 1) * np.eye(3, dtype=int)[axis]).T)
            ]
            for eye in (True, False):
                if axis == (1 if eye else 2):
                    continue
                ids = np.flatnonzero(
                    exterior & (fixed if eye else weights > 0)[edge].all(1)
                )
                if not len(ids):
                    continue
                xyz = x[edge[ids]].mean(1)
                off = xyz[:, [0, 2] if eye else [0, 1]].copy()
                off[:, 0] -= np.sign(off[:, 0]) * (280 if eye else 50)
                if not eye:
                    off[:, 1] -= np.sign(off[:, 1]) * 20
                rho = np.linalg.norm(off, axis=1)
                take = (
                    (abs(rho - (6.75 if eye else 5.5)) < 0.55 * H)
                    & (off[:, int(axis > 0)] * (2 * bit - 1) < 0)
                    & (abs(xyz[:, 1 if eye else 2]) < (23 if eye else 4))
                )
                ids = ids[take]
                if not len(ids):
                    continue
                counts[int(eye)] += len(ids)
                if eye:
                    clamp[
                        fine[second[first[ids][:, wall]][:, :, wall]][:, :, :, wall]
                    ] = True
                else:
                    area = H**2 * abs(off[take, int(axis > 0)]) / rho[take]
                    np.add.at(area_sum, edge[ids], area[:, None] / 4)
                    faces.append((edge[ids], first[ids][:, wall], area, wall))
    require(
        counts
        == [sum(r["faces"] for r in bores[2:]), sum(r["faces"] for r in bores[:2])],
        "Different coarse bore faces",
    )
    require(
        np.allclose(area_sum / area_sum.sum(), weights, rtol=1e-12, atol=1e-16),
        "Bore areas changed",
    )
    for face, children, area, wall in faces:
        share = area[:, None] / (4 * area_sum[face])
        for j in range(4):
            for k in range(4):
                sub = second[children[:, j]][:, wall][:, k]
                target = fine[sub][:, wall]
                T = np.kron(maps[2 * (j // 2) + k // 2], maps[2 * (j % 2) + k % 2])
                for case, f in enumerate(rhs):
                    np.add.at(f, target, T @ (loads[case][face] * share[:, :, None]))
    require(not np.any(rhs[:, clamp]), "Clamped load")
    return clamp, rhs, counts


def native(lib, direct, middle, finest, rhs, dest):
    ptr, row, blocks = direct
    trace = np.zeros((2, 2))
    arrays = (*direct, *middle, *finest, rhs, dest, trace)
    require(
        all(arr.flags.c_contiguous for arr in arrays)
        and ptr.dtype == np.int64
        and row.dtype == np.int32
        and ptr[-1] == len(row) == len(blocks)
        and blocks.shape[1:] == (9,)
        and blocks.dtype == dest.dtype == rhs.dtype == np.float64
        and dest.flags.writeable
        and dest.shape == rhs.shape == (2, len(finest[2]), 3),
        "Native buffers",
    )
    dims = [len(ptr) - 1]
    for cells, k, p, width, clamp in (middle, finest):
        require(
            cells.dtype == p.dtype == width.dtype == np.int32
            and k.shape == (24, 24)
            and k.dtype == np.float64
            and clamp.dtype == np.bool_
            and p.shape == (len(width), 8)
            and cells.shape[1:] == (8,)
            and width.shape == clamp.shape == (len(p),),
            "Native mesh",
        )
        dims.extend([len(p), len(cells)])
    lib.three_level.argtypes = [ct.c_int] * len(dims) + [ct.c_void_p] * len(arrays)
    status = lib.three_level(*dims, *(a.ctypes.data for a in arrays))
    require(status == 0 and np.isfinite(dest).all(), f"V-cycle refused ({status})")
    return trace


def run(args):
    out = args.output
    out.mkdir(mode=0o700)
    study = json.loads(h.STUDY.read_text())
    hist = json.loads((args.coarse / "result.json").read_text())
    prior = json.loads((args.middle / "result.json").read_text())
    (base,) = [r for r in hist["levels"] if r["pitch_mm"] == H]
    variant = hist.get("variant", "reference")
    surface = nested.checked_surface(variant)
    first_file = args.coarse / "fields-1.5.npz"
    mid_file = args.middle / "fields-0.75.npz"
    require(
        hist["study_sha256"] == sha(h.STUDY) == h.STUDY_SHA
        and prior.get("variant", "reference") == variant
        and hist["retained_stl_sha256"] == prior["retained_stl_sha256"] == surface
        and prior["coarse_results_sha256"] == sha(args.coarse / "result.json")
        and prior["coarse_fields_sha256"] == sha(first_file) == base["fields_sha256"]
        and prior["fields_sha256"] == sha(mid_file)
        and all(
            sha(h.SOURCE / k) == prior["sources"][k]
            for k in ("hexa.py", "nested.py", "nested.cpp")
        )
        and base["status"] == "balanced_elastic_screen"
        and prior["refined_grid_mm"] == H / 2,
        "Missing chain to direct PicoGK source",
    )
    origin = np.ceil(np.array([302, 42, 36]) / H).astype(int)
    a = np.zeros(2 * origin, bool)
    with np.load(first_file) as z:
        x, cells, fixed = z["xyz_mm"], z["cells"], z["fixed"]
        ids = np.rint(x[cells[:, 0]] / H).astype(int) + origin
        a[tuple(ids.T)] = True
        require(
            h.topology(a)["components"] == 1
            and np.array_equal(np.argwhere(a), ids)
            and np.array_equal(x[cells], (ids[:, None, :] + CORNERS - origin) * H),
            "Invalid root cells",
        )
        fix, w, bores = h.fixture(a, ids, x, cells, study["geometry"], H)
        require(
            np.array_equal(fix, fixed)
            and bores == base["bores"] == prior["coarse_bores"],
            "Root fixture",
        )
    loads = np.stack([h.transfer(x, w, study["load_cases"][case]) for case in CASES])
    mid, xm, cm, first, pm, wm, Pm, _ = split(a, origin, H, cells, x)
    clamp_m, rm = nested.face_transfer(
        x, cells, first, cm, w, loads, fixed, xm, Pm, study["geometry"], a, ids, bores
    )
    with np.load(mid_file) as z:
        require(
            all(
                np.array_equal(z[k], v)
                for k, v in (("xyz_mm", xm), ("cells", cm), ("fixed", clamp_m))
            ),
            "Changed middle mesh",
        )
        um = np.stack([z[name + "_u_mm"] for name in CASES])
    E, nu = study["material"]["E_MPa"], study["material"]["nu"]
    K0 = h.brick(H, E, nu)[0]
    Km, gm, lam, mu = h.brick(H / 2, E, nu)
    Kf, grad, _, _ = h.brick(H / 4, E, nu)
    print("Replaying parent fields", flush=True)
    for c, name in enumerate(CASES):
        replay, _ = h.recover(xm, cm, clamp_m, um[c], rm[c], gm, lam, mu, H / 2)
        require(
            all(prior["cases"][name][k] == v for k, v in replay.items()),
            "Parent field changed",
        )
    del Pm
    print("Building 4x mesh", flush=True)
    occ, xf, cf, second, pf, wf, Pf, duplicates = split(mid, origin * 2, H / 2, cm, xm)
    del occ, mid
    clamp_f, rf, counts = transfer_quarters(
        x, cells, ids, a, w, loads, fixed, bores, cm, first, second, cf, len(xf)
    )
    require(
        np.all((Pf @ clamp_m.astype(float))[clamp_f] == 1)
        and np.array_equal((Pf.T @ clamp_f.astype(float)) > 0, clamp_m),
        "Different prescribed face space",
    )
    error = [
        np.max(abs(Pf.T @ fine - coarse)) for fine, coarse in zip(rf, rm, strict=True)
    ]
    require(max(error) < 1e-11, "Load transfer mismatch")
    uf = np.empty_like(rf)
    for c in range(2):
        uf[c] = Pf @ um[c]
    require(not np.any(uf[:, clamp_f]), "Nonzero prescribed value")
    np.save(out / "initial.npy", uf)
    del Pf, first, second
    ids = np.where(~fixed, np.cumsum(~fixed) - 1, -1)
    ss = np.where(pm < 0, -1, ids[pm]).astype(np.int32)
    mm = (cm, Km, ss, wm, clamp_m)
    ff = (cf, Kf, pf, wf, clamp_f)
    direct = nested.lower_blocks(cells, ~fixed, K0)
    print(
        "Solving",
        len(cf),
        "elements",
        len(xf),
        "nodes",
        int((~clamp_f).sum() * 3),
        "free DOFs",
        flush=True,
    )
    trace = native(ct.CDLL(str(args.lib.resolve())), direct, mm, ff, rf, uf)
    np.save(out / "solved.npy", uf)
    np.save(out / "trace.npy", trace)
    del mm, ff, pf, wf, direct
    report = {
        "coarse_results_sha256": sha(args.middle / "result.json"),
        "coarse_fields_sha256": sha(mid_file),
        "variant": variant,
        "retained_stl_sha256": surface,
        "source_grid_mm": H / 2,
        "refined_grid_mm": H / 4,
        "coarse_cells": len(cm),
        "cells": len(cf),
        "nodes": len(xf),
        "split_grid_nodes": duplicates,
        "fixed_nodes": int(clamp_f.sum()),
        "loaded_nodes": int(np.any(rf != 0, axis=(0, 2)).sum()),
        "free_dofs": int((~clamp_f).sum() * 3),
        "loaded_faces": counts[0] * 16,
        "fixed_faces": counts[1] * 16,
        "occupied_volume_mm3": len(cf) * (H / 4) ** 3,
        "solver": "Three-grid PCG with symmetric Jacobi smoothing, Q1 transfer and a METIS-ordered Cholesky root.",
        "scope": "Second nested refinement of the frozen 1.5 mm occupancy. Original bilinear wall tractions integrated on all 16 subfaces.",
        "sources": {
            k: sha(h.SOURCE / k)
            for k in (
                "hexa.py",
                "nested.py",
                "nested.cpp",
                "three_level.cpp",
                "three_level.py",
            )
        },
        "library_sha256": sha(args.lib),
        "cases": {},
        "converged": False,
        "strength_qualified": False,
        "manufacturing_authorized": False,
    }
    payload = {"xyz_mm": xf, "cells": cf, "fixed": clamp_f}
    initial = np.load(out / "initial.npy", mmap_mode="r")
    for c, name in enumerate(CASES):
        row, vm = h.recover(xf, cf, clamp_f, uf[c], rf[c], grad, lam, mu, H / 4)
        old = prior["cases"][name]["work_Nmm"]
        delta = nested.increment(uf[c] - initial[c], cf, grad, lam, mu, H / 4)
        tol = abs(row["work_Nmm"] - old - delta) / row["work_Nmm"]
        energy = abs(nested.increment(initial[c], cf, grad, lam, mu, H / 4) / old - 1)
        require(tol < 1e-7 and energy < 1e-7, "Energy mismatch")
        row.update(
            iterations=int(trace[c, 0]),
            relative_recursive_residual=trace[c, 1],
            coarse_work_Nmm=old,
            increment_strain_energy_Nmm=delta / 2,
            energy_norm_fraction=np.sqrt(delta / row["work_Nmm"]),
            transfer_max_error_N=error[c],
            energy_identity_relative_error=tol,
            relative_prolongation_energy_error=energy,
        )
        report["cases"][name] = row
        print(name, row, flush=True)
        payload[name + "_u_mm"] = uf[c]
        payload[name + "_vm_MPa"] = vm
    path = out / "fields-0.375.npz"
    np.savez(path, **payload)
    report["fields_sha256"] = sha(path)
    (out / "result.json").write_text(
        json.dumps(report, indent=2, allow_nan=False) + "\n"
    )


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for key in ("coarse", "middle", "lib", "output"):
        cli.add_argument(key, type=Path)
    run(cli.parse_args())
