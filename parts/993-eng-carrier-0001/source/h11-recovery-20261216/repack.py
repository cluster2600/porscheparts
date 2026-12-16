"""Replay the selected 993 carrier H11 edge packing on the private H10 data.

From this directory, with Python 3.12, NumPy 2.2.6, SciPy 1.17.1, orjson 3.13.0,
Apple clang++ 21 and Eigen 5.0.1 (macOS arm64), use a fresh private directory.

    python -B repack.py DATA_ROOT NEW_DIR --eigen /opt/homebrew/include/eigen3
    python -B verify_plan.py DATA_ROOT/geometry-h10-selection-004 NEW_DIR/plan.npz CHECK_DIR

DATA_ROOT contains the H10 geometry, h10-print17-joint-marking-001 and
geometry-h11-selection-004. Retain the repository layout for the intake receipt.
The plan is an uncompressed NumPy archive with eight plain numeric arrays.
Its SHA-256 must reproduce the recorded selection before independent verification.
This search uses a small mixed-integer program and runs no mechanical solver.
"""

import argparse
import ctypes
import json
import math
import subprocess
from fractions import Fraction
from itertools import combinations
from pathlib import Path

# Load the verifier's one-thread settings before NumPy.
from verify_plan import BOUND, CASES, LIMIT, checked, require, sha, source_data

# isort: split
import numpy as np
import orjson
import scipy.sparse as sp
from scipy.optimize import Bounds, LinearConstraint, milp

CHECKPOINT = "55a53b39858c599c873c44572be755cd3f289097868538a0a958e2057a6c984b"
PLAN = "28d7b1e2c1e9a33ee9371e284b4497e0978a93635a68622ecb55e0a706334ae2"
MAX_PARENTS = (LIMIT - 1 - BOUND) // 144
WEIGHT = 0.8


def compile_helper(directory, eigen):
    cpp = Path(__file__).with_suffix(".cpp")
    library = directory / "repack.dylib"
    subprocess.run(
        [
            "clang++",
            "-O3",
            "-std=c++20",
            f"-I{eigen}",
            "-ffp-contract=off",
            "-dynamiclib",
            str(cpp),
            "-o",
            str(library),
        ],
        check=True,
    )
    helper = ctypes.CDLL(str(library.resolve()))
    integer = np.ctypeslib.ndpointer(np.int32, flags="C_CONTIGUOUS")
    real = np.ctypeslib.ndpointer(np.float64, flags="C_CONTIGUOUS")
    size = ctypes.c_int
    helper.incidence.argtypes = [integer, size, integer, integer]
    helper.incidence.restype = None
    helper.stars.argtypes = [integer, integer, size, integer, integer, integer, integer, size]
    helper.fractions.argtypes = [
        integer,
        real,
        real,
        integer,
        integer,
        integer,
        size,
        integer,
        size,
        integer,
    ]
    return helper


def read_prefix(root, protected):
    path = root / "geometry-h11-selection-004/checkpoints/selection-000020.json"
    stars = orjson.loads(checked(path, CHECKPOINT).read_bytes())["state"]["selected"]
    parents = np.array([i for star in stars for i in star["source_cell_indices"]])
    require(
        len(np.unique(parents)) == len(parents) == 1479461
        and not np.intersect1d(protected, parents).size,
        "Invalid retained parents",
    )
    return {
        "parents": parents,
        "offsets": np.r_[0, np.cumsum([len(s["source_cell_indices"]) for s in stars])],
        "edges": np.array([s["edge"] for s in stars]),
        "numerators": np.array([s["fraction_numerator"] for s in stars]),
        "denominators": np.array([s["fraction_denominator"] for s in stars]),
        "points": np.array([s["midpoint"] for s in stars]),
        "serialized_points": np.array([s["serialized_midpoint"] for s in stars]),
        "children": np.array([c for s in stars for c in s["children"]]),
    }


