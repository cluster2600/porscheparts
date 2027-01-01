"""Refine wheel bounds against round tyre cylinders at all sampled poses."""
from selection import *

def narrow():
    a=next(q for q in json.loads((susp/'index.html').read_text().split('const model=',1)[1].split(';\n',1)[0])['axles'] if q['w']['axle']=='front')
    u,_,v=np.linalg.svd([q['R'] for q in a['states']])
    orient=u@v
    radius=a['w']['diameter_mm']/2
    width=a['w']['width_mm']
    report=[]
    allrows=scan.read(HERE/'revision.csv')+scan.read(HERE/'layout.csv')
    ductrows=scan.read(HERE/'air_boxes.csv')
    seen={}
    for side,states,hubs,half in tyre_cases():
        refl=np.diag([1,1 if side=='front_L' else -1,1])
        rots=refl@orient@refl@np.array([[1.,0,0],[0,0,1],[0,-1,0]])
        assert np.allclose(half,radius*np.sqrt(1-rots[:,:,2]**2)+width/2*np.abs(rots[:,:,2]))
        tyre=fcl.Cylinder(radius,width)
        for row in allrows+ductrows:
            b=np.array([row[k] for k in ('x','y','z','dx','dy','dz')],float)
            key=(tuple(b),side)
            if key not in seen:
                housing=box(b)
                lower=np.linalg.norm(np.maximum(0,np.abs(hubs-b[:3]-b[3:]/2)-half-b[3:]/2),axis=1)
                # A bounding box can only be closer. Stop when no remaining pose can win.
                gap=np.inf
                hits=0
                tested=0
                for i in np.argsort(lower):
                    if lower[i]>gap+1e-5: break
                    other=fcl.CollisionObject(tyre,fcl.Transform(rots[i],hubs[i]))
                    g=separation(housing,other)
                    assert g>=lower[i]-1e-3
                    tested+=1
                    hits+=int(g<1e-6)
                    if g<gap:gap,idx=g,i
                seen[key]=dict(states=len(states),refined=tested,gap_mm=round(gap,3),contact_poses=hits,
                               travel_mm=states[idx]['travel_mm'],rack_mm=states[idx]['rack_mm'])
            report.append(dict(stage='revised' if 'old_loom_mm' in row else ('air' if row in ductrows else 'initial'),system=row['system'],
                         part=row['part'],corner=side,**seen[key]))
    csvout('wheel_detail.csv',report)
    for r in report:
        if r['gap_mm']<120:print(r)
if __name__=='__main__':narrow()
