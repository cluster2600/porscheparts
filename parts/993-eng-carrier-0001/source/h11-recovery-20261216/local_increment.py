"""Restricted internal-node relaxation on nested 993 carrier meshes, in mm and N.

Read the complete XZ files only for their published SHA-256. The displacement
prefix is the only decompressed section needed. This is a local diagnostic,
never a substitute for either of the two successive full-field increments.
"""

import argparse
import hashlib
import json
import lzma
import math
import os
import resource
import signal
import time
from pathlib import Path

for var in (
    "OPENBLAS_NUM_THREADS",
    "MKL_NUM_THREADS",
    "VECLIB_MAXIMUM_THREADS",
    "OMP_NUM_THREADS",
):
    os.environ[var] = "1"
import numpy as np

CASES = ("gravity", "combined")
COUNTS = {9: 4881980, 10: 5039930}
# Public H9 print17-gravity-recovery, print17-combined and H10 results.json.
SOURCES = {
    (9, "gravity"): (
        "046",
        "7d42446b88d3ddb4f24aaade37d57623c2ad4de01ce311fe9733967973c48d7e",
    ),
    (9, "combined"): (
        "047",
        "aaf1dc5ed534ff1f482c93e7002f89df9372801c7167af8ac69619cc6e673f13",
    ),
    (10, "gravity"): (
        "048",
        "12d85ad5de5dac2fc048e61a915f8f4296e8691f9573b6205e7f91c1fc3546b1",
    ),
    (10, "combined"): (
        "049",
        "18212367942fc304cb1f50d90edee00367c96bc29c94f0858c4c5b8a6a37ef51",
    ),
}
E, NU = 107000.0, 0.31
MU = E / (2 * (1 + NU))
LAM = E * NU / ((1 + NU) * (1 - 2 * NU))
BLOCK = 16384


def require(ok, why):
    if not ok:
        raise ValueError(why)


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def save(path, obj):
    with path.open("x") as out:
        json.dump(obj, out, allow_nan=False, indent=2)
        out.write("\n")


def source(data, level, case):
    tag, pin = SOURCES[level, case]
    return data / f"scientific-{case}-{tag}/current-{case}.dat.xz", pin


def extract(data, cache, level, case):
    path, pin = source(data, level, case)
    require(sha(path) == pin, "Encoded field SHA mismatch")
    n = COUNTS[level]
    u = np.empty((n, 3))
    with lzma.open(path, "rb") as f:
        head = [f.readline(512) for _ in range(9)]
        require(
            head[7].strip().startswith(b"displacements (vx,vy,vz) for set ALLN")
            and head[8] == b"\n",
            "Displacement header mismatch",
        )
        for i in range(0, n, BLOCK):
            end = min(i + BLOCK, n)
            b = f.read(89 * (end - i))
            require(
                len(b) == 89 * (end - i) and b[88::89] == b"\n" * (end - i),
                "Row width mismatch",
            )
            a = np.fromstring(b.decode("ascii"), sep=" ").reshape(end - i, 4)
            require(
                np.array_equal(a[:, 0], np.arange(i + 1, end + 1)),
                "Unordered displacement IDs",
            )
            u[i:end] = a[:, 1:]
        require(
            f.readline() == b"\n" and f.readline().strip().startswith(b"forces ("),
            "Missing next section",
        )
    require(np.isfinite(u).all(), "Non-finite displacement")
    output = cache / f"h{level}-{case}.npy"
    with output.open("xb") as f:
        np.save(f, u, allow_pickle=False)
    info = dict(level=level, case=case, xz_sha256=pin, rows=n, u_npy_sha256=sha(output))
    save(output.with_suffix(".json"), info)
    print(info, flush=True)


def prepare(data, cache):
    cache.mkdir(mode=0o700)
    for lev in (10, 9):
        for case in CASES:
            extract(data, cache, lev, case)


