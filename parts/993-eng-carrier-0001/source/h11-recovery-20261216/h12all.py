"""Complete source edge inventory for a numerical upper bound on rational splits.

    python -B work/h11/h12all.py MARKING_DIR NEW_DIR --level 12 --geometry geo12

Four native workers share a read-only incidence table. Sorted edge batches
produce a deterministic inventory with 0/0 meaning optimistic credit for a
large or unrestricted grid. No saved row constitutes an accepted subdivision.
"""

import argparse
from concurrent.futures import ThreadPoolExecutor
from itertools import islice
import json
import math
from pathlib import Path
import resource
import time

from h12rational import build
from h12probe import SOURCES, CASES, source_info, PROTECTED, PAIRS, inputs, require, sha
import numpy as np


def all_edges(cells, nodes):
    require(0 < nodes < 2**31 and 0 < 6 * len(cells) < 2**31, "Edge or incidence index overflow")
    # Assign int32 node IDs into the int64 destination before multiplying.
    keys = np.empty(6 * len(cells), np.int64)
    for index, (i, j) in enumerate(PAIRS):
        target = keys[index * len(cells) : (index + 1) * len(cells)]
        target[:] = np.minimum(cells[:, i], cells[:, j])
        target *= nodes
        target += np.maximum(cells[:, i], cells[:, j])
    keys.sort()
    unique = np.empty(len(keys), bool)
    unique[0] = True
    unique[1:] = keys[:-1] != keys[1:]
    return keys[unique]


