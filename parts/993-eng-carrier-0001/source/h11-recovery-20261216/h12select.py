"""Pack fully screened 993 H11 edge witnesses into an H12 candidate.

    python -B h12select.py WITNESSES NEW_DIR --geometry GEOMETRY --marking MARKING

All arrays read from the witness inventory remain immutable. Relaxed 0/0
entries are excluded. The plan requires independent plan and geometry checks.
"""

import argparse
import ctypes as ct
from concurrent.futures import ThreadPoolExecutor
import json
import math
from pathlib import Path
import resource
import struct
import subprocess
import time

import provenance
from h12probe import CASES, CELLS, LOWER, NODES, SOURCES
from h12probe import checked, inputs, pattern, require, sha
import numpy as np

TARGET = 0.50001


def build(path, eigen):
    src = Path(__file__).with_suffix(".cpp")
    lib = path / "select.dylib"
    subprocess.run(
        [
            "clang++",
            "-O3",
            "-std=c++20",
            "-ffp-contract=off",
            "-dynamiclib",
            f"-I{eigen}",
            f"-I{SOURCES}",
            str(src),
            "-o",
            str(lib),
        ],
        check=True,
    )
    native = ct.CDLL(str(lib))
    i, p, d = ct.c_int, ct.c_void_p, ct.c_double
    native.pack.argtypes = [i, i, p, p, p, p, d, d, i, i, p, p]
    native.materialize.argtypes = [i, i, i] + [p] * 12
    native.materialize.restype = None
    return native


def ptr(*arrays):
    require(all(a.flags.c_contiguous for a in arrays), "Non-contiguous arrays")
    return [a.ctypes.data for a in arrays]


def acceptable(x):
    if len(repr(x)) <= 20:
        return True
    for form, degrees in [("g", range(1, 18)), ("f", range(25))]:
        for i in degrees:
            text = format(x, f".{i}{form}")
            if "e" in text:
                head, exponent = text.split("e")
                text = head + "e" + str(int(exponent))
            if text.startswith(("0.", "-0.")):
                text = text.replace("0.", ".", 1)
            if len(text) <= 20 and struct.pack("d", float(text)) == struct.pack("d", x):
                return True
    return False


def pack(native, weights, starts, parents, skipped, gravity, exponent, focus, rounds):
    require(
        weights.dtype == np.float64
        and weights.shape[1] == 3
        and starts.dtype == np.int64
        and parents.dtype == np.int32
        and skipped.dtype == np.uint8,
        "Packing array ABI",
    )
    selected = np.zeros_like(skipped)
    trace = np.zeros((2 * rounds + 3, 6))
    rc = native.pack(
        len(selected),
        len(weights),
        *ptr(starts, parents, weights, skipped),
        gravity,
        exponent,
        focus,
        rounds,
        *ptr(selected, trace),
    )
    require(rc == 0, "Packing failed")
    rows = trace[trace[:, 0] != 0]
    require(len(rows), "No selectable stars")
    print("Pack", gravity, exponent, rows.tolist(), flush=True)
    return np.flatnonzero(selected), rows


