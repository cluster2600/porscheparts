"""Geometry readback, kinematics and explicit P02 versus GT interference witnesses."""
import json,csv,math
from pathlib import Path
import numpy as np
from pxr import Usd,UsdGeom as G
from probe import Surface, fcl
from flat_fan import source, RIG, RATIO, OFFSET, ROOT

if not __debug__:raise RuntimeError('Use assertions')
s=Usd.Stage.Open('GTFlatFan.usdz')
src,parts=source()
root=s.GetPrimAtPath(RIG)
def fan(n):return root.GetChild(n)
def points(p):return np.asarray(G.Mesh(p).GetPointsAttr().Get(),dtype=float)*1000
def faces(p):return np.asarray(G.Mesh(p).GetFaceVertexIndicesAttr().Get()).reshape(-1,3)
def matrix(p,t=0):return np.asarray(G.XformCache(t).GetLocalToWorldTransform(p))
def world(p):
    a=matrix(p)
    return Surface(points(p)@a[:3,:3]+a[3,:3]*1000,faces(p))
def gap(a,b):return max(0.,fcl.distance(a.obj,b.obj,fcl.DistanceRequest(),fcl.DistanceResult()))
def save(file,rows):
    with open(file,'w',newline='') as fp:
        w=csv.DictWriter(fp,fieldnames=rows[0].keys());w.writeheader();w.writerows(rows)

assert root and root.GetAttribute('study:engineeringRelease').Get() is False
for n,mode in parts.items():
    old=src.GetPrimAtPath('/Study/'+n)
    assert np.array_equal(points(old),points(fan(n))) and np.array_equal(faces(old),faces(fan(n))),n
    assert fan(n).GetAttribute('study:motion').Get()==mode
    assert G.Imageable(fan(n)).ComputeVisibility()=='inherited'
assert abs(fan('Belt').GetAttribute('drive:travelMetres').Get(600)-.46)<1e-8
for name,pivot in [('Driver',-66.),('Driven',52.05)]:
    point=np.array([0,-253,pivot])
    for t in [0,152.5,300,600]:
        a=matrix(fan(name),t)
        assert np.allclose(point@a[:3,:3]+a[3,:3]*1000,OFFSET+[-253,0,pivot],atol=.0001,rtol=0)
# Radial projection gives a conservative bound on every point of a stator triangle.
# Intersect the resulting lower bound with its axial separation from the swept rotor.
v=points(fan('RotorAssembly'))
radius=np.linalg.norm(v[:,:2],axis=1).max()
assert abs(radius-150)<.001
t=points(fan('stator'))[faces(fan('stator'))]
r=t[:,:,:2].mean(1)
minr=np.einsum('ijk,ik->ij',t[:,:,:2],r/np.linalg.norm(r,axis=1)[:,None]).min(1)
sep=np.maximum(0,np.c_[minr-radius,v[:,2].min()-t[:,:,2].max(1),t[:,:,2].min(1)-v[:,2].max()])
bound=float(np.linalg.norm(sep,axis=1).min())
assert 1.7<bound<2.01
lid=world(s.GetPrimAtPath(ROOT+'/Decklid/LeadingSill'))
old=src.GetPrimAtPath('/Study/Spinner')
oldcap=Surface(points(old)@matrix(root)[:3,:3]+OFFSET,faces(old))
rail_before=gap(oldcap,lid)
assert rail_before<.001
rail_after=float(lid.lo[2]-world(fan('Spinner')).hi[2])
assert rail_after>15
# Check the original belt centre registration against the actual installed poses.
ties={n:world(fan(n)) for n in parts if n.startswith('TieBlade')}
moving={str(p.GetPath()): (p,Surface(points(p),faces(p))) for i in range(1,7) for p in
        s.GetPrimAtPath('/Turbo/Engine/piston'+str(i)).GetChildren() if p.IsA(G.Mesh)}
assert len(ties)==4 and len(moving)==12
hits={(k,n):[] for k in ties for n in moving}
samples=[]
for i in range(241):
    time=i*2.5
    angle=3*i
    cache=G.XformCache(time)
    for n,mode in {**parts,'Spinner':'output'}.items():
        if mode in ('fixed','belt'):continue
        q=fan(n)
        a=q.GetAttribute('xformOp:rotate'+('Z' if mode=='output' else 'Y'))
        assert abs(a.Get(time)-angle*(1 if mode=='crank' else RATIO))<.001
    for n,(p,m) in moving.items():
        a=np.asarray(cache.GetLocalToWorldTransform(p))
        m.obj.setTransform(fcl.Transform(a[:3,:3].T,a[3,:3]*1000))
        for k,f in ties.items():
            if fcl.collide(f.obj,m.obj,fcl.CollisionRequest(),fcl.CollisionResult()):hits[k,n].append(angle)
    samples.append(dict(crank_deg=angle,rotor_deg=angle*RATIO,alternator_deg=angle*1.8,
        belt_travel_mm=fan('Belt').GetAttribute('drive:travelMetres').Get(time)*1000,
        interfering_pairs=sum(bool(d and d[-1]==angle) for d in hits.values()),verified_clearance_mm=None))
save('flat_motion.csv',samples)
save('flat_ties.csv',[dict(tie=k,against=n,poses=241,contact_count=len(d),first_deg=min(d,default=None),
    last_deg=max(d,default=None),verified_gap_mm=None) for (k,n),d in hits.items()])
struck=sorted({n.split('/')[-2] for (_,n),d in hits.items() if d})
assert struck
# Sample the delivered schedules, with the fan and generator decoupled.
loads=[]
for rpm in range(800,6721,5):
    n=rpm*RATIO
    loads.append(dict(crank_rpm=rpm,rotor_rpm=round(n,4),tip_m_s=round(n*math.pi*.300/60,4),
        blade_pass_Hz=round(n*7/60,4),belt_m_s=round(rpm*.23/60,4),alternator_rpm=round(rpm*1.8,4),
        delivered_m3_s=None,fan_torque_Nm=None,measured_charge_A=None))
assert len(loads)==1185 and loads[1140]['rotor_rpm']==5750
save('flat_speeds.csv',loads)
with open('contacts.csv') as f:
    review=[x for x in csv.DictReader(f) if x['design']=='GTFlatFan' and x['relation']=='review' and RIG in (x['mesh']+x['against'])]
assert not any(RIG+'/'+q in [x['mesh'],x['against']] for q in ['RotorAssembly','Spinner','LowBell'] for x in review)
save('flat_interfaces.csv',review)
result=dict(source_mechanical_meshes_unchanged=len(parts),poses=len(samples),
           rotor_stator_lower_bound_mm=round(bound,5),old_spinner_sill_contact=rail_before<.001,
           spinner_vertical_sill_lower_bound_mm=round(rail_after,4),contact_pistons=struck,
           crank_poses_with_tie_contact=sum(bool(r['interfering_pairs']) for r in samples),
           tie_pairs=sum(bool(d) for d in hits.values()),fan_external_review_pairs=len(review),
           physical_gaps_mm=None,mounts_verified=False,airflow_verified=False,release=False)
Path('flat_results.json').write_text(json.dumps(result,indent=2)+'\n')
print(result)
