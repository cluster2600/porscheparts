"""GTFlatFan only. Cut the deck in world XY using the original 49 grille patches."""
from functools import cache
import manifold3d as mf
import numpy as np
from pxr import Usd, UsdGeom as G, Vt
import shapely as sh
import trimesh as tm
from build import Builder,source

SHELL='/Turbo/Exterior/body'
BACK='/Turbo/GT/Components/Spoiler/CentreBacking'
SEALS='/Turbo/Trim/RearSealSlots'
LIP='/Turbo/Trim/RearPaintLip'
BARS='/Turbo/Trim/RearMetalGrille'
ALLOWANCE=.01  # mm past the nominal contour, avoiding float32 residual films

def read(stage,path):
    p=stage.GetPrimAtPath(path)
    assert p.IsActive() and G.GetStageMetersPerUnit(stage)==1
    assert np.array_equal(G.XformCache(0).GetLocalToWorldTransform(p),np.eye(4))
    g=G.Mesh(p)
    assert np.all(np.asarray(g.GetFaceVertexCountsAttr().Get())==3)
    return (np.asarray(g.GetPointsAttr().Get()).astype(float)*1000,
            np.asarray(g.GetFaceVertexIndicesAttr().Get()).reshape(-1,3))

def zone(v,f):
    # Only the rear deck, above the engine bay. Include whole crossing faces.
    a=v[f]
    return np.flatnonzero((a[:,:,2].max(1)>715)&(a[:,:,0].min(1)<-2730)&
                          (a[:,:,0].max(1)>-3110)&(a[:,:,1].min(1)<451)&(a[:,:,1].max(1)>-451))

def project(v,f):
    return sh.union_all(sh.polygons(v[f[zone(v,f)],:2]))

@cache
def patches():
    s=source()
    slots=project(*read(s,SEALS))
    assert len(slots.geoms)==49
    return slots

def derive_body(result,subsets):
    """Split crossed triangles in XY, then lift them back to each donor plane."""
    v=result['points'].astype(float)*1000
    f=result['faceVertexIndices'].reshape(-1,3)
    slots=patches().buffer(ALLOWANCE,join_style='mitre')
    pick=zone(v,f)
    poly=sh.polygons(v[f[pick],:2])
    cross=sh.intersects(poly,slots)
    cut=pick[cross]
    rem=sh.difference(poly[cross],slots)
    pieces,idx=sh.get_parts(sh.constrained_delaunay_triangles(rem),return_index=True)
    xy=sh.get_coordinates(pieces).reshape(-1,4,2)[:,:3]
    owners=cut[idx]
    old=f[owners]
    a=v[old,:2]
    # Keep the handedness of each donor in its own projected triangle.
    def orient(p):
        d=p[:,1:]-p[:,:1]
        return d[:,0,0]*d[:,1,1]-d[:,0,1]*d[:,1,0]
    flip=orient(xy)*orient(a)<0
    xy[flip]=xy[flip,::-1]
    w=(xy-a[:,:1])@np.linalg.inv(a[:,1:]-a[:,:1])
    w=np.concatenate([1-w.sum(2,keepdims=True),w],axis=2)
    assert w.min()>-1e-6
    w[abs(w)<1e-10]=0
    def interpolate(attr):
        return (w@result[attr][old]).reshape(-1,3).astype('f4')
    pts=interpolate('points')
    # A shared edge must yield one USD point, including its exact end points.
    original=np.unique(f[cut])
    q=np.vstack([result['points'][original],pts])
    _,first,classes=np.unique(q,axis=0,return_index=True,return_inverse=True)
    new=first>=len(original)
    ids=np.zeros(len(first),dtype='i4')
    ids[~new]=original[first[~new]]
    ids[new]=len(v)+np.arange(new.sum())
    extra=ids[classes.ravel()[len(original):]].reshape(-1,3)
    valid=(np.diff(np.sort(extra,axis=1),axis=1)>0).all(1)
    keep=np.setdiff1d(np.arange(len(f)),cut)
    parent=np.r_[keep,owners[valid]]
    used,mapped=np.unique(np.vstack([f[keep],extra[valid]]),return_inverse=True)
    arrays={}
    for attr in ('points','normals','primvars:displayColor'):
        add=interpolate(attr)[first[new]-len(original)]
        if attr=='normals':add/=np.linalg.norm(add,axis=1,keepdims=True)
        arrays[attr]=np.vstack([result[attr],add])[used]
    arrays.update(faceVertexCounts=np.full(len(parent),3,'i4'),faceVertexIndices=mapped.ravel().astype('i4'))
    p=arrays['points']
    arrays['extent']=np.stack([p.min(0),p.max(0)])
    return arrays,{k:np.flatnonzero(np.isin(parent,idx)).astype('i4') for k,idx in subsets.items()}

