"""Read back the five static face joins. This verifies model contacts only."""
import csv
from hashlib import sha256
from pathlib import Path
import sys
import fcl
import numpy as np
from pxr import Usd, UsdGeom as G
from shapely.geometry import Polygon

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'993-turbo-mounts-20261230'))
from clash import Surface, faces, on_face

# Independent trial datums in engine mm. Normals point toward the hose or harness.
SEATS={
    ('Distributor','Routing0/Recirculation'):[
        ((159,35,270),(1,1,0),17.5),((159,-35,270),(1,-1,0),17.5)],
    ('Distributor','Routing0/ControlHoses'):[((124,-46,230),(0,-1,0),6.75)],
    ('Left/Drive','Wiring0/Actuation'):[((-29.5,239,170),(0,1,0),3)],
    ('Right/Drive','Wiring0/EngineLoom'):[((-88.5,-239,170),(0,-1,0),3)]
}
EPS=.001  # mm, numerical allowance on USD coordinates, not a physical tolerance


def inspect(stage):
    assert G.GetStageMetersPerUnit(stage)==1
    cache=G.XformCache(0)
    engine=stage.GetPrimAtPath('/Turbo/Engine')
    inv=cache.GetLocalToWorldTransform(engine).GetInverse()

    def mesh(name):
        prim=stage.GetPrimAtPath('/Turbo/Engine/'+name)
        assert prim and prim.IsActive() and prim.IsA(G.Mesh)
        m=np.asarray(cache.GetLocalToWorldTransform(prim)*inv)
        v=np.asarray(G.Mesh(prim).GetPointsAttr().Get(0))
        return Surface((v@m[:3,:3]+m[3,:3])*1000,faces(prim))

    for (part,line),seats in SEATS.items():
        a,b=mesh('SleeperInduction/'+part),mesh(line)
        result=fcl.CollisionResult()
        limit=100000
        fcl.collide(a.obj,b.obj,fcl.CollisionRequest(num_max_contacts=limit,enable_contact=True),result)
        assert 0<len(result.contacts)<limit,(part,line,len(result.contacts))
        i,j=np.unique([(c.b1,c.b2) for c in result.contacts],axis=0).T
        A,B=a.v[a.f[i]],b.v[b.f[j]]
        matched=np.zeros(len(i),dtype=int)
        for centre,axis,radius in seats:
            n=axis/np.linalg.norm(axis)
            # For each reported triangle pair, every common point is above
            # the lowest service vertex and below the highest intake vertex.
            # The service triangle also lies in its convex radial cylinder.
            va,vb=A-centre,B-centre
            da,db=va@n,vb@n
            lower,upper=db.min(1),da.max(1)
            bound=np.maximum(abs(lower),abs(upper))
            radial=np.linalg.norm(vb-db[:,:,None]*n,axis=2).max(1)
            good=(bound<=EPS)&(radial<=radius+EPS)
            assert good.any(),(part,line,centre)
            matched+=good

            # Locate a witness strictly inside a shared patch of two end
            # faces. Project back onto each actual triangle independently.
            cap=good&(abs(da).max(1)<=EPS)&(abs(db).max(1)<=EPS)
            for tri,norm in ((A[cap],n),(B[cap],-n)):
                normal=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
                assert np.all(normal@norm>.99999*np.linalg.norm(normal,axis=1)),(part,line,'face normals')
            uv=np.stack((np.cross(n,[0,0,1]),[0,0,1])).T
            for k in np.flatnonzero(cap):
                overlap=Polygon(va[k]@uv).intersection(Polygon(vb[k]@uv))
                if overlap.area<.001:continue
                xy=np.array(overlap.centroid.coords[0])
                points=[]
                for tri in (A[k],B[k]):
                    weights=np.linalg.solve(np.vstack((((tri-centre)@uv).T,np.ones(3))),[*xy,1])
                    p=weights@tri
                    assert on_face(p,tri)
                    points.append(p)
                separation=np.linalg.norm(points[0]-points[1])
                assert separation<=EPS
                break
            else:
                raise AssertionError((part,line,'no end-face witness',centre))
            yield dict(part=part,service=line,centre_mm=' '.join(map(str,centre)),normal=' '.join(map(str,axis)),
                       seat_radius_mm=radius,triangle_pairs=int(good.sum()),opposed_cap_pairs=int(cap.sum()),plane_bound_mm=round(bound[good].max(),8),
                       radial_bound_mm=round(radial[good].max(),8),intake_face=int(i[k]),service_face=int(j[k]),
                       witness_mm=' '.join(f'{x:.7f}' for x in points[0]),witness_gap_mm=round(separation,8),
                       verified_physical_gap_mm=None)
        assert np.all(matched==1),(part,line,'outside seat or ambiguous',int((matched!=1).sum()))


if __name__=='__main__':
    if not __debug__:raise RuntimeError('Assertions required')
    source=HERE/'GTSleeper.usdc'
    rows=list(inspect(Usd.Stage.Open(str(source))))
    assert len(rows)==5
    digest=sha256(source.read_bytes()).hexdigest()
    with (HERE/'seats.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=[*rows[0],'source_sha256'])
        w.writeheader()
        w.writerows(dict(r,source_sha256=digest) for r in rows)
    print(len(rows),'seats,',sum(r['triangle_pairs'] for r in rows),'unique contact triangle pairs, max plane bound',
          max(r['plane_bound_mm'] for r in rows),'mm')
