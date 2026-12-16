"""Independent P1 full-field replay for the 993 Turbo carrier H10 to H11 increment.

All stress arrays use MPa in xx, yy, zz, xy, xz, yz order with physical shear.
Only new output directories are allowed. This tool neither runs a solver nor
promotes a single increment to spatial convergence or part qualification.
"""

import argparse
import hashlib
import json
import math
import os
import resource
import time
from fractions import Fraction
from pathlib import Path

for key in (
    "OPENBLAS_NUM_THREADS",
    "MKL_NUM_THREADS",
    "VECLIB_MAXIMUM_THREADS",
    "OMP_NUM_THREADS",
):
    os.environ[key] = "1"
import numpy as np

ROOT = Path(__file__).resolve().parent
BLOCK = 32768
CASES = ("gravity", "combined")
E = 107000.0
NU = 0.31
MU = E / (2 * (1 + NU))
LAM = E * NU / ((1 + NU) * (1 - 2 * NU))
PACKET_TOL = 1e-4
CACHE_SHA = {
    "gravity": "2a081fb293eadea768f7be98d5847fa08f1124af83a5dad2a166f339e07bd398",
    "combined": "b3fad0703ab70f0d0429c19fb1b8de065101b5b5e206f431de14e7f7ef9d6ff0",
}
LOAD_SHA = {
    "gravity": "bd4768fb99a64b2fef3e7f8ba56894af3a39b0c8dc06c7a302052ce8c0db4c42",
    "combined": "c45b35de84a982637764f789d91c048a445764ae87cc94c97bf5ef6ecafa3f98",
}
DECK_SHA = {
    "gravity": "627d80ca343f230ecd8fd216b45d384236773f91213827b38671bdff3a58c207",
    "combined": "b8fdec95b7c9aa7dcfb9158e462366796f4e2a7ee4cada032095f774e5a7269c",
}
GROUP_SHA = "d52a0054401c0f5b0c2fb6217956f13e9d9d83d8a1f84da62f8f4a9758602e16"
REPORT_SHA = "6296354604367d007dc1bbdfc9e011e3d77e915e40fd072745e917c088bb9b76"
POPULATION_SHA = "690432f6775f4752e69f4d7340b66cc49d0f3e4b870111d98764e0bd67b420c4"
PUBLIC_SHA = "9ad14fa903c40739a5217e2d853086c1381318ccb37d22da78b149471afa7d4b"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def save(path, value):
    with path.open("x") as out:
        json.dump(value, out, indent=2, allow_nan=False)
        out.write("\n")


def exact_terms(x, u):
    """Evaluate the determinant, shape gradients and displacement gradient over Q."""
    q = lambda row: [Fraction(float(z)) for z in row]

    def diff(rows):
        first = q(rows[0])
        return [[a - b for a, b in zip(q(row), first)] for row in rows[1:]]

    def cross(a, b):
        return [
            a[1] * b[2] - a[2] * b[1],
            a[2] * b[0] - a[0] * b[2],
            a[0] * b[1] - a[1] * b[0],
        ]

    a, b, c = diff(x)
    rows = [cross(b, c), cross(c, a), cross(a, b)]
    det = sum(z * w for z, w in zip(a, rows[0]))
    require(det > 0, "Nonpositive exact volume")
    basis = [[v / det for v in row] for row in rows]
    du = diff(u)
    gradient = [
        [sum(basis[k][j] * du[k][i] for k in range(3)) for j in range(3)]
        for i in range(3)
    ]
    return float(det / 6), np.array(basis, dtype=float), np.array(gradient, dtype=float)


