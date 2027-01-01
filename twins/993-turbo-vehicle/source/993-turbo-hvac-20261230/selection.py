"""Compare positions in the same nominal body frame. Never infer a 993 floor."""
from geometry import *
from itertools import product, combinations

def boxgap(a,b):
    return float(np.linalg.norm(np.maximum(0,np.maximum(a[:3]-b[:3]-b[3:],b[:3]-a[:3]-a[3:]))))

def exchanger(name,dims,others,obs):
    # X/Y step 10, Z step 5. Screen fore-aft face inboard of LH wing.
    # Require some evidence at every extremum, report holes separately.
    d=np.load('rays.npz')
    upper,lower=d['outer_skin'],d['donor_upper']
    trials=[]
    for X,Y in product(range(210,301,10),range(180,301,10)):
        b=np.array([X,Y,0,*dims],float)
        ix=footprint(b)
        zmin=np.nanmax(lower[ix])
        zmax=np.nanmin(upper[ix])-dims[2]
        for Z in range(305,366,5):
            b[2]=Z
            height=min(Z-zmin,zmax-Z)
            limit=min(height,*(boxgap(b,np.array(j,float)) for j in others.values()))
            trials.append([limit,b.copy(),float(height),int(np.isnan(lower[ix]).sum())])
    # Bounds prune only against the current best lower score. No interpolated hits.
    best=-np.inf
    for upperbound,b,h,holes in sorted(trials,key=lambda q:-q[0]):
        if upperbound<best:break
        score=min(upperbound,min(assess(b,obs).values()))
        if score>best:
            best=score
            chosen=b.copy()
            missing=holes
    print(name, 'position',chosen,'score',best, 'donor holes',missing)
    return chosen.tolist(),dict(system=name,poses=len(trials),best_minimum_proxy_mm=round(float(best),2),
        missing_donor_rays=missing,x=chosen[0],y=chosen[1],z=chosen[2])

def layouts(obs):
    gts={'Cassette':[320,-365,370,220,460,220],'Mk3':[ -360,-210,612,210,420,170],
         'Flash':[380,125,370,85,85,180]}
    common={'Boreal':[-367,-139,615,275,278,168],
            'Battery':[360,-95,365,175,300,190],'Converter':[360,-90,575,170,200,75]}
    split={**common,'Compressor':[320,-365,365,220,240,200]}
    gts['QuadPass'],s1=exchanger('GTS',[370,95,275],gts,obs)
    split['Cierzo360'],s2=exchanger('Split',[385,87,324],split,obs)
    csvout('placement_search.csv',[s1,s2])
    return dict(GTS=gts,Split=split,E_Duo={**common,'Horizontal':[290,-285,350,510,570,246]},
        E_Duo_V={**common,'Vertical':[360,-299,345,246,597,480]},
        WingTrial={'QuadPass':[395,300,333,95,370,275],'Mk3':gts['Mk3'],
                   'Cassette':gts['Cassette'],'Flash':gts['Flash']})

def tyre_cases():
    for name in ('corners.csv','index.html'):
        assert scan.sha(susp/name)+'  '+name in (susp/'SHA256SUMS').read_text().splitlines()
    data=json.loads((susp/'index.html').read_text().split('const model=',1)[1].split(';\n',1)[0])
    a=next(t for t in data['axles'] if t['w']['axle']=='front')
    radius=a['w']['diameter_mm']/2
    width=a['w']['width_mm']
    cases=scan.read(susp/'corners.csv')
    U,_,V=np.linalg.svd(np.array([t['R'] for t in a['states']]))
    rotations=U@V
    assert np.allclose(np.linalg.det(rotations),1)
    results=[]
    for side,sign in [('front_L',1),('front_R',-1)]:
        rows=[r for r in cases if r['corner']==side]
        hubs=np.array([[float(r['hub_'+k+'_mm']) for k in 'xyz'] for r in rows])
        assert len(hubs)==4941 and np.allclose(hubs,np.array([t['hub'] for t in a['states']])*[1,sign,1],rtol=0,atol=1e-5)
        axes=rotations[:,:,1]*[1,sign,1]
        half=np.sqrt(np.maximum(0,1-axes**2))*radius+np.abs(axes)*width/2
        results.append((side,rows,hubs,half))
    return results

def wheel(b,banks):
    # Exact AABBs of finite cylinders. Box separation is a lower bound.
    out=[]
    for side,rows,hubs,half in banks:
        gaps=np.linalg.norm(np.maximum(0,abs(hubs-b[:3]-b[3:]/2)-half-b[3:]/2),axis=1)
        i=np.argmin(gaps)
        out.append(dict(corner=side,poses=len(rows),min_lower_bound_mm=round(gaps[i],3),
            unseparated=int((gaps<1e-6).sum()),travel_mm=rows[i]['travel_mm'],rack_mm=rows[i]['rack_mm']))
    return out

def check():
    obs=objects()
    options=layouts(obs)
    banks=tyre_cases()
    pairs,summary,tyres,details=[],[],[],[]
    for mode,layout in options.items():
        for name,raw in layout.items():
            b=np.array(raw,float)
            src={'system':mode,'part':name}
            r=assess(b,obs)
            for n in ['Fluid/FuelReference','Engine/Oil0/FrontCooler','Engine/Oil0/Fan','Powertrain/FrontDrive','Exterior/body']:
                if n not in r:r[n]=separation(box(b),obs[n].obj)
            for n,gap in r.items():
                details.append(dict(**src,mesh=n,mesh_gap_mm=round(gap,3)))
            near=min(r,key=r.get)
            wr=wheel(b,banks)
            tyres.extend([dict(**src,**q) for q in wr])
            row=dict(**src,**dict(zip(('x','y','z','dx','dy','dz'),raw)),nearest=near,
                mesh_gap_mm=round(r[near],3),contacts='|'.join(n for n in r if r[n]<1e-6),
                tyre_lower_bound_mm=min(q['min_lower_bound_mm'] for q in wr),**stack(b),verified_gap_mm=None)
            summary.append(row)
            print(mode,name,near,row['mesh_gap_mm'],row['tyre_lower_bound_mm'],row['lower_proxy_mm'],row['upper_proxy_mm'],row['contacts'])
        for n1,n2 in combinations(layout,2):
            a,b=[np.array(layout[n],float) for n in (n1,n2)]
            g=boxgap(a,b)
            assert abs(g-separation(box(a),box(b)))<0.001
            pairs.append(dict(system=mode,first=n1,second=n2,box_gap_mm=round(g,3)))
    csvout('vehicle_pairs.csv',details)
    csvout('layout.csv',summary)
    csvout('module_pairs.csv',pairs)
    csvout('travel.csv',tyres)
    print('Intersections:',[p for p in pairs if p['box_gap_mm']==0])
    print('Mesh count checked by broad phase',len(obs))
if __name__=='__main__':check()
