"""Check reloaded archives against the field tables and initial vehicle."""
import csv, hashlib, json
from pathlib import Path
from zipfile import ZipFile
from pxr import Usd, UsdGeom as G, UsdValidation as V

def rows(f):
    with open(f,newline='') as fp:return list(csv.DictReader(fp))
def sha(p):
    with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def visible(s,path):
    return G.Imageable(s.GetPrimAtPath('/Turbo/'+path)).ComputeVisibility()!='invisible'
def verify():
    for file in ['Vehicle.usdz','Frunk.usdz']:
        with ZipFile(file) as z:
            assert z.testzip() is None
            for entry in z.namelist():
                assert Path(entry).name==entry and hashlib.sha256(z.read(entry)).hexdigest()==sha(entry)
    origin='../993-turbo-receivers-20261230/EngineInBody.usdc'
    assert sha('Base.usdc')==sha(origin)==json.loads(Path('audit.json').read_text())['car_sha256']
    base=Usd.Stage.Open(origin)
    reg=V.ValidationRegistry()
    validators=reg.GetOrLoadAllValidators()
    ctx=V.ValidationContext(validators)
    print('OpenUSD',Usd.GetVersion(),'validators',len(validators))
    perf=json.loads(Path('performance.json').read_text())
    revised=rows('revision.csv')
    initial=[r for r in rows('layout.csv') if r['system'].startswith('E_Duo')]
    for file in ['Vehicle.usda','Vehicle.usdz','Frunk.usdz']:
        s=Usd.Stage.Open(file)
        assert s and not s.GetCompositionErrors()
        assert G.GetStageMetersPerUnit(s)==1 and G.GetStageUpAxis(s)=='Z'
        assert (s.GetStartTimeCode(),s.GetEndTimeCode(),s.GetTimeCodesPerSecond())==(0,600,30)
        p=s.GetDefaultPrim()
        assert str(p.GetPath())=='/Turbo'
        flat=file=='Frunk.usdz'
        if not flat:
            hvac=p.GetVariantSet('frunkHVAC')
            view=p.GetVariantSet('view')
            assert hvac.GetVariantSelection()=='GTS' and view.GetVariantSelection()=='WholeCar'
            assert set(hvac.GetVariantNames())=={'Factory','GTS','Split','E_Duo','E_Duo_V'}
            s.SetEditTarget(s.GetSessionLayer())
            for setting in ['Inspection','WholeCar']:
                view.SetVariantSelection(setting)
                assert visible(s,'Exterior/body')==(setting=='WholeCar')
        else:assert not visible(s,'Exterior/body')
        for mode in (['GTS'] if flat else hvac.GetVariantNames()):
            if not flat:hvac.SetVariantSelection(mode)
            assert not s.GetCompositionErrors()
            assert visible(s,'Loom/LeftLamps')==(mode not in ('GTS','Split'))
            for k in ('Engine/Heating0/AuxBlower','Engine/SupportStudy','Intake','RearStructure','RunningGear'):
                assert s.GetPrimAtPath('/Turbo/'+k)
            q=s.GetPrimAtPath('/Turbo/FrunkStudy')
            if mode=='Factory':
                assert not q
                assert {a.GetPath() for a in s.Traverse() if a.IsA(G.Mesh)}=={a.GetPath() for a in base.Traverse() if a.IsA(G.Mesh)}
            else:
                assert q.GetAttribute('study:verifiedFit').Get()==False
                data=perf['E_Duo' if mode=='E_Duo_V' else mode]
                for climate in data:
                    for k,value in data[climate].items():
                        assert q.GetAttribute('scenario:'+climate+':'+k).Get()==value
                for r in revised+initial:
                    if r['system']!=mode:continue
                    mesh=G.Mesh.Get(s,'/Turbo/FrunkStudy/'+r['part'])
                    assert mesh and visible(s,'FrunkStudy/'+r['part'])
                    vertices=mesh.GetPointsAttr().Get()
                    for i,k in enumerate('xyz'):
                        coords=[1000*v[i] for v in vertices]
                        assert abs(min(coords)-float(r[k]))<.001
                        assert abs(max(coords)-min(coords)-float(r['d'+k]))<.001
                if mode in ('GTS','Split'):
                    trial=s.GetPrimAtPath('/Turbo/FrunkStudy/LampGuide')
                    assert [list(v) for v in trial.GetAttribute('study:pathMM').Get()]==json.loads(Path('corridor.json').read_text())['trial']
                    for trialbox in rows('air_boxes.csv'):
                        if trialbox['system']==mode and trialbox['part'].endswith('25_inset25'):
                            a=s.GetPrimAtPath('/Turbo/FrunkStudy/AirTrial/'+trialbox['part'])
                            bounds=G.BBoxCache(0,['guide']).ComputeWorldBound(a).ComputeAlignedRange()
                            for j,k in enumerate('xyz'):
                                assert abs(bounds.GetMin()[j]*1000-float(trialbox[k]))<.001
                                assert abs(bounds.GetSize()[j]*1000-float(trialbox['d'+k]))<.001
            issues=ctx.Validate(s)
            assert not issues,[x.GetMessage() for x in issues[:4]]
            print(file,mode,'OK')
        for side in ['FrontL','FrontR']:
            key='/Turbo/RunningGear/'+side
            a,b=map(lambda t:G.Xformable(t.GetPrimAtPath(key)),[base,s])
            assert len(a.GetTimeSamples())==601 and a.GetTimeSamples()==b.GetTimeSamples()
            assert all(a.GetLocalTransformation(t)==b.GetLocalTransformation(t) for t in a.GetTimeSamples())
    d=rows('wheel_detail.csv')
    assert all(int(r['states'])==4941 and not int(r['contact_poses']) for r in d if r['stage']=='revised')
    assert len(rows('performance.csv'))==126 and len(rows('performance_transient.csv'))==90
    assert not any(r['verified_gap_mm'] for r in revised)
    assert all(float(r['stress_92_mm'])>0 for r in revised if r['system']=='GTS')
    assert any(float(r['stress_92_mm'])==0 for r in revised if r['system']=='Split')
    assert any('LampGuide' in r['contacts'] for r in rows('air_space.csv') if r['system']=='GTS')
    assert all(float(r['gap_mm'])>0 for r in rows('revision_pairs.csv'))
    spare=rows('spare.csv')
    assert sum(int(r['available_heights'])>0 for r in spare if r['system']=='empty_bay')==1951
    assert not any(int(r['available_heights']) for r in spare if r['system']!='empty_bay')
    assert len(spare)==3*27*83
    assert all(int(r['contact_poses'])==0 for r in d if r['stage']=='air' and r['part'].endswith('25_inset25'))
    print('Animations, scenario outputs, visible layers, bounds, hashes and trial rejections verified.')
if __name__=='__main__':verify()
