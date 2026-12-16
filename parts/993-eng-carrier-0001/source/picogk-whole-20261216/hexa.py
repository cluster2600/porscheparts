"""Screen the retained 0.25 mm direct PicoGK carrier on independent Q1 grids.

clang++ -std=c++17 -O3 -dynamiclib hexa.cpp -framework Accelerate -o hexa.dylib
python -B hexa.py retained.stl hexa.dylib NEW_OUTPUT_DIRECTORY [--factor-gib 6]
"""

import argparse
import ctypes as ct
import hashlib
import itertools
import json
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
from pathlib import Path

import numpy as np
from scipy import ndimage

SOURCE = Path(__file__).resolve().parent
STUDY = SOURCE.parent / "design-20261016/bounded-webs.json"
SURFACE_SHA = "b77f459759131018fbb01b7821072fbf62eb110b8f7ee50fb5c6f8c4ee85774f"
STUDY_SHA = "8637fa166fbb1853c118a84a4952c5c15f049f3599c27c6a39078c440adc6614"
VOLUME = 289545.53740057204
CORNERS = np.array(list(itertools.product((0, 1), repeat=3)))
CASES = ("gravity", "combined")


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


def grid(lib, data, h):
    limit = np.ceil(np.array([302, 42, 36]) / h).astype(int)
    axes = [(np.arange(-n, n) + 0.5) * h for n in limit]
    # Use opposite sub-micron perturbations to quantify boundary ties.
    a = scan(
        lib, data, [v + e for v, e in zip(axes, (1.1e-7, 1.3e-7, 1.7e-7), strict=True)]
    )
    b = scan(
        lib, data, [v - e for v, e in zip(axes, (1.1e-7, 1.3e-7, 1.7e-7), strict=True)]
    )
    return a, limit, int(np.count_nonzero(a != b))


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


