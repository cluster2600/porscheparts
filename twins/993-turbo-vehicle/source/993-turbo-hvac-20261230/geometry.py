"""Private envelope screen. All coordinates are hypotheses in front-axle mm."""
from pathlib import Path
import sys, json, csv
import numpy as np
from scipy.ndimage import maximum_filter, minimum_filter
from pxr import Usd, UsdGeom as G
import fcl
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'993-turbo-mounts-20261230'))
import scan_mounts as scan
from clash import Surface
car=HERE.parent/'993-turbo-receivers-20261230/EngineInBody.usdc'
susp=HERE.parent/'993-turbo-damper-20261229'
x=np.arange(-420,881,5)
y=np.arange(-765,766,5)
def csvout(name,rows):
    with (HERE/name).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0].keys())
        w.writeheader()
        w.writerows(rows)

def surfaces():
    assert scan.sha(car)=='59f7d8faa05eab86102bde9ae698250db3cc420c0363259404aea8b5ad692fc0'
    s=Usd.Stage.Open(str(car))
    assert G.GetStageMetersPerUnit(s)==1 and G.GetStageUpAxis(s)=='Z'
    cache=G.XformCache(0)
    for p in s.Traverse():
        if not p.IsA(G.Mesh): continue
        g=G.Mesh(p)
        m=np.asarray(cache.GetLocalToWorldTransform(p))
        v=(np.array(g.GetPointsAttr().Get(0),float)@m[:3,:3]+m[3,:3])*1000
        if v[:,0].max() < -600: continue
        assert set(g.GetFaceVertexCountsAttr().Get())=={3}
        yield str(p.GetPath())[7:],v,np.asarray(g.GetFaceVertexIndicesAttr().Get()).reshape(-1,3)

def audit():
    v,f,raw=scan.get_mesh()
    def sample(v,f):
        ids=np.flatnonzero(v[:,0][f].max(1)>=x[0])
        return scan.grid(v[f[ids]].astype(float),ids,x,y)
    floor,high,face=sample(v,f)
    # Validate a subset of the first hits independently by the plane equation.
    i,j=np.where(face>=0)
    i,j=i[::37],j[::37]
    tri=v[f[face[i,j]]].astype(float)
    n=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
    pt=np.stack((x[j],y[i],floor[i,j]),axis=1)
    err=np.abs(((pt-tri[:,0])*n).sum(1))/np.linalg.norm(n,axis=1)
    assert err.max()<1e-5
    _,shell,sf=next(r for r in surfaces() if r[0]=='Exterior/body')
    _,hood,_=sample(shell,sf)
    hood[hood<380]=np.nan
    np.savez_compressed(HERE/'rays.npz',x=x,y=y,donor_lower=floor,donor_upper=high,
                        donor_first_face=face,outer_skin=hood)
    a=dict(scan_sha256=raw,comparison_sha256=scan.PIN,car_sha256=scan.sha(car),
           vertices=len(v),triangles=len(f),step_mm=5,columns=high.size,donor_hits=int(np.isfinite(high).sum()),
           checked_planes=len(i),max_plane_error_mm=float(err.max()),registration_964_to_993=None,
           inner_frunk_993=None,physical_clearance_mm=None,permitted_use='nominal co-plot and sensitivity only')
    (HERE/'audit.json').write_text(json.dumps(a,indent=2))
    print(a)

def footprint(b):
    return np.ix_((y>=b[1])&(y<=b[1]+b[4]),(x>=b[0])&(x<=b[0]+b[3]))

def stack(b):
    d=np.load(HERE/'rays.npz')
    ix=footprint(b)
    h=d['outer_skin'][ix]
    t=d['donor_upper'][ix]
    return dict(columns=t.size,donor_hits=int(np.isfinite(t).sum()),skin_hits=int(np.isfinite(h).sum()),
                lower_proxy_mm=round(float(b[2]-np.nanmax(t)),2),upper_proxy_mm=round(float(np.nanmin(h)-b[2]-b[5]),2))

