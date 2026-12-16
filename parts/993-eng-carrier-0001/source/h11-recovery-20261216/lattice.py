"""Search for interior carrier face insertions on a rank-two integer lattice.

Use positive face candidates from facebound.py. Exclude parents already
reachable in the small-denominator probes. --retry skips exact faces found
in the first pass while preserving the original row order and permits a
smaller sublattice on very large grids. This is constructive search only.
The result is another probe.npz input for altpack.py.
"""

import argparse
import ctypes as ct
import json
import math
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from altverify import exact_faces
from h12probe import SOURCES, checked, inputs, require, sha
from h12select import acceptable, ptr


def coeffs(r):
    axes = []
    for t in r.reshape(2, 3, 3):
        for x in t.T:
            if min(x) <= 0 <= max(x):
                continue
            e = math.frexp(min(map(abs, x)))[1] - 53
            a, b, c = [int(math.ldexp(v, -e)) for v in x]
            axes.append((b - a, c - a))
    return axes


def xgcd(a, b):
    s, ss, t, tt = 1, 0, 0, 1
    while b:
        q = a // b
        a, b = b, a - q * b
        s, ss = ss, s - q * ss
        t, tt = tt, t - q * tt
    if a < 0:
        return -a, -s, -t
    return a, s, t


def hnf(axes):
    """Row Hermite form [(g,r), (0,b)]. Return zero for deficient rank."""
    g = r = 0
    for u, v in axes:
        g, s, t = xgcd(g, u)
        r = s * r + t * v
    if g == 0:
        return 0, 0, 0
    b = math.gcd(*(v - u // g * r for u, v in axes))
    if not b:
        return 0, 0, 0
    return g, r % b, b


def dot(a, b):
    return a[0] * b[0] + a[1] * b[1]


def reduced(g, r, b):
    """Gauss-reduced dual lattice in units 1 / d, with an integer basis."""
    f = math.gcd(g, r, b)
    d = g * b // f
    x = (b // f, 0)
    y = (-r // f, g // f)
    while True:
        if dot(y, y) < dot(x, x):
            x, y = y, x
        rr = dot(x, x)
        n = (dot(x, y) + rr // 2) // rr
        if n == 0:
            break
        y = (y[0] - n * x[0], y[1] - n * x[1])
    return d, x, y


def pick(h):
    g, r, b = h
    if g == 0:
        return None
    # No interior split if either weight or their sum is necessarily integral.
    if g * b == math.gcd(b, r) or b == 1 or g * b == math.gcd(b, g - r):
        return None
    d, x, y = reduced(g, r, b)
    return d, x, y


def basis(triangle, retry):
    """Coordinates of a binary64-exact point are integral in local ulps.

    For equal-sign coordinates the smallest endpoint spacing is a common
    unit. With weights (1-x-y,x,y), each integer row (u,v) requires
    u*x+v*y integral. Omitting sign-crossing axes only adds candidates.
    """
    g, r, b = hnf(coeffs(triangle))
    grid = pick((g, r, b))
    if grid is None:
        return None
    if grid[0] > 2**60 and retry:
        # Intersect with a sublattice whose denominators fit int64.
        scale = math.gcd(grid[0], 2**36 * 3 * 5 * 7 * 11 * 13 * 17 * 19 * 23)
        if not 3 <= scale <= 2**60:
            return None
        grid = pick(hnf([(g, r), (0, b), (scale, 0), (0, scale)]))
    if grid is None or grid[0] > 2**60:
        return None
    d, a, b = grid
    return [d, *a, *b]


def compile_native(folder, eigen):
    lib = folder / "lattice.dylib"
    mode = ["-dynamiclib"] if sys.platform == "darwin" else ["-shared", "-fPIC"]
    subprocess.run(
        [
            "clang++",
            "-std=c++20",
            "-O3",
            "-ffp-contract=off",
            f"-I{eigen}",
            *mode,
            str(SOURCES / "lattice.cpp"),
            "-o",
            str(lib),
        ],
        check=True,
    )
    fn = ct.CDLL(str(lib.resolve())).trygrid
    fn.argtypes = [ct.c_int, ct.c_int] + [ct.c_void_p] * 7 + [ct.c_int]
    fn.restype = None
    return fn


def prior(directory, pin):
    meta = json.loads((directory / "result.json").read_text())
    require(meta["marking_sha256"] == pin, "Wrong previous probe")
    with np.load(checked(directory / "probe.npz", meta["probe_sha256"])) as z:
        rows = z["rows"]
        require(
            rows.ndim == 2 and rows.shape[1] >= 5 and rows.dtype == np.int32,
            "Bad face rows",
        )
        return rows[:, :5], meta["probe_sha256"]


def candidates(args, cells, protected, w, pin):
    meta = json.loads((args.bound / "result.json").read_text())
    require(
        meta["level"] == args.level
        and meta["marking_sha256"] == pin
        and meta["status"] == "mixed_numerical_domain_probe_only",
        "Wrong face bound",
    )
    with np.load(checked(args.bound / "sample.npz", meta["sample_sha256"])) as z:
        seeds, status, adj = (z[k] for k in ["seeds", "status", "neighbor"])
    require(
        seeds.ndim == 1
        and seeds.dtype == adj.dtype == np.int32
        and seeds.min() >= 0
        and seeds.max() < len(cells)
        and adj.shape == status.shape == (len(seeds), 4),
        "Malformed seeds",
    )
    known = np.zeros(len(cells), bool)
    known[protected] = True
    pins = []
    for directory in args.exclude:
        rows, digest = prior(directory, pin)
        require(
            rows[:, :2].min() >= 0 and rows[:, :2].max() < len(cells), "Parent range"
        )
        known[rows[:, :2]] = True
        pins.append(digest)
    rank = np.argsort(-w[seeds, 0])
    rank = rank[(status[rank] > 0).any(1) & ~known[seeds[rank]]]
    j, h = np.where(status[rank] > 0)
    j = rank[j]
    a, b = seeds[j], adj[j, h]
    require(
        len(a) > 0
        and b.min() >= 0
        and b.max() < len(cells)
        and np.all(a != b)
        and not np.isin(protected, b).any(),
        "Empty or invalid incident pair",
    )
    tri = np.sort(cells[a[:, None], h[:, None] ^ np.arange(1, 4)], axis=1)
    rows = np.column_stack((a, b, tri)).astype(np.int32)
    return rows, meta["sample_sha256"], pins


def run(args):
    start = time.monotonic()
    args.output.mkdir(mode=0o700)
    fn = compile_native(args.output, args.eigen)
    marking = args.work / f"jumps-h{args.level}-1"
    frames, cells, free, protected, w, pin = inputs(
        args.work / f"geo{args.level}", marking, args.level
    )
    rows, sample, pins = candidates(args, cells, protected, w, pin)
    rows = np.ascontiguousarray(rows[args.start : args.stop])
    require(0 < len(rows) < 2**27, "No candidate rows or native index overflow")
    t = cells[rows[:, :2]]
    del cells, free
    retry_pin = None
    known = set()
    if args.retry:
        old, retry_pin = prior(args.retry, pin)
        known = set(map(tuple, old))
    grids = np.zeros((len(rows), 5), np.int64)
    for i in range(0, len(rows), 65536):
        block = rows[i : i + 65536]
        coords = np.column_stack([v[block[:, 2:]].reshape(-1, 9) for v in frames])
        for j, xyz in enumerate(coords, i):
            if known and tuple(rows[j]) in known:
                continue
            grid = basis(xyz, args.retry is not None)
            if grid is not None:
                grids[j] = grid
    num = np.zeros((len(rows), 3), np.int64)
    pts = np.zeros((len(rows), 6))
    pointers = ptr(t, rows, *frames, grids, num, pts)

    def batch(j):
        fn(j, min(j + 256, len(rows)), *pointers, args.points)

    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(batch, range(0, len(rows), 256)))
    ok = np.array(
        [
            j
            for j in np.flatnonzero(num[:, 0])
            if all(map(acceptable, pts[j, 3:].tolist()))
        ],
        np.int64,
    )
    require(len(ok) > 0, "No additional face witness found")
    reduced = rows[ok]
    for z, v in enumerate(frames):
        exact_faces(v, reduced[:, 2:], num[ok], pts[ok, 3 * z : 3 * z + 3])
    busy = set()
    chosen = []
    for j, (a, b, *_) in enumerate(reduced):
        if a in busy or b in busy:
            continue
        busy.update((a, b))
        chosen.append(j)
    expanded = np.column_stack(
        (reduced, np.arange(len(ok), dtype=np.int32), np.ones(len(ok), np.int32))
    )
    path = args.output / "probe.npz"
    with path.open("xb") as stream:
        np.savez(
            stream,
            rows=expanded,
            points=pts[ok],
            ratios=num[ok],
            chosen=np.array(chosen, np.int64),
        )
    report = {
        "level": args.level,
        "marking_sha256": pin,
        "probe_sha256": sha(path),
        "sample_sha256": sample,
        "excluded_sha256": pins,
        "retry_sha256": retry_pin,
        "start": args.start,
        "stop": args.stop,
        "grid_points_per_case": args.points,
        "eligible": len(ok),
        "matched": len(chosen),
        "matched_gravity": math.fsum(w[list(busy), 0]),
        "elapsed_seconds": time.monotonic() - start,
        "sources": {
            s: sha(SOURCES / s)
            for s in [
                "lattice.py",
                "lattice.cpp",
                "altface.cpp",
                "h12select.cpp",
                "repack.cpp",
                "h12select.py",
                "h12probe.py",
                "altverify.py",
            ]
        },
        "scope": "Additional dyadic-exact face candidates. No plan, coverage bound or solver admission.",
    }
    with (args.output / "result.json").open("x") as stream:
        json.dump(report, stream, indent=2, allow_nan=False)
        stream.write("\n")
    print(report)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for key in ("work", "bound", "output"):
        p.add_argument(key, type=Path)
    p.add_argument("exclude", nargs="+", type=Path)
    p.add_argument("--level", type=int, required=True)
    p.add_argument("--points", type=int, required=True)
    p.add_argument("--retry", type=Path)
    p.add_argument("--start", type=int, default=0)
    p.add_argument("--stop", type=int)
    p.add_argument("--eigen", type=Path, default=Path("/opt/homebrew/include/eigen3"))
    args = p.parse_args()
    require(
        0 < args.points < 2**30
        and args.start >= 0
        and (args.stop is None or args.stop > args.start),
        "Bad interval or iteration count",
    )
    run(args)
