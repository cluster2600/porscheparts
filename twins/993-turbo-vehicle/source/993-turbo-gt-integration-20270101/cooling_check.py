"""Geometry and conditional pressure balances for the GT Flat Fan, in SI except mesh mm."""
import csv,json,hashlib
from pathlib import Path
import numpy as np
import shapely as sh
import trimesh as tm
from pxr import Usd,UsdGeom as G
from cooling_bridge import FEEDS,GUIDES
from engine import CAL
from flat_fan import RIG,RATIO
from grille_cut import patches,read,project,BARS,LIP,SHELL
from rear_intake import ROOT,TRUMPET,COUNT,join,closed
from probe import fcl,Surface

s=Usd.Stage.Open('GTFlatFan.usdz')
before=Path('../993-turbo-gt-integration-20270101-before-cooling/GTFlatFan.usdz')
old_hash=hashlib.sha256(before.read_bytes()).hexdigest()
assert old_hash=='db8f96cdc5d1cc0c74e770524d19076fa8251eecff031f57169ef335414cfd34'
old=Usd.Stage.Open(str(before))
def mesh(path,stage=s):
    g=G.Mesh.Get(stage,path)
    a=np.asarray(G.XformCache(0).GetLocalToWorldTransform(g.GetPrim()))
    v=np.array(g.GetPointsAttr().Get())@a[:3,:3]+a[3,:3]
    return tm.Trimesh(1000*v,np.array(g.GetFaceVertexIndicesAttr().Get()).reshape(-1,3),process=False)

def shadow(m,mask):
    p=m.triangles[:,:,:2]
    x,y,u,v=mask.bounds
    p=p[((p.max(1)>[x,y])&(p.min(1)<[u,v])).all(1)]
    poly=sh.polygons(p)
    return sh.union_all(poly[sh.area(poly)>0]).intersection(mask)

def section(m,i,x):
    axis=np.eye(3)[i]
    cut=m.section(axis,x*axis)
    assert cut.is_closed
    return sorted([sh.Polygon(np.delete(p,i,axis=1)) for p in cut.discrete],key=lambda p:p.area)

intake=mesh(ROOT+'/CarbonSocket')
feeds=mesh(FEEDS)
shells=[mesh(ROOT+'/CarbonBridge',stage) for stage in (old,s)]
assert not old.GetPrimAtPath(FEEDS)
assert np.array_equal(intake.vertices,mesh(ROOT+'/CarbonSocket',old).vertices)
assert np.array_equal(mesh(TRUMPET).vertices,mesh(TRUMPET,old).vertices)
# Check every delivered ring, then sweep a 65 mm test diameter inside both ducts.
wall=feeds.vertices.reshape(2,2,129,COUNT,3)
center=wall.mean(3,keepdims=True)
r=np.linalg.norm(wall-center,axis=4)
assert np.allclose(r,np.array([35,33])[None,:,None,None],rtol=0,atol=.001)
assert np.allclose(center[:,0],center[:,1,::-1],rtol=0,atol=.001)
targets=[Surface(m.vertices,m.faces) for m in [feeds,intake,shells[1],mesh(ROOT+'/CarbonDrop'),mesh(ROOT+'/QuarterGlass')]]
for tube,axis in zip(wall[:,1],center[:,1]):
    probe=closed(join(axis+(tube-axis)*(32.5/33)))
    test=Surface(probe.vertices,probe.faces)
    assert not any(fcl.collide(test.obj,target.obj,fcl.CollisionRequest(),fcl.CollisionResult()) for target in targets)
mouth=bores=remaining=0.
for side in [-1,1]:
    lip,=section(intake,1,side*536.01)
    inner,outer=section(feeds,1,side*536.01)
    assert lip.contains(outer) and outer.contains(inner)
    assert abs(inner.area-np.pi*33**2)<8 and abs(outer.area-np.pi*35**2)<8
    mouth+=lip.area
    remaining+=lip.area-outer.area
    bores+=inner.area
