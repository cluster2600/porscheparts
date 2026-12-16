"""Measure both full R-series fields and compute the next interior ranking.

    python -B restart_fields.py DATA_ROOT WORK RESTART --step 0

R0 is a separate baseline. No difference with H11 or H14 is counted.
Only the existing refinement tools use the numeric key 100 + step.
"""

import argparse
import hashlib
import json
import math
from pathlib import Path
import time

import compare12 as base
import compare_mixed
import full_compare as fc
import h12probe
import jumps
import level
import numpy as np
import provenance
from verify_plan import checked, require, sha

# The second replay initializes the cross-frame comparison before the loop.
# Its receipt differs only in the builder digest.
BASELINES = {
    "c69ae53fa657f682a488f51e20f5417c49b886e0f06a683c7d7e5ad924e133a8",
    "c7034e9f9464c8adc821adf72ae8b2806599765b84b8a2d0a90abfc076a643b7",
}
OFFSET = 100


def ranking_dir(root, step):
    return root / f"jumps-h{OFFSET + step}-1"


def graph_info(cells, vertices, fixed):
    free = np.ones(vertices, dtype=bool)
    free[fixed] = False
    n = int(free.sum())
    lower = h12probe.baseline(cells, free)
    size = 9 * (2 * lower - n)
    require(0 < size < 2**31, "Solver pattern exceeds int32")
    return dict(
        free_nodes=n,
        lower_blocks=lower,
        lower_block_bytes=72 * lower,
        symmetric_full_scalar_pattern=size,
        symmetric_full_scalar_pattern_fits_int32=True,
    )


def geometry(folder, assembly, parent):
    """Verify full boundaries, both archives and the ordered deck readback."""
    contract = assembly["contract"]
    for key, pre in (("original", ""), ("serialized", "serialized-")):
        frame = assembly["frames"][key]
        a = frame["audit"]
        checked(folder / (pre + "volume.npz"), frame["archive_sha256"])
        require(
            json.loads((folder / f"{key}-exact-volume.json").read_text()) == a
            and a["status"] == "exact_orientations_and_indexed_boundary_passed"
            and not a["error"]
            and a["exact_positive_cells"] == contract["element_count"]
            and a["oriented_boundary_faces"] == 5764688
            and a["cell_components"] == 1
            and a["unused_vertices"] == 0
            and 0 < a["minimum_interval_volume_lower_mm3"]
            and a["maximum_interval_volume_upper_mm3"] <= 0.5
            and frame["boundary_sha256"] == parent["frames"][key]["boundary_sha256"],
            "Geometry or exterior mismatch",
        )
    require(
        assembly["frames"]["original"]["archive_sha256"]
        == contract["source_volume_sha256_provenance_only"]
        and assembly["checker_sha256"] == parent["checker_sha256"]
        and assembly["decoder_sha256"] == parent["decoder_sha256"],
        "Geometry provenance changed",
    )
    return base.decoded(folder, assembly)


def check_chain(root, step, kernel, verification, baseline):
    """Recheck the chain back to the pinned independent baseline."""
    pins = {}
    prior = None
    for n in range(step):
        key = f"R{n}"
        info, mark, assembly_pin, lower = h12probe.source_info(
            ranking_dir(root, n), OFFSET + n
        )
        assembly = base.receipt(root / f"geo{n}/assembly.json", assembly_pin)
        report = base.receipt(
            root / f"compare{n}/result.json", info["comparison_sha256"]
        )
        src = report["source"]
        require(
            report["step"] == info["step"] == key
            and report["status"] == base.SUCCESS
            and (n > 0 or assembly_pin == baseline)
            and src["baseline_sha256"] == baseline
            and src["assembly_sha256"] == assembly_pin
            and src[key] == info["mesh"] == assembly["contract"]
            and src["protected_npy_sha256"] == base.PROTECTED
            and src["full_compare_sha256"] == sha(Path(fc.__file__))
            and src["graph"]["lower_blocks"] == lower
            and src["solver"]
            == provenance.completed_solve(
                root / f"solve{n}", {"graph": src["graph"], "cells": info["cells"]}
            )
            and all(src[k] == v for k, v in pins.items())
            and info["verification_sha256"] == verification
            and info["sources"] == kernel,
            f"Broken {key} marking or solve history",
        )
        for case in fc.CASES:
            row = report["cases"][case]
            current = row[key]
            require(
                row["packet_global_checks_passed"]
                and current["global_equilibrium_and_energy_passed"]
                and current["external_work_Nmm"] == info["external_work_Nmm"][case]
                and current["stress_npy_sha256"] == info["stress_sha256"][case]
                and row["deck_sha256"] == fc.DECK_SHA[case],
                f"Invalid {key} field",
            )
            if prior:
                prev = f"R{n - 1}"
                require(
                    all(
                        row[k] == prior["cases"][case][k]
                        for k in (prev, prev + "_u_sha256")
                    ),
                    "Inconsistent preceding solution",
                )
                verified_increment(row, n)
        prior = report
        pins = {
            "previous_assembly_sha256": assembly_pin,
            "previous_comparison_sha256": info["comparison_sha256"],
            "previous_marking_sha256": mark,
        }
    return prior, pins


