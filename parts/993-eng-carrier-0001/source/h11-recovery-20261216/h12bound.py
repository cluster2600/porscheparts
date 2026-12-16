"""Optimistic H12 coverage with a disjoint-star penalty and no parent budget.

    python -B h12bound.py MARKING_DIR DOMAIN_DIR NEW_DIRECTORY [--focus 40000]

Every edge touching a screened seed has already been tested. Pick a subset
of those seeds with high weight and retain *all* surviving incident stars.
For any disjoint packing, this gives the exact list of ways to cover those
cells. Give every other possibly coverable cell full credit. The linear
program suggests nonnegative prices on shared parents and a load mixture.
The bound itself uses integer arithmetic, with a separate allowance for any
unpriced value on each star, independent of the optimizer's tolerance.
"""

import argparse
import json
import math
from pathlib import Path
import resource
import time

from h12probe import ASSEMBLY, CASES, CELLS, PROTECTED, checked, require, sha

import numpy as np
from scipy.optimize import linprog
from scipy import sparse


UNITS = 1 << 49
SCALE = 1e6


def load(marking, domain):
    report = json.loads((domain / "result.json").read_text())
    require(
        report["source_assembly_sha256"] == ASSEMBLY
        and report["protected_sha256"] == PROTECTED
        and report["status"] == "H12_domain_probe_only",
        "Unexpected probe",
    )
    protected = np.load(checked(marking.parent / "protected.npy", PROTECTED), allow_pickle=False)
    evidence = json.loads(checked(marking / "result.json", report["marking_sha256"]).read_text())
    require(
        evidence["status"] == "complete_H11_interior_ranking" and evidence["cells"] == CELLS,
        "Incomplete H11 ranking",
    )
    vectors = []
    for case in CASES[:2]:
        row = evidence["vectors"][case]
        raw = np.load(
            checked(marking / f"{case}-indicator.npy", row["npy_sha256"]), allow_pickle=False
        )
        require(
            raw.shape == (CELLS,)
            and raw.dtype == np.float64
            and np.isfinite(raw).all()
            and raw.min() >= 0
            and math.fsum(raw) == row["total"] > 0,
            "Bad source vector",
        )
        vectors.append(raw / row["total"])
    with np.load(
        checked(domain / "inventory.npz", report["inventory_sha256"]), allow_pickle=False
    ) as inv:
        seeds, parents, offsets = (inv[key] for key in ("seeds", "parents", "offsets"))
    require(
        len(seeds) == report["union_seed_cells"]
        and offsets[0] == 0
        and offsets[-1] == len(parents)
        and len(offsets) == report["eligible_edges"] + 1
        and np.diff(offsets).min() >= 3
        and parents.min() >= 0
        and parents.max() < CELLS,
        "Inventory mismatch",
    )
    return report, protected, vectors, seeds, parents, offsets


def reduce_problem(focus, vectors, seeds, protected, parents, offsets):
    n = len(vectors[0])
    reachable = np.zeros(n, bool)
    reachable[parents] = True
    require(not reachable[protected].any(), "Eligible star touches protected cell")
    pool = seeds[reachable[seeds]]
    require(len(pool) > 0, "Empty eligible seed pool")
    priorities = np.maximum(vectors[0][pool], vectors[1][pool])
    chosen = pool[np.argsort(-priorities)[:focus]]
    # All nonseeds remain available even if their own edges were not tried.
    credit = np.ones(n, bool)
    credit[seeds] = reachable[seeds]
    credit[protected] = False
    credit[chosen] = False
    active = np.zeros(n, bool)
    active[chosen] = True
    lengths = np.diff(offsets)
    keep = np.maximum.reduceat(active[parents], offsets[:-1])
    ids = parents[np.repeat(keep, lengths)]
    starts = np.r_[0, np.cumsum(lengths[keep])]
    affected, inverse, counts = np.unique(ids, return_inverse=True, return_counts=True)
    shared = counts > 1
    repeated = shared[inverse]
    rows = np.cumsum(shared)[inverse[repeated]] - 1
    columns = np.repeat(np.arange(len(starts) - 1), lengths[keep])[repeated]
    A = sparse.coo_matrix(
        (np.ones(len(rows)), (rows, columns)), shape=(int(shared.sum()), len(starts) - 1)
    ).tocsr()
    require(A.nnz == len(rows), "Duplicate parent within a star")
    return active, credit, ids, starts, affected[shared], A


