"""Probe eight unmatched candidate axes on the uncut metric assembly at frame zero."""
from basis import here, rows, table
from clash import faces, on_face, STUDY, SKIP
import numpy as np
import trimesh
from pxr import Usd, UsdGeom as G

s=Usd.Stage.Open(str(here/'EngineInBody.usdc'))
assert G.GetStageMetersPerUnit(s)==1.
cache=G.XformCache(0)
origin=np.array(cache.GetLocalToWorldTransform(s.GetPrimAtPath('/Turbo/Engine')).ExtractTranslation())*1000
axes=[]
for r in rows(here/'step_sites.csv'):
    case=r['interface']=='bracket_to_engine'
    if not (case or r['interface'].endswith('_to_body')):continue
    pos=np.array([float(r['local_'+c+'_mm']) for c in 'xyz'])
    if case:pos[0]=float(r['axial_max_mm'])
    else:pos[2]=float(r['axial_min_mm'])
    axes.append((r,pos,[1,0,0] if case else [0,0,-1]))
assert len(axes)==8
starts=np.array([x[1] for x in axes])
dirs=np.array([x[2] for x in axes])
hits=[[] for _ in axes]
for p in s.Traverse():
    path=str(p.GetPath())
    if not p.IsA(G.Mesh) or path.startswith((*SKIP,STUDY)):continue
    m=np.array(cache.GetLocalToWorldTransform(p))
    v=(np.asarray(G.Mesh(p).GetPointsAttr().Get(0),float)@m[:3,:3]+m[3,:3])*1000-origin
    possible=np.all(((starts>=v.min(0)) & (starts<=v.max(0))) | (dirs!=0),axis=1)
    if not possible.any():continue
    obj=trimesh.Trimesh(v,faces(p),process=False)
    points,idx,tri=obj.ray.intersects_location(starts,dirs,multiple_hits=True)
    for pt,i,t in zip(points,idx,tri):
        d=np.dot(pt-starts[i],dirs[i])
        assert on_face(pt,obj.triangles[t]) and np.linalg.norm(starts[i]+d*dirs[i]-pt)<1e-5
        if 0<=d<=500:hits[i].append((float(d),path,int(t)))
results=[]
for (r,pos,direction),a in zip(axes,hits):
    a.sort()
    rec=dict(interface=r['interface'],feature=r['feature'],exit_X_mm=pos[0],exit_Y_mm=pos[1],
             exit_Z_mm=pos[2],direction='+X' if direction[0] else '-Z',range_mm=500)
    for label,targets in [('first_mesh',a),('case_shell',[x for x in a if '/CaseL0/ShellL' in x[1] or '/CaseR0/ShellR' in x[1]]),
                           ('exterior',[x for x in a if x[1]=='/Turbo/Exterior/body'])]:
        rec[label],rec[label+'_distance_mm'],rec[label+'_triangle']=(targets[0][1],round(targets[0][0],4),targets[0][2]) if targets else ('','','')
    rec['verified_receiver']=False
    results.append(rec)
table('axial_probes.csv',results)
