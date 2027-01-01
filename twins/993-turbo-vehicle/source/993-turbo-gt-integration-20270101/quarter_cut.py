"""Two quarter-window cuts for the intake variant. Input USD metres, contour mm."""
from pathlib import Path
import sys
import numpy as np
from pxr import Usd, UsdGeom as G, Vt

SHELL='/Turbo/Exterior/body'
STRIPE='/Turbo/Trim/Coachlines'
MARGIN=6.0   # Within the reference rubber land, -7 to +14 mm.

def distance(points):
    """Same rounded boundary as quarter.py, clipped to the flanks of the car."""
    x,y,z=points.T
    roof=1165-.000108*(x+1370)**2-.00046*np.maximum(-x-1770,0)**2
    belt=809-.023*(x+1420)+.00009*np.maximum(-x-1710,0)**2
    def joint(a,b,r):
        return np.minimum(a,b)-.25*np.maximum(0,r-abs(a-b))**2/r
    return np.minimum(joint(joint(roof-z,z-belt,68),-x-1698-.249*(z-810),15)-MARGIN,abs(y)-500)

def trim_body(v,f):
    d=distance(v.astype(float)*1000)
    inside=d>0
    cut=inside[f].sum(1)
    boundary=np.flatnonzero((cut>0)&(cut<3))
    tri=f[boundary]
    # Each crossing shared by two faces gets one root on the donor edge.
    edges=np.vstack([tri[:,[i,(i+1)%3]] for i in range(3)])
    edges=edges[inside[edges[:,0]]!=inside[edges[:,1]]]
    edges=edges[inside[edges[:,0]]]
    edges,multiplicity=np.unique(edges,axis=0,return_counts=True)
    assert np.all(multiplicity==1) and len(edges)==len(boundary)
    i,j=edges.T
    a,b=v[i].astype(float)*1000,v[j].astype(float)*1000
    lo,hi=np.zeros(len(i)),np.ones(len(i))
    for _ in range(32):
        t=(lo+hi)*.5
        before=distance(a+(b-a)*t[:,None])>0
        lo,hi=np.where(before,t,lo),np.where(before,hi,t)
    t=t[:,None]
    idx={tuple(sorted(e)):len(v)+k for k,e in enumerate(edges)}
    new=[]
    parents=[]
    for k,face in zip(boundary,tri):
        # Clip in original winding order and split surviving quads.
        poly=[]
        for p,q in zip(face,np.roll(face,-1)):
            if not inside[p]:poly.append(p)
            if inside[p]!=inside[q]:poly.append(idx[tuple(sorted((p,q)))])
        if len(poly)==4:
            new.append([poly[0],poly[2],poly[3]])
            parents.append(k)
        new.append(poly[:3])
        parents.append(k)
    whole=np.flatnonzero(cut==0)
    return np.vstack((f[whole],new)),np.r_[whole,parents],i,j,t