def suggest(vectors, active, credit, ids, starts, A):
    outside = np.array([math.fsum(v[credit]) for v in vectors])
    score = np.vstack([np.add.reduceat(v[ids] * active[ids], starts[:-1]) for v in vectors])
    matrix = sparse.vstack(
        [
            sparse.hstack([A, sparse.csr_matrix((A.shape[0], 1))]),
            np.column_stack([-score * SCALE, np.ones(2)]),
        ]
    ).tocsc()
    # z <= (outside + selected indicator) for both loads, x in [0,1].
    result = linprog(
        np.r_[np.zeros(A.shape[1]), -1.0],
        A_ub=matrix,
        b_ub=np.r_[np.ones(A.shape[0]), outside * SCALE],
        bounds=[(0, 1)] * A.shape[1] + [(0, None)],
        method="highs-ds",
        options={"time_limit": 180},
    )
    require(result.success, result.message)
    dual = -result.ineqlin.marginals
    gravity = float(np.clip(dual[-2], 0, 1))
    prices = np.clip(dual[:-2] / SCALE, 0, 1)
    return gravity, prices, float(-result.fun / SCALE)


def certify(vectors, active, credit, ids, starts, shared, gravity, prices):
    # A dyadic convex combination must reach one half if both loads do.
    # Round each cell up by >16 binary64 ulps before conversion to integer
    # units. This covers the fsum denominator, division and product errors.
    require(
        np.isfinite(prices).all() and (prices >= 0).all() and 0 <= gravity <= 1, "Invalid prices"
    )
    weight = round(gravity * 65536) / 65536
    mixed = weight * vectors[0] + (1 - weight) * vectors[1]
    upper = np.ceil(mixed * (1 + 2.0**-46) * UNITS).astype(np.int64)
    require(upper.sum() < 2 * UNITS and upper.min() >= 0, "Bad normalized weight sum")
    extra = int(upper[credit].sum())
    upper[~active] = 0
    value = np.add.reduceat(upper[ids], starts[:-1])
    # Every shared-parent price may be charged at most once in a disjoint
    # packing. Every remaining deficit is charged once per candidate star.
    cost = np.zeros(len(upper), np.int64)
    cost[shared] = np.ceil(prices * UNITS).astype(np.int64)
    require(np.diff(starts).max() < 8192, "Integer sum range exceeded")
    charge = np.add.reduceat(cost[ids], starts[:-1])
    deficit = np.maximum(value - charge, 0)
    require((charge + deficit >= value).all(), "Integer coverage certificate failed")
    # Python sums remove any risk of overflowing int64 across many stars.
    rent = sum(map(int, cost[shared]))
    residual = sum(map(int, deficit))
    total = extra + rent + residual
    unpenalized = extra + int(upper.sum())
    return dict(
        gravity_weight=weight,
        units=UNITS,
        optimistic_other_cell_units=extra,
        total_parent_price_units=rent,
        total_star_deficit_units=residual,
        no_conflict_upper=unpenalized / UNITS,
        upper_units=min(total, unpenalized),
        upper=min(total, unpenalized) / UNITS,
        both_half_impossible=min(total, unpenalized) < UNITS // 2,
    ), cost[shared]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("marking", type=Path)
    parser.add_argument("domain", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--focus", type=int, default=40000)
    args = parser.parse_args()
    require(args.focus > 0, "Positive focus count required")
    args.output.mkdir(mode=0o700)
    start = time.monotonic()
    report, protected, vectors, seeds, parents, offsets = load(args.marking, args.domain)
    active, credit, ids, starts, shared, A = reduce_problem(
        args.focus, vectors, seeds, protected, parents, offsets
    )
    print("Focused cells, shared parents, stars", int(active.sum()), *A.shape, flush=True)
    weight, prices, primal = suggest(vectors, active, credit, ids, starts, A)
    cert, costs = certify(vectors, active, credit, ids, starts, shared, weight, prices)
    private = args.output / "certificate.npz"
    with private.open("xb") as f:
        np.savez(f, focused=np.flatnonzero(active), shared_parents=shared, price_units=costs)
    result = dict(
        scope="Optimistic mesh-wide upper bound for the screened 207-fraction operator. No parent budget. All untested cells receive full credit except protected cells. No assembly or mechanical result.",
        certificate=cert,
        certificate_sha256=sha(private),
        script_sha256=sha(Path(__file__)),
        probe_sha256=sha(args.domain / "result.json"),
        inventory_sha256=report["inventory_sha256"],
        marking_sha256=report["marking_sha256"],
        focus_cells=int(active.sum()),
        shared_parents=A.shape[0],
        incident_stars=A.shape[1],
        LP_diagnostic=primal,
        elapsed_seconds=time.monotonic() - start,
        peak_rss_macos_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
    )
    with (args.output / "result.json").open("x") as f:
        json.dump(result, f, indent=2, allow_nan=False)
        f.write("\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
