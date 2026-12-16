"""Tighten the 993 carrier face ceiling by integer condition certificates.

    python -B condition_bound.py WORK FACE_BOUND LATTICE_BOUND NEW_DIR \
        --level 14 --seeds 128 --depth 14 --tiles 1024

Only the serialized frame is needed to disprove a face. Both frames must
pass for any admissible placement. Optional --witness directories skip cells
already reached by constructive probes. They receive full optimistic credit.
"""

import argparse
import json
import math
import time
from pathlib import Path

import numpy as np
from h12probe import CASES, PROTECTED, SOURCES, checked, require, sha, source_info
from lattice import prior
from lattice_bound import gather

LIMIT = 1000010


def dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def diff(a, b):
    return tuple(x - y for x, y in zip(a, b))


def cross(a, b):
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


def direction(rows):
    u = max(rows, key=lambda q: dot(q, q))
    for _ in range(4):
        vec = [dot(u, q) for q in rows]
        u = tuple(sum(x * y for x, y in zip(vec, col)) for col in zip(*rows))
        k = max(0, max(map(abs, u)).bit_length() - 40)
        u = tuple(x >> k for x in u)
    return u


def support(rows):
    # M(c) rows are affine in insertion point c. Choose u by integer
    # power iteration, v = sum(M(c) u) over the corners. The signed
    # support v^T M(c) u is affine, and ||M|| >= support/(||u|| ||v||).
    mid = [tuple(sum(x) for x in zip(*r)) for r in zip(*rows)]
    u = direction(mid)
    v = [dot(u, q) for q in mid]
    scale = dot(u, u) * sum(x * x for x in v)
    lower = [sum(dot(u, q) * x for q, x in zip(matrix, v)) for matrix in rows]
    return lower, scale


def impossible(t):
    """Prove the regular-reference condition exceeds LIMIT over a closed tile.

    B has rows from the fixed apex to each of three face vertices. The
    variable row contains the insertion point. Normalized singular values
    are proportional to those of the six-edge matrix M. With J all ones,
    MᵀM = Bᵀ(4I-J)B and det(MᵀM) = 16 det(B)^2. Append the sum of the
    cofactor rows to cof(B) to get C. Then adj(MᵀM) = 4 CᵀC, whence
    kappa = ||M||₂ ||C||₂ / (2 |det(B)|). Both M and C are affine in
    the moving row. Positive projected lower bounds at all three corners
    hold throughout. Nonnegative quadratic Bernstein coefficients and
    strictly positive diagonals prove the strict inequality throughout.
    """
    mat = []
    co = []
    ds = []
    for p in t:
        a, b, c = [diff(q, p[3]) for q in p[:3]]
        rows = [a, b, c]
        cr = [cross(b, c), cross(c, a), cross(a, b)]
        rows.extend([diff(a, b), diff(b, c), diff(c, a)])
        cr.append(tuple(map(sum, zip(*cr))))
        mat.append(rows)
        co.append(cr)
        ds.append(dot(a, cr[0]))
    lower, u = support(mat)
    if min(lower) <= 0 or not u:
        return False
    h, v = support(co)
    if min(h) <= 0 or not v:
        return False
    # Interpolate the absolute determinant upwards by convexity.
    factor = 2 * LIMIT * (1 + math.isqrt(u * v))
    margin = [lower[i] * h[i] - factor * abs(ds[i]) for i in range(3)]
    if min(margin) <= 0:
        return False
    for i in range(3):
        j = (i + 1) % 3
        off = lower[i] * h[j] + lower[j] * h[i] - factor * (abs(ds[i]) + abs(ds[j]))
        if off < 0:
            return False
    return True


