"""Synthetic checks only. Nothing written to the measurements catalogue."""
from copy import deepcopy
from hashlib import sha256
from math import isclose
from pathlib import Path
from tempfile import TemporaryDirectory

from audit import audit, template, ROLES

with TemporaryDirectory() as folder:
    inputs = []
    doc = template()
    doc.update(specimen_ref="SPEC-012345abcdef", configuration_sha256="a"*64,
               plan_sha256="b"*64, frozen_model_sha256="c"*64,
               cp_j_kg_k=1000, max_mass_residual_kg_s=.01, max_pressure_residual_pa=5)
    for i, role in enumerate(ROLES):
        path = Path(folder)/role
        path.write_bytes(b"synthetic "+role.encode())
        inputs.append(path)
        w = doc[role]
        w.update(session_ref=f"RUN-{i:012d}", raw_sha256=sha256(path.read_bytes()).hexdigest(),
                 calibration_register_sha256="d"*64, valid_from_s=0, valid_to_s=60,
                 start_s=i*30, end_s=i*30+20, fan_kg_s=1.3, bypass_kg_s=.1,
                 fan_rad_s=500, torque_nm=10, inlet_static_pa=-200,
                 discharge_static_pa=800, independent_dp_pa=1000)
        for j, station in enumerate(w["ports"].values()):
            station.update(flow_kg_s=.2, upstream_k=300, downstream_k=320, head_k=390+j)
    report = audit(doc, inputs)
    assert report["physical_validation"] is False
    for result in report["windows"].values():
        assert result["within_balance_limits"] and isclose(result["mass_residual_kg_s"], 0, abs_tol=1e-12)
        assert isclose(result["bypass_fraction"], 1/13) and result["shaft_w"] == 5000
        assert result["hottest_head_k"] == 395 and sum(result["air_heat_w"].values()) == 24000

    for key, value in [("raw_sha256", "f"*64), ("session_ref", doc["calibration"]["session_ref"]),
                       ("raw_sha256", doc["calibration"]["raw_sha256"]), ("start_s", 19),
                       ("valid_to_s", 49), ("end_s", 38), ("ports", {}), ("fan_kg_s", float("nan"))]:
        bad = deepcopy(doc)
        bad["holdout"][key] = value
        try:
            audit(bad, inputs)
        except ValueError:
            continue
        raise AssertionError(key)
    for key, value in [("fan_kg_s", 1.4), ("independent_dp_pa", -1000)]:
        bad = deepcopy(doc)
        bad["holdout"][key] = value
        assert not audit(bad, inputs)["windows"]["holdout"]["within_balance_limits"]
print("Synthetic calibration and holdout arithmetic checked with ten fault cases.")
