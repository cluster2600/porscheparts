"""Conditional installed-flow network, independent charge cooler, six thermal nodes."""
from functools import lru_cache
from hashlib import sha256
import json
import math
from pathlib import Path
import sys

import numpy as np
from scipy.integrate import solve_ivp
from scipy.optimize import brentq

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
IC = ROOT/"twins/993-intercooler/750-hp"
FAN = HERE.parents[1]/"flat-fan-study"
FLOW = HERE.parents[1]/"flat-fan-shroud/flow/results.json"
sys.path[:0] = [str(IC/"hot-weather/source"), str(FAN),
                str(ROOT/"parts/993-eng-flat-fan-rotor-we43-f0-0001/source"),
                str(ROOT/"parts/993-eng-fan-stator-alsi10mg-f1-0001/source")]
import study as core
from stage import f, trade, budget


def read(path):
    return json.loads(path.read_text())


duct = read(FLOW)
stage = read(FAN/"results.json")["300"]["model"]
hot = read(IC/"hot-weather/results/study.json")
air = read(IC/"requirements.json")["assumed"]
settings = hot["layout_input"]["assumptions"]
cp, gas, pressure = (air[k] for k in ("cold_cp_j_kg_k", "gas_constant_j_kg_k", "ambient_pressure_pa"))
m = f.load_model(150)
row = next(r for r in trade["best_by_size"] if r["radius_mm"]==150)
m.MAX_BLADE_AXIAL_PROJECTION_MM = row["chord_limit_mm"]
m.VORTEX_EXPONENT = row["vortex"]
rotor = f.design(m, 7, row["design_rpm"], row["gain"])
rho0, q0 = m.air_density(), stage["points"][1]["flow"]
ports = ["L1","L2","L3","R1","R2","R3"]
temps = (20,35,45)
# name, km/h, rpm, assumed heat to six heads and barrels in W
duty = (("idle",0,900,6000), ("traffic",20,2000,12000), ("cruise",100,3000,20000),
        ("performance",160,5000,55000), ("track",250,6500,750*735.49875*.20))


def audit():
    assert not duct["installed_flow_verified"] and not hot["acceptance"]["thermal_calibrated"]
    assert rotor["sections"]==stage["blades"] and stage["count"]==15
    assert settings["acceptance"]["manufacturing_authorized"] is False
    assert air["scenarios"][2]["id"]=="high" and stage["radius"]==150
    assert rho0==duct["density_kg_m3"] and budget==duct["shaft_budget_w"]
    for layout in ("split","tuned"):
        c=duct["layouts"][layout]
        assert c["numerical_screen_pass"] and c["cases"][-1]["flow"]==q0
        assert c["cases"][-1]["source_sha256"]==read(FLOW.parents[1]/"checks.json")[layout+"-1"]["air"]["checked_sha256"]
    for name,digest in hot["source_hashes"].items():
        assert sha256((IC/name).read_bytes()).hexdigest()==digest
    for layout in ("split","tuned"):
        share,k,_=resistance(layout,0.,0.,0.,False)
        c=duct["layouts"][layout]["cases"][-1]
        assert abs(k*q0**2/c["required_pa"]-1)<1e-4
        assert np.allclose(share*q0,[c["mean_m3_s"][p] for p in ports],rtol=1e-4)
    assert abs(cooler("track",45)["cooler_shaft_power_w"]+budget-15000)<1e-4


@lru_cache(None)
def cooler(mode, ambient):
    # shortcut: cooler fan off at light loads until a low-flow performance map exists.
    if mode not in ("performance","track"):
        return dict(cooler_exhaust_c=ambient, cooler_shaft_power_w=0., cooling_flow_kg_s=0.,
                    core_pressure_loss_pa=None, correlation_admissible=None)
    scenario=air["scenarios"][2]
    if mode=="performance":
        scenario=dict(scenario,charge_mass_flow_kg_s=.32,compressor_pressure_ratio=1.8)
    c=core.required(hot["selected"]["geometry"],.35,"downstream",ambient,air,settings,scenario,59)
    assert c and c["correlation_admissible"] and c["cooler_speed_ratio"]<=hot["assumptions"]["max_cooler_speed_ratio"]
    assert abs(c["energy_residual_w"])<1e-5
    return {k:c[k] for k in ("core_pressure_loss_pa","cooler_shaft_power_w","charge_outlet_c",
                             "cooler_exhaust_c","cooling_flow_kg_s","correlation_admissible",
                             "charge_pressure_loss_pa","heat_rejection_w","fan_total_pressure_pa")}


def fan(q,rpm):
    return m.rotor_performance(rotor,q,rpm,stator_vanes=stage["vanes"],**f.CONFIGS["rotor_and_stator"])


