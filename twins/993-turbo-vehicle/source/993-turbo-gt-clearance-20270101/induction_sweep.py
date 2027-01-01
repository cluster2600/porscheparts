"""Check the saved induction and separate blade articulation over 0–90 degrees."""
import csv, json, itertools
import numpy as np
import fcl
from pxr import Usd,UsdGeom as G
from probe import read,pairs,Surface

s=Usd.Stage.Open('GTSleeper.usdc')
m=read(s)
prefix='SleeperInduction/'
intake={k[len(prefix):]:v for k,v in m.items() if k.startswith(prefix)}
assert len(intake)==36
intended=set()
def mate(a,b):intended.add(tuple(sorted((a,b))))
for i in range(6):
    bank=('Left/' if i<3 else 'Right/')
    throat=bank+f'ITB{i+1}/'
    mate('Distributor',bank+'Feed')
    mate(bank+'Bands',bank+'Feed')
    mate(bank+'Feed',bank+'Plenum')
    mate(bank+'Link',bank+'Drive')
    mate(throat+'Butterfly',bank+'Link')
    mate(throat+'Barrel',throat+'Flanges')
    mate(throat+'Barrel',throat+'Runner')
    mate(throat+'Barrel',bank+'Plenum')
    mate(throat+'Flanges',bank+'Plenum')
found={(k,n) for k,n,d in pairs(intake,set(intake),.0005)}
assert found==intended,(found-intended,intended-found)
# Inspect rigid motions separately from the ECU, axle motion and real airflow.
def gap(a,b):
    return max(0.,fcl.distance(a.obj,b.obj,fcl.DistanceRequest(),fcl.DistanceResult()))
blades=[]
for k,v in sorted(intake.items()):
    if not k.endswith('/Butterfly'):continue
    axis=(v.hi+v.lo)/2
    assert abs(axis[2]-170)<.001 and abs(abs(axis[1])-216)<.001
    rot=Surface(v.v-axis,v.f)
    body=k[:-9]
    for angle in range(91):
        a=np.radians(angle-28)
        sn,cs=np.sin(a),np.cos(a)
        rot.obj.setTransform(fcl.Transform(np.array([[1.,0,0],[0,cs,-sn],[0,sn,cs]]),axis))
        ds=[gap(rot,intake[body+n]) for n in ['Barrel','Runner','Flanges']]
        assert min(ds)>0,(k,angle,ds)
        blades.append([k,angle,*[round(d,5) for d in ds],None])
assert len(blades)==546
with open('blades.csv','w',newline='') as out:
    w=csv.writer(out);w.writerow(['blade','angle_deg','barrel_mm','runner_mm','collars_mm','physical_mm']);w.writerows(blades)
# Sweep every animated engine mesh against the intake. Use each mesh's
# transformed bounding box to reject separated pairs before triangle testing.
cache=G.XformCache(0)
root=s.GetPrimAtPath('/Turbo/Engine')
origin=np.array(cache.GetLocalToWorldTransform(root))[3,:3]
animated={}
for p in Usd.PrimRange(root):
    if not p.IsA(G.Mesh):continue
    q=p
    while q!=root and not G.Xformable(q).TransformMightBeTimeVarying():q=q.GetParent()
    if q==root:continue
    g=G.Mesh(p)
    assert g.GetPointsAttr().GetNumTimeSamples()==0
    surf=Surface(np.asarray(g.GetPointsAttr().Get(),float)*1000,np.asarray(g.GetFaceVertexIndicesAttr().Get()).reshape(-1,3))
    animated[str(p.GetPath())]=(p,surf,np.array(list(itertools.product(*zip(surf.lo,surf.hi)))))
assert len(animated)>30
lo=np.array([v.lo for v in intake.values()])
hi=np.array([v.hi for v in intake.values()])
names=list(intake)
hits={}
checks=0
for step in range(241):
    cache.SetTime(step*2.5)
    for name,(p,surf,box) in animated.items():
        t=np.array(cache.GetLocalToWorldTransform(p))
        loc=(t[3,:3]-origin)*1000
        mat=t[:3,:3]
        corners=box@mat+loc
        cand=np.where(((corners.min(0)-hi<.001)&(lo-corners.max(0)<.001)).all(1))[0]
        if not len(cand):continue
        assert np.allclose(mat@mat.T,np.eye(3),atol=1e-6)
        surf.obj.setTransform(fcl.Transform(mat.T,loc))
        for j in cand:
            checks+=1
            if gap(surf,intake[names[j]])<.0005:
                key=name+' × '+names[j]
                hits[key]=hits.get(key,0)+1
result=dict(blade_poses=len(blades),minimum_blade_barrel_mm=min(r[2] for r in blades),intake_pairs=630,
            intended_touching_pairs=len(found),animated_engine_meshes=len(animated),poses=241,
            envelope_tests=len(animated)*len(intake)*241,triangle_tests=checks,contacts=hits,physical_gap_mm=None)
print(result)
with open('induction-sweep.json','w') as out:json.dump(result,out,indent=2)
