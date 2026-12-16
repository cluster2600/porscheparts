"""Four-thread local candidate selection on the complete source edge inventory."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from itertools import islice
import json
import math
from pathlib import Path
import resource
import time
from h12probe import SOURCES, CASES, source_info, PROTECTED, inputs, require, checked, sha
from repack import compile_helper, screen
import numpy as np


def run(args):
    start = time.monotonic()
    out = args.output
    out.mkdir(mode=0o700)
    native = compile_helper(out, args.eigen)
    frames, cells, free, protected, weights, pin = inputs(args.geometry, args.marking, args.level)
    _, meta_pin, assembly, lower = source_info(args.marking, args.level)
    require(meta_pin == pin, "Marking changed during load")
    report = json.loads((args.domain / "result.json").read_text())
    require(
        report["domain"] == f"complete_H{args.level}_all_rational_upper"
        and report["source_assembly_sha256"] == assembly
        and report["protected_sha256"] == PROTECTED
        and report["union_seed_cells"] == len(cells)
        and report["lower_blocks"] == lower
        and report["marking_sha256"] == pin,
        "Domain mismatch",
    )
    with np.load(checked(args.domain / "inventory.npz", report["inventory_sha256"])) as inv:
        edges, offsets, parents, prior = (
            inv[k] for k in ("edges", "offsets", "parents", "fractions")
        )
    delta = np.diff(offsets)
    require(
        edges.dtype == parents.dtype == prior.dtype == np.int32
        and offsets.dtype == np.int64
        and prior.shape == edges.shape == (report["eligible_edges"], 2)
        and edges.min() >= 0
        and edges.max() < len(free)
        and parents.min() >= 0
        and parents.max() < len(cells)
        and offsets[0] == 0
        and len(delta) == len(edges)
        and len(parents) == offsets[-1]
        and delta.min() >= 3
        and len(parents) < 2**31,
        "Malformed edges",
    )
    answer = np.zeros_like(prior)
    chunk = 32768

    def batch(i):
        stop = min(i + chunk, len(edges))
        t = edges[i:stop]
        p = parents[offsets[i] : offsets[stop]]
        o = (offsets[i : stop + 1] - offsets[i]).astype(np.int32)
        ids, fs = screen(native, cells, frames, t, o, p)
        ok = ids >= 0
        answer[i:stop][ok] = fs[ids[ok]]
        # The earlier relaxed scan also found some positions outside the
        # 207 fractions. Reapply the original screen, including decimal width.
        extra = np.flatnonzero((~ok) & (prior[i:stop, 0] > 0))
        for j in extra:
            status = native.fractions(
                cells,
                *frames,
                t[j : j + 1],
                o[j : j + 2],
                p,
                1,
                prior[i + j : i + j + 1],
                1,
                ids[j : j + 1],
            )
            require(status == 0, "Unsupported coordinate range")
            if ids[j] >= 0:
                answer[i + j] = prior[i + j]
        return int(ok.sum()), int((ids >= 0).sum())

    base = total = 0
    tasks = iter(range(0, len(edges), chunk))
    with ThreadPoolExecutor(max_workers=4) as pool:
        while group := list(islice(tasks, 24)):
            for a, b in pool.map(batch, group):
                base += a
                total += b
            print(
                "Screened",
                min(group[-1] + chunk, len(edges)),
                "standard",
                base,
                "total",
                total,
                flush=True,
            )
    valid = answer[:, 0] > 0
    require(int(valid.sum()) == total, "Incorrect candidate count")
    selected = parents[np.repeat(valid, delta)]
    mask = np.zeros(len(cells), bool)
    mask[selected] = True
    require(not mask[protected].any(), "Protected cells touched")
    path = out / "inventory.npz"
    with path.open("xb") as f:
        np.savez(
            f,
            edges=edges[valid],
            fractions=answer[valid],
            parents=selected,
            offsets=np.r_[0, np.cumsum(delta[valid])],
            seeds=np.arange(len(cells), dtype=np.int32),
        )
    result = dict(
        status=f"H{args.level + 1}_domain_probe_only",
        domain=f"H{args.level}_full_screened_witnesses",
        scope=f"207 finite choices on all possible H{args.level} edge stars plus rechecked extra rational witnesses. No universal rational bound or approved mesh.",
        source_assembly_sha256=assembly,
        protected_sha256=PROTECTED,
        marking_sha256=pin,
        input_inventory_sha256=report["inventory_sha256"],
        inventory_sha256=sha(path),
        source_sha256={
            p.name: sha(p)
            for p in (
                Path(__file__),
                SOURCES / "repack.py",
                SOURCES / "repack.cpp",
                SOURCES / "h12probe.py",
            )
        },
        union_seed_cells=len(cells),
        eligible_edges=total,
        standard_witnesses=base,
        additional_witnesses=total - base,
        full_no_budget_upper={name: math.fsum(weights[mask, j]) for j, name in enumerate(CASES)},
        elapsed_seconds=time.monotonic() - start,
        peak_rss_macos_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
    )
    with (out / "result.json").open("x") as f:
        json.dump(result, f, indent=2, allow_nan=False)
        f.write("\n")
    print(result)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("marking", type=Path)
    parser.add_argument("domain", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument(
        "--level", type=int, default=11, help="Solved source level (e.g. 12 for H12 to H13)"
    )
    parser.add_argument("--geometry", type=Path, required=True)
    parser.add_argument("--eigen", type=Path, default=Path("/opt/homebrew/include/eigen3"))
    run(parser.parse_args())
