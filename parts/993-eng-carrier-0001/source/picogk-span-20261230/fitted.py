"""Move boundary nodes towards the repaired stock while retaining all fixture nodes.

Extend the nodal displacement by zero into inactive space. On every incident cube
the symmetric part of the Jacobian is multi-affine. A positive lower eigenvalue
bound at all eight corners makes the global map strongly monotone on the box.
"""

import argparse
import ctypes as ct
from hashlib import sha256
import json
from pathlib import Path

import numpy as np
from scipy import sparse
from face_check import NEW_SHA, OLD_SHA
import h8 as h
from h8 import CORNERS, require
from rescan import NAMES

LIMIT = np.ceil(np.array([410, 65, 50]) / h.H).astype(int)
FLOOR = 0.24


def nearest(path):
    from vtkmodules.vtkCommonCore import reference
    from vtkmodules.vtkCommonDataModel import vtkGenericCell, vtkStaticCellLocator
    from vtkmodules.vtkIOGeometry import vtkSTLReader

    reader = vtkSTLReader()
    reader.SetFileName(str(path))
    reader.Update()
    mesh = reader.GetOutput()
    require(
        reader.GetErrorCode() == 0
        and 84 + 50 * mesh.GetNumberOfPolys() == path.stat().st_size,
        "Changed surface",
    )
    loc = vtkStaticCellLocator()
    loc.SetDataSet(mesh)
    loc.BuildLocator()
    cell = vtkGenericCell()
    i, j, d = reference(-1), reference(0), reference(0.0)

    def project(points):
        out = np.empty_like(points, dtype=float)
        for p, q in zip(points, out, strict=True):
            i.set(-1)
            loc.FindClosestPoint(p, q, cell, i, j, d)
            require(i.get() >= 0 and d.get() >= 0, "No projection")
        return out

    return project


def incident(xyz, pitch):
    # The last row (index -1) of the displacement field is the zero extension.
    ijk = np.rint((xyz - xyz.min(0)) / pitch).astype(np.int32) + 1
    require(
        np.array_equal((ijk - 1) * pitch, xyz - xyz.min(0)), "Not a regular lattice"
    )
    ids = np.full(ijk.max(0) + 2, -1, np.int32)
    ids[tuple(ijk.T)] = np.arange(len(ijk))
    require(np.array_equal(ids[tuple(ijk.T)], np.arange(len(ijk))), "Duplicate nodes")
    stride = np.array(ids.strides) // ids.itemsize
    starts = ijk @ stride
    offsets = CORNERS @ stride
    corners = np.unique((starts[:, None] - offsets).ravel())
    return ids.ravel()[corners[:, None] + offsets]


def lower_bound(motion, cells, pitch):
    # Along each axis take the edge derivative at that corner.
    out = np.full(len(cells), np.inf)
    for k in range(8):
        edges = k ^ np.array([4, 2, 1])
        J = (motion[cells[:, edges]] - motion[cells[:, k, None]]) * (
            (1 - 2 * CORNERS[k]) / pitch
        )[:, None]
        out = np.minimum(
            out, 1 + np.linalg.eigvalsh((J + J.swapaxes(1, 2)) * 0.5)[:, 0]
        )
    return out


def restrict_motion(xyz, delta, pitch):
    cells = incident(xyz, pitch)
    motion = np.vstack([delta, np.zeros(3)])
    check = cells
    for step in range(160):
        eig = lower_bound(motion, check, pitch)
        bad = check[eig < FLOOR]
        if not len(bad):
            minimum = lower_bound(motion, cells, pitch).min()
            require(minimum >= FLOOR, "Unverified deformation")
            return motion[:-1], dict(
                cubes_including_exterior=len(cells),
                reductions=step,
                min_symmetric_eigenvalue=minimum,
            )
        touched = np.zeros(len(motion), bool)
        touched[bad] = True
        touched[-1] = False
        motion[touched] *= 0.75 if step < 32 else 0.5
        check = cells[touched[cells].any(axis=1)]
    raise ValueError("Could not control global distortion")


def boundary(grid, cells, ids):
    faces = []
    for axis in range(3):
        for side in (0, 1):
            other = ids.copy()
            other[:, axis] += 2 * side - 1
            outside = ~grid[tuple(other.T)]
            faces.append(cells[outside][:, CORNERS[:, axis] == side])
    return np.vstack(faces)