def indicators(root, marking):
    vectors = []
    cases = marking["cases"]
    for name in CASES:
        file = root / "h10-print17-joint-marking-001" / (name + "-indicator.npy")
        pin = (
            marking["joint_indicator_file_sha256"]
            if name == "joint"
            else cases[name]["indicator_file_sha256"]
        )
        values = np.load(checked(file, pin), allow_pickle=False)
        require(np.isfinite(values).all() and (values >= 0).all(), "Invalid indicator")
        vectors.append(values)
    joint = sum(vectors[i] / cases[c]["normalization_work_Nmm"] for i, c in enumerate(CASES[:2]))
    require(np.array_equal(vectors[2], joint), "Inconsistent joint indicator")
    return np.column_stack([v / v.sum() for v in vectors])


def inventory(helper, cells, nodes, weights, old, protected):
    """Generate candidates from missed parents, but retrieve each star on all H10 cells."""
    blocked = np.zeros(len(cells), bool)
    blocked[old["parents"]] = blocked[protected] = True
    order = np.argsort(-weights[:, 2])
    seeds = cells[order[~blocked[order]][:1250000]]
    keys = np.unique(
        np.concatenate(
            [
                seeds[:, [i, j]].min(1).astype(np.int64) * nodes + seeds[:, [i, j]].max(1)
                for i, j in combinations(range(4), 2)
            ]
        )
    )
    edges = np.column_stack(divmod(keys, nodes)).astype(np.int32)
    require(len(edges) == 3556642, "Candidate inventory differs")
    counts = np.bincount(cells.ravel(), minlength=nodes)
    starts = np.cumsum(np.r_[0, counts], dtype=np.int32)
    indices = np.empty(cells.size, np.int32)
    helper.incidence(cells, len(cells), starts.copy(), indices)
    offsets = np.zeros(len(edges) + 1, np.int32)
    parents = np.empty(len(edges) * 20, np.int32)
    status = helper.stars(cells, edges, len(edges), starts, indices, offsets, parents, len(parents))
    require(status == 0 and np.diff(offsets).min() > 0, "Incomplete star incidence")
    return edges, offsets, parents[: offsets[-1]]


def screen(helper, cells, frames, edges, offsets, parents):
    # For each denominator try fractions closest to the midpoint first.
    choices = np.array(
        [
            (n, d)
            for d in (*range(2, 18), 32, 64, 128)
            for n in sorted(range(1, d), key=lambda i: abs(2 * i - d))
            if math.gcd(n, d) == 1
        ],
        np.int32,
    )
    selected = np.empty(len(edges), np.int32)
    status = helper.fractions(
        cells, *frames, edges, offsets, parents, len(edges), choices, len(choices), selected
    )
    require(status == 0, "Exact integer endpoint range exceeded")
    return selected, choices


