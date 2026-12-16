"""Bound gravity or blended coverage under a cap on split tetrahedra.

Assign p to each parent and a residual nonnegative price to each occupied
cell. Every uncovered star shortfall receives separate, full credit.
Directional rounding in certify() is independent of the native PDHG solver.
"""

import argparse
import ctypes
import json
import math
import resource
import subprocess
import time
from pathlib import Path
from h12probe import SOURCES, PROTECTED, checked, require, sha, source_info
import numpy as np

UNITS = 1 << 49
CASES = ("gravity", "combined")


def compile_native(folder):
    source = SOURCES / "pricebound.cpp"
    target = folder / "leveldual.dylib"
    subprocess.run(
        [
            "clang++",
            "-std=c++17",
            "-O3",
            "-ffp-contract=off",
            "-dynamiclib",
            str(source),
            "-o",
            str(target),
        ],
        check=True,
    )
    lib = ctypes.CDLL(str(target.resolve()))

    def arr(dtype):
        return np.ctypeslib.ndpointer(dtype, ndim=1, flags="C_CONTIGUOUS")

    i, d = ctypes.c_int, ctypes.c_double
    f = lib.optimize
    f.argtypes = [
        i,
        i,
        arr(np.int64),
        arr(np.int32),
        arr(np.float64),
        i,
        d,
        arr(np.float64),
        arr(np.float64),
        arr(np.float32),
    ]
    f.restype = i
    return f


def load(mark, domain, alpha, level):
    info, marking, assembly, _ = source_info(mark, level)
    N = info["cells"]
    digest = sha(domain / "result.json")
    wit = json.loads(checked(domain / "result.json", digest).read_text())
    require(
        wit["marking_sha256"] == marking
        and wit["union_seed_cells"] == N
        and wit["protected_sha256"] == PROTECTED
        and wit["source_assembly_sha256"] == assembly
        and wit["status"] == f"H{level + 1}_domain_probe_only"
        and wit["domain"]
        in (
            f"H{level}_full_screened_witnesses",
            f"complete_H{level}_relaxed_continuous_condition",
            f"complete_H{level}_all_rational_upper",
        ),
        "Wrong carrier data",
    )
    weights = np.zeros(N)
    for name, ratio in zip(CASES, (alpha, 1 - alpha)):
        row = info["vectors"][name]
        vector = np.load(
            checked(mark / f"{name}-indicator.npy", row["npy_sha256"]), mmap_mode="r"
        )
        require(
            vector.shape == (N,)
            and vector.dtype == np.float64
            and np.isfinite(vector).all()
            and vector.min() >= 0
            and math.fsum(vector) == row["total"] > 0,
            "Wrong indicator",
        )
        weights += ratio * (vector / row["total"])
    with np.load(checked(domain / "inventory.npz", wit["inventory_sha256"])) as inv:
        parents, starts = inv["parents"], inv["offsets"]
        require(
            np.array_equal(inv["seeds"], np.arange(N, dtype=np.int32)),
            "Finite subset of candidates",
        )
    require(
        starts.ndim == parents.ndim == 1
        and starts.dtype == np.int64
        and parents.dtype == np.int32
        and starts[0] == 0
        and starts[-1] == len(parents)
        and 3 <= np.diff(starts).min()
        and np.diff(starts).max() < 8192
        and len(starts) - 1 == wit["eligible_edges"]
        and parents.min() >= 0
        and parents.max() < N
        and len(parents) <= 6 * N,
        "Bad dimensions",
    )
    degrees = np.bincount(parents, minlength=N)
    require(degrees.max() <= 6, "Cell degree exceeds six")
    require(
        not degrees[
            np.load(checked(mark.parent / "protected.npy", wit["protected_sha256"]))
        ].any(),
        "Protected incidence",
    )
    weights[degrees == 0] = 0
    return (
        weights,
        parents,
        starts,
        dict(
            domain_sha256=digest,
            marking_sha256=marking,
            source_assembly_sha256=assembly,
            inventory_sha256=wit["inventory_sha256"],
            domain=wit["domain"],
            level=level,
        ),
    )


