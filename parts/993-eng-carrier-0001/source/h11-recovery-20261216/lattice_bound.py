"""Tighten an existing carrier facebound sample with exact lattice exclusions.

    python -B lattice_bound.py WORK WORK/fbound14 NEW_DIR --level 14 --cap 4096

Use --altitude to intersect the HNF grid with integer lower bounds on each
barycentric coordinate, for both parents in both coordinate frames.
Only deterministic exclusions are added. The earlier numerical condition
screens retain their original scope. This never selects or admits a mesh.
"""

import argparse
import hashlib
import json
import math
import time
import zipfile
from pathlib import Path

import numpy as np
from h12probe import CASES, PROTECTED, SOURCES, checked, require, sha, source_info
from lattice import coeffs, hnf


def interior_count(g, r, b):
    """Count dual classes having a representative x,y>0 with x+y<1.

    Among g*b classes modulo Z² the kernels of x,y,x+y have sizes
    gcd(r,b), g, gcd(g-r,b). Any two kernels meet only at zero. Negation
    interchanges the two open triangles of the remaining classes.
    """
    return (g * b - math.gcd(r, b) - g - math.gcd(g - r, b) + 2) // 2


def interior(g, r, b):
    """Enumerate x,y as integer numerators with denominator g*b."""
    for j in range(1, b):
        y = j * g
        for x in range((-r * j) % b or b, g * b - y, b):
            yield x, y