def scan(native, cells, frames, free, protected, gcap, chunk=65536):
    nodes = len(free)
    keys = all_edges(cells, nodes)
    print("Complete geometric edge count", len(keys), flush=True)
    start = np.cumsum(np.r_[0, np.bincount(cells.ravel(), minlength=nodes)], dtype=np.int32)
    idx = np.empty(cells.size, np.int32)
    native.incidence(cells, len(cells), start.copy(), idx)
    mask = np.zeros(len(cells), bool)
    mask[protected] = True

    def batch(begin):
        edges = np.column_stack(divmod(keys[begin : begin + chunk], nodes)).astype(np.int32)
        supports = np.count_nonzero(free[edges[:, 0]] & free[edges[:, 1]])
        offsets = np.zeros(len(edges) + 1, np.int32)
        parents = np.empty(len(edges) * 64, np.int32)
        status = native.stars(cells, edges, len(edges), start, idx, offsets, parents, len(parents))
        require(status == 0 and np.diff(offsets).min() > 0, "Incomplete edge incidence")
        parents = parents[: offsets[-1]]
        forbidden = np.maximum.reduceat(mask[parents], offsets[:-1])
        output = np.empty((len(edges), 2), np.int32)
        native.rational(cells, *frames, edges, offsets, parents, len(edges), gcap, output)
        keep = (~forbidden) & (output[:, 0] >= 0)
        counts = np.bincount(np.where(forbidden, 4, np.minimum(output[:, 0] + 2, 3)), minlength=5)
        lengths = np.diff(offsets)
        return (
            supports,
            len(parents),
            counts,
            edges[keep],
            lengths[keep],
            parents[np.repeat(keep, lengths)],
            output[keep],
        )

    # A disjoint edge key count and six tetrahedron incidences per cell
    # bound all retained arrays even if the numerical screen rejects none.
    edges = np.empty((len(keys), 2), np.int32)
    fractions = np.empty_like(edges)
    lengths = np.empty(len(keys), np.int32)
    parents = np.empty(6 * len(cells), np.int32)
    total = np.zeros(5, np.int64)
    n = p = visited = free_edges = 0
    tasks = iter(range(0, len(keys), chunk))
    with ThreadPoolExecutor(max_workers=4) as pool:
        while group := list(islice(tasks, 16)):
            for supports, incidence, counts, e, l, ids, f in pool.map(batch, group):
                free_edges += supports
                visited += incidence
                total += counts
                edges[n : n + len(e)] = e
                fractions[n : n + len(e)] = f
                lengths[n : n + len(e)] = l
                parents[p : p + len(ids)] = ids
                p += len(ids)
                n += len(e)
            print(
                "Screened",
                int(total.sum()),
                "retained",
                n,
                "unrestricted",
                int(total[2]),
                flush=True,
            )
    require(
        visited == len(cells) * 6 and total.sum() == len(keys) and n == total[2] + total[3],
        "Complete incidence bookkeeping mismatch",
    )
    inventory = dict(
        edges=edges[:n],
        fractions=fractions[:n],
        parents=parents[:p],
        offsets=np.r_[0, np.cumsum(lengths[:n])],
        seeds=np.arange(len(cells), dtype=np.int32),
    )
    stats = dict(
        tested_edges=len(keys),
        eligible_edges=n,
        lower_blocks=free_edges + int(free.sum()),
        tetrahedron_edge_incidences=visited,
        open_link_or_too_few=int(total[0]),
        no_grid_or_shape_match=int(total[1]),
        unresolved_retained=int(total[2]),
        candidate_points=int(total[3]),
        protected_edges=int(total[4]),
    )
    return inventory, stats


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("marking", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--grid", type=int, default=512)
    parser.add_argument(
        "--level", type=int, default=11, help="Solved source level (e.g. 12 for H12 to H13)"
    )
    parser.add_argument("--geometry", type=Path, required=True)
    parser.add_argument("--eigen", type=Path, default=Path("/opt/homebrew/include/eigen3"))
    args = parser.parse_args()
    require(2 <= args.grid <= 65536, "Grid range")
    start = time.monotonic()
    target = args.output
    target.mkdir(mode=0o700)
    native = build(target, args.eigen)
    frames, cells, free, protected, weights, pin = inputs(args.geometry, args.marking, args.level)
    _, meta_pin, assembly, lower = source_info(args.marking, args.level)
    require(meta_pin == pin, "Marking changed during load")
    inv, stats = scan(native, cells, frames, free, protected, args.grid)
    require(stats["lower_blocks"] == lower, "Mismatch against symbolic native graph")
    reachable = np.zeros(len(cells), bool)
    reachable[inv["parents"]] = True
    require(not reachable[protected].any(), "Protected cell touched")
    upper = {name: math.fsum(weights[reachable, j]) for j, name in enumerate(CASES)}
    del frames, cells, weights
    with (target / "inventory.npz").open("xb") as f:
        np.savez(f, **inv)
    require(pin == sha(args.marking / "result.json"), "Indicator receipt changed")
    receipt = dict(
        status=f"H{args.level + 1}_domain_probe_only",
        domain=f"complete_H{args.level}_all_rational_upper",
        scope=f"All H{args.level} geometric edges including all unprotected parent incidences. Exact dyadic positions in both frames. Every grid point until first match for bounded grids. Larger grids, unsupported arithmetic, nonfinite SVD and all positions near the condition limit receive optimistic credit. Decimal width and common ordering are relaxed. No geometry or solver admission.",
        numerical_screen_max_condition=1000001,
        grid_cap=args.grid,
        workers=4,
        source_assembly_sha256=assembly,
        protected_sha256=PROTECTED,
        marking_sha256=pin,
        inventory_sha256=sha(target / "inventory.npz"),
        union_seed_cells=len(inv["seeds"]),
        source_sha256={
            p.name: sha(p)
            for p in (
                Path(__file__),
                SOURCES / "h12probe.py",
                SOURCES / "h12rational.py",
                SOURCES / "h12rational.cpp",
                SOURCES / "repack.cpp",
            )
        },
        full_no_budget_upper=upper,
        elapsed_seconds=time.monotonic() - start,
        peak_rss_macos_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
        **stats,
    )
    with (target / "result.json").open("x") as out:
        json.dump(receipt, out, indent=2, allow_nan=False)
        out.write("\n")
    print(json.dumps(receipt, indent=2))


if __name__ == "__main__":
    main()
