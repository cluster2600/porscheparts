"""Test the effect of reserving a different lighting corridor in a reversible study."""
from selection import *
import trimesh as tm
def stress(obs):
    o=obs['Fluid/FuelReference']
    m=tm.Trimesh(o.v,o.f)
    assert m.is_volume
    print('Fuel volume',m.volume/1e6)
    return {str(L):Surface((o.v-m.center_mass)*(L*1e6/m.volume)**(1/3)+m.center_mass,o.f) for L in (72,92)}

def capsule(a,b,r=6.5):
    d=b-a
    length=np.linalg.norm(d)
    rot=tm.geometry.align_vectors([0,0,1],d/length)
    return fcl.CollisionObject(fcl.Capsule(r,length),fcl.Transform(rot[:3,:3],(a+b)/2))

def closest(path,obstacles):
    segments=[capsule(a,b) for a,b in zip(path,path[1:])]
    return {k:min(separation(c,o) for c in segments) for k,o in obstacles.items()}

def revised():
    # Design reservations only. The same loom and condenser orientation comparison applies to both.
    return {
        'GTS':{'Cassette':[385,-355,365,220,460,220], 'Mk3':[-372,-210,630,210,420,170],
               'Flash':[550,185,365,85,85,180], 'QuadPass':[375,135,365,95,370,275]},
        'Split':{'Boreal':[-374,-390,625,275,278,168],'Battery':[490,-110,355,175,300,190],
                 'Converter':[380,-95,565,170,200,75],'Compressor':[380,-375,360,220,240,200],
                 'Cierzo360':[375,135,341,87,385,324]}}
def guide():
    src=HERE.parent/'993-turbo-intake-20261230/corridors.csv'
    orig=np.array(json.loads(next(r['display_path_mm'] for r in scan.read(src) if r['guide']=='LeftLamps')),float)
    assert orig.tolist()==[[-280,-338,574],[-292,282,582],[104,319,577],[492,447,425],[574,609,416]]
    alt=np.array([*orig[:2],[-135,338,655],[100,350,675],[326,392,686],[510,398,686],[535,420,435],orig[-1]])
    return orig,alt

def verify_route(obs,extra,banks):
    original,path=guide()
    o={k:v.obj for k,v in {**obs,**extra}.items() if k!='Loom/LeftLamps'}
    records=[]
    for label,p in [('source',original),('trial',path)]:
        # Test the changed portion only against the car and both hypothetical tanks.
        r=closest(p[1:],o)
        for k,v in r.items():
            records.append(dict(variant=label,obstacle=k,capsule_gap_mm=round(v,3)))
        print(label,'loom length',np.linalg.norm(np.diff(p,axis=0),axis=1).sum(),sorted(r.items(),key=lambda t:t[1])[:5])
    csvout('route_pairs.csv',records)
    # Subdivide for a tighter lower bound on the full route versus the two wheels.
    rows=[]
    for i,(a,b) in enumerate(zip(path,path[1:])):
        q=np.linspace(a,b,int(np.ceil(np.linalg.norm(b-a)/40))+1)
        for j,(u,v) in enumerate(zip(q,q[1:])):
            bounds=np.r_[np.minimum(u,v)-6.5,abs(u-v)+13]
            for r in wheel(bounds,banks):
                rows.append(dict(segment=i,subsegment=j,**r))
    csvout('route_travel.csv',rows)
    print('Route tyre bound',min(r['min_lower_bound_mm'] for r in rows))
    print('New guide contacts',[r for r in records if r['variant']=='trial' and r['capsule_gap_mm']==0])
    (HERE/'corridor.json').write_text(json.dumps(dict(guide='LeftLamps',nominal_radius_mm=6.5,
       source=original.tolist(),trial=path.tolist(),verified_route_mm=None),indent=2))

def run():
    obs=objects()
    tanks=stress(obs)
    banks=tyre_cases()
    verify_route(obs,tanks,banks)
    orig,alt=guide()
    envs=revised()
    sensitivity=[]
    for mode,parts in envs.items():
        for part,dims in parts.items():
            b=np.array(dims,float)
            original=assess(b,obs)
            original_loom=original.pop('Loom/LeftLamps',None)
            original['Trial/LeftLamps']=closest(alt,{'box':box(b)})['box']
            for n in ['Fluid/FuelReference','Engine/Oil0/FrontCooler','Engine/Oil0/Fan','Powertrain/FrontDrive','Exterior/body']:
                if n not in original:original[n]=separation(box(b),obs[n].obj)
            key=min(original,key=original.get)
            gap=original[key]
            r=dict(system=mode,part=part,**dict(zip(('x','y','z','dx','dy','dz'),dims)),
                   nearest=key,mesh_gap_mm=round(gap,3),old_loom_mm=original_loom,
                   trial_loom_mm=round(original['Trial/LeftLamps'],3),fuel_reference_mm=round(original['Fluid/FuelReference'],3),
                   oil_cooler_mm=round(original['Engine/Oil0/FrontCooler'],3),front_drive_mm=round(original['Powertrain/FrontDrive'],3),
                   **stack(b),verified_gap_mm=None)
            for L,t in tanks.items():
                r['stress_'+L+'_mm']=round(separation(box(b),t.obj),3)
            for j in wheel(b,banks):
                r[j['corner']+'_bound_mm']=j['min_lower_bound_mm']
            sensitivity.append(r)
            print(mode,part,key,round(gap,2),r['stress_72_mm'],r['stress_92_mm'])
    csvout('revision.csv',sensitivity)
    pairs=[]
    for mode,parts in envs.items():
        for m,n in combinations(parts,2):
            a,b=np.array(parts[m],float),np.array(parts[n],float)
            g=boxgap(a,b)
            assert abs(separation(box(a),box(b))-g)<.001
            pairs.append(dict(system=mode,first=m,second=n,gap_mm=round(g,3)))
    csvout('revision_pairs.csv',pairs)
    # Keep the first pass so that turning a conflict off is distinguishable from fixing one.
    first=[]
    for row in scan.read(HERE/'layout.csv'):
        if row["system"] not in ("GTS","Split"): continue
        b=np.array([row[k] for k in ('x','y','z','dx','dy','dz')],float)
        row['stress_72_mm']=round(separation(box(b),tanks['72'].obj),3)
        row['stress_92_mm']=round(separation(box(b),tanks['92'].obj),3)
        first.append(row)
    csvout('first_stress.csv',first)

if __name__=='__main__':run()
