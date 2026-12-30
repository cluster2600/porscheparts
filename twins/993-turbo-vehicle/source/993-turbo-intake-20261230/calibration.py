"""Offline, conditional M64/60 speed sweep. Unsupported outputs remain empty."""
import csv
import json
from math import pi
from pathlib import Path
import numpy as np
from scipy.interpolate import BPoly, LinearNDInterpolator
import engine as e

chart=json.loads(Path('k16.json').read_text())
speed_lines=[np.array([(q,p,float(n)) for q,p in points]) for n,points in chart['krpm'].items()]
# Stay within individual adjacent speed strips, including their tapered ends.
def surface(points):
    return LinearNDInterpolator(points[:,:2],points[:,2],rescale=True)
strips=list(zip(speed_lines,speed_lines[1:]))
bound=np.array(chart['left_bound']).T
eff=surface(np.array([(q,row[0],eta/100) for row in chart['eff'] for q,eta in
             zip(row[1:],[65,70,73,75,76,76,75,73,70,65]) if q is not None]))
def speed(q,pr):
    out=np.full(np.shape(q),np.nan)
    for lo,hi in strips:
        # Slice the two piecewise-linear speed lines at q. Only connect their end points.
        def ordinate(line):
            return np.interp(q,line[:,0],line[:,1])
        def edge(idx,axis):
            return np.interp(q,[lo[idx,0],hi[idx,0]],[lo[idx,axis],hi[idx,axis]])
        pl=np.where(q>lo[-1,0],edge(-1,1),ordinate(lo))
        ph=np.where(q<hi[0,0],edge(0,1),ordinate(hi))
        nl=np.where(q>lo[-1,0],edge(-1,2),lo[0,2])
        nh=np.where(q<hi[0,0],edge(0,2),hi[0,2])
        inside=(q>=lo[0,0])&(q<=hi[-1,0])&(pr>=pl)&(pr<=ph)
        out=np.where(inside,nl+(nh-nl)*(pr-pl)/np.maximum(ph-pl,1e-10),out)
    return np.where(q>=np.interp(pr,*bound),out,np.nan)

gauge=dict(lash_mm=.10,indicated_mm=1.01,tolerance_mm=.04,at_deg=360)
def symmetric(phase,kind,peak):
    # Cosine-fourth reference with inferred seat duration.
    start,end=e.events[kind]
    width=(end-start)/2*pi/np.arccos(2/np.sqrt(peak)-1)
    u=np.clip((np.asarray(phase)-(start+end)/2)/width,-1,1)
    return peak*((1+np.cos(pi*u))/2)**2

peaks={'intake':12.,'exhaust':11.}
# Static lost travel at the valve is assumed equal to the dial-test clearance.
start,end=e.events['intake']
mid=(start+end)/2
H=peaks['intake']
W=(end-start)/2*pi/np.arccos(2/np.sqrt(H)-1)
target=gauge['indicated_mm']+gauge['lash_mm']
slope=(target-1)/(gauge['at_deg']-start)
opening=BPoly.from_derivatives([mid-W,start,gauge['at_deg'],mid],
    [[0,0,0],[1,slope,0],[target,slope,0],[H,0,-H*(pi/W)**2]])
def lift(phase,kind,peak):
    base=symmetric(phase,kind,peak)
    if kind=='exhaust':return base
    assert peak==H
    return np.where(np.asarray(phase)<mid,opening(np.clip(phase,mid-W,mid)),base)

