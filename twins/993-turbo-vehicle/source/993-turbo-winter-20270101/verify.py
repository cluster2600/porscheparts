"""Re-open both packages, replay each wheel, and verify the negative findings too."""
import json
from pathlib import Path
from zipfile import ZipFile
from hashlib import sha256,file_digest
import csv
from pxr import Usd,UsdGeom as G,UsdValidation as V
def rows(path):
    with open(path,newline='') as file:return list(csv.DictReader(file))
def sha(path):
    with open(path,'rb') as file:return file_digest(file,'sha256').hexdigest()

origin='../993-turbo-receivers-20261230/EngineInBody.usdc'
assert sha('Base.usdc')==sha(origin)==json.loads(Path('drive.json').read_text())['input_sha256']['Base.usdc']
for name in ['Vehicle.usdz','Frunk.usdz']:
    with ZipFile(name) as z:
        assert z.testzip() is None
        for n in z.namelist():assert Path(n).name==n and sha256(z.read(n)).hexdigest()==sha(n)
base=Usd.Stage.Open(origin)
reg=V.ValidationRegistry()
validators=reg.GetOrLoadAllValidators()
ctx=V.ValidationContext(validators)
print('OpenUSD',Usd.GetVersion(),'validators',len(validators))
for name in ['Vehicle.usdc','Vehicle.usdz','Frunk.usdz']:
    stage=Usd.Stage.Open(name)
    stage.SetEditTarget(stage.GetSessionLayer())
    root=stage.GetDefaultPrim()
    def prim(path):return stage.GetPrimAtPath('/Turbo/'+path)
    def visible(path):return G.Imageable(prim(path)).ComputeVisibility()!='invisible'
    assert root.GetPath()=='/Turbo' and G.GetStageMetersPerUnit(stage)==1 and G.GetStageUpAxis(stage)=='Z'
    assert (stage.GetStartTimeCode(),stage.GetEndTimeCode(),stage.GetTimeCodesPerSecond())==(0,600,30)
    flat=name=='Frunk.usdz'
    if not flat:
        view=root.GetVariantSet('view')
        assert view.GetVariantSelection()=='WholeCar'
        for mode in ('Inspection','WholeCar'):
            view.SetVariantSelection(mode)
            assert visible('Exterior/body')==(mode=='WholeCar')
        hvac=root.GetVariantSet('frunkHVAC')
        assert hvac.GetVariantSelection()=='GTS240Winter'
        assert set(hvac.GetVariantNames())=={'Factory','GTS','GTS240','GTS240Winter','Split','E_Duo','E_Duo_V'}
    else:assert not visible('Exterior/body')
    for mode in (['GTS240Winter'] if flat else sorted(hvac.GetVariantNames())+['GTS240Winter']):
        if not flat:assert hvac.SetVariantSelection(mode)
        active=mode in ('GTS240','GTS240Winter')
        revised=mode=='GTS240Winter'
        assert bool(prim('FrunkStudy/DischargeSeal'))==revised
        orig=G.Mesh.Get(base,'/Turbo/Exterior/body')
        shell=G.Mesh(prim('Exterior/body'))
        assert (len(shell.GetFaceVertexIndicesAttr().Get())!=len(orig.GetFaceVertexIndicesAttr().Get()))==revised
        assert not stage.GetCompositionErrors()
        assert bool(prim('Engine/AC0/ACBody'))!=active
        assert bool(prim('Drive240'))==active
        assert bool(prim('FrunkStudy/Discharge'))==active
        assert visible('Loom/LeftLamps')==(mode not in ('GTS','GTS240','GTS240Winter','Split'))
        assert visible('Engine/Heating0/AuxBlower')
        assert (G.Imageable(prim('Engine/Belts0/AccessoryLoops')).ComputePurpose()=='guide')==active
        if mode=='Factory':
            assert not prim('FrunkStudy')
            assert {p.GetPath() for p in stage.Traverse() if p.IsA(G.Mesh)}=={p.GetPath() for p in base.Traverse() if p.IsA(G.Mesh)}
        if revised:
            assert prim('FrunkStudy').GetAttribute('scenario:heatedGlass:glass_min_A').Get()==39
            assert prim('Drive240').GetAttribute('study:verifiedAlignment').Get()==False
            for k in ('Supply','Discharge'):
                assert not prim('FrunkStudy/'+k).GetAttribute('study:donorConflict').Get()
                assert prim('FrunkStudy/'+k).GetAttribute('study:donorSweepBoundMM').Get()>0
            assert prim('FrunkStudy').GetAttribute('scenario:coldStart:loaded:assisted:both_s').Get()==843
            assert prim('FrunkStudy').GetAttribute('scenario:coldStart:loaded:base:target_met').Get()==False
            assert prim('Drive240').GetAttribute('study:verifiedAlignment').Get()==False
            alt=prim('Engine/Generator0/AlternatorBody')
            assert alt.GetAttribute('study:ratedA').Get()==240
            q=prim('FrunkStudy')
            assert q.GetRelationship('study:supply').GetTargets()==[alt.GetPath()]
            assert q.GetAttribute('study:verifiedFit').Get()==False
            assert q.GetAttribute('scenario:winter:VA15:reference:idle:minus12C:clearWithinHour').Get()==False
            assert q.GetAttribute('scenario:winter:VA11:reference:idle:minus5C:clearSeconds').Get()==928
            assert q.GetAttribute('scenario:VA11:output100:other60:heat:pump_ceiling_A').Get()==20
            assert q.GetAttribute('scenario:winter:VA15:reference:idle:minus5C:clearSeconds').Get()==1041
            assert q.GetAttribute('scenario:winter:VA15:reference:loaded_idle:minus5C:clearWithinHour').Get()==False
            assert q.GetAttribute('scenario:VA15:output100:other60:heat:pump_ceiling_A').Get()==16
            assert q.GetAttribute('scenario:VA15:air_m3h').Get()>q.GetAttribute('scenario:targetFlowM3h').Get()>q.GetAttribute('scenario:VA11:air_m3h').Get()
            assert visible('FrunkStudy/VA15') and visible('FrunkStudy/Core')
            for r in rows('layout_mm.csv'):
                mesh=G.Mesh(prim('FrunkStudy/'+r['item']))
                bounds=G.BBoxCache(0,['default','guide']).ComputeWorldBound(mesh.GetPrim()).ComputeAlignedRange()
                for i,k in enumerate('xyz'):
                    assert abs(bounds.GetMin()[i]*1000-float(r[k]))<.001
                    assert abs(bounds.GetSize()[i]*1000-float(r['d'+k]))<.001
            for r in rows('volumes.csv'):
                mesh=G.Mesh(prim('FrunkStudy/'+r['component']))
                assert len(mesh.GetFaceVertexCountsAttr().Get())==int(r['triangles'])
                assert not mesh.GetPrim().GetAttribute('study:donorConflict').Get()
        issues=ctx.Validate(stage)
        assert not issues,[x.GetMessage() for x in issues[:6]]
        print(name,mode,'OK')
    for side in ['FrontL','FrontR','RearL','RearR']:
        path='/Turbo/RunningGear/'+side
        a,b=[G.Xformable(s.GetPrimAtPath(path)) for s in (base,stage)]
        assert len(a.GetTimeSamples())==601 and b.GetTimeSamples()==a.GetTimeSamples()
        assert all(a.GetLocalTransformation(t)==b.GetLocalTransformation(t) for t in a.GetTimeSamples())