def fit(xyz, cells, faces, locked, pitch, project):
    nodes = np.unique(faces)
    exterior = np.zeros(len(xyz), bool)
    exterior[nodes] = True
    require(exterior[locked].all(), "Internal load patch")
    motion = np.zeros_like(xyz)
    motion[nodes] = project(xyz[nodes]) - xyz[nodes]
    require(abs(motion[locked]).max() < 1e-8, "Fixture off stock")
    motion[locked] = 0
    # Propagate boundary motion through the web and lip without moving the patches.
    edges = np.vstack(
        [cells[:, [i, i ^ b]] for b in (1, 2, 4) for i in range(8) if i & b]
    )
    A = sparse.csr_matrix((np.ones(len(edges)), edges.T), shape=(len(xyz),) * 2)
    A = A + A.T
    A.data[:] = 1
    weight = np.asarray(A.sum(1))
    for _ in range(5):
        motion[~exterior] = ((A @ motion) / weight)[~exterior]
    delta, report = restrict_motion(xyz, motion, pitch)
    moved = xyz + delta
    require(np.array_equal(moved[locked], xyz[locked]), "Moved fixture")
    for name, vertices in (("before", xyz), ("after", moved)):
        for sample, p in (
            ("nodes", vertices[nodes]),
            ("face_centres", vertices[faces].mean(1)),
        ):
            d = np.linalg.norm(project(p) - p, axis=1)
            report[name + "_" + sample] = dict(
                samples=len(d),
                rms_mm=np.sqrt(np.mean(d**2)),
                p95_mm=np.percentile(d, 95),
                max_mm=d.max(),
            )
    return moved, report


def setup(root, lib, factor):
    audit = h.reactions.report()
    path = root / "flat/local/retained.stl"
    old = root / "local/retained.stl"
    record = json.loads((root / "flat/local/reread.json").read_bytes())
    require(
        h.sha(path) == NEW_SHA
        and h.sha(old) == OLD_SHA
        and record["input_surface_pass"]
        and record["genus"] == 0,
        "Unexpected surface",
    )

    def read(p):
        return np.memmap(p, mode="r", dtype=np.uint8, offset=84)

    data = read(path)

    def fixture(buf):
        a, b = h.sample(lib, buf, LIMIT, h.H, h.SHIFT)
        require(np.array_equal(a, b), "Ambiguous fixture")
        return h.patches(a, LIMIT, audit["nominal_mm"])

    centre, patches = fixture(data)
    origin, prior = fixture(read(old))
    require(
        np.array_equal(centre, origin)
        and len(patches) == 6
        and all(
            i == j and np.array_equal(a, b)
            for (i, a), (j, b) in zip(patches, prior, strict=True)
        ),
        "Changed patches",
    )
    cases = [audit["cases"][name] for name in NAMES]
    targets = np.array([c["force_N"] + c["local_moment_Nmm"] for c in cases], float)
    targets[:, 3:] /= 100
    pitch = h.H / factor
    a, b = h.sample(lib, data, LIMIT * factor, pitch, h.SHIFT)
    grid = a | b
    require(h.topology(grid)["components"] == 1, "Disconnected mesh")
    xyz, cells, ids, split = h.connectivity(grid, LIMIT * factor, pitch)
    require(split == 0, "Nonmanifold node")
    xyz += h.SHIFT
    fixed, rhs = h.loads(grid, cells, xyz, factor, patches, centre, targets)
    locked = fixed | (rhs != 0).any(axis=(0, 2))
    faces = boundary(grid, cells, ids)
    moved, result = fit(xyz, cells, faces, locked, pitch, nearest(path))
    movedfixed, movedrhs = h.loads(grid, cells, moved, factor, patches, centre, targets)
    require(
        np.array_equal(fixed, movedfixed) and np.array_equal(rhs, movedrhs),
        "Changed boundary data",
    )
    result.update(
        ties_included=int((a != b).sum()),
        fixed_nodes=int(fixed.sum()),
        loaded_nodes=int(locked.sum() - fixed.sum()),
        fixture_area_mm2=[len(v) * 9 for _, v in patches],
        occupancy_sha256=sha256(grid).hexdigest(),
        nodes=len(xyz),
        cells=len(cells),
        study_sha256=audit["input_sha256"],
        retained_stl_sha256=NEW_SHA,
        pitch_mm=pitch,
    )
    return grid, cells, moved, fixed, rhs, result, (patches, centre, targets)


def integration(x, order=2):
    """Physical gradients and weights for a batch of trilinear H8 cells."""
    pts, w = np.polynomial.legendre.leggauss(order)
    directions = np.indices((order,) * 3).reshape(3, -1).T
    sign = 2 * CORNERS - 1
    a = 1 + pts[directions][:, None, :] * sign
    g = sign * np.roll(a, 1, axis=2) * np.roll(a, 2, axis=2) / 8
    # J rows index physical coordinates, columns index the unit cube [-1,1]^3.
    J = (x - x[:, :1]).transpose(0, 2, 1)[:, None] @ g
    det = np.linalg.det(J)
    require(np.all(det > 0), "Nonpositive integration determinant")
    return g @ np.linalg.inv(J), det * w[directions].prod(1)


