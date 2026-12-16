"""Probe H12 edge-star feasibility from verified H11 indicator files.

    python -B h12probe.py MARKING_DIR NEW_DIRECTORY --geometry GEOMETRY

The default scan tests all edges of the union of the highest 300,000 cells
per case. The mesh-wide upper bounds credit every untested cell as available.
This script never assembles a mesh, invokes a numerical solver or changes the
historical budget. Saved choices still require independent plan verification.
"""

import argparse
import json
import math
from pathlib import Path
import time
import resource

import provenance
from repack import compile_helper, screen
from verify_plan import CASES, PAIRS, checked, require, sha, check_cycles
import numpy as np


SOURCES = Path(__file__).resolve().parent
NODES, CELLS = 5469004, 22308062
BOUND = 2030141592
MAX_PARENT = (2**31 - 1 - BOUND) // 144
LOWER = 36004354
ASSEMBLY = provenance.PINS["assembly"]
FIXED = "85712b38360d233aae30493f70ce55d7485a5dcc07e8d72815edf760fcd5de88"
PROTECTED = "d3124abd523110e4f8246df47291a45d3be5e56ca9125dbd04536490f29b98c3"


def check_level(level, lower, contract):
    """Pin existing levels. Later levels are bound by comparison and assembly receipts."""
    require(level >= 11 and type(lower) is int and lower > 0, "Wrong source level or graph")
    n, m = contract["vertex_count"], contract["element_count"]
    require(0 < 3 * n < 2**31 and 0 < 6 * m < 2**31, "Native incidence index overflow")
    if level in (11, 12):
        expected = provenance.reference("assembly" if level == 11 else "h12-assembly")
        require(
            contract == expected["contract"] and lower == (LOWER if level == 11 else 43379576),
            "Different known mesh or graph",
        )


def source_info(marking, level):
    if level in (11, 12):
        data, pin, assembly = provenance.ranking(marking, level)
    else:
        path = marking / "result.json"
        pin = sha(path)
        data = json.loads(checked(path, pin).read_text())
        assembly = data["source_assembly_sha256"]
    require(data["status"] == f"complete_H{level}_interior_ranking", "Unverified marking level")
    lower = LOWER if level == 11 else data["lower_blocks"]
    check_level(level, lower, data["mesh"])
    require(
        data["cells"] == data["mesh"]["element_count"]
        and data["vertices"] == data["mesh"]["vertex_count"],
        "Marking counts",
    )
    return data, pin, assembly, lower


def inputs(geo, marking, level=11):
    data, marking_pin, assembly, _ = source_info(marking, level)
    nodes, count = data["vertices"], data["cells"]
    report = json.loads(checked(geo / "assembly.json", assembly).read_text())
    require(
        report["status"] == "both_frames_and_complete_deck_verified"
        and report["contract"] == data["mesh"],
        "Unverified source geometry or different mesh",
    )
    frames = []
    for name, file in [("original", "volume.npz"), ("serialized", "serialized-volume.npz")]:
        pin = report["frames"][name]["archive_sha256"]
        with np.load(checked(geo / file, pin), allow_pickle=False) as archive:
            frames.append(np.ascontiguousarray(archive["vertices"]))
            require(
                frames[-1].shape == (nodes, 3)
                and frames[-1].dtype == np.float64
                and np.isfinite(frames[-1]).all(),
                "vertex count mismatch",
            )
            t = archive["tetrahedra"]
            require(
                t.dtype == np.int64 and t.shape == (count, 4) and t.min() >= 0 and t.max() < nodes,
                "Connectivity or index range",
            )
            if name == "original":
                cells = np.ascontiguousarray(t, dtype=np.int32)
            else:
                require(np.array_equal(t, cells), "frame connectivity differs")
            del t
    protected = np.load(checked(geo.parent / "protected.npy", PROTECTED), allow_pickle=False)
    fixed = np.fromfile(checked(geo / "fixed.bin", FIXED), dtype="<i4")
    require(
        len(np.unique(protected)) == 135 and len(np.unique(fixed)) == 14064, "Protected roster"
    )
    free = np.ones(nodes, bool)
    free[fixed] = False
    require(int(free.sum()) * 3 == report["free_dofs"], "Free node count mismatch")
    vectors = []
    for case in CASES:
        row = data["vectors"][case]
        src = checked(marking / f"{case}-indicator.npy", row["npy_sha256"])
        a = np.load(src, allow_pickle=False)
        require(
            a.shape == (count,)
            and a.dtype == np.float64
            and np.isfinite(a).all()
            and a.min() >= 0
            and math.fsum(a) == row["total"] > 0,
            "Invalid " + case + " indicator",
        )
        vectors.append(a)
    work = data["external_work_Nmm"]
    require(
        np.array_equal(vectors[2], vectors[0] / work["gravity"] + vectors[1] / work["combined"]),
        "Joint formula mismatch",
    )
    weights = np.column_stack(
        [v / data["vectors"][name]["total"] for v, name in zip(vectors, CASES)]
    )
    checked(marking / "result.json", marking_pin)
    return frames, cells, free, protected, weights, marking_pin


