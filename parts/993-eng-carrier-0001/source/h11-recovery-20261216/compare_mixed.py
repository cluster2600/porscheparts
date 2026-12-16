"""Replay two consecutive full P1 fields after mixed edge and face refinement.

python -Bu compare_mixed.py DATA WORK PLAN GEOMETRY RUN OUTPUT --level 13
The target level is H13 or higher. By default verification.json is next to
PLAN. Each preceding source uses geoN, solveN, compareN and jumps-hN-1 in WORK.
"""

import argparse
import math
import resource
import time
from pathlib import Path

import compare12 as base

# isort: split
import full_compare as fc
import level
import mixed
import numpy as np
import provenance
import verify_plan as vp
from h12probe import source_info


def history(work, data_root, target):
    """Bind every comparison and marking to the published H12 ancestry."""
    kernel, verification = provenance.h10(work)
    pins = {}
    previous_cases = None
    for number in range(12, target):
        key = f"H{number}"
        ranking, pin, assembly_pin, lower = source_info(
            work / f"jumps-h{number}-1", number
        )
        assembly = base.receipt(work / f"geo{number}/assembly.json", assembly_pin)
        comparison_pin = ranking["comparison_sha256"]
        prior = base.receipt(work / f"compare{number}/result.json", comparison_pin)
        source = prior["source"]
        records = level.review(prior, assembly, number)
        if previous_cases is not None:
            coarse = f"H{number - 1}"
            fc.require(
                all(
                    prior["cases"][name][coarse] == previous_cases[name][coarse]
                    and prior["cases"][name][coarse + "_u_sha256"]
                    == previous_cases[name][coarse + "_u_sha256"]
                    for name in fc.CASES
                ),
                "Previous comparison contains a different baseline",
            )
        previous_cases = prior["cases"]
        fc.require(
            all(source[k] == v for k, v in pins.items())
            and source["assembly_sha256"] == assembly_pin
            and source["graph"]["lower_blocks"] == lower
            and source["solver"]
            == provenance.completed_solve(
                work / f"solve{number}",
                {"graph": source["graph"], "cells": ranking["cells"]},
            )
            and source["protected_sha256"] == fc.POPULATION_SHA
            and source["full_compare_sha256"] == fc.sha(Path(fc.__file__))
            and ranking["mesh"] == source[key]
            and ranking["verification_sha256"] == verification
            and ranking["sources"] == kernel["sources"]
            and all(
                records[k]["stress_npy_sha256"] == ranking["stress_sha256"][k]
                and records[k]["external_work_Nmm"] == ranking["external_work_Nmm"][k]
                for k in fc.CASES
            ),
            f"Broken {key} comparison or marking ancestry",
        )
        pins = {
            key + "_assembly_sha256": assembly_pin,
            key + "_comparison_sha256": comparison_pin,
            key + "_marking_sha256": pin,
        }
    roster = base.receipt(
        data_root / "geometry-h10-selection-004/population-verified.json",
        fc.POPULATION_SHA,
    )
    protected = np.load(
        vp.checked(work / "protected.npy", base.PROTECTED), allow_pickle=False
    )
    fc.require(
        len(np.unique(protected)) == 135
        and np.array_equal(protected, roster["cells_at_or_above_1e6"]),
        "Protected population changed",
    )
    return assembly, prior, protected, pins


