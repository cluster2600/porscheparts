"""Reconstruct H11 and H12 from full displacements on serialized P1 meshes.

Run compare12.py DATA_ROOT WORK PLAN.npz GEOMETRY RUN NEW_DIRECTORY.
WORK contains the pinned H11 receipts, fields and indicator records. The
guard receipt RUN.json and log RUN.log must describe the completed H12 solve.
"""

import argparse
import hashlib
import io
import json
import math
import resource
import sys
import time
from pathlib import Path

SOURCE = Path("parts/993-eng-carrier-0001/source/h11-recovery-20261216")
ROOT = next(p for p in Path(__file__).resolve().parents if (p / SOURCE).is_dir())
sys.path[:0] = [str(ROOT / SOURCE), str(ROOT / "scripts")]
# full_compare sets one-thread controls before importing NumPy.
import full_compare as fc

# isort: split
import calculix_compare_nested_p1 as nested
import numpy as np

import verify_plan as vp

import provenance
from provenance import completed_solve

PROTECTED = "d3124abd523110e4f8246df47291a45d3be5e56ca9125dbd04536490f29b98c3"
SUCCESS = "complete_two_case_reconstruction_global_checks_passed"


def receipt(path, pin):
    return json.loads(vp.checked(path, pin).read_text())


def header_digest(array):
    """Hash an in-memory reconstruction exactly as a C-order .npy file."""
    fc.require(array.flags.c_contiguous, "Expected C-order reconstruction")
    header = io.BytesIO()
    np.lib.format.write_array_header_1_0(
        header, np.lib.format.header_data_from_array_1_0(array)
    )
    digest = hashlib.sha256(header.getvalue())
    digest.update(array)
    return digest.hexdigest()


def history(work, data_root):
    old, prior, ranking, pins = provenance.h11(work)
    fc.require(
        prior["status"] == SUCCESS
        and prior["script_sha256"] == fc.sha(Path(fc.__file__))
        and prior["source"]["assembly_sha256"] == pins["H11_assembly_sha256"]
        and prior["source"]["H11"] == old["contract"] == ranking["mesh"]
        and prior["source"]["protected_sha256"] == fc.POPULATION_SHA
        and ranking["comparison_sha256"] == pins["H11_comparison_sha256"]
        and all(prior["cases"][k]["packet_global_checks_passed"] for k in fc.CASES),
        "H11 baseline or implementation mismatch",
    )
    roster = receipt(
        data_root / "geometry-h10-selection-004/population-verified.json",
        fc.POPULATION_SHA,
    )
    protected = np.load(
        vp.checked(work / "protected.npy", PROTECTED), allow_pickle=False
    )
    fc.require(
        len(np.unique(protected)) == 135
        and np.array_equal(protected, roster["cells_at_or_above_1e6"]),
        "Protected population changed",
    )
    return old, prior, protected, pins


def decoded(folder, report):
    contract = report["contract"]
    nv, ne = contract["vertex_count"], contract["element_count"]
    v = np.load(folder / "decoded/vertices.npy", mmap_mode="r")
    c = np.load(folder / "decoded/cells.npy", mmap_mode="r")
    fc.require(
        report["status"] == "both_frames_and_complete_deck_verified"
        and report["load_decks_sha256"] == fc.DECK_SHA
        and report["free_dofs"] == 3 * (nv - 14064)
        and v.shape == (nv, 3)
        and v.dtype == np.float64
        and c.shape == (ne, 4)
        and c.dtype == np.int64
        and hashlib.sha256(v).hexdigest() == contract["serialized_vertex_bytes_sha256"]
        and hashlib.sha256(c).hexdigest()
        == contract["connectivity_i8_bytes_sha256"]
        == report["deck"]["ordered_connectivity_readback_sha256"]
        and fc.sha(folder / "mesh.inp") == report["deck"]["mesh_sha256"],
        "Serialized geometry or deck mismatch",
    )
    return v, c