def suggest(fn, weights, parents, starts, iterations, threshold):
    # The native optimizer writes prices on strict improvement only.
    # At zero fee every cell of positive weight belongs to the active set.
    prices = weights.copy() if threshold == 0 else np.zeros_like(weights)
    choice = np.zeros(len(starts) - 1, dtype=np.float32)
    progress = np.zeros(iterations + 1)
    rc = fn(
        len(weights),
        len(starts) - 1,
        starts,
        parents,
        weights,
        iterations,
        threshold,
        prices,
        progress,
        choice,
    )
    require(
        rc == 0 and np.isfinite(prices).all() and prices.min() >= 0,
        "Bad candidate prices",
    )
    return prices, float(progress.max()), choice


def units(weights):
    # All values nonnegative. A binary64 fsum and division per case,
    # two products by exact dyadic weights and one addition. Inflate by
    # > 32 ulps, then round upward. Allow one unit even on underflow.
    return np.maximum(1, np.ceil(weights * (1 + 2.0**-46) * UNITS)).astype(np.int64)


def certify(weights, parents, starts, prices, fee=0, budget=0):
    require(
        prices.dtype == np.int64
        and prices.ndim == weights.ndim == 1
        and prices.shape == weights.shape
        and prices.min() >= 0,
        "Prices",
    )
    # Set-level totals are small. Verify before each integer accumulation.
    w = units(weights)
    deg = np.bincount(parents, minlength=len(w))
    w[deg == 0] = 0
    require(
        deg.max() <= 6
        and float(w.sum(dtype=float)) < 2 * UNITS
        and float(prices.sum(dtype=float)) < 3 * UNITS,
        "64-bit safety margin",
    )
    # Each parent contributes at most six times. The total charge and the
    # sum over every subset fit comfortably in signed 64-bit arithmetic.
    values = np.add.reduceat(w[parents], starts[:-1])
    claims = np.add.reduceat(prices[parents], starts[:-1])
    require(
        0 <= fee
        and fee * int(np.diff(starts).max()) < 2**61
        and 0 <= budget <= len(weights)
        and len(weights) < 100000000,
        "Price safety",
    )
    claims += fee * np.diff(starts)
    deficit = np.maximum(0, values - claims)
    require(np.all(claims + deficit >= values), "Uncovered star")
    rent, extra, naive = map(int, (prices.sum(), deficit.sum(), w.sum()))
    bound = min(rent + extra + budget * fee, naive)
    minimum = max(0, (UNITS // 2 - rent - extra + fee - 1) // fee) if fee > 0 else None
    return dict(
        units=UNITS,
        total_price_units=rent,
        all_shortfall_units=extra,
        budget=budget,
        fee=fee,
        necessary_parents_for_half=minimum,
        stars_with_shortfall=int(np.count_nonzero(deficit)),
        uncoupled_upper=naive / UNITS,
        upper_units=bound,
        upper=bound / UNITS,
        both_half_impossible=bound < UNITS // 2,
    )


def controls(fn):
    # Three disjoint private pairs sharing a common parent. Only one star
    # can be selected. A fourth independent star is always free to join it.
    rows = np.array([0, 1, 2, 0, 3, 4, 0, 5, 6, 7, 8, 9], dtype=np.int32)
    starts = np.arange(0, 13, 3, dtype=np.int64)
    weights = np.array([0.02, 0.18, 0.1, 0.13, 0.06, 0.05, 0.17, 0.12, 0.13, 0.04])
    target = 0.02 + 0.18 + 0.10 + 0.12 + 0.13 + 0.04
    x, reduction, _ = suggest(fn, weights, rows, starts, 150, 0.0)
    got = certify(weights, rows, starts, np.ceil(x * UNITS).astype(np.int64))
    require(target <= got["upper"] < target + 0.005, "Known primal/dual")
    zero = certify(weights, rows, starts, np.zeros(10, np.int64))
    require(
        zero["upper"] >= target and zero["stars_with_shortfall"] == 4,
        "Deficit correction",
    )
    fee = int(round(0.097 * UNITS))
    primal, reduction, _ = suggest(fn, weights, rows, starts, 150, fee / UNITS)
    budget = certify(
        weights, rows, starts, np.ceil(primal * UNITS).astype(np.int64), fee, 3
    )
    require(
        0.30 <= budget["upper"] < 0.305 and budget["necessary_parents_for_half"] == 6,
        "Known optimum under one-star budget",
    )
    return dict(
        analytic_best=target,
        certified=got["upper"],
        zero_prices_corrected=True,
        budget_upper=budget["upper"],
    )


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    for key in ("marking", "domain", "output"):
        ap.add_argument(key, type=Path)
    ap.add_argument("--iterations", type=int, default=160)
    ap.add_argument("--price", type=float, default=0.0)
    ap.add_argument(
        "--cutoff",
        type=float,
        default=0.0,
        help="Keep full credit for small cell weights when solving a zero-price problem",
    )
    ap.add_argument("--level", type=int, required=True)
    ap.add_argument("--controls", action="store_true")
    ap.add_argument("--budget", type=int)
    ap.add_argument("--gravity", type=float, default=1.0)
    ap.add_argument(
        "--verify", type=Path, help="Previously saved prices.npy to recertify"
    )
    args = ap.parse_args()
    require(
        0 <= args.gravity <= 1
        and 0 <= args.price <= 1e-5
        and 1 <= args.iterations <= 2000,
        "Arguments",
    )
    require(
        0 <= args.cutoff < 1 and not (args.cutoff and args.price),
        "Cutoff only valid at zero price",
    )
    start = time.monotonic()
    out = args.output
    out.mkdir(mode=0o700)
    alpha = round(args.gravity * 65536) / 65536
    test = None
    if not args.verify:
        fn = compile_native(out)
        test = controls(fn)
    if args.controls:
        print(test)
        return
    weights, parents, starts, pins = load(args.marking, args.domain, alpha, args.level)
    budget = args.budget if args.budget is not None else len(weights)
    fee = round(args.price * UNITS)
    print(
        "Full inventory",
        len(starts) - 1,
        "stars",
        len(parents),
        "incidences",
        float(weights.sum()),
        flush=True,
    )
    if args.verify:
        path = args.verify
        cost = np.load(path, allow_pickle=False)
        improvement = None
    else:
        active = (
            np.where(weights >= args.cutoff, weights, 0.0) if args.cutoff else weights
        )
        x, improvement, choice = suggest(
            fn, active, parents, starts, args.iterations, fee / UNITS
        )
        if args.cutoff:
            np.add(x, weights, out=x, where=weights < args.cutoff)
        del active
        cost = np.ceil(x * UNITS).astype(np.int64)
        with (out / "choice.npy").open("xb") as f:
            np.save(f, choice, allow_pickle=False)
        del x, choice
        path = out / "prices.npy"
        with path.open("xb") as f:
            np.save(f, cost, allow_pickle=False)
    result = dict(
        scope="Disjoint-star coverage upper bound for the pinned inventory only. No assumptions about the optimizer, excluded edges or other refinement operators.",
        **pins,
        probe_sha256=sha(SOURCES / "h12probe.py"),
        script_sha256=sha(Path(__file__)),
        prices_sha256=sha(path),
        gravity_weight=alpha,
        helper_sha256=sha(SOURCES / "pricebound.cpp") if test else None,
        heuristic_iterations=args.iterations if test else None,
        parent_price=fee / UNITS,
        cutoff=args.cutoff,
        heuristic_reduction=improvement,
        controls=test,
        stars=len(starts) - 1,
        choice_sha256=sha(out / "choice.npy") if test else None,
        certificate=certify(weights, parents, starts, cost, fee, budget),
        elapsed_seconds=time.monotonic() - start,
        peak_rss_macos_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
    )
    with (out / "result.json").open("x") as f:
        json.dump(result, f, indent=2, allow_nan=False)
        f.write("\n")
    print(json.dumps(result, indent=2), flush=True)


if __name__ == "__main__":
    main()