def integer_axes(triangles):
    """Write each affine coordinate as (a + u*x + v*y)/s, s a power of two."""
    for tri in triangles.tolist():
        for axis in zip(*tri):
            values = [q.as_integer_ratio() for q in axis]
            s = max(d for _, d in values)
            a, b, c = [n * (s // d) for n, d in values]
            yield a, b - a, c - a, s


def binary64(n, d):
    """Exact for rational numbers within the finite convex hull of binary64."""
    if n == 0:
        return True
    f = math.gcd(n, d)
    n, d = abs(n) // f, d // f
    return not d & (d - 1) and d <= 1 << 1074 and (n // (n & -n)).bit_length() <= 53


def floor_sum(n, b, a, c):
    """Sum floor((a*j+c)/b) for j in range(n) by Euclidean reduction."""
    count = 0
    while True:
        q, a = divmod(a, b)
        t, c = divmod(c, b)
        count += q * (n * (n - 1) // 2) + t * n
        n, c = divmod(a * n + c, b)
        if not n:
            return count
        a, b = b, a


def clipped(g, r, b, lower):
    """Count lattice points in a closed subtriangle, scaled by d = g*b.

    y=j*g, x=i*b-r*j. Each admissible j has a closed real interval for i.
    Integer points in it are floor(upper) + floor(-lower) + 1.
    """
    h, x, y = lower
    u = g * b - h
    j = (y + g - 1) // g
    n = (u - x) // g - j + 1
    if n <= 0:
        return 0
    return n + floor_sum(n, b, r - g, u + (r - g) * j) + floor_sum(n, b, -r, -x - r * j)


def altitude(points, d, least):
    """Strengthen d times the minimum barycentric coordinates using integers.

    Each child keeps a triangle with edges U,V, fixed at the opposite apex.
    Map the equilateral base to [U,(2V-U)/sqrt(3)] in orthonormal axes.
    The larger Gram eigenvalue is at least L/6, rounding only a square root
    down. The transpose maps the target normal to a vector of norm child
    height / sqrt(2/3). This upper bounds the smallest singular value.
    Condition <= K therefore requires 9 K² det² lambda² >= L |U x V|²,
    where det is six times parent volume. Round d*lambda up exactly.
    """
    ratio = [v.as_integer_ratio() for row in points for v in row]
    scale = max(q for _, q in ratio)
    a = [v * (scale // q) for v, q in ratio]
    diff = [tuple(a[3 * i + j] - a[9 + j] for j in range(3)) for i in range(3)]

    def dot(x, y):
        return x[0] * y[0] + x[1] * y[1] + x[2] * y[2]

    for i, w in enumerate(diff):
        u, v = diff[(i + 1) % 3], diff[(i + 2) % 3]
        cross = (
            u[1] * v[2] - u[2] * v[1],
            u[2] * v[0] - u[0] * v[2],
            u[0] * v[1] - u[1] * v[0],
        )
        det = dot(cross, w)
        if det == 0:
            continue
        uu, vv, uv = dot(u, u), dot(v, v), dot(u, v)
        A = 3 * uu
        C = 4 * vv - 4 * uv + uu
        L = A + C + math.isqrt((A - C) ** 2 + 12 * (2 * uv - uu) ** 2)
        num = d * d * L * dot(cross, cross)
        den = 9 * 1000010**2 * det**2
        least[i] = max(least[i], math.isqrt((num - 1) // den) + 1)


def screen(frames, cap):
    """Return the new exclusion code, or zero to retain full credit."""
    triangles = frames[:, :3]
    try:
        g, r, b = hnf(coeffs(triangles))
    except OverflowError:
        return 0
    if not g:
        return 0
    if not interior_count(g, r, b):
        return -6
    d = g * b
    if d <= cap:
        axes = list(integer_axes(triangles))
        for x, y in interior(g, r, b):
            if all(binary64(a * d + u * x + v * y, s * d) for a, u, v, s in axes):
                break
        else:
            return -7
    if frames.shape[1] == 5:
        least = [1, 1, 1]
        for q in (
            frames[:1] if np.array_equal(frames[0], frames[1]) else frames
        ).tolist():
            altitude(q[:4], d, least)
            altitude(q[:3] + q[4:], d, least)
        if clipped(g, r, b, least) == 0:
            return -8
    return 0


def gather(stream, shape, dtype, ids, pin=None):
    """Stream a C-order NPY array without holding the full mesh in RAM."""
    fmt = np.lib.format
    require(fmt.read_magic(stream) == (1, 0), "Unexpected NPY version")
    size, fortran, kind = fmt.read_array_header_1_0(stream)
    require(size == shape and not fortran and kind == np.dtype(dtype), "Wrong layout")
    order = np.argsort(ids)
    sorted_ids = ids[order]
    require(sorted_ids[0] >= 0 and sorted_ids[-1] < size[0], "Invalid sampled index")
    result = np.empty((len(ids), *size[1:]), kind)
    digest = hashlib.sha256()
    step = 65536
    for lo in range(0, shape[0], step):
        n = min(step, shape[0] - lo)
        raw = stream.read(n * math.prod(shape[1:]) * kind.itemsize)
        if pin is not None:
            digest.update(raw)
        values = np.frombuffer(raw, kind).reshape(n, *shape[1:])
        i, j = sorted_ids.searchsorted([lo, lo + n])
        result[order[i:j]] = values[sorted_ids[i:j] - lo]
    require(
        not stream.read(1) and (pin is None or digest.hexdigest() == pin),
        "Changed payload",
    )
    return result


def refine(geo, mesh, seeds, status, cap, neighbor):
    focus = np.flatnonzero((status > 0).any(1))
    if not len(focus):
        return
    ids = seeds[focus]
    if neighbor is not None:
        adj = neighbor[status > 0]
        require(
            adj.dtype == np.int32
            and adj.min() >= 0
            and adj.max() < mesh["element_count"],
            "Invalid neighbor",
        )
        ids = np.concatenate([ids, adj])
    with (geo / "decoded/cells.npy").open("rb") as stream:
        cells = gather(
            stream,
            (mesh["element_count"], 4),
            "<i8",
            ids,
            mesh["connectivity_i8_bytes_sha256"],
        )
    vertices, lookup = np.unique(cells.ravel(), return_inverse=True)
    cells = lookup.reshape(cells.shape)
    shape = (mesh["vertex_count"], 3)
    with (geo / "decoded/vertices.npy").open("rb") as stream:
        serialized = gather(
            stream, shape, "<f8", vertices, mesh["serialized_vertex_bytes_sha256"]
        )
    with (
        zipfile.ZipFile(
            checked(geo / "volume.npz", mesh["source_volume_sha256_provenance_only"])
        ) as archive,
        archive.open("vertices.npy") as stream,
    ):
        original = gather(stream, shape, "<f8", vertices)
    require(
        np.isfinite(original).all() and np.isfinite(serialized).all(),
        "Nonfinite coordinate",
    )
    cursor = len(focus)
    for lo in range(0, len(focus), 4096):
        rows = focus[lo : lo + 4096]
        i, j = np.where(status[rows] > 0)
        idx = cells[lo + i[:, None], j[:, None] ^ np.arange(1, 4)]
        if neighbor is not None:
            opposite = cells[cursor : cursor + len(i)]
            cursor += len(i)
            mask = ~(opposite[:, :, None] == idx[:, None, :]).any(axis=2)
            require((mask.sum(1) == 1).all(), "Missing face in adjacent cell")
            other = opposite[mask]
            require((other != cells[lo + i, j]).all(), "Duplicate adjacent cell")
            idx = np.column_stack((idx, cells[lo + i, j], other))
        triangles = np.stack([original[idx], serialized[idx]], axis=1)
        for seed, face, tri in zip(rows[i], j, triangles, strict=True):
            code = screen(tri, cap)
            if code:
                status[seed, face] = code


def run(args):
    start = time.monotonic()
    level = args.level
    marking = args.work / f"jumps-h{level}-1"
    info, pin, assembly, _ = source_info(marking, level)
    receipt = args.bound / "result.json"
    digest = sha(receipt)
    meta = json.loads(checked(receipt, digest).read_text())
    require(
        meta["status"] == "mixed_numerical_domain_probe_only"
        and meta["level"] == level
        and meta["marking_sha256"] == pin
        and meta["source_assembly_sha256"] == assembly
        and meta["protected_sha256"] == PROTECTED,
        "Mismatched face bound",
    )
    geo = args.work / f"geo{level}"
    report = json.loads(checked(geo / "assembly.json", assembly).read_text())
    mesh = info["mesh"]
    require(
        report["status"] == "both_frames_and_complete_deck_verified"
        and report["contract"] == mesh
        and report["frames"]["original"]["archive_sha256"]
        == mesh["source_volume_sha256_provenance_only"],
        "Wrong mesh",
    )
    protected = np.load(checked(args.work / "protected.npy", PROTECTED))
    with np.load(checked(args.bound / "sample.npz", meta["sample_sha256"])) as sample:
        seeds, status = sample["seeds"], sample["status"]
        neighbor = sample["neighbor"] if args.altitude else None
    n = meta["seed_count"]
    require(
        0 < n <= min(info["cells"], 6000000)
        and seeds.dtype == np.int32
        and seeds.shape == (n,)
        and len(np.unique(seeds)) == n
        and seeds.min() >= 0
        and seeds.max() < info["cells"]
        and not np.isin(protected, seeds).any()
        and status.dtype == np.int8
        and status.shape == (n, 4)
        and np.isin(status, [-5, -4, -3, -2, -1, 1, 2]).all(),
        "Invalid sample",
    )
    previous = (status > 0).any(1)
    # A positive in the earlier relaxed numerical screen is not an
    # exact witness. Here both unshifted frames are always checked.
    small = status == 1
    require(int((~previous).sum()) == meta["seeds_excluded"], "Wrong exclusions")
    refine(geo, mesh, seeds, status, args.cap, neighbor)
    new = previous & (status < 0).all(1)
    ids = np.concatenate([seeds, protected])
    coverage = {}
    for name in CASES:
        row = info["vectors"][name]
        with checked(marking / f"{name}-indicator.npy", row["npy_sha256"]).open(
            "rb"
        ) as stream:
            values = gather(stream, (info["cells"],), "<f8", ids)
        total = row["total"]
        require(
            total > 0 and np.isfinite(values).all() and (values >= 0).all(),
            "Invalid indicators",
        )
        prior = meta["coverage"][name]
        old = math.fsum(values[:n][~previous]) / total
        require(
            abs(old - prior["face_seed_excluded"]) < 1.0e-12,
            "Inconsistent excluded mass",
        )
        loss = math.fsum(values[:n][new]) / total
        # All unsampled unprotected cells are still fully credited.
        upper = min(
            1.0,
            1.0
            - math.fsum(values[np.r_[~previous | new, np.ones(len(protected), bool)]])
            / total
            + 1.0e-12,
        )
        require(
            abs(upper + loss - prior["optimistic_upper"]) < 3.0e-12,
            "Inconsistent upper",
        )
        coverage[name] = {
            "input_upper": prior["optimistic_upper"],
            "additional_excluded": loss,
            "optimistic_upper": upper,
            "below_half": upper < 0.5,
        }
    require(
        sha(receipt) == digest and sha(marking / "result.json") == pin, "Input changed"
    )
    args.output.mkdir(mode=0o700)
    path = args.output / "exclusions.npz"
    with path.open("xb") as stream:
        np.savez(stream, seeds=seeds, status=status)
    data = {
        "level": level,
        "status": "mixed_numerical_upper_with_exact_lattice_exclusions",
        "bound_sha256": digest,
        "sample_sha256": meta["sample_sha256"],
        "marking_sha256": pin,
        "source_assembly_sha256": assembly,
        "protected_sha256": PROTECTED,
        "exclusions_sha256": sha(path),
        "index_cap": args.cap,
        "seed_count": n,
        "additional_excluded_seeds": int(new.sum()),
        "no_interior_faces": int((status == -6).sum()),
        "no_binary64_faces": int((status == -7).sum()),
        "altitude_condition_guard": 1000010 if args.altitude else None,
        "no_altitude_lattice_faces": int((status == -8).sum()),
        "relaxed_small_positives_excluded": int((small & (status < 0)).sum()),
        "coverage": coverage,
        "sources": {
            name: sha(SOURCES / name)
            for name in [
                "lattice_bound.py",
                "lattice.py",
                "h12probe.py",
                "verify_plan.py",
            ]
        },
        "elapsed": time.monotonic() - start,
        "scope": "Exact rank-two lattice exclusions added to the numerical facebound screen. All unresolved and unsampled unprotected cells retain credit. Only disjoint edge and interior triangular face stars are considered.",
    }
    with (args.output / "result.json").open("x") as stream:
        json.dump(data, stream, indent=2, allow_nan=False)
        stream.write("\n")
    print(data)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("work", "bound", "output"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--level", type=int, required=True)
    parser.add_argument("--cap", type=int, default=4096)
    parser.add_argument("--altitude", action="store_true")
    args = parser.parse_args()
    require(0 <= args.cap <= 65536, "Invalid index cap")
    run(args)
