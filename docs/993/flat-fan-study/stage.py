"""Off-design screening of actual fixed vane rows on the two flat-fan rotors."""
import json
import math
import sys
from pathlib import Path

import flat_fan_993_f0 as f
import fan_stator_f1 as stator
from flat_fan_trade import EVIDENCE, LOADS

trade = json.loads((EVIDENCE / "flat-fan-trade.json").read_text())
budget = trade["power_w"]


def optimise(row):
    r = row["radius_mm"]
    m = f.load_model(r)
    m.MAX_BLADE_AXIAL_PROJECTION_MM = row["chord_limit_mm"]
    m.VORTEX_EXPONENT = row["vortex"]
    rotor = f.design(m, row["blades"], row["design_rpm"], row["gain"])
    assert len(rotor["sections"]) == len(row["sections"]) == 11
    for a, b in zip(rotor["sections"], row["sections"]):
        assert all(abs(a[k]-b[k]) < 1e-8 for k in a)
    cfg = f.CONFIGS["rotor_and_stator"]
    mid = row["points"][1]
    exit_flow = m.rotor_performance(rotor, mid["flow_m3_s"], mid["rpm"], **cfg)["exit_stations"]
    for e in exit_flow:
        e["swirl_angle_deg"] = math.degrees(math.atan2(e["swirl_m_s"], e["axial_velocity_m_s"]))

    def solve(vanes, load):
        def perf(q, rpm):
            return m.rotor_performance(rotor, q, rpm, stator_vanes=vanes, **cfg)
        k = m.system_coefficient()*load
        q = m._root(lambda x: k*x*x-perf(x, 6000)["useful_pressure_pa"], 1, 4, 1e-8, guess=2)
        ratio = (budget/perf(q, 6000)["shaft_power_w"])**(1/3)
        q *= ratio
        rpm = 6000*ratio
        p = perf(q, rpm)
        if (p["stalled_station_count"] or p["exit_collapsed_station_count"]
                or abs(p["useful_pressure_pa"]-k*q*q) > .1 or abs(p["shaft_power_w"]-budget) > .1
                or m.angular_speed(rpm)*r/1000 > 128):
            return None
        for v, x in zip(vanes, p["exit_stations"]):
            angle = math.degrees(math.atan2(x["swirl_m_s"], x["axial_velocity_m_s"]))
            if angle <= 0 or m.cascade(angle, v["inlet_metal_deg"], v["outlet_metal_deg"], v["solidity"])["stalled"]:
                return None
        return dict(flow=q, rpm=rpm, pressure_pa=k*q*q, loss_pa=p["stator_loss_pa"],
                    exit_profile=p["exit_stations"])

    valid = []
    for count in stator.VANE_COUNT_CANDIDATES:
        tone = stator.tone_screen(count, 7, 128/343)
        if not tone["coprime_with_blades"] or not tone["bpf_interaction_cut_off"]:
            continue
        for df in (.30, .35, .40, .45, .50, .55):
            stator.TARGET_DIFFUSION_FACTOR = df
            vanes = stator.design_vanes(exit_flow, count)
            if max(v["chord_mm"] for v in vanes) > 52:
                continue
            points = [solve(vanes, load) for load in LOADS]
            if all(points):
                valid.append(dict(count=count, diffusion=df, vanes=vanes, points=points,
                                  worst=min(p["flow"] for p in points)))
    best = max(valid, key=lambda x: (round(x["worst"], 7), -x["count"]))
    return dict(radius=r, hub=rotor["hub_radius_mm"], blades=rotor["sections"],
                valid=len(valid), generic=mid["flow_m3_s"], **best)


if __name__ == "__main__":
    for row in trade["best_by_size"][:2]:
        data = optimise(row)
        print(data["radius"], data["count"], data["diffusion"], data["valid"], data["points"][1]["flow"])
        Path(sys.argv[1], str(round(2*data["radius"]))+".json").write_text(json.dumps(data, indent=2)+"\n")