def validate_link(old, new, ver, plan_pin, pins):
    fc.require(
        ver["status"] == "plan_verified_for_assembly"
        and ver["source_assembly_sha256"] == pins["H11_assembly_sha256"]
        and ver["marking_sha256"] == pins["H11_marking_sha256"]
        and ver["plan_sha256"] == new["plan_sha256"] == plan_pin
        and ver["protected_untouched"] == 135
        and ver["graph"]["symmetric_full_scalar_pattern_fits_int32"]
        and ver["graph"]["free_nodes"] * 3 == new["free_dofs"]
        and ver["vertices"] == new["contract"]["vertex_count"]
        and ver["cells"] == new["contract"]["element_count"]
        and ver["stars"] == new["nesting"]["new_interior_nodes"]
        and ver["split_parents"] == new["nesting"]["split_parents"]
        and new["decoder_sha256"] == old["decoder_sha256"]
        and new["checker_sha256"] == old["checker_sha256"],
        "H12 verification does not bind this assembly",
    )
    for key in vp.CASES:
        row = ver["indicators"][key]
        fc.require(
            row["half_reached"] and 0.5 <= row["fraction"] <= 1.0,
            "Insufficient marking",
        )
    for key in ("original", "serialized"):
        frame = new["frames"][key]
        audit = frame["audit"]
        fc.require(
            frame["boundary_sha256"] == old["frames"][key]["boundary_sha256"]
            and audit["status"] == "exact_orientations_and_indexed_boundary_passed"
            and audit["exact_positive_cells"] == ver["cells"]
            and audit["oriented_boundary_faces"]
            == old["frames"][key]["audit"]["oriented_boundary_faces"]
            and audit["unused_vertices"] == 0
            and audit["cell_components"] == 1,
            "Volume or boundary audit mismatch",
        )


def bind_plan(coarse, fine, p, protected):
    v0, c0 = coarse
    v1, c1 = fine
    vp.validate_arrays(p, len(v0), len(c0), protected)
    parents, kids = p["parents"], p["children"]
    fc.require(
        np.array_equal(v1[: len(v0)].view("u8"), v0.view("u8"))
        and np.array_equal(v1[len(v0) :].view("u8"), p["serialized_points"].view("u8"))
        and np.array_equal(c1[parents], kids[::2])
        and np.array_equal(c1[len(c0) :], kids[1::2]),
        "H12 decoded mesh does not implement the plan",
    )
    vp.exact_points(
        v0, p["edges"], p["numerators"], p["denominators"], p["serialized_points"]
    )
    return nested.check_nested_connectivity(c0, c1, parents, p["edges"], len(v0))


def inputs(args):
    old, prior, protected, pins = history(args.work, args.data_root)
    new, ver, pin = provenance.h12_geometry(args.geometry, args.verification, pins)
    validate_link(old, new, ver, fc.sha(args.plan), pins)
    solver = completed_solve(args.run, ver)
    coarse = decoded(args.work / "geo1", old)
    fine = decoded(args.geometry, new)
    with np.load(args.plan, allow_pickle=False) as s:
        p = {
            key: s[key]
            for key in (
                "edges",
                "offsets",
                "parents",
                "numerators",
                "denominators",
                "points",
                "serialized_points",
                "children",
            )
        }
    fc.require(
        bind_plan(coarse, fine, p, protected) == new["nesting"], "Nesting differs"
    )
    vp.checked(args.plan, new["plan_sha256"])
    source = {
        "assembly_sha256": pin,
        "verification_sha256": new["verification_sha256"],
        "plan_sha256": new["plan_sha256"],
        "H11": old["contract"],
        "H12": new["contract"],
        **pins,
        "protected_sha256": fc.POPULATION_SHA,
        "protected_npy_sha256": PROTECTED,
        "graph": ver["graph"],
        "solver": solver,
        "nested_connectivity": new["nesting"],
        "full_compare_sha256": prior["script_sha256"],
        "verify_plan_sha256": fc.sha(Path(vp.__file__)),
        "connectivity_checker_sha256": fc.sha(Path(nested.__file__)),
    }
    return prior, coarse, fine, p["parents"], protected, source