def stiffness(xyz, cells, order=2):
    """Integrate the isotropic tangent in individual brick coordinates."""
    _, _, lam, mu = h.brick(1.0, h.E, h.NU)
    K = np.empty((len(cells), 24, 24))
    volume = 0.0
    for start in range(0, len(cells), 2048):
        batch = slice(start, start + 2048)
        grad, dv = integration(xyz[cells[batch]], order)
        volume += dv.sum()
        g = grad.reshape(len(grad), -1, 24)
        B = (g.transpose(0, 2, 1) * dv[:, None, :]) @ g
        C = B.reshape(-1, 8, 3, 8, 3)
        blocks = K[batch].reshape(-1, 8, 3, 8, 3)
        blocks[:] = lam * C + mu * C.swapaxes(2, 4)
        D = mu * np.trace(C, axis1=2, axis2=4)
        for axis in range(3):
            blocks[:, :, axis, :, axis] += D
    return K, volume


def recover(
    xyz, cells, fixed, rhs, u, guess=None, order=2, constraints=None, original=None
):
    """Independently reintegrate strain and internal forces from nodal fields."""
    _, _, lam, mu = h.brick(1.0, h.E, h.NU)
    internal = np.zeros_like(u)
    energy = np.zeros(2)
    correction = np.zeros(2)
    for start in range(0, len(cells), 4096):
        block = cells[start : start + 4096]
        grad, dv = integration(xyz[block], order)
        for i in range(2):

            def energy_stress(v):
                gu = v[block].transpose(0, 2, 1)[:, None] @ grad
                strain = (gu + gu.swapaxes(2, 3)) * 0.5
                stress = 2 * mu * strain + lam * np.trace(strain, axis1=2, axis2=3)[
                    :, :, None, None
                ] * np.eye(3)
                return (dv * np.sum(strain * stress, axis=(2, 3))).sum(), stress

            inc, stress = energy_stress(u[i])
            energy[i] += inc * 0.5
            forces = ((grad @ stress) * dv[:, :, None, None]).sum(axis=1)
            np.add.at(internal[i], block, forces)
            if guess is not None:
                delta = u[i, block] - guess[i, block]
                diff = delta.transpose(0, 2, 1)[:, None] @ grad
                strain = (diff + diff.swapaxes(2, 3)) * 0.5
                correction[i] += (
                    dv
                    * (
                        2 * mu * (strain**2).sum(axis=(2, 3))
                        + lam * np.trace(strain, axis1=2, axis2=3) ** 2
                    )
                ).sum()
    if constraints is not None:
        # Work-conjugate reduction of the independently recovered nodal forces.
        m = constraints.shape[1]
        ids = np.arange(m) if original is None else original
        require(
            not rhs[:, np.setdiff1d(np.arange(len(xyz)), ids)].any()
            and all(
                np.allclose(constraints @ v[ids], v, rtol=0, atol=1e-13) for v in u
            ),
            "Invalid hanging-node field",
        )
        internal = np.stack([constraints.T @ force for force in internal])
        xyz, fixed, rhs, u = xyz[ids], fixed[ids], rhs[:, ids], u[:, ids]
        if guess is not None:
            guess = guess[:, ids]
    cases = {}
    for i, name in enumerate(NAMES):
        row = h.balance(xyz - [0, 0, 19], fixed, u[i], rhs[i], internal[i], energy[i])
        if guess is not None:
            old = np.sum(rhs[i] * guess[i])
            row["previous_work_Nmm"] = old
            row["relative_increment_energy_norm_pct"] = 100 * np.sqrt(
                correction[i] / row["work_Nmm"]
            )
            error = abs(row["work_Nmm"] - old - correction[i]) / old
            require(error < 1e-7, "Nested energy identity")
            row["relative_error"]["galerkin"] = error
        cases[name] = row
    return cases


