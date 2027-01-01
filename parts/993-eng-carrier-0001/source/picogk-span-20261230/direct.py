"""Solve the independently scanned 0.75 mm stock with a partial-cell coarse inverse.

Only active children contribute to P^T K P. A parent with one or more occupied
octants supplies preconditioner shape functions, never extra physical material.
"""

import argparse
import ctypes as ct
from hashlib import sha256
import json
from pathlib import Path

import numpy as np
from scipy import sparse

import h8 as h
from h8 import require, CORNERS
from rescan import native, NAMES
from face_check import NEW_SHA, OLD_SHA


def basis(octant):
    points = (CORNERS + octant) / 2
    return np.prod(
        np.where(CORNERS[None, :, :], points[:, None, :], 1 - points[:, None, :]),
        axis=2,
    )


def restrictions(k):
    blocks = []
    for child in CORNERS:
        B = np.kron(basis(child), np.eye(3))
        blocks.append(B.T @ k @ B)
    pattern = (np.arange(256)[:, None] >> np.arange(8)) & 1
    return (pattern @ np.array(blocks).reshape(8, -1)).reshape(256, 24, 24)


def hierarchy(grid, ids, xyz, cells, limit, pitch):
    shape = np.array(grid.shape) // 2
    octants = grid.reshape(shape[0], 2, shape[1], 2, shape[2], 2).transpose(
        0, 2, 4, 1, 3, 5
    )
    masks = np.packbits(octants.reshape(*shape, 8), axis=3, bitorder="little")[..., 0]
    active = masks > 0
    parent, elements, _, _ = h.connectivity(active, limit // 2, 2 * pitch)
    rank = np.cumsum(active, dtype=np.int32).reshape(active.shape) - 1
    source = rank[tuple((ids // 2).T)]
    index = (ids % 2) @ np.array([4, 2, 1])
    support = np.full((len(xyz), 8), -1, np.int32)
    for i, child in enumerate(CORNERS):
        take = np.flatnonzero(index == i)
        coarse = elements[source[take]]
        for j, row in enumerate(basis(child)):
            cols = coarse[:, row > 0]
            nodes = cells[take, j]
            slots = support[nodes, : len(np.flatnonzero(row))]
            require(
                np.all((slots == -1) | (slots == cols)),
                "Inconsistent support at shared node",
            )
            support[nodes, : cols.shape[1]] = cols
    count = (support >= 0).sum(1)
    require(np.isin(count, [1, 2, 4, 8]).all(), "Incomplete interpolation")
    P = sparse.csr_matrix(
        (
            np.repeat(1.0 / count, count),
            support[support >= 0],
            np.r_[0, np.cumsum(count)],
        ),
        shape=(len(xyz), len(parent)),
    )
    require(np.array_equal(P @ parent, xyz), "Inexact coordinate interpolation")
    return elements, masks[active], P


def assemble(elements, masks, free, matrices):
    n = int(free.sum())
    v = np.where(free, np.cumsum(free) - 1, -1)[elements]
    keys = []
    lookup = []
    for i in range(8):
        for j in range(i + 1):
            keep = (v[:, j] >= 0) & (v[:, i] >= 0)
            keys.append(v[keep, j] * n + v[keep, i])
            lookup.append((masks[keep], i, j))
    ids, back = np.unique(np.concatenate(keys), return_inverse=True)
    blocks = np.zeros((len(ids), 9))
    start = 0
    for which, i, j in lookup:
        values = (
            matrices[which, 3 * i : 3 * i + 3, 3 * j : 3 * j + 3]
            .transpose(0, 2, 1)
            .reshape(-1, 9)
        )
        np.add.at(blocks, back[start : start + len(which)], values)
        start += len(which)
    ptr = np.r_[0, np.cumsum(np.bincount(ids // n, minlength=n))]
    return ptr, (ids % n).astype(np.int32), blocks


def run(root, library, cycle, flat=False):
    lib = ct.CDLL(str(library.resolve()))
    study = h.reactions.report()
    path = root / "local" / "retained.stl"
    digest = h.sha(path)
    receipt = json.loads((root / "local" / "reread.json").read_bytes())
    require(
        digest == (NEW_SHA if flat else OLD_SHA)
        and receipt["input_surface_pass"]
        and receipt["genus"] == 0,
        "Check repaired stock",
    )
    data = np.memmap(path, dtype="u1", mode="r", offset=84)
    limit = np.ceil(np.array([410, 65, 50]) / h.H).astype(int)
    base, twin = h.sample(lib, data, limit, h.H, h.SHIFT)
    require(np.array_equal(base, twin), "Ambiguous fixture grid")
    centre, patches = h.patches(base, limit, study["nominal_mm"])
    pitch = h.H / 4
    grid, twin = h.sample(lib, data, 4 * limit, pitch, h.SHIFT)
    require(
        np.array_equal(grid, twin) and h.topology(grid)["components"] == 1,
        "Check occupancy",
    )
    cases = [study["cases"][name] for name in NAMES]
    targets = np.array([c["force_N"] + c["local_moment_Nmm"] for c in cases], float)
    targets[:, 3:] /= 100
    O = np.array([0, 0, study["nominal_mm"]["middle_to_tube_line"]])
    xyz, cells, ids, dup = h.connectivity(grid, limit * 4, pitch)
    elements, masks, P = hierarchy(grid, ids, xyz, cells, limit * 4, pitch)
    xyz += h.SHIFT
    fixed, rhs = h.loads(grid, cells, xyz, 4, patches, centre, targets)
    oldfixed = (P.T @ fixed.astype(float)) > 0
    require(np.all((P @ oldfixed.astype(float))[fixed] == 1), "Changed clamp")
    k, grad, lam, mu = h.brick(pitch, h.E, h.NU)
    mats = restrictions(k)
    require(
        np.allclose(mats[255], h.brick(2 * pitch, h.E, h.NU)[0], rtol=1e-12, atol=1e-9),
        "Bad octant sum",
    )
    packed = assemble(elements, masks, ~oldfixed, mats)
    print(
        "Partial macros",
        int((masks != 255).sum()),
        "free coarse nodes",
        len(packed[0]) - 1,
        flush=True,
    )
    u, trace = native(
        ct.CDLL(str(cycle.resolve())),
        packed,
        cells,
        k,
        P,
        oldfixed,
        fixed,
        rhs,
        np.zeros_like(rhs),
    )
    out = dict(
        scope="Independent scan of the locally repaired nominal surface. Work differences across non-nested solids are not energy norm errors.",
        manufacturing_authorized=False,
        retained_stl_sha256=digest,
        study_sha256=study["input_sha256"],
        pitch_mm=pitch,
        grid_shift_mm=h.SHIFT.tolist(),
        E_MPa=h.E,
        nu=h.NU,
        cells=len(cells),
        nodes=len(xyz),
        split_nodes=dup,
        free_dofs=int((~fixed).sum()) * 3,
        occupancy_sha256=sha256(grid).hexdigest(),
        volume_mm3=len(cells) * pitch**3,
        patch_area_mm2_pads_then_ends=[len(group) * h.H**2 for _, group in patches],
        coarse_nodes=len(oldfixed),
        partial_macros=int((masks != 255).sum()),
        cases={},
        **h.topology(grid),
    )
    for i, name in enumerate(NAMES):
        row = h.recover(xyz - O, cells, fixed, u[i], rhs[i], grad, lam, mu, pitch)
        row.update(iterations=int(trace[i, 0]), recursive_residual=trace[i, 1])
        out["cases"][name] = row
        print(name, row["work_Nmm"], flush=True)
    return out


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for key in ("root", "library", "cycle", "output"):
        p.add_argument(key, type=Path)
    p.add_argument(
        "--flat", action="store_true", help="Use only the corrected 5 mm blend STL"
    )
    args = p.parse_args()
    d = run(args.root, args.library, args.cycle, args.flat)
    with args.output.open("x") as f:
        json.dump(d, f, indent=2, allow_nan=False)
        f.write("\n")
