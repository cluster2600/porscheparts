"""Read the actual exports and compare them with the original replay and support STEP."""
from meshdata import *
from check_mesh import additions
from isaac_smoke import reference_pose
import csv,sys,subprocess
from zipfile import ZipFile
from pxr import UsdPhysics as Ph
sys.path.insert(0,str(old))
import step_check as st
from clash import Surface,compare
def table(file,data):
    with (here/file).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=data[0])
        w.writeheader()
        w.writerows(data)
def solid_list(file):
    return list(st.parts(st.load(file),st.TopAbs_SOLID))
bodies=solid_list(here/'RearStructure.step')
assert len(bodies)==5
audit=[]
for side,tray in zip('LR',[bodies[1],bodies[3]]):
    parts=solid_list(old/'CAD'/('Mount21_'+side+'_study.step'))
    seat=st.contact(tray,parts[2],2)
    assert len(seat)==1 and seat[82]>0
    bores=[f for f in st.surfaces(tray)if f['kind']=='bore' and f['diameter']==9.3]
    assert len(bores)==2
    for label,bolt in zip(['In','Out'],parts[:2]):
        shaft,=[f for f in st.surfaces(bolt) if f['diameter']==8 and f['axis']=='Z']
        hole=next(b for b in bores if abs(shaft['x']-b['x'])<.001)
        offset=st.radial(hole,shaft)
        assert offset<.001 and hole['lo']>=shaft['lo'] and hole['hi']<=shaft['hi']
        audit.append(dict(side=side,bolt=label,model_axis_offset_mm=offset,
            flange_contact_per_side_mm2=seat[82],hole_mm=hole['diameter'],passage_mm=hole['hi']-hole['lo'],
            thread_verified=False,fit_verified=False))
table('seating.csv',audit)
files=['EngineInBody.usdc','EngineInBody.usdz','Cutaway.usda','IsaacInspection.usda','Mounts.usda','RejectedCaseTrial.usdc']
with ZipFile(here/files[1])as z:assert z.read(files[0])==(here/files[0]).read_bytes()
log=[]
for f in files:
    result=subprocess.run(['usdchecker',str(here/f)],capture_output=True,text=True)
    log.append(f+'\n'+result.stdout+result.stderr)
    (here/'usdcheck.log').write_text('\n'.join(log))
    assert result.returncode==0 and 'Success!' in log[-1],f
    stage=Usd.Stage.Open(str(here/f))
    assert not stage.GetCompositionErrors() and G.GetStageMetersPerUnit(stage)==1
    assert G.GetStageUpAxis(stage)=='Z' and stage.GetDefaultPrim().GetName()=='Turbo'
    assert bool(stage.GetPrimAtPath('/Turbo/Engine/RejectedCaseTrial'))==(f==files[-1])
    assert not stage.GetPrimAtPath('/Turbo/RearStructure').GetAttribute('study:verifiedFit').Get()
    for k in evidence['interfaces']:
        p=stage.GetPrimAtPath('/Turbo/Interfaces/'+k)
        assert p.GetAttribute('study:verifiedFit').Get() is False
        for rel in p.GetRelationships():
            if rel.GetName().startswith('study:'):
                assert rel.GetTargets() and all(stage.GetPrimAtPath(x) for x in rel.GetTargets())
    if f in ['Mounts.usda','RejectedCaseTrial.usdc']:
        visible=[p for p in stage.Traverse() if p.IsA(G.Gprim) and G.Imageable(p).ComputeVisibility(0)!='invisible']
        assert len(visible)==(37 if f=='Mounts.usda' else 24)
    if f=='IsaacInspection.usda':
        reference_pose(stage)
        assert not any(a.GetNumTimeSamples() for p in stage.Traverse() for a in p.GetAttributes())
        assert sum(p.HasAPI(Ph.RigidBodyAPI) for p in stage.Traverse())==1
        assert sum(p.HasAPI(Ph.CollisionAPI) for p in stage.Traverse())==3
        assert not any(p.IsA(Ph.Joint)for p in stage.Traverse())
print('All six layers passed, including isolation and frozen Isaac pose.')
s=Usd.Stage.Open(str(here/files[0]))
prior=Usd.Stage.Open(str(source))
def geometry(stage):
    return {str(p.GetPath()) for p in stage.Traverse() if p.IsA(G.Gprim)}
added=geometry(s)-geometry(prior)
assert len(added)==5 and not geometry(prior)-geometry(s)
assert all(p.startswith('/Turbo/RearStructure/')for p in added)
times=set(range(601))
moving=set()
for p in prior.Traverse():
    for a in p.GetAttributes():
        if not a.GetNumTimeSamples():continue
        attr=s.GetAttributeAtPath(a.GetPath())
        assert attr.GetTimeSamples()==a.GetTimeSamples()
        assert all(attr.Get(t)==a.Get(t) for t in a.GetTimeSamples())
        if a.GetName().startswith('xformOp:'):
            moving.add(p.GetPath())
            times.update(a.GetTimeSamples())
assert len(moving)==103 and len(times)==721