def solve_case(args, case, expected, coarse, fine, parents, protected, solver_work):
    started = time.monotonic()
    out = args.output
    v0, c0 = coarse
    v1, c1 = fine
    loads = fc.loads(args.data_root, args.work / "geo1", case, len(v0))
    fresh = fc.loads(args.data_root, args.geometry, case, len(v0))
    fc.require(
        all(np.array_equal(a, b) for a, b in zip(loads, fresh)), "Different loading"
    )
    fixed, ids, force = loads
    fc.require(
        np.array_equal(np.load(out / "fixed.npy"), fixed), "Support order mismatch"
    )
    u0, pin0 = fc.read_solver(args.work / "solve1", case, len(v0))
    fc.require(pin0 == expected["H11_u_sha256"], "H11 displacement changed")
    s0 = fc.stress_storage(out, "", len(c0), False)
    old, _, r0 = fc.measure(
        v0, c0, u0, protected, fixed, ids, force, s0, label=f"H11 {case}"
    )
    old.update(
        stress_npy_sha256=header_digest(s0), reactions_npy_sha256=header_digest(r0)
    )
    fc.require(old == expected["H11"], "H11 scalar, stress or reaction replay mismatch")
    del u0
    u1, pin1 = fc.read_solver(args.run, case, len(v1))
    stress = f"stress-{case}.npy"
    s1 = fc.stress_storage(out, stress, len(c1), True)
    new, energies, r1 = fc.measure(
        v1,
        c1,
        u1,
        protected,
        fixed,
        ids,
        force,
        s1,
        {"H11": (s0, parents)},
        label=f"H12 {case}",
    )
    fc.require(
        math.isclose(new["external_work_Nmm"], solver_work, rel_tol=1e-11),
        "Solver work mismatch",
    )
    s1.flush()
    reactions = out / f"reactions-{case}.npy"
    fc.write_npy(reactions, r1)
    new.update(
        stress_npy_sha256=fc.sha(out / stress), reactions_npy_sha256=fc.sha(reactions)
    )
    delta = fc.increment(old, new, energies["H11"])
    result = {
        "case": case,
        "H11": old,
        "H12": new,
        "H11_to_H12": delta,
        "H11_u_sha256": pin0,
        "H12_u_sha256": pin1,
        "load_sha256": fc.LOAD_SHA[case],
        "groups_sha256": fc.GROUP_SHA,
        "deck_sha256": fc.DECK_SHA[case],
        "packet_global_checks_passed": all(
            x["global_equilibrium_and_energy_passed"] for x in (old, new)
        ),
        "seconds": time.monotonic() - started,
    }
    fc.save(out / f"{case}.json", result)
    print(
        case,
        "increment %",
        delta["increment_percent"],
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
    for name in ("data_root", "work", "plan", "geometry", "run", "output"):
        parser.add_argument(name, type=Path)
    parser.add_argument(
        "--verification", type=Path, help="Defaults to WORK/ver12b/verification.json"
    )
    args = parser.parse_args()
    args.verification = args.verification or args.work / "ver12b/verification.json"
    fc.require(__debug__, "Connectivity checks require assertions")
    args.output.mkdir(mode=0o700)
    fc.save(
        args.output / "controls.json",
        {"mechanics": fc.controls(), "nesting": nested.nesting_controls()},
    )
    prior, coarse, fine, parents, protected, source = inputs(args)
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
        cases={},
    )
    for case in fc.CASES:
        result["cases"][case] = solve_case(
            args,
            case,
            prior["cases"][case],
            coarse,
            fine,
            parents,
            protected,
            source["solver"]["work_Nmm"][case],
        )
    ok = all(c["packet_global_checks_passed"] for c in result["cases"].values())
    result.update(
        status=SUCCESS if ok else "global_checks_refused",
        elapsed_seconds=time.monotonic() - start,
        macOS_peak_rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
    )
    if ok:
        previous = {
            key: value for key, value in source.items() if key.startswith("H11_")
        }
        provenance.h12_comparison(
            result,
            previous,
            source["assembly_sha256"],
            source["verification_sha256"],
            args.run,
        )
    fc.save(args.output / "result.json", result)
    return 0 if ok else 2


if __name__ == "__main__":
    raise SystemExit(main())