def sweep():
    # Best possible interval between sampled proxy surfaces, ignoring all equipment.
    d=np.load(HERE/'rays.npz')
    a=d['donor_upper']
    c=d['outer_skin']
    out=[]
    for part,dx,dy,dz in [('E_Duo_H',510,570,246),('E_Duo_H90',570,510,246),
                           ('E_Duo_V',246,597,480),('E_Duo_V90',597,246,480),
                           ('Boreal',275,278,168),('GTS_air_budget',210,420,170),
                           ('GTS_tray_budget',220,460,220)]:
        # Odd footprints with a conservative outward round to ten mm.
        rx,ry=int(np.ceil(dx/10)),int(np.ceil(dy/10))
        size=(2*ry+1,2*rx+1)
        top=minimum_filter(np.nan_to_num(c,nan=-1e4),size)
        bot=maximum_filter(np.nan_to_num(a,nan=1e4),size)
        # Ignoring missing rays gives an optimistic ceiling on available height.
        known_top=minimum_filter(np.nan_to_num(c,nan=1e4),size)
        known_bot=maximum_filter(np.nan_to_num(a,nan=-1e4),size)
        xx,yy=np.meshgrid(x,y)
        xmin,xmax=(-370,0) if part in ('Boreal','GTS_air_budget') else (0 if part.startswith('E_Duo') else 300,830)
        mask=(xx-rx*5>=xmin)&(xx+rx*5<=xmax)&(abs(yy)+ry*5<=410)
        for budget in [0,60]:
            # Separate half-space case forward of tank's modeled front extremity.
            for domain in ['bay','ahead_of_tank'] if part.startswith('E_Duo') else ['bay']:
                m=mask.copy()
                if domain=='ahead_of_tank':m&=xx-rx*5>=290
                partial=m&(known_top<9999)&(known_bot>0)
                optimistic=known_top-known_bot-dz-budget
                usable=m&(top>0)&(bot<9999)
                room=top-bot-dz-budget
                result=dict(part=part,domain=domain,total_reserve_mm=budget,locations=int(m.sum()),
                    with_data=int(partial.sum()),optimistic_max_mm=round(float(optimistic[partial].max()),2) if partial.any() else None,
                    complete=int(usable.sum()),enough_height=int((usable&(room>=0)).sum()),
                    best_slack_mm=None,best_x_mm=None,best_y_mm=None)
                if usable.any():
                    k=np.unravel_index(np.argmax(np.where(usable,room,-np.inf)),room.shape)
                    result.update(best_slack_mm=round(float(room[k]),2),best_x_mm=xx[k],best_y_mm=yy[k])
                out.append(result)
    csvout('height_search.csv',out)
    for r in out:
        if not r['total_reserve_mm']:print(*r.values())

def box(b):
    return fcl.CollisionObject(fcl.Box(*map(float,b[3:])),fcl.Transform(np.eye(3),b[:3]+b[3:]*.5))
def separation(obj,other):
    if fcl.collide(obj,other,fcl.CollisionRequest(),fcl.CollisionResult()):return 0.
    dist=fcl.distance(obj,other,fcl.DistanceRequest(),fcl.DistanceResult())
    assert np.isfinite(dist) and dist>=0
    return float(dist)
def objects():
    result={}
    for name,v,f in surfaces():
        # Trim distant triangles only on the 993 outer body and discard unused vertices.
        if name=='Exterior/body':
            f=f[v[:,0][f].max(1)>-600]
            i,idx=np.unique(f,return_inverse=True)
            v,f=v[i],idx.reshape(-1,3)
        result[name]=Surface(v,f)
    return result
def assess(b,obs):
    obj=box(b)
    result={}
    for n,o in obs.items():
        if np.linalg.norm(np.maximum(0,np.maximum(b[:3]-o.hi,o.lo-b[:3]-b[3:])))>180:continue
        result[n]=separation(obj,o.obj)
    return result
if __name__=='__main__':
    audit()
    sweep()
