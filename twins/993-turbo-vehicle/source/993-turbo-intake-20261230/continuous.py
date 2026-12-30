"""Independent minimum distances for every pair of finite capsule chains, in mm."""
import csv
from itertools import combinations
from collections import Counter,defaultdict
import numpy as np

def records(name):
    with open(name+'.csv') as src:
        return list(csv.DictReader(src))

def dot(x,y):
    return np.einsum('...i,...i->...',x,y)

def closest(p,q,radius):
    # Minimise |w + s*u - t*v| on the unit square. Test the four edges and
    # any unconstrained interior minimum. Parallel segments need only edges.
    u,v=np.diff(p,axis=0)[:,None],np.diff(q,axis=0)[None,:]
    w=p[:-1,None]-q[None,:-1]
    a,b,c,d,e=dot(u,u),dot(u,v),dot(v,v),dot(w,u),dot(w,v)
    assert a.min()>0 and c.min()>0
    cross=np.cross(u,v)
    den=dot(cross,cross)
    valid=den>1e-15*a*c
    s=(b*e-c*d)/np.where(valid,den,1)
    t=(a*e-b*d)/np.where(valid,den,1)
    z=np.zeros_like(d)
    dist=np.full_like(d,np.inf)
    ss,tt=z.copy(),z.copy()
    for x,y in [(z,e/c),(z+1,(b+e)/c),(-d/a,z),((b-d)/a,z+1),(s,t)]:
        x,y=x.clip(0,1),y.clip(0,1)
        delta=w+x[...,None]*u-y[...,None]*v
        value=dot(delta,delta)
        mask=value<dist
        dist[mask],ss[mask],tt[mask]=value[mask],x[mask],y[mask]
    i,j=np.unravel_index(dist.argmin(),dist.shape)
    pa=p[i]+ss[i,j]*u[i,0]
    pb=q[j]+tt[i,j]*v[0,j]
    # Independently look for contacts after omitting two combined radii
    # at each free end. Clip the actual segments in arc coordinates.
    return float(np.sqrt(dist[i,j])-radius),i,j,pa,pb

def trimmed(p,margin):
    t=np.r_[0,np.linalg.norm(np.diff(p,axis=0),axis=1).cumsum()]
    if t[-1]<=2*margin:return None
    x=np.r_[margin,t[(t>margin)&(t<t[-1]-margin)],t[-1]-margin]
    return np.stack([np.interp(x,t,col) for col in p.T],axis=1)

def main():
    x=np.array([[0.,0,0],[10,0,0]])
    for other,expected in [([[2,-4,3],[2,7,3]],3),([[4,0,0],[12,0,0]],0),
                           ([[13,4,0],[17,4,0]],5),([[8,1,0],[4,1,0]],1)]:
        assert abs(closest(x,np.array(other,float),0)[0]-expected)<1e-10
    paths=defaultdict(list)
    for r in records('stations')+records('bundle_stations'):
        paths[r['name']].append([float(r[j+'_mm']) for j in 'xyz'])
    paths={k:np.array(v) for k,v in paths.items()}
    prior={frozenset([r.get('hose',r.get('first_bundle')),r['bundle']]):r
           for r in records('hose_wiring')+records('wiring_pairs')}
    rows=[]
    for a,b in combinations(records('routes')+records('bundles'),2):
        if a.get('frame','engine study')!=b.get('frame','engine study'):continue
        group='hoses' if 'frame' in b else 'mixed' if 'frame' in a else 'wires'
        k,l=a['name'],b['name']
        p,q=paths[k],paths[l]
        radius=.5*(float(a['display_od_mm'])+float(b['display_od_mm']))
        gap,i,j,pa,pb=closest(p,q,radius)
        sample=prior.get(frozenset([k,l]))
        if sample:
            assert float(sample['lower_bound_display_mm'])-.001<=gap<=float(sample['display_gap_mm'])+.001,(k,l,gap,sample)
        inner=None
        if gap<0:
            m,n=trimmed(p,2*radius),trimmed(q,2*radius)
            if m is not None and n is not None:inner=round(closest(m,n,radius)[0],5)
        rows.append(dict(group=group,first=k,second=l,segment_a=i,segment_b=j,
            closest_a_mm=' '.join(map(str,pa.round(4))),closest_b_mm=' '.join(map(str,pb.round(4))),
            model_gap_mm=round(gap,5),trimmed_gap_if_overlapping_mm=inner,measured_gap_mm=None))
    with open('continuous.csv','w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0])
        w.writeheader()
        w.writerows(sorted(rows,key=lambda r:r['model_gap_mm']))
    for key in ('hoses','mixed','wires'):
        subset=[r for r in rows if r['group']==key]
        flagged=[(r['first'],r['second']) for r in subset if (r['trimmed_gap_if_overlapping_mm'] or 0)<-.01]
        print(key,len(subset),'model overlaps',sum(r['model_gap_mm']<0 for r in subset),
              'remaining after trimming',flagged)
    print('Closest mixed pair',min((r['model_gap_mm'],r['first'],r['second']) for r in rows if r['group']=='mixed'))
    assert len(rows)==4754 and len(prior)==3807

if __name__=='__main__':
    main()
