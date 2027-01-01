"""Private, conditional 993 cabin heat balance and 14 V source screen. See performance.md."""
import csv
import hashlib
import os
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
# Outside °C, target °C, shell W/K, outside air m³/h, solar W, latent W
CASES = {
    "mild":   {"heat": (5,20,45,30,0,0), "cool": (30,24,45,30,500,100)},
    "design": {"heat": (-5,20,65,60,0,0), "cool": (35,24,65,60,900,250)},
    "severe": {"heat": (-12,20,90,90,0,0), "cool": (40,24,90,90,1500,500)},
}
SOURCES = (75, 100, 115, 175, 240)
SYSTEMS = ("GTS", "E_Duo", "Split")
AIR = 1.2 * 1005 / 3600  # W/K per m³/h

def trial(system, mode, weather="design", base=35, aux=20, pump=80, cop=2.4,
          gts_flow=300, efficiency=0.9):
    cold = mode == "heat"
    outside, target, ua, fresh, solar, latent = CASES[weather][mode]
    gains = 150 + solar
    room = abs(target - outside)*ua + (-gains if cold else gains)
    ventilation = fresh*AIR*abs(target - outside)
    load = room + ventilation + latent
    if system == "GTS":
        flow, low, high, cap = gts_flow, aux, 0, pump * 14 * cop
        drive = pump
    else:
        flow = 253
        comp, fan = {"E_Duo": (2560,195), "Split": (1430,100)}[system]
        low = (91 + (0 if cold else fan))/14
        high = 2000 if cold else comp
        drive = high / efficiency / 14
        cap = 2000 if cold else 3000
    assert flow >= fresh and load > 0 and drive > 0
    total = base + low + drive
    supply = target + (room if cold else -room)/(flow*AIR)
    # At set point only. Sensible contribution at vents excludes conditioning outside air.
    limit = 45 if cold else 5
    air_cap = abs(target - limit)*flow*AIR + ventilation + latent
    result = dict(demand_W=load, total_A=total, hvac_A=low+drive, rail48_A=high/48,
                  required_supply_C=supply, gross_thermal_W=cap, full_thermal_W=min(cap,air_cap),
                  room_W=room, fresh_W=ventilation, latent_W=latent, flow_m3h=flow,
                  air_limit_W=air_cap, rail48_input_W=high, conversion_loss_W=high*(1/efficiency-1))
    for source in SOURCES:
        # Optimistic continuous modulation of the actuator only. Auxiliaries stay on.
        fraction = max(0, min(1, (source-base-low)/drive))
        result[f"margin_{source}_A"] = source-total
        result[f"bus{source}_thermal_W"] = min(fraction*cap,air_cap)
    assert all(0 <= result[f"bus{s}_thermal_W"] <= result["full_thermal_W"] for s in SOURCES)
    assert all(result[f"bus{a}_thermal_W"] <= result[f"bus{b}_thermal_W"] for a,b in zip(SOURCES,SOURCES[1:]))
    return {k:round(v,2) for k,v in result.items()}

def transient(r, mode, source, mass, dt=1):
    """One thermal node, ideal setpoint clamp. Same fresh-air stream as trial()."""
    outside, target, ua, fresh, solar, latent = CASES["design"][mode]
    heating = mode == "heat"
    cabin = outside if heating else 50.0
    direction = 1 if heating else -1
    vent_limit = 45 if heating else 5
    # Central electrical assumptions, retaining the independent auxiliary load.
    drive = r["rail48_input_W"]/(.9*14) if r["rail48_input_W"] else 80
    aux = r["hvac_A"]-drive
    power = r["gross_thermal_W"]*max(0,min(1,(source-35-aux)/drive))
    assert abs(min(r["air_limit_W"],power)-r[f"bus{source}_thermal_W"])<0.2
    snapshots={}
    reached=None
    for step in range(1,round(3600/dt)+1):
        # Fan and outside-air conditioning are both required even below the target.
        intake = AIR*fresh*(outside-cabin)
        supply = AIR*r["flow_m3h"]*(vent_limit-cabin)
        air = direction*min(direction*supply, power-latent+direction*intake)
        net = ua*(outside-cabin)+solar+150+air
        cabin += net*dt/mass
        if direction*(cabin-target)>=0:
            cabin=target
            if reached is None: reached=step*dt
        if step*dt in (600,1800,3600):
            snapshots[f"after_{int(step*dt/60)}min_C"]=round(cabin,3)
    return dict(available_A=source,capacity_J_K=mass,first_target_s=reached,**snapshots)

