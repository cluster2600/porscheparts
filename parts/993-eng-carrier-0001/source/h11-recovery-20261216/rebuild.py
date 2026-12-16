"""Create private non-nested replacement patches for the 993 H11 or H14 mesh.

    PYTHONPATH=scripts python -B rebuild.py WORK NEW_DIR --level 11

Only the six interior nodes and two new points are movable. The boundary,
loaded and fixed nodes, and protected elements stay in place. The two new
baseline meshes require their own global checks and mechanical solutions.
"""

import argparse
import hashlib
import json
import math
import struct
from itertools import combinations
from pathlib import Path

from verify_plan import checked, quality, require, sha

# isort: split
import numpy as np
from assemble import decimal, positions
from cavity_boundary import boundary
from condition_bound import cross, diff, dot, integer_points
from h12probe import FIXED, PROTECTED
from scipy.optimize import minimize

ASSEMBLY = {
    11: "53921bd69d71fbf5326b1a0b723e68dd811a8e1ff455c969acc2e24d71ed4924",
    14: "e8c309b4ec734639e11f233a9bb8accfb57eaee64651fae8433d8289301cd089",
}
LOADS = {
    "gravity": "82dde29c03acfa1cf845ec37a0c9377b91278856d7018e5bd5c792f7448bb821",
    "combined": "43f67b644b843c2afa32570abfc5d7ae54dce35ab6d556e7a464acb394bf7a95",
}
# Zero-based interior centers, opposite split endpoint and target elements.
ZONES = [
    ([4788173, 4793223, 4881981], 1301289, [18698912, 18698913]),
    ([4793225, 4881982, 5039933], 2113971, [20083511, 20083512]),
]


def axes(a, b):
    """Face normals and edge cross-products for the separating-axis test."""
    for t in (a, b):
        for x, y, z in combinations(t, 3):
            yield cross(diff(y, x), diff(z, x))
    for x, y in combinations(a, 2):
        for u, v in combinations(b, 2):
            yield cross(diff(y, x), diff(v, u))


def separate(x, y):
    """Prove that any contact lies in the common simplex, using integers."""
    left, right = set(x), set(y)
    common = left & right
    require(len(common) < 4, "Duplicate tetrahedron")
    for n in axes(x, y):
        a = [dot(n, p) for p in x]
        b = [dot(n, p) for p in y]
        if min(a) > max(b) or min(b) > max(a):
            return True
        if min(a) == max(b):
            level = min(a)
        elif max(a) == min(b):
            level = max(a)
        else:
            continue
        # Contact must lie in each supporting plane. Its vertices are
        # restricted to the intersection of the exposed simplex faces.
        left.intersection_update(p for p, s in zip(x, a) if s == level)
        right.intersection_update(p for p, s in zip(y, b) if s == level)
        if left == common or right == common:
            return True
    return False


def determinants(tets):
    return [dot(diff(b, a), cross(diff(c, a), diff(d, a))) for a, b, c, d in tets]


def validate_patch(points, rows, old, before):
    """Check local geometry, including exact binary64 orientations and volume."""
    require(
        np.isfinite(points).all() and len(np.unique(points, axis=0)) == len(points),
        "Repeated or nonfinite coordinates",
    )
    require(np.array_equal(points[4:], old[3:]), "Boundary moved")
    # Slot 3 is new. Shift the old fixed indices for this common numbering.
    same_nodes = before + (before >= 3)
    faces = boundary(same_nodes.tolist())
    require(
        all(abs(s) == 1 and min(f) >= 4 for f, s in faces.items())
        and faces == boundary(rows.tolist()),
        "Oriented boundary changed",
    )
    require(
        np.array_equal(np.unique(rows), np.arange(len(points))),
        "Unused or invalid index",
    )
    check = quality(points[:4], points[4:], rows)
    pts = integer_points(np.vstack((points, old)))
    prior = [[pts[k + len(points)] for k in row] for row in before]
    new = [[pts[k] for k in row] for row in rows]
    d0, d1 = determinants(prior), determinants(new)
    require(
        min(d0) > 0 and min(d1) > 0 and sum(d0) == sum(d1),
        "Orientation or volume changed",
    )
    require(
        all(separate(a, b) for a, b in combinations(new, 2)),
        "Unresolved or extraneous intersection",
    )
    widths = []
    for x in points[:4].ravel():
        token = decimal(x)
        require(
            len(token) <= 20 and struct.pack("d", float(token)) == struct.pack("d", x),
            "Lossy F20",
        )
        widths.append(len(token))
    return dict(
        check,
        boundary_faces=len(faces),
        pair_checks=math.comb(len(rows), 2),
        exact_volume_unchanged=True,
        exact_positive_cells=len(rows),
        max_token_width=max(widths),
    )


