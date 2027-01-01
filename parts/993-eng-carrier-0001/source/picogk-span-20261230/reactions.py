"""Compare two load application hypotheses for the 993 Turbo concept carrier.

Run with a new JSON path. The support midpoint O is (0, 0, d), the central
mating face is at Z = 0 and X points away from the two small holes. The
published hand table applies each force and couple at O. The second hypothesis
applies the same numerical force and local couple at the bolt group centroid
P. This is a different loading. Translating an unchanged wrench from O to P
would instead require subtracting (P - O) cross F from the local couple.

A and B lie on the X line through O. Their forces cannot balance a moment
about that line. Report the additional required net X couple without assigning
it to any component. The axial reaction split is also indeterminate.
"""

import argparse
from fractions import Fraction
from hashlib import sha256
from itertools import product
import json
from pathlib import Path

INPUT = (
    Path(__file__).resolve().parent.parent / "web-geometry-20261223/study-inputs.json"
)
INPUT_SHA = "a1afdccd8e917e05c8b902367cb9ba99c646bbd35cd0306b14623c9b6239df59"
ZERO = (0, 0, 0)


def scenarios(data):
    for case in data["loads"]["cases"]:
        name = case["name"]
        fx, fy, fz = case["force_N"]
        mx, my, mz = case["moment_Nmm"]
        yield name, (fx, fy, fz), (mx, my, mz)
        if name in {"longitudinal", "stock_torque_reference", "combined"}:
            yield name + " reversed", (fx, fy, -fz), (mx, my, -mz)


def group_offset(point):
    """Vector P - O in mm. The bolt centre pattern is trapezoidal."""
    x, y = point["group_sideways"], point["group_above_tube_middle"]
    rows = point["rows_apart"]
    centres = [
        (x + side * point[key] / 2, y + row * rows / 2)
        for row, key in ((1, "upper_pair_apart"), (-1, "lower_pair_apart"))
        for side in (-1, 1)
    ]
    return (*[sum(axis) / 4 for axis in zip(*centres)], -point["middle_to_tube_line"])


def reactions(span, offset, force, moment):
    """Forces on the carrier at A (-X), B (+X), and the missing net couple."""
    if span <= 0:
        raise ValueError("Expected a positive span")
    x, y, z = offset
    fx, fy, fz = map(Fraction, force)
    mx, my, mz = moment
    tx = mx + y * fz - z * fy
    ty = my + z * fx - x * fz
    tz = mz + x * fy - y * fx
    return {
        "Ax_plus_Bx_N": -fx,
        "Ay_N": -fy / 2 + tz / span,
        "By_N": -fy / 2 - tz / span,
        "Az_N": -fz / 2 - ty / span,
        "Bz_N": -fz / 2 + ty / span,
        "additional_Cx_Nmm": -tx,
    }


def envelope(nominal, corners):
    return {
        "nominal": {k: float(v) for k, v in nominal.items()},
        "range": {
            k: [
                float(min(row[k] for row in corners)),
                float(max(row[k] for row in corners)),
            ]
            for k in nominal
        },
    }


def report():
    raw = INPUT.read_bytes()
    if sha256(raw).hexdigest() != INPUT_SHA:
        raise ValueError("Review changed carrier input assumptions before reuse")
    data = json.loads(raw, parse_float=Fraction, parse_int=Fraction)
    span = data["span"]
    axes = {"span": {"study": span["study_value_mm"], "cover": span["study_range_mm"]}}
    for group in ("bolt_pattern", "bend"):
        axes.update(data["photo_estimates"][group]["values_mm"])
    nominal = {k: v["study"] for k, v in axes.items()}
    corners = [
        dict(zip(axes, values, strict=True))
        for values in product(*(v["cover"] for v in axes.values()))
    ]
    cases = {}
    for name, force, moment in scenarios(data):
        cases[name] = {
            "force_N": list(map(int, force)),
            "local_moment_Nmm": list(map(int, moment)),
            "at_support_midpoint": envelope(
                reactions(nominal["span"], ZERO, force, moment),
                [
                    reactions(length, ZERO, force, moment)
                    for length in span["study_range_mm"]
                ],
            ),
            "at_bolt_centroid": envelope(
                reactions(nominal["span"], group_offset(nominal), force, moment),
                [reactions(c["span"], group_offset(c), force, moment) for c in corners],
            ),
        }
    return {
        "part_number": data["part_number"],
        "input_sha256": INPUT_SHA,
        "scope": "Concept equilibrium only. No inferred mount capacity, bolt forces, stiffness or strength.",
        "manufacturing_authorized": False,
        "axes": "+X away from the two small holes, +Y towards the mounts, +Z from the pad to the tube line.",
        "supports": "A and B act at (-L/2,0,d) and (L/2,0,d) mm. Only the sum of their X forces is determined.",
        "hypotheses": "Apply the listed force and local couple either at O = (0,0,d) or at the four-bolt centroid P on Z = 0.",
        "additional_Cx_Nmm": "Required net couple about the support line. A nonzero value rules out equilibrium by the two point forces alone. Its distribution is unknown.",
        "range_basis": "All independent interval endpoints. Each quantity is affine separately in 1/L, group shifts and bend offset. Bolt spacings cancel at P. Bend start does not enter global equilibrium.",
        "corner_count": len(corners),
        "nominal_mm": {k: float(v) for k, v in nominal.items()},
        "cover_mm": {k: list(map(float, v["cover"])) for k, v in axes.items()},
        "cases": cases,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    data = report()
    with parser.parse_args().output.open("x", encoding="utf-8") as stream:
        json.dump(data, stream, indent=2, allow_nan=False)
        stream.write("\n")