def materialize(
    native, cells, frames, edges, offsets, parents, fractions, roster, workers
):
    lengths = np.diff(offsets)[roster]
    active = np.zeros(len(edges), bool)
    active[roster] = True
    ids = parents[np.repeat(active, np.diff(offsets))].astype(np.int64)
    chosen = edges[roster].astype(np.int64)
    starts = np.cumsum(np.r_[0, lengths], dtype=np.int64)
    num = fractions[roster, 0].astype(np.int64)
    den = fractions[roster, 1].astype(np.int64)
    points = [np.zeros((len(chosen), 3), np.float64) for _ in range(2)]
    children = np.empty((2 * len(ids), 4), dtype=np.int64)
    ok = np.zeros(len(chosen), np.uint8)
    require(
        cells.dtype == np.int32 and all(v.dtype == np.float64 for v in frames),
        "Mesh ABI",
    )
    args = ptr(cells, *frames, chosen, starts, ids, num, den, *points, children, ok)

    def apply(lo):
        native.materialize(lo, min(lo + 8192, len(roster)), len(frames[0]), *args)

    with ThreadPoolExecutor(max_workers=workers) as pool:
        list(pool.map(apply, range(0, len(roster), 8192)))
    geometric = int((ok == 0).sum())
    for lo in range(0, len(roster), 65536):
        for j, row in enumerate(points[1][lo : lo + 65536].tolist(), lo):
            if ok[j] and not all(map(acceptable, row)):
                ok[j] = 0
    rejected = roster[ok == 0]
    print(
        "Selected stars",
        len(roster),
        "parents",
        len(ids),
        "shape refusals",
        geometric,
        "decimal refusals",
        len(rejected) - geometric,
        flush=True,
    )
    if len(rejected):
        return None, rejected
    return dict(
        edges=chosen,
        offsets=starts,
        parents=ids,
        numerators=num,
        denominators=den,
        points=points[0],
        serialized_points=points[1],
        children=children,
    ), rejected


def controls(native):
    # A long edge spans two cells that can each be covered more profitably
    # as part of a different, non-conflicting star.
    p = np.array([0, 1, 2, 0, 3, 4, 1, 5, 6], np.int32)
    o = np.array([0, 3, 6, 9], np.int64)
    w = np.repeat(np.array([4, 4, 1, 2, 2, 2, 2], float)[:, None], 3, axis=1) / 30
    sel, _ = pack(native, w, o, p, np.zeros(3, np.uint8), 0.9, 0.7, 3, 2)
    require(sel.tolist() == [1, 2], "Exchange control")
    v = np.array(
        [
            [0.0, 0.0, 0.0],
            [0.0, 0.0, 1.0],
            [1.0, 0.0, 0.0],
            [0.0, 1.0, 0.0],
            [-1.0, -1.0, 0.0],
        ]
    )
    t = np.array([[0, 1, 2, 3], [0, 1, 3, 4], [0, 1, 4, 2]], np.int32)
    plan, bad = materialize(
        native,
        t,
        [v, v],
        np.array([[0, 1]], np.int32),
        o[:2],
        p[:3],
        np.array([[1, 2]], np.int32),
        np.array([0]),
        2,
    )
    require(
        not len(bad)
        and plan["children"].shape == (6, 4)
        and plan["points"].tolist() == [[0.0, 0.0, 0.5]],
        "Split control",
    )
    require(
        acceptable(-0.12345678901234567) and not acceptable(-1.2345678901234567e-107),
        "Decimal control",
    )