def split(cells, xyz, endpoint):
    """Insert on the entire internal edge. This seeds the optimization only."""
    mask = (cells == 2).any(1) & (cells == endpoint).any(1)
    inc = np.flatnonzero(mask)
    require(len(inc) >= 3, "Incomplete edge star")
    # Move boundary indices up by one to expose slot 3 for the new node.
    rows = cells + (cells >= 3)
    extra = rows[inc].copy()
    extra[extra == endpoint + 1] = 3
    rows[mask[:, None] & (rows == 2)] = 3
    pts = np.vstack((xyz[:3], xyz[[2, endpoint]].mean(0), xyz[3:]))
    return np.vstack((rows, extra)), pts, np.r_[np.arange(len(rows)), inc]


def scale(cells, xyz, node):
    """Normalize update directions by distances to incident opposite planes."""
    rows, corner = np.where(cells == node)
    tri = cells[rows[:, None], corner[:, None] ^ np.arange(1, 4)]
    u = xyz[tri] - xyz[node]
    normal = np.cross(u[:, 1] - u[:, 0], u[:, 2] - u[:, 0])
    distance = (u[:, 0] * normal).sum(1)
    require((distance != 0).all(), "Flat starting cell")
    _, singular, vt = np.linalg.svd(normal / distance[:, None], full_matrices=False)
    require(singular[-1] > 0, "Unbounded interior node")
    return vt / singular[:, None]


def conditions(tets):
    regular = np.linalg.cond(tets - tets.mean(1, keepdims=True))
    raw = np.array(
        [
            np.linalg.cond(tets[:, j ^ np.arange(1, 4)] - tets[:, j, None])
            for j in range(4)
        ]
    )
    return regular, raw


def optimize(cells, xyz, targets, weights):
    """Minimize worst relative condition on the target rows, in both metrics."""
    steps = np.array([scale(cells, xyz, i) for i in range(4)])
    regular, raw = conditions(xyz[cells])
    # Use the best raw pivot at pass entry. Refresh it in the second pass.
    pivot = np.array([np.eye(4)[j ^ np.arange(1, 4)] - np.eye(4)[j] for j in range(4)])
    reference = np.array(
        [[1, 0, 0], [0.5, np.sqrt(0.75), 0], [0.5, 1 / np.sqrt(12), np.sqrt(2 / 3)]]
    )
    ideal = np.linalg.inv(reference) @ pivot[0]
    raw_indices = np.linalg.cond(pivot[:, None] @ xyz[cells]).argmin(0)
    transform = np.concatenate((np.tile(ideal, (len(cells), 1, 1)), pivot[raw_indices]))
    rows = np.concatenate((cells, cells))
    # Twelve position variables and one epigraph variable. Each matrix
    # depends affinely on the unscaled position variables.
    jac = np.zeros((len(rows), 4, 3, 13))
    for k in range(4):
        i, j = np.where(rows == k)
        jac[i, j, :, k * 3 : k * 3 + 3] = steps[k].T
    jac = np.einsum("ijk,ikab->ijab", transform, jac)
    initial = transform @ xyz[rows]
    det = np.linalg.det(initial)
    selected = np.r_[targets, targets + len(cells)]
    baseline = np.maximum(regular, raw.min(0))[targets]
    start = np.r_[np.zeros(12), max(baseline / weights) / 1.0e6]

    def constraints(x, derivative=False):
        mat = initial + np.einsum("ijkl,l->ijk", jac, x)
        u, s, v = np.linalg.svd(mat)
        sign = np.sign(np.linalg.det(mat) * det)
        # Signed reciprocal condition discourages flipped tetrahedra.
        value = 1.0e6 * s[:, 2] * sign / s[:, 0]
        minimum = np.full_like(value, 1 / 0.997)
        minimum[selected] = np.tile(1 / (x[-1] * weights), 2)
        if not derivative:
            return value - minimum
        # d sigma_i / dM = u_i v_i^T for a simple singular value.
        gradient = (
            np.einsum("ij,ik->ijk", u[:, :, 2], v[:, 2, :])
            * (sign * 1e6 / s[:, 0])[:, None, None]
            - np.einsum("ij,ik->ijk", u[:, :, 0], v[:, 0, :])
            * (value / s[:, 0])[:, None, None]
        )
        result = np.einsum("ijk,ijkl->il", gradient, jac)
        result[selected, -1] += minimum[selected] / x[-1]
        return result

    fit = minimize(
        lambda x: x[-1] + 1e-7 * np.sum(x[:-1] ** 2),
        start,
        method="SLSQP",
        jac=lambda x: np.r_[2e-7 * x[:-1], 1.0],
        bounds=[(-6, 6)] * 12 + [(0.00001, 2)],
        constraints=[
            {"type": "ineq", "fun": constraints, "jac": lambda a: constraints(a, True)}
        ],
        options={"maxiter": 200, "ftol": 1e-9},
    )
    require(fit.success and np.isfinite(fit.x).all(), f"SLSQP failed: {fit.message}")
    out = xyz.copy()
    out[:4] += np.einsum("ijk,ij->ik", steps, fit.x[:-1].reshape(4, 3))
    return out