def derive_back(v,f):
    # The backing has two skins and an edge, unlike the single exterior surface.
    solid=mf.Manifold(mf.Mesh64(v,f.astype(np.uint64)))
    slots=patches().buffer(ALLOWANCE,join_style='mitre')
    section=mf.CrossSection([np.array(q.exterior.coords[:-1]) for q in slots.geoms],mf.FillRule.EvenOdd)
    cut=solid-section.extrude(250).translate((0,0,715))
    assert cut.status()==mf.Error.NoError and cut.genus()==43
    mesh=cut.to_mesh64()
    pts=(mesh.vert_properties/1000).astype('f4')
    tri=mesh.tri_verts.astype('i4')
    m=tm.Trimesh(pts,tri,process=False)
    assert m.is_volume and m.area_faces.min()>0
    return dict(points=pts,normals=m.vertex_normals.astype('f4'),faceVertexIndices=tri.ravel(),
                faceVertexCounts=np.full(len(tri),3,'i4'),extent=np.stack([pts.min(0),pts.max(0)]))

def install(b):
    s=b.stage
    read(s,SHELL)
    assert project(*read(s,SEALS)).equals(patches())
    p=s.GetPrimAtPath(SHELL)
    data={key:np.asarray(p.GetAttribute(key).Get()) for key in
          ('points','faceVertexIndices','normals','primvars:displayColor')}
    subsets={q.GetName():np.asarray(q.GetAttribute('indices').Get()) for q in p.GetChildren()}
    body,groups=derive_body(data,subsets)
    for key,idx in groups.items():
        assert p.GetChild(key).GetAttribute('indices').Set(Vt.IntArray.FromNumpy(idx))
    for path,arrays in ((SHELL,body),(BACK,derive_back(*read(s,BACK)))):
        for name,a in arrays.items():
            typ=Vt.IntArray if a.dtype.kind=='i' else Vt.Vec3fArray
            assert s.GetPrimAtPath(path).GetAttribute(name).Set(typ.FromNumpy(a))
    b.hide(SEALS)
    if 'Spoiler' in b.records:
        b.records['Spoiler'].update(
            description='Fixed profile with twin stays and 49 through openings under the grille',
            behavior='Vertical projections subtract the bars, painted lips and both remaining skins.',
            unknown='Open area under flow, fastening, rain protection, pressure loads and seal compression')

def zones(shape):
    return {name:sh.intersection(shape,sh.box(-3110,a,-2730,b)).area for name,a,b in
            [('centre',-202,202),('left',202,451),('right',-451,-202)]} | {'total':shape.area}

def verify(stage):
    """Recompute geometric through area from both delivered surfaces and the two trims."""
    original=source()
    assert not stage.GetPrimAtPath(SEALS) or not stage.GetPrimAtPath(SEALS).IsActive()
    for key in (LIP,BARS):
        for name in ('points','faceVertexIndices','faceVertexCounts','normals'):
            assert stage.GetPrimAtPath(key).GetAttribute(name).Get()==original.GetPrimAtPath(key).GetAttribute(name).Get()
    v,f=read(stage,SHELL)
    shell=tm.Trimesh(v,f,process=False)
    assert shell.body_count==1 and shell.euler_number==-49 and shell.is_winding_consistent
    rim=shell.edges[tm.grouping.group_rows(shell.edges_sorted,require_count=1)]
    assert len(np.unique(rim))==len(rim)
    groups=tm.graph.connected_components(rim)
    assert len(groups)==51 and sum(np.max(abs(v[g,1]))<451 for g in groups)==49
    u,t=read(stage,BACK)
    backing=tm.Trimesh(u,t,process=False)
    assert backing.is_volume and backing.euler_number==-84 and backing.body_count==1
    assert shell.area_faces.min()>0 and backing.area_faces.min()>0
    # Work inside a wider local mask than the cut. Verify that it cannot clip an opening.
    nominal=patches()
    mask=nominal.buffer(.1,join_style='mitre')
    holes=mask.difference(project(v,f)).difference(project(u,t))
    assert mask.boundary.disjoint(holes) and nominal.difference(holes).area<1e-6
    trim=project(*read(stage,LIP)).union(project(*read(stage,BARS)))
    net=holes.difference(trim)
    report=zones(net)
    print('Gross XY mm²',zones(holes))
    print('Within donor slot outlines, net XY mm²',zones(nominal.difference(trim)))
    print('Delivered through area, net XY mm²',report)
    return report

if __name__=='__main__':
    import quarter_cut
    stage=Usd.Stage.Open('GTSleeper.usdc')
    stage.SetEditTarget(stage.GetSessionLayer())
    b=Builder(stage)
    quarter_cut.install(b)
    install(b)
    verify(Usd.Stage.Open(stage.Flatten(addSourceFileComment=False)))