def run(args):
    start = time.monotonic()
    out = args.output.resolve()
    out.mkdir(mode=0o700)
    native = build(out, args.eigen)
    controls(native)
    if args.controls:
        return
    frames, cells, free, protected, weights, pin = inputs(args.geometry, args.marking)
    report, _ = provenance.replay(
        "h12-witnesses",
        args.inventory / "result.json",
        marking_sha256=pin,
        source_assembly_sha256=sha(args.geometry / "assembly.json"),
    )
    with np.load(
        checked(args.inventory / "inventory.npz", report["inventory_sha256"])
    ) as z:
        edges, offsets, parents, fractions = (
            z[k] for k in ("edges", "offsets", "parents", "fractions")
        )
    n = len(edges)
    require(
        edges.shape == fractions.shape == (n, 2)
        and n == report["eligible_edges"]
        and 0 < n < 2**31
        and offsets.shape == (n + 1,)
        and offsets[0] == 0
        and offsets[-1] == len(parents) < 2**31
        and np.diff(offsets).min() >= 3
        and edges.min() >= 0
        and edges.max() < NODES
        and parents.min() >= 0
        and parents.max() < CELLS,
        "Bad inventory",
    )
    skipped = (fractions[:, 0] == 0).astype(np.uint8)
    require(
        np.all(
            (fractions[:, 0] > 0) & (fractions[:, 1] > fractions[:, 0])
            | ((fractions[:, 0] == 0) & (fractions[:, 1] == 0))
        ),
        "Invalid fraction",
    )
    print("Checked inventory", n, "unsupported", int(skipped.sum()), flush=True)
    history = []
    settings = [(0.90, 0.85), (1.0, 0.35), (0.95, 0.05), (0.90, 0.65), (1.0, 1.0)]
    for retry in range(5):
        best = -1.0
        for gravity, exponent in settings[: args.trials]:
            subset, rows = pack(
                native,
                weights,
                offsets,
                parents,
                skipped,
                gravity,
                exponent,
                args.focus,
                args.rounds,
            )
            score = float(rows[-1, 3:].min())
            history.append(
                dict(
                    gravity_weight=gravity,
                    cost_exponent=exponent,
                    retry=retry,
                    evolution=rows.tolist(),
                )
            )
            if score > best:
                chosen = subset
                best = score
            if best >= TARGET:
                break
        with (out / f"indices-{retry}.npy").open("xb") as f:
            np.save(f, chosen, allow_pickle=False)
        plan, bad = materialize(
            native,
            cells,
            frames,
            edges,
            offsets,
            parents,
            fractions,
            chosen,
            args.workers,
        )
        if len(bad) == 0:
            break
        skipped[bad] = 1
    require(plan is not None, "No valid packing after retry")
    used = plan["parents"]
    require(
        len(used) == len(np.unique(used)) and not np.intersect1d(used, protected).size,
        "Duplicated or protected parents",
    )
    cover = {name: math.fsum(weights[used, k]) for k, name in enumerate(CASES)}
    print("Coverage", cover, flush=True)
    with (out / "indices.npy").open("xb") as f:
        np.save(f, chosen, allow_pickle=False)
    with (out / "plan.npz").open("xb") as f:
        np.savez(f, **plan)
    del weights, frames, parents, edges, offsets, fractions
    graph = pattern(cells, free, plan["edges"], used, plan["offsets"], LOWER)
    result = dict(
        status="H12_candidate" if min(cover.values()) >= TARGET else "H12_under_target",
        inventory_sha256=report["inventory_sha256"],
        marking_sha256=pin,
        plan_sha256=sha(out / "plan.npz"),
        selected_sha256=sha(out / "indices.npy"),
        source_sha256={
            p.name: sha(p)
            for p in [
                Path(__file__),
                Path(__file__).with_suffix(".cpp"),
                SOURCES / "h12probe.py",
                SOURCES / "repack.cpp",
            ]
        },
        stars=len(chosen),
        parents=len(used),
        vertices=NODES + len(chosen),
        cells=CELLS + len(used),
        coverage=cover,
        target=TARGET,
        graph_if_assembled=graph,
        mass_limit=None,
        trace_columns=["stars", "parents", "exchanges", "gravity", "combined", "joint"],
        history=history,
        geometry_admitted=False,
        mechanical_solve=False,
        convergence_claimed=False,
        elapsed_seconds=time.monotonic() - start,
        peak_rss_macos_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
    )
    with (out / "result.json").open("x") as stream:
        json.dump(result, stream, indent=2, allow_nan=False)
        stream.write("\n")
    print(result["status"], result["vertices"], result["cells"], flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inventory", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--geometry", type=Path, required=True)
    parser.add_argument("--marking", type=Path, required=True)
    parser.add_argument(
        "--eigen", type=Path, default=Path("/opt/homebrew/include/eigen3")
    )
    parser.add_argument("--controls", action="store_true")
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--trials", type=int, choices=range(1, 6), default=4)
    parser.add_argument("--focus", type=int, default=650000)
    parser.add_argument("--rounds", type=int, choices=range(1, 8), default=3)
    run(parser.parse_args())
