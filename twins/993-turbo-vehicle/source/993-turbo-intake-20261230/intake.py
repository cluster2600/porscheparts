"""Carbon bridge study from three supplied images, expressed in the vehicle frame."""
import numpy as np
import trimesh as tm
from scipy.interpolate import CubicSpline
from scipy.spatial import Delaunay, cKDTree
from finish import ribbon


def curve(points):
    p=np.array(points,float)
    d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]
    return CubicSpline(d,p,bc_type='natural')(np.linspace(0,d[-1],round(d[-1]/4)+1))


def loop(points):
    p=curve(points)
    return np.vstack([p,p[-2:0:-1]*[1,-1]])


def inside(x,y,polygon):
    on=np.zeros(len(x),bool)
    for (a,b),(c,d) in zip(polygon,np.roll(polygon,1,axis=0)):
        if d!=b:on^=((b>y)!=(d>y))&(x<a+(y-b)*(c-a)/(d-b))
    return on


def install(proxy):
    # Unroll the transverse bridge and both reveals into a single plan.
    nose=curve([(-56,0),(-57,190),(-60,325),(-69,438),(-79,536)])
    edge=curve([(79,536),(63,401),(65,334),(86,273),(123,235),(200,195),
                (285,158),(347,127),(368,94),(377,52),(379,0)])
    ends=np.c_[-79*np.cos(np.arange(1,32)*np.pi/32),np.full(31,536)]
    outline=np.vstack([nose,ends,edge])
    outer=np.vstack([outline,outline[-2:0:-1]*[1,-1]])
    upper=loop([(58,0),(59,107),(64,146),(76,157),(95,150),(134,121),(165,89),(180,56),(184,0)])
    lower=loop([(234,0),(235,80),(241,108),(257,112),(297,95),(324,73),(339,40),(342,0)])
    rim=np.vstack([outer,upper,lower])
    y,x=np.mgrid[-532:533:4,-76:378:4]
    grid=np.c_[x.ravel(),y.ravel()]
    grid=grid[cKDTree(rim).query(grid)[0]>2.6]
    p=np.vstack([rim,grid])
    faces=Delaunay(p).simplices
    a,b=p[faces].mean(axis=1).T
    faces=faces[inside(a,b,outer)&~inside(a,b,upper)&~inside(a,b,lower)]
    # The rounded section grows into a full 158 × 106 ellipse at each window.
    contour=np.vstack([nose,edge,nose*[1,-1],edge*[1,-1],upper,lower])
    dist=cKDTree(contour).query(p)[0]
    t,y=p.T
    d=np.maximum(0,t-40)*np.clip((536-abs(y))/190,0,1)
    x=-2160-t-.00082*d*d
    z=948+22*(1-(y/536)**2)-.00115*d*d
    mix=np.clip((abs(y)-312)/224,0,1)
    h=31+12*np.exp(-(t/110)**2)+10*mix
    r=33+14*np.exp(-(t/105)**2)+32*mix
    h*=np.sqrt(1-np.maximum(0,1-dist/r)**2)
    h[abs(y)==536]=53*np.sqrt(np.maximum(0,1-(t[abs(y)==536]/79)**2))
    h[:len(rim)][abs(y[:len(rim)])<536]=0
    m=tm.Trimesh(np.vstack([np.c_[x,y,z+h],np.c_[x,y,z-h]]),
                 np.vstack([faces,faces[:,::-1]+len(p)]),process=True)
    m.remove_unreferenced_vertices()
    # Keep the two contact rings fixed when smoothing the rolled edges.
    ends=np.flatnonzero(abs(m.vertices[:,1])==536)
    assert len(ends)==128
    lap=tm.smoothing.laplacian_calculation(m,pinned_vertices=ends)
    tm.smoothing.filter_taubin(m,lamb=.5,nu=.52,iterations=18,laplacian_operator=lap)
    m.invert()
    assert m.euler_number==-4 and len(tm.grouping.group_rows(m.edges_sorted,require_count=1))==128
    assert np.isfinite(m.vertex_normals).all() and m.area_faces.min()>1e-6
    note='Photo-inspired external envelope. Two wing ends open to the quarter sockets. Physical outlet unknown.'
    proxy('Intake','CarbonBridge','25272a',[m],note)
    path=np.c_[x,y,z][len(outer)+len(upper):len(rim)]
    proxy('Intake','RevealLip','a7a39a',[ribbon(np.vstack([path,path[0]]),5,12)],'Lower reveal in supplied rear view. Decorative edge only.')
    return dict(style='DLS-inspired sculpted quarter glass and open carbon bridge',
                socket_centres_estimate_mm=[[-2160,i,948] for i in [-536,536]],
                measured_interfaces=None,airbox_connection=None,airflow=None,performance_delta=None)