def cell_terms(x, u, protected):
    """Center both geometry and displacement before a batched inverse."""
    d = x[:, 1:] - x[:, :1]
    vol = np.linalg.det(d) / 6
    fallback = np.union1d(
        np.asarray(protected, dtype=np.int64),
        np.flatnonzero(~np.isfinite(vol) | (vol <= 0)),
    )
    d[fallback] = np.eye(3)
    basis = np.linalg.inv(d).transpose(0, 2, 1)
    grad = (u[:, 1:] - u[:, :1]).transpose(0, 2, 1) @ basis
    for i in fallback:
        vol[i], basis[i], grad[i] = exact_terms(x[i], u[i])
    require(
        np.isfinite(vol).all() and (vol > 0).all() and np.isfinite(grad).all(),
        "Invalid cell",
    )
    sym = 0.5 * (grad + grad.transpose(0, 2, 1))
    trace = np.trace(sym, axis1=1, axis2=2)
    strain_density = MU * np.einsum("nij,nij->n", sym, sym) + 0.5 * LAM * trace**2
    sigma = 2 * MU * sym
    sigma[:, range(3), range(3)] += LAM * trace[:, None]
    stress = sigma[:, [0, 1, 2, 0, 0, 1], [0, 1, 2, 1, 2, 2]].copy(order="C")
    f = np.empty((len(x), 4, 3))
    f[:, 1:] = vol[:, None, None] * (basis @ sigma)
    f[:, 0] = -f[:, 1:].sum(axis=1)
    return vol, stress, strain_density, f, len(fallback)


def density(s):
    a, b, c, p, q, r = s.T
    return (
        a * a
        + b * b
        + c * c
        - 2 * NU * (a * b + b * c + a * c)
        + 2 * (1 + NU) * (p * p + q * q + r * r)
    ) / (2 * E)


def vm(s):
    a, b, c, p, q, r = s.T
    return np.sqrt(
        0.5 * ((a - b) ** 2 + (b - c) ** 2 + (c - a) ** 2) + 3 * (p * p + q * q + r * r)
    )


def percentile(value, weight):
    order = np.argsort(value)
    cumulative = np.cumsum(weight[order])
    return float(value[order[np.searchsorted(cumulative, 0.95 * cumulative[-1])]])


def mapped_stress(source, parents, i, j):
    n = len(source)
    if j <= n:
        return source[i:j]
    if i >= n:
        return source[parents[i - n : j - n]]
    return np.concatenate([source[i:], source[parents[: j - n]]])


def equilibrium(vertices, internal, fixed, ids, load):
    reaction = internal[fixed].copy()
    force_residual = load.sum(axis=0) + reaction.sum(axis=0)
    moment_residual = np.cross(vertices[ids], load).sum(axis=0) + np.cross(
        vertices[fixed], reaction
    ).sum(axis=0)
    limit = PACKET_TOL * max(
        1.0, float(np.abs(load).sum()), float(np.abs(reaction).sum())
    )
    internal[fixed] = 0.0
    internal[ids] -= load
    free_norm = float(np.linalg.norm(internal))
    peak = int(np.argmax(np.einsum("ni,ni->n", internal, internal)))
    result = dict(
        force_residual_N=force_residual.tolist(),
        moment_residual_Nmm=moment_residual.tolist(),
        force_limit_N=limit,
        moment_limit_Nmm=300 * limit,
        prescribed_node_count=len(fixed),
        loaded_node_count=len(ids),
        reaction_resultant_N=reaction.sum(axis=0).tolist(),
        free_residual_l2_N=free_norm,
        free_residual_relative_l2=free_norm / float(np.linalg.norm(load)),
        max_free_residual_node_one_based=peak + 1,
        max_free_residual_vector_N=internal[peak].tolist(),
        force_moment_passed=bool(
            np.max(np.abs(force_residual)) <= limit
            and np.max(np.abs(moment_residual)) <= 300 * limit
        ),
    )
    return result, reaction


