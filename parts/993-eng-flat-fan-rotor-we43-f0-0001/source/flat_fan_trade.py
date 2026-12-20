"""993 horizontal rotor screening. Run beside flat_fan_993_f0.py with NumPy."""
import itertools
import json
import math
from collections import Counter
from pathlib import Path

import flat_fan_993_f0 as f

EVIDENCE = Path(__file__).resolve().parents[1] / "evidence"
HOT = f.ROOT / "twins/993-intercooler/750-hp/hot-weather/results/study.json"
# Density scenarios only, including assumed cured laminates. No strength equivalence.
DENSITIES = {"aramid_epoxy": 1380, "carbon_aramid_epoxy": 1480, "carbon_epoxy": 1580,
             "WE43": 1840, "AlSi10Mg": 2670, "Ti6Al4V": 4430}
LOADS = (0.8, 1.0, 1.2)


def point(m, rotor, power, resistance, stator=True):
    # Solve once at fixed speed, then use similarity on the quadratic system.
    cfg = f.CONFIGS["rotor_and_stator" if stator else "rotor_only"]
    k = m.system_coefficient() * resistance
    def residual(q):
        return m.rotor_performance(rotor, q, 6000, **cfg)["useful_pressure_pa"] - k*q*q

    if residual(1) <= 0 or residual(4) >= 0:
        return None
    q = m._root(lambda q: -residual(q), 1, 4, 1e-8, guess=2.4)
    p = m.rotor_performance(rotor, q, 6000, **cfg)
    if p["shaft_power_w"] <= 0:
        return None
    scale = (power / p["shaft_power_w"]) ** (1/3)
    rpm = 6000 * scale
    q *= scale
    check = m.rotor_performance(rotor, q, rpm, **cfg)
    tip = m.angular_speed(rpm) * rotor["tip_radius_mm"] / 1000
    if (check["stalled_station_count"] or check["exit_collapsed_station_count"]
            or tip > f.MAX_TIP_SPEED_M_S or not 0 < check["efficiency"] <= 1
            or abs(check["shaft_power_w"] - power) > 0.1
            or abs(check["useful_pressure_pa"] - k*q*q) > 0.1):
        return None
    return dict(flow_m3_s=q, rpm=rpm, tip_m_s=tip, pa=k*q*q,
                efficiency=check["efficiency"], torque_nm=power/m.angular_speed(rpm))


def screen():
    hot = json.loads(HOT.read_text())
    power = hot["assumptions"]["total_shaft_budget_w"] - hot["selected"]["design_point"]["cooler_shaft_power_w"]
    ref = json.loads((EVIDENCE / "flat-fan-993-f0.json").read_text())
    cad = json.loads((EVIDENCE / "cad-summary.json").read_text())
    tip = ref["envelope"]["tip_radius_mm"]
    m = f.load_model(tip)
    base = f.design(m, 9, 7000, 1.2)
    if (not cad["valid"] or cad["solids"] != 1 or cad["tessellation_open_edges"]
            or any(not math.isclose(a[k], b[k], abs_tol=1e-10, rel_tol=0)
                   for a, b in zip(base["sections"], ref["chosen_design"]["sections"], strict=True)
                   for k in a)):
        raise ValueError("Recheck F0 evidence before varying blades")
    def evaluate(d):
        return [point(m, d, power, k) for k in LOADS]

    def volume(d):
        return m.blade_mass_properties(d, 1)["mass_kg"] * d["blade_count"] * 1e6

    baseline = evaluate(base)
    counts = Counter()
    best_by_size = {}
    rows = []
    for radius, z, n, gain, vortex, limit in itertools.product(
            (tip, 150, 165),
            (7, 9, 11, 13, 15), range(6000, 8501, 500), (0.8, 0.9, 1, 1.1, 1.2, 1.3),
            (0.5, 1.0, 1.5), (38, 44, 50)):
        if radius != m.blade_tip_radius_mm():
            m = f.load_model(radius)
        m.VORTEX_EXPONENT = vortex
        m.MAX_BLADE_AXIAL_PROJECTION_MM = limit
        if m.angular_speed(n)*radius/1000 > f.MAX_TIP_SPEED_M_S:
            counts["design_speed"] += 1
            continue
        d = f.design(m, z, n, gain)
        if not d or d["design_exit_collapsed_station_count"]:
            counts["design"] += 1
            continue
        # Recheck after the generator updates stagger for the clipped chord.
        projection = max(s["chord_mm"] * math.cos(math.radians(s["stagger_deg"])) for s in d["sections"])
        if projection > 50:
            counts["axial"] += 1
            continue
        points = evaluate(d)
        if not all(points):
            counts["operating"] += 1
            continue
        counts["screened"] += 1
        rows.append(dict(radius_mm=radius, blades=z, design_rpm=n, gain=gain, vortex=vortex,
                         chord_limit_mm=limit, axial_mm=projection, blade_set_cm3=volume(d),
                         points=points, sections=d["sections"]))
    # Keep nondominated designs by minimum flow across loads and blade volume.
    front = []
    for row in sorted(rows, key=lambda r: r["blade_set_cm3"]):
        worst = min(p["flow_m3_s"] for p in row["points"])
        row["worst_m3_s"] = worst
        size = row["radius_mm"]
        if size not in best_by_size or worst > best_by_size[size]["worst_m3_s"]:
            best_by_size[size] = row
        if not front or worst > front[-1]["worst_m3_s"]:
            front.append(row)
    for row in best_by_size.values():
        m = f.load_model(row["radius_mm"])
        m.MAX_BLADE_AXIAL_PROJECTION_MM = row["chord_limit_mm"]
        m.VORTEX_EXPONENT = row["vortex"]
        d = f.design(m, row["blades"], row["design_rpm"], row["gain"])
        row["without_stator"] = point(m, d, power, 1, False)
    for row in front + list(best_by_size.values()):
        row["blade_set_g"] = {k: v * row["blade_set_cm3"]/1000 for k, v in DENSITIES.items()}
    return dict(status="1D hypotheses only", power_w=power, resistance_factors=LOADS,
                density_kg_m3=DENSITIES, counts=counts, baseline=baseline,
                baseline_blades_cm3=volume(base), rotor_height_mm=cad["bbox_mm"][5]-cad["bbox_mm"][2],
                cooler_depth_mm=hot["selected"]["geometry"]["depth_mm"], best_by_size=list(best_by_size.values()), frontier=front)


if __name__ == "__main__":
    result = screen()
    print(result["counts"], len(result["frontier"]))
    (EVIDENCE / "flat-fan-trade.json").write_text(json.dumps(result, indent=1, allow_nan=False)+"\n")