def verified_increment(row, step):
    require(step > 0, "R0 has no increment")
    prev, key = f"R{step - 1}", f"R{step}"
    delta = row[f"{prev}_to_{key}"]
    require(
        delta
        == fc.increment(
            row[prev], row[key], delta["stress_difference_compliance_energy_Nmm"]
        ),
        "Inconsistent energy increment",
    )
    return delta["measured_increment_below_one_percent"]


def bind_step(root, step, assembly, fine, protected, pins):
    previous = root / f"geo{step - 1}"
    old = base.receipt(previous / "assembly.json", pins["previous_assembly_sha256"])
    pack = root / f"pack{step}"
    ver = base.receipt(pack / "verification.json", assembly["verification_sha256"])
    mapping = assembly["nesting"]
    added = mapping["edge_stars"] + mapping["face_stars"]
    planfile = pack / "plan.npz"
    base.validate_link(
        old,
        assembly | {"nesting": mapping | {"new_interior_nodes": added}},
        ver,
        sha(planfile),
        {
            "H11_assembly_sha256": pins["previous_assembly_sha256"],
            "H11_marking_sha256": pins["previous_marking_sha256"],
        },
    )
    require(
        ver["vertices"] == old["contract"]["vertex_count"] + added
        and ver["cells"] == old["contract"]["element_count"] + mapping["appended_cells"]
        and all(ver[k] == mapping[k] for k in ("edge_stars", "face_stars")),
        "Incorrect subdivision counts",
    )
    coarse = base.decoded(previous, old)
    with np.load(planfile, allow_pickle=False) as z:
        plan = {name: z[name] for name in z.files}
    require(
        compare_mixed.bind_plan(coarse, fine, plan, protected) == mapping,
        "Incomplete parent map",
    )
    checked(planfile, assembly["plan_sha256"])
    return coarse, plan["appended_parents"], ver


def measure_case(a, name, fine, protected, solver, out, prior, coarse, appended):
    n, root = a.step, a.restart
    key = f"R{n}"
    row = dict(
        case=name,
        load_sha256=fc.LOAD_SHA[name],
        groups_sha256=fc.GROUP_SHA,
        deck_sha256=fc.DECK_SHA[name],
    )
    load = fc.loads(a.data, root / f"geo{n}", name, len(fine[0]))
    require(np.array_equal(load[0], np.load(out / "fixed.npy")), "Support mismatch")
    comparisons = {}
    if n:
        prev = f"R{n - 1}"
        old_load = fc.loads(a.data, root / f"geo{n - 1}", name, len(coarse[0]))
        require(
            all(np.array_equal(x, y) for x, y in zip(load, old_load, strict=True)),
            "Load mismatch",
        )
        expected = prior["cases"][name]
        u0, pin0 = fc.read_solver(root / f"solve{n - 1}", name, len(coarse[0]))
        require(pin0 == expected[prev + "_u_sha256"], "Changed coarse displacement")
        s0 = fc.stress_storage(out, "", len(coarse[1]), False)
        old, _, r0 = fc.measure(
            *coarse, u0, protected, *old_load, s0, label=f"{prev} {name}"
        )
        old.update(
            stress_npy_sha256=base.header_digest(s0),
            reactions_npy_sha256=base.header_digest(r0),
        )
        require(old == expected[prev], "Coarse field replay differs")
        del u0
        row[prev], row[prev + "_u_sha256"] = old, pin0
        comparisons[prev] = (s0, appended)
    u, pin = fc.read_solver(root / f"solve{n}", name, len(fine[0]))
    path = out / f"stress-{name}.npy"
    stress = fc.stress_storage(out, path.name, len(fine[1]), True)
    fresh, energies, reaction = fc.measure(
        *fine, u, protected, *load, stress, comparisons, label=f"{key} {name}"
    )
    require(
        math.isclose(
            fresh["external_work_Nmm"], solver["work_Nmm"][name], rel_tol=1e-11
        ),
        "Solver work mismatch",
    )
    stress.flush()
    reactions = out / f"reactions-{name}.npy"
    fc.write_npy(reactions, reaction)
    fresh.update(stress_npy_sha256=sha(path), reactions_npy_sha256=sha(reactions))
    row[key], row[key + "_u_sha256"] = fresh, pin
    ok = fresh["global_equilibrium_and_energy_passed"]
    row["packet_global_checks_passed"] = ok
    if n:
        row[f"{prev}_to_{key}"] = fc.increment(row[prev], fresh, energies[prev])
    row["two_successive_increments_below_one_percent"] = bool(
        ok
        and n >= 2
        and verified_increment(row, n)
        and verified_increment(expected, n - 1)
    )
    fc.save(out / f"{name}.json", row)
    print(
        key,
        name,
        "global checks",
        ok,
        "external work",
        fresh["external_work_Nmm"],
        flush=True,
    )
    return row


