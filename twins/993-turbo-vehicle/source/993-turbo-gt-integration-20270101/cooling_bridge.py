"""GT flat-fan window passages and under-lid air guides. World mm, static packaging only."""
import numpy as np
import trimesh as tm
from scipy.interpolate import CubicSpline
from build import attr,ROOT
from rear_intake import closed,join,COUNT

FEEDS=ROOT+'/CoolingFan/WindowFeeds'
GUIDES=[ROOT+'/CoolingFan/FanGuide',ROOT+'/ChargeCooling/LeftGuide',ROOT+'/ChargeCooling/RightGuide']

def relieved(m):
    # Smoothly pull the blind loop forward, pinning both sockets and the filter branch.
    t=np.clip((-m.vertices[:,0]-2260)/372,0,1)
    m.vertices+=np.outer(t*t*(3-2*t),[138,0,25])
    return m

def window_feed():
    # One full-length tube inside the mouth. Keep the right lower branch under the crossover.
    p=np.array([[-2166,548,948],[-2166,511,948],[-2185,450,949],[-2241,417,953],
                [-2300,397,955],[-2370,335,948],[-2430,257,939],[-2490,175,927],
                [-2542,114,920],[-2589,69,895],[-2603,55,850]],float)
    d=np.r_[0,np.linalg.norm(np.diff(p,axis=0),axis=1).cumsum()]
    curve=CubicSpline(d,p,bc_type=((1,[0,-1,0]),(1,[0,0,-1])))
    a=np.linspace(0,d[-1],129)
    v=curve(a,1)
    assert (np.linalg.norm(v,axis=1)**3>50*np.linalg.norm(np.cross(v,curve(a,2)),axis=1)).all()
    v/=np.linalg.norm(v,axis=1)[:,None]
    # Parallel transport prevents a twist through the two bends.
    x=np.array([1.,0,0])
    frames=[]
    for n in v:
        x=x-x.dot(n)*n
        x/=np.linalg.norm(x)
        frames.append([x,np.cross(n,x)])
    angle=np.arange(COUNT)*2*np.pi/COUNT
    normal=np.c_[np.cos(angle),np.sin(angle)]@np.array(frames)
    assert np.allclose((normal*v[:,None]).sum(2),0) and np.allclose(np.linalg.norm(normal,axis=2),1)
    outer=curve(a)[:,None]+35*normal
    inner=curve(a)[:,None]+33*normal
    tube=join(np.concatenate([outer,inner[::-1],outer[:1]]))
    tube.merge_vertices()
    tube.fix_normals()
    cutter=closed(join(outer))
    assert tube.is_volume and tube.euler_number==0
    return tube,cutter

def pair(m):
    return tm.util.concatenate([m,m.copy().apply_scale([1,-1,1])])

def pierce(bridge,cutter):
    # Keep only the re-triangulated bridge faces. The continuous tube forms the port wall.
    from manifold3d import Manifold,Mesh
    def body(m):
        return Manifold(Mesh(np.array(m.vertices,'f4'),np.array(m.faces,'u4'))).as_original()
    solid=body(closed(bridge))
    cut=(solid-body(cutter)).to_mesh()
    i=cut.run_original_id.index(solid.original_id())
    a,b=cut.run_index[i:i+2]
    m=tm.Trimesh(cut.vert_properties,cut.tri_verts[a//3:b//3],process=False)
    t=m.triangles
    caps=(abs(t[:,:,1])==536).all(1)|(t[:,:,0]==-2234).all(1)
    m.update_faces(~caps)
    m.remove_unreferenced_vertices()
    assert m.body_count==1 and m.is_winding_consistent
    return m

def collector(stations,top_end,floor_end):
    # Open at the grille above the rear run and at the receiver below the forward run.
    v=[]
    f=[]
    for x,inside,outside,floor,roof,*flare in stations:
        k=len(v)
        shoulder=806 if flare else (floor+roof)/2
        v.extend([(x,inside,floor),(x,outside,floor),(x,outside,shoulder),
                  (x,flare[0] if flare else outside,roof),(x,inside,roof)])
        if not k:continue
        for j in range(5):
            if j==0 and x>floor_end or j==3 and x<=top_end:continue
            a=k+j
            b=k+(j+1)%5
            f.extend([[a-5,b-5,a],[a,b-5,b]])
    f.extend([[0,2,1],[0,4,2],[2,4,3],[k,k+1,k+2],[k,k+2,k+4],[k+2,k+3,k+4]])
    m=tm.Trimesh(v,f,process=False)
    assert m.is_winding_consistent and m.body_count==1 and m.euler_number==0 and m.area_faces.min()>0
    return m

def guides():
    center=collector([(x,-w,w,z,h) for x,w,z,h in [
        (-3100,201,785,815),(-3050,201,775,826),(-2980,201,773,840),(-2940,201,780,846),
        (-2908,201,806,854),(-2894,201,825,857),(-2820,201,835,875),(-2740,201,835,892),
        (-2710,193,835,888),(-2682,178,835,877)]],-2740,-2894)
    yield center
    for right in [False,True]:
        side=collector([
          (-3100,210,416,787,803),(-3020,210,430,783,811),(-2930,210,442,783,827),
          (-2850,210,442,782,840),(-2814,211,332,775,853,442),(-2780,212,326,775,856,442),
          (-2755,214,302 if right else 326,775,860,442),(-2740,215,302 if right else 326,775,863,442),
          (-2700,216,302 if right else 326,775,834),(-2680,216,326,775,834),
          (-2557,216,326,775,834)],-2740,-2814)
        yield side.apply_scale([1,-1,1]) if right else side

def install(b):
    from pxr import UsdGeom as G
    tube,cutter=window_feed()
    for path,m,color in zip([FEEDS,*GUIDES],[pair(tube),*guides()],['24656a','2d494d','76513e','76513e']):
        _,key,name=path.rsplit('/',2)
        p=b.mesh(key,name,m,color)
        G.Mesh(p).CreateDoubleSidedAttr(True)
        attr(p,'airflowVerified',False)
        attr(p,'mountsVerified',False)
    b.records['CoolingFan']['description']+=' Twin 66 mm window feeds supplement a separate central grille guide.'
    b.records['ChargeCooling']['description']+=' Independent side guides under the rear grille.'
    return pair(cutter)
