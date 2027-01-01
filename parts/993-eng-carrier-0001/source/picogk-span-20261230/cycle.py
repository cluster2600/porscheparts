"""Full 0.75 mm H8 subdivision of the fixed parent geometry for gravity and combined.

Native V-cycle and lower block assembly adapted from the 2026-12-16 study
at 4a9e1b41. Rebuild the coarse model and check every prolongation and load.
"""

import argparse
import ctypes as ct
import json
from pathlib import Path

import numpy as np
import h8 as h
from h8 import require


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


def native(lib, direct, middle, finest, rhs, dest, masters=None, weights=None):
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
            and k.shape == ((24, 24) if masters is None else (len(cells), 24, 24))
            and k.dtype == np.float64
            and clamp.dtype == np.bool_
            and p.shape == (len(width), 8)
            and cells.shape[1:] == (8,)
            and width.shape == clamp.shape == (len(p),),
            "Native mesh",
        )
        dims.extend([len(p), len(cells)])
    signature = [ct.c_int] * len(dims) + [ct.c_void_p] * len(arrays)
    args = [*dims, *(a.ctypes.data for a in arrays)]
    if masters is None:
        kernel = lib.three_level
    else:
        require(
            masters.shape == (len(masters), 4)
            and masters.dtype == np.int32
            and masters.flags.c_contiguous,
            "Invalid hanging nodes",
        )
        kernel = lib.three_coupled
        signature.extend([ct.c_int, ct.c_void_p])
        args.extend([len(masters), masters.ctypes.data])
    if weights is not None:
        require(
            masters is not None
            and weights.shape == finest[2].shape
            and weights.dtype == np.float64
            and weights.flags.c_contiguous,
            "Invalid interpolation weights",
        )
        kernel = lib.three_weighted
        signature.append(ct.c_void_p)
        args.append(weights.ctypes.data)
    kernel.argtypes = signature
    status = kernel(*args)
    require(status == 0 and np.isfinite(dest).all(), f"V-cycle refused ({status})")
    return trace


def run(folder, library, cycle):
    study = h.reactions.report()
    data, _ = h.surface(folder, study, h.SURFACE_SHA, 0.5)
    lib = ct.CDLL(str(library.resolve()))
    names = ["gravity", "combined"]
    cases = [study["cases"][s] for s in names]
    targets = np.array([c["force_N"] + c["local_moment_Nmm"] for c in cases], float)
    targets[:, 3:] /= 100
    limit = np.ceil(np.array([410, 65, 50]) / h.H).astype(int)
    grid, twin = h.sample(lib, data, limit, h.H, h.SHIFT)
    require(np.array_equal(grid, twin), "Ambiguous centres")
    centre, patches = h.patches(grid, limit, study["nominal_mm"])
    O = np.array([0, 0, study["nominal_mm"]["middle_to_tube_line"]])
    result = {
        "retained_stl_sha256": h.SURFACE_SHA,
        "study_sha256": study["input_sha256"],
        "scope": "Fixed 3 mm occupancy only. Nested increments do not bound continuum error.",
        "E_MPa": h.E,
        "nu": h.NU,
        "manufacturing_authorized": False,
        "levels": [],
    }
    previous = None
    for factor in (1, 2, 4):
        pitch = h.H / factor
        print("Preparing", pitch, flush=True)
        if factor > 1:
            parent = grid
            grid = grid.repeat(2, 0).repeat(2, 1).repeat(2, 2)
        xyz, cells, ids, dup = h.connectivity(grid, limit * factor, pitch)
        xyz += h.SHIFT
        fixed, rhs = h.loads(grid, cells, xyz, factor, patches, centre, targets)
        k, grad, lam, mu = h.brick(pitch, h.E, h.NU)
        level = {
            "pitch_mm": pitch,
            "cells": len(cells),
            "nodes": len(xyz),
            "free_dofs": 3 * int((~fixed).sum()),
            "split_nodes": dup,
            "cases": {},
        }
        if factor > 1:
            oldxyz, oldcells, oldfixed, oldrhs, old_u = previous
            P = h.refine_map(parent, oldcells, cells, ids, len(xyz))
            require(np.array_equal(P @ oldxyz, xyz), "Inexact geometry")
            require(
                np.all((P @ oldfixed.astype(float))[fixed] == 1)
                and np.array_equal((P.T @ fixed.astype(float)) > 0, oldfixed),
                "Changed fixture",
            )
            err = max(
                float(abs(P.T @ new - old).max())
                for new, old in zip(rhs, oldrhs, strict=True)
            )
            require(err < 1e-9, "Changed virtual work")
            level["max_restriction_error_N"] = err
            guess = np.stack([P @ displ for displ in old_u])
            require(not guess[:, fixed].any(), "Nonzero clamp")
            width = np.diff(P.indptr).astype(np.int32)
            slots = np.full((len(xyz), 8), -1, np.int32)
            slots[np.arange(8) < width[:, None]] = P.indices
            if factor == 2:
                free = np.where(oldfixed, -1, np.cumsum(~oldfixed) - 1)
                slots = np.where(slots < 0, -1, free[slots]).astype(np.int32)
                middle = (cells, k, slots, width, fixed)
            del P
        if factor == 1:
            direct = lower_blocks(cells, ~fixed, k)
        if factor < 4:
            u, _ = h.solve(lib, k, cells, fixed, rhs)
        else:
            u = guess.copy()
            trace = native(
                ct.CDLL(str(cycle.resolve())),
                direct,
                middle,
                (cells, k, slots, width, fixed),
                rhs,
                u,
            )
        for j, name in enumerate(names):
            row = h.recover(xyz - O, cells, fixed, u[j], rhs[j], grad, lam, mu, pitch)
            if factor > 1:
                old = result["levels"][-1]["cases"][name]["work_Nmm"]
                correction = h.increment(u[j] - guess[j], cells, grad, lam, mu, pitch)
                row["work_change_pct"] = 100 * (row["work_Nmm"] / old - 1)
                row["relative_increment_energy_norm_pct"] = 100 * np.sqrt(
                    correction / row["work_Nmm"]
                )
                row["relative_error"]["galerkin"] = (
                    abs(row["work_Nmm"] - old - correction) / old
                )
                require(
                    row["relative_error"]["galerkin"] < 1e-7, "Galerkin identity failed"
                )
            if factor == 4:
                row["iterations"] = int(trace[j, 0])
                row["recursive_residual"] = trace[j, 1]
            level["cases"][name] = row
            print(name, row["work_Nmm"], flush=True)
        result["levels"].append(level)
        previous = xyz, cells, fixed, rhs, u
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    p.add_argument("library", type=Path)
    p.add_argument("cycle", type=Path)
    p.add_argument("output", type=Path)
    a = p.parse_args()
    result = run(a.folder, a.library, a.cycle)
    with a.output.open("x") as stream:
        json.dump(result, stream, indent=2, allow_nan=False)
        stream.write("\n")
