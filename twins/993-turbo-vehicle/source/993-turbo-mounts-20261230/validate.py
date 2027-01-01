"""Read back final CAD reports and SI stages. Distances here only test the display model."""
from basis import here, rows, table, save, sha, study, contract
from pxr import Usd, UsdGeom as G, UsdPhysics as Ph
from isaac_smoke import reference_pose
from zipfile import ZipFile
from pathlib import Path
import numpy as np
import json, os, subprocess

os.chdir(here)
def read(file):
    return json.loads(Path(file).read_text())
ev=read('evidence.json')
for f in (contract,study/'Vehicle.usdc',study/'mounts.csv'):
    assert ev['sha256'][f.name]==sha(f)
oc=read('step_status.json')
for f in Path('CAD').glob('*.step'):
    assert oc['files_sha256'][f.name]==sha(f)
assert oc['solids']==32 and oc['pairs']==496 and not oc['positive_volume']
for name in ('EngineInBody','SupportStudy'):
    with ZipFile(name+'.usdz') as z:
        assert z.namelist()==[name+'.usdc'] and z.read(name+'.usdc')==Path(name+'.usdc').read_bytes()

layers=['Assembly.usda','SupportStudy.usdc','SupportStudy.usdz','EngineInBody.usdc','EngineInBody.usdz','Cutaway.usda','IsaacInspection.usda']
log=[]
for f in layers:
    proc=subprocess.run(['usdchecker',f],capture_output=True,text=True)
    log.append(f+'\n'+proc.stdout+proc.stderr)
    Path('usdchecker.log').write_text('\n'.join(log))
    assert proc.returncode==0 and 'Success!' in proc.stdout+proc.stderr,f
    layer=Usd.Stage.Open(f)
    scale=.001 if f.startswith(('Assembly','Support')) else 1.
    assert G.GetStageMetersPerUnit(layer)==scale and G.GetStageUpAxis(layer)=='Z'
    assert layer.GetDefaultPrim().GetName()==('SupportStudy' if f.startswith('Support') else 'Turbo')
    if scale==1:
        assert Ph.GetStageKilogramsPerUnit(layer)==1.
        assert not layer.GetDefaultPrim().GetAttribute('study:physicalAcceptance').Get()
        for key in ('Exterior/body','Trim/Coachlines','Chassis/SupportReferences','Engine/Tin0/EndPanels','Engine/SupportStudy/Carrier17/FoldedCrossmember'):
            hidden=f=='Cutaway.usda' and 'SupportStudy' not in key
            visible=G.Imageable(layer.GetPrimAtPath('/Turbo/'+key)).ComputeVisibility(0)
            assert visible==('invisible' if hidden else 'inherited'),(f,key,visible)
        prior=layer.GetPrimAtPath('/Turbo/Engine/Carrier0')
        assert not prior or not prior.IsActive()
        for k,rec in ev['interfaces'].items():
            p=layer.GetPrimAtPath('/Turbo/Interfaces/'+k)
            assert p and p.GetAttribute('study:verifiedFit').Get() is False
            assert p.GetAttribute('study:sites').Get()==str(rec['attachment_sites'] or 'unknown')
            for tag in ('sideA','sideB'):
                targets=p.GetRelationship('study:'+tag).GetTargets()
                assert targets and all(layer.GetPrimAtPath(t).IsActive() for t in targets)
    print('OK',f,flush=True)
xyz,quat=reference_pose(layer)
origin=np.asarray(ev['engine_study_translation_mm'])
assert np.allclose(xyz*1000,origin,atol=1e-6,rtol=0)
assert sum(p.HasAPI(Ph.CollisionAPI) for p in layer.Traverse())==3
assert sum(p.HasAPI(Ph.RigidBodyAPI) for p in layer.Traverse())==1
assert not any(p.IsA(Ph.Joint) for p in layer.Traverse())
assert not any(a.GetNumTimeSamples() for p in layer.Traverse() for a in p.GetAttributes())

s=Usd.Stage.Open('EngineInBody.usdc')
mm=Usd.Stage.Open('Assembly.usda')
old=Usd.Stage.Open(str(study/'Vehicle.usdc'))
base='/Turbo/Engine/SupportStudy'
def geometry(stage):
    return {str(p.GetPath()) for p in stage.Traverse() if p.IsA(G.Gprim)}
replaced={p for p in geometry(old) if p.startswith('/Turbo/Engine/Carrier0/')}
added={p for p in geometry(s) if p.startswith(base+'/')}
assert len(replaced)==8 and len(added)==32
assert geometry(s)==geometry(mm)==(geometry(old)-replaced)|added
assert s.GetStartTimeCode()==0 and s.GetEndTimeCode()==600 and s.GetTimeCodesPerSecond()==30
assert not any(p.HasAPI(Ph.RigidBodyAPI) for p in s.Traverse())
def close(a,b,tol=1e-6):
    if not np.allclose(a,b,atol=tol,rtol=0):
        raise ValueError((str(p.GetPath()),np.max(abs(np.asarray(a)-np.asarray(b)))))
