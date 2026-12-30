"""Check the input contract and analytic stock coverage before building any fields."""

import argparse
from hashlib import sha256
from itertools import product
import json
from pathlib import Path

from reactions import INPUT, INPUT_SHA

PET = INPUT.parent.parent / "pet-redo/requirements.json"
PET_SHA = "8eeecc759ae3f3caba6a4f9b47ea91012f9fde5f9e2c9df89a312f0fbb23b291"


def centres(d):
    return [
        [
            d["group_sideways"] + side * d[key] / 2,
            d["group_above_tube_middle"] + row * d["rows_apart"] / 2,
        ]
        for key, row in (("upper_pair_apart", 1), ("lower_pair_apart", -1))
        for side in (-1, 1)
    ]


def coverage(d):
    xy = centres(d)
    x, y = (max(abs(p[i]) for p in xy) for i in range(2))
    # 12 mm landing plus 2 mm maximum blend extent. Lip starts at Y=52.
    margins = {
        "landing_blend_to_taper": 94 - x - 14,
        "landing_blend_to_lip": 52 - y - 14,
        "landing_blend_to_bend": d["arms_lean_from_centre"] - x - 14,
        "between_row_blends": d["rows_apart"] - 28,
        "between_paired_blends": min(d["upper_pair_apart"], d["lower_pair_apart"]) - 28,
        "bend_run": d["span"] / 2 - 40 - d["arms_lean_from_centre"],
        "end_stock_to_field_x": 410 - d["span"] / 2 - 19,
        "end_stock_to_field_z": 50 - d["middle_to_tube_line"] - 19,
    }
    if not all(m > 0 for m in margins.values()):
        raise ValueError("Stock layout is out of range")
    return margins


def inputs():
    raw, pet = INPUT.read_bytes(), PET.read_bytes()
    if sha256(raw).hexdigest() != INPUT_SHA or sha256(pet).hexdigest() != PET_SHA:
        raise ValueError("Reassess the study and attachment contract")
    data = json.loads(raw)
    span = data["span"]
    axes = {"span": {"study": span["study_value_mm"], "cover": span["study_range_mm"]}}
    for group in ("bolt_pattern", "bend"):
        axes.update(data["photo_estimates"][group]["values_mm"])
    nominal = {k: v["study"] for k, v in axes.items()}
    corners = [
        dict(zip(axes, vs, strict=True))
        for vs in product(*(v["cover"] for v in axes.values()))
    ]
    if len(corners) != 256 or any(
        not v["cover"][0] <= v["study"] <= v["cover"][1] for v in axes.values()
    ):
        raise ValueError("Incomplete parameter coverage")
    return nominal, corners


def report():
    nominal, corners = inputs()
    margins = list(map(coverage, corners))
    return {
        "status": "Permitted only for a new unmachined concept under ADR 0026",
        "study_sha256": INPUT_SHA,
        "pet_sha256": PET_SHA,
        "manufacturing_authorized": False,
        "original_dimensions": dict.fromkeys(
            ("tube_opening", "bolt_bore", "tube_size", "sheet_thickness", "fold_depth")
        ),
        "measurement_plan_dimensions_filled": [],
        "nominal_mm": nominal,
        "nominal_landing_centres_mm": centres(nominal),
        "nominal_margins_mm": coverage(nominal),
        "corner_count": len(corners),
        "corner_order_msb_first": list(nominal),
        "corners_with_lower_pair_wider": sum(
            p["lower_pair_apart"] > p["upper_pair_apart"] for p in corners
        ),
        "minimum_margins_mm": {k: min(m[k] for m in margins) for k in margins[0]},
        "basis": "Each margin is the minimum of affine functions of the eight input lengths. Its minimum on the closed box occurs at a vertex. Clearances are for stock footprints only. Local blends may overlap the inner fillet.",
        "new_stock_design_mm": {
            "central_half_width": 56,
            "arm_half_width": 31,
            "web_centre": 6,
            "web_arm": 4,
            "lip": 4,
            "depth_centre": 22,
            "depth_end": 10,
            "landing_radius": 12,
            "landing_back_z": -9,
            "end_radius": 19,
            "end_half_length": 36,
        },
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("output", type=Path)
    data = report()
    with p.parse_args().output.open("x") as stream:
        json.dump(data, stream, indent=2, allow_nan=False)
        stream.write("\n")
