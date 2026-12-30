"""Change only the final shift. Speeds in m/s unless labelled otherwise."""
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

rpm = cfg["rpm"]
torque = cfg["curves_Nm"][case["curve"]]
circ = float(case["circ_m"])
fifth, sixth = cfg["gear_ratios_including_final"][-2:]
mph = .44704
v120, v130, v140 = [s*mph for s in (120, 130, 140)]
assert max(r["speed_kmh"]/3.6 for r in rows if 1 <= r["gear"] < 5) < v120

def leg(q, start, end):
    k = circ/(60*q)
    gain = math.tau*q*eta/circ
    assert gain*max(torque) < limit
    assert rpm[0]*k <= start <= end <= rpm[-1]*k
    elapsed = 0.
    for n0,n1,t0,t1 in zip(rpm,rpm[1:],torque,torque[1:]):
        lo, hi = max(start,n0*k), min(end,n1*k)
        if hi <= lo:
            continue
        # On each torque segment the net force is peak - drag*(v-centre)**2.
        slope = gain*(t1-t0)/((n1-n0)*k)
        centre = slope/(2*drag)
        peak = gain*t0 - slope*n0*k - roll + drag*centre**2
        scale = math.sqrt(drag/peak)
        elapsed += effective/math.sqrt(peak*drag) * (
            math.atanh((hi-centre)*scale) - math.atanh((lo-centre)*scale))
    return elapsed

def crossing(target):
    for a,b in zip(rows,rows[1:]):
        va,vb = a["speed_kmh"]/3.6,b["speed_kmh"]/3.6
        if va <= target < vb:
            return a["time_s"] + (b["time_s"]-a["time_s"])*(target-va)/(vb-va)
    raise ValueError("Unreached speed")

base = [crossing(v) for v in (v120,v130,v140)]
assert (cfg['shift_rpm'], cfg['shift_s']) == (6250, .25)
cases = []
for shift in (5750,6000,6250):
    v = shift*(circ/(60*fifth))
    assert v120 < v < v140
    t = leg(fifth,v120,v)
    for pause in (.15,.25,.45):
        # Exact coast with quadratic drag and constant rolling resistance.
        angle = math.atan(v*math.sqrt(drag/roll)) - pause*math.sqrt(drag*roll)/effective
        resume = math.sqrt(roll/drag)*math.tan(angle)
        assert 0 < resume < v
        # Keep the first rising crossing even if a shift drops below it again.
        first = leg(fifth,v120,v130) if v130 <= v else t+pause+leg(sixth,resume,v130)
        second = t+pause+leg(sixth,resume,v140)-first
        if shift == cfg["shift_rpm"] and pause == cfg["shift_s"]:
            errors = [first-(base[1]-base[0]), second-(base[2]-base[1])]
            print("Nominal minus archive (s)", errors)
            assert max(map(abs,errors)) < .001
        cases.append((shift,pause,v/mph,resume/mph,first,second,first-2.8,second-4.8))
assert len(cases) == 9 and all(c[4]>0 and c[5]>0 for c in cases)
with (here/"shifts.csv").open("w", newline="") as f:
    w = csv.writer(f)
    w.writerow("rpm interruption_s entry_mph resume_mph t120_130_s t130_140_s delta120_130_s delta130_140_s".split())
    for n,*xs in cases:
        w.writerow([n, *(f"{x:.6f}" for x in xs)])