def fixture(a, indices, xyz, cells, geometry, h):
    fixed = np.zeros(len(xyz), bool)
    weights = np.zeros(len(xyz))
    pad_counts = []
    # Pick exposed brick faces entering the nominal bore. Use projected
    # face areas, assigning one quarter of each to each incident node.
    for eye in (True, False):
        axis = 1 if eye else 2
        plane = [0, 3 - axis]
        centres = (
            [[x, 0] for x in geometry["end_centres_x_mm"]]
            if eye
            else geometry["central_bolt_centres_xy_mm"]
        )
        radius = geometry["end_bore_radius_mm" if eye else "central_bore_radius_mm"]
        span = geometry["end_length_mm" if eye else "thickness_mm"] / 2
        for center in centres:
            w = np.zeros(len(xyz))
            selected = 0
            for i, d in enumerate(plane):
                for sign in (-1, 1):
                    step = np.eye(3, dtype=int)[d] * sign
                    free = ~a[tuple((indices + step).T)]
                    faces = cells[free][:, CORNERS[:, d] == (sign + 1) // 2]
                    p = xyz[faces].mean(axis=1)
                    r = p[:, plane] - center
                    rho = np.linalg.norm(r, axis=1)
                    mask = (
                        (abs(p[:, axis]) < span)
                        & (abs(rho - radius) <= h * 0.55)
                        & (r[:, i] * sign < 0)
                    )
                    selected += int(mask.sum())
                    area = h * h * abs(r[mask, i]) / rho[mask]
                    np.add.at(w, faces[mask], area[:, None] / 4)
            require(
                selected > 0 and not np.any((w > 0) & ((weights > 0) | fixed)),
                "Missing or overlapping bores",
            )
            pad_counts.append(
                {
                    "faces": selected,
                    "nodes": int((w > 0).sum()),
                    "projected_mm2": float(w.sum()),
                }
            )
            if eye:
                fixed |= w > 0
            else:
                weights += w / w.sum() / len(centres)
    return fixed, weights, pad_counts


def transfer(xyz, weights, case):
    positions = xyz[weights > 0]
    x, y, z = positions.T / 100
    A = np.zeros((len(x), 3, 6))
    A[:, :, :3] = np.eye(3)
    A[:, 0, 4], A[:, 0, 5] = z, -y
    A[:, 1, 3], A[:, 1, 5] = -z, x
    A[:, 2, 3], A[:, 2, 4] = y, -x
    target = np.r_[case["force_N"], np.asarray(case["moment_Nmm"]) / 100]
    W = A * weights[weights > 0, None, None]
    coeff = np.linalg.solve(np.einsum("nij,nik->jk", A, W), target)
    f = np.zeros_like(xyz)
    f[weights > 0] = W @ coeff
    resultant = np.r_[f.sum(axis=0), np.cross(xyz, f).sum(axis=0) / 100]
    require(np.max(abs(resultant - target)) < 1e-8, "Load transfer failed")
    return f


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


def solve(lib, ke, cells, fixed, forces, budget=3):
    dof = np.full(len(fixed), -1, np.int32)
    n = int((~fixed).sum())
    dof[~fixed] = np.arange(n)
    blocks = np.ascontiguousarray(dof[cells], dtype=np.int32)
    rhs = np.ascontiguousarray(forces[:, ~fixed], dtype="d")
    sizes = np.zeros(3, np.int64)
    require(
        blocks.shape == (len(cells), 8)
        and rhs.shape == (2, n, 3)
        and ke.shape == (24, 24)
        and ke.dtype == np.float64
        and ke.flags.c_contiguous,
        "Invalid assembly",
    )
    lib.solve.argtypes = [ct.c_int, ct.c_int, *([ct.c_void_p] * 4), ct.c_int]
    status = lib.solve(
        n,
        len(cells),
        blocks.ctypes.data,
        ke.ctypes.data,
        rhs.ctypes.data,
        sizes.ctypes.data,
        budget,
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


def recover(xyz, cells, fixed, u, f, grad, lam, mu, h):
    """Reintegrate constitutive stresses, without using the assembled matrix."""
    require(np.all(u[fixed] == 0), "Nonzero support displacement")
    internal = np.zeros_like(xyz)
    energy = 0.0
    vm = np.empty((len(cells), 8))
    dv = h**3 / 8
    for start in range(0, len(cells), 8192):
        block = cells[start : start + 8192]
        deriv = np.einsum("eia,qib->eqab", u[block], grad)
        strain = (deriv + deriv.swapaxes(2, 3)) * 0.5
        trace = np.trace(strain, axis1=2, axis2=3)
        stress = 2 * mu * strain + lam * trace[:, :, None, None] * np.eye(3)
        energy += 0.5 * dv * np.einsum("eqab,eqab->", strain, stress)
        np.add.at(internal, block, dv * np.einsum("eqab,qib->eia", stress, grad))
        dev = strain - trace[:, :, None, None] * np.eye(3) / 3
        vm[start : start + len(block)] = mu * np.sqrt(
            6 * np.einsum("eqab,eqab->eq", dev, dev)
        )
    reaction = internal[fixed]
    residual = f.copy()
    residual[fixed] += reaction
    work = float((f * u).sum())
    require(work > 0 and np.isfinite(vm).all(), "Invalid field")
    scale = float(np.linalg.norm(f, axis=1).sum())
    err = {
        "energy": abs(2 * energy / work - 1),
        "force": np.linalg.norm(residual.sum(0)) / scale,
        "moment": np.linalg.norm(np.cross(xyz, residual).sum(0))
        / (scale * np.linalg.norm(xyz, axis=1).max()),
        "free_residual": np.linalg.norm((internal - f)[~fixed]) / np.linalg.norm(f),
    }
    require(all(e < 1e-7 for e in err.values()), f"Elastic balance failed {err}")
    peak, q = np.unravel_index(vm.argmax(), vm.shape)
    center = xyz[cells[peak]].mean(axis=0)
    return {
        "work_Nmm": work,
        "strain_energy_Nmm": energy,
        "displacement_max_mm": float(np.linalg.norm(u, axis=1).max()),
        "vm_gauss_p95_MPa": float(np.percentile(vm, 95)),
        "vm_gauss_peak_MPa": float(vm.max()),
        "peak_position_mm": (
            center + h * 0.5 * (2 * CORNERS[q] - 1) / np.sqrt(3)
        ).tolist(),
        "reaction_N": reaction.sum(0).tolist(),
        "reaction_moment_Nmm": np.cross(xyz[fixed], reaction).sum(0).tolist(),
        "relative_error": err,
    }, vm


def screen(args, h):
    folder = args.output
    study = json.loads(STUDY.read_text())
    lib = ct.CDLL(str(args.library.resolve()))
    data = np.memmap(args.stl, dtype="u1", mode="r", offset=84)
    a, limit, ties = grid(lib, data, h)
    del data
    count = int(a.sum())
    volume = count * h**3
    material = study["material"]
    shell = study["geometry"]["arm_shell"]
    info = {
        "pitch_mm": h,
        "occupancy_sha256": hashlib.sha256(a).hexdigest(),
        "cells": count,
        "volume_mm3": volume,
        "mass_kg": volume * material["density_tonne_mm3"] * 1000,
        "volume_bias_pct": 100 * (volume / VOLUME - 1),
        "opposite_offset_changes": ties,
        "nominal_cap_cells": shell["cap_mm"] / h,
        "nominal_web_cells": shell["web_mm"] / h,
        **topology(a),
    }
    if info["components"] != 1 or ties:
        info["status"] = "refused_geometry"
        return info
    xyz, cells, ind, duplicates = connectivity(a, limit, h)
    require(
        np.all(ind > 0) and np.all(ind < np.array(a.shape) - 1),
        "Insufficient empty grid padding",
    )
    fixed, w, bc = fixture(a, ind, xyz, cells, study["geometry"], h)
    forces = np.stack([transfer(xyz, w, study["load_cases"][name]) for name in CASES])
    ke, grad, lam, mu = brick(h, material["E_MPa"], material["nu"])
    info.update(
        nodes=len(xyz),
        free_dofs=3 * int((~fixed).sum()),
        split_grid_nodes=duplicates,
        bores=bc,
    )
    print(h, "cells", count, "DOFs", info["free_dofs"], flush=True)
    try:
        u, sizes = solve(lib, ke, cells, fixed, forces, args.factor_gib)
    except MemoryError as exc:
        info.update(status="refused_factor_budget", allocation_bytes=exc.args[0])
        return info
    info.update(status="balanced_elastic_screen", allocation_bytes=sizes, cases={})
    payload = {"xyz_mm": xyz, "cells": cells, "fixed": fixed}
    for name, displacements, f in zip(CASES, u, forces, strict=True):
        result, vm = recover(xyz, cells, fixed, displacements, f, grad, lam, mu, h)
        info["cases"][name] = result
        print(h, name, result["work_Nmm"], result["relative_error"], flush=True)
        payload[name + "_u_mm"] = displacements
        payload[name + "_vm_MPa"] = vm
    path = folder / f"fields-{h}.npz"
    np.savez(path, **payload)
    info["fields_sha256"] = sha(path)
    return info


def run(args):
    require(
        sha(STUDY) == STUDY_SHA and sha(args.stl) == SURFACE_SHA,
        "Wrong study or retained STL",
    )
    study = json.loads(STUDY.read_text())
    args.output.mkdir(mode=0o700)
    # Isolate each factorization in a fresh process to avoid retained allocator arenas.
    levels = []
    for h in (2.0, 1.5, 1.375, 4 / 3, 1.3, 1.25, 1.1):
        with ProcessPoolExecutor(
            max_workers=1, mp_context=get_context("spawn")
        ) as pool:
            levels.append(pool.submit(screen, args, h).result())
    passed = [row for row in levels if row["status"] == "balanced_elastic_screen"]
    require(len(passed) >= 2, "Insufficient admitted grids")
    quantities = (
        "work_Nmm",
        "displacement_max_mm",
        "vm_gauss_p95_MPa",
        "vm_gauss_peak_MPa",
    )
    for prev, fine in itertools.pairwise(passed):
        fine["change_pct_from_previous_solved_grid"] = {
            case: {
                q: 100 * (fine["cases"][case][q] / prev["cases"][case][q] - 1)
                for q in quantities
            }
            for case in CASES
        }
    result = {
        "scope": "Independent direct PicoGK carrier. Non-nested voxel grids with changing boundaries. Nominal web and cap are underresolved.",
        "retained_stl_sha256": SURFACE_SHA,
        "retained_volume_mm3": VOLUME,
        "study_sha256": STUDY_SHA,
        "sources": {name: sha(SOURCE / name) for name in ("hexa.cpp", "hexa.py")},
        "library_sha256": sha(args.library),
        "method": "Fixed origin. Occupied cell centres by oriented Z rays. Reject offset-sensitive classifications. Split edge/point contacts. Q1 full 2x2x2 Gauss. Accelerate METIS Cholesky.",
        "fixture": "Two Y-eye walls fixed. Four Z-bore walls loaded by projected area, equal group weights, minimum weighted norm transfer about the origin. Bore order follows the study.",
        "material": {
            k: study["material"][k] for k in ("E_MPa", "nu", "density_tonne_mm3")
        },
        "load_cases": {k: study["load_cases"][k] for k in CASES},
        "allocation_order": ["factor", "workspace", "lower_block_matrix"],
        "factor_budget_bytes": args.factor_gib << 30,
        "levels": levels,
        "converged": False,
        "strength_qualified": False,
        "manufacturing_authorized": False,
    }
    (args.output / "result.json").write_text(
        json.dumps(result, indent=2, allow_nan=False) + "\n"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("stl", "library", "output"):
        parser.add_argument(key, type=Path)
    parser.add_argument(
        "--factor-gib",
        type=int,
        default=3,
        choices=[3, 6],
        help="Cap the total bytes of factor, workspace and lower matrix in GiB.",
    )
    run(parser.parse_args())
