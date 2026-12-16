"""Conservative mixed-operator marking ceiling from a verified edge superset.

Run after continuousN, jumps-hN-1 and geoN in the same WORK directory:
  python -B facebound.py WORK NEW_DIR --level 13 --seeds 200000 --depth 4

Only complete face neighborhoods of sampled high-weight cells outside the
optimistic edge domain are tested. Every untested unprotected cell gets full
credit. Positive tests never constitute evidence of a constructible face.
"""

import argparse
import ctypes as ct
import json
import math
import resource
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from h12probe import (
    CASES,
    PROTECTED,
    SOURCES,
    checked,
    inputs,
    require,
    sha,
    source_info,
)
from h12select import ptr


def native(path, eigen):
    subprocess.run(
        [
            "clang++",
            "-O2",
            "-std=c++20",
            "-ffp-contract=off",
            *(["-dynamiclib"] if sys.platform == "darwin" else ["-shared", "-fPIC"]),
            f"-I{eigen}",
            str(SOURCES / "facebound.cpp"),
            "-o",
            str(path),
        ],
        check=True,
    )
    lib = ct.CDLL(str(path.resolve()))
    i, p = ct.c_int, ct.c_void_p
    lib.probe_one.argtypes = [p, p, i, i]
    lib.incidence.argtypes = [p, i, p, p]
    lib.incidence.restype = None
    lib.screen_seeds.argtypes = [i, i] + [p] * 7 + [i, i, p, p]
    return lib


def controls(lib):
    def one(v, u, cap=128, depth=4):
        return lib.probe_one(*ptr(v, u), cap, depth)

    tetra = np.array(
        [
            [0.0, 0.0, 0.0],
            [1.0, 0.0, 0.0],
            [0.0, 1.0, 0.0],
            [0.0, 0.0, 1.0],
            [0.0, 0.0, -1.0],
        ]
    )
    require(one(tetra, tetra) > 0, "Regular dyadic split lost")
    flat = tetra.copy()
    flat[3, 2] = 1.0e-6
    require(one(flat, flat) == -2 and one(tetra, flat) == -2, "Altitude exclusion")
    # The altitude screen alone leaves this face unresolved. Subdivision
    # of the admissible weight triangle rules out the full continuum.
    flat[3, 2] = 1.2e-6
    require(
        one(flat, flat, depth=0) == 2 and one(flat, flat, depth=4) == -5,
        "Continuous subdivision exclusion",
    )
    # The xy minor is odd and coprime to one of the remaining minors.
    u = math.ulp(1.0)
    a = tetra + np.array([1.0, 1.0, 2.0])
    a[1] = [2.0, 1.0 + u, 2.0]
    a[2] = [1.0 + u, 2.0, 2.0 + 2 * u]
    require(one(a, a) == -3, "Cramer exclusion")
    # A coarse integer-lattice grid with a representable interior point.
    a[1] = [2.0, 1.0 + 4 * u, 2.0]
    a[2] = [1.0 + 4 * u, 2.0, 2.0 + 8 * u]
    require(one(a, a) > 0, "Valid lattice witness lost")
    rng = np.random.default_rng(993)
    for _ in range(120):
        scale = 2.0 ** int(rng.integers(-10, 6))
        q = tetra.copy()
        q[3, 2] = 2.0 ** (-int(rng.integers(1, 17)))
        q[4, 2] = -q[3, 2]
        q *= scale
        require(one(q, q) > 0, "Known-good dyadic face rejected")
    cells = np.array([[0, 1, 2, 3], [0, 2, 1, 4]], np.int32)
    seeds = np.array([0], np.int32)
    locked = np.zeros(2, np.uint8)
    code, adj = scan(lib, 5, cells, [tetra, tetra], seeds, locked, 32, 3, 1)
    require((code > 0).sum() == 1 and adj[0, 3] == 1, "Broken two-sided incidence")
    locked[1] = 1
    code, adj = scan(lib, 5, cells, [tetra, tetra], seeds, locked, 32, 3, 1)
    require((code < 0).all(), "Protected neighbor not excluded")
    return {
        "dyadic_valid": 121,
        "adjacent_sides": True,
        "protected": True,
        "unimodular": True,
        "altitude": True,
        "continuous": True,
    }


