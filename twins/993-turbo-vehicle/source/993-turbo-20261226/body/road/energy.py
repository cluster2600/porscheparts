"""Nominal axle work and effective kinetic energy from the archived drive."""
import csv
import hashlib
import json
import math
from pathlib import Path

here = Path(__file__).resolve().parent
run = here / "../../gpu993"
for name in ("drive.csv", "inputs.json", "scenarios.csv"):
    digest = hashlib.sha256((run/name).read_bytes()).hexdigest()
    if f"{digest}  {name}" not in (run/"SHA256SUMS").read_text().splitlines():
        raise ValueError(f"Changed drive input: {name}")
cfg = json.loads((run/"inputs.json").read_text())
with (run/"scenarios.csv").open(newline="") as f:
    case, = [r for r in csv.DictReader(f) if int(r["id"]) == cfg["nominal_index"]]
with (run/"drive.csv").open(newline="") as f:
    rows = [{k: float(v) if v else None for k, v in r.items()} for r in csv.DictReader(f)]
assert cfg["profile"] == "993T-CH-1PF316-18" and case["id"] == "3280" and len(rows) == 445
eta = float(case["efficiency"])
mass = float(case["mass_kg"])
effective = mass * (1 + float(case["rot_fraction"]))
limit = mass * cfg["gravity"] * float(case["mu"])
drag = .5 * cfg["air_density_kg_m3"] * float(case["CdA_m2"])
roll = mass * cfg["gravity"] * float(case["Crr"])

for r in rows:
    v = r["speed_kmh"]/3.6
    g = int(r["gear"])
    if g:
        ratio = cfg["gear_ratios_including_final"][g-1]
        r["map_N"] = math.tau * ratio * r["torque_Nm"]/float(case["circ_m"])
        assert (eta*r["map_N"] > limit) == (g == 1)
        assert math.isclose(r["tractive_N"], min(limit, eta*r["map_N"]))
    else:
        assert r["tractive_N"] == 0 and r["rpm"] is r["torque_Nm"] is None
    assert math.isclose(r["drag_N"], drag*v*v) and math.isclose(r["rolling_N"], roll)

# The outgoing and incoming gear samples also delimit the full clutch-open interval.
spans = {}
last = 1
for a, b in zip(rows, rows[1:]):
    dt, dx = b["time_s"]-a["time_s"], b["distance_m"]-a["distance_m"]
    assert dt > 0 and dx > 0
    if a["gear"] == b["gear"] != 0:
        last = int(a["gear"])
        phase = f"G{last}"
    else:
        assert not a["gear"] or not b["gear"]
        phase = f"S{last}{last+1}"
    spans.setdefault(phase, []).append((a, b, dt, dx))
assert list(spans) == "G1 S12 G2 S23 G3 S34 G4 S45 G5 S56 G6".split()

def kinetic(r):
    return .5 * effective * (r["speed_kmh"]/3.6)**2

def budget(phase, span):
    def work(key):
        return math.fsum(.5*(a[key]+b[key])*dx for a, b, dt, dx in span)
    dt = sum(s[2] for s in span)
    dx = sum(s[3] for s in span)
    if phase.startswith("S"):
        assert math.isclose(dt, cfg["shift_s"])
        mapped = wheel = 0.
    else:
        mapped, wheel = work("map_N"), work("tractive_N")
        time_integral = math.fsum(.5*math.tau/60 * dt * (a["torque_Nm"]*a["rpm"] +
                                  b["torque_Nm"]*b["rpm"]) for a, b, dt, dx in span)
        assert math.isclose(mapped, time_integral, rel_tol=5e-5)
    loss = wheel*(1/eta-1)
    margin = max(0., mapped-wheel/eta)
    aero, tyres = work("drag_N"), work("rolling_N")
    change = kinetic(span[-1][1])-kinetic(span[0][0])
    residual = wheel-aero-tyres-change
    assert math.isclose(mapped, margin+loss+wheel, abs_tol=1e-6)
    assert abs(residual) < max(.01, .0001*abs(change)), (phase, residual, change)
    return [dt, dx, mapped/1000, margin/1000, loss/1000, wheel/1000, aero/1000,
            tyres/1000, change/1000, residual]

parts = {p: budget(p, span) for p, span in spans.items()}
total = [math.fsum(col) for col in zip(*parts.values())]
assert math.isclose(total[0], float(case["drive_s"])) and math.isclose(total[1], float(case["drive_m"]))
assert math.isclose(total[-2]*1000, kinetic(rows[-1])-kinetic(rows[0]))
assert math.isclose(total[7]*1000, roll*total[1])
assert abs(total[-1]) < 1e-4*total[-2]*1000
# Independent quadrature in time, recomputing both road loads from speed.
def net_power(r, engaged):
    v = r["speed_kmh"]/3.6
    return v*((r["tractive_N"] if engaged else 0) - drag*v*v - roll)

power_work = math.fsum(.5*dt*(net_power(a, p.startswith("G")) + net_power(b, p.startswith("G")))
                       for p, span in spans.items() for a, b, dt, dx in span)
time_error = power_work - (kinetic(rows[-1])-kinetic(rows[0]))
assert abs(time_error) < 1e-4*total[-2]*1000
print(f"Residuals in joules by distance {total[-1]:+.3f}, by time {time_error:+.3f}")
parts["total"] = total
with (here/"balance.csv").open("w", newline="") as f:
    w = csv.writer(f)
    w.writerow("phase duration_s distance_m map_kJ cap_margin_kJ drive_loss_kJ wheel_kJ drag_kJ rolling_kJ delta_kinetic_kJ residual_J".split())
    for p, values in parts.items():
        w.writerow([p, *(f"{x:.6f}" for x in values)])
