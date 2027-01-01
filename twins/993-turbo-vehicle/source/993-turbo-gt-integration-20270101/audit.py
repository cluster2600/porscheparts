"""Screen each new/rebuilt mesh against sibling and reference meshes at assembly pose."""
from build import *
import fcl
from probe import Surface
from collections import Counter
def screen(name):
    s=Usd.Stage.Open(name+'.usdc')
    cache=G.XformCache(0)
    shapes={}
    changed={}
    component={}
    for p in s.Traverse():
        if not p.IsA(G.Mesh):continue
        path=str(p.GetPath())
        if G.Imageable(p).ComputeVisibility()=='invisible' or G.Imageable(p).ComputePurpose()=='guide':continue
        a=p.GetAttribute('study:component')
        if a:changed[path]=a.Get()
        m=G.Mesh(p)
        T=np.array(cache.GetLocalToWorldTransform(p))
        xyz=(np.asarray(m.GetPointsAttr().Get(0))@T[:3,:3]+T[3,:3])*1000
        shapes[path]=Surface(xyz,np.asarray(m.GetFaceVertexIndicesAttr().Get()).reshape(-1,3))
    keys=list(shapes)
    lo=np.array([x.lo for x in shapes.values()])
    hi=np.array([x.hi for x in shapes.values()])
    rows=[];tested=0
    for path,key in changed.items():
        a=shapes[path]
        for i in np.where(((hi>=a.lo)&(lo<=a.hi)).all(1))[0]:
            other=keys[i]
            if other in changed and other<=path:continue
            tested+=1
            if not fcl.collide(a.obj,shapes[other].obj,fcl.CollisionRequest(num_max_contacts=1),fcl.CollisionResult()):continue
            label=changed.get(other,'reference')
            rows.append(dict(design=name,component=key,mesh=path,against=other,other_component=label,
                         relation=('same assembly' if key==label else 'review'),physical_gap_mm=None))
    print(name,len(shapes),'visible meshes',len(changed),'tagged',tested,'candidate pairs',len(rows),'touching',
          sum(r['relation']=='review' for r in rows),'outside same assembly',flush=True)
    assert len(changed)>190 and len(rows)>0
    return rows
if __name__=='__main__':
    rows=screen('GTSleeper')+screen('GTAlternative')+screen('GTFlatFan')
    with open('contacts.csv','w',newline='') as fp:
        w=csv.DictWriter(fp,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
