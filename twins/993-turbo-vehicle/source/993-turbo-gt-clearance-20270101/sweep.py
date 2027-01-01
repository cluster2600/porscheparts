"""Compare selected moving surface pairs in both displays over 720 crank degrees."""
import csv,sys
from pathlib import Path
from pxr import Usd,UsdGeom as G
import numpy as np
import fcl
sys.path.insert(0,str(Path('../993-turbo-mounts-20261230').resolve()))
from clash import Surface

pairs=[]
for i in range(1,7):
    piston=f'piston{i}/Crown'
    for counterpart in [f'Valve{k}{i}0/ValveHead{k}{i}' for k in 'IE']+['Heads0/Casting',f'liner{i}/Cutaway']:
        pairs.append((piston,counterpart))
    for side in 'LR':
        pairs.append((f'rod{i}/Beam',f'Case{side}0/Shell{side}'))
for side in 'LR':
    for piece in ['Steel','Web']:
        pairs.append(('crank0/'+piece,f'Case{side}0/Shell{side}'))

def check(design):
    stage=Usd.Stage.Open(design+'.usdc')
    shapes={}
    for name in sorted(set(x for pair in pairs for x in pair)):
        m=G.Mesh.Get(stage,'/Turbo/Engine/'+name)
        assert m and set(m.GetFaceVertexCountsAttr().Get())=={3},name
        surface=Surface(np.array(m.GetPointsAttr().Get())*1000,np.array(m.GetFaceVertexIndicesAttr().Get()).reshape(-1,3))
        shapes[name]=(m.GetPrim(),surface)
    distances=[]
    for step in range(241):
        cache=G.XformCache(step*2.5)
        for prim,surf in shapes.values():
            T=np.array(cache.GetLocalToWorldTransform(prim))
            rot=T[:3,:3].T
            assert np.allclose(rot@rot.T,np.eye(3),atol=1e-6)
            surf.obj.setTransform(fcl.Transform(rot,T[3,:3]*1000))
        gaps=[fcl.distance(shapes[a][1].obj,shapes[b][1].obj,fcl.DistanceRequest(),fcl.DistanceResult()) for a,b in pairs]
        distances.append(np.maximum(0,gaps))
    d=np.array(distances)
    assert np.isfinite(d).all() and np.max(abs(d[0]-d[-1]))<.01
    print(design,len(pairs),'pairs x',len(d),'poses,',sum(d.min(0)<.001),'pairs touch')
    return d

a,b=map(check,('Standard','GTSleeper'))
with open('sweep.csv','w',newline='') as out:
    w=csv.writer(out)
    w.writerow(['moving','against','standard_min_mm','gt_min_mm','standard_min_deg','gt_min_deg','standard_contact_samples','gt_contact_samples','physical_mm'])
    for i,p in enumerate(pairs):
        w.writerow([*p,round(a[:,i].min(),4),round(b[:,i].min(),4),3*a[:,i].argmin(),3*b[:,i].argmin(),
                    sum(a[:,i]<.001),sum(b[:,i]<.001),None])