def exchange(weights, old, protected, offsets, parents, valid):
    """Maximize the smaller case coverage, allowing whole prior stars to leave."""
    old_cells = old["parents"]
    old_cost = np.diff(old["offsets"])
    owners = np.full(len(weights), -1, np.int32)
    owners[old_cells] = np.repeat(np.arange(len(old_cost)), old_cost)
    old_value = np.add.reduceat(weights[old_cells], old["offsets"][:-1], axis=0)
    baseline = old_value.sum(0)
    mask = np.zeros(len(weights), bool)
    mask[protected] = True
    eligible = np.flatnonzero(valid & ~np.maximum.reduceat(mask[parents], offsets[:-1]))
    gain = weights.copy()
    gain[old_cells] = 0
    score = np.add.reduceat(gain[parents], offsets[:-1], axis=0)
    candidates = np.sort(eligible[score[eligible, 2].argsort()[::-1][:18000]])
    del gain, score
    lengths = np.diff(offsets)
    chosen = np.zeros(len(valid), bool)
    chosen[candidates] = True
    ids = np.repeat(np.arange(len(candidates)), lengths[candidates])
    affected, row = np.unique(parents[np.repeat(chosen, lengths)], return_inverse=True)
    prior = owners[affected]
    used = np.flatnonzero(prior >= 0)
    removable = np.unique(prior[used])
    # One row per affected cell. Its old owner must leave if a new star enters.
    add = sp.coo_matrix(
        (np.ones(len(row)), (row, ids)), shape=(len(affected), len(candidates))
    ).tocsr()
    drop = sp.coo_matrix(
        (-np.ones(len(used)), (used, np.searchsorted(removable, prior[used]))),
        shape=(len(affected), len(removable)),
    ).tocsr()
    capacity = 1 - (prior >= 0).astype(float)
    incidence = sp.hstack([add, drop]).tocsr()
    values = np.vstack([add.T @ weights[affected], -old_value[removable]])
    costs = np.r_[lengths[candidates], -old_cost[removable]]
    # Only the last variable is continuous. Its upper bounds are the scaled
    # gravity and combined coverage margins above one half.
    scale = 1e5
    matrix = sp.vstack(
        [
            sp.hstack([incidence, sp.csr_matrix((len(affected), 1))]),
            np.r_[costs, 0][None],
            np.column_stack([-values[:, :2].T * scale, [1.0, 1.0]]),
        ]
    ).tocsc()
    upper = np.r_[capacity, MAX_PARENTS - len(old_cells), (baseline[:2] - 0.5) * scale]
    zeros, ones = np.zeros(len(values)), np.ones(len(values))
    result = milp(
        np.r_[zeros, -1.0],
        integrality=np.r_[ones, 0],
        bounds=Bounds(np.r_[zeros, -1e6], np.r_[ones, 1e6]),
        constraints=LinearConstraint(matrix, -np.inf, upper),
        options={"time_limit": 65.0, "mip_rel_gap": 0.0001},
    )
    require(result.success, result.message)
    yes = result.x[:-1] > 0.5
    require(np.all(incidence @ yes <= capacity), "Exchange overlaps parents")
    return candidates[yes[: len(candidates)]], removable[yes[len(candidates) :]]


def extend(weights, old, protected, offsets, parents, valid, added, dropped):
    keep = np.ones(len(old["edges"]), bool)
    keep[dropped] = False
    retained = old["parents"][np.repeat(keep, np.diff(old["offsets"]))]
    chosen = np.zeros(len(valid), bool)
    chosen[added] = True
    lengths = np.diff(offsets)
    used = np.r_[retained, parents[np.repeat(chosen, lengths)]]
    require(len(np.unique(used)) == len(used), "Repeated parent after exchange")
    busy = np.zeros(len(weights), bool)
    busy[used] = busy[protected] = True
    free = np.flatnonzero(valid & ~np.maximum.reduceat(busy[parents], offsets[:-1]))
    score = np.add.reduceat(weights[parents], offsets[:-1], axis=0)
    rank = (score[free, 0] * WEIGHT + score[free, 1] * (1 - WEIGHT)) / lengths[free] ** 0.9
    total = weights[used].sum(0)
    count = len(used)
    extra = []
    for i in free[np.argsort(-rank)]:
        star = parents[offsets[i] : offsets[i + 1]]
        if count + len(star) > MAX_PARENTS or busy[star].any():
            continue
        busy[star] = True
        total += score[i]
        extra.append(i)
        count += len(star)
        if total.min() > 0.50001:
            break
    require(total.min() > 0.5, "Selection target not reached")
    return keep, np.r_[added, extra]


def split_points(frame, edges, numerators, denominators):
    endpoints = frame[edges]
    points = endpoints.mean(axis=1)
    for i in np.flatnonzero(denominators != 2):
        f = Fraction(int(numerators[i]), int(denominators[i]))
        points[i] = [float(Fraction(b) * f + Fraction(a) * (1 - f)) for a, b in zip(*endpoints[i])]
    return points