def audit():
    pins = {
        "boreal.pdf":"11108496aab1ff045a5415efb844586157be0bdf23eb8fd79b262c3e89ee748c",
        "catalogue-2025-e-duo-condenseur-compresseur.pdf":"38ca01072641e4dadc6df5498e890aba7d5b0d679b77a0839e439ec5a3d49732",
        "cierzo-360.pdf":"f14d9e3a28d690dee0100dc15605e14c27dbfd4bf77ac4724a039fe898cabe3b",
        "elec-compressor.pdf":"68d4d1c860071a1361c827bf26efb77310957d8de10953690a5d742faad566df",
        Path(os.environ.get("TWIN_993_DOCUMENTS", ROOT)).expanduser().resolve() / "P993-Manuel de Bord.pdf":"830c01f09918d82d3907d9a7a5c849a7bf014446fd70cfb1bf2328895103c032"
    }
    for name, pin in pins.items():
        assert hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==pin, name

if __name__ == "__main__":
    audit()
    central = {s:{m:trial(s,m) for m in ("heat","cool")} for s in SYSTEMS}
    h,c = central["GTS"].values()
    assert h["total_A"]==135 and h["demand_W"]==1977.5 and c["demand_W"]==2236.1
    assert h["bus100_thermal_W"]==1512 and c["bus115_thermal_W"]==2016
    assert trial("GTS","cool",base=55,aux=30)["bus75_thermal_W"] == 0
    assert central["E_Duo"]["heat"] == central["Split"]["heat"]
    for sys, watts in (("E_Duo",2560),("Split",1430)):
        c=central[sys]["cool"]
        assert abs((c["hvac_A"]*14-91-(195 if sys=="E_Duo" else 100))*.9-watts)<.1
        assert c["full_thermal_W"]<c["demand_W"]<c["gross_thermal_W"]
    (ROOT/"performance.json").write_text(json.dumps(central,indent=2)+"\n")
    rows=[]
    for system in SYSTEMS:
        # Single-factor changes in addition to combined mild and severe weather.
        variations=[{},dict(base=20),dict(base=55)]
        if system=="GTS":
            variations += [dict(aux=10),dict(aux=30),dict(pump=40),dict(pump=60),
                           dict(cop=1.5),dict(cop=3),dict(gts_flow=200),dict(gts_flow=400)]
        else:
            variations += [dict(efficiency=.85),dict(efficiency=.95)]
        for mode in ("heat","cool"):
            for weather in CASES:
                for kwargs in variations:
                    change=next(iter(kwargs),"reference")
                    row=dict(system=system,mode=mode,weather=weather,changed=change,value=kwargs.get(change))
                    rows.append(row|trial(system,mode,weather,**kwargs))
    with (ROOT/"performance.csv").open("w",newline="") as out:
        w=csv.DictWriter(out, fieldnames=rows[0])
        w.writeheader()
        w.writerows(rows)
    print(len(rows),"scenarios, each evaluated at",SOURCES,"A")
    for s,d in central.items():
        for m,r in d.items():
            print(s,m,*(f"{k}={v}" for k,v in r.items() if not k.startswith('margin_')))

    traces=[]
    for s,d in central.items():
        for mode,r in d.items():
            for source in SOURCES:
                for mass in [50000,100000,200000]:
                    t=transient(r,mode,source,mass)
                    fine=transient(r,mode,source,mass,0.5)
                    assert all(abs(t[k]-fine[k])<.02 for k in t if k.endswith("_C"))
                    assert t["first_target_s"] is None or r[f"bus{source}_thermal_W"]>=r["demand_W"]
                    traces.append(dict(system=s,mode=mode,**t))
    with (ROOT/"performance_transient.csv").open("w",newline="") as out:
        w=csv.DictWriter(out,fieldnames=traces[0])
        w.writeheader()
        w.writerows(traces)
    print(len(traces),"one-hour traces. Half-step checkpoint differences under 0.02 K.")