def trim_stripe(v,f):
    # The donor moulding is a set of open 7-sided strips. Stop each whole
    # beltline strip just before it reaches the rubber. Retain the door shutlines.
    x,y,z=(v.astype(float)*1000).reshape(-1,7,3).mean(1).T
    tail=(x<-1700)&(abs(y)>500)&(z>806)
    assert tail.sum()>0 and (y[tail]>0).sum()==(y[tail]<0).sum()
    keep=np.flatnonzero(~tail[f//7].any(1))
    # Interpolate only the last surviving hoop along its seven longitudinal edges.
    rings=np.flatnonzero((x>=-1700)&(x<-1692)&(z>806))
    assert len(rings)==2 and np.all(tail[rings+1]) and (x[rings-1]>-1691).all()
    i=(7*rings[:,None]+np.arange(7)).ravel()
    j=i-7
    t=((-1691.-v[i,0].astype(float)*1000)/((v[j,0]-v[i,0])*1000))[:,None]
    assert np.all((t>0)&(t<1))
    remap=np.arange(len(v))
    remap[i]=len(v)+np.arange(len(i))
    return remap[f[keep]],keep,i,j,t

def derive(g):
    pts=np.asarray(g.GetPointsAttr().Get())
    faces=np.asarray(g.GetFaceVertexIndicesAttr().Get()).reshape(-1,3)
    shell=str(g.GetPath())==SHELL
    assert len(pts)==(170980 if shell else 8190)
    f,parents,i,j,t=(trim_body if shell else trim_stripe)(pts,faces)
    keep=np.unique(f)
    faces=np.searchsorted(keep,f).astype('i4')
    result={}
    for name in (['points','normals','primvars:displayColor'] if shell else ['points','normals']):
        a=np.asarray(g.GetPrim().GetAttribute(name).Get())
        assert a.shape==pts.shape
        new=(1-t)*a[i]+t*a[j]
        if name=='normals':new/=np.linalg.norm(new,axis=1,keepdims=True)
        a=np.vstack([a,new.astype('f4')])
        result[name]=a[keep]
    result['faceVertexIndices']=faces.ravel()
    result['faceVertexCounts']=np.full(len(faces),3,'i4')
    p=result['points']
    result['extent']=np.stack([p.min(0),p.max(0)])
    subsets={}
    for child in g.GetPrim().GetChildren():
        subset=G.Subset(child)
        assert subset and subset.GetElementTypeAttr().Get()=='face'
        chosen=np.zeros(len(g.GetFaceVertexCountsAttr().Get()),bool)
        chosen[np.asarray(subset.GetIndicesAttr().Get())]=True
        subsets[child.GetName()]=np.flatnonzero(chosen[parents]).astype('i4')
    return result,subsets

def install(b):
    assert G.GetStageMetersPerUnit(b.stage)==1
    for path in (SHELL,STRIPE):
        g=G.Mesh.Get(b.stage,path)
        result,subsets=derive(g)
        p=g.GetPrim()
        for name,a in result.items():
            kind=Vt.IntArray if a.dtype.kind=='i' else Vt.Vec3fArray
            assert p.GetAttribute(name).Set(kind.FromNumpy(a))
        for key,a in subsets.items():
            assert p.GetChild(key).GetAttribute('indices').Set(Vt.IntArray.FromNumpy(a))

def verify(stage,deck=False):
    """Reconstruct from the intact GT shell and compare every vertex, face and subset."""
    base=Usd.Stage.Open(str(Path(__file__).resolve().with_name('GTSleeper.usdc')))
    for path in (SHELL,STRIPE):
        result,subsets=derive(G.Mesh.Get(base,path))
        if path==SHELL:
            check_edges(result)
            if deck:
                import grille_cut
                result,subsets=grille_cut.derive_body(result,subsets)
        p=stage.GetPrimAtPath(path)
        for name,a in result.items():
            attr=p.GetAttribute(name)
            assert not attr.GetNumTimeSamples() and np.array_equal(a,np.asarray(attr.Get())),(path,name)
        assert set(subsets)=={c.GetName() for c in p.GetChildren()}
        for key,a in subsets.items():
            assert np.array_equal(a,p.GetChild(key).GetAttribute('indices').Get()),key
        print(path,len(result['points']),'points',len(result['faceVertexCounts']),'triangles. Exact replay.')

def check_edges(result):
    p=result['points'].astype(float)*1000
    f=result['faceVertexIndices'].reshape(-1,3)
    edges=np.vstack([f[:,[i,(i+1)%3]] for i in range(3)])
    edges.sort(axis=1)
    edge,n=np.unique(edges[:,0].astype('i8')*len(p)+edges[:,1],return_counts=True)
    assert n.max()==2 and len(p)-len(edge)+len(f)==0
    rim=np.array(divmod(edge[n==1],len(p))).T
    verts,deg=np.unique(rim,return_counts=True)
    assert np.all(deg==2) and np.max(abs(distance(p[verts])))<.001
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    a,b=np.searchsorted(verts,rim).T
    count,label=connected_components(coo_matrix((np.ones(len(a)),(a,b)),shape=(len(verts),)*2),directed=False)
    assert count==2 and np.all((p[verts,1]>0)==(label==label[np.argmax(p[verts,1])]))
    mid=distance(p[rim].mean(1))
    print('Rim edges',np.bincount(label),'midpoint margins mm',MARGIN+mid.min(),MARGIN+mid.max())
    assert MARGIN+mid.min()>-7 and MARGIN+mid.max()<14

if __name__=='__main__':
    from types import SimpleNamespace
    stage=Usd.Stage.Open(sys.argv[1] if len(sys.argv)>1 else 'GTFlatFan.usdc')
    stage.SetEditTarget(stage.GetSessionLayer())
    if len(G.Mesh.Get(stage,SHELL).GetPointsAttr().Get())==170980:
        install(SimpleNamespace(stage=stage))
    infill=stage.GetPrimAtPath('/Turbo/Trim/RearSealSlots')
    verify(Usd.Stage.Open(stage.Flatten(addSourceFileComment=False)),deck=not (infill and infill.IsActive()))
