"""Check the variant, including filled airflow volumes, against the existing twin."""
from ducts import *
from routes import capsule
from routes import wheel
from ports import aperture
def vehicle():
    source_check()
    obs=objects()
    shapes=build(obs['Exterior/body'])
    body_checks(shapes,obs)
    bodies={k:box(np.array(raw,float)) for k,raw in PARTS.items()}
    probes=dict(bodies)
    keep=[]
    size=[]
    for label,(wall,full,inner) in shapes.items():
        outer=full.vertices.reshape(inner.shape)
        sides=[]
        for ring in (outer,inner):
            m=loft(ring,False)
            sides.append(Surface(m.vertices,m.faces[:2*(len(ring)-1)*ring.shape[1]]))
            A=.5*np.cross(ring,np.roll(ring,-1,axis=1)).sum(1)
            normal=A/np.linalg.norm(A,axis=1)[:,None]
            for n in (normal[1:],normal[:-1]):
                assert (np.diff(ring,axis=0)*n[:,None,:]).sum(2).max()<0
        gauge=separation(sides[0].obj,sides[1].obj)
        assert gauge>0
        keep.append(Surface(full.vertices,full.faces))
        probes[label]=keep[-1].obj
        # Distances here are between wall meshes excluding collars.
        size.append(dict(component=label,triangles=len(wall.faces),air_litres=round(loft(inner,False).volume/1e6,4),
                         wall_litres=round(wall.volume/1e6,4),min_side_spacing_mm=round(gauge,4)))
        wall.export(OUT/(label+'.stl'))
    table('volumes.csv',size)
    checks=[]
    for name,a in probes.items():
        if name in bodies:
            for k,o in obs.items():
                if o.hi[0]<-600:continue
                checks.append(dict(item=name,other=k,gap_mm=round(separation(a,o.obj),4)))
        for other,b in probes.items():
            if other<=name:continue
            g=separation(a,b)
            checks.append(dict(item=name,other=other,gap_mm=round(g,4)))
    for key,g in closest(lamp(),probes).items():
        checks.append(dict(item='Lighting',other=key,gap_mm=round(g,4)))
    for k,g in closest(lamp()[1:],{k:v.obj for k,v in obs.items()}).items():
        checks.append(dict(item='LightingRevisedSection',other=k,gap_mm=round(g,4)))
    table('assembly.csv',checks)
    print('Contacts', [r for r in checks if r['gap_mm']==0])
    for k in list(bodies)+['Lighting','LightingRevisedSection']:
        data=[q for q in checks if q['item']==k and q['gap_mm']>0]
        print(k,min(data,key=lambda q:q['gap_mm']))
    stage=Usd.Stage.Open(str(BASE/'Base.usdc'))
    stage.SetEditTarget(stage.GetSessionLayer())
    ports=aperture(stage,shapes)
    joins=[]
    for key,mesh in ports.items():
        # Bound both the transition and all the air inside its collar.
        hull=mesh.convex_hull
        keep.append(Surface(hull.vertices,hull.faces))
        obj=keep[-1].obj
        obstacles={n:o.obj for n,o in obs.items() if n!='Exterior/body' and o.hi[0]>0}
        obstacles.update({n:t for n,t in probes.items() if n!=key.removesuffix('Seal')})
        gaps={n:separation(obj,t) for n,t in obstacles.items()}
        gaps['LampGuide']=closest(lamp(),{key:obj})[key]
        joins.extend(dict(port=key,other=n,gap_mm=round(g,4)) for n,g in gaps.items())
        print(key,sorted(gaps.items(),key=lambda q:q[1])[:3])
        probes[key]=obj
    table('join_gaps.csv',joins)
    assert min(r['gap_mm'] for r in joins)>0
    # Compare to raw donor triangles near the assembly without inventing floor coordinates.
    v,f,_=scan.get_mesh()
    ids=np.flatnonzero(v[:,0][f].max(1)>-710)
    ids=ids[(v[:,1][f[ids]].max(1)>-540)&(v[:,1][f[ids]].min(1)<640)]
    u,idx=np.unique(f[ids],return_inverse=True)
    donor=Surface(v[u],idx.reshape(-1,3))
    donor_checks=[]
    bounds=[]
    for name,target in probes.items():
        gaps=[]
        for dz in range(-55,56,11):
            donor.obj.setTranslation(np.array([0.,0.,dz]))
            result=fcl.CollisionResult()
            touch=fcl.collide(donor.obj,target,fcl.CollisionRequest(num_max_contacts=1,enable_contact=True),result)
            tri=ids[result.contacts[0].b1] if touch and result.contacts[0].b1>=0 else None
            gaps.append(separation(donor.obj,target))
            donor_checks.append(dict(item=name,donor_shift_mm=dz,intersection=bool(touch),
                                    triangle_witness=tri,gap_mm=round(gaps[-1],3),verified_993=None))
        # Rigid translation by d can change a minimum distance by at most |d|.
        bound=min((a+b-11)/2 for a,b in zip(gaps,gaps[1:]))
        assert bound>0
        bounds.append(dict(item=name,nominal_mm=round(gaps[5],3),min_sample_mm=round(min(gaps),3),
                           continuous_lower_mm=np.floor(bound*1000)/1000,verified_993=None))
    table('offset_bounds.csv',bounds)
    table('donor.csv',donor_checks)
    banks=tyre_cases()
    a=next(q for q in json.loads((susp/'index.html').read_text().split('const model=',1)[1].split(';\n',1)[0])['axles'] if q['w']['axle']=='front')
    U,_,V=np.linalg.svd([t['R'] for t in a['states']])
    tyre=fcl.Cylinder(a['w']['diameter_mm']/2,a['w']['width_mm'])
    rows=[]
    cable=[capsule(a,b) for a,b in zip(lamp(),lamp()[1:])]
    for side,states,hubs,half in banks:
        refl=np.diag([1,1 if side=='front_L' else -1,1])
        rots=refl@(U@V)@refl@np.array([[1.,0,0],[0,0,1],[0,-1,0]])
        for name,target in [*probes.items(),('LampGuide',None)]:
            if name in ports:
                lo,hi=ports[name].bounds
            elif target is None:
                lo,hi=lamp().min(0)-6.5,lamp().max(0)+6.5
            elif name in PARTS:
                b=np.array(PARTS[name],float)
                lo,hi=b[:3],b[:3]+b[3:]
            else:lo,hi=shapes[name][1].bounds
            lower=np.linalg.norm(np.maximum(0,np.maximum(lo-hubs-half,hubs-half-hi)),axis=1)
            best=np.inf
            count=hits=0
            for i in np.argsort(lower):
                if lower[i]>best+.001:break
                pose=fcl.CollisionObject(tyre,fcl.Transform(rots[i],hubs[i]))
                distance=separation(target,pose) if target is not None else min(separation(c,pose) for c in cable)
                assert distance>=lower[i]-.001
                hits+=distance<1e-5
                count+=1
                if distance<best:best,idx=distance,i
            rows.append(dict(name=name,corner=side,gap_mm=round(best,4),hits=hits,states=len(states),refined=count,
                         travel=states[idx]['travel_mm'],rack=states[idx]['rack_mm']))
    table('travel.csv',rows)
    assert all(r['hits']==0 for r in rows)
    wire=[]
    for i,(p,q) in enumerate(zip(lamp(),lamp()[1:])):
        split=np.linspace(p,q,1+int(np.ceil(np.linalg.norm(q-p)/40)))
        for j,(a,b) in enumerate(zip(split,split[1:])):
            for r in wheel(np.r_[np.minimum(a,b)-6.5,abs(b-a)+13],banks):
                wire.append(dict(segment=i,index=j,**r))
    table('lamp_travel.csv',wire)
    print('Tyre margin wire',min(r['min_lower_bound_mm'] for r in wire),'mm')
    print('Wheel minima',sorted(rows,key=lambda p:p['gap_mm'])[:3])
if __name__=='__main__':vehicle()