def field(data, cache, level, case, vertices, reference):
    path = cache / f"h{level}-{case}.npy"
    info = json.loads(path.with_suffix(".json").read_text())
    require(
        info["xz_sha256"] == source(data, level, case)[1]
        and sha(path) == info["u_npy_sha256"] == DISPLACEMENT_SHA[level, case],
        "Cached displacement SHA mismatch",
    )
    u = np.load(path, mmap_mode="r")
    require(u.shape == (COUNTS[level], 3), "Displacement count")
    phase = "fine" if level == 10 else "coarse"
    receipt = data / f"h10-full-comparison-{case}-001/{phase}/result/assessment.json"
    require(sha(receipt) == ASSESSMENT_SHA[level, case], "Assessment SHA")
    assessment = json.loads(receipt.read_text())
    pins = assessment["payload_source_sha256"]
    contract = assessment["derived_geometry_contract"]
    require(
        hashlib.sha256(vertices[: len(u)]).hexdigest()
        == contract["serialized_vertex_bytes_sha256"],
        "Serialized vertices differ",
    )
    inputs = data / f"packet0{level + 9}-build/assessment-{case}"
    for name in ("groups.npz", f"{case}-serialized-loads.npz", "report.json"):
        require(sha(inputs / name) == pins[name], f"Payload changed: {name}")
    material = json.loads((inputs / "report.json").read_text())["material"]
    require((material["E_MPa"], material["nu"]) == (E, NU), "Elastic law differs")
    with np.load(inputs / "groups.npz") as group:
        fixed = group["fixed"]
        require(len(fixed) == 14064 and not np.any(u[fixed]), "Fixed translations")
    with np.load(inputs / f"{case}-serialized-loads.npz") as load:
        work = float((u[load["node_indices"]] * load["force_N"]).sum())
    key = "source" if level == 9 else "refined"
    diag = reference[case]["native_replay_scalar_diagnostics"][phase][
        "external_work_Nmm"
    ]
    native = reference[case]["metrics"]["external_work_Nmm"][key]
    require(
        native == diag["native"] == assessment["external_work_Nmm"]
        and work == diag["local"]
        and work - native == diag["difference"],
        "Recorded work does not replay",
    )
    info.update(
        work_Nmm=native,
        replayed_work_Nmm=work,
        load_sha256=pins[f"{case}-serialized-loads.npz"],
        groups_sha256=pins["groups.npz"],
    )
    return u, info


DISPLACEMENT_SHA = {
    (9, "gravity"): "42ab617dfc5f3218e0b7fdc57d8191591b1a91891cbdef7c54e12696202c3a1f",
    (9, "combined"): "79232021980356b48756684e83b277ecbca605dd31e860380b02b015d258e8b5",
    (10, "gravity"): "2a081fb293eadea768f7be98d5847fa08f1124af83a5dad2a166f339e07bd398",
    (
        10,
        "combined",
    ): "b3fad0703ab70f0d0429c19fb1b8de065101b5b5e206f431de14e7f7ef9d6ff0",
}
ASSESSMENT_SHA = {
    (9, "gravity"): "cf5bb16123435d1d6498650498a1e5fc3849ee2df0576cc56f03ac77e41ab31b",
    (9, "combined"): "9c896e12c6b1a0374b07b7e5fb02d58ad5779fecab10b346cc21809a2557d597",
    (10, "gravity"): "e5051a95e8c389d81de549054691dc1122dae91ca5b86a7e1db405ca0a855e02",
    (
        10,
        "combined",
    ): "756a9a3a607a55aa4e99b39159e4d782faf86398f97f8e7306ad3ed8b29afd08",
}


def star_terms(x, u, t):
    """Parent ordering A,B,C,D; u shape (parents, 4, 3, cases).

    On A's child the added shape function has gradient grad(N_B)/t
    and volume V*t, and on B's child grad(N_A)/(1-t), volume V*(1-t).
    For the affine prolongation u, the residual thus uses the parent
    stress multiplied by V*(grad(N_A)+grad(N_B)). No displacement
    interpolation or child-level cancellation is needed for that term.
    """
    d = x[:, 1:] - x[:, :1]
    vol = np.abs(np.linalg.det(d)) / 6
    require(np.isfinite(vol).all() and (vol > 0).all(), "Degenerate parent")
    g = np.linalg.inv(d)
    gb = g[:, :, 0]
    ga = -g.sum(axis=2)
    h = (
        np.einsum("ni,nj->nij", gb, gb) / t[:, None, None]
        + np.einsum("ni,nj->nij", ga, ga) / (1 - t)[:, None, None]
    )
    k = (LAM + MU) * h
    k[:, range(3), range(3)] += MU * np.trace(h, axis1=1, axis2=2)[:, None]
    # G[j,i] = d u_i/d x_j
    grad = np.einsum("nji,nick->njck", g, u[:, 1:] - u[:, :1])
    stress = MU * (grad + grad.swapaxes(1, 2))
    stress[:, range(3), range(3)] += LAM * np.einsum("niik->nk", grad)[:, None]
    force = -np.einsum("nijk,ni->njk", stress, ga + gb)
    return k * vol[:, None, None], force * vol[:, None, None]


