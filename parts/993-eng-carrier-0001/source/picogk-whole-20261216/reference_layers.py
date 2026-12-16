"""Measure the +X layer footprints of the audited 0.125 mm reference."""

import argparse
import hashlib
import json
from pathlib import Path
from slices import mesh, scan


def run(stl, out):
    q = (
        Path(__file__).resolve().parents[4]
        / "docs/reports/carrier-picogk-whole-20261216"
    )
    src = json.loads((q / "0125.json").read_text())
    with stl.open("rb") as inp:
        sha = hashlib.file_digest(inp, "sha256").hexdigest()
    if sha != src["measure"]["stl_sha256"] or not src["reread"]["input_surface_pass"]:
        raise ValueError("Wrong reference surface")
    record, values, _ = scan(mesh(stl)[:, :, [1, 2, 0]])
    v = src["reread"]["signed_volume_mm3"]
    record.update(
        stl_sha256=sha,
        part_to_build=[[0, 1, 0], [0, 0, 1], [1, 0, 0]],
        reference_volume_mm3=v,
        initial_area_mm2=values[0, 3],
        sum_added_mm2=values[:, 4].sum(),
        relative_error_pct=(record["volume_mm3"] / v - 1) * 100,
    )
    with out.open("x") as f:
        json.dump(record, f, indent=2, allow_nan=False)
        f.write("\n")
    print(record["largest_added_footprints"][0])


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("stl", type=Path)
    p.add_argument("output", type=Path)
    args = p.parse_args()
    run(args.stl, args.output)