def mark(root, n, fine, assembly, result, kernel, verification):
    """Pair every interior face of the newly solved serialized mesh."""
    start = time.monotonic()
    out = ranking_dir(root, n)
    out.mkdir(mode=0o700)
    key = f"R{n}"
    results = root / f"compare{n}"
    fields = {k: result["cases"][k][key] for k in fc.CASES}
    stress_hash = {k: v["stress_npy_sha256"] for k, v in fields.items()}
    work = {k: v["external_work_Nmm"] for k, v in fields.items()}
    stress = [
        np.load(
            checked(results / f"stress-{name}.npy", stress_hash[name]), mmap_mode="r"
        )
        for name in fc.CASES
    ]
    require(jumps.sources() == kernel, "Jump kernel changed")
    vectors, degree, counts = jumps.pair(*fine, stress)
    del degree, stress
    require(
        counts["boundary_faces"] == 5764688
        and all(
            counts["interior_faces"]
            == frame["audit"]["oppositely_oriented_interior_faces"]
            for frame in assembly["frames"].values()
        ),
        "Incomplete face pairing",
    )
    vectors.append(vectors[0] / work["gravity"] + vectors[1] / work["combined"])
    record = dict(
        status=f"complete_H{OFFSET + n}_interior_ranking",
        step=key,
        scope="Restarted mesh. The numeric H key is only a file index for the refinement tools.",
        verification_sha256=verification,
        sources=kernel,
        level_script_sha256=sha(Path(__file__)),
        source_assembly_sha256=result["source"]["assembly_sha256"],
        comparison_sha256=sha(results / "result.json"),
        mesh=assembly["contract"],
        lower_blocks=result["source"]["graph"]["lower_blocks"],
        E_MPa=fc.E,
        cells=len(fine[1]),
        vertices=len(fine[0]),
        counts=counts,
        vectors={},
        stress_sha256=stress_hash,
        external_work_Nmm=work,
        formula="Half h_f A_f ||(sigma_i - sigma_j) n_f||^2 / E to each adjacent cell",
        joint="gravity/W_gravity + combined/W_combined",
        boundary_residuals_included=False,
        convergence_claimed=False,
    )
    for name, arr in zip(h12probe.CASES, vectors, strict=True):
        total = math.fsum(arr)
        require(math.isfinite(total) and total > 0, "Invalid jump total")
        path = out / f"{name}-indicator.npy"
        fc.write_npy(path, arr)
        again = np.load(path, mmap_mode="r")
        require(
            again.dtype == arr.dtype and np.array_equal(arr, again),
            "Indicator readback",
        )
        record["vectors"][name] = dict(
            total=total,
            array_sha256=hashlib.sha256(arr).hexdigest(),
            npy_sha256=sha(path),
        )
        print(key, name, "indicator", total, flush=True)
    checked(root / f"geo{n}/assembly.json", record["source_assembly_sha256"])
    record["elapsed_seconds"] = time.monotonic() - start
    fc.save(out / "result.json", record)
    h12probe.source_info(out, OFFSET + n)
    print(record["status"], flush=True)


