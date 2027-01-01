"""Discrete module relocations from the first assembled pose, no measured vehicle datums."""
from build import *
import fcl
from probe import Surface
import itertools
def test():
    s=Usd.Stage.Open('GTSleeper.usdc')
    objects={}
    cache=G.XformCache(0)
    for p in s.Traverse():
        if not p.IsA(G.Mesh):continue
        path=str(p.GetPath())
        if any(k in path for k in ['/Components/Steering/','/Components/CustomLoom/','/Components/ECU/','/AdapterSockets']):continue
        m=G.Mesh(p);T=np.array(cache.GetLocalToWorldTransform(p))
        v=(np.asarray(m.GetPointsAttr().Get())@T[:3,:3]+T[3,:3])*1000
        objects[path]=Surface(v,np.asarray(m.GetFaceVertexIndicesAttr().Get()).reshape(-1,3))
    items=list(objects.items())
    lo=np.stack([m.lo for _,m in items]);hi=np.stack([m.hi for _,m in items])
    rows=[]
    for key,base,dims,centres in [
        ('Assist',[188,-266,443.5],[124,124,216],itertools.product([188,135,95,50,215,256,300,340,355],[-266,-410,-450,-495,-535,0,335,415,465],[443.5,482,515,395])),
        ('ECU',[-1062,355,244],[178,162,52],itertools.product([-1062,-1135,-1195,-1035,-1370,-1430,-830],range(160,552,38),[244,278,298,316,333,355]))]:
        box=fcl.CollisionObject(fcl.Box(*dims))
        ordered=sorted({tuple(base),*centres},key=lambda c:np.linalg.norm(np.subtract(c,base)))
        for c in ordered:
            box.setTranslation(np.asarray(c,float))
            hits=[]
            for i in np.where(((hi>=c-np.array(dims)/2)&(lo<=c+np.array(dims)/2)).all(axis=1))[0]:
                k,m=items[i]
                if fcl.collide(box,m.obj,fcl.CollisionRequest(),fcl.CollisionResult()):hits.append(k)
            rows.append(dict(item=key,centre=c,box_mm=dims,reported=len(hits),contacts=' '.join(hits),fit_verified=None))
            if not hits:break
        print(key,rows[-1])
    with open('placement.csv','w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
if __name__=='__main__':test()