def reference_children(x, u, t):
    """Independent child assembly via engineering shear strains."""
    c = np.zeros((6, 6))
    c[:3, :3] = LAM
    c[range(6), range(6)] += [2 * MU] * 3 + [MU] * 3
    k, r = np.zeros((3, 3)), np.zeros((3, u.shape[-1]))
    for j in (0, 1):
        y, w = x.copy(), u.copy()
        y[j] = x[0] + t * (x[1] - x[0])
        w[j] = u[0] + t * (u[1] - u[0])
        a = np.column_stack([np.ones(4), y])
        basis = np.linalg.inv(a)[1:].T
        b = np.zeros((6, 12))
        for i, (p, q, z) in enumerate(basis):
            b[:, 3 * i : 3 * i + 3] = [
                [p, 0, 0],
                [0, q, 0],
                [0, 0, z],
                [q, p, 0],
                [0, z, q],
                [z, 0, p],
            ]
        full = (abs(np.linalg.det(a)) / 6) * b.T @ c @ b
        rows = slice(3 * j, 3 * j + 3)
        k += full[rows, rows]
        r -= full[rows] @ w.reshape(12, -1)
    return k, r


def controls():
    rng = np.random.default_rng(84911)
    x = rng.normal(size=(32, 4, 3))
    u = rng.normal(size=(32, 4, 3, 2))
    t = np.tile([0.5, 0.125, 1 / 3, 13 / 16], 8)
    k, r = star_terms(x, u, t)
    for i in range(len(x)):
        kk, rr = reference_children(x[i], u[i], t[i])
        require(
            np.allclose(kk, k[i], rtol=1e-10, atol=1e-7)
            and np.allclose(rr, r[i], rtol=1e-10, atol=1e-7),
            "Independent child operator",
        )
    z = np.zeros((3, 4, 3))
    z[:, 0, 2], z[:, 1, 2] = -1, 1
    z[:, 2] = [[1, 0, 0], [0, 1, 0], [-1, -1, 0]]
    z[:, 3] = np.roll(z[:, 2], -1, axis=0)
    v = z @ rng.normal(size=(3, 3)) + rng.normal(size=3)
    _, rr = star_terms(z, v[..., None], np.full(3, 0.375))
    require(np.linalg.norm(rr.sum(axis=0)) < 1e-8, "Affine patch")
    _, zero = star_terms(x, np.ones_like(u), t)
    require(not zero.any(), "Translation invariance")
    return dict(
        independent_12x12_child_assemblies=64,
        affine_closed_patch=True,
        rigid_translation=True,
    )


def sorted_rows(a):
    return np.sort(np.ascontiguousarray(np.sort(a, axis=1)).view("V32").ravel())


def calibration_plan(folder, v, cells):
    splits = folder / "split-proposal.npz"
    edges = folder / "edge-fractions.npz"
    require(
        sha(splits)
        == "a5bf8e6a1403008900d00803abd1a36ebfb921107b5d2636238e1c768f8162c6"
        and sha(edges)
        == "c1e88fedf88dc8571395c073a48ac85e02eb7a7f2972e8c592baac3cdd08abe7",
        "H10 split data",
    )
    n = COUNTS[9]
    with np.load(edges) as f, np.load(splits) as s:
        plan = {k: f[k] for k in f.files}
        plan.update(serialized_points=s["serialized_midpoints"], children=s["children"])
        ids = s["removed_cell_indices"]
    children = plan["children"]
    require(
        np.array_equal(plan["serialized_points"], v[n:]), "H10 calibration coordinates"
    )
    require(
        np.array_equal(cells[-len(ids) :], children[1::2])
        and np.array_equal(sorted_rows(cells[ids]), sorted_rows(children[::2])),
        "H10 calibration pairs",
    )
    # Undo the H10 bisections in parent order. Check the entire reconstructed
    # parent connectivity up to local permutation by matching each retained
    # pair to its original right endpoint.
    star = children[::2].max(axis=1) - n
    require((np.diff(star) >= 0).all(), "Unordered calibration stars")
    plan["offsets"] = np.r_[0, np.cumsum(np.bincount(star))]
    ordered = children[::2].copy()
    ordered[ordered >= n] = plan["edges"][star, 1]
    plan["parents"] = np.arange(len(ids))
    return plan, ordered