def repair(vertices, cells, old, zone, number):
    centers, tip, targets = zone
    names = np.r_[centers, np.setdiff1d(np.unique(cells), centers)]
    transform = {k: i for i, k in enumerate(names)}
    original = np.array([[transform[k] for k in row] for row in cells])
    source = vertices[names]
    idx = np.searchsorted(old, targets)
    require((idx < len(old)).all(), "Targets outside neighborhood")
    require(np.array_equal(old[idx], targets), "Targets outside neighborhood")
    rows, points, origin = split(original, source, transform[tip])
    # 'origin' is a topological label. Moving the points destroys nesting.
    target_rows = np.flatnonzero(np.isin(origin, idx))
    initial, raw = conditions(source[original])
    weights = np.maximum(initial, raw.min(0))[origin[target_rows]] / 1e6
    for _ in range(2):
        points = optimize(rows, points, target_rows, weights)
    final, raw = conditions(points[rows])
    # The xor permutations are even, so they preserve orientation.
    rows = rows[np.arange(len(rows))[:, None], np.arange(4) ^ raw.argmin(0)[:, None]]
    check = validate_patch(points, rows, source, original)
    worst = np.array([final[origin == k].max() for k in idx])
    require((worst < initial[idx]).all(), "Target condition did not improve")
    check.update(
        split_edge=[centers[2], tip],
        moved_nodes=centers,
        new_node=number,
        old_cells=len(old),
        new_cells=len(rows),
        target_cells=targets,
        normalized_before=initial[idx].tolist(),
        normalized_after_worst=worst.tolist(),
        normalized_patch_max_before=float(initial.max()),
        max_old_node_motion_mm=float(
            np.linalg.norm(points[:3] - source[:3], axis=1).max()
        ),
    )
    new_names = np.r_[names[:3], number, names[3:]]
    return (old, names[:3], points[:3], points[3:4], new_names[rows]), check


