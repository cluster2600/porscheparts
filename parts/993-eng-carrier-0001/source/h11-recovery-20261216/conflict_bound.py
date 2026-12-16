"""Upper bound for mixed carrier splits with one incident star per parent.

Give each parent reachable by a face full credit, regardless of conflicts.
A remaining parent's only option is an edge. Keep every edge incidence,
including zero-weight parents, since those conflicts still apply.
"""

import argparse
import json
import math
from pathlib import Path

import numpy as np
from facebound import controls, native, scan
from h12probe import PROTECTED, SOURCES, checked, inputs, require, sha


def screen(args):
    source = args.work / f"jumps-h{args.level}-1"
    folder = args.work / f"continuous{args.level}"
    domain = json.loads((folder / "result.json").read_text())
    frames, cells, free, protected, w, pin = inputs(
        args.work / f"geo{args.level}", source, args.level
    )
    n = len(cells)
    require(
        domain["marking_sha256"] == pin
        and domain["union_seed_cells"] == n
        and domain["protected_sha256"] == PROTECTED
        and domain["domain"] == f"complete_H{args.level}_relaxed_continuous_condition",
        "Wrong source",
    )
    mask = np.zeros(n, bool)
    with np.load(checked(folder / "inventory.npz", domain["inventory_sha256"])) as data:
        mask[data["parents"]] = True
    require(not mask[protected].any(), "Protected incident parent")
    lib = native(args.output / "screen.dylib", args.eigen)
    tests = controls(lib)
    locked = np.zeros(n, np.uint8)
    locked[protected] = 1
    candidates = np.flatnonzero(mask & (w[:, 0] >= args.cutoff)).astype(np.int32)
    print("Testing", len(candidates), "edge-reachable parents", flush=True)
    require(0 < len(candidates) <= n, "Empty screen")
    status, neighbor = scan(
        lib, len(free), cells, frames, candidates, locked, 128, 4, args.workers
    )
    ids = candidates[(status < 0).all(axis=1)]
    with (args.output / "sample.npz").open("xb") as stream:
        np.savez(stream, seeds=candidates, status=status, neighbor=neighbor)
    return {
        "level": args.level,
        "status": "edge_parents_face_screen_only",
        "marking_sha256": pin,
        "inventory_sha256": domain["inventory_sha256"],
        "protected_sha256": PROTECTED,
        "sample_sha256": sha(args.output / "sample.npz"),
        "cutoff": args.cutoff,
        "tested": len(candidates),
        "without_face": len(ids),
        "gravity_without_face": math.fsum(w[ids, 0]),
        "sources": {
            name: sha(SOURCES / name)
            for name in [
                "facebound.py",
                "facebound.cpp",
                "altface.cpp",
                "h12select.cpp",
                "repack.cpp",
                "h12probe.py",
            ]
        },
        "controls": tests,
        "scope": "Only the screened parents with four exclusions are restricted to edges. No mesh or solve is admitted.",
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("work", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--level", type=int, required=True)
    p.add_argument("--cutoff", type=float, default=2e-8)
    p.add_argument("--workers", type=int, default=6)
    p.add_argument("--eigen", type=Path, default=Path("/opt/homebrew/include/eigen3"))
    args = p.parse_args()
    require(0 <= args.cutoff <= 1 and 1 <= args.workers <= 8, "Arguments")
    args.output.mkdir(mode=0o700)
    result = screen(args)
    with (args.output / "result.json").open("x") as stream:
        json.dump(result, stream, indent=2, allow_nan=False)
        stream.write("\n")
    print(result)