travel=rows('travel.csv')
assert len(travel)==18 and all(int(r['states'])==4941 and not int(r['hits']) for r in travel)
assert min(float(r['gap_mm']) for r in travel)>35
assert all(float(r['gap_mm'])>0 for r in rows('duct_pairs.csv') if r['obstacle']!='QuadPass')
assert sorted((r['item'],r['other']) for r in rows('assembly.csv') if float(r['gap_mm'])==0)==[('Discharge','QuadPass'),('QuadPass','Supply')]
donor=[r for r in rows('donor.csv') if r['item'] in ('Supply','Discharge')]
assert len(donor)==22 and all(r['intersection']=='False' and not r['verified_993'] for r in donor)
assert len(rows('defrost_cases.csv'))==81 and len(rows('coupled_defrost.csv'))==432 and len(rows('loads.csv'))==480
print('All four 601-sample wheel histories, fit limits, case counts and archive checks passed.')
targets=rows('idle_targets.csv')
assert len(targets)==16
assert [t['required_60A_base_A'] for t in targets if t['screen_share']=='0.45' and t['air_drop_K']=='10']==['121','144','154','']
print('Whole-amp 20 minute target checks passed.')
assert len(rows('offset_bounds.csv'))==8 and all(float(r['continuous_lower_mm'])>0 for r in rows('offset_bounds.csv'))
assert len(rows('ports.csv'))==2
assert all(float(r['gap_mm'])>0 for r in rows('join_gaps.csv'))
assert len(rows('winter_cases.csv'))==50 and len(rows('glass_cases.csv'))==40
assert json.loads(Path('drive.json').read_text())['retrofit']['installed_alignment_verified'] is False
