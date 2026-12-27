#!/usr/bin/env python3
"""Replay the DT-01 comparison arithmetic against an independently pinned plan (#507)."""
import argparse
import hashlib
import re
from fractions import Fraction
from pathlib import Path

import check_fit


def require(condition, message):
    if not condition:
        raise SystemExit(message)


def compare(measurements, plan_path, plan_sha256, observations):
    plan, digest = check_fit.read_record(plan_path)
    require(digest == plan_sha256, "Plan differs from the independent review digest")
    require(set(plan) == {"pair_sha256", "setup_sha256", "checker_sha256", "contract_sha256",
                          "prediction_sha256", "limits"}, "Invalid plan fields")
    for key in ("pair_sha256", "setup_sha256"):
        require(isinstance(plan[key], str) and re.fullmatch("[0-9a-f]{64}", plan[key]), f"Invalid {key}")
    checker = Path(check_fit.__file__)
    contract = checker.parents[1] / "interface-contract.json"
    prediction = check_fit.prediction(measurements)
    for name, data in (("checker", checker.read_bytes()), ("contract", contract.read_bytes()),
                       ("prediction", check_fit.render(prediction).encode("utf-8"))):
        require(hashlib.sha256(data).hexdigest() == plan[name + "_sha256"], f"Changed {name}")
    require(prediction["passed"], "A failed prediction blocks the trial")
    metrics = prediction["metrics"]
    limits = plan["limits"]
    require(isinstance(limits, dict) and limits.keys() == metrics.keys(), "Freeze all seven limits")
    for name, limit in limits.items():
        require(isinstance(limit, dict) and set(limit) == {"repeats", "tolerance_mm"}
                and type(limit["repeats"]) is int and limit["repeats"] > 0
                and check_fit._finite_number(limit["tolerance_mm"]) and limit["tolerance_mm"] > 0,
                f"{name}: invalid repeat count or limit")

    trial, observed_digest = check_fit.read_record(observations)
    require(set(trial) == {"plan_sha256", "pair_sha256", "setup_sha256", "stopped", "observations_mm"},
            "Invalid trial fields")
    require(trial["plan_sha256"] == digest, "Wrong plan for these observations")
    for key in ("pair_sha256", "setup_sha256"):
        require(trial[key] == plan[key], f"Changed {key}")
    require(type(trial["stopped"]) is bool, "Expected a boolean stop flag")
    report = {"schema_version": "1.0.0", "twin_id": prediction["twin_id"], "plan_sha256": digest,
              "observations_sha256": observed_digest, "prediction_sha256": plan["prediction_sha256"],
              "reviewer_verdict": None, "physical_fit_status": "not_established", "metrics": {}}
    stopped = trial["stopped"]
    observed = trial["observations_mm"]
    require(isinstance(observed, dict) and observed.keys() <= metrics.keys()
            and (stopped or observed.keys() == metrics.keys()), "Missing or extra observables")
    passed = True
    for name, samples in observed.items():
        metric = metrics[name]
        count = limits[name]["repeats"]
        require(isinstance(samples, list) and (len(samples) <= count if stopped else len(samples) == count),
                f"{name}: repeat count differs from plan")
        # Preserve even small positive uncertainties when a residual already equals the limit.
        p = Fraction(str(metric["nominal_margin_mm"]))
        tolerance = Fraction(str(limits[name]["tolerance_mm"]))
        rows = []
        for sample in samples:
            require(isinstance(sample, list) and len(sample) == 2 and all(map(check_fit._finite_number, sample))
                    and sample[1] > 0, f"{name}: expected [observation, positive uncertainty] in mm")
            value, uncertainty = (Fraction(str(v)) for v in sample)
            residual = value - p
            ok = value > uncertainty and abs(residual) + uncertainty <= tolerance
            rows.append({"observed_mm": sample[0], "uncertainty_mm": sample[1],
                         "residual_mm": float(residual), "within_limits": ok})
            passed &= ok
        report["metrics"][name] = {"predicted_mm": metric["nominal_margin_mm"],
                                   "tolerance_mm": limits[name]["tolerance_mm"], "repeats": rows}
    if stopped:
        return dict(report, result="stopped")
    return dict(report, result="within_limits" if passed else "outside_limits")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for flag in ("measurements", "plan", "observations", "out"):
        parser.add_argument("--" + flag, type=Path, required=True)
    parser.add_argument("--plan-sha256", required=True, help="digest retained independently before observing")
    args = parser.parse_args()
    report = compare(args.measurements, args.plan, args.plan_sha256, args.observations)
    check_fit.write_report(args.out, check_fit.render(report))
    return 0 if report["result"] == "within_limits" else 2


if __name__ == "__main__":
    raise SystemExit(main())