def baseline(cells, free):
    """Count unique free-free edges plus the diagonal in the actual H11 graph."""
    n = len(free)
    keys = np.empty(len(cells) * 6, np.int64)
    end = 0
    for i, j in PAIRS:
        a, b = cells[:, i], cells[:, j]
        ok = free[a] & free[b]
        length = int(ok.sum())
        keys[end : end + length] = np.minimum(a, b)[ok].astype(np.int64) * n + np.maximum(a, b)[ok]
        end += length
    keys = keys[:end]
    keys.sort()
    return int(free.sum()) + int(np.count_nonzero(keys[1:] != keys[:-1])) + int(end > 0)


def inventory(helper, cells, frames, seeds, protected):
    t = cells[seeds]
    n = len(frames[0])
    keys = np.unique(
        np.concatenate(
            [
                np.minimum(t[:, i], t[:, j]).astype(np.int64) * n + np.maximum(t[:, i], t[:, j])
                for i, j in PAIRS
            ]
        )
    )
    edges = np.column_stack(divmod(keys, n)).astype(np.int32)
    counts = np.bincount(cells.ravel(), minlength=n)
    start = np.cumsum(np.r_[0, counts], dtype=np.int32)
    idx = np.empty(cells.size, np.int32)
    helper.incidence(cells, len(cells), start.copy(), idx)
    offsets = np.zeros(len(edges) + 1, np.int32)
    parents = np.empty(len(edges) * 20, np.int32)
    status = helper.stars(cells, edges, len(edges), start, idx, offsets, parents, len(parents))
    require(status == 0 and np.diff(offsets).min() > 0, "Incomplete incidence retrieval")
    parents = parents[: offsets[-1]]
    del idx, counts, start, keys, t
    selected, fractions = screen(helper, cells, frames, edges, offsets, parents)
    mask = np.zeros(len(cells), bool)
    mask[protected] = True
    keep = (selected >= 0) & ~np.maximum.reduceat(mask[parents], offsets[:-1])
    lengths = np.diff(offsets)
    print("Screened stars", len(edges), "locally eligible", int(keep.sum()), flush=True)
    return (
        len(edges),
        edges[keep],
        np.r_[0, np.cumsum(lengths[keep])],
        parents[np.repeat(keep, lengths)],
        fractions[selected[keep]],
    )


def bound(weights, available, budget):
    # Charge each cell separately, ignoring competing stars, and maximize
    # linear combinations that are >= 0.5 whenever both cases reach 0.5.
    result = {}
    for k in (*CASES, 0.25, 0.5, 0.75):
        if isinstance(k, str):
            a = weights[:, CASES.index(k)][available]
        else:
            a = k * weights[available, 0] + (1 - k) * weights[available, 1]
        if len(a) > budget:
            a.partition(-budget)
        result[str(k)] = math.fsum(a[-budget:])
    return result


