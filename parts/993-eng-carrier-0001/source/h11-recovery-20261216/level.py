"""Mark a complete solved 993 carrier level using the H10-verified jump kernel.

All levels are source levels. A complete H12 comparison drives H13 selection.
Only fresh output directories are accepted. Use the work/h11 Python environment.

    python -B level.py 12 --comparison compare12 --geometry geo12 --output jumps-h12-1
    python -B h12all.py jumps-h12-1 grid12 --level 12 --geometry geo12
    python -B h12witness.py jumps-h12-1 grid12 witness12 --level 12 --geometry geo12
    python -B h12continuous.py jumps-h12-1 grid12 witness12 continuous12 --level 12 --geometry geo12

The last command adds an optimistic upper bound if ordinary packing stalls.
These commands compute indicators and candidate inventories, never a new solve.
"""

import argparse
import hashlib
import json
import math
from pathlib import Path
import time

import jumps
import provenance
from h12probe import PROTECTED, checked, require, sha, check_level
import numpy as np


def verified_kernel(work):
    cert, pin = provenance.h10(work)
    require(
        cert["status"] == "complete_H10_native_replay_passed"
        and cert["reference_sha256"] == jumps.MARKING
        and cert["sources"] == jumps.sources(),
        "Different traction-jump implementation",
    )
    jumps.tests()
    return cert["sources"], pin


def review(data, assembly, level):
    source = data["source"]
    key = f"H{level}"
    contract = assembly["contract"]
    graph = source["graph"]
    require(
        level >= 12
        and data["status"] == "complete_two_case_reconstruction_global_checks_passed"
        and data["stress_order"] == ["xx", "yy", "zz", "xy", "xz", "yz"]
        and data["stress_units"] == "MPa"
        and data["E_MPa"] == jumps.E
        and data["nu"] == 0.31
        and assembly["status"] == "both_frames_and_complete_deck_verified"
        and source[key] == contract
        and source["plan_sha256"] == assembly["plan_sha256"]
        and source["verification_sha256"] == assembly["verification_sha256"]
        and source["protected_npy_sha256"] == PROTECTED
        and source["nested_connectivity"] == assembly["nesting"],
        "Invalid solved assembly, material or field convention",
    )
    check_level(level, graph["lower_blocks"], contract)
    require(
        graph["free_nodes"] * 3 == assembly["free_dofs"]
        and graph["free_nodes"] == contract["vertex_count"] - 14064
        and graph["lower_block_bytes"] == graph["lower_blocks"] * 72
        and graph["symmetric_full_scalar_pattern"]
        == 9 * (2 * graph["lower_blocks"] - graph["free_nodes"])
        and graph["symmetric_full_scalar_pattern"] < 2**31,
        "Wrong symbolic graph",
    )
    cases = {}
    for name in jumps.CASES:
        record = data["cases"][name]
        case = record[key]
        require(
            record["case"] == name
            and record["packet_global_checks_passed"]
            and record["deck_sha256"] == assembly["load_decks_sha256"][name]
            and case["global_equilibrium_and_energy_passed"]
            and case["nodes"] == contract["vertex_count"]
            and case["cells"] == contract["element_count"]
            and case["protected_count"] == 135
            and case["free_dofs"] == assembly["free_dofs"]
            and case["external_work_Nmm"] > 0
            and math.isfinite(case["external_work_Nmm"]),
            f"Invalid {key} {name} comparison",
        )
        cases[name] = case
    return cases


def mark(level, comparison, geometry, output):
    start = time.monotonic()
    jumps.HERE = geometry.parent
    sources, verification = verified_kernel(geometry.parent)
    src = comparison / "result.json"
    if level == 12:
        data, pin = provenance.h12(geometry.parent, comparison, geometry)
    else:
        pin = sha(src)
        data = json.loads(checked(src, pin).read_text())
    assembly_pin = data["source"]["assembly_sha256"]
    assembly = json.loads(checked(geometry / "assembly.json", assembly_pin).read_text())
    cases = review(data, assembly, level)
    output.mkdir(mode=0o700)
    stress_hash = {k: v["stress_npy_sha256"] for k, v in cases.items()}
    works = {k: v["external_work_Nmm"] for k, v in cases.items()}
    stress = [
        np.load(
            checked(comparison / f"stress-{name}.npy", stress_hash[name]),
            mmap_mode="r",
            allow_pickle=False,
        )
        for name in jumps.CASES
    ]
    vertices, cells = jumps.mesh(geometry, assembly["contract"])
    print("Verified geometry and both fields", len(vertices), len(cells), flush=True)
    vectors, degree, counts = jumps.pair(vertices, cells, stress)
    del degree, stress
    require(
        counts["boundary_faces"] == 5764688
        and all(
            counts["interior_faces"]
            == assembly["frames"][frame]["audit"]["oppositely_oriented_interior_faces"]
            for frame in ("original", "serialized")
        ),
        "Changed exterior or incomplete face pairing",
    )
    print(counts, flush=True)
    vectors.append(vectors[0] / works["gravity"] + vectors[1] / works["combined"])
    record = dict(
        status=f"complete_H{level}_interior_ranking",
        verification_sha256=verification,
        sources=sources,
        level_script_sha256=sha(Path(__file__)),
        source_assembly_sha256=assembly_pin,
        comparison_sha256=pin,
        mesh=assembly["contract"],
        lower_blocks=data["source"]["graph"]["lower_blocks"],
        E_MPa=jumps.E,
        cells=len(cells),
        vertices=len(vertices),
        counts=counts,
        vectors={},
        stress_sha256=stress_hash,
        external_work_Nmm=works,
        formula="Half h_f A_f ||(sigma_i - sigma_j) n_f||^2 / E to each adjacent cell",
        joint="gravity/W_gravity + combined/W_combined",
        boundary_residuals_included=False,
        convergence_claimed=False,
        scope="Interior marking indicator on the serialized mesh. No global error bound.",
    )
    for name, a in zip((*jumps.CASES, "joint"), vectors, strict=True):
        total = math.fsum(a)
        require(math.isfinite(total) and total > 0, "Nonpositive or nonfinite indicator total")
        path = output / f"{name}-indicator.npy"
        with path.open("xb") as f:
            np.save(f, a, allow_pickle=False)
        b = np.load(path, mmap_mode="r", allow_pickle=False)
        require(np.array_equal(a, b) and b.dtype == a.dtype, "Incorrect indicator readback")
        record["vectors"][name] = dict(
            total=total, array_sha256=hashlib.sha256(a).hexdigest(), npy_sha256=sha(path)
        )
        print(name, total, flush=True)
    checked(src, pin)
    checked(geometry / "assembly.json", assembly_pin)
    record["elapsed_seconds"] = time.monotonic() - start
    if level == 12:
        provenance.equivalent(
            "jumps-h12",
            record,
            verification_sha256=verification,
            comparison_sha256=pin,
            source_assembly_sha256=assembly_pin,
        )
    with (output / "result.json").open("x") as f:
        json.dump(record, f, indent=2, allow_nan=False)
        f.write("\n")
    print(record["status"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("level", type=int, help="Solved source level, 12 or higher")
    for name in ("comparison", "geometry", "output"):
        parser.add_argument("--" + name, type=Path, required=True)
    mark(**vars(parser.parse_args()))