def resistance(layout, fins, bypass, recovery, balance):
    c=duct["layouts"][layout]["cases"][-1]
    qi=np.array([c["mean_m3_s"][k] for k in ports])
    area=np.array([c["area_mm2"][k] for k in ports])*1e-6
    # shortcut: identify six equivalent branches at one CFD point until a pressure sweep exists.
    k=c["required_pa"]/qi**2-recovery*.5*rho0/area**2
    conductance=1/np.sqrt(k)
    if balance:
        conductance[:]=conductance.mean()
    kfin=fins/(q0/6)**2
    total=1/conductance**2+kfin*(1-bypass)**2
    equiv=1/np.sqrt(total)
    share=equiv/equiv.sum()
    assert np.allclose(total*share**2,1/equiv.sum()**2)
    return share,1/equiv.sum()**2,kfin


def solve(layout, mode, ambient, ratio=1., *, fins=250., bypass=.10, recovery=.25,
          recirc=.05, carry=.05, delta_cp=.05, balance=False, ua=180., heat_scale=1., window_k_a2=0.):
    label,speed,engine,heat=mode
    assert 0<=bypass<1 and 0<=recirc and 0<=carry and recirc+carry<1 and fins>=0
    assert ratio>0 and 0<=recovery<=1 and heat_scale>0 and ua>0
    assert window_k_a2>=0
    heat*=heat_scale
    aux=cooler(label,ambient)
    carry=carry if aux["cooling_flow_kg_s"] else 0.
    rpm=ratio*engine
    share,k,kfin=resistance(layout,fins,bypass,recovery,balance)
    ram=.5*pressure/(gas*(ambient+273.15))*(speed/3.6)**2*delta_cp
    # Fan and duct curves both scale with density. Close the return-air enthalpy balance.
    def state(q):
        p=fan(q,rpm)
        gain=recirc/(1-recirc)/cp/q
        hot_mix=carry*(aux["cooler_exhaust_c"]-ambient)/(1-recirc)
        rate=gain*heat*gas/pressure
        tin=(ambient+hot_mix+gain*p["shaft_power_w"]/rho0+273.15*rate)/(1-rate)
        rho=pressure/(gas*(tin+273.15))
        residual=(p["useful_pressure_pa"]-(k+80/q0**2)*q*q)*rho/rho0+ram
        rho_out=pressure/(gas*(ambient+273.15))
        residual-=.5*window_k_a2*((1-recirc-carry)*q*rho)**2/rho_out
        return residual,p,tin,rho
    q=brentq(lambda q:state(q)[0],1.50*rpm/6500,2.85*rpm/6500,xtol=1e-10)
    error,p,tin,rho=state(q)
    assert abs(error)<1e-4
    shaft=p["shaft_power_w"]*rho/rho0
    total=shaft+aux["cooler_shaft_power_w"]
    mass=q*rho
    delivered=share*mass*(1-bypass)
    pout=p["useful_pressure_pa"]*rho/rho0
    tfeed=tin+shaft/(cp*mass)
    texit=tfeed+heat/(cp*mass)
    assert abs(tin-((1-carry-recirc)*ambient+recirc*texit+carry*aux["cooler_exhaust_c"]))<1e-7
    assert abs(mass*cp*(texit-tin)-heat-shaft)<1e-6
    assert abs(delivered.sum()+mass*bypass-mass)<1e-8
    assert carry*mass <= aux["cooling_flow_kg_s"]
    flags=[]
    reduced=[a["flow"]*6500/a["rpm"] for a in stage["points"]]
    if not min(reduced)<=q*6500/rpm<=max(reduced): flags.append("outside_screened_flow_range")
    if p["stalled_station_count"]: flags.append("rotor_stall")
    if p["exit_collapsed_station_count"]: flags.append("collapsed_exit")
    for s,v in zip(p["exit_stations"],stage["vanes"],strict=True):
        angle=math.degrees(math.atan2(s["swirl_m_s"],s["axial_velocity_m_s"]))
        if angle<=0 or m.cascade(angle,v["inlet_metal_deg"],v["outlet_metal_deg"],v["solidity"])["stalled"]:
            flags.append("stator_outside_model")
            break
    if m.angular_speed(rpm)*.15>=128: flags.append("tip_limit")
    if not 0<pout*q<shaft: flags.append("invalid_energy")
    head=air_out=None
    if not flags:
        capacity=delivered*cp
        ntu=ua*(delivered/(rho0*q0/6))**.7/capacity
        head=tfeed+heat/6/(capacity*(-np.expm1(-ntu)))
        air_out=tfeed+heat/6/capacity
        assert np.all(head>air_out) and np.allclose((air_out-tfeed)*capacity,heat/6)
        lmtd=(air_out-tfeed)/np.log((head-tfeed)/(head-air_out))
        assert np.allclose(lmtd*ntu*capacity,heat/6)
    return dict(layout=layout,duty=label,ambient_c=ambient,road_kmh=speed,engine_rpm=engine,
                heat_w=heat,fan_rpm=rpm,shaft_w=shaft,torque_nm=shaft/m.angular_speed(rpm),
                total_shaft_w=total,over_budget=bool(shaft>budget+.01 or total>15000.01),
                q_m3_s=q,fan_kg_s=mass,fan_pa=pout,ram_pa=ram,bay_pa=80*(q/q0)**2*rho/rho0,
                stage_flow_at_6500_rpm=q*6500/rpm,recirculated_kg_s=mass*recirc,
                charge_cooler_entrained_kg_s=mass*carry,
                fin_pa=(kfin*(delivered/rho)**2*rho/rho0).tolist(),pressure_residual_pa=error,
                fan_in_c=tin,feed_c=tfeed,exhaust_c=texit,charge_cooler=aux,
                model_flags=flags,fin_kg_s=delivered.tolist() if not flags else None,
                bypass_kg_s=mass*bypass if not flags else None,fin_air_out_c=air_out.tolist() if not flags else None,
                head_c=head.tolist() if not flags else None)