def evaluate(v, cells, plan, fields):
    n = len(v)
    p, e, offsets = (plan[k] for k in ("parents", "edges", "offsets"))
    child = plan["children"]
    ns = len(e)
    require(
        0 < len(p) <= 3039436
        and child.shape == (2 * len(p), 4)
        and e.shape == (ns, 2)
        and offsets.shape == (ns + 1,)
        and offsets[0] == 0
        and offsets[-1] == len(p)
        and np.all(np.diff(offsets) >= 3),
        "Star counts",
    )
    require(all(a.dtype == np.int64 for a in (p, e, offsets, child)), "Invalid indices")
    require(
        p.min() >= 0
        and p.max() < len(cells)
        and len(np.unique(p)) == len(p)
        and e.min() >= 0
        and e.max() < n
        and np.all(e[:, 0] < e[:, 1]),
        "Parent or edge index",
    )
    require(np.unique(e[:, 0] * n + e[:, 1]).size == ns, "Repeated edge")
    t = plan["numerators"] / plan["denominators"]
    require(np.all((t > 0) & (t < 1)), "Fraction outside edge")
    x = v[e]
    expected = x[:, 0] + t[:, None] * (x[:, 1] - x[:, 0])
    require(
        np.allclose(expected, plan["serialized_points"], rtol=0.0, atol=1e-12),
        "Rational point differs from serialized frame",
    )
    energies = np.empty((ns, len(CASES)))
    peak_delta = np.zeros(len(CASES))
    residual = 0.0
    for start in range(0, ns, 4096):
        stop = min(start + 4096, ns)
        lo, hi = offsets[start], offsets[stop]
        counts = np.diff(offsets[start : stop + 1])
        star = np.repeat(np.arange(start, stop), counts)
        a, b = e[star].T
        old = cells[p[lo:hi]]
        left = np.sort(child[2 * lo : 2 * hi : 2], axis=1)
        right = np.sort(child[2 * lo + 1 : 2 * hi : 2], axis=1)
        require(
            np.array_equal(left[:, 3], n + star)
            and np.array_equal(right[:, 3], n + star),
            "Star does not own child",
        )
        left[:, 3], right[:, 3] = b, a
        parent = np.sort(old, axis=1)
        require(
            np.array_equal(parent, np.sort(left, axis=1))
            and np.array_equal(parent, np.sort(right, axis=1)),
            "Child binding",
        )
        sides = old[(old != a[:, None]) & (old != b[:, None])].reshape(-1, 2)
        links = np.sort((sides + n * star[:, None]).ravel())
        require(
            np.array_equal(links[::2], links[1::2]) and (np.diff(links[::2]) > 0).all(),
            "Edge link degree differs from two",
        )
        ids = np.column_stack((a, b, sides))
        k, r = star_terms(v[ids], np.stack([u[ids] for u in fields], axis=-1), t[star])
        starts = offsets[start:stop] - lo
        k = np.add.reduceat(k, starts, axis=0)
        r = np.add.reduceat(r, starts, axis=0)
        chol = np.linalg.cholesky(k)
        delta = np.linalg.solve(chol.swapaxes(-1, -2), np.linalg.solve(chol, r))
        scale = np.linalg.norm(k, axis=(1, 2))[:, None] * np.linalg.norm(
            delta, axis=1
        ) + np.linalg.norm(r, axis=1)
        backward = np.linalg.norm(k @ delta - r, axis=1) / np.maximum(
            scale, np.finfo(float).tiny
        )
        require(np.all(backward <= 1e-12), "Local solve backward error")
        residual = max(residual, float(backward.max()))
        peak_delta = np.maximum(peak_delta, np.linalg.norm(delta, axis=1).max(axis=0))
        energies[start:stop] = np.einsum("nij,nij->nj", r, delta)
    require(
        np.isfinite(energies).all() and (energies >= 0).all(), "Invalid local energy"
    )
    result = dict(
        stars=ns,
        split_parents=len(p),
        interior_dofs=3 * ns,
        max_scaled_backward_error=residual,
        cases={},
    )
    for j, case in enumerate(CASES):
        gain = math.fsum(energies[:, j].tolist())
        result["cases"][case] = dict(
            squared_energy_norm_Nmm=gain,
            strain_energy_Nmm=0.5 * gain,
            max_local_correction_mm=float(peak_delta[j]),
        )
    return result