def integer_points(frame):
    q = [p.as_integer_ratio() for row in frame.tolist() for p in row]
    scale = max(d for _, d in q)
    a = [p * (scale // d) for p, d in q]
    return [tuple(a[i : i + 3]) for i in range(0, len(a), 3)]


def certify(frame, depth, limit):
    """Exclude all possible positions or return unknown on any budget exit.

    Multiply coordinates by 2**depth so all midpoints are exact. A tile is
    removed when any child in either incident parent fails everywhere.
    """
    p = integer_points(frame)
    h = 2**depth
    vertices = [tuple(x * h for x in row) for row in p]

    def mid(a, b):
        return tuple((x + y) // 2 for x, y in zip(a, b))

    stack = [(vertices[:3], 0)]
    nodes = 0
    order = [(k, j) for k in [3, 4] for j in range(3)]
    while stack and nodes < limit:
        tri, level = stack.pop()
        nodes += 1
        ok = False
        for k, j in order:
            t = [
                (vertices[(j + 1) % 3], vertices[(j + 2) % 3], v, vertices[k])
                for v in tri
            ]
            if impossible(t):
                ok = True
                order.remove((k, j))
                order.insert(0, (k, j))
                break
        if ok:
            continue
        if level == depth:
            return False, nodes
        a, b, c = tri
        x, y, z = mid(b, c), mid(a, c), mid(a, b)
        stack.extend(
            [(q, level + 1) for q in [(a, z, y), (b, z, x), (c, x, y), (x, y, z)]]
        )
    return not stack, nodes


def face_coordinates(geo, mesh, seeds, neighbor, rows, j):
    """Gather both tetrahedra and verify their common face."""
    ids = np.concatenate([seeds[rows], neighbor[rows, j]])
    with (geo / "decoded/cells.npy").open("rb") as stream:
        cells = gather(
            stream,
            (mesh["element_count"], 4),
            "<i8",
            ids,
            mesh["connectivity_i8_bytes_sha256"],
        )
    a, b = np.split(cells, 2)
    i = np.arange(len(j))
    faces = a[i[:, None], j[:, None] ^ np.arange(1, 4)]
    mask = ~(b[:, :, None] == faces[:, None, :]).any(2)
    require(
        (mask.sum(1) == 1).all() and np.all(a[i, j] != b[mask]),
        "Invalid adjacent cells",
    )
    index = np.column_stack((faces, a[i, j], b[mask]))
    with (geo / "decoded/vertices.npy").open("rb") as stream:
        xyz = gather(
            stream,
            (mesh["vertex_count"], 3),
            "<f8",
            index.ravel(),
            mesh["serialized_vertex_bytes_sha256"],
        )
    require(np.isfinite(xyz).all(), "Nonfinite mesh")
    return xyz.reshape(-1, 5, 3)


def run(args):
    start = time.monotonic()
    level = args.level
    marking = args.work / f"jumps-h{level}-1"
    info, pin, assembly, _ = source_info(marking, level)
    geo = args.work / f"geo{level}"
    mesh = info["mesh"]
    contract = json.loads(checked(geo / "assembly.json", assembly).read_text())
    require(
        contract["status"] == "both_frames_and_complete_deck_verified"
        and contract["contract"] == mesh,
        "Wrong source mesh",
    )
    receipt = args.lattice / "result.json"
    digest = sha(receipt)
    meta = json.loads(checked(receipt, digest).read_text())
    sample = json.loads(
        checked(args.faces / "result.json", meta["bound_sha256"]).read_text()
    )
    require(
        meta["status"] == "mixed_numerical_upper_with_exact_lattice_exclusions"
        and sample["status"] == "mixed_numerical_domain_probe_only"
        and meta["sample_sha256"] == sample["sample_sha256"]
        and all(
            x["level"] == level
            and x["marking_sha256"] == pin
            and x["source_assembly_sha256"] == assembly
            and x["protected_sha256"] == PROTECTED
            for x in (meta, sample)
        ),
        "Wrong bound",
    )
    with np.load(
        checked(args.lattice / "exclusions.npz", meta["exclusions_sha256"])
    ) as z:
        seeds, status = z["seeds"], z["status"]
    with np.load(checked(args.faces / "sample.npz", sample["sample_sha256"])) as z:
        require(np.array_equal(seeds, z["seeds"]), "Wrong seed order")
        neighbor = z["neighbor"]
    require(
        seeds.dtype == np.int32
        and seeds.shape == (meta["seed_count"],)
        and np.unique(seeds).size == len(seeds)
        and status.dtype == np.int8
        and neighbor.dtype == np.int32
        and status.shape == neighbor.shape == (len(seeds), 4)
        and np.isin(status, [-8, -7, -6, -5, -4, -3, -2, -1, 1, 2]).all(),
        "Bad sampled arrays",
    )
    protected = np.load(checked(args.work / "protected.npy", PROTECTED))
    require(not np.isin(seeds, protected).any(), "Protected seed")
    keep = (status > 0).any(1)
    known = np.zeros(info["cells"], bool)
    pins = []
    for directory in args.witness:
        rows, key = prior(directory, pin)
        require(
            rows[:, :2].min() >= 0 and rows[:, :2].max() < len(known), "Wrong witness"
        )
        known[rows[:, :2]] = True
        pins.append(key)
    possible = np.flatnonzero(keep & ~known[seeds])
    require(len(possible) > 0, "Nothing left to screen")
    vectors = {}
    ids = np.concatenate([seeds, protected])
    for name in CASES:
        row = info["vectors"][name]
        with checked(marking / f"{name}-indicator.npy", row["npy_sha256"]).open(
            "rb"
        ) as stream:
            values = gather(stream, (info["cells"],), "<f8", ids)
        require(
            row["total"] > 0 and np.isfinite(values).all() and (values >= 0).all(),
            "Invalid indicators",
        )
        vectors[name] = values
    order = np.argsort(-vectors["gravity"][possible], kind="stable")
    chosen = possible[order[: args.seeds]]
    q, j = np.where(status[chosen] > 0)
    rows = chosen[q]
    xyz = face_coordinates(geo, mesh, seeds, neighbor, rows, j)
    cache = {}
    for i, h, frame in zip(rows, j, xyz, strict=True):
        key = tuple(sorted((seeds[i], neighbor[i, h])))
        if key not in cache:
            cache[key] = certify(frame, args.depth, args.tiles)
        if cache[key][0]:
            status[i, h] = -9
    new = keep & (status < 0).all(1)
    coverage = {}
    for name, values in vectors.items():
        total = info["vectors"][name]["total"]
        loss = math.fsum(values[: len(seeds)][new]) / total
        upper = min(
            1.0,
            1.0
            - math.fsum(values[np.r_[~keep | new, np.ones(len(protected), bool)]])
            / total
            + 1.0e-12,
        )
        previous = meta["coverage"][name]["optimistic_upper"]
        require(abs(upper + loss - previous) < 3.0e-12, "Inconsistent ceiling")
        coverage[name] = {
            "input_upper": previous,
            "additional_excluded": loss,
            "optimistic_upper": upper,
            "below_half": upper < 0.5,
        }
    require(
        sha(receipt) == digest and sha(marking / "result.json") == pin,
        "Evidence changed",
    )
    args.output.mkdir(mode=0o700)
    path = args.output / "exclusions.npz"
    with path.open("xb") as stream:
        np.savez(stream, seeds=seeds, status=status)
    data = {
        "level": level,
        "status": "mixed_numerical_upper_with_exact_condition_exclusions",
        "lattice_sha256": digest,
        "bound_sha256": meta["bound_sha256"],
        "marking_sha256": pin,
        "source_assembly_sha256": assembly,
        "protected_sha256": PROTECTED,
        "exclusions_sha256": sha(path),
        "skipped_probe_sha256": pins,
        "condition_guard": LIMIT,
        "requested_seeds": args.seeds,
        "checked_seeds": len(chosen),
        "max_depth": args.depth,
        "max_tiles": args.tiles,
        "tested_pairs": len(cache),
        "excluded_pairs": sum(ok for ok, _ in cache.values()),
        "tested_tiles": sum(n for _, n in cache.values()),
        "additional_excluded_seeds": int(new.sum()),
        "coverage": coverage,
        "sources": {
            name: sha(SOURCES / name)
            for name in [
                "condition_bound.py",
                "lattice_bound.py",
                "lattice.py",
                "h12probe.py",
                "verify_plan.py",
            ]
        },
        "elapsed": time.monotonic() - start,
        "scope": "Exact integer normalized-condition exclusions for serialized face insertions added to the existing mixed numerical screen. All untested and unresolved positions retain credit.",
    }
    with (args.output / "result.json").open("x") as stream:
        json.dump(data, stream, indent=2, allow_nan=False)
        stream.write("\n")
    print(data)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("work", "faces", "lattice", "output"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--level", type=int, required=True)
    parser.add_argument("--seeds", type=int, default=128)
    parser.add_argument("--depth", type=int, default=14)
    parser.add_argument("--tiles", type=int, default=1024)
    parser.add_argument("--witness", type=Path, nargs="+", default=[])
    args = parser.parse_args()
    require(
        0 < args.seeds <= 100000 and 0 <= args.depth <= 32 and 0 < args.tiles <= 65536,
        "Invalid budget",
    )
    run(args)