params=dict(intake_dial_test=gauge,reference='Swiss 1PF316, 408 PS, .51 timing scenario',rpm=[800,6720,5],
    valve_peak_proxy_mm=peaks,stock_peak_lift_mm=None,verified_peak_turbo_rpm=None,
    actual_oil_L_min=None,absolute_head_temperature_C=None,
    boost_schedule_bar=[[800,0],[1100,.02],[2000,.15],[2500,.36],[3000,.53],[3500,.65],
                        [4000,.70],[4500,.70],[5000,.70],[5750,.70],[6250,.66],[6720,.60]],
    ve_schedule=[[800,.76],[1000,.78],[2000,.88],[3000,.95],[4050,1.],[5000,.99],[6000,.94],[6800,.88]],
    air=dict(ambient_C=20,pressure_Pa=101325,cp=1005,gamma=1.4,gas_constant=287.05,eta_fallback=.68),
    oil=dict(pressure_proxy_L_min=65,scavenge_proxy_L_min=120,proxy_rpm=6000,cp=2100,density_kg_L=.85,
             volume_L=11.5,initial_C=85,coupled_metal_kJ_K=25,passive_kW_K=.08,
             cooler_kW_K=.48,fan_extra_kW_K=.10,ramp_rpm_s=100),
    cases={'low':[.96,-.03,13.0,.07,.95],'central':[1.,0.,12.3,.10,.82],'high':[1.04,.03,11.7,.13,.70]},
    case_order=['VE multiplier','charge rise fraction adjustment','air to fuel mass ratio','oil share of rejected heat','delivered fraction of pump capacity'],
    LHV_MJ_kg=44)
A=params['air'];O=params['oil']
T=A['ambient_C']+273.15
P=A['pressure_Pa']
R=A['gas_constant']
def air(n,retained,ve_scale=1.):
    boost=np.interp(n,*np.array(params['boost_schedule_bar']).T)
    pr=1+boost*1e5/P
    ve=np.interp(n,*np.array(params['ve_schedule']).T)*ve_scale
    volume=e.swept*6e-6*n/120*ve
    ideal=T*(pr**((A['gamma']-1)/A['gamma'])-1)
    rise=ideal/.73*retained
    for _ in range(30):
        mass=volume*pr*P/(R*(T+rise))
        q=mass*.5*R*T/P*1000*np.sqrt(chart['reference_K']/T)
        shaft=speed(q,pr)*1000*np.sqrt(T/chart['reference_K'])
        eta=np.where(np.isfinite(shaft),eff(q,pr),np.nan)
        used=np.where(np.isfinite(eta),eta,A['eta_fallback'])
        comp=ideal/used
        if np.max(abs(comp*retained-rise))<1e-6:break
        rise=.5*(rise+comp*retained)
    # At a contour boundary the fallback may alternate. Keep unmapped efficiencies explicit.
    unstable=abs(comp*retained-rise)>1e-5
    if unstable.any():
        eta=np.where(unstable,np.nan,eta)
        comp=np.where(unstable,ideal/A['eta_fallback'],comp)
    rise=comp*retained
    mass=volume*pr*P/(R*(T+rise))
    q=mass*.5*R*T/P*1000*np.sqrt(chart['reference_K']/T)
    shaft=speed(q,pr)*1000*np.sqrt(T/chart['reference_K'])
    eta=np.where(np.isfinite(shaft),eta,np.nan)
    heat=mass*A['cp']*(comp-rise)/1000
    return dict(boost_proxy_bar=boost,pr=pr,ve=ve,total_air_g_s=mass*1000,corrected_L_s_each=q,
                k16_proxy_rpm=shaft,eta_proxy=eta,compressor_C=comp+A['ambient_C'],charge_C=rise+A['ambient_C'],
                cooler_kW=heat,shaft_kW_each=mass*A['cp']*comp/2000)

# Weak high-speed charge-temperature reference. No airspeed or road-load prediction.
ref_n=300*e.ratios[-1]/(.06*e.circ)
retain=.38
for _ in range(7):
    retain*=25/(air(np.array([ref_n]),retain)['charge_C'][0]-20)
params.update(charge_comparison_rpm=float(ref_n),intercooler_effectiveness_proxy=float(1-retain))
def run(n,case):
    ve,delta,afr,share,delivered=params['cases'][case]
    path=air(n,retain+delta,ve)
    torque=np.array([e.torque(x) if 1100<=x<=6250 else np.nan for x in n])
    kw=n*torque*pi/30000
    fuel=np.where(np.isfinite(kw),path['total_air_g_s']*params['LHV_MJ_kg']/afr,np.nan)
    waste=fuel-kw-path['cooler_kW']
    pump=O['pressure_proxy_L_min']*n/O['proxy_rpm']
    net=delivered*pump
    oil=waste*share
    dT=oil*60000/(net*O['density_kg_L']*O['cp'])
    vels={k+'_max_m_s':n*.006*max(abs(np.gradient(lift(np.arange(0,720,.1),k,h),.1))) for k,h in peaks.items()}
    return dict(rpm=n,cam_rpm=n/2,mean_piston_m_s=n*4*e.r/60000,**vels,brake_Nm=torque,brake_kW=kw,**path,
                pump_capacity_L_min=pump,scavenge_capacity_L_min=O['scavenge_proxy_L_min']*n/O['proxy_rpm'],
                assumed_supply_L_min=net,fuel_kW=fuel,oil_kW=oil,oil_rise_K=dT,other_heat_kW=waste-oil)

