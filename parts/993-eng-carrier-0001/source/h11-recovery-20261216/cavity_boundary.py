"""Necessary face-pairing check for two local H14 remeshing problems.

Take the complete tetrahedral neighborhoods of the six listed vertices.
Allow all combinations of existing vertices, even those that would overlap.
Keep every uncertain shape. A surviving set is not a mesh.
"""

import argparse
import hashlib
from collections import defaultdict
from itertools import combinations
import json
import math
from pathlib import Path

import numpy as np
from condition_bound import LIMIT, cross, diff, dot, impossible, integer_points
from h12probe import SOURCES, checked, require, sha, source_info
from lattice_bound import gather


def boundary(tets):
    counts = defaultdict(int)
    for row in tets:
        for j in range(4):
            tri = row[:j] + row[j + 1 :]
            inversions = sum(a > b for a, b in combinations(tri, 2))
            counts[tuple(sorted(tri))] += (-1) ** (j + inversions)
    return {f: s for f, s in counts.items() if s}


def candidates(vertices, xyz):
    pts = dict(zip(vertices, integer_points(xyz), strict=True))
    output = []
    for tet in combinations(vertices, 4):
        a, b, c, d = points = [pts[i] for i in tet]
        volume = dot(diff(b, a), cross(diff(c, a), diff(d, a)))
        if not volume or impossible([points] * 3):
            continue
        i, j, k, l = tet
        output.append(tet if volume > 0 else (i, k, j, l))
    return output


def incidence(rows):
    graph = defaultdict(lambda: (set(), set()))
    for i, row in enumerate(rows):
        for face, sign in boundary([row]).items():
            graph[face][int(sign > 0)].add(i)
    return graph


def prune(graph, target, active):
    """Remove impossible signs, then sides that cannot be paired internally."""
    active = set(active)
    while True:
        before = len(active)
        for f, (neg, pos) in graph.items():
            sign = target.get(f, 0)
            if sign == 1 or (not sign and not active.intersection(pos)):
                active.difference_update(neg)
            if sign == -1 or (not sign and not active.intersection(neg)):
                active.difference_update(pos)
        if len(active) == before:
            break
    missing = sum(
        f not in graph or not active.intersection(graph[f][int(s > 0)])
        for f, s in target.items()
    )
    return {"surviving_candidates": len(active), "missing_boundary_faces": missing}


def inspect(geo, mesh, cells, centers, ids):
    local = cells[np.isin(cells, centers).any(1)]
    vertices = np.unique(local)
    require(5 <= len(vertices) <= 40, "Unexpected neighborhood")
    target = boundary(local.tolist())
    require(
        all(abs(i) == 1 for i in target.values())
        and set(centers).isdisjoint({x for f in target for x in f}),
        "Open neighborhood",
    )
    with (geo / "decoded/vertices.npy").open("rb") as stream:
        xyz = gather(
            stream,
            (mesh["vertex_count"], 3),
            "<f8",
            vertices,
            mesh["serialized_vertex_bytes_sha256"],
        )
    pool = candidates(vertices.tolist(), xyz)
    graph = incidence(pool)
    keys = {tuple(sorted(row)): i for i, row in enumerate(pool)}
    baseline = {keys[tuple(sorted(row))] for row in local.tolist()}
    check = prune(graph, target, baseline)
    require(
        check["surviving_candidates"] == len(local)
        and not check["missing_boundary_faces"],
        "Original mesh lost",
    )
    scope = set(range(len(pool)))
    bans = {}
    for i in ids:
        removed = keys[tuple(sorted(cells[i].tolist()))]
        require(removed in baseline, "Target outside neighborhood")
        bans[str(i)] = prune(graph, target, scope - {removed})
    return {
        "centers_zero_based": centers,
        "old_cells": len(local),
        "vertices": len(vertices),
        "tetrahedra_examined": math.comb(len(vertices), 4),
        "after_exact_volume_and_condition": len(pool),
        "boundary_faces": len(target),
        "original": check,
        "unrestricted": prune(graph, target, scope),
        "without_individual_cell": bans,
    }


def run(a):
    info, pin, assembly, _ = source_info(a.work / "jumps-h14-1", 14)
    mesh = info["mesh"]
    geo = a.work / "geo14"
    require(
        json.loads(checked(geo / "assembly.json", assembly).read_text())["contract"]
        == mesh,
        "Wrong H14",
    )
    swaps = json.loads(checked(a.swaps, a.swaps_sha256).read_text())
    require(swaps["marking_sha256"] == pin, "Source changed")
    names = [p["zero_based_parents"] for p in swaps["largest_pairs"][:2]]
    cells = np.load(geo / "decoded/cells.npy", mmap_mode="r")
    require(
        cells.dtype == np.dtype("<i8")
        and cells.shape == (mesh["element_count"], 4)
        and hashlib.sha256(cells).hexdigest() == mesh["connectivity_i8_bytes_sha256"],
        "Connectivity changed",
    )
    center_sets = [[4788173, 4793223, 4881981], [4793225, 4881982, 5039933]]
    groups = [
        inspect(geo, mesh, cells, centers, ids)
        for centers, ids in zip(center_sets, names, strict=True)
    ]
    data = {
        "scope": "H14 serialized geometry. Fixed oriented cavity boundary, existing vertices only, no coordinate movement. Missing faces exclude a replacement. Surviving candidates alone do not prove feasibility.",
        "marking_sha256": pin,
        "source_assembly_sha256": assembly,
        "swaps_sha256": a.swaps_sha256,
        "sources": {
            name: sha(SOURCES / name)
            for name in (
                "cavity_boundary.py",
                "condition_bound.py",
                "lattice_bound.py",
                "h12probe.py",
            )
        },
        "condition_guard": LIMIT,
        "groups": groups,
    }
    with a.output.open("x") as stream:
        json.dump(data, stream, indent=2, allow_nan=False)
        stream.write("\n")
    print(groups)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("work", "swaps", "output"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--swaps-sha256", required=True)
    run(parser.parse_args())