def run(data, cache, planpath):
    start = time.monotonic()
    tests = controls()
    published = (
        Path(__file__).resolve().parents[4]
        / "docs/reports/carrier-h10-native-results-20261107/results.json"
    )
    require(
        sha(published)
        == "9ad14fa903c40739a5217e2d853086c1381318ccb37d22da78b149471afa7d4b",
        "H10 public receipt changed",
    )
    ref = json.loads(published.read_text())["cases"]
    folder = data / "geometry-h10-selection-004"
    with np.load(folder / "serialized-volume.npz") as geom:
        v, cells = geom["vertices"], geom["tetrahedra"]
    mesh_sha = hashlib.sha256(cells).hexdigest()
    require(
        mesh_sha == "1eba4ad07d118d63588f2d793a09972666abc547090279a1a734157f3f6349dc",
        "H10 connectivity",
    )
    history, coarse = calibration_plan(folder, v, cells)
    inputs, fields = {}, {}
    for level in (9, 10):
        fields[level] = []
        inputs[f"H{level}"] = {}
        for case in CASES:
            u, info = field(data, cache, level, case, v, ref)
            fields[level].append(u)
            inputs[f"H{level}"][case] = info
            for tag in ("groups_sha256", "load_sha256"):
                require(info[tag] == inputs["H9"][case][tag], "Inconsistent loading")
    calibration = evaluate(v[: COUNTS[9]], coarse, history, fields[9])
    for case, row in calibration["cases"].items():
        full = ref[case]
        ratio = (
            row["strain_energy_Nmm"] / full["stress_difference_compliance_energy_Nmm"]
        )
        require(0 < ratio <= 1, "Local energy outside observed full-field energy")
        row.update(
            full_field_strain_energy_Nmm=full[
                "stress_difference_compliance_energy_Nmm"
            ],
            captured_fraction_of_full_energy=ratio,
            local_norm_over_H10_norm=math.sqrt(
                row["squared_energy_norm_Nmm"] / inputs["H10"][case]["work_Nmm"]
            ),
            full_increment_over_H10_norm=full["normalized_energy_difference"],
        )
    print("H9 to H10 control:", json.dumps(calibration), flush=True)
    del history, coarse
    report = dict(
        status="restricted_interior_vertex_relaxation_only",
        solver="Independent SPD 3x3 Cholesky solves on disjoint edge stars",
        scope="All old nodes frozen at the recorded displacement. No global re-equilibration, no error bound or spatial convergence claim.",
        E_MPa=E,
        nu=NU,
        thread_limit=1,
        controls=tests,
        inputs=inputs,
        public_H10_sha256=sha(published),
        script_sha256=sha(Path(__file__)),
        numpy_version=np.__version__,
        H10_serialized_connectivity_sha256=mesh_sha,
        H9_to_H10_calibration=calibration,
        full_H11_solved=False,
        spatial_convergence_demonstrated=False,
        mass_limit=None,
    )
    if planpath:
        identity = sha(planpath)
        with np.load(planpath, allow_pickle=False) as f:
            plan = {
                name: f[name]
                for name in (
                    "edges",
                    "parents",
                    "offsets",
                    "numerators",
                    "denominators",
                    "serialized_points",
                    "children",
                )
            }
        require(sha(planpath) == identity, "Plan changed")
        local = evaluate(v, cells, plan, fields[10])
        local["plan_sha256"] = identity
        for case, row in local["cases"].items():
            row["local_norm_over_H10_norm"] = math.sqrt(
                row["squared_energy_norm_Nmm"] / inputs["H10"][case]["work_Nmm"]
            )
        report["H10_to_H11_restricted"] = local
        print("H10 to H11 diagnostic:", json.dumps(local), flush=True)
    report.update(
        seconds=time.monotonic() - start,
        peak_rss_macos_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
    )
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("data_root", type=Path)
    parser.add_argument("plan", help='H11 NPZ plan or "-" for calibration only')
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    signal.alarm(900)
    require(not args.output.exists(), "Output already exists")
    cache = args.output.parent / "local-data"
    if not cache.exists():
        prepare(args.data_root, cache)
    report = run(args.data_root, cache, None if args.plan == "-" else Path(args.plan))
    save(args.output, report)


if __name__ == "__main__":
    main()