def thermal(sweep,step=.05):
    # Single mixed reservoir plus coupled hardware. Transient over supported load points only.
    ok=np.isfinite(sweep['oil_kW'])
    n=sweep['rpm'][ok]
    t=np.linspace(0,51.5,round(51.5/step)+1)
    rpm=n[0]+O['ramp_rpm_s']*t
    assert rpm[-1]==n[-1]
    q=np.interp(rpm,n,sweep['oil_kW'][ok]);rise=np.interp(rpm,n,sweep['oil_rise_K'][ok])
    return oil_history(t,rpm,q,rise)

def oil_history(t,rpm,q,rise):
    assert len(t)==len(rpm)==len(q)==len(rise) and np.all(np.diff(t)>=0) and np.all(rise>0)
    cap=O['volume_L']*O['cp']*O['density_kg_L']/1000+O['coupled_metal_kJ_K']
    x=np.empty_like(t);x[0]=O['initial_C']
    reject=np.empty_like(x)
    for j in range(len(t)):
        ret=x[j]+rise[j]
        ua=O['passive_kW_K']+O['cooler_kW_K']*np.clip((ret-83)/12,0,1)+O['fan_extra_kW_K']*(ret>=110)
        rate=q[j]/rise[j]
        reject[j]=rate*(-np.expm1(-ua/rate))*max(0,ret-A['ambient_C'])
        if j+1<len(t):x[j+1]=x[j]+(q[j]-reject[j])*(t[j+1]-t[j])/cap
    return dict(seconds=t,rpm=rpm,reservoir_C=x,return_C=x+rise,oil_kW=q,rejected_kW=reject,
                opening_reference=x+rise>=83,fan_reference=x+rise>=110)

def rows(table):
    return [[round(float(x),7) if np.isfinite(x) else None for x in row] for row in zip(*table.values(),strict=True)]
def save(path,groups):
    with open(path,'w',newline='') as f:
        w=csv.writer(f);w.writerow(['case',*next(iter(groups.values()))])
        for case,table in groups.items():
            for row in rows(table):w.writerow([case,*row])
def export():
    n=np.arange(800,6721,5)
    sweeps={k:run(n,k) for k in params['cases']}
    ramps={k:thermal(v) for k,v in sweeps.items()}
    save('rpm.csv',sweeps);save('warm_pull.csv',ramps)
    angles=np.arange(721)
    valves=dict(deg=angles)
    for c in e.cylinders:
        for key,h in peaks.items():valves[key+str(c['id'])]=lift((angles-c['fire'])%720,key,h)
    valves['intake1_without_dial_constraint']=symmetric(angles,'intake',H)
    save('lift.csv',{'family':valves})
    Path('assumptions.json').write_text(json.dumps(params,indent=2,allow_nan=False)+'\n')
    for k,v in sweeps.items():
        mask=np.isfinite(v['k16_proxy_rpm'])
        print(k,'support',n[mask][[0,-1]],sum(mask),'peak shaft',np.nanmax(v['k16_proxy_rpm']),
              'end reservoir/return',ramps[k]['reservoir_C'][-1],ramps[k]['return_C'][-1])
    return dict(params=params,fields=list(sweeps['central']),cases={k:rows(v) for k,v in sweeps.items()},
                rampFields=list(ramps['central']),ramps={k:rows(v)[::5] for k,v in ramps.items()},
                lift={k:lift(angles,k,h).round(6).tolist() for k,h in peaks.items()})
if __name__=='__main__':export()