def static_check():
    originals=iter(meshes())
    expected=additions()
    newparts={}
    tested=0
    checked=[]
    near=[]
    for k,v,f in meshes(here/files[0]):
        if k in added:
            m=expected[k.split('/')[-1]]
            assert np.array_equal(f,m.faces) and np.max(abs(v-m.vertices))<.001
            newparts[k]=Surface(v,f)
        else:
            name,x,tri=next(originals)
            assert name==k
            if k!='/Turbo/Liner/SectionLip':assert np.array_equal(x,v) and np.array_equal(f,tri),k
            else:assert v[:,2].min()>155.99
    assert next(originals,None) is None and len(newparts)==5
    for k,v,f in meshes(here/files[0]):
        if k in added or k=='/Turbo/Chassis/SupportReferences':continue
        low,high=v.min(0),v.max(0)
        part=None
        for name,shape in newparts.items():
            tested+=1
            if np.linalg.norm(np.maximum(0,np.maximum(shape.lo-high,low-shape.hi)))>8:continue
            if part is None:part=Surface(v,f)
            status,gap,*_=compare(shape,part)
            near.append(dict(part=name,other=k,distance_mm=round(gap,6)))
            if gap<.001:
                assert name.split('/')[-1].startswith('CornerShelf') and k.endswith('Mount21_'+name[-1]+'/CupFlange')
                checked.append((name,k))
    assert len(checked)==2
    table('vehicle.csv',near)
    return tested,len(near)
pairs,tri_tests=static_check()
print('Paired',pairs,'refined',tri_tests)
# Include all transform keys, even the half frames, plus every integer frame.
def varies(path):
    return any(a in moving for a in s.GetPrimAtPath(path).GetPath().GetPrefixes())
def boxes(paths):
    ext=[]
    for path in paths:
        p=s.GetPrimAtPath(path)
        if p.IsA(G.Mesh):
            v=np.array(G.Mesh(p).GetPointsAttr().Get(),dtype=float)
            ext.append([v.min(0),v.max(0)])
        else:
            radius=p.GetAttribute('radius').Get()
            h=np.full(3,radius)
            if p.IsA(G.Cylinder):
                h['XYZ'.index(p.GetAttribute('axis').Get())]=p.GetAttribute('height').Get()/2
            else:assert p.IsA(G.Sphere)
            ext.append([-h,h])
    e=np.array(ext)
    return e.mean(1),(e[:,1]-e[:,0])/2,[s.GetPrimAtPath(x) for x in paths]
def world(desc,t):
    mid,half,prims=desc
    cache=G.XformCache(Usd.TimeCode(t))
    mx=np.array([np.asarray(cache.GetLocalToWorldTransform(p)) for p in prims])
    rot=mx[:,:3,:3]
    return ((mid[:,None,:]@rot)[:,0]+mx[:,3,:3],(half[:,None,:]@np.abs(rot))[:,0])
support=sorted(added)
assert not any(map(varies,support))
mobile=sorted(p for p in geometry(s) if varies(p))
mc,mh=world(boxes(support),0)
obj=boxes(mobile)
nearest=np.full(len(mobile),np.inf)
when=np.zeros(len(mobile))
which=np.zeros(len(mobile),int)
candidates=0
for t in sorted(times):
    c,h=world(obj,t)
    gap=np.maximum(0,np.abs(c[:,None,:]-mc)-h[:,None,:]-mh)
    d=np.linalg.norm(gap,axis=2)*1000
    candidates+=np.count_nonzero(d<.001)
    better=d.min(1)<nearest
    nearest[better]=d.min(1)[better]
    which[better]=d.argmin(1)[better]
    when[better]=t
assert len(mobile)>0 and np.isfinite(nearest).all()
table('motion.csv',[dict(moving_prim=mobile[i],support=support[which[i]],frame=when[i],box_gap_mm=round(nearest[i],6))
                    for i in np.argsort(nearest)])
print('Moving',len(mobile),'times',len(times),'candidates',candidates,'minimum',min(nearest),flush=True)
assert not candidates,'Refine overlapping bounds with triangle tests'
analytic=sorted(k for k in geometry(s) if not s.GetPrimAtPath(k).IsA(G.Mesh))
assert len(analytic)==95
c,h=world(boxes(analytic),0)
analytic_gap=np.linalg.norm(np.maximum(0,np.abs(c[:,None,:]-mc)-h[:,None,:]-mh),axis=2)*1000
assert analytic_gap.min()>.001
# Best possible axial reach independent of assumed transverse placement.
with open(here/'projected.csv') as f: probes=list(csv.DictReader(f))
with open(old/'step_sites.csv')as f: sites=[r for r in csv.DictReader(f) if r['interface']=='bracket_to_engine']
for row in probes:
    side,section=row['test'].split('_')
    x=G.Mesh.Get(s,'/Turbo/Engine/Case'+side+'0/Shell'+side)
    minx=np.min(np.array(x.GetPointsAttr().Get(),float)[:,0])*1000
    assert abs(minx-(-169 if side=='L' else -228))<.001
    bore,=[q for q in sites if (float(q['local_y_mm'])>0)==(side=='L') and (float(q['local_z_mm'])>-120)==(section=='Outer')]
    reach=minx-float(bore['axial_max_mm'])
    row['axial_reach_from_rearmost_shell_mm']=round(reach,3)
    row['remaining_with_15mm_boss_mm']=round(reach-15-float(row['probe_mm']),3)
table('axial_limits.csv',probes)
assert len(probes)==4 and len(solid_list(here/'SupportAndRearStructure.step'))==37
assert len(json.loads((here/'contacts.json').read_text()))==8
assert len(mobile)==183
(here/'validation.json').write_text(json.dumps(dict(files={f:digest(here/f) for f in files}, new_body_meshes=5,step_assembly_contacts=8,
    mount_bolts_checked=len(audit), primitive_bounds_checked=int(analytic_gap.size),mesh_pairs=pairs,triangle_tests=tri_tests,nominal_seat_contacts=2,
    replay_times=len(times),moving_prims=len(mobile),sampled_bounds=len(times)*len(mobile)*5,minimum_moving_box_gap_mm=min(nearest),
    measured_fit=0,interfaces=6,isaac_run=False,load_validation=False),indent=2)+'\n')