def run(a):
    start = time.monotonic()
    n, root = a.step, a.restart
    require(__debug__ and 0 <= n < OFFSET, "Use assertions and a valid restart step")
    jumps.HERE = a.work
    kernel, verification = level.verified_kernel(a.work)
    parent, _, protected, ancestry = base.history(a.work, a.data)
    roster = root / "protected.npy"
    if not roster.exists():
        with roster.open("xb") as stream:
            stream.write(checked(a.work / "protected.npy", base.PROTECTED).read_bytes())
    checked(roster, base.PROTECTED)
    baseline = sha(root / "geo0/assembly.json")
    require(baseline in BASELINES, "Wrong R0 assembly")
    original = base.receipt(root / "geo0/assembly.json", baseline)
    require(
        original["parent_assembly_sha256"] == ancestry["H11_assembly_sha256"]
        and original["protected_sha256"] == base.PROTECTED,
        "Wrong restart baseline",
    )
    prior, pins = check_chain(root, n, kernel, verification, baseline)
    geo = root / f"geo{n}"
    alias = root / f"geo{OFFSET + n}"
    if not alias.exists() and not alias.is_symlink():
        alias.symlink_to(geo.name, target_is_directory=True)
    require(alias.samefile(geo), "Wrong geometry alias")
    pin = sha(geo / "assembly.json")
    assembly = base.receipt(geo / "assembly.json", pin)
    fine = geometry(geo, assembly, parent)
    fixed = fc.loads(a.data, geo, "gravity", len(fine[0]))[0]
    coarse = appended = None
    if n:
        coarse, appended, ver = bind_step(root, n, assembly, fine, protected, pins)
        graph = ver["graph"]
    else:
        require(pin == baseline, "Wrong R0 assembly")
        graph = graph_info(fine[1], len(fine[0]), fixed)
        ver = dict(graph=graph, cells=len(fine[1]))
    require(
        graph["free_nodes"] * 3 == assembly["free_dofs"]
        and graph["lower_block_bytes"] == graph["lower_blocks"] * 72
        and graph["symmetric_full_scalar_pattern"]
        == 9 * (2 * graph["lower_blocks"] - graph["free_nodes"])
        < 2**31,
        "Invalid sparse graph",
    )
    solver = provenance.completed_solve(root / f"solve{n}", ver)
    source = dict(
        **pins,
        **{f"R{n}": assembly["contract"]},
        assembly_sha256=pin,
        baseline_sha256=baseline,
        parent_h11_assembly_sha256=ancestry["H11_assembly_sha256"],
        protected_sha256=fc.POPULATION_SHA,
        protected_npy_sha256=base.PROTECTED,
        graph=graph,
        solver=solver,
        full_compare_sha256=sha(Path(fc.__file__)),
        plan_sha256=assembly.get("plan_sha256"),
        verification_sha256=assembly.get("verification_sha256"),
        nested_connectivity=assembly.get("nesting"),
    )
    out = root / f"compare{n}"
    out.mkdir(mode=0o700)
    fc.save(out / "controls.json", fc.controls())
    fc.write_npy(out / "fixed.npy", fixed)
    cases = {
        case: measure_case(
            a, case, fine, protected, solver, out, prior, coarse, appended
        )
        for case in fc.CASES
    }
    ok = all(row["packet_global_checks_passed"] for row in cases.values())
    done = all(
        row["two_successive_increments_below_one_percent"] for row in cases.values()
    )
    result = dict(
        status=base.SUCCESS if ok else "global_checks_refused",
        step=f"R{n}",
        scope="R0 is an independent remeshed baseline. Only complete nested R-series increments count.",
        criterion="Two consecutive complete increments strictly below 1% for both loads.",
        source=source,
        cases=cases,
        stress_order=["xx", "yy", "zz", "xy", "xz", "yz"],
        stress_units="MPa",
        E_MPa=fc.E,
        nu=fc.NU,
        mass_limit=None,
        script_sha256=sha(Path(__file__)),
        numpy_version=np.__version__,
        two_successive_increments_below_one_percent=done,
        pointwise_stress_converged=False,
        strength_qualified=False,
        manufacturing_authorized=False,
        elapsed_seconds=time.monotonic() - start,
    )
    checked(geo / "assembly.json", pin)
    fc.save(out / "result.json", result)
    require(ok, "Global checks failed")
    del coarse, appended
    mark(root, n, fine, assembly, result, kernel, verification)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for key in ("data", "work", "restart"):
        p.add_argument(key, type=Path)
    p.add_argument("--step", type=int, required=True)
    run(p.parse_args())