# Project onto the lip plane, conservatively excluding the full spinner silhouette.
bell=mesh(RIG+'/LowBell')
spinner=mesh(RIG+'/Spinner')
hole,_=section(bell,2,bell.bounds[1,2]-.01)
disc=hole.difference(sh.MultiPoint(spinner.vertices[:,:2]).convex_hull)
out=section(feeds,2,feeds.bounds[0,2]+.01)
assert len(out)==4 and all(disc.contains(p) and abs(p.area-3416)<4 for p in out[:2])
masked=[shadow(m,disc).area for m in shells]
assert masked[0]>0 and masked[1]==0
# Count only openings aligned with an inlet. The conservative original outlines exclude the cut allowance.
slots=patches()
assert slots.difference(project(*read(old,SHELL))).area<.001
slots=slots.difference(project(*read(s,BARS))).difference(project(*read(s,LIP)))
zones={}
for name,path in zip(['Fan','Left','Right'],GUIDES):
    hi,lo=sorted(mesh(path).outline().discrete,key=lambda q:-q[:,2].max())
    grab=sh.Polygon(hi[:,:2])
    port=sh.Polygon(lo[:,:2])
    assert grab.is_valid and port.is_valid
    if name=='Fan':
        target=disc
    else:
        prefix='/Turbo/Engine/Charge0/'+name
        target=sh.MultiPoint(mesh(prefix+'Cheeks').vertices[:,:2]).convex_hull
        for part in ['Cheeks','Plates','Fins']:
            target=target.difference(shadow(mesh(prefix+part),target))
        assert abs(target.area-11924)<.2,target.area
    zones[name]=dict(slot_mm2=slots.intersection(grab).area,receiver_mm2=target.area,
                     aligned_mm2=target.intersection(port).area)
    assert min(zones[name].values())>10000
print('Openings, mm²',mouth,remaining,bores,'fan annulus',disc.area,'masked by shell',masked)
print(zones)

air=json.loads((CAL/'assumptions.json').read_text())['air']
rho=air['pressure_Pa']/air['gas_constant']/(air['ambient_C']+273.15)
# Conditional 1D loss screen. Each area has a unit velocity-head coefficient unless varied.
def resistance(area_mm2):
    return .5*rho/(area_mm2*1e-6)**2
def resistance_pair(z):
    return resistance(zones[z]['slot_mm2'])+resistance(zones[z]['aligned_mm2'])
def stress_point(window_k,offset):
    from scipy.optimize import brentq
    # Equal gas density. Signed discharge allows backflow into a low-pressure quarter mouth.
    def q(p,r):return np.sign(p)*np.sqrt(abs(p)/r)
    def flows(p):return q(p,resistance_pair('Fan')),q(p+offset,window_k*resistance(bores))
    trial=.45
    suction=brentq(lambda p:sum(flows(p))-trial,-1000,1000)
    deck,windows=flows(suction)
    assert abs(deck+windows-trial)<1e-9
    return dict(window_K=window_k,mouth_minus_deck_Pa=offset,suction_Pa=suction,
                deck_L_s=deck*1000,windows_L_s=windows*1000)
fan=[stress_point(k,dp) for k in (1,4) for dp in (-200,0,200)]
deck_only=resistance_pair('Fan')*.45**2
assert deck_only<200 and fan[0]['windows_L_s']<0 and 0<fan[1]['suction_Pa']<fan[4]['suction_Pa']<deck_only
print('Fan 450 L/s trial, grille only Pa',deck_only,fan)
# The two bank streams are separate from fan air. Do not apply the upright fan column.
rows=[]
with open('engine_sim.csv') as f:
    for r in csv.DictReader(f):
        if not r['cooler_kW']:continue
        duty=float(r['cooler_kW'])
        flow=duty*1000/air['cp']/40
        assert abs(flow-float(r['duct_feed_no_leak_kg_s']))<1e-6
        induction=float(r['required_mass_kg_s'])/rho
        row=dict(schedule_Nm=int(r['request_Nm']),rpm=int(r['rpm']),duty_kW=duty,
                 core_air_kg_s=flow,old_socket_m_s=induction*1e6/mouth,new_socket_m_s=induction*1e6/remaining)
        for z in ['Left','Right']:
            q=flow/(2*rho)
            row[z+'_aligned_m_s']=q*1e6/zones[z]['aligned_mm2']
            row[z+'_unit_K_Pa']=q*q*resistance_pair(z)
            row[z+'_15pct_bypass_Pa']=q*q*(resistance(zones[z]['slot_mm2'])/.85**2+resistance(zones[z]['aligned_mm2']))
        rows.append(row)
