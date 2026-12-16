"""Independent verification of the mixed interior edge and face subdivision."""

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
from h12probe import CASES, SOURCES, checked, inputs, pattern, require, sha, source_info
from h12select import ptr
from verify_plan import (
    check_incidence,
    decimals,
    exact_points,
    quality,
    topology,
    validate_arrays,
)


def face_incidence(cells, faces, out):
    lib = out / "altverify.dylib"
    subprocess.run(
        [
            "clang++",
            "-std=c++20",
            "-O3",
            *(["-dynamiclib"] if sys.platform == "darwin" else ["-shared", "-fPIC"]),
            str(SOURCES / "altverify.cpp"),
            "-o",
            str(lib),
        ],
        check=True,
    )
    fn = ct.CDLL(str(lib.resolve())).count_faces
    fn.argtypes = [ct.c_int, ct.c_int, ct.c_void_p, ct.c_void_p]
    require(
        cells.dtype == np.int32
        and faces.dtype == np.int64
        and cells.shape[1] == 4
        and faces.shape[1] == 3
        and fn(len(cells), len(faces), *ptr(cells, faces)) == 0,
        "Incorrect or duplicate face incidence",
    )


def exact_faces(vertices, faces, num, points):
    require(
        np.isfinite(points).all() and (num > 0).all(), "Noninterior face coordinates"
    )
    for xyz, coeffs, new in zip(
        vertices[faces].tolist(), num.tolist(), points.tolist(), strict=True
    ):
        for axis, x in zip(zip(*xyz), new, strict=True):
            a, b, c = [v.as_integer_ratio() for v in axis]
            n, d = x.as_integer_ratio()
            scale = max(d, a[1], b[1], c[1])
            require(
                sum(m * v * (scale // den) for m, (v, den) in zip(coeffs, (a, b, c)))
                == sum(coeffs) * n * (scale // d),
                "Inexact barycentric face point",
            )


def partition(cells, parents, children, faces, offset):
    # Prove each child is exactly its parent with one face corner replaced by
    # the new node. The project verifier also checks positive signed volume.
    apex = np.empty(len(parents), np.int64)
    for i in range(0, len(faces), 32768):
        n = min(32768, len(faces) - i)
        t = cells[parents[2 * i : 2 * (i + n)]].astype(np.int64)
        f = np.repeat(faces[i : i + n], 2, axis=0)
        same = t[:, :, None] == f[:, None, :]
        require((same.sum(1) == 1).all(), "Wrong face parent")
        apex[2 * i : 2 * (i + n)] = t[~same.any(2)]
        indices = np.repeat(np.arange(i + offset, i + offset + n), 2)
        for j in range(3):
            expected = np.where(same[:, :, j], indices[:, None], t)
            got = children[2 * i : 2 * (i + n), j]
            require(
                np.array_equal(np.sort(got, axis=1), np.sort(expected, axis=1)),
                "Bad face child",
            )
    require(np.all(apex[::2] != apex[1::2]), "Identical opposite vertices")
    return apex


def run(level, geometry, marking, out):
    start = time.monotonic()
    info, pin, assembly, lower = source_info(marking, level)
    frames, cells, free, protected, w, marker = inputs(geometry, marking, level)
    del w
    require(marker == pin, "Marking changed")
    count, nodes = len(cells), len(free)
    digest = sha(out / "plan.npz")
    with np.load(checked(out / "plan.npz", digest)) as z:
        p = {k: z[k] for k in z.files}
    faces, ratio, parents, children = (
        p["faces"],
        p["face_numerators"],
        p["parents"],
        p["children"],
    )
    e, f = len(p["edges"]), len(faces)
    P = len(parents)
    q = P - 2 * f
    require(q > 0 and f > 0 and e > 0, "Empty star family")
    for k, shape in {
        "faces": (f, 3),
        "face_numerators": (f, 3),
        "parents": (P,),
        "appended_parents": (q + 4 * f,),
        "children": (2 * q + 6 * f, 4),
        "points": (e + f, 3),
        "serialized_points": (e + f, 3),
    }.items():
        require(
            p[k].shape == shape
            and p[k].dtype == (np.float64 if k.endswith("points") else np.int64),
            "Malformed " + k,
        )
    require(
        faces.min() >= 0
        and faces.max() < nodes
        and np.all(np.diff(faces) > 0)
        and ratio.min() > 0
        and parents.min() >= 0
        and parents.max() < count
        and len(np.unique(parents)) == P
        and not np.isin(protected, parents).any(),
        "Invalid, duplicate or protected cell",
    )
    require(
        np.array_equal(
            p["appended_parents"], np.r_[parents[:q], np.repeat(parents[q:], 2)]
        ),
        "Wrong appended child map",
    )
    edge = {k: p[k] for k in ("edges", "offsets", "numerators", "denominators")}
    edge.update(
        parents=parents[:q],
        points=p["points"][:e],
        serialized_points=p["serialized_points"][:e],
        children=np.stack([children[:q], children[P : P + q]], axis=1).reshape(-1, 4),
    )
    keys = validate_arrays(edge, nodes, count, protected)
    report = {
        "scope": f"H{level} to H{level + 1} mixed edge and face star verification",
        "plan_sha256": digest,
        "marking_sha256": pin,
        "source_assembly_sha256": assembly,
        "verifier_sha256": sha(Path(__file__)),
        "source_sha256": {
            s.name: sha(s)
            for s in [
                SOURCES / "altverify.cpp",
                SOURCES / "h12probe.py",
                SOURCES / "verify_plan.py",
            ]
        },
        "stars": e + f,
        "edge_stars": e,
        "face_stars": f,
        "split_parents": P,
        "vertices": nodes + e + f,
        "cells": count + q + 4 * f,
        "mass_limit": None,
        "convergence_claimed": False,
        "indicators": {},
    }
    for case in CASES:
        src = info["vectors"][case]
        a = np.load(
            checked(marking / (case + "-indicator.npy"), src["npy_sha256"]),
            mmap_mode="r",
        )
        total = math.fsum(a)
        covered = math.fsum(a[parents])
        require(total == src["total"] and 2 * covered >= total, "Insufficient " + case)
        report["indicators"][case] = {
            "total": total,
            "selected": covered,
            "fraction": covered / total,
            "half_reached": True,
        }
    print(report["indicators"], flush=True)
    face_children = np.concatenate(
        (children[q:P, None], children[P + q :].reshape(-1, 2, 4)), axis=1
    )
    apex = partition(cells, parents[q:], face_children, faces, nodes + e)
    face_incidence(cells, faces, out)
    topology(cells, nodes, edge)
    print("Local partitions and full face incidence verified", flush=True)
    # Each face insertion adds one diagonal and links to its three corners
    # plus two distinct apices. Original edges all remain intact.
    base = lower + f + int(free[apex].sum()) + int(free[faces].sum())
    graph = pattern(cells, free, edge["edges"], edge["parents"], edge["offsets"], base)
    graph["free_nodes"] += f
    scalar = 9 * (2 * graph["lower_blocks"] - graph["free_nodes"])
    graph["symmetric_full_scalar_pattern"] = scalar
    graph["symmetric_full_scalar_pattern_fits_int32"] = scalar < 2**31
    require(scalar < 2**31, "Int32 symbolic graph overflow")
    report["graph"] = graph
    print(graph, flush=True)
    del face_children, apex
    with ThreadPoolExecutor(max_workers=3) as pool:
        edgecheck = pool.submit(check_incidence, cells, keys, edge["offsets"], nodes)
        pending = {}
        for name, v, pts in zip(
            ("original", "serialized"), frames, [p["points"], p["serialized_points"]]
        ):
            pending[name] = pool.submit(quality, v, pts, children)
            exact_points(
                v, edge["edges"], edge["numerators"], edge["denominators"], pts[:e]
            )
            exact_faces(v, faces, ratio, pts[e:])
        report["max_serialized_decimal_width"] = decimals(p["serialized_points"])
        for name, task in pending.items():
            report[name] = task.result()
            print(name, report[name], flush=True)
        edgecheck.result()
    require(
        sha(out / "plan.npz") == digest and sha(marking / "result.json") == pin,
        "Inputs changed",
    )
    report.update(
        status="plan_verified_for_assembly",
        protected_untouched=len(protected),
        elapsed_seconds=time.monotonic() - start,
    )
    with (out / "verification.json").open("x") as stream:
        json.dump(report, stream, indent=2, allow_nan=False)
        stream.write("\n")
    print(report["status"], flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("work", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--level", type=int, required=True)
    args = parser.parse_args()
    run(
        args.level,
        args.work / f"geo{args.level}",
        args.work / f"jumps-h{args.level}-1",
        args.out,
    )