def run(work, output, level):
    geo = work / ("geo1" if level == 11 else "geo14")
    report = json.loads(checked(geo / "assembly.json", ASSEMBLY[level]).read_text())
    contract = report["contract"]
    vertices = np.load(geo / "decoded/vertices.npy", mmap_mode="r")
    cells = np.load(geo / "decoded/cells.npy", mmap_mode="r")
    require(
        vertices.dtype == np.dtype("<f8") and cells.dtype == np.dtype("<i8"),
        "Wrong data type",
    )
    for array, count, dim, pin in (
        (vertices, "vertex_count", 3, "serialized_vertex_bytes_sha256"),
        (cells, "element_count", 4, "connectivity_i8_bytes_sha256"),
    ):
        require(
            array.shape == (contract[count], dim)
            and array.flags.c_contiguous
            and hashlib.sha256(array).hexdigest() == contract[pin],
            "Changed source array",
        )
    source = checked(
        geo / "volume.npz", contract["source_volume_sha256_provenance_only"]
    )
    vo, n, co, m = map(int, positions(source))
    require(n == len(vertices) and m == len(cells), "Frame sizes")
    original = np.memmap(source, dtype="<f8", mode="r", offset=vo, shape=vertices.shape)
    centers = np.array([z[0] for z in ZONES]).ravel()
    fixed = np.fromfile(checked(geo / "fixed.bin", FIXED), dtype="<i4")
    protected = np.load(checked(work / "protected.npy", PROTECTED))
    require(not np.isin(centers, fixed).any(), "Fixed center")
    for case, pin in LOADS.items():
        loaded = np.loadtxt(
            checked(geo / (case + ".rhs"), pin), usecols=0, dtype=np.int64
        )
        require(not np.isin(centers, loaded).any(), "Loaded center")
    mask = np.zeros(n, bool)
    mask[centers] = True
    ids = np.flatnonzero(mask[cells].any(1))
    require(not np.isin(protected, ids).any(), "Protected cell")
    local = cells[ids]
    visible = np.unique(local)
    require(
        vertices[visible].tobytes() == original[visible].tobytes(),
        "Local frames differ",
    )
    # assembly.json pins the two full frames. Recheck local connectivity directly.
    initial = np.memmap(source, dtype="<i8", mode="r", offset=co, shape=cells.shape)
    require(np.array_equal(local, initial[ids]), "Original frame connectivity")
    patches = []
    checks = []
    for q, zone in enumerate(ZONES):
        keep = np.isin(local, zone[0]).any(1)
        patch, check = repair(vertices, local[keep], ids[keep], zone, n + q)
        patches.append(patch)
        checks.append(check)
    patch = {
        k: np.concatenate(z)
        for k, z in zip(
            ("old", "ids", "xyz", "points", "cells"), zip(*patches), strict=True
        )
    }
    require(np.array_equal(np.sort(patch["old"]), ids), "Overlapping neighborhoods")
    merged = np.unique(patch["cells"])
    coords = np.vstack((vertices[merged[:-2]], patch["points"]))
    coords[np.searchsorted(merged, centers)] = patch["xyz"]
    require(len(np.unique(coords, axis=0)) == len(coords), "Coincident centers")
    pts = integer_points(coords)
    groups = [
        [[pts[i] for i in row] for row in np.searchsorted(merged, p[-1])]
        for p in patches
    ]
    require(all(separate(x, y) for x in groups[0] for y in groups[1]), "Zone overlap")
    output.mkdir(mode=0o700)
    with (output / "final.npz").open("xb") as f:
        np.savez(f, **patch)
    data = {
        "scope": "Local geometry checks on both identical patch frames. A non-nested baseline proposal. No global mesh, solve, convergence or release decision.",
        "level": level,
        "mass_limit": None,
        "source_assembly_sha256": ASSEMBLY[level],
        "protected_sha256": PROTECTED,
        "fixed_sha256": FIXED,
        "loads_sha256": LOADS,
        "script_sha256": sha(Path(__file__)),
        "patch_sha256": sha(output / "final.npz"),
        "old_cells": len(ids),
        "new_cells": len(patch["cells"]),
        "old_vertices": n,
        "moved_vertices": len(centers),
        "added_vertices": len(patches),
        "zero_based_indices": True,
        "pair_checks": math.comb(len(patch["cells"]), 2),
        "zones": checks,
    }
    with (output / "result.json").open("x") as f:
        json.dump(data, f, indent=2, allow_nan=False)
        f.write("\n")
    print(level, data["patch_sha256"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--level", type=int, choices=ASSEMBLY, required=True)
    run(**vars(parser.parse_args()))