def scan(lib, n, cells, frames, seeds, locked, cap, depth, workers):
    counts = np.bincount(cells.ravel(), minlength=n)
    start = np.cumsum(np.r_[0, counts], dtype=np.int32)
    ids = np.empty(cells.size, np.int32)
    cursor = start.copy()
    lib.incidence(*ptr(cells), len(cells), *ptr(cursor, ids))
    status = np.zeros((len(seeds), 4), np.int8)
    neighbor = np.full((len(seeds), 4), -1, np.int32)
    args = ptr(cells, *frames, start, ids, seeds, locked)

    def batch(i):
        require(
            lib.screen_seeds(
                i, min(len(seeds), i + 2048), *args, cap, depth, *ptr(status, neighbor)
            )
            == 0,
            "Nonmanifold seed",
        )

    with ThreadPoolExecutor(max_workers=workers) as pool:
        list(pool.map(batch, range(0, len(seeds), 2048)))
    require((status != 0).all(), "Incomplete seed scan")
    return status, neighbor


def run(args):
    start = time.monotonic()
    args.output.mkdir(mode=0o700)
    library = args.output / "facebound.dylib"
    lib = native(library, args.eigen)
    checked_cases = controls(lib)
    if args.controls:
        print(checked_cases)
        return
    work, level = args.work, args.level
    marking = work / f"jumps-h{level}-1"
    geo = work / f"geo{level}"
    domain = work / f"continuous{level}"
    info, pin, assembly, _ = source_info(marking, level)
    frames, cells, free, protect, w, key = inputs(geo, marking, level)
    digest = sha(domain / "result.json")
    meta = json.loads(checked(domain / "result.json", digest).read_text())
    require(
        key == pin == meta["marking_sha256"]
        and meta["source_assembly_sha256"] == assembly
        and meta["protected_sha256"] == PROTECTED
        and meta["domain"] == f"complete_H{level}_relaxed_continuous_condition"
        and meta["status"] == f"H{level + 1}_domain_probe_only"
        and meta["union_seed_cells"] == len(cells),
        "Domain mismatch",
    )
    reachable = np.zeros(len(cells), bool)
    with np.load(checked(domain / "inventory.npz", meta["inventory_sha256"])) as z:
        ids = z["parents"]
        require(
            ids.ndim == 1
            and ids.dtype == np.int32
            and ids.min() >= 0
            and ids.max() < len(cells)
            and np.array_equal(z["seeds"], np.arange(len(cells), dtype=np.int32)),
            "Not a complete edge superset",
        )
        reachable[ids] = True
        del ids
    require(not reachable[protect].any(), "Protected edge parent")
    for k, name in enumerate(CASES):
        require(
            abs(math.fsum(w[reachable, k]) - meta["full_no_budget_upper"][name])
            < 1.0e-12,
            "Wrong continuous coverage",
        )
    locked = np.zeros(len(cells), np.uint8)
    locked[protect] = 1
    unavailable = ~reachable & ~locked.astype(bool)
    score = args.gravity * w[:, 0] + (1.0 - args.gravity) * w[:, 1]
    score[~unavailable] = -1
    n = min(args.seeds, int(unavailable.sum()))
    require(n > 0, "No missing cells")
    seeds = np.argpartition(score, -n)[-n:].astype(np.int32)
    require(unavailable[seeds].all(), "Selected reachable or protected cell")
    print("Unreachable seeds", len(seeds), "weight", w[seeds].sum(0), flush=True)
    status, neighbor = scan(
        lib, len(free), cells, frames, seeds, locked, args.cap, args.depth, args.workers
    )
    possible = (status > 0).any(1)
    excluded = seeds[~possible]
    keep = ~locked.astype(bool)
    keep[excluded] = False
    result = {}
    for k, name in enumerate(CASES):
        # Normalize by the archived fsum. Final fractions are conservative
        # to within a small roundoff allowance, distinct from SVD guards.
        denom = info["vectors"][name]["total"]
        a = np.load(
            checked(
                marking / (name + "-indicator.npy"), info["vectors"][name]["npy_sha256"]
            ),
            mmap_mode="r",
        )
        require(denom == math.fsum(a) > 0, "Wrong denominator")
        upper = min(1.0, math.fsum(a[keep]) / denom + 1.0e-12)
        result[name] = {
            "edge_only": math.fsum(a[reachable]) / denom,
            "face_seed_eligible": math.fsum(a[seeds[possible]]) / denom,
            "face_seed_excluded": math.fsum(a[excluded]) / denom,
            "untested": math.fsum(a[keep & ~reachable]) / denom
            - math.fsum(a[seeds[possible]]) / denom,
            "optimistic_upper": upper,
            "below_half": upper < 0.5,
        }
    with (args.output / "sample.npz").open("xb") as f:
        np.savez(f, seeds=seeds, status=status, neighbor=neighbor)
    require(
        sha(domain / "result.json") == digest and sha(marking / "result.json") == pin,
        "Evidence changed",
    )
    data = {
        "status": "mixed_numerical_domain_probe_only",
        "level": level,
        "seed_count": n,
        "requested": args.seeds,
        "domain_sha256": digest,
        "inventory_sha256": meta["inventory_sha256"],
        "marking_sha256": pin,
        "source_assembly_sha256": assembly,
        "protected_sha256": PROTECTED,
        "condition_guard": 1000010,
        "sample_sha256": sha(args.output / "sample.npz"),
        "seeds_excluded": len(excluded),
        "denominator_cap": args.cap,
        "continuous_depth": args.depth,
        "gravity_weight": args.gravity,
        "sources": {
            p.name: sha(p)
            for p in [
                Path(__file__),
                SOURCES / "facebound.cpp",
                SOURCES / "altface.cpp",
                SOURCES / "h12select.cpp",
                SOURCES / "repack.cpp",
                SOURCES / "h12probe.py",
            ]
        },
        "native_library_sha256": sha(library),
        "controls": checked_cases,
        "coverage": result,
        "status_counts": {
            name: int((status == code).sum())
            for code, name in [
                (-1, "boundary_or_protected"),
                (-2, "opposite_triangle"),
                (-3, "lattice_order_below_three"),
                (-4, "exhaustive_small_lattice"),
                (-5, "continuous_condition"),
                (1, "possible_small_lattice"),
                (2, "unresolved"),
            ]
        },
        "scope": "Numerical upper for disjoint one-star edge and triangular face insertions only. Every untested unprotected cell and every unresolved position receive credit. Exact dyadic denominator exclusions, floating-point condition screens with a safety margin, no exact-real SVD proof.",
        "elapsed": time.monotonic() - start,
        "peak_rss": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
    }
    with (args.output / "result.json").open("x") as f:
        json.dump(data, f, indent=2, allow_nan=False)
    print(data)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("work", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--eigen", type=Path, default=Path("/opt/homebrew/include/eigen3"))
    p.add_argument("--level", type=int, required=True)
    p.add_argument("--controls", action="store_true")
    p.add_argument("--seeds", type=int, default=200000)
    p.add_argument("--cap", type=int, default=128)
    p.add_argument("--depth", type=int, default=4)
    p.add_argument("--gravity", type=float, default=0.9)
    p.add_argument("--workers", type=int, default=4)
    args = p.parse_args()
    require(
        0 < args.seeds < 2**26
        and 3 <= args.cap <= 4096
        and 0 <= args.depth <= 12
        and 0 <= args.gravity <= 1
        and 0 < args.workers <= 8,
        "Invalid parameters",
    )
    run(args)
