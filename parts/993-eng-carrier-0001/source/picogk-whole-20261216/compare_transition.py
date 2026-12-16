"""Compare eye transitions on identical grid origins with the same load transfer."""

import argparse
import json
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
from pathlib import Path

import numpy as np

import hexa


def fixture_arrays(file, library, pitch):
    occupied, limit, ties = hexa.grid(
        hexa.ct.CDLL(str(library.resolve())),
        np.memmap(file, mode="r", dtype="u1", offset=84),
        pitch,
    )
    hexa.require(not ties, "Unstable occupancy")
    x, c, idx, _ = hexa.connectivity(occupied, limit, pitch)
    fixed, w, _ = hexa.fixture(
        occupied, idx, x, c, json.loads(hexa.STUDY.read_text())["geometry"], pitch
    )
    return x[fixed], x[w > 0], w[w > 0]


def compare(args):
    records = (
        Path(__file__).resolve().parents[4]
        / "docs/reports/carrier-picogk-whole-20261216"
    )
    source = records / (args.variant + ".json")
    data = json.loads(source.read_text())
    baseline = args.baseline or records / "elastic.json"
    reference = json.loads(baseline.read_text())
    surface = data["measure"]["stl_sha256"]
    hexa.require(
        data["unchanged_readback"]
        and data["reread"]["input_surface_pass"]
        and hexa.sha(args.stl) == surface
        and data["build"]["variant"] == args.variant
        and hexa.sha(hexa.STUDY) == hexa.STUDY_SHA
        and reference["study_sha256"] == hexa.STUDY_SHA
        and reference["retained_stl_sha256"] == hexa.SURFACE_SHA
        and all(
            reference["sources"][k] == hexa.sha(hexa.SOURCE / k)
            for k in ("hexa.py", "hexa.cpp")
        )
        and reference["library_sha256"] == hexa.sha(args.library),
        "Incompatible geometry, study or solver",
    )
    ref = json.loads((records / "0250.json").read_text())
    hexa.require(
        hexa.sha(args.reference) == ref["measure"]["stl_sha256"], "Wrong reference STL"
    )
    args.output.mkdir(mode=0o700)
    args.factor_gib = 6
    levels = []
    for prior in reference["levels"]:
        if prior["status"] != "balanced_elastic_screen":
            continue
        pitch = prior["pitch_mm"]
        with ProcessPoolExecutor(
            max_workers=1, mp_context=get_context("spawn")
        ) as pool:
            result = pool.submit(hexa.screen, args, pitch).result()
        result["volume_bias_pct"] = 100 * (
            result["volume_mm3"] / data["surface"]["signed_volume_mm3"] - 1
        )
        if result["status"] == "balanced_elastic_screen":
            # Global summation order changes when material is added. Compare
            # the actual node coordinates and the normalized loading instead.
            old = fixture_arrays(args.reference, args.library, pitch)
            new = fixture_arrays(args.stl, args.library, pitch)
            hexa.require(
                np.array_equal(old[0], new[0])
                and np.array_equal(old[1], new[1])
                and np.allclose(old[2], new[2], rtol=1e-13, atol=0)
                and all(
                    a["faces"] == b["faces"] and a["nodes"] == b["nodes"]
                    for a, b in zip(prior["bores"], result["bores"], strict=True)
                ),
                "Changed fixture coordinates or load weights",
            )
            result["fixture_coordinates_equal"] = True
            result["maximum_absolute_weight_difference"] = float(
                np.max(abs(new[2] - old[2]))
            )
            result["change_pct_vs_reference_at_same_pitch"] = {
                case: {
                    key: 100
                    * (result["cases"][case][key] / prior["cases"][case][key] - 1)
                    for key in [
                        "work_Nmm",
                        "displacement_max_mm",
                        "vm_gauss_p95_MPa",
                        "vm_gauss_peak_MPa",
                    ]
                }
                for case in hexa.CASES
            }
        levels.append(result)
    hexa.require(
        [
            level["pitch_mm"]
            for level in levels
            if level["status"] == "balanced_elastic_screen"
        ]
        == [1.5, 1.375, 1.3, 1.25, 1.1],
        "Missing a paired solution",
    )
    report = dict(
        study_sha256=hexa.STUDY_SHA,
        library_sha256=hexa.sha(args.library),
        sources=reference["sources"],
        variant=args.variant,
        retained_stl_sha256=surface,
        comparison_script_sha256=hexa.sha(Path(__file__)),
        reference_sha256=hexa.sha(baseline),
        variant_sha256=hexa.sha(source),
        levels=levels,
        converged=False,
        manufacturing_authorized=False,
    )
    with (args.output / "result.json").open("x") as file:
        json.dump(report, file, indent=2, allow_nan=False)
        file.write("\n")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("variant", choices=("taper", "ramp"))
    for key in ("reference", "stl", "library", "output"):
        p.add_argument(key, type=Path)
    p.add_argument("--baseline", type=Path, help="Local hexa.py result.json")
    compare(p.parse_args())
