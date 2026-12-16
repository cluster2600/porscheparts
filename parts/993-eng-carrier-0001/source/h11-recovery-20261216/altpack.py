"""Generate a disjoint set of face and edge stars. Verification is independent."""

import argparse
import json
import time
from pathlib import Path

import numpy as np
from h12probe import PROTECTED, SOURCES, checked, inputs, require, sha, source_info
from h12select import materialize
from levelpack import build, solve, test


def choose(folder, pin, w, meta, frames, cells, protected, args):
    case_marks = np.zeros(len(cells), bool)
    with np.load(
        checked(args.inventory / "inventory.npz", meta["inventory_sha256"])
    ) as z:
        parents, offsets, edges, ab = (
            z[k] for k in ["parents", "offsets", "edges", "fractions"]
        )
    require(
        offsets.shape == (len(edges) + 1,)
        and len(edges) == meta["eligible_edges"]
        and ab.shape == edges.shape == (len(edges), 2)
        and offsets[0] == 0
        and np.diff(offsets).min() >= 3
        and offsets[-1] == len(parents) < 2**31
        and parents.ndim == 1
        and parents.min() >= 0
        and parents.max() < len(cells)
        and edges.min() >= 0
        and edges.max() < len(frames[0])
        and np.all(offsets >= 0)
        and np.all(offsets <= len(parents))
        and ab.min() > 0
        and np.all(ab[:, 0] < ab[:, 1]),
        "Malformed edge inventory",
    )
    case_marks[parents] = True
    require(not case_marks[protected].any(), "Protected parent touched")
    faces = []
    xyz = []
    ratios = []
    pins = {}
    for d in args.probe:
        entry = json.loads((d / "result.json").read_text())
        require(
            entry["marking_sha256"] == pin and entry["level"] == args.level,
            "Wrong face source",
        )
        with np.load(checked(d / "probe.npz", entry["probe_sha256"])) as z:
            rows = z["rows"]
            faces.append(rows[:, :5])
            xyz.append(z["points"])
            ratios.append(z["ratios"][rows[:, 5]])
            pins[d.name] = entry["probe_sha256"]
    rows = np.concatenate(faces)
    coords = np.concatenate(xyz)
    bary = np.concatenate(ratios)
    require(
        rows.shape == (len(bary), 5) and coords.shape == (len(bary), 6), "Bad faces"
    )
    require(
        rows.dtype == np.int32
        and rows.min() >= 0
        and rows[:, :2].max() < len(cells)
        and rows[:, 2:].max() < len(frames[0])
        and bary.shape == (len(rows), 3)
        and bary.min() > 0,
        "Face index or barycentric range",
    )
    face_cost = np.where(case_marks[rows[:, :2]], 0.0, 1.0)
    face_score = (
        (w[:, 0] * args.gravity + w[:, 1] * (1 - args.gravity))[rows[:, :2]] * face_cost
    ).sum(1)
    taken = np.zeros(len(cells), bool)
    taken[protected] = True
    picked = []
    for i in np.argsort(-face_score, kind="stable"):
        if face_score[i] < args.price * (4 + args.node):
            break
        a, b = rows[i, :2]
        if not taken[a] and not taken[b]:
            taken[a] = taken[b] = True
            picked.append(i)
    taken[protected] = False
    picked = np.array(picked, dtype=np.int64)
    covered = w[taken].sum(0)
    print("Faces", len(picked), "coverage", covered, flush=True)
    skip = np.logical_or.reduceat(taken[parents], offsets[:-1]).astype(np.uint8)
    face_parents = rows[picked, :2].astype(np.int64).ravel()
    require(len(picked) > 0, "No usable face stars")
    require(covered.max() < 0.5, "Face allocation alone reaches one target")
    for q in range(5):
        native = args.native
        scale = 0.500010002 / (0.500010002 - covered)
        w *= scale
        ids, trace = solve(
            native,
            w,
            offsets,
            parents,
            skip,
            args.gravity,
            args.price * scale[0],
            args.node,
            args.focus,
            args.rounds,
        )
        w /= scale
        print("Edge stars", len(ids), trace[-1, 3:] / scale + covered, flush=True)
        require(trace[-1, 3:].min() >= 0.50001, "Could not satisfy marking")
        plan, bad = materialize(
            native, cells, frames, edges, offsets, parents, ab, ids, 4
        )
        if not len(bad):
            break
        skip[bad] = 1
    require(plan is not None, "Repeated shape refusal")
    doc = {
        "faces": rows[picked, 2:].astype(np.int64),
        "face_numerators": bary[picked].astype(np.int64),
        "face_parents": face_parents,
        "face_points": coords[picked, :3],
        "face_serialized": coords[picked, 3:],
    }
    with (folder / "draft.npz").open("xb") as f:
        np.savez(f, **plan, **doc)
    return {
        "pins": pins,
        "face_coverage": covered.tolist(),
        "history": trace.tolist(),
        "edges": len(ids),
        "faces": len(picked),
        "edge_parents": len(plan["parents"]),
        "new_nodes": len(picked) + len(ids),
        "new_cells": 4 * len(picked) + len(plan["parents"]),
        "draft_sha256": sha(folder / "draft.npz"),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("work", type=Path)
    parser.add_argument("folder", type=Path)
    parser.add_argument("probe", type=Path, nargs="+")
    parser.add_argument("--level", type=int, required=True)
    parser.add_argument(
        "--eigen", type=Path, default=Path("/opt/homebrew/include/eigen3")
    )
    parser.add_argument("--price", type=float, default=3.8e-9)
    parser.add_argument("--node", type=float, default=2.0)
    parser.add_argument("--rounds", type=int, default=3)
    parser.add_argument("--focus", type=int, default=4800000)
    parser.add_argument("--gravity", type=float, default=0.999)
    args = parser.parse_args()
    require(
        0 <= args.gravity <= 1
        and 0 <= args.price <= 1e-5
        and 0 <= args.node <= 1e3
        and 1 <= args.rounds <= 12
        and 0 < args.focus < 2**31,
        "Invalid options",
    )
    args.marking = args.work / f"jumps-h{args.level}-1"
    args.geometry = args.work / f"geo{args.level}"
    args.inventory = args.work / f"witness{args.level}"
    start = time.monotonic()
    args.folder.mkdir(mode=0o700)
    args.native = build(args.folder, args.eigen)
    test(args.native)
    info, pin, assembly, lower = source_info(args.marking, args.level)
    frames, cells, free, protected, w, mark = inputs(
        args.geometry, args.marking, args.level
    )
    meta = json.loads((args.inventory / "result.json").read_text())
    require(
        mark == pin == meta["marking_sha256"]
        and meta["domain"] == f"H{args.level}_full_screened_witnesses"
        and meta["source_assembly_sha256"] == assembly
        and meta["protected_sha256"] == PROTECTED,
        "Inventory mismatch",
    )
    msg = choose(args.folder, pin, w, meta, frames, cells, protected, args)
    msg.update(
        source_assembly_sha256=assembly,
        marking_sha256=pin,
        inventory_sha256=meta["inventory_sha256"],
        level=args.level,
        price=args.price,
        node=args.node,
        gravity=args.gravity,
        rounds=args.rounds,
        focus=args.focus,
        elapsed=time.monotonic() - start,
        sources={
            p: sha(SOURCES / p)
            for p in [
                "altpack.py",
                "levelpack.cpp",
                "levelpack.py",
                "h12select.py",
                "h12select.cpp",
                "h12probe.py",
            ]
        },
    )
    (args.folder / "draft.json").write_text(json.dumps(msg, indent=2, allow_nan=False))
    print(msg)
