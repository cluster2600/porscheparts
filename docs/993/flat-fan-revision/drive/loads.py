"""Conditional ratio screen and two-shaft static reactions. No hardware ratings."""
from hashlib import sha256
import json
from math import asin, cos, pi, radians, tan
from pathlib import Path
import sys

import numpy as np

here=Path(__file__).resolve().parent
thermal=here.parents[1]/"flat-fan-installed/thermal"
sys.path.insert(0,str(thermal))
from matrix import audit,budget,duty,solve,temps


def supports(axis,a,b,forces):
    # Relative to shaft intersection. A locates the thrust. B floats axially.
    force=sum(f for x,f in forces)
    moment=sum(np.cross(x-a*axis,f) for x,f in forces)
    rb=np.cross(axis,moment)/(b-a)
    ra=-force-rb
    assert np.linalg.norm(force+ra+rb)<1e-8
    assert np.linalg.norm(np.cross(axis,moment+np.cross((b-a)*axis,rb)))<1e-8
    return dict(locator_N=ra.tolist(),floating_N=rb.tolist(),external_torque_Nm=float(axis@moment))


def run():
    audit()
    parts=here/"results.json"
    ref=json.loads(parts.read_text())
    assert not ref["torque_transfer_verified"] and ref["source_sha256"]==sha256((here/"Program.cs").read_bytes()).hexdigest()
    for k,r in (("Driver",37.5),("Driven",40)):
        assert abs(ref["parts"][k]["bounds_mm"][1][0]-r)<.01
    eta=.97
    rows=[]
    for radius in (40,38.75,37.5,36.25,35):
        ratio=radius/40
        cases=[solve("split",mode,t,ratio) for mode in duty for t in temps]
        assert all(not c["model_flags"] for c in cases)
        peak=max(c["shaft_w"] for c in cases)
        total=max(c["shaft_w"]/eta**2+c["charge_cooler"]["cooler_shaft_power_w"] for c in cases)
        rows.append(dict(ratio=ratio,peak_fan_W=peak,peak_drive_W=peak/eta**2,peak_combined_W=total,
                         within_assumed_budget=bool(total<=15000 and peak/eta**2<=budget)))
    ratio=max(v["ratio"] for v in rows if v["within_assumed_budget"])
    assert ratio==.9375
    peak=max((solve("split",mode,t,ratio) for mode in duty for t in temps),key=lambda c:c["torque_nm"])
    torque=peak["torque_nm"]
    assert abs(torque*peak["fan_rpm"]*pi/30-peak["shaft_w"])<1e-7
    delta=torque/(eta*.040)
    pretension=200.
    assert pretension>delta/2
    alpha=asin(.0025/.117)
    belt=np.array([-.0025/.117*delta,0.,-cos(alpha)*2*pretension])
    ft=torque/.012
    a=ft*tan(radians(20))/2**.5
    gear=np.array([ft,a,a])
    point=np.array([0,-.012,.012])
    y,z=np.eye(3)[1:]
    jack=supports(y,-.040,-.213,[(point,-gear),(-.250*y,belt)])
    vertical=supports(z,.035,.197,[(point,gear)])
    assert np.isclose(jack["external_torque_Nm"],-torque) and np.isclose(vertical["external_torque_Nm"],torque)
    return dict(status="conditional_split_network_only",load_capacity_verified=False,
                geometry_sha256=sha256(parts.read_bytes()).hexdigest(),
                thermal_model_sha256=sha256((thermal/"matrix.py").read_bytes()).hexdigest(),
                assumed_efficiency_per_stage=eta,drive_budget_W=budget,trials=rows,
                selected_ratio=ratio,required_efficiency=rows[2]["peak_fan_W"]/budget,
                peak_torque_case=dict(ambient_C=peak["ambient_c"],duty=peak["duty"],rpm=peak["fan_rpm"],
                    fan_Nm=torque,jack_Nm=torque/eta,crank_Nm=torque*ratio/eta**2,
                    pulley_speed_m_s=peak["fan_rpm"]*pi/30*.04,
                    belt_length_mm=234*cos(alpha)+77.5*pi+5*alpha,
                    tight_N=pretension+delta/2,slack_N=pretension-delta/2,
                    wheel_force_N=gear.tolist(),pulley_force_N=belt.tolist(),jack=jack,vertical=vertical))


if __name__=="__main__":
    print(json.dumps(run(),indent=2,allow_nan=False))
