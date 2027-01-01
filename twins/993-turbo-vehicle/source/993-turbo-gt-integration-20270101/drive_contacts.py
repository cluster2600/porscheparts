"""Find face witnesses for six suspension/body flags without moving the model."""
import csv, hashlib
from pathlib import Path
import numpy as np
from pxr import Usd,UsdGeom as G
from probe import fcl,Surface
from clash import crossing,on_face
from drive import R,source_mesh
from build import ROOT

for name,digest in [('993-turbo-20261226/body/reconstruct.py','9fb865aea51115598cb24b6595ff30a6ec8434b84ef09f78484d55cd18637ccd'),
                    ('993-turbo-damper-20261229/sweep.py','c1df8e119b8c7ad17528795ce8d6612c7b190da23ee7cc14f4f33d01bbaa0ace')]:
    assert hashlib.sha256((Path('..')/name).read_bytes()).hexdigest()==digest

s=Usd.Stage.Open('GTSleeper.usdc')
cache=G.XformCache(0)
def model(path):
    p=s.GetPrimAtPath(path)
    m=source_mesh(s,path)
    T=np.asarray(cache.GetLocalToWorldTransform(p))
    return Surface(m.vertices@T[:3,:3]+1000*T[3,:3],m.faces)
body=model('/Turbo/Exterior/body')
results=[]
for side in 'LR':
    for path in [R+'Front'+side+'/BearingWeb'+side,
                 ROOT+'/RearLinks/EndsRear'+side+'1',ROOT+'/RearLinks/EndsRear'+side+'2']:
        a=model(path)
        result=fcl.CollisionResult()
        fcl.collide(a.obj,body.obj,fcl.CollisionRequest(enable_contact=True,num_max_contacts=2000),result)
        assert 0<len(result.contacts)<2000
        pts=[]
        for hit in result.contacts:
            i,j=hit.b1,hit.b2
            p,q=a.v[a.f[i]],body.v[body.f[j]]
            x=crossing(p,q)[0]
            if x.dtype.kind=='U':continue
            assert on_face(x,p) and on_face(x,q)
            pts.append((i,j,*x))
        assert pts
        points=np.array(pts)[:,2:]
        if 'BearingWeb' in path:
            # Classify within 1% of the input sampling pitch after Gaussian smoothing.
            assert np.max(abs(abs(points[:,1])-(705.5-225/2-2*12)))<.01*12
            kind='assumed wheel well depth'
        else:
            # Linear interpolation on the arbitrary lower closure, with smoothing by the arch edge.
            base=190+2*(points[:,0]+2660)/(2660-1887)
            assert np.all(abs(points[:,2]-base)<12)
            kind='lower closure or transition to arch'
        i,j,*x=sorted(pts)[0]
        results.append(dict(mesh=path,group=kind,frame=0,triangle_pairs=len(pts),mesh_face=i,body_face=j,
            sample_xyz_mm=' '.join(f'{v:.6f}' for v in x),
            min_xyz_mm=' '.join(f'{v:.6f}' for v in points.min(0)),
            max_xyz_mm=' '.join(f'{v:.6f}' for v in points.max(0)),verified_clearance_mm=None))
    for t in range(601):
        ends=[]
        for n in ('1','5'):
            p=s.GetPrimAtPath(R+'Rear'+side+'Arm'+n)
            M=np.array(G.Xformable(p).GetLocalTransformation(t))
            ends.append(1000*M[3,:3]+M[2,:3])
        assert np.linalg.norm(ends[0]-ends[1])<1e-6
with open('drive_contacts.csv','w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=results[0]);w.writeheader();w.writerows(results)
print('Six wheel-well and closure flags retained. Arm1/5 lower centres coincide in 601 poses on both sides.')