moving=set()
times=set(range(601))
sample_count=0
for p in s.Traverse():
    src=mm.GetPrimAtPath(p.GetPath())
    for attr in p.GetAttributes():
        key=attr.GetName()
        if not attr.HasAuthoredValueOpinion():continue
        if key in ('extent','points','height','radius') or key.startswith('xformOp:translate'):
            close(np.array(attr.Get())*1000,np.array(src.GetAttribute(key).Get()),.001)
        samples=attr.GetTimeSamples()
        if key=='xformOp:transform' or samples:
            before=src.GetAttribute(key)
            assert samples==before.GetTimeSamples()
            sample_count+=len(samples)
            if samples and key=='xformOp:transform':
                moving.add(p.GetPath())
                times.update(samples)
            for t in samples or [Usd.TimeCode.Default()]:
                m=np.array(attr.Get(t))
                if key=='xformOp:transform':m[3,:3]*=1000
                close(m,before.Get(t))
print('Preserved replay samples',sample_count,flush=True)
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

# Compare independent STEP readback to placed USD. P22 equivalence is unproven.
clash=rows(here/'clash-export.csv')
assert all(r['status']=='gap' for r in clash)
shell={k:next(float(r['surface_gap_mm']) for r in clash if r['study']=='Bracket18__SteppedPlate' and r['vehicle'].endswith('/Case'+k+'0/Shell'+k)) for k in 'LR'}
sites=rows(here/'step_sites.csv')
checks=rows(here/'step_interfaces.csv')
parts=rows(here/'pdf-interfaces.csv')
assert len(checks)==6 and {r['interface'] for r in checks}==set(ev['interfaces'])
notes={'bracket_to_engine':f"Case shell gaps L {shell['L']:.3f} mm and R {shell['R']:.3f} mm. Missing receivers. These are nearest surfaces, not stud lengths.",
       'bracket_to_carrier':'Four coaxial bolt stacks in the model. No proven retention or tightening data.'}
residuals={}
cache=G.XformCache(0)
for side,word in [('L','left'),('R','right')]:
    def datum(key):
        p=s.GetPrimAtPath('/Turbo/BodyDatums/'+key+side)
        assert p.GetAttribute('study:verified').Get() is False
        return np.array(cache.GetLocalToWorldTransform(p).ExtractTranslation())*1000
    p16,p22=datum('P16'),datum('P22')
    k=word+'_mount_to_body'
    for which_hole in ('In','Out'):
        site=next(x for x in sites if x['interface']==k and x['feature'].startswith('M8 '+which_hole))
        axis=np.array([float(site['local_'+i+'_mm']) for i in 'xy'])+origin[:2]
        path=base+'/Mount21_'+side+'/M8x40_'+which_hole
        close(axis,mc[support.index(path),:2]*1000,.001)
        if which_hole=='In':residuals[side]=float(np.linalg.norm(axis-p22[:2]))
    stud=mc[support.index(base+'/Mount21_'+side+'/StudAndFoot')]*1000
    close(stud[:2],p16[:2],.001)
    flange=base+'/Mount21_'+side+'/CupFlange'
    f=G.Mesh.Get(s,flange)
    transform=np.array(cache.GetLocalToWorldTransform(f.GetPrim()))
    points=(np.array(f.GetPointsAttr().Get(),float)@transform[:3,:3]+transform[3,:3])*1000
    ears=points[np.linalg.norm(points[:,:2]-stud[:2],axis=1)>45]
    close(ears[:,2].min(),p16[2],.001)
    close(ears[:,2].max()-ears[:,2].min(),7,.001)
    notes[k]=f"P16 centre and flange Z imposed. Inner M8 to provisional P22 in XY {residuals[side]:.3f} mm if corresponding. No body seat."
    notes['carrier_to_'+word+'_mount']='Matched shoulder and key in the model. Loaded height and compliance unknown.'
for r in checks:
    k=r['interface']
    pet=next(v for v in parts if v['interface']==k)
    assert r['independent_fit_verified']=='False' and pet['geometry_verified']=='no'
    r.update(vehicle_check=notes[k],source=pet['source_pages'],evidence_needed=pet['independent_limit'])
table('InterfaceReview.csv',checks)
summary=dict(usd_version=list(Usd.GetVersion()),checked_files={f:sha(here/f) for f in layers},
             physical_fit_verified=0,interfaces_checked=len(checks),prior_support_prims_removed=len(replaced),
             new_support_meshes=len(added),vehicle_render_prims=len(geometry(s)),transform_tracks=len(moving),
             samples_checked=sample_count,replay_times=len(times),moving_geometry=len(mobile),moving_pairs_tested=len(times)*len(mobile)*len(support),
             moving_bounds_candidates=int(candidates),min_moving_bounds_gap_mm=float(min(nearest)),
             min_screened_static_mesh_gap_mm=min(float(x['surface_gap_mm']) for x in clash),
             static_triangle_tests=len(clash),plate_to_case_shell_mm=shell,conditional_inner_bolt_to_P22_xy_mm=residuals,
             isaac_runtime_tested=False,mount_load_tested=False)
save('verification.json',summary)
print('Six interfaces assessed, no independent physical fit established.')