def best_pack(weights, offsets, parents, budget):
    """Try fixed load mixtures under an explicit number of split parents."""
    lengths = np.diff(offsets)
    score = np.add.reduceat(weights[parents], offsets[:-1], axis=0)
    cost = lengths**0.9
    best = -1
    for w in (0.5, 0.8, 0.2, 1.0, 0.0):
        rank = (w * score[:, 0] + (1 - w) * score[:, 1]) / cost
        busy = np.zeros(len(weights), bool)
        total = np.zeros(3)
        count = 0
        chosen = []
        for i in np.argsort(-rank):
            star = parents[offsets[i] : offsets[i + 1]]
            if count + len(star) > budget or busy[star].any():
                continue
            busy[star] = True
            total += score[i]
            chosen.append(i)
            count += len(star)
            if total.min() > 0.500001 or count + 3 > budget:
                break
        if total.min() > best:
            best = total.min()
            selection = np.sort(np.asarray(chosen, np.int64))
            weight = w
        if best >= 0.5:
            break
    return selection, weight


def pattern(cells, free, edges, parents, offsets, base):
    """On splitting a closed star, remove the original endpoint edge.

    Add one free diagonal and links from the new node to every free member of
    the star. The two endpoint connections minus the deleted edge give one
    block if either endpoint is free. Disjoint parent sets prevent any direct
    connection between new nodes.
    """
    stars = np.repeat(np.arange(len(edges)), np.diff(offsets))
    links = np.empty((len(parents), 2), np.int64)
    for i in range(0, len(parents), 65536):
        sl = slice(i, i + 65536)
        t = cells[parents[sl]]
        a, b = edges[stars[sl]].T
        outside = (t != a[:, None]) & (t != b[:, None])
        require((outside.sum(1) == 2).all(), "Incomplete edge membership")
        links[sl] = t[outside].reshape(-1, 2)
    check_cycles(links, offsets, stars, len(free))
    lower = base + len(edges) + int(free[edges].any(1).sum()) + int(free[links].sum()) // 2
    nodes = int(free.sum()) + len(edges)
    return dict(
        free_nodes=nodes,
        lower_blocks=lower,
        lower_block_bytes=72 * lower,
        symmetric_full_scalar_pattern=9 * (2 * lower - nodes),
        symmetric_full_scalar_pattern_fits_int32=9 * (2 * lower - nodes) < 2**31,
    )


def candidate(
    path, budget, weights, cells, free, protected, edges, offsets, parents, fractions, base
):
    chosen, w = best_pack(weights, offsets, parents, budget)
    mask = np.zeros(len(edges), bool)
    mask[chosen] = True
    cost = np.diff(offsets)
    ids = parents[np.repeat(mask, cost)]
    require(
        len(np.unique(ids)) == len(ids) <= budget and not np.intersect1d(protected, ids).size,
        "Overlapping, over-budget or protected selection",
    )
    starts = np.r_[0, np.cumsum(cost[chosen])]
    counts = pattern(cells, free, edges[chosen], ids, starts, base)
    coverage = {case: math.fsum(weights[ids, k]) for k, case in enumerate(CASES)}
    with path.open("xb") as f:
        np.savez(
            f,
            edges=edges[chosen].astype(np.int64),
            offsets=starts,
            parents=ids.astype(np.int64),
            numerators=fractions[chosen, 0].astype(np.int64),
            denominators=fractions[chosen, 1].astype(np.int64),
        )
    return dict(
        candidate_sha256=sha(path),
        stars=len(chosen),
        split_parents=len(ids),
        gravity_weight=w,
        coverage=coverage,
        half_reached=min(coverage.values()) >= 0.5,
        old_pattern_bound=BOUND + len(ids) * 144,
        old_pattern_fits_int32=len(ids) <= MAX_PARENT,
        graph_if_assembled=counts,
        independent_plan_verification_pending=True,
    )


