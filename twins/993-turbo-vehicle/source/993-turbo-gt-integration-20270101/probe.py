import sys, numpy as np, fcl
from pxr import Usd,UsdGeom as G

sys.path.insert(0,'../993-turbo-mounts-20261230')
from clash import Surface
def read(s):
    cache=G.XformCache(0)
    base=np.array(cache.GetLocalToWorldTransform(s.GetPrimAtPath('/Turbo/Engine')))[3,:3]
    allm={}
    for p in s.Traverse():
        if not p.IsA(G.Mesh):continue
        g=G.Mesh(p)
        T=np.array(cache.GetLocalToWorldTransform(p))
        v=(np.array(g.GetPointsAttr().Get())@T[:3,:3]+T[3,:3]-base)*1000

        name=str(p.GetPath())[7:].removeprefix('Engine/')
        allm[name]=Surface(v,np.array(g.GetFaceVertexIndicesAttr().Get()).reshape(-1,3))
    return allm
def pairs(m,targets,gap=0.001):
    for k in targets:
        a=m[k]
        for n,b in m.items():
            if k==n or (n in targets and n<k) or np.any(np.maximum(a.lo-b.hi,b.lo-a.hi)>gap):continue
            d=fcl.distance(a.obj,b.obj,fcl.DistanceRequest(),fcl.DistanceResult())
            if d<gap:yield k,n,max(0,d)
