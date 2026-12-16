"""Tighten the candidate superset by testing all undecided intervals."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import ctypes
import json
import math
from pathlib import Path
import resource
import subprocess
import time

from h12probe import (
    SOURCES,
    source_info,
    PROTECTED,
    CASES,
    checked,
    require,
    sha,
    inputs,
)
import numpy as np


def native(out, eigen):
    lib = out / "h12continuous.dylib"
    subprocess.run(
        [
            "clang++",
            "-O3",
            "-std=c++20",
            "-ffp-contract=off",
            f"-I{SOURCES}",
            f"-I{eigen}",
            "-dynamiclib",
            str(Path(__file__).with_suffix(".cpp")),
            "-o",
            str(lib),
        ],
        check=True,
    )
    kernel = ctypes.CDLL(str(lib.resolve()))
    i = np.ctypeslib.ndpointer(np.int32, flags="C_CONTIGUOUS")
    d = np.ctypeslib.ndpointer(np.float64, flags="C_CONTIGUOUS")
    kernel.continuous.argtypes = [i, d, d, i, i, i, ctypes.c_int, i]
    kernel.continuous.restype = None
    return kernel


def edge_keys(edges, nodes):
    return edges[:, 0].astype(np.int64) * nodes + edges[:, 1]


def execute(args):
    start = time.monotonic()
    out = args.output
    out.mkdir(mode=0o700)
    lib = native(out, args.eigen)
    frames, cells, free, protected, weights, pin = inputs(args.geometry, args.marking, args.level)
    _, meta_pin, assembly, lower = source_info(args.marking, args.level)
    require(meta_pin == pin, "Marking changed during load")
    baseline = json.loads((args.grid / "result.json").read_text())
    witnessed = json.loads((args.witness / "result.json").read_text())
    require(
        baseline["inventory_sha256"] == witnessed["input_inventory_sha256"]
        and baseline["domain"] == f"complete_H{args.level}_all_rational_upper"
        and witnessed["domain"] == f"H{args.level}_full_screened_witnesses"
        and baseline["source_assembly_sha256"] == witnessed["source_assembly_sha256"] == assembly
        and baseline["protected_sha256"] == witnessed["protected_sha256"] == PROTECTED
        and baseline["union_seed_cells"] == witnessed["union_seed_cells"] == len(cells)
        and baseline["lower_blocks"] == lower
        and baseline["marking_sha256"] == witnessed["marking_sha256"] == pin,
        "Mismatched inventory",
    )
    with np.load(checked(args.grid / "inventory.npz", baseline["inventory_sha256"])) as inv:
        edges, parents, offsets = (inv[k] for k in ("edges", "parents", "offsets"))
    with np.load(checked(args.witness / "inventory.npz", witnessed["inventory_sha256"])) as inv:
        keys = edge_keys(inv["edges"], len(free))
        exact_fraction = inv["fractions"]
    matches = np.searchsorted(edge_keys(edges, len(free)), keys)
    require(np.array_equal(edge_keys(edges[matches], len(free)), keys), "Witness origin mismatch")
    missing = np.ones(len(edges), bool)
    missing[matches] = False
    ids = parents[np.repeat(missing, np.diff(offsets))]
    test_edges = edges[missing]
    starts = np.cumsum(np.r_[0, np.diff(offsets)[missing]], dtype=np.int32)
    result = np.zeros(len(test_edges), np.int32)

    def job(i):
        last = min(i + 512, len(result))
        lib.continuous(
            cells, *frames, test_edges[i:last], starts[i : last + 1], ids, last - i, result[i:last]
        )

    print("Testing continuous shape exclusion", len(result), flush=True)
    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(job, range(0, len(result), 512)))
    require((result != 0).all(), "Incomplete interval evaluation")
    keep = ~missing
    keep[missing] = result > 0
    accepted = parents[np.repeat(keep, np.diff(offsets))]
    fractions = np.zeros_like(edges)
    fractions[matches] = exact_fraction
    reachable = np.zeros(len(cells), bool)
    reachable[accepted] = True
    require(not reachable[protected].any(), "Protected cells touched")
    upper = {name: math.fsum(weights[reachable, j]) for j, name in enumerate(CASES)}
    surviving = np.flatnonzero(missing)[result > 0]
    print("Remaining optimistic credits", len(surviving), upper, flush=True)
    with (out / "extra.npz").open("xb") as f:
        np.savez(
            f,
            edges=edges[surviving],
            offsets=np.r_[0, np.cumsum(np.diff(offsets)[surviving])],
            parents=ids[np.repeat(result > 0, np.diff(starts))],
            all_visits=result,
        )
    with (out / "inventory.npz").open("xb") as f:
        np.savez(
            f,
            seeds=np.arange(len(cells), dtype=np.int32),
            edges=edges[keep],
            parents=accepted,
            offsets=np.r_[0, np.cumsum(np.diff(offsets)[keep])],
            fractions=fractions[keep],
        )
    report = dict(
        status=f"H{args.level + 1}_domain_probe_only",
        domain=f"complete_H{args.level}_relaxed_continuous_condition",
        scope="Numerical upper over binary64-exact rational edge positions. Remaining edges receive optimistic credit irrespective of decimal width, orientation-dependent pivot selection and the unresolved lattice. No claim about other refinement operators or exact-real SVD certification.",
        source_assembly_sha256=assembly,
        marking_sha256=pin,
        protected_sha256=PROTECTED,
        grid_sha256=baseline["inventory_sha256"],
        witness_sha256=witnessed["inventory_sha256"],
        inventory_sha256=sha(out / "inventory.npz"),
        extra_sha256=sha(out / "extra.npz"),
        source_sha256={
            p.name: sha(p)
            for p in [
                Path(__file__),
                Path(__file__).with_suffix(".cpp"),
                SOURCES / "h12rational.cpp",
                SOURCES / "h12probe.py",
                SOURCES / "repack.cpp",
            ]
        },
        union_seed_cells=len(cells),
        eligible_edges=int(keep.sum()),
        total_witnessed=len(matches),
        continuous_tests=len(result),
        candidate_excluded=int((result < 0).sum()),
        candidate_undecided=int((result > 0).sum()),
        total_interval_evaluations=int(np.abs(result).sum()),
        maximum_depth=16,
        condition_guard=1000001,
        full_no_budget_upper=upper,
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
    parser.add_argument("grid", type=Path)
    parser.add_argument("witness", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument(
        "--level", type=int, default=11, help="Solved source level (e.g. 12 for H12 to H13)"
    )
    parser.add_argument("--geometry", type=Path, required=True)
    parser.add_argument("--eigen", type=Path, default=Path("/opt/homebrew/include/eigen3"))
    execute(parser.parse_args())
