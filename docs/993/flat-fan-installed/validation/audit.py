"""Post-replay checks for a pair of private, preregistered steady windows."""
from copy import deepcopy
import hashlib
import json
import math
from pathlib import Path
import re
import sys

BASE = Path(__file__).resolve().parents[4]
SLICE = BASE / "twins/993-turbo-cooling-fan-operational-f0/contract/slice.json"
MIN_SECONDS = json.loads(SLICE.read_text())["operating_cases"][0]["min_steady_window_s"]
PORTS = ("L1", "L2", "L3", "R1", "R2", "R3")
ROLES = ("calibration", "holdout")


def template():
    station = dict(flow_kg_s=None, upstream_k=None, downstream_k=None, head_k=None)
    window = dict(session_ref=None, raw_sha256=None, calibration_register_sha256=None,
                  valid_from_s=None, start_s=None, end_s=None, valid_to_s=None,
                  fan_kg_s=None, bypass_kg_s=None, fan_rad_s=None, torque_nm=None,
                  inlet_static_pa=None, discharge_static_pa=None, independent_dp_pa=None,
                  ports={k: station.copy() for k in PORTS})
    return dict(specimen_ref=None, configuration_sha256=None, plan_sha256=None,
                frozen_model_sha256=None, cp_j_kg_k=None, max_mass_residual_kg_s=None,
                max_pressure_residual_pa=None, **{r: deepcopy(window) for r in ROLES})


def require(ok, message):
    if not ok:
        raise ValueError(message)


def number(value):
    require(type(value) in (int, float) and math.isfinite(value), "expected finite reading")
    return value


def audit(doc, raw_paths):
    skeleton = template()
    require(set(doc) == set(skeleton), "unexpected or missing fields")
    require(re.fullmatch(r"SPEC-[0-9a-f]{12}", str(doc["specimen_ref"])), "use an anonymous specimen")
    for key in ("configuration_sha256", "plan_sha256", "frozen_model_sha256"):
        require(re.fullmatch("[0-9a-f]{64}", str(doc[key])), "missing evidence digest")
    cp = number(doc["cp_j_kg_k"])
    mass_limit, dp_limit = number(doc["max_mass_residual_kg_s"]), number(doc["max_pressure_residual_pa"])
    require(min(cp, mass_limit, dp_limit) > 0, "missing property or preregistered limits")
    a, b = (doc[role] for role in ROLES)
    require(a["session_ref"] != b["session_ref"] and a["raw_sha256"] != b["raw_sha256"], "reused session")
    require(number(a["end_s"]) <= number(b["start_s"]) or
            number(b["end_s"]) <= number(a["start_s"]), "overlapping sessions")
    out = {}
    for role, path in zip(ROLES, raw_paths, strict=True):
        w = doc[role]
        require(re.fullmatch(r"RUN-[0-9a-f]{12}", str(w["session_ref"])), "use an anonymous run ID")
        require(set(w) == set(skeleton[role]) and set(w["ports"]) == set(PORTS), "expected six stations")
        require(re.fullmatch("[0-9a-f]{64}", str(w["calibration_register_sha256"])), "missing calibration digest")
        with path.open("rb") as f:
            require(path.stat().st_size > 0 and hashlib.file_digest(f, "sha256").hexdigest() == w["raw_sha256"],
                    "missing or altered session")
        for key, value in w.items():
            if key not in ("ports", "session_ref") and not key.endswith("_sha256"):
                number(value)
        require(w["valid_from_s"] <= w["start_s"] < w["end_s"] <= w["valid_to_s"] and
                w["end_s"] - w["start_s"] >= MIN_SECONDS, "invalid duration or calibration")
        require(min(w["fan_kg_s"], w["fan_rad_s"], w["torque_nm"]) > 0 and 0 <= w["bypass_kg_s"] < w["fan_kg_s"],
                "requires forward, driven, steady flow")
        flows, heat, heads = {}, {}, {}
        for key in PORTS:
            p = w["ports"][key]
            require(set(p) == set(skeleton[role]["ports"][key]) and
                    all(number(x) > 0 for x in p.values()), "expected positive flows and Kelvin temperatures")
            flows[key] = p["flow_kg_s"]
            heads[key] = p["head_k"]
            heat[key] = cp * flows[key] * (p["downstream_k"] - p["upstream_k"])
        dm = w["fan_kg_s"] - w["bypass_kg_s"] - sum(flows.values())
        dp = w["discharge_static_pa"] - w["inlet_static_pa"] - w["independent_dp_pa"]
        out[role] = dict(mass_residual_kg_s=dm, pressure_residual_pa=dp,
                         within_balance_limits=abs(dm) <= mass_limit and abs(dp) <= dp_limit,
                         bypass_fraction=w["bypass_kg_s"]/w["fan_kg_s"],
                         shaft_w=w["fan_rad_s"]*w["torque_nm"], air_heat_w=heat,
                         hottest_head_k=max(heads.values()), minimum_flow_kg_s=min(flows.values()))
    return dict(physical_validation=False, windows=out)


if __name__ == "__main__":
    if sys.argv[1:] == ["--template"]:
        result = template()
    else:
        record, calibration, holdout = map(Path, sys.argv[1:])
        result = audit(json.loads(record.read_text()), (calibration, holdout))
    print(json.dumps(result, indent=2, allow_nan=False))
    if "windows" in result and not all(r["within_balance_limits"] for r in result["windows"].values()):
        sys.exit(1)
