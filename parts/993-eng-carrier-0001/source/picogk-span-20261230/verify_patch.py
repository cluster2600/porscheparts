"""Replay isolated midpoint collapses after independent surface.cpp audits.

A triangle maps via its barycentric coordinates to the triangle of the
mapped corners. Each removed face maps to an edge on the output surface.
Thus the largest corner motion bounds continuous surface distance both ways.
"""

import argparse
from collections import Counter
from fractions import Fraction
import hashlib
import json
import math
from pathlib import Path
import struct

import numpy as np

BATCH = 100_000


def read(path):
    with path.open("rb") as stream:
        header = stream.read(84)
        if len(header) != 84:
            raise ValueError("Missing binary STL header")
        count = struct.unpack_from("<I", header, 80)[0]
        if not count or path.stat().st_size != 84 + 50 * count:
            raise ValueError("Invalid binary STL size")
        stream.seek(0)
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    tri = np.memmap(path, mode="r", offset=84, dtype="(3,)<f4,(3,3)<f4,<u2")["f1"]
    if not np.isfinite(tri).all():
        raise ValueError("Nonfinite coordinates")
    return tri, digest


def map_endpoints(source, limit):
    if not math.isfinite(limit) or limit <= 0:
        raise ValueError("Expected positive finite threshold")
    partners = {}
    for start in range(0, len(source), BATCH):
        t = source[start : start + BATCH].astype(float)
        for i in range(3):
            a, b = t[:, i], t[:, (i + 1) % 3]
            small = np.sum((a - b) ** 2, axis=1) < limit ** 2
            for x, y in zip(a[small], b[small], strict=True):
                if tuple(x) in partners or np.array_equal(x, y):
                    raise ValueError("Expected isolated nondegenerate edges")
                partners[tuple(x)] = tuple(y)
    if not partners or any(partners.get(y) != x for x, y in partners.items()):
        raise ValueError("Missing or unpaired short edges")
    mapped = {}
    for a, b in partners.items():
        mid = (np.array(a) + np.array(b)) * 0.5
        grid = np.ldexp(mid, 40)
        rounded = np.copysign(np.floor(abs(grid) + 0.5), grid)
        mapped[a] = tuple(np.ldexp(rounded, -40).astype(np.float32).astype(float))
    return mapped


def oriented(triangle):
    # Cyclic rotations preserve winding. A reflection does not.
    return min(tuple(np.roll(triangle, i, axis=0).flat) for i in range(3))


def verify(original, repaired, limit):
    source, source_hash = read(original)
    target, target_hash = read(repaired)
    moves = map_endpoints(source, limit)
    if len(target) != len(source) - len(moves):
        raise ValueError("Expected exactly two faces removed per collapse")

    # Fast path for millions of unchanged faces. CGAL may move a few faces
    # into vacant slots on compaction. Compare their full oriented multiset.
    delta = Counter()
    removed, changed = 0, 0
    segments, surviving = set(), set()
    for start in range(0, len(source), BATCH):
        t = source[start : start + BATCH].copy()
        touched = set()
        mask = np.isin(t[:, :, 0], np.array(list(moves))[:, 0])
        for i, j in zip(*np.nonzero(mask), strict=True):
            p = tuple(t[i, j])
            if p in moves:
                t[i, j] = moves[p]
                touched.add(i)
                changed += 1
        for i in touched:
            corners = frozenset(map(tuple, t[i]))
            if len(corners) == 2:
                removed += 1
                segments.add(corners)
            elif len(corners) == 3:
                for j in range(3):
                    surviving.add(frozenset((tuple(t[i, j - 1]), tuple(t[i, j]))))
            else:
                raise ValueError("Triangle collapsed to a point")
        other = target[start : start + BATCH]
        n = len(other)
        matches = np.zeros(n, dtype=bool)
        for offset in (1, 0, 2):
            matches |= np.all(np.roll(t[:n], offset, axis=1) == other, axis=(1, 2))
            if matches.all():
                break
        mismatch = np.flatnonzero(~matches)
        for i in [*mismatch, *range(n, len(t))]:
            if len(set(map(tuple, t[i]))) == 3:
                delta[oriented(t[i])] += 1
            if i < n:
                delta[oriented(other[i])] -= 1
    if removed != len(moves) or any(delta.values()) or not segments <= surviving:
        raise ValueError("Oriented faces or collapsed edge coverage differ")

    squared = max(
        sum((Fraction(float(x)) - Fraction(float(y))) ** 2
            for x, y in zip(a, b, strict=True))
        for a, b in moves.items()
    )
    bound = math.sqrt(float(squared))
    if Fraction(bound) ** 2 < squared:
        bound = math.nextafter(bound, math.inf)
    if Fraction(bound) ** 2 < squared:
        raise ValueError("Unable to bound displacement")
    return {
        "source_sha256": source_hash,
        "target_sha256": target_hash,
        "collapse_below_mm": limit,
        "collapsed_edges": len(moves) // 2,
        "removed_faces": removed,
        "affected_corners": changed,
        "oriented_triangle_multiset_matches": True,
        "collapsed_segments_on_surviving_edges": True,
        "exact_max_squared_motion_mm2": str(squared),
        "continuous_hausdorff_upper_bound_mm": bound,
        "vertex_map_mm": [[list(a), list(b)] for a, b in sorted(moves.items())],
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("target", type=Path)
    parser.add_argument("collapse_below_mm", type=float)
    parser.add_argument("output_json", type=Path)
    args = parser.parse_args()
    result = verify(args.source, args.target, args.collapse_below_mm)
    with args.output_json.open("x") as out:
        json.dump(result, out, indent=2, allow_nan=False)
        out.write("\n")
