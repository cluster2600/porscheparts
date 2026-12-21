"""Test whether a non-stalled cascade point can supply the CFD plenum demand."""
import json
import math
from pathlib import Path
import sys

import flat_fan_993_f0 as f
from stage import trade, budget


def match(data, case, row, area_ratio=1., *, include_point=False):
    m = f.load_model(data["radius"])
    m.MAX_BLADE_AXIAL_PROJECTION_MM = row["chord_limit_mm"]
    m.VORTEX_EXPONENT = row["vortex"]
    rotor = f.design(m, 7, row["design_rpm"], row["gain"])
    ref = data["points"][1]
    v = ref["exit_profile"]
    kinetic = area_ratio**2*.5*sum(e["axial_velocity_m_s"]**3 for e in v)/sum(e["axial_velocity_m_s"] for e in v)
    total = (case["static_feed_pa_at_density_1"]+case.get("kinetic_m2_s2",kinetic))*m.air_density()
    flow = case.get("flow", ref["flow"])
    k = total/flow**2
    def perf(q, rpm):
        return m.rotor_performance(rotor, q, rpm, stator_vanes=data["vanes"], **f.CONFIGS["rotor_and_stator"])
    q = m._root(lambda x: k*x*x-perf(x,6000)["useful_pressure_pa"], .5, 4, 1e-7)
    scale = (budget/perf(q,6000)["shaft_power_w"])**(1/3)
    q *= scale
    rpm = scale*6000
    point = perf(q,rpm)
    stalled = 0
    for e, vane in zip(point["exit_stations"], data["vanes"]):
        alpha = math.degrees(math.atan2(e["swirl_m_s"],e["axial_velocity_m_s"]))
        stalled += int(m.cascade(alpha,vane["inlet_metal_deg"],vane["outlet_metal_deg"],vane["solidity"])["stalled"])
    valid = (not stalled and not point["stalled_station_count"] and not point["exit_collapsed_station_count"]
             and abs(point["useful_pressure_pa"]-k*q*q)<.1 and abs(point["shaft_power_w"]-budget)<.1
             and m.angular_speed(rpm)*data["radius"]/1000 < 128)
    result = dict(required_pa=total, available_pa=ref["pressure_pa"], required_air_w=total*flow,
                stator_stall_count=stalled, rotor_stall_count=point["stalled_station_count"],
                admissible_flow_m3_s=q if valid else None)
    if include_point and valid:
        result["point"] = dict(flow=q, rpm=rpm, pressure_pa=point["useful_pressure_pa"],
                               exit_profile=point["exit_stations"])
    return result


if __name__ == "__main__":
    root = Path(sys.argv[1])
    path = root/"results.json"
    results = json.loads(path.read_text())
    for n, row in zip(("270","300"), trade["best_by_size"]):
        r = results[n]
        for key in ("direct","expanded"):
            ratio = 1 if key=="direct" else (row["radius_mm"]**2-r["model"]["hub"]**2)/(180**2-60**2)
            r[key]["match"] = match(r["model"],r[key]["cases"][-1],row,ratio)
            print(n,key,r[key]["match"])
    path.write_text(json.dumps(results,indent=2,allow_nan=False)+"\n")