def soak(track):
    # Residual heat comes from a finite adjacent reservoir. No forced circulation after shutdown.
    ambient=track["ambient_c"]
    def rate(_,temp):
        h,source=temp
        incoming=20*(source-h)
        return [(incoming-6*(h-ambient))/5000,(-incoming-4*(source-ambient))/2500]
    h=max(track["head_c"])
    t=np.arange(0,601,1)
    a=solve_ivp(rate,(0,600),[h,h+120],t_eval=t,rtol=1e-9,atol=1e-10)
    assert a.success
    loss=6*(a.y[0]-ambient)+4*(a.y[1]-ambient)
    drop=np.dot([5000,2500],a.y[:,0]-a.y[:,-1])
    assert abs(np.trapezoid(loss,t)/drop-1)<1e-4
    return dict(ambient_c=ambient,road_kmh=0,engine_rpm=0,forced_flow_m3_s=0,
                initial_head_c=h,peak_head_c=float(a.y[0].max()),peak_s=int(a.y[0].argmax()),
                head_after_600s_c=float(a.y[0,-1]))


def clearance():
    gap=f.TIP_GAP_MM
    assert gap==2 and stage["radius"]==150
    ring=m.MATERIALS["AlSi10Mg_LPBF_T6"]["thermal_expansion_per_k"]
    cases=[]
    for name,props in m.MATERIALS.items():
        for tr,ts in ((20,20),(80,80),(120,60),(150,20),(20,120)):
            dg=(150+gap)*ring*(ts-20)-150*props["thermal_expansion_per_k"]*(tr-20)
            cases.append(dict(rotor=name,rotor_c=tr,ring_c=ts,static_radial_gap_mm=gap+dg))
    return cases


def optimise(layout):
    # Cold dense track air consumes the most power. Check every duty at the resulting fixed ratio.
    def margin(ratio):
        c=solve(layout,duty[-1],20,ratio)
        assert not c["model_flags"]
        return c["shaft_w"]-budget
    ratio=brentq(margin,.9,1.05)
    assert margin(ratio-.001)<0<margin(ratio+.001)
    results=[]
    for balance in (False,True):
        cases=[solve(layout,mode,t,ratio,balance=balance) for mode in duty for t in temps]
        assert all(not c["model_flags"] and not c["over_budget"] for c in cases)
        results.append(dict(ideal_redistribution=balance,max_engine_fan_w=max(c["shaft_w"] for c in cases),
                           max_both_fans_w=max(c["total_shaft_w"] for c in cases),
                           hottest_head_c=max(max(c["head_c"]) for c in cases),hot_track=cases[-1]))
    return dict(ratio=ratio,solutions=results)


def run():
    audit()
    hashes={str(p.relative_to(ROOT)):sha256(p.read_bytes()).hexdigest() for p in
            (FLOW,FAN/"results.json",Path(m.__file__),Path(f.__file__),IC/"hot-weather/results/study.json",
             IC/"requirements.json")}
    data=dict(status="uncalibrated_network_sensitivity",installed_verified=False,manufacturing_authorized=False,
              hashes=hashes,ports=ports,shaft_budget_w=budget,static_sensitivity=clearance(),layouts={})
    for layout in ("split","tuned"):
        cases=[solve(layout,mode,t) for mode in duty for t in temps]
        assert all(not c["model_flags"] for c in cases)
        soak_cases=[soak(c) for c in cases if c["duty"]=="track"]
        # Stress test only. The projected flow outside the footprint does not measure leakage.
        proj=duct["layouts"][layout]["cases"][-1]["projected_final_m3_s"]
        scenarios=[dict(fins=500),dict(fins=1000),dict(recovery=0),dict(delta_cp=-.05),
                   dict(recirc=.15),dict(carry=.15),dict(ua=130),dict(ua=230),
                   dict(heat_scale=.75),dict(heat_scale=1.25),dict(bypass=.2),
                   dict(bypass=1-sum(proj.values())/q0)]
        trials=[dict(change=k,state=solve(layout,duty[-1],45,**k)) for k in scenarios]
        data["layouts"][layout]=dict(steady=cases,soak=soak_cases,hot_track_sensitivity=trials,
                                     gearing=optimise(layout))
    split_ref=max(data["layouts"]["split"]["steady"][-1]["head_c"])
    def difference(b):
        result=solve("tuned",duty[-1],45,bypass=b)
        assert not result["model_flags"]
        return max(result["head_c"])-split_ref
    data["tuned_bypass_at_split_temperature"]=brentq(difference,.10,.20)
    print(json.dumps(data,indent=2,allow_nan=False))


if __name__=="__main__":
    run()
