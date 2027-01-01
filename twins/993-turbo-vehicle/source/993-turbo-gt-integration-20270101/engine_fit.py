"""Compare revised shroud contacts and locate header versus exterior crossings."""
import csv
from build import source,Builder,PRE
from engine import install
from probe import Usd,read,pairs,fcl,np
from clash import crossing
s=source()
install(Builder(s))
adj={}
with open('engine_fit.csv','w',newline='') as f:
    w=csv.writer(f)
    w.writerow(['version','source','against','contact','witness_x_mm','witness_y_mm','witness_z_mm','measured_mm'])
    for label,st in [('previous',Usd.Stage.Open(str(PRE/'GTSleeper.usdc'))),('revised',s)]:
        m=read(st)
        adj[label]=set()
        for k,n,d in pairs(m,['Duct0/Shroud']):
            adj[label].add(n)
            w.writerow([label,k,n,1,None,None,None,None])
        for k in ['Exhaust0/Headers','Exhaust0/Collectors','K160/TurbineL','K160/TurbineR','Tin0/Undertray']:
            n='Exterior/body'
            a,z=m[k],m[n]
            r=fcl.CollisionResult()
            fcl.collide(a.obj,z.obj,fcl.CollisionRequest(num_max_contacts=4096,enable_contact=True),r)
            found=[]
            for h in r.contacts:
                q=crossing(a.v[a.f[h.b1]],z.v[z.f[h.b2]])[0]
                if q.dtype.kind!='f':continue
                w.writerow([label,k,n,1,*q,None])
                found.append(q)
            if found:print(label,k,len(found),np.min(found,axis=0).round(1),np.max(found,axis=0).round(1))
            else:w.writerow([label,k,n,int(r.is_collision),None,None,None,None])
print('shroud added',adj['revised']-adj['previous'],'removed',adj['previous']-adj['revised'])
from engine import ring
from probe import Surface
for sgn in (-1,1):
    last=np.array([-95,250*sgn,-197])
    prev=np.array([-119,350*sgn,-218])
    axis=(last-prev)/np.linalg.norm(last-prev)
    terminal=ring(last-axis*.1,last,20.3,21.5,24)
    a=Surface(terminal.vertices,terminal.faces)
    contact=fcl.CollisionResult()
    fcl.collide(a.obj,m['Exterior/body'].obj,fcl.CollisionRequest(num_max_contacts=1,enable_contact=True),contact)
    print('Preserved terminal ring 0.1 mm at',last,'intersects exterior',contact.is_collision)
    assert contact.is_collision
assert adj['previous']-adj['revised']=={'Fan0/CoolingBlades'} and not adj['revised']-adj['previous']
