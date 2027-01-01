"""Trim only the study variant and connect each inner lip to its own projected opening."""
from ducts import np,tm,Usd,G,OUT,BASE,scan,table,build,objects
from pxr import Vt
import shapely as sh

def aperture(stage,shapes):
    g=G.Mesh.Get(stage,'/Turbo/Exterior/body')
    assert np.array_equal(np.asarray(g.ComputeLocalToWorldTransform(0)),np.eye(4))
    xyz=np.asarray(g.GetPointsAttr().Get(),float)*1000
    colour=np.asarray(g.GetDisplayColorAttr().Get(),float)
    normals=np.asarray(g.GetNormalsAttr().Get(),float)
    assert xyz.shape==colour.shape==normals.shape
    faces=np.array(g.GetFaceVertexIndicesAttr().Get()).reshape(-1,3)
    retained=np.ones(len(faces),bool)
    old=np.column_stack([xyz,normals,colour])
    added=[]; newfaces=[]; links={}; report=[]
    tri=xyz[faces]
    lower,upper=tri.min(1),tri.max(1)
    for key,(_,_,r) in shapes.items():
        rim=r[0 if key=='Supply' else -1]
        port=sh.Polygon(rim[:,:2])
        assert port.is_valid
        ids=np.flatnonzero((lower[:,2]>rim[:,2].min()-20)&(lower[:,:2]<rim[:,:2].max(0)).all(1)&(upper[:,:2]>rim[:,:2].min(0)).all(1))
        mask=sh.polygons(tri[ids,:,:2])
        clip=sh.intersection(mask,port)
        cut=sh.area(clip)>1e-9
        assert abs(sh.area(clip).sum()-port.area)<1e-4
        retained[ids[cut]]=False
        saved={}
        line=[]
        for index,part,orig in zip(ids[cut],clip[cut],mask[cut]):
            src=old[faces[index]]
            matrix=np.column_stack([src[:,:2],np.ones(3)])
            def vertex(q):
                keyxy=tuple(np.round(q,7))
                if keyxy not in saved:
                    w=np.linalg.solve(matrix.T,[*q,1])
                    assert w.min()>-1.e-6
                    p=w@src
                    if w.max()>1-1.e-9:
                        j=faces[index,w.argmax()]
                    else:
                        j=len(xyz)+len(added)
                        p[3:6]/=np.linalg.norm(p[3:6])
                        added.append(p)
                    saved[keyxy]=(j,p[:3])
                return saved[keyxy]
            remain=orig.difference(port)
            if remain.is_empty:continue
            for t in sh.get_parts(sh.constrained_delaunay_triangles(remain)):
                raw=np.array(t.exterior.coords[:3])
                face=[vertex(q)[0] for q in raw]
                if t.exterior.is_ccw!=orig.exterior.is_ccw:face.reverse()
                assert len(set(face))==3
                newfaces.append(face)
            # Every intersection between the aperture and a triangle contributes a rim segment.
            for seg in sh.get_parts(orig.intersection(port.exterior)):
                for q in seg.coords:
                    _,v=vertex(q)
                    line.append(v)
        pts=np.unique(np.round(line,7),axis=0)
        along=sh.line_locate_point(port.exterior,sh.points(pts[:,:2]))
        pts=pts[np.argsort(along)]
        z=np.linalg.lstsq(np.column_stack([rim[:,:2],np.ones(len(rim))]),rim[:,2],rcond=None)[0]
        base=pts.copy()
        base[:,2]=np.column_stack([pts[:,:2],np.ones(len(pts))])@z
        heights=pts[:,2]-base[:,2]
        assert heights.min()>0
        n=len(pts)
        assert abs(sh.Polygon(pts[:,:2]).area-port.area)<.001
        i=np.arange(n); j=(i+1)%n
        strip=np.vstack([np.column_stack([i,j,j+n]),np.column_stack([j+n,i+n,i])])
        link=tm.Trimesh(np.vstack([base,pts]),strip,process=False)
        assert link.is_winding_consistent and link.area_faces.min()>0
        links[key+'Seal']=link
        report.append(dict(path=key,projection_cm2=round(port.area/100,3),trimmed_faces=int(cut.sum()),
                           min_span_mm=round(heights.min(),3),max_span_mm=round(heights.max(),3),
                           perimeter_nodes=n,verified_993=None))
    allpoints=np.vstack([old,added])
    final=np.vstack([faces[retained],newfaces])
    used,flat=np.unique(final,return_inverse=True)
    final=flat.reshape(-1,3)
    xyz=allpoints[used,:3]
    # A closed original skin becomes precisely two open loops. Preserve both colour and normals.
    edges=np.sort(np.vstack([final[:,[i,(i+1)%3]] for i in range(3)]),axis=1)
    unique,count=np.unique(edges,axis=0,return_counts=True)
    border=unique[count==1]
    print('boundary',len(border),report,'duplicates',sum(count>2))
    assert count.max()==2 and len(border)==sum(row['perimeter_nodes'] for row in report)
    assert np.all(np.unique(border,return_counts=True)[1]==2)
    from scipy.spatial import cKDTree
    top=np.vstack([np.asarray(link.vertices)[len(link.vertices)//2:] for link in links.values()])
    assert cKDTree(top).query(xyz[np.unique(border)])[0].max()<.001
    for attr,data in [(g.GetPointsAttr(),xyz*.001),(g.GetNormalsAttr(),allpoints[used,3:6]),(g.GetDisplayColorAttr(),allpoints[used,6:])]:
        attr.Set(Vt.Vec3fArray.FromNumpy(np.array(data,dtype='f',order='C')))
    g.GetFaceVertexCountsAttr().Set(Vt.IntArray.FromNumpy(np.full(len(final),3,dtype='i')))
    g.GetFaceVertexIndicesAttr().Set(Vt.IntArray.FromNumpy(np.asarray(final.ravel(),dtype='i')))
    table('ports.csv',report)
    return links

if __name__=='__main__':
    stage=Usd.Stage.Open(str(BASE/'Base.usdc'))
    stage.SetEditTarget(stage.GetSessionLayer())
    aperture(stage,build(objects()['Exterior/body']))

def readback():
    """Sample vertical exterior-to-lip projections on both sides of the variant switch."""
    stage=Usd.Stage.Open(str(OUT/'Vehicle.usdz'))
    hvac=stage.GetDefaultPrim().GetVariantSet('frunkHVAC')
    stage.SetEditTarget(stage.GetSessionLayer())
    results=[]
    shapes=build(objects()['Exterior/body'])
    for name in ('GTS240Winter','Factory'):
        hvac.SetVariantSelection(name)
        body=G.Mesh.Get(stage,'/Turbo/Exterior/body')
        xyz=np.array(body.GetPointsAttr().Get(),float)*1000
        triangles=xyz[np.array(body.GetFaceVertexIndicesAttr().Get()).reshape(-1,3)]
        for key,(_,_,rings) in shapes.items():
            lip=rings[0 if key=='Supply' else -1]
            lo,hi=lip.min(0),lip.max(0)
            xs,ys=np.meshgrid(np.arange(lo[0]+3,hi[0],5),np.arange(lo[1]+3,hi[1],5))
            mask=sh.contains_xy(sh.Polygon(lip[:,:2]).buffer(-1),xs,ys)
            t=triangles[(triangles[:,:,2].max(1)>lo[2])&(triangles[:,:,:2].min(1)<hi[:2]).all(1)&(triangles[:,:,:2].max(1)>lo[:2]).all(1)]
            hits=sum(scan.ray_tri(t,x,y)[0].any() for x,y in zip(xs[mask],ys[mask]))
            assert mask.sum()>900 and hits==(0 if name=='GTS240Winter' else mask.sum()),(key,hits,mask.sum())
            results.append(dict(mode=name,port=key,samples=mask.sum(),skin_hits=hits))
    print(results)
    table('port_check.csv',results)
