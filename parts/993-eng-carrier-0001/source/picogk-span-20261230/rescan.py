"""Refine the independent 1.5 mm occupancy without changing its boundary.

python -B rescan.py COARSE_RUN h8.dylib two.dylib h8.json NEW_REPORT.json

Use the original 3 mm fixture squares at both levels. Check the independent
1.5 mm rescan against h8.json before the 0.75 mm nested solve. Compare this
branch with cycle.py at equal pitch to separate geometry from approximation.
Copyright (c) 2026 Maxime Grenu. All rights reserved.
"""

import argparse
import ctypes as ct
import hashlib
import json
from pathlib import Path

import h8 as h
import numpy as np
from cycle import lower_blocks
from h8 import require

NAMES = ("gravity", "combined")


def native(lib, direct, cells, k, P, oldfixed, fixed, rhs, guess):
    """Solve both cases using the free parent block matrix as a coarse inverse."""
    ptr, row, blocks = direct
    width = np.diff(P.indptr).astype(np.int32)
    slots = np.full((len(width), 8), -1, np.int32)
    free = np.where(oldfixed, -1, np.cumsum(~oldfixed) - 1)
    slots[np.arange(8) < width[:, None]] = free[P.indices]
    trace = np.zeros((2, 2))
    u = guess.copy()
    arrays = (*direct, cells, k, slots, width, fixed, rhs, u, trace)
    require(
        all(a.flags.c_contiguous for a in arrays)
        and ptr.dtype == np.int64
        and ptr.shape == (int((~oldfixed).sum()) + 1,)
        and row.dtype == cells.dtype == np.int32
        and ptr[-1] == len(row) == len(blocks)
        and blocks.shape[1:] == (9,)
        and blocks.dtype == k.dtype == u.dtype == rhs.dtype == np.float64
        and k.shape in ((24, 24), (len(cells), 24, 24))
        and cells.shape[1:] == (8,)
        and fixed.dtype == np.bool_
        and len(width) == len(fixed)
        and u.shape == rhs.shape == (2, len(fixed), 3),
        "Invalid two-level buffers",
    )
    kernel = lib.two_level if k.ndim == 2 else lib.two_variable
    kernel.argtypes = [ct.c_int] * 3 + [ct.c_void_p] * len(arrays)
    status = kernel(
        len(ptr) - 1, len(fixed), len(cells), *(a.ctypes.data for a in arrays)
    )
    require(
        status == 0 and np.isfinite(u).all() and np.all(trace[:, 1] < 1e-9),
        f"Two-level solve refused ({status})",
    )
    return u, trace


def run(folder, library, cycle, reference):
    audit = h.reactions.report()
    history = json.loads(reference.read_bytes())
    data, _ = h.surface(folder, audit, h.SURFACE_SHA, 0.5)
    require(
        history["retained_stl_sha256"] == h.SURFACE_SHA
        and history["input_sha256"] == audit["input_sha256"]
        and history["E_MPa"] == h.E
        and history["nu"] == h.NU,
        "Wrong reference analysis",
    )
    lib = ct.CDLL(str(library.resolve()))
    limit = np.ceil(np.array([410, 65, 50]) / h.H).astype(int)
    base, twin = h.sample(lib, data, limit, h.H, h.SHIFT)
    require(np.array_equal(base, twin), "Ambiguous fixture grid")
    centre, patches = h.patches(base, limit, audit["nominal_mm"])
    grid, twin = h.sample(lib, data, 2 * limit, h.H / 2, h.SHIFT)
    prior = history["levels"]["rescan"]
    require(
        np.array_equal(grid, twin)
        and hashlib.sha256(grid).hexdigest() == prior["occupancy_sha256"]
        and h.topology(grid)["components"] == 1,
        "Changed rescan",
    )
    cases = [audit["cases"][name] for name in NAMES]
    targets = np.array([c["force_N"] + c["local_moment_Nmm"] for c in cases], float)
    targets[:, 3:] /= 100
    O = np.array([0, 0, audit["nominal_mm"]["middle_to_tube_line"]])
    report = {
        "retained_stl_sha256": h.SURFACE_SHA,
        "study_sha256": audit["input_sha256"],
        "reference_h8_sha256": h.sha(reference),
        "scope": "Fixed independent 1.5 mm occupancy, identical clamps and tractions. Increments do not bound continuum error.",
        "E_MPa": h.E,
        "nu": h.NU,
        "manufacturing_authorized": False,
        "levels": [],
    }
    previous = None
    for factor in (2, 4):
        pitch = h.H / factor
        if factor == 4:
            grid = grid.repeat(2, 0).repeat(2, 1).repeat(2, 2)
        xyz, cells, ids, dup = h.connectivity(grid, limit * factor, pitch)
        xyz += h.SHIFT
        fixed, rhs = h.loads(grid, cells, xyz, factor, patches, centre, targets)
        k, grad, lam, mu = h.brick(pitch, h.E, h.NU)
        level = {
            "pitch_mm": pitch,
            "cells": len(cells),
            "nodes": len(xyz),
            "occupancy_sha256": hashlib.sha256(grid).hexdigest(),
            "free_dofs": 3 * int((~fixed).sum()),
            "split_nodes": dup,
            "cases": {},
        }
        if factor == 2:
            u, _ = h.solve(lib, k, cells, fixed, rhs)
            previous = (grid, xyz, cells, fixed, rhs, u, lower_blocks(cells, ~fixed, k))
        else:
            oldgrid, oldxyz, oldcells, oldfixed, oldrhs, oldu, direct = previous
            P = h.refine_map(oldgrid, oldcells, cells, ids, len(xyz))
            require(np.array_equal(P @ oldxyz, xyz), "Changed geometry")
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
            guess = np.stack([P @ v for v in oldu])
            require(not guess[:, fixed].any(), "Nonzero clamp")
            u, trace = native(
                ct.CDLL(str(cycle.resolve())),
                direct,
                cells,
                k,
                P,
                oldfixed,
                fixed,
                rhs,
                guess,
            )
        for i, name in enumerate(NAMES):
            row = h.recover(xyz - O, cells, fixed, u[i], rhs[i], grad, lam, mu, pitch)
            work = row["work_Nmm"]
            if factor == 2:
                delta = abs(work / prior["cases"][name]["work_Nmm"] - 1)
                require(delta < 1e-7, "Changed rescan work")
                row["relative_error"]["reference_work"] = delta
            else:
                old = report["levels"][0]["cases"][name]["work_Nmm"]
                correction = h.increment(u[i] - guess[i], cells, grad, lam, mu, pitch)
                row["work_change_pct"] = 100 * (work / old - 1)
                row["relative_increment_energy_norm_pct"] = 100 * np.sqrt(
                    correction / work
                )
                row["relative_error"]["galerkin"] = abs(work - old - correction) / old
                require(
                    row["relative_error"]["galerkin"] < 1e-7, "Galerkin identity failed"
                )
                row["iterations"] = int(trace[i, 0])
                row["recursive_residual"] = trace[i, 1]
            level["cases"][name] = row
            print(pitch, name, work, flush=True)
        report["levels"].append(level)
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("folder", "library", "cycle", "reference", "output"):
        parser.add_argument(arg, type=Path)
    args = parser.parse_args()
    result = run(args.folder, args.library, args.cycle, args.reference)
    with args.output.open("x", encoding="utf8") as out:
        json.dump(result, out, indent=2, allow_nan=False)
        out.write("\n")