def submatrix(K, grid, ids):
    """Assemble each parent matrix from its present children, including partial cells."""
    from direct import basis

    shape = np.array(grid.shape) // 2
    active = grid.reshape(shape[0], 2, shape[1], 2, shape[2], 2).any(axis=(1, 3, 5))
    rank = np.cumsum(active, dtype=np.int32).reshape(active.shape) - 1
    rows = rank[tuple((ids // 2).T)]
    which = (ids % 2) @ np.array([4, 2, 1])
    blocks = np.zeros((active.sum(), 24, 24))
    for i, c in enumerate(CORNERS):
        B = np.kron(basis(c), np.eye(3))
        take = np.flatnonzero(which == i)
        dest = rows[take]
        require(len(take) == len(np.unique(dest)), "Duplicate child")
        for start in range(0, len(take), 4096):
            sl = slice(start, start + 4096)
            blocks[dest[sl]] += B.T @ K[take[sl]] @ B
    return blocks


def run(root, library, cycle, mode, fields=None):
    from direct import hierarchy, assemble
    from rescan import native

    lib = ct.CDLL(str(library.resolve()))
    nested = mode == "nested"
    grid, cells, xyz, fixed, rhs, fitstats, fixture = setup(
        root, lib, 2 if nested else 4
    )
    out = dict(
        scope="Two loads on the nominal 5 mm blend study. No stress or convergence claim.",
        manufacturing_authorized=False,
        mode=mode,
        fit=fitstats,
        E_MPa=h.E,
        nu=h.NU,
    )
    print("Mapped", mode, fitstats, flush=True)
    if nested:
        parent, c0, x0, oldfixed, f0 = grid, cells, xyz, fixed, rhs
        grid = grid.repeat(2, 0).repeat(2, 1).repeat(2, 2)
        regular, cells, ids, split = h.connectivity(grid, LIMIT * 4, 0.75)
        require(split == 0, "Split child node")
        P = h.refine_map(parent, c0, cells, ids, len(regular))
        xyz = P @ x0
        fixed, rhs = h.loads(grid, cells, xyz, 4, *fixture)
        err = max(abs(P.T @ a - b).max() for a, b in zip(rhs, f0, strict=True))
        require(
            err < 1e-9
            and np.all((P @ oldfixed.astype(float))[fixed] == 1)
            and np.array_equal(P.T @ fixed.astype(float) > 0, oldfixed),
            "Changed fixture",
        )
        out["max_restriction_error_N"] = err
    else:
        ids = np.argwhere(grid)
        # Use the undeformed lattice only to define interpolation indices.
        regular, conn, _, _ = h.connectivity(grid, LIMIT * 4, 0.75)
        require(np.array_equal(conn, cells), "Connectivity mismatch")
        c0, masks, P = hierarchy(grid, ids, regular, cells, LIMIT * 4, 0.75)
        oldfixed = (P.T @ fixed.astype(float)) > 0
        require(np.all((P @ oldfixed.astype(float))[fixed] == 1), "Changed clamp")
        out["partial_parents"] = int((masks != 255).sum())
    out.update(
        cells=len(cells),
        nodes=len(xyz),
        pitch_mm=0.75,
        free_dofs=3 * int((~fixed).sum()),
        coordinates_sha256=sha256(xyz).hexdigest(),
        elements_sha256=sha256(cells).hexdigest(),
    )
    print("Integrating", len(cells), flush=True)
    K, volume = stiffness(xyz, cells)
    out["volume_mm3"] = volume
    coarse = submatrix(K, grid, ids)
    require(len(coarse) == len(c0), "Parent count")
    if nested:
        u0, _ = h.solve(lib, coarse, c0, oldfixed, f0)
        guess = np.stack([P @ v for v in u0])
        require(not guess[:, fixed].any(), "Nonzero clamp")
        out["coarse_work_Nmm"] = dict(
            zip(NAMES, (f0 * u0).sum(axis=(1, 2)).tolist(), strict=True)
        )
        print("Parent", out["coarse_work_Nmm"], flush=True)
    else:
        guess = np.zeros_like(rhs)
    packed = assemble(c0, np.arange(len(c0)), ~oldfixed, coarse)
    del coarse
    print("Solving", len(packed[0]) - 1, flush=True)
    u, trace = native(
        ct.CDLL(str(cycle.resolve())), packed, cells, K, P, oldfixed, fixed, rhs, guess
    )
    del K, packed
    out["cases"] = recover(xyz, cells, fixed, rhs, u, guess if nested else None)
    if fields is not None:
        require(nested, "Only nested corrections can be localised")
        fields.mkdir()
        for key, array in dict(
            xyz=xyz, cells=cells, u=u, guess=guess, fixed=fixed, rhs=rhs
        ).items():
            np.save(fields / (key + ".npy"), array, allow_pickle=False)
    for i, name in enumerate(NAMES):
        row = out["cases"][name]
        row.update(iterations=int(trace[i, 0]), recursive_residual=trace[i, 1])
        print(name, row, flush=True)
    return out


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("root", "library", "cycle", "output"):
        parser.add_argument(name, type=Path)
    parser.add_argument("mode", choices=("nested", "direct"))
    parser.add_argument("--fields", type=Path)
    args = parser.parse_args()
    result = run(args.root, args.library, args.cycle, args.mode, args.fields)
    with args.output.open("x") as stream:
        json.dump(result, stream, indent=2, allow_nan=False)
        stream.write("\n")
