"""Compare external contacts by assembly, then sample primary mass against the case."""
import csv
from probe import Surface, read, pairs, Usd, G, np, fcl
from clash import crossing
def package(stage):
    m=read(stage)
    targets={k for k in m if k.startswith(('Flywheel0/','Clutch0/'))}
    assert len(targets)>=9
    disc=m['Clutch0/DrivenDisc']
    assert np.isclose(disc.hi[1]-disc.lo[1],240,atol=.001)
    return {(k.split('/')[0],n,k.split('/')[1]) for k,n,d in pairs(m,targets) if n not in targets}
s=Usd.Stage.Open('GTSleeper.usdc')
stock=package(Usd.Stage.Open('Standard.usdc'))
old=package(Usd.Stage.Open('../993-turbo-gt-clearance-20270101/GTSleeper.usdc'))
new=package(s)
def parts(data,k,n):
    return ' '.join(sorted(leaf for src,target,leaf in data if src==k and target==n))
with open('clutch_fit.csv','w',newline='') as f:
    w=csv.writer(f)
    w.writerow(['assembly','against','standard','gt02','gt03','change_from_gt02','verified_gap_mm'])
    added=[]
    for k,n in sorted({(k,n) for k,n,_ in stock|old|new}):
        a,b,c=[parts(data,k,n) for data in (stock,old,new)]
        if c and not b:added.append(n)
        w.writerow([k,n,a,b,c,('added' if not b else 'retained') if c else 'absent',None])
print('Frame zero. Added external groups relative to previous GT',added,flush=True)
def surface(name):
    g=G.Mesh.Get(s,'/Turbo/Engine/'+name)
    return (g.GetPrim(),Surface(np.array(g.GetPointsAttr().Get())*1000,np.array(g.GetFaceVertexIndicesAttr().Get()).reshape(-1,3)))
names=['Flywheel0/PrimaryMass']+['Case'+side+'0/'+part+side for side in 'LR' for part in ('Shell','Ribs')]
objects=[surface(k) for k in names]
counts=np.zeros(4,dtype=int)
with open('flywheel_case.csv','w',newline='') as f:
    w=csv.writer(f)
    w.writerow(['crank_deg','case_mesh','contact','sample_x_mm','sample_y_mm','sample_z_mm','verified_gap_mm'])
    for step in range(241):
        cache=G.XformCache(step*2.5)
        inv=cache.GetLocalToWorldTransform(s.GetPrimAtPath('/Turbo/Engine')).GetInverse()
        matrices=[]
        for p,m in objects:
            T=np.asarray(cache.GetLocalToWorldTransform(p)*inv)
            matrices.append(T)
            m.obj.setTransform(fcl.Transform(T[:3,:3].T,T[3,:3]*1000))
        a=objects[0][1]
        for i,(_,b) in enumerate(objects[1:]):
            result=fcl.CollisionResult()
            fcl.collide(a.obj,b.obj,fcl.CollisionRequest(num_max_contacts=1,enable_contact=True),result)
            point=['']*3
            if result.is_collision:
                counts[i]+=1
                hit=result.contacts[0]
                def face(m,T,idx):
                    return m.v[m.f[idx]]@T[:3,:3]+T[3,:3]*1000
                point=crossing(face(a,matrices[0],hit.b1),face(b,matrices[i+1],hit.b2))[0]
            w.writerow([step*3,names[i+1],int(result.is_collision),*point,None])
assert all(counts[:2]) and sum(counts[2:])==0,counts
print('Primary vs left shell / ribs and right shell / ribs over 241 poses:',counts)
