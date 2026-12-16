"""Reread an alternative eye transition and slice vertically from the left eye."""

import argparse
import hashlib
import json
from pathlib import Path

from slices import mesh, scan


def compare(folder, reference):
    def read(name):
        return json.loads((folder / (name + ".json")).read_text())

    data = {key: read(key) for key in ["build", "surface", "reread", "measure"]}
    analysis = data["measure"]
    stl = folder / "retained.stl"
    with stl.open("rb") as f:
        digest = hashlib.file_digest(f, "sha256").hexdigest()
    if (
        analysis["stl_sha256"] != digest
        or not data["reread"]["input_surface_pass"]
        or data["reread"]["exact_signed_volume_mm3"]
        != data["surface"]["exact_signed_volume_mm3"]
        or data["build"]["input_sha256"] != reference["build"]["input_sha256"]
        or data["build"]["pitch_mm"] != reference["build"]["pitch_mm"]
    ):
        raise ValueError("Retained surface or study input changed")
    data["unchanged_readback"] = all(
        analysis[k] == v
        for k, v in reference["measure"].items()
        if k not in {"triangles", "stl_sha256"}
    )
    # Positive cyclic axis permutation maps part X to build Z.
    record, values, _ = scan(mesh(stl)[:, :, [1, 2, 0]])
    volume = data["surface"]["signed_volume_mm3"]
    record.update(
        stl_sha256=digest,
        initial_area_mm2=values[0, 3],
        sum_added_mm2=values[:, 4].sum(),
        relative_error_pct=(record["volume_mm3"] / volume - 1) * 100,
    )
    data["vertical"] = record
    data["stl_mass_kg"] = volume * data["build"]["density_kg_per_mm3"]
    return data


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument(
        "--fine", action="store_true", help="Compare against the 0.125 mm reference"
    )
    a = p.parse_args()
    source = (
        Path(__file__).resolve().parents[4]
        / "docs/reports/carrier-picogk-whole-20261216"
        / ("0125.json" if a.fine else "0250.json")
    )
    result = compare(a.folder, json.loads(source.read_text()))
    with a.output.open("x") as f:
        json.dump(result, f, indent=2, allow_nan=False)
        f.write("\n")