def run(args):
    start = time.monotonic()
    out = args.output
    out.mkdir(mode=0o700)
    helper = compile_helper(out, args.eigen)
    frames, cells, free, protected, weights, pin = inputs(args.geometry, args.marking)
    print("Verified H11 input hashes, both frames and complete marking", flush=True)
    base = baseline(cells, free)
    require(base == LOWER, "H11 graph disagrees with native symbolic input")
    print("Lower blocks", base, flush=True)
    seeds = np.union1d(
        *(np.argpartition(-weights[:, j], args.seeds - 1)[: args.seeds] for j in (0, 1))
    )
    total, edges, offsets, parents, fractions = inventory(helper, cells, frames, seeds, protected)
    require(len(edges) > 0, "No eligible star")
    del frames
    inventory_sha = None
    if args.save_inventory:
        saved = out / "inventory.npz"
        with saved.open("xb") as stream:
            np.savez(
                stream,
                seeds=seeds,
                edges=edges,
                offsets=offsets,
                parents=parents,
                fractions=fractions,
            )
        inventory_sha = sha(saved)
        print("Saved inventory", inventory_sha, flush=True)
    covered = np.zeros(CELLS, bool)
    covered[parents] = True
    global_possible = np.ones(CELLS, bool)
    global_possible[seeds] = False
    global_possible |= covered
    global_possible[protected] = False
    local = bound(weights, covered, MAX_PARENT)
    full = bound(weights, global_possible, MAX_PARENT)
    # Any disjoint split has S <= P/3. Its new lower-block count is at most
    # P+2S, so the increase in the full symmetric scalar count is <=27P.
    graph_limit = 9 * (2 * base - int(free.sum())) + 27 * (CELLS - len(protected))
    report = dict(
        status="H12_domain_probe_only",
        script_sha256=sha(Path(__file__)),
        helper_sha256=sha(SOURCES / "repack.cpp"),
        repack_sha256=sha(SOURCES / "repack.py"),
        # The legacy subset bound identifies the published baseline separately.
        source_assembly_sha256=ASSEMBLY,
        replay_assembly_sha256=sha(args.geometry / "assembly.json"),
        marking_sha256=pin,
        protected_sha256=PROTECTED,
        protected_cells=len(protected),
        seeds_per_case=args.seeds,
        union_seed_cells=len(seeds),
        tested_edges=total,
        eligible_edges=len(edges),
        inventory_sha256=inventory_sha,
        historical_budget=MAX_PARENT,
        local_historical_upper=local,
        global_historical_upper=full,
        local_impossible_under_historical_bound=min(local.values()) < 0.5 - 1e-12,
        global_impossible_under_historical_bound=min(full.values()) < 0.5 - 1e-12,
        local_no_budget_upper={
            name: math.fsum(weights[covered, k]) for k, name in enumerate(CASES)
        },
        full_no_budget_upper={
            name: math.fsum(weights[global_possible, k]) for k, name in enumerate(CASES)
        },
        upper_scope="Only the implemented 207 fractions and native local screen. Mixture keys give the gravity weight. Each parent is credited individually. Global bounds additionally credit all untested unprotected cells.",
        H11_lower_blocks=base,
        any_disjoint_full_scalar_upper=graph_limit,
        graph_upper_fits_int32=graph_limit < 2**31,
        capacity_scope="Structural adjacency before factorization only. No allocation, fill-in or factorization guarantee.",
        geometry_admitted=False,
        mechanical_solve=False,
        convergence_claimed=False,
        mass_limit=None,
    )
    print("Historical upper", local, full, flush=True)
    common = (weights, cells, free, protected, edges, offsets, parents, fractions, base)
    report["historical"] = candidate(out / "historical.npz", MAX_PARENT, *common)
    if not report["historical"]["half_reached"]:
        report["graph_alternative"] = candidate(out / "graph.npz", CELLS - len(protected), *common)
    require(sha(args.marking / "result.json") == pin, "H11 marking changed")
    report.update(
        elapsed_seconds=time.monotonic() - start,
        peak_rss_macos_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
    )
    with (out / "result.json").open("x") as f:
        json.dump(report, f, indent=2, allow_nan=False)
        f.write("\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("marking", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--geometry", type=Path, required=True)
    parser.add_argument("--seeds", type=int, default=300000)
    parser.add_argument("--save-inventory", action="store_true")
    parser.add_argument("--eigen", type=Path, default=Path("/opt/homebrew/include/eigen3"))
    args = parser.parse_args()
    require(0 < args.seeds <= CELLS, "Seed count out of range")
    run(args)
