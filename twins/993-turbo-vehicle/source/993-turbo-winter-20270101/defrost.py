"""Reduced-order windscreen and cabin study. See defrost.md for admissibility and inputs."""
from pathlib import Path
from math import exp
import csv
import hashlib
import json
import sys

HERE = Path(__file__).resolve().parent
BASE = HERE.parent / "993-turbo-hvac-20261230"
# Both versions have the same thermal model. Only handbook lookup differs.
assert hashlib.sha256((BASE / "performance.py").read_bytes()).hexdigest() in {
    "2e2d7e829e1867e0350080d9cd3f22be83688a3744dd1a5ebc9ff07d5a74ce07",  # Original
    "76982657966e383751b0c8baacb18fee71c78f8b2b8550919da95f26161e782b",  # Configurable handbook path
}
sys.path.insert(0, str(BASE))
from performance import AIR, CASES

# Available 14 V current, other car loads. No battery subsidy.
SUPPLY = {"idle": (100, 35), "loaded_idle": (100, 60), "driving": (175, 35)}
AREA, GLASS, FUSION, VAP, CP, AIR_MASS = .9, .0048, 333535., 2.5e6, 1005., 2.4*1.2
DURATION = 3600

def sat(t):
    """Humidity ratio, kg water per kg dry air, 101325 Pa. Buck over ice below 0°C."""
    e = (611.15*exp((23.036-t/333.7)*t/(279.82+t)) if t<0 else
         611.21*exp((18.678-t/234.5)*t/(257.14+t)))
    return .621945*e/(101325-e)

def dew(w):
    lo,hi=-55.,60.
    for _ in range(25):
        mid=(lo+hi)/2
        if sat(mid)<w:lo=mid
        else:hi=mid
    return (lo+hi)/2

def solve(weather, run, case, dt=1, flow=300., share=.45, fresh_rate=None, cop=2.4,
          ice=.44, vent_cap=45., interruption=0, water=140., outside_h=14., record=False, pump_limit=80., supplement=None, glass_W=0.):
    outside,_,shell,fresh,_,_=CASES[weather]['heat']
    if fresh_rate is not None:fresh=fresh_rate
    amps,base=SUPPLY[run]
    motor=min(80,amps-base-20,pump_limit)
    assert 0<fresh<=flow and 0<share<=1 and motor>=0 and flow*AIR<500
    assert 0<=glass_W<10000
    power=14*motor*cop
    total=flow*AIR
    vent=fresh*AIR
    # Finite flow puts an upper bound on energy transferred by the jet.
    jet=share*total
    internal_h=28*(flow*share/135.)**.8
    ua=jet*(1-exp(-internal_h*AREA/jet))
    through=AREA/GLASS
    half=AREA*GLASS*2500*750/2
    shell_other=shell-6*AREA
    glass_out=glass_in=cabin=outside
    total_ice=ice*AREA
    frozen=total_ice
    # Energy relative to solid ice at zero. Liquid drains once fully thawed.
    storage=(half+2100*total_ice)*outside
    latent=total_ice*FUSION
    w_out=.9*sat(outside)
    w=w_out
    film=.005*AREA
    released=water_balance=0.
    last_risk=0
    melt_time=None
    peak_film=film
    heat_sum=0.
    trace=[]
    ident=dict(outdoor_C=outside,operation=run,case=case)
    result=dict(**ident,source_A=amps,other_A=base,pump_ceiling_A=motor,
                supply_m3h=flow,glass_share=share,fresh_m3h=fresh,initial_ice_g_m2=ice*1000,
                vent_cap_C=vent_cap,heating_COP=cop,cycle_pause_s=interruption,moisture_g_h=water,
                outside_h_W_m2K=outside_h,available_heat_W=round(power,2))
    for step in range(1,int(DURATION/dt)+1):
        t=step*dt
        pause=((t-dt)%1200)>=1200-interruption
        mixed=cabin+fresh/flow*(outside-cabin)
        supply_w=w+fresh/flow*(w_out-w)
        heat=0. if pause else min(power,max(0.,(vent_cap-mixed)*total))
        if supplement is not None:
            heat+=supplement(t-dt,supply_after_pump=mixed+heat/total)
            assert 0<=heat<=max(0.,(vent_cap-mixed)*total)+1.e-8
        supply=mixed+heat/total
        heat_sum+=heat*dt
        to_glass=ua*(supply-glass_in)
        conduction=through*(glass_in-glass_out)
        outward=outside_h*AREA*(glass_out-outside)
        # Lewis number one approximation. Negative flux evaporates existing film only.
        condense=max(-film/dt,ua/CP*(supply_w-sat(glass_in)))
        film=max(0.,film+dt*condense)
        humid=water/3.6e6+vent/CP*(w_out-w)
        w+=dt*(humid-condense)/AIR_MASS
        surplus=max(0.,w-sat(cabin))*AIR_MASS
        w-=surplus/AIR_MASS
        assert w>=0
        # Excess moisture is deposited elsewhere. Release corresponding latent heat.
        water_balance+=dt*humid-surplus
        leak=shell_other*(outside-cabin)
        air_energy=heat+150+vent*(outside-cabin)+leak
        cabin+=dt*(air_energy-to_glass+VAP*surplus/dt)/100000
        # A mid-laminate heat source divides equally between the two face nodes.
        glass_in+=dt*(to_glass-conduction+VAP*condense+glass_W/2)/half
        storage+=dt*(conduction-outward+glass_W/2)
        if melt_time is None and storage>=latent:melt_time=t
        if melt_time is not None:
            glass_out=(storage-latent)/half
            frozen=0.
        elif storage<0:
            glass_out=storage/(half+total_ice*2100)
            frozen=total_ice
        else:
            glass_out=0.
            frozen=(latent-storage)/FUSION
        released+=dt*(air_energy-outward+VAP*humid+glass_W)
        # A cold inner surface can refog even if the initial film has disappeared.
        if film>1e-8 or sat(glass_in)<w:last_risk=t
        peak_film=max(peak_film,film)
        if t%60==0:
            snap=dict(cabin_C=cabin,vent_C=supply,inner_C=glass_in,outer_C=glass_out,
                      dew_C=dew(w),inner_margin_K=glass_in-dew(w),ice_g_m2=frozen*1000/AREA,film_g_m2=film*1000/AREA)
            if record:trace.append(dict(**ident,time_s=t,coil_pause=pause,**{k:round(v,3) for k,v in snap.items()}))
            if t in (600,1200,1800,2400,3600):
                result.update({f'{k}_{int(t/60)}min':round(v,3) for k,v in snap.items()})
    stored=(cabin-outside)*100000+(glass_in-outside)*half+storage-(half+total_ice*2100)*outside
    stored+=(w-w_out)*AIR_MASS*VAP
    assert abs(stored-released)<1e-4
    assert abs((w-w_out)*AIR_MASS+film-.005*AREA-water_balance)<1e-10
    if supplement is not None or glass_W:
        result.update(heat_residual_J=stored-released,water_residual_kg=(w-w_out)*AIR_MASS+film-.005*AREA-water_balance)
    dry=last_risk+dt if last_risk+dt<=DURATION-60 else None
    result.update(mean_heat_W=round(heat_sum/DURATION,2),melt_s=melt_time,
                  dry_s=dry,both_s=max(melt_time,dry) if melt_time and dry else None,
                  max_film_g_m2=round(1000*peak_film/AREA,3))
    return result,trace