def measure(
    vertices, cells, u, protected, fixed, ids, load, storage, comparisons=None, label=""
):
    require(
        not np.any(u[fixed]) and np.isfinite(u).all(),
        "Prescribed or nonfinite displacement",
    )
    work = float(np.sum(u[ids] * load))
    require(work > 0, "Nonpositive work")
    internal = np.zeros((len(vertices), 3), order="F")
    volume = np.empty(len(cells))
    von = np.empty(len(cells))
    checks = comparisons or {}
    increments = {name: [] for name in checks}
    strain, compliance = [], []
    exact = 0
    for i in range(0, len(cells), BLOCK):
        j = min(i + BLOCK, len(cells))
        c = cells[i:j]
        local = protected[(protected >= i) & (protected < j)] - i
        w, s, e, f, count = cell_terms(vertices[c], u[c], local)
        exact += count
        for k in range(3):
            np.add.at(internal[:, k], c.ravel(), f[:, :, k].ravel())
        storage[i:j], volume[i:j], von[i:j] = s, w, vm(s)
        strain.append(float(np.sum(w * e)))
        compliance.append(float(np.sum(w * density(s))))
        for name, (source, parents) in checks.items():
            diff = s - mapped_stress(source, parents, i, j)
            increments[name].append(float(np.sum(w * density(diff))))
        if label and i % (BLOCK * 128) == 0:
            print(label, j, "/", len(cells), flush=True)
    require(
        exact >= len(protected) and np.isfinite(von).all(), "Incomplete cell replay"
    )
    ans, reaction = equilibrium(vertices, internal, fixed, ids, load)
    peak = int(np.argmax(von))
    norms = np.linalg.norm(u, axis=1)
    energies = [math.fsum(compliance), math.fsum(strain)]
    defects = [abs(2 * e - work) / work for e in energies]
    ans.update(
        nodes=len(vertices),
        cells=len(cells),
        free_dofs=3 * (len(vertices) - len(fixed)),
        exact_determinant_and_gradient_cells=exact,
        protected_count=len(protected),
        integrated_volume_mm3=float(volume.sum()),
        external_work_Nmm=work,
        displacement_max_mm=float(norms.max()),
        displacement_max_node_one_based=int(norms.argmax()) + 1,
        VM_volume_weighted_p95_MPa=percentile(von, volume),
        VM_peak_MPa=float(von[peak]),
        peak_element_one_based=peak + 1,
        peak_centroid_mm=vertices[cells[peak]].mean(axis=0).tolist(),
        compliance_energy_Nmm=energies[0],
        strain_energy_Nmm=energies[1],
        compliance_work_relative_defect=defects[0],
        strain_work_relative_defect=defects[1],
        energy_relative_limit=PACKET_TOL,
        global_equilibrium_and_energy_passed=bool(
            ans["force_moment_passed"]
            and min(energies) > 0
            and max(defects) <= PACKET_TOL
        ),
    )
    return ans, {k: math.fsum(values) for k, values in increments.items()}, reaction


def increment(coarse, fine, correction_energy):
    work = fine["external_work_Nmm"]
    dw = work - coarse["external_work_Nmm"]
    err = dw - 2 * correction_energy
    require(
        correction_energy >= 0 and np.isfinite(correction_energy),
        "Invalid increment energy",
    )
    norm = math.sqrt(2 * correction_energy / work)
    metrics = {}
    for k in (
        "external_work_Nmm",
        "displacement_max_mm",
        "VM_volume_weighted_p95_MPa",
        "VM_peak_MPa",
    ):
        before, after = coarse[k], fine[k]
        metrics[k] = dict(
            source=before,
            refined=after,
            relative_change=(after - before) / before if before else None,
        )
    return dict(
        metrics=metrics,
        stress_difference_compliance_energy_Nmm=correction_energy,
        normalized_energy_difference=norm,
        increment_percent=100 * norm,
        compliance_increment_Nmm=dw,
        Galerkin_identity_defect_Nmm=err,
        Galerkin_identity_defect_relative_to_work=abs(err) / work,
        monotonic_work_observed=dw >= 0,
        measured_increment_below_one_percent=norm < 0.01,
    )