assert len(rows)==1290
def save(name,records):
    with open(name+'.csv','w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=records[0])
        w.writeheader()
        for r in records:w.writerow({k:round(v,6) for k,v in r.items()})
save('cooling_loads',rows)
peaks=[max((r for r in rows if r['schedule_Nm']==n),key=lambda r:r['duty_kW']) for n in (712,890)]
assert [p['rpm'] for p in peaks]==[6500,5200]
print('Peak cases',peaks)
# Pressure differences are trial coefficients referenced to free-stream q, never recovered q by default.
def dynamic(kmh):return .5*rho*(kmh/3.6)**2
road=[]
for kmh in range(0,301,10):
    q=dynamic(kmh)
    r=dict(kmh=kmh,q_Pa=q)
    for name,cp in [('adverse',-.2),('equal',0),('favourable',.2)]:
        case=stress_point(4,q*cp)
        r[name+'_L_s']=case['windows_L_s']
        r[name+'_suction_Pa']=case['suction_Pa']
    for cp in [.05,.2,.5]:
        # Equal bank heat targets. The smaller stream limits the symmetrical duty.
        bank=min(np.sqrt(q*cp/resistance_pair(z)) for z in ['Left','Right'])
        r[f'core_air_kW_at_dCp_{cp}']=2*bank*rho*air['cp']*40/1000
    road.append(r)
assert dynamic(200)==4*dynamic(100) and road[0]['adverse_L_s']==road[0]['favourable_L_s']
reversal=3.6*np.sqrt(2*deck_only/(rho*.2))
assert 130<reversal<140 and road[13]['adverse_L_s']>0>road[14]['adverse_L_s']
save('cooling_road',road)
print('Road sensitivity',road[10],road[20],'conditional reversal km/h',reversal)

# Installed G64.51 ratios. The 1.94 m rollout is an assumption in the prior AWD model.
with open('drive_gears.csv') as f:
    ratios={int(r['gear']):int(r['driven_teeth'])/int(r['driver_teeth']) for r in csv.DictReader(f)}
def speed(rpm,g):return rpm*1.94*.06/(ratios[g]*(31/9))
with open('../993-turbo-awd-20261227/shaft-speeds.csv') as f:
    replay=list(csv.DictReader(f))
assert len(replay)==445 and set(ratios)==set(range(1,7))
for r in replay:
    assert abs(float(r['wheel_rpm'])*1.94*.06-float(r['kmh']))<1e-5
    if r['gear']=='0':
        assert not r['engine_rpm']
    else:
        assert abs(speed(float(r['engine_rpm']),int(r['gear']))-float(r['kmh']))<1e-5
geared=[]
for r in rows:
    for g in ratios:
        kmh=speed(r['rpm'],g)
        q=dynamic(kmh)
        geared.append(dict(schedule_Nm=r['schedule_Nm'],rpm=r['rpm'],gear=g,fan_rpm=r['rpm']*RATIO,
                           kmh_no_slip=kmh,q_Pa=q,core_duty_kW=r['duty_kW'],
                           left_required_dCp=r['Left_unit_K_Pa']/q,right_required_dCp=r['Right_unit_K_Pa']/q))
save('cooling_gears',geared)
print('Top gear at peak thermal duty',[r for r in geared if r['gear']==6 and r['core_duty_kW'] in [p['duty_kW'] for p in peaks]])
report=dict(archive_sha256=hashlib.sha256(Path('GTFlatFan.usdz').read_bytes()).hexdigest(),
            original_sha256=old_hash,original_slots_open_mm2=0,fan_reference_annulus_mm2=disc.area,
            shell_overlap_before_after_mm2=masked,window_socket_mm2=mouth,remaining_filter_mm2=remaining,
            two_cooling_bores_mm2=bores,bores_over_annulus=True,clear_probe_diameter_mm=65,areas=zones,
            density_kg_m3=rho,assumed_air_rise_K=40,peak_unit_K=peaks,fan_trial_L_s=450,
            deck_only_unit_K_Pa=deck_only,parallel_cases=fan,
            adverse_trial_reversal_kmh=reversal,measured_surface_Cp=None,delivered_flow_kg_s=None,
            head_temperature_C=None,oil_temperature_C=None,verified_cooling_margin_kW=None)
Path('cooling_results.json').write_text(json.dumps(report,indent=2)+'\n')