def save(name,rows):
    with (HERE/name).open('w',newline='') as out:
        writer=csv.DictWriter(out,fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)

if __name__=='__main__':
    cases={'reference':{},'coil_pause_10pct':dict(interruption=120),
           'frost_loss_and_pause':dict(cop=1.8,interruption=180),
           'screen_frost_loss':dict(cop=1.8,interruption=180,share=.65),
           'low_COP':dict(cop=1.5),'low_flow':dict(flow=200),'high_flow':dict(flow=400),
           'low_share':dict(share=.25),'high_share':dict(share=.65),
           'more_fresh':dict(fresh_rate=150),'wet':dict(water=280),
           'wind':dict(outside_h=30),'thin_ice':dict(ice=.1)}
    rows=[]
    traces=[]
    summary={}
    max_diff=dict(temperature_K=0.,time_s=0.,ice_g_m2=0.)
    assert abs(.44*AREA*FUSION-132079.86)<1.e-4
    assert abs(dew(sat(-5))+5)<.001 and abs(dew(sat(10))-10)<.001
    for weather in ['design','severe']:
        label=str(CASES[weather]['heat'][0])
        summary[label]={}
        for run in SUPPLY:
            summary[label][run]={}
            tests=cases.copy()
            if weather=='design':tests['vent25']=dict(vent_cap=25)
            for tag,kw in tests.items():
                row,trace=solve(weather,run,tag,record=True,**kw)
                fine,_=solve(weather,run,tag,dt=.5,**kw)
                for k in ['melt_s','dry_s','both_s']:
                    assert (row[k] is None)==(fine[k] is None)
                    if row[k] is not None:max_diff['time_s']=max(max_diff['time_s'],abs(row[k]-fine[k]))
                for k in row:
                    if '_C_' in k:max_diff['temperature_K']=max(max_diff['temperature_K'],abs(row[k]-fine[k]))
                    if k.startswith('ice_g_m2_'):max_diff['ice_g_m2']=max(max_diff['ice_g_m2'],abs(row[k]-fine[k]))
                rows.append(row)
                traces.extend(trace)
                summary[label][run][tag]={k:row[k] for k in ['pump_ceiling_A','available_heat_W','mean_heat_W','melt_s','dry_s','both_s','ice_g_m2_20min','ice_g_m2_60min','film_g_m2_60min','inner_margin_K_60min','cabin_C_60min']}
    print(len(rows), 'scenarios',len(traces),'samples',max_diff)
    assert max_diff['temperature_K']<.01 and max_diff['time_s']<=1.5 and max_diff['ice_g_m2']<.2
    assert summary['-5']['idle']['reference']['available_heat_W']==1512
    assert summary['-5']['driving']['reference']['both_s']<summary['-5']['idle']['reference']['both_s']<summary['-5']['loaded_idle']['reference']['both_s']
    assert summary['-12']['idle']['reference']['both_s'] is None
    (HERE/'defrost.json').write_text(json.dumps(summary,indent=2,allow_nan=False)+'\n')
    save('defrost_cases.csv',rows)
    save('defrost_trace.csv',traces)
