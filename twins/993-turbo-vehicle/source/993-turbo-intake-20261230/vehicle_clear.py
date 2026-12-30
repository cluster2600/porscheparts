"""Minimum distance from vehicle wiring guides to solid tyre envelopes."""
from pathlib import Path
import csv,json
from hashlib import sha256
import numpy as np
from pxr import Usd,UsdGeom

base=Path('../993-turbo-damper-20261229')
for f in ['index.html','corners.csv']:
    assert sha256((base/f).read_bytes()).hexdigest()+'  '+f in (base/'SHA256SUMS').read_text().splitlines()
model=json.loads((base/'index.html').read_text().split('const model=',1)[1].split(';\n',1)[0])
cases=list(csv.DictReader((base/'corners.csv').open()))
guides=list(csv.DictReader(open('corridors.csv')))
info=json.loads(Path('vehicle.json').read_text())
for n,path in enumerate(info['oil_lines_display_mm']):
    guides.append(dict(guide='OilLine'+str(n+1),display_path_mm=json.dumps(path)))
guides+=list(csv.DictReader(open('body_vents.csv')))
def radius(g):
    if g['guide'].startswith('OilLine'):return 8.
    return float(g.get('display_od_mm',13))/2
stage=Usd.Stage.Open('Vehicle.usdz')
assert UsdGeom.GetStageMetersPerUnit(stage)==.001 and len(guides)==41

def closest(a,b,radius,width):
    # Squared distance to a closed convex cylinder is convex along a segment.
    d=b-a
    lo=np.zeros(a.shape[0])
    hi=lo+1
    for _ in range(26):
        t=(lo+hi)/2
        x,y,z=(a+t[:,None]*d).T
        rho=np.maximum(np.hypot(x,z),1e-12)
        slope=(1-radius/np.maximum(radius,rho))*(x*d[:,0]+z*d[:,2])+(y-np.clip(y,-width,width))*d[:,1]
        lo,hi=np.where(slope<0,t,lo),np.where(slope<0,hi,t)
    x,y,z=(a+t[:,None]*d).T
    return np.hypot(np.maximum(0,np.hypot(x,z)-radius),np.maximum(0,abs(y)-width)),t

dist,_=closest(np.array([[-10,0,5],[0,6,0],[-10,1,0],[7,7,0]]),np.array([[10,0,5],[0,9,0],[10,1,0],[8,8,0]]),4,3)
assert np.allclose(dist,[1,3,0,5],atol=1e-5)
results=[]
assert len(cases)==10044
for axle in model['axles']:
    spec=axle['w']
    end=spec['axle']
    states=axle['states']
    rot=np.array([v['R'] for v in states])
    axis=rot[:,:,1]
    assert np.max(abs(np.linalg.norm(axis,axis=1)-1))<1e-5
    # Restore orthonormal matrices after the viewer's five-decimal rounding.
    u,_,vh=np.linalg.svd(rot)
    R=u@vh
    hub=np.array([v['hub'] for v in states])
    for side,sign in [('L',1),('R',-1)]:
        corner=end+'_'+side
        poses=[r for r in cases if r['corner']==corner]
        assert len(poses)==len(states) and np.allclose(hub*[1,sign,1],
            [[float(r['hub_'+k+'_mm']) for k in 'xyz'] for r in poses],atol=.00001,rtol=0)
        for g in guides:
            name=g['guide']
            path=np.array(json.loads(g['display_path_mm']))
            oil=name.startswith('OilLine')
            key='Fluid/OilCoolerCorridor' if oil else ('Fluid/' if 'display_od_mm' in g else 'Loom/')+name
            obj=UsdGeom.Mesh.Get(stage,'/Turbo/'+key)
            assert obj and np.max(np.linalg.norm(np.diff(path,axis=0),axis=1))/2**26<.0001
            q=(path[None,:,:]*[1,sign,1]-hub[:,None,:])@R
            best=np.full(len(poses),np.inf)
            which=np.zeros(len(poses),int)
            fraction=np.zeros(len(poses))
            for j in range(len(path)-1):
                gap,t=closest(q[:,j],q[:,j+1],spec['diameter_mm']/2,spec['width_mm']/2)
                gap-=radius(g)
                better=gap<best
                which[better]=j
                fraction[better]=t[better]
                best=np.minimum(best,gap)
            i=best.argmin()
            p=poses[i]
            results.append(dict(guide=name,corner=corner,states=len(best),model_gap_mm=round(best[i],3),
                travel_mm=p['travel_mm'],rack_mm=p['rack_mm'],segment=which[i],fraction=round(fraction[i],5),
                overlap_states=int((best<0).sum()),below_5mm_states=int((best<5).sum()),measured_gap_mm=None))
results.sort(key=lambda r:r['model_gap_mm'])
assert len(results)==164 and sum(r['states'] for r in results)==411804
with open('wheel_guides.csv','w') as f:
    writer=csv.DictWriter(f,results[0].keys())
    writer.writeheader()
    writer.writerows(results)
print('36 loom, 2 oil and 3 vent guides x 10044 poses. Minimum model gap in mm',results[0]['model_gap_mm'])
for r in results:
    if r['model_gap_mm']<10 or r is results[0]:
        print(r['guide'],r['corner'],r['segment'],r['fraction'],r['model_gap_mm'],r['overlap_states'],'overlaps')

# Compare the vehicle guides against each other and each active engine path.
from continuous import closest as capsule_gap,trimmed,records
from collections import defaultdict
by_name=defaultdict(list)
for r in records('stations')+records('bundle_stations'):
    by_name[r['name']].append([float(r[k+'_mm']) for k in 'xyz'])
active={p.GetName() for p in stage.Traverse() if p.IsA(UsdGeom.Mesh) and str(p.GetPath()).startswith('/Turbo/Engine/')}
engine=[(r['name'],np.array(by_name[r['name']])+info['engine_translation_estimate_mm'],float(r['display_od_mm'])/2)
        for r in records('routes')+records('bundles') if r['mesh'] in active or (r['mesh']=='Pickups' and r['name']!='Oil level')]
vehicle=[(g['guide'],np.array(json.loads(g['display_path_mm']),float),radius(g)) for g in guides]
assert len(engine)==94 and len(vehicle)==41
checks=[]
for i,(a,p,r) in enumerate(vehicle):
    for b,q,s in vehicle[i+1:]+engine:
        gap,j,k,x,y=capsule_gap(p,q,r+s)
        inside=None
        if gap<0:
            u,v=trimmed(p,2*(r+s)),trimmed(q,2*(r+s))
            if u is not None and v is not None:inside=round(capsule_gap(u,v,r+s)[0],4)
        checks.append(dict(guide=a,other=b,model_gap_mm=round(gap,4),segment=j,other_segment=k,
            trimmed_if_overlapping_mm=inside,measured_gap_mm=None))
assert len(checks)==4674
checks.sort(key=lambda r:r['model_gap_mm'])
with open('vehicle_pairs.csv','w') as f:
    writer=csv.DictWriter(f,checks[0].keys())
    writer.writeheader()
    writer.writerows(checks)
print('Static guide pairs',len(checks),'overlaps',sum(r['model_gap_mm']<0 for r in checks))
for r in checks:
    if (r['trimmed_if_overlapping_mm'] or 0)<0:print('Interior',r['guide'],r['other'],r['trimmed_if_overlapping_mm'])