def order_children(children, frames):
    """Find one positive ordering whose anchor works in both coordinate frames."""
    for start in range(0, len(children), 65536):
        part = children[start : start + 65536]
        assigned = np.zeros(len(part), bool)
        for perm in ([0, 1, 2, 3], [1, 0, 3, 2], [2, 3, 0, 1], [3, 2, 1, 0]):
            ids = np.flatnonzero(~assigned)
            if not len(ids):
                break
            candidate = part[ids][:, perm]
            ok = np.ones(len(ids), bool)
            for frame in frames:
                vertices = frame[candidate]
                ok &= np.linalg.cond(vertices[:, 1:] - vertices[:, :1]) < 1e6
            assigned[ids[ok]] = True
            part[ids[ok]] = candidate[ok]
        require(assigned.all(), "No common acceptable child ordering")


def materialize(old, cells, frames, edges, offsets, parents, fractions, keep, add):
    retained = np.repeat(keep, np.diff(old["offsets"]))
    lengths = np.diff(offsets)[add]
    star = np.repeat(np.arange(len(add)), lengths)
    position = np.arange(lengths.sum()) - np.repeat(np.cumsum(lengths) - lengths, lengths)
    fresh = parents[offsets[add][star] + position]
    all_parents = np.r_[old["parents"][retained], fresh]
    require(
        len(np.unique(all_parents)) == len(all_parents) <= MAX_PARENTS,
        "Invalid final parent roster",
    )
    n, d = fractions.astype(np.int64).T
    points = [
        np.r_[old[k][keep], split_points(frame, edges[add], n, d)]
        for frame, k in zip(frames, ("points", "serialized_points"))
    ]
    nodes = len(frames[0])
    prior = old["children"][np.repeat(retained, 2)]
    changed = prior >= nodes
    prior[changed] = nodes + np.cumsum(keep)[prior[changed] - nodes] - 1
    original = cells[fresh].astype(np.int64)
    a, b = edges[add][star].T
    new_id = nodes + keep.sum() + star
    children = np.stack(
        [np.where(original == end[:, None], new_id[:, None], original) for end in (b, a)], axis=1
    ).reshape(-1, 4)
    order_children(children, [np.vstack([v, p]) for v, p in zip(frames, points)])
    return {
        "edges": np.r_[old["edges"][keep], edges[add]],
        "offsets": np.r_[0, np.cumsum(np.r_[np.diff(old["offsets"])[keep], lengths])],
        "parents": all_parents,
        "numerators": np.r_[old["numerators"][keep], n],
        "denominators": np.r_[old["denominators"][keep], d],
        "points": points[0],
        "serialized_points": points[1],
        "children": np.vstack([prior, children]),
    }


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("data_root", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--eigen", type=Path, default=Path("/opt/homebrew/include/eigen3"))
    args = parser.parse_args()
    args.output.mkdir(mode=0o700)
    helper = compile_helper(args.output, args.eigen)
    refs, frames, cells, protected = source_data(args.data_root / "geometry-h10-selection-004")
    cells = cells.astype(np.int32)
    old = read_prefix(args.data_root, protected)
    weights = indicators(args.data_root, refs["marking"])
    edges, offsets, parents = inventory(helper, cells, len(frames[0]), weights, old, protected)
    print("Candidate edges", len(edges), flush=True)
    selection, choices = screen(helper, cells, frames, edges, offsets, parents)
    valid = selection >= 0
    print("Candidates passing local screen", int(valid.sum()), flush=True)
    added, dropped = exchange(weights, old, protected, offsets, parents, valid)
    print("Exchange additions and removals", len(added), len(dropped), flush=True)
    keep, add = extend(weights, old, protected, offsets, parents, valid, added, dropped)
    plan = materialize(
        old, cells, frames, edges, offsets, parents, choices[selection[add]], keep, add
    )
    output = args.output / "plan.npz"
    with output.open("xb") as stream:
        np.savez(stream, **plan)
    digest = sha(output)
    print(
        json.dumps(
            {"plan_sha256": digest, "stars": len(plan["edges"]), "parents": len(plan["parents"])}
        )
    )
    require(digest == PLAN, "Replay differs from the recorded H11 plan")


if __name__ == "__main__":
    main()
