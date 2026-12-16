"""Private Mi survey diagnostic. No pose export or physical admission."""
import argparse
from hashlib import sha256
import json
import math
from pathlib import Path
import re

import numpy as np

HERE = Path(__file__).resolve().parent
NOMINAL = HERE.parents[1] / "body-contact-alternatives-20261106/nominal-bh.json"
DIGEST = "0e58704f4ddf575f2e80b7f93d8dbc5cfb65272376f172de723e3be4c606c20a"
FIT = ("B_right", "B_left", "H_right", "H_left")
CHECKS = ("off_plane", "unused_check")


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def unique(pairs):
    result = dict(pairs)
    require(len(result) == len(pairs), "Duplicate JSON key")
    return result


def finite(value):
    return type(value) in (float, int) and math.isfinite(value)


def fields(row, expected):
    require(isinstance(row, dict) and row.keys() == set(expected), "Unexpected or missing fields")


def reference():
    raw = NOMINAL.read_bytes()
    require(sha256(raw).hexdigest() == DIGEST, "Changed nominal source")
    nominal = json.loads(raw)
    # Define right-handed source axes as rearwards, vehicle right and up.
    points = {k: nominal["points"][k.replace("right", "plus").replace("left", "minus")] for k in FIT}
    for candidate in nominal["candidate_holdout_geometry_only"]:
        x, y, z = candidate["source_plus_placeholder"]
        key = candidate["source_point"]
        points[key + "_right"], points[key + "_left"] = [x, y, z], [x, -y, z]
    return points


def check(plan_bytes, data_bytes):
    plan = json.loads(plan_bytes, object_pairs_hook=unique)
    data = json.loads(data_bytes, object_pairs_hook=unique)
    fields(plan, json.loads((HERE / "plan.json").read_bytes()))
    fields(data, json.loads((HERE / "observations.json").read_bytes()))
    template = reference()
    require(plan["nominal_sha256"] == DIGEST, "Wrong Mi reference")
    require(data["plan_sha256"] == sha256(plan_bytes).hexdigest(), "Unbound survey plan")
    require(data["variant"] == "964_Carrera_2_Coupe" and data["assembly"] == "mounted_bolt_head_centres"
            and data["frame"] == "right_handed_mm", "Wrong variant, contact state or frame")
    require(type(plan["model_year"]) is int and 1989 <= plan["model_year"] <= 1994 and
            isinstance(plan["gearbox"], str) and plan["gearbox"].strip().lower() not in
            ("", "unknown", "null", "n/a", "?"), "Identify year and gearbox")
    for key in ("specimen_record_sha256", "calibration_sha256"):
        require(data[key] == plan[key], "Specimen or calibration changed")
    for key in ("point_limit_mm", "control_limit_mm", "control_length_mm", "control_uncertainty_mm",
                "source_uncertainty_mm", "survey_uncertainty_mm"):
        require(finite(plan[key]) and plan[key] > 0, "Missing positive limits or uncertainties")
    budget = plan["point_limit_mm"] - plan["source_uncertainty_mm"] - plan["survey_uncertainty_mm"]
    guard = plan["control_limit_mm"] - plan["control_uncertainty_mm"]
    require(budget > 0 and 0 < guard < plan["control_length_mm"], "No usable comparison budget")
    control = data["control_observed_mm"]
    require(finite(control) and control > 0, "No independent length check")
    control_error = abs(control - plan["control_length_mm"])
    require(control_error <= guard, "Failed independent length check")
    a, b = (plan[k] for k in CHECKS)
    require(all(isinstance(i, str) and i in template and i not in FIT for i in (a, b))
            and a[0] != b[0], "Predeclare two distinct A/I/J stations")
    rows = data["contacts"]
    fields(rows, FIT + CHECKS)
    evidence = [plan["specimen_record_sha256"], plan["calibration_sha256"],
                plan["source_and_contact_review_sha256"], data["independent_review_sha256"]]
    names, observed = FIT + (a, b), []
    for key, name in zip(FIT + CHECKS, names):
        row = rows[key]
        fields(row, ("id", "xyz_mm", "record_sha256"))
        require(row["id"] == name, "Point identity differs from plan")
        xyz = row["xyz_mm"]
        require(isinstance(xyz, list) and len(xyz) == 3 and all(finite(v) for v in xyz),
                "Three finite measured coordinates required")
        observed.append(xyz)
        evidence.append(row["record_sha256"])
    require(all(isinstance(h, str) and re.fullmatch("[a-f0-9]{64}", h) and len(set(h)) > 1
                for h in evidence) and len(set(evidence + [DIGEST, data["plan_sha256"]])) == len(evidence) + 2,
            "Missing, placeholder or reused evidence digest")
    require(len(set(map(tuple, observed))) == 6, "Repeated coordinate")
    src, dst = np.array([template[n] for n in names], float), np.array(observed, float)
    with np.errstate(all="raise"):
        x, y = src[:4], dst[:4]
        xc, yc = x.mean(0), y.mean(0)
        u, s, vt = np.linalg.svd((x - xc).T @ (y - yc))
        require(s[1] > s[0] * 1e-12, "Degenerate measured B/H pattern")
        rotation = u @ np.diag([1., 1., np.linalg.det(u @ vt)]) @ vt
        det = np.linalg.det(rotation)
        require(abs(det - 1) < 1e-10 and np.linalg.norm(rotation.T @ rotation - np.eye(3)) < 1e-10,
                "Improper rotation")
        residuals = np.linalg.norm((src - xc) @ rotation + yc - dst, axis=1)
        # Independently test the side of the oriented plane defined by B+, B- and H+.
        normal = np.cross(y[1] - y[0], y[2] - y[0])
        length = np.linalg.norm(normal)
        require(length > 0, "Collinear measured control triangle")
        heights = (dst[4:] - y[0]) @ (normal / length)
        require(np.isfinite(residuals).all() and np.isfinite(heights).all(), "Numerical error")
    passed = bool(max(residuals) <= budget and min(heights) > 0)
    return {
        "scope": "Mi numerical consistency only. Independent engineering review required.",
        "plan_sha256": data["plan_sha256"], "observations_sha256": sha256(data_bytes).hexdigest(),
        "unit_scale": 1, "rotation_determinant": float(det),
        "control_error_mm": control_error, "remaining_point_budget_mm": budget,
        "fit_residual_mm": dict(zip(FIT, residuals[:4].tolist())),
        "held_out_residual_mm": dict(zip((a, b), residuals[4:].tolist())),
        "held_out_signed_height_mm": dict(zip((a, b), heights.tolist())),
        "within_diagnostic_limits": passed, "source_to_scan_transform": None,
        "functional_geometry_admitted": False,
    }


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("plan", type=Path)
    cli.add_argument("observations", type=Path)
    args = cli.parse_args()
    try:
        result = check(args.plan.read_bytes(), args.observations.read_bytes())
    except (OSError, ValueError, ArithmeticError, np.linalg.LinAlgError) as exc:
        cli.error(str(exc))
    print(json.dumps(result, indent=2, allow_nan=False))
    raise SystemExit(0 if result["within_diagnostic_limits"] else 1)
