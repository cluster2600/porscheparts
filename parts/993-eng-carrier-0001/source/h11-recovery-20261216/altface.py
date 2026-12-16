"""H13 mixed-operator feasibility probe only."""

import argparse
import ctypes as ct
import json
import math
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from h12probe import PROTECTED, SOURCES, checked, inputs, require, sha
from h12select import acceptable, ptr


def barycentrics(den):
    return np.array(
        [
            (a, b, d - a - b)
            for d in range(3, den + 1)
            for a in range(1, d - 1)
            for b in range(1, d - a)
            if math.gcd(a, b, d) == 1
        ],
        np.int32,
    )


def run(work, folder, level, seeds, denominator, eigen):
    N, den = seeds, denominator
    require(0 < N < 2**27 and 3 <= den <= 128, "Invalid face scan settings")
    marking = work / f"jumps-h{level}-1"
    geometry = work / f"geo{level}"
    continuous = work / f"continuous{level}"
    t = time.monotonic()
    folder.mkdir(mode=0o700)
    lib = folder / "altface.dylib"
    subprocess.run(
        [
            "clang++",
            "-std=c++20",
            "-O3",
            "-ffp-contract=off",
            "-dynamiclib",
            f"-I{eigen}",
            str(SOURCES / "altface.cpp"),
            "-o",
            str(lib),
        ],
        check=True,
    )
    kernel = ct.CDLL(str(lib.resolve()))
    i, p = ct.c_int, ct.c_void_p
    kernel.incidence.argtypes = [p, i, p, p]
    kernel.probe.argtypes = [i, i] + [p] * 8 + [i, p, p]
    frames, cells, free, protected, w, pin = inputs(geometry, marking, level)
    info = json.loads((continuous / "result.json").read_text())
    require(
        info["marking_sha256"] == pin
        and info["protected_sha256"] == PROTECTED
        and info["source_assembly_sha256"] == sha(geometry / "assembly.json")
        and info["domain"] == f"complete_H{level}_relaxed_continuous_condition"
        and info["union_seed_cells"] == len(cells),
        "Wrong field",
    )
    locked = np.zeros(len(cells), np.uint8)
    locked[protected] = 1
    with np.load(checked(continuous / "inventory.npz", info["inventory_sha256"])) as z:
        ids = z["parents"]
        require(
            ids.ndim == 1
            and ids.min() >= 0
            and ids.max() < len(cells)
            and N <= len(cells),
            "Parent range",
        )
        seen = np.zeros(len(cells), bool)
        seen[ids] = 1
        del ids
    score = w[:, 0] * 0.85 + w[:, 1] * 0.15
    eligible = ~(seen | locked.astype(bool))
    N = min(N, int(eligible.sum()))
    require(N > 0, "No cells outside the edge screen")
    score[~eligible] = 0
    seeds = np.argpartition(score, -N)[-N:].astype(np.int32)
    locked[seeds] |= 2
    print(
        "Unreachable weight under edge-only, top",
        N,
        w[seeds].sum(0),
        time.monotonic() - t,
        flush=True,
    )
    counts = np.bincount(cells.ravel(), minlength=len(free))
    offsets = np.cumsum(np.r_[0, counts], dtype=np.int32)
    ids = np.empty(cells.size, np.int32)
    cursor = offsets.copy()
    kernel.incidence(*ptr(cells), len(cells), *ptr(cursor, ids))
    ratios = barycentrics(den)
    print("Barycentric choices", len(ratios), time.monotonic() - t, flush=True)
    result = np.full((N * 4, 7), -1, np.int32)
    xyz = np.zeros((N * 4, 6), float)
    args = ptr(cells, *frames, offsets, ids, seeds, locked, ratios)

    def batch(a):
        require(
            kernel.probe(a, min(a + 2048, N), *args, len(ratios), *ptr(result, xyz))
            == 0,
            "Nonmanifold face",
        )

    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(batch, range(0, N, 2048)))
    del ids, offsets, counts
    valid = result[:, 5] >= 0
    for j in np.flatnonzero(valid):
        valid[j] = all(map(acceptable, xyz[j, 3:].tolist()))
    require(valid.any(), "No admissible face in this sample")
    rows = result[valid]
    coords = xyz[valid]
    order = np.argsort(-(score[rows[:, 0]] + score[rows[:, 1]]))
    used = np.zeros(len(cells), bool)
    take = []
    for j in order:
        p, q = rows[j, :2]
        if not used[p] and not used[q]:
            used[p] = used[q] = True
            take.append(j)
    print(
        "Faces",
        len(rows),
        "matched",
        len(take),
        "coverage",
        w[used].sum(0),
        time.monotonic() - t,
        flush=True,
    )
    with (folder / "probe.npz").open("xb") as f:
        np.savez(
            f, rows=rows, points=coords, ratios=ratios, chosen=np.array(take, np.int64)
        )
    accepted = np.unique(rows[:, :2])
    unseen = accepted[~seen[accepted]]
    exact = np.unique(result[result[:, 6] > 0, :2])
    newexact = exact[~seen[exact]]
    matched = used & ~seen
    msg = {
        "scope": "Sampled face feasibility, no mesh or solve admission",
        "seed_count": N,
        "max_denominator": den,
        "rational_count": len(ratios),
        "tested": int((result[:, 0] >= 0).sum()),
        "representable": int((result[:, 6] > 0).sum()),
        "eligible": int(valid.sum()),
        "chosen": len(take),
        "new_reachable_sample": w[unseen].sum(0).tolist(),
        "new_exact_sample": w[newexact].sum(0).tolist(),
        "new_matched_sample": w[matched].sum(0).tolist(),
        "all_matched": w[used].sum(0).tolist(),
        "marking_sha256": pin,
        "level": level,
        "inventory_sha256": info["inventory_sha256"],
        "source_sha256": sha(SOURCES / "altface.cpp"),
        "script_sha256": sha(Path(__file__)),
        "probe_sha256": sha(folder / "probe.npz"),
        "elapsed": time.monotonic() - t,
    }
    (folder / "result.json").write_text(json.dumps(msg, indent=2))
    print(msg)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--level", type=int, required=True)
    parser.add_argument("--seeds", type=int, required=True)
    parser.add_argument("--denominator", type=int, required=True)
    parser.add_argument(
        "--eigen", type=Path, default=Path("/opt/homebrew/include/eigen3")
    )
    run(**vars(parser.parse_args()))