def exact_faces(vertices, faces, weights, points):
    """Check the barycentric identities with exact integer-scaled dyadics."""
    fc.require(
        weights.shape == faces.shape == (len(points), 3)
        and weights.dtype == np.int64
        and (weights > 0).all()
        and np.isfinite(points).all(),
        "Invalid face weights or coordinates",
    )
    for i in range(0, len(faces), fc.BLOCK):
        sl = slice(i, i + fc.BLOCK)
        for triangle, coeff, point in zip(
            vertices[faces[sl]].tolist(),
            weights[sl].tolist(),
            points[sl].tolist(),
            strict=True,
        ):
            for a, b, c, x in zip(*triangle, point, strict=True):
                an, ad = a.as_integer_ratio()
                bn, bd = b.as_integer_ratio()
                cn, cd = c.as_integer_ratio()
                xn, xd = x.as_integer_ratio()
                scale = max(ad, bd, cd, xd)
                fc.require(
                    coeff[0] * an * (scale // ad)
                    + coeff[1] * bn * (scale // bd)
                    + coeff[2] * cn * (scale // cd)
                    == sum(coeff) * xn * (scale // xd),
                    "Inexact point on parent face",
                )


def bind_plan(coarse, fine, plan, protected):
    vertices, cells = coarse
    refined, children = fine
    count = len(plan["edges"])
    points = plan["serialized_points"]
    ns = count + len(plan["faces"])
    fc.require(
        points.shape == plan["points"].shape == (ns, 3)
        and points.dtype == plan["points"].dtype == np.float64
        and np.array_equal(refined[: len(vertices)].view("u8"), vertices.view("u8"))
        and np.array_equal(refined[len(vertices) :].view("u8"), points.view("u8"))
        and not np.isin(protected, plan["parents"]).any(),
        "Serialized coordinates or protected cells differ",
    )
    nesting = mixed.check_map(cells, children, plan, len(vertices))
    numer, denom = plan["numerators"], plan["denominators"]
    fc.require(
        numer.dtype == denom.dtype == np.int64
        and numer.shape == denom.shape == (count,)
        and ((numer > 0) & (numer < denom)).all(),
        "Invalid split fraction",
    )
    vp.exact_points(vertices, plan["edges"], numer, denom, points[:count])
    exact_faces(vertices, plan["faces"], plan["face_numerators"], points[count:])
    return nesting


def inputs(args):
    previous, target = f"H{args.level - 1}", f"H{args.level}"
    old, prior, protected, pins = history(args.work, args.data_root, args.level)
    assembly = args.geometry / "assembly.json"
    pin = fc.sha(assembly)
    new = base.receipt(assembly, pin)
    ver = base.receipt(args.verification, new["verification_sha256"])
    # Reuse the H12 checks for both exact boundary audits, protected cells,
    # marking fractions and load-independent graph dimensions. Each mixed
    # star inserts one interior node irrespective of its arity.
    nesting = new["nesting"]
    added = nesting["edge_stars"] + nesting["face_stars"]
    base.validate_link(
        old,
        new | {"nesting": nesting | {"new_interior_nodes": added}},
        ver,
        fc.sha(args.plan),
        {
            "H11_assembly_sha256": pins[f"{previous}_assembly_sha256"],
            "H11_marking_sha256": pins[f"{previous}_marking_sha256"],
        },
    )
    fc.require(
        all(ver[name] == nesting[name] for name in ("edge_stars", "face_stars"))
        and ver["vertices"] == old["contract"]["vertex_count"] + added
        and ver["cells"]
        == old["contract"]["element_count"] + nesting["appended_cells"],
        "Verification refers to a different mixed partition",
    )
    solver = provenance.completed_solve(args.run, ver)
    coarse = base.decoded(args.work / f"geo{args.level - 1}", old)
    fine = base.decoded(args.geometry, new)
    with np.load(args.plan, allow_pickle=False) as db:
        plan = {
            name: db[name]
            for name in (
                "edges",
                "offsets",
                "numerators",
                "denominators",
                "faces",
                "face_numerators",
                "parents",
                "appended_parents",
                "children",
                "points",
                "serialized_points",
            )
        }
    fc.require(
        bind_plan(coarse, fine, plan, protected) == nesting, "Changed mixed partition"
    )
    vp.checked(args.plan, new["plan_sha256"])
    source = {
        **pins,
        previous: old["contract"],
        target: new["contract"],
        "assembly_sha256": pin,
        "verification_sha256": new["verification_sha256"],
        "plan_sha256": new["plan_sha256"],
        "protected_sha256": fc.POPULATION_SHA,
        "protected_npy_sha256": base.PROTECTED,
        "graph": ver["graph"],
        "solver": solver,
        "nested_connectivity": nesting,
        "full_compare_sha256": fc.sha(Path(fc.__file__)),
        "compare12_sha256": fc.sha(Path(base.__file__)),
        "provenance_sha256": fc.sha(Path(provenance.__file__)),
        "verify_plan_sha256": fc.sha(Path(vp.__file__)),
        "connectivity_checker_sha256": fc.sha(Path(mixed.__file__)),
    }
    return prior, coarse, fine, plan["appended_parents"], protected, source, new


def solve_case(args, case, expected, coarse, fine, appended, protected, solver_work):
    """Recompute the baseline, then map its stress to every new child."""
    start = time.monotonic()
    previous, target = f"H{args.level - 1}", f"H{args.level}"
    out = args.output
    v0, c0 = coarse
    v1, c1 = fine
    old_load = fc.loads(
        args.data_root, args.work / f"geo{args.level - 1}", case, len(v0)
    )
    fresh = fc.loads(args.data_root, args.geometry, case, len(v0))
    fc.require(
        all(np.array_equal(a, b) for a, b in zip(old_load, fresh, strict=True)),
        "Different loading",
    )
    fixed, ids, force = old_load
    fc.require(
        np.array_equal(np.load(out / "fixed.npy"), fixed), "Support order mismatch"
    )
    u0, pin0 = fc.read_solver(args.work / f"solve{args.level - 1}", case, len(v0))
    fc.require(
        pin0 == expected[previous + "_u_sha256"], "Baseline displacement changed"
    )
    s0 = fc.stress_storage(out, "", len(c0), False)
    old, _, r0 = fc.measure(
        v0, c0, u0, protected, fixed, ids, force, s0, label=f"{previous} {case}"
    )
    old.update(
        stress_npy_sha256=base.header_digest(s0),
        reactions_npy_sha256=base.header_digest(r0),
    )
    fc.require(
        old == expected[previous], "Baseline scalar, stress or reaction replay mismatch"
    )
    del u0
    u1, pin1 = fc.read_solver(args.run, case, len(v1))
    name = f"stress-{case}.npy"
    s1 = fc.stress_storage(out, name, len(c1), True)
    new, energies, reaction = fc.measure(
        v1,
        c1,
        u1,
        protected,
        fixed,
        ids,
        force,
        s1,
        {previous: (s0, appended)},
        label=f"{target} {case}",
    )
    fc.require(
        math.isclose(new["external_work_Nmm"], solver_work, rel_tol=1e-11),
        "Solver work mismatch",
    )
    s1.flush()
    path = out / f"reactions-{case}.npy"
    fc.write_npy(path, reaction)
    new.update(stress_npy_sha256=fc.sha(out / name), reactions_npy_sha256=fc.sha(path))
    delta = fc.increment(old, new, energies[previous])
    ok = all(x["global_equilibrium_and_energy_passed"] for x in (old, new))
    earlier = expected[f"H{args.level - 2}_to_{previous}"]
    # Check the prior increment against the stored energies before counting
    # two consecutive measurements below the strict criterion.
    fc.require(
        earlier
        == fc.increment(
            expected[f"H{args.level - 2}"],
            old,
            earlier["stress_difference_compliance_energy_Nmm"],
        ),
        "Inconsistent preceding energy increment",
    )
    record = {
        "case": case,
        previous: old,
        target: new,
        f"{previous}_to_{target}": delta,
        previous + "_u_sha256": pin0,
        target + "_u_sha256": pin1,
        "load_sha256": fc.LOAD_SHA[case],
        "groups_sha256": fc.GROUP_SHA,
        "deck_sha256": fc.DECK_SHA[case],
        "packet_global_checks_passed": ok,
        "two_successive_increments_below_one_percent": ok
        and all(
            step["measured_increment_below_one_percent"] for step in (earlier, delta)
        ),
        "seconds": time.monotonic() - start,
    }
    fc.save(out / f"{case}.json", record)
    print(
        case,
        "increment %",
        delta["increment_percent"],
        "free residual / load",
        new["free_residual_relative_l2"],
        "global checks",
        ok,
        flush=True,
    )
    return record


def main():
    start = time.monotonic()
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("data_root", "work", "plan", "geometry", "run", "output"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--verification", type=Path)
    parser.add_argument(
        "--level", type=int, required=True, help="Target level, starting at 13"
    )
    args = parser.parse_args()
    args.verification = args.verification or args.plan.with_name("verification.json")
    fc.require(
        __debug__ and args.level >= 13, "Use assertions and a mixed target from H13"
    )
    args.output.mkdir(mode=0o700)
    fc.save(args.output / "controls.json", fc.controls())
    prior, coarse, fine, appended, protected, source, assembly = inputs(args)
    fixed = fc.loads(args.data_root, args.geometry, "gravity", len(coarse[0]))[0]
    fc.write_npy(args.output / "fixed.npy", fixed)
    result = {
        k: prior[k]
        for k in (
            "scope",
            "stress_order",
            "stress_units",
            "stress_arrays",
            "reactions",
            "global_checks",
            "criterion",
        )
    }
    result.update(
        source=source,
        script_sha256=fc.sha(Path(__file__)),
        E_MPa=fc.E,
        nu=fc.NU,
        numpy_version=np.__version__,
        mass_limit=None,
        strength_qualified=False,
        pointwise_stress_converged=False,
        manufacturing_authorized=False,
        spatial_convergence_demonstrated=False,
    )
    cases = result["cases"] = {
        case: solve_case(
            args,
            case,
            prior["cases"][case],
            coarse,
            fine,
            appended,
            protected,
            source["solver"]["work_Nmm"][case],
        )
        for case in fc.CASES
    }
    ok = all(c["packet_global_checks_passed"] for c in cases.values())
    result.update(
        status=base.SUCCESS if ok else "global_checks_refused",
        two_successive_increments_below_one_percent=all(
            c["two_successive_increments_below_one_percent"] for c in cases.values()
        ),
        elapsed_seconds=time.monotonic() - start,
        macOS_peak_rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
    )
    if ok:
        level.review(result, assembly, args.level)
    fc.save(args.output / "result.json", result)
    return 0 if ok else 2


if __name__ == "__main__":
    raise SystemExit(main())