def controls():
    # Basis stretches, engineering shear and hydrostatic pressure, with
    # exact and floating derivatives on the same affine patch.
    x = np.vstack([np.zeros((1, 3)), np.eye(3)])
    transforms = np.eye(9).reshape(9, 3, 3)
    xs = np.repeat(x[None], len(transforms), axis=0)
    u = xs @ transforms
    v, s, en, force, _ = cell_terms(xs, u, [])
    exact = cell_terms(xs, u, np.arange(9))
    require(
        all(
            np.allclose(a, b, rtol=1e-14, atol=1e-13)
            for a, b in zip((v, s, en, force), exact[:4])
        ),
        "Exact gradients",
    )
    require(
        np.allclose(s[0], [LAM + 2 * MU, LAM, LAM, 0, 0, 0])
        and np.allclose(s[1], [0, 0, 0, MU, 0, 0])
        and np.allclose(s[2], [0, 0, 0, 0, MU, 0])
        and np.allclose(s[5], [0, 0, 0, 0, 0, MU])
        and np.allclose(en, density(s)),
        "Constitutive components",
    )
    require(
        np.allclose(vm(np.eye(6)), [1, 1, 1, *([math.sqrt(3)] * 3)])
        and vm(np.array([[2.0, 2.0, 2.0, 0.0, 0.0, 0.0]]))[0] == 0,
        "von Mises controls",
    )
    require(
        percentile(np.array([1.0, 4.0, 2.0]), np.array([6.0, 1.0, 13.0])) == 2.0,
        "Weighted rank",
    )
    require(not cell_terms(xs, np.ones_like(u), [1])[1].any(), "Translation")
    # Three parents share one interior edge. Build the two dense controls
    # using separate engineering-shear B matrices and positive volumes.
    v0 = np.array(
        [
            [0.0, 0.0, -1.0],
            [0.0, 0.0, 1.0],
            [1.0, 0.0, 0.0],
            [0.0, 1.0, 0.0],
            [-1.0, -1.0, 0.0],
        ]
    )
    t0 = np.array([[0, 1, 2, 3], [0, 1, 3, 4], [0, 1, 4, 2]])
    parents = np.array([2, 0, 1])
    t1 = np.vstack([t0, t0[parents]])
    t1[:3, 1] = 5
    t1[3:, 0] = 5
    v1 = np.vstack([v0, v0[0] + 0.375 * (v0[1] - v0[0])])
    fixed = np.array([0, 2, 3, 4])
    load = np.array([[1.0, 2.0, -5.0]])
    ids = np.array([1])

    def solve(verts, tets):
        k = np.zeros((3 * len(verts),) * 2)
        f = np.zeros(len(k))
        f[3:6] = load[0]
        d = np.zeros((6, 6))
        d[:3, :3] = LAM
        d[range(6), range(6)] += [2 * MU] * 3 + [MU] * 3
        for tet in tets:
            m = np.column_stack([np.ones(4), verts[tet]])
            b = np.zeros((6, len(k)))
            for node, (i, j, l) in zip(tet, np.linalg.inv(m)[1:].T):
                b[:, 3 * node : 3 * node + 3] = [
                    [i, 0, 0],
                    [0, j, 0],
                    [0, 0, l],
                    [j, i, 0],
                    [l, 0, i],
                    [0, l, j],
                ]
            k += np.linalg.det(m) / 6 * b.T @ d @ b
        free = np.flatnonzero(~np.isin(np.arange(len(k)) // 3, fixed))
        sol = np.zeros_like(f)
        sol[free] = np.linalg.solve(k[np.ix_(free, free)], f[free])
        return sol.reshape(-1, 3), (k @ sol).reshape(-1, 3)

    u0, r0 = solve(v0, t0)
    u1, r1 = solve(v1, t1)
    s0 = np.empty((3, 6))
    s1 = np.empty((6, 6))
    coarse, _, reactions = measure(v0, t0, u0, np.array([0]), fixed, ids, load, s0)
    fine, energy, fine_reactions = measure(
        v1, t1, u1, np.array([0]), fixed, ids, load, s1, {"base": (s0, parents)}
    )
    jump = increment(coarse, fine, energy["base"])
    require(
        np.allclose(reactions, r0[fixed], rtol=1e-11, atol=1e-12)
        and np.allclose(fine_reactions, r1[fixed], rtol=1e-11, atol=1e-12)
        and coarse["global_equilibrium_and_energy_passed"]
        and fine["global_equilibrium_and_energy_passed"]
        and fine["free_residual_l2_N"] < 1e-12
        and jump["normalized_energy_difference"] > 0
        and jump["Galerkin_identity_defect_relative_to_work"] < 1e-12,
        "Dense nested reference",
    )
    projected = np.vstack([u0, u0[0] + 0.375 * (u0[1] - u0[0])])
    invalid, zero, _ = measure(
        v1, t1, projected, np.array([0]), fixed, ids, load, s1, {"base": (s0, parents)}
    )
    require(
        zero["base"] < 1e-28 and invalid["free_residual_l2_N"] > 0.1,
        "Unequilibrated prolongation",
    )
    perturbed, _, _ = measure(v1, t1, 2 * u1, np.array([0]), fixed, ids, load, s1)
    require(
        not perturbed["global_equilibrium_and_energy_passed"],
        "Perturbed response accepted",
    )
    return dict(
        exact_gradients=True,
        affine_basis_cases=9,
        engineering_shear=True,
        weighted_rank=True,
        dense_nested_increment=jump,
        zero_prolongation_energy=True,
        unequilibrated_prolongation_residual_N=invalid["free_residual_l2_N"],
        doubled_displacement_rejected=True,
    )


def inputs(data, planpath, geo):
    folder = data / "geometry-h10-selection-004"
    population = folder / "population-verified.json"
    require(sha(population) == POPULATION_SHA, "H10 population changed")
    protected = np.array(json.loads(population.read_text())["cells_at_or_above_1e6"])
    require(len(np.unique(protected)) == 135, "Protected population")
    with np.load(folder / "serialized-volume.npz") as db:
        v0, c0 = db["vertices"], db["tetrahedra"]
    require(
        hashlib.sha256(v0).hexdigest()
        == "3b953e3b8cb61d11fa0c91c0d310b677b6c4e4598928e183db03c8cdd7d35d8c"
        and hashlib.sha256(c0).hexdigest()
        == "1eba4ad07d118d63588f2d793a09972666abc547090279a1a734157f3f6349dc",
        "H10 serialized mesh changed",
    )
    assembly = geo / "assembly.json"
    report = json.loads(assembly.read_text())
    require(
        report["status"] == "both_frames_and_complete_deck_verified"
        and report["plan_sha256"] == sha(planpath)
        and report["load_decks_sha256"] == DECK_SHA,
        "Assembly, load or plan mismatch",
    )
    contract = report["contract"]
    v1 = np.load(geo / "decoded/vertices.npy", mmap_mode="r")
    c1 = np.load(geo / "decoded/cells.npy", mmap_mode="r")
    require(
        v1.dtype == np.float64
        and c1.dtype == np.int64
        and v1.shape == (contract["vertex_count"], 3)
        and c1.shape == (contract["element_count"], 4)
        and hashlib.sha256(v1).hexdigest() == contract["serialized_vertex_bytes_sha256"]
        and hashlib.sha256(c1).hexdigest() == contract["connectivity_i8_bytes_sha256"]
        and np.array_equal(v1[: len(v0)].view("u8"), v0.view("u8")),
        "H11 mesh mismatch",
    )
    with np.load(planpath) as plan:
        parents = plan["parents"]
        kids = plan["children"]
        require(
            len(parents) == len(c1) - len(c0) == len(np.unique(parents))
            and parents.min() >= 0
            and parents.max() < len(c0)
            and not np.isin(protected, parents).any(),
            "Split parent roster",
        )
        require(
            np.array_equal(
                v1[len(v0) :].view("u8"), plan["serialized_points"].view("u8")
            )
            and np.array_equal(c1[parents], kids[::2])
            and np.array_equal(c1[len(c0) :], kids[1::2]),
            "H11 parent-to-children mismatch",
        )
        untouched = np.ones(len(c0), dtype=bool)
        untouched[parents] = False
        for i in range(0, len(c0), BLOCK):
            use = np.flatnonzero(untouched[i : i + BLOCK]) + i
            require(np.array_equal(c1[use], c0[use]), "Untouched cell changed")
    return (
        (v0, c0),
        (v1, c1),
        parents,
        protected,
        dict(
            assembly_sha256=sha(assembly),
            plan_sha256=report["plan_sha256"],
            H11=contract,
            protected_sha256=POPULATION_SHA,
        ),
    )


def loads(data, geo, case, nv):
    p = data / f"packet019-build/assessment-{case}"
    load = p / f"{case}-serialized-loads.npz"
    groups = p / "groups.npz"
    contract = p / "report.json"
    require(
        sha(load) == LOAD_SHA[case]
        and sha(groups) == GROUP_SHA
        and sha(contract) == REPORT_SHA
        and sha(geo / f"{case}.inp") == DECK_SHA[case],
        "Case inputs changed",
    )
    material = json.loads(contract.read_text())["material"]
    require((material["E_MPa"], material["nu"]) == (E, NU), "Material changed")
    with np.load(load) as f, np.load(groups) as g:
        ids, force, fixed = f["node_indices"], f["force_N"], g["fixed"].astype("i8")
    require(
        len(np.unique(fixed)) == len(fixed) == 14064
        and len(np.unique(ids)) == len(ids) == 4486
        and not np.isin(ids, fixed).any()
        and max(ids.max(), fixed.max()) < nv,
        "Load/support node mismatch",
    )
    require(
        np.array_equal(np.fromfile(geo / "fixed.bin", dtype="<i4"), fixed),
        "Solver support nodes differ",
    )
    rhs = np.loadtxt(geo / f"{case}.rhs")
    require(
        np.array_equal(rhs[:, 0], np.repeat(ids, 3))
        and np.array_equal(rhs[:, 1], np.tile([0, 1, 2], len(ids)))
        and np.array_equal(rhs[:, 2], force.ravel()),
        "Solver force vector differs",
    )
    return fixed, ids, force


def read_solver(run, case, nv):
    path = run / f"u{case}.bin"
    require(path.stat().st_size == nv * 24, "Field size mismatch")
    arr = np.fromfile(path, dtype="<f8").reshape(nv, 3)
    pin = hashlib.sha256(arr).hexdigest()
    require(pin == sha(path), "Displacement file changed while reading")
    return arr, pin


def stress_storage(out, name, n, keep):
    if keep:
        return np.lib.format.open_memmap(
            out / name, mode="w+", dtype="<f8", shape=(n, 6)
        )
    return np.empty((n, 6), dtype="<f8")


def write_npy(path, value):
    with path.open("xb") as f:
        np.save(f, value, allow_pickle=False)


def solve_case(case, args, coarse, fine, parents, protected, public):
    start = time.monotonic()
    out, data = args.output, args.data_root
    v0, c0 = coarse
    v1, c1 = fine
    fixed, ids, load = loads(data, args.geometry, case, len(v0))
    field = args.output.parent / f"local-data/h10-{case}.npy"
    require(sha(field) == CACHE_SHA[case], "H10 recorded displacement cache changed")
    u0 = np.load(field, mmap_mode="r")
    require(u0.shape == v0.shape, "H10 displacement count")
    u1, pin = read_solver(args.run, case, len(v1))
    s0 = stress_storage(out, f"stress-h10-{case}.npy", len(c0), args.retain_h10)
    old, _, _ = measure(
        v0, c0, u0, protected, fixed, ids, load, s0, label=f"H10 {case}"
    )
    diag = public[case]["native_replay_scalar_diagnostics"]["fine"]["external_work_Nmm"]
    require(
        old["external_work_Nmm"] == diag["local"]
        and diag["local"] - diag["native"] == diag["difference"],
        "H10 work does not reproduce independently replayed scalar",
    )
    old["native_work_Nmm"] = diag["native"]
    old["reconstructed_minus_native_compliance_energy_Nmm"] = (
        old["compliance_energy_Nmm"]
        - public[case]["native_replay_scalar_diagnostics"]["fine"][
            "independent_stress_compliance_energy_Nmm"
        ]["native"]
    )
    old["reconstructed_minus_native_p95_MPa"] = (
        old["VM_volume_weighted_p95_MPa"]
        - public[case]["metrics"]["VM_volume_weighted_p95_MPa"]["refined"]
    )
    if args.retain_h10:
        s0.flush()
        old["stress_npy_sha256"] = sha(out / f"stress-h10-{case}.npy")
    result = dict(
        case=case,
        H10=old,
        H10_cache_sha256=CACHE_SHA[case],
        H11_u_sha256=pin,
        load_sha256=LOAD_SHA[case],
        groups_sha256=GROUP_SHA,
        deck_sha256=DECK_SHA[case],
    )
    comparisons = {"H10": (s0, parents)}
    if args.coarse_run:
        ua, pid = read_solver(args.coarse_run, case, len(v0))
        sa = stress_storage(out, "", len(c0), False)
        same, energy, _ = measure(
            v0,
            c0,
            ua,
            protected,
            fixed,
            ids,
            load,
            sa,
            {"baseline": (s0, None)},
            label=f"H10 alternate {case}",
        )
        same["u_sha256"] = pid
        result["H10_alternate"] = same
        result["H10_runtime_difference"] = increment(old, same, energy["baseline"])
        comparisons["H10_alternate"] = (sa, parents)
    name = f"stress-{case}.npy"
    s1 = stress_storage(out, name, len(c1), True)
    new, energies, reaction = measure(
        v1, c1, u1, protected, fixed, ids, load, s1, comparisons, label=f"H11 {case}"
    )
    s1.flush()
    new["stress_npy_sha256"] = sha(out / name)
    write_npy(out / f"reactions-{case}.npy", reaction)
    new["reactions_npy_sha256"] = sha(out / f"reactions-{case}.npy")
    result["H11"] = new
    for base, delta in energies.items():
        result[f"{base}_to_H11"] = increment(result[base], new, delta)
    result["packet_global_checks_passed"] = all(
        result[k]["global_equilibrium_and_energy_passed"] for k in (*comparisons, "H11")
    )
    result["seconds"] = time.monotonic() - start
    save(out / f"{case}.json", result)
    print(
        case,
        "increment %",
        result["H10_to_H11"]["increment_percent"],
        "free residual / load",
        new["free_residual_relative_l2"],
        "global checks",
        result["packet_global_checks_passed"],
        flush=True,
    )
    return result


def main():
    start = time.monotonic()
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("data_root", "plan", "geometry", "run", "output"):
        parser.add_argument(name, type=Path)
    parser.add_argument(
        "--coarse-run", type=Path, help="Additional same-runtime H10 binary fields"
    )
    parser.add_argument(
        "--retain-h10",
        action="store_true",
        help="Also save cached H10 stress reconstructions",
    )
    args = parser.parse_args()
    args.output.mkdir(mode=0o700)
    tests = controls()
    save(args.output / "controls.json", tests)
    published = (
        ROOT.parents[3]
        / "docs/reports/carrier-h10-native-results-20261107/results.json"
    )
    require(sha(published) == PUBLIC_SHA, "Unexpected reference results")
    public = json.loads(published.read_text())["cases"]
    coarse, fine, parents, protected, source = inputs(
        args.data_root, args.plan, args.geometry
    )
    write_npy(
        args.output / "fixed.npy",
        loads(args.data_root, args.geometry, "gravity", len(coarse[0]))[0],
    )
    result = dict(
        scope="Full linear tetrahedral fields reconstructed from displacements on the serialized mesh. Solver provenance and algebraic acceptance reviewed separately.",
        source=source,
        public_H10_sha256=PUBLIC_SHA,
        script_sha256=sha(Path(__file__)),
        E_MPa=E,
        nu=NU,
        numpy_version=np.__version__,
        stress_order=["xx", "yy", "zz", "xy", "xz", "yz"],
        stress_units="MPa",
        stress_arrays="C order float64 in cell order, tensile positive, physical shear",
        reactions="N, one vector per row of fixed.npy (zero-based node IDs)",
        global_checks="Relative strain and compliance energy, force and moment at 1e-4. Free residual and Galerkin defect reported separately.",
        mass_limit=None,
        strength_qualified=False,
        pointwise_stress_converged=False,
        manufacturing_authorized=False,
        spatial_convergence_demonstrated=False,
        criterion="Two successive complete same-load relative energy increments strictly below 1% for both cases.",
        cases={},
    )
    for case in CASES:
        result["cases"][case] = solve_case(
            case, args, coarse, fine, parents, protected, public
        )
    ok = all(c["packet_global_checks_passed"] for c in result["cases"].values())
    result.update(
        status="complete_two_case_reconstruction_global_checks_passed"
        if ok
        else "global_checks_refused",
        elapsed_seconds=time.monotonic() - start,
        macOS_peak_rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
    )
    save(args.output / "result.json", result)
    return 0 if ok else 2


if __name__ == "__main__":
    raise SystemExit(main())
