"""Screen straight P02 restraints near the crank station, without moving the cooling drive."""
import csv,hashlib
import numpy as np
from pxr import Usd, UsdGeom as G
from probe import Surface, fcl
from flat_fan import RIG,P02,OFFSET
s=Usd.Stage.Open('GTFlatFan.usdc')
cache=G.XformCache(0)
def mesh(path):
    p=s.GetPrimAtPath(path)
    m=G.Mesh(p)
    T=np.asarray(cache.GetLocalToWorldTransform(p))
    xyz=(np.asarray(m.GetPointsAttr().Get())@T[:3,:3]+T[3,:3])*1000
    return Surface(xyz,np.asarray(m.GetFaceVertexIndicesAttr().Get()).reshape(-1,3))

static=['Barrels0/CylinderFins','Seals0/CylinderBaseRings','CaseL0/ShellL','CaseR0/ShellR',
        'CaseL0/SeatsL','CaseR0/SeatsR','Fastening0/CaseBoltEnds']+['liner'+str(i)+'/Cutaway' for i in range(1,7)]
targets=[(k,mesh('/Turbo/Engine/'+k)) for k in static]
targets.append(('Exterior/body',mesh('/Turbo/Exterior/body')))
rows=[]
for side,sign in [('L',1),('R',-1)]:
    for station in '01':
        name='TieBlade'+side+station
        a=mesh(RIG+'/'+name)
        assert abs((a.lo[1]+a.hi[1])/2-126*sign)<.001
        for dy in range(-24,25,4):
            for dx in range(-59,60):
                delta=np.array([float(dx),float(sign*dy),0.])
                a.obj.setTransform(fcl.Transform(np.eye(3),delta))
                obstruction=''
                for k,b in targets:
                    if np.any(a.lo+delta>b.hi) or np.any(a.hi+delta<b.lo):continue
                    if fcl.collide(a.obj,b.obj,fcl.CollisionRequest(),fcl.CollisionResult()):
                        obstruction=k
                        break
                rows.append([name,dx,dy,obstruction,None])
assert len(rows)==4*13*119
with open('tie_search.csv','w',newline='') as f:
    w=csv.writer(f)
    w.writerow(['tie','fore_aft_shift_mm','outward_shift_mm','first_static_contact','verified_fit'])
    w.writerows(rows)
for name in sorted({r[0] for r in rows}):
    group=[r for r in rows if r[0]==name]
    assert any(x==y==0 and hit for _,x,y,hit,_ in group)
    print(name,len(group),'placements,',sum(not r[3] for r in group),'without a detected crossing,',
          sum(not r[3] and r[2]==0 for r in group),'at original lateral station')

# These are fixture design targets. Actual and uncertainty columns remain blank.
source=P02.parent/'fixture/survey.csv'
assert hashlib.sha256(source.read_bytes()).hexdigest()=='e867bc9a2a1d100f807f07823df01c27639942b5451d9fffb903c93e4f8640c4'
with source.open() as f:survey=list(csv.DictReader(f))
assert len(survey)==51
with open('fixture_targets.csv','w',newline='') as f:
    w=csv.writer(f)
    w.writerow(['group','point','P02_X_mm','P02_Y_mm','P02_Z_mm','assumed_GT_X_mm','assumed_GT_Y_mm','assumed_GT_Z_mm',
                'actual_GT_X_mm','actual_GT_Y_mm','actual_GT_Z_mm','uncertainty_mm','evidence'])
    for r in survey:
        x,y,z=[r['target_'+q+'_mm'] for q in 'XYZ']
        gt=[round(sign*float(value)+base,3) if value else None for sign,value,base in zip([1,-1,1],[y,x,z],OFFSET)]
        if r['group']=='upper':
            shim=mesh(RIG+'/'+r['point'])
            ref=(shim.lo+shim.hi)/2
            ref[2]=shim.lo[2]
            assert np.allclose(ref,gt,atol=.001,rtol=0),(ref,gt)
        w.writerow([r['group'],r['point'],x,y,z,*gt,None,None,None,None,None])
print('51 fixture targets, six pad undersides registered to their exported meshes. No measured coordinates.')
