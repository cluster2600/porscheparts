"""Offline read-back of the four 993 study packages. Run with Python assertions enabled."""
import json, csv
import math
import struct
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile, ZIP_STORED
from pxr import Gf, Usd, UsdGeom as G, UsdValidation as V

if not __debug__:
    raise RuntimeError('Assertions required')
BRIEF = json.loads(Path('brief.json').read_text())
RECORDS=json.loads(Path('components.json').read_text())
MODES = ('Standard','GTSleeper','GTAlternative','GTFlatFan')


def unpack_check(name):
    expected = [name+'.usdc'] + ([n+'.usdc' for n in MODES] if name == 'Twins' else [])
    with ZipFile(name+'.usdz') as archive:
        assert archive.namelist() == expected and archive.testzip() is None, name
        for entry in archive.infolist():
            assert entry.compress_type == ZIP_STORED
            archive.fp.seek(entry.header_offset+26)
            lengths = struct.unpack('<HH', archive.fp.read(4))
            assert (entry.header_offset+30+sum(lengths)) % 64 == 0, entry.filename
            assert archive.read(entry) == Path(entry.filename).read_bytes(), entry.filename
    return Usd.Stage.Open(name+'.usdz')


def active(p):
    return bool(p) and p.IsActive() and p.IsDefined()


def check_programme(stage, mode):
    root='/Turbo/GT/Components/'
    gt=mode!='Standard'
    p=stage.GetPrimAtPath('/Turbo/Programme')
    assert len(p.GetChildren())==len(BRIEF)==73
    links={}
    for r in BRIEF:
        q=p.GetChild(r['id'])
        assert q and q.GetAttribute('study:title').Get()==r['title']
        rel=q.GetRelationship('study:inspect')
        if rel:
            path,=rel.GetTargets()
            assert active(stage.GetPrimAtPath(path)),path
            links[r['id']]=str(path)
    if gt:
        rows=[r for r in RECORDS if r['model']==mode]
        assert len(rows)==len({r['id'] for r in rows})==50
        assert sum(r['active'] for r in rows)==49
        for r in rows:
            assert links[r['id']]==root+r['id']
            item=stage.GetPrimAtPath(links[r['id']])
            for key in ('interfaces','behavior','description','unknown','material'):
                assert item.GetAttribute('study:'+key).Get()==r[key] and r[key]
            for key in ('fitVerified','massVerified','simulationQualified'):
                assert item.GetAttribute('study:'+key).Get() is False
            targets=item.GetRelationship('study:parts').GetTargets()
            assert targets and all(active(stage.GetPrimAtPath(t)) for t in targets)
            assert r['paths'] and all(active(stage.GetPrimAtPath(t)) for t in r['paths'])
            assert all(r[k] is None for k in ('verified_mass_kg','verified_mounts','verified_limits'))
        assert stage.GetDefaultPrim().GetAttribute('study:engineeringRelease').Get() is False
        assert stage.GetPrimAtPath('/Turbo/GT/Driveline').GetAttribute('study:releaseBlocked').Get()
        for key in ('DashRPM','DashSpeed'):
            times=G.Xformable(stage.GetPrimAtPath('/Turbo/Cabin/'+key)).GetTimeSamples()
            assert times==list(range(601)),times[:4]
    else:assert not stage.GetPrimAtPath(root[:-1])
    return links

def motion(stage, stroke):
    worst = 0.
    strokes = []
    for i in range(1,7):
        pin, rod = [G.Xformable(stage.GetPrimAtPath('/Turbo/Engine/'+name+str(i)))
                    for name in ('piston','rod')]
        times = pin.GetTimeSamples()
        assert times == rod.GetTimeSamples() == [j*2.5 for j in range(241)]
        positions = []
        for t in times:
            wrist = pin.GetLocalTransformation(t).ExtractTranslation()
            positions.append(wrist[1]*1000)
            crank = rod.GetLocalTransformation(t)
            radius = math.hypot(*list(crank.ExtractTranslation())[1:])*1000
            assert abs(2*radius-stroke) < .001, (i,t,radius)
            miss = (crank.Transform(Gf.Vec3d(0,.127,0))-wrist).GetLength()*1000
            assert miss < .001, (i,t,miss)
            worst = max(worst,miss)
        value = max(positions)-min(positions)
        assert abs(value-stroke) < .001, (i,value)
        strokes.append(value)
    return strokes,worst


def verify(stage, mode, basis, context):
    gt = mode != 'Standard'
    alt=mode=='GTAlternative'
    root = stage.GetDefaultPrim()
    assert root.GetPath() == '/Turbo' and not stage.GetCompositionErrors()
    assert root.GetAttribute('study:configuration').Get() == ('GT Sleeper' if gt else 'Standard Turbo')
    assert G.GetStageMetersPerUnit(stage) == 1 and G.GetStageUpAxis(stage) == 'Z'
    assert (stage.GetStartTimeCode(),stage.GetEndTimeCode(),stage.GetTimeCodesPerSecond(),stage.GetFramesPerSecond()) == (0,600,30,30)
    def prim(k):
        return stage.GetPrimAtPath('/Turbo/'+k)
    assert active(prim('Intake'))==(mode=='GTFlatFan')
    if mode=='GTFlatFan':
        assert len(prim('Intake').GetChildren())==8
        assert not active(prim('Trim/RearSealSlots'))
        assert prim('Intake').GetRelationship('study:coolingFeeds').GetTargets()==['/Turbo/GT/Components/CoolingFan/WindowFeeds']
        assert prim('Intake').GetAttribute('study:airflowVerified').Get() is False
        assert prim('Intake').GetRelationship('study:outlet').GetTargets()==['/Turbo/Engine/Induction0/IntakeTrumpet']
        assert prim('Programme/Glass').GetRelationship('study:inspect').GetTargets()==['/Turbo/Intake']
    for k in ['Engine/AC0','Engine/AC0/ACBody','Engine/Inlet0/Throttle','Engine/Induction0/Runners']:
        assert active(prim(k)) != gt, k
    for k in ['GT/Climate/Core','GT/Components/Climate/Compressor','GT/Components/Battery/LithiumCase','Engine/SleeperInduction','GT/Driveline','Exterior/body/SlickRoof','Cabin/ReclineRelease']:
        assert active(prim(k)) == gt, k
    for k in ('Flywheel0/PrimaryMass','Flywheel0/SecondaryMass','Clutch0/ClutchHub'):
        assert active(prim('Engine/'+k))==(not gt or alt),k
    for k in ('Flywheel0/SingleMass','Clutch0/SprungHub','Clutch0/DamperSpringStudy'):
        assert active(prim('Engine/'+k))==(gt and not alt),k
    if gt:
        axle=prim('Powertrain')
        assert axle.GetAttribute('study:demand:input_Nm').Get()==712
        assert axle.GetAttribute('study:demand:capacity_verified').Get() is False
        assert not axle.HasAttribute('study:demand:verified_capacity_Nm')
        assert prim('Engine/Clutch0').GetAttribute('study:vendorRatingNm').Get()==(1300 if alt else 790)
        assert prim('Engine/Clutch0').GetAttribute('study:capacityVerified').Get() is False
        assert axle.GetAttribute('study:demand:peak_Nm').Get()==890
        assert prim('Engine/Clutch0').GetAttribute('study:studyCandidate').Get()==('SACHS 999764.999944G' if alt else 'FVD11610311')
        drv=prim('GT/Driveline')
        assert len(drv.GetChildren())==10
        for p in drv.GetChildren():
            if p.GetName()=='Cases':continue
            assert p.GetAttribute('study:capacityVerified').Get() is False
            links=p.GetRelationship('study:inspect').GetTargets()
            assert links and all(active(stage.GetPrimAtPath(k)) for k in links)
        scenarios=prim('GT/Driveline/Cases').GetChildren()
        assert len(scenarios)==16
        with open('awd_comparison.csv') as f: rows=list(csv.DictReader(f))
        for case in scenarios:
            tag,T,share=case.GetName().split('_')
            config={'Reference':'G64.51','TallerFirst':'Guard_1_to_4_concept'}[tag]
            group=[r for r in rows if r['input_Nm']==T and r['configuration']==config and float(r['front_fraction'])==int(share[1:])/100]
            assert len(group)==6 and case.GetAttribute('study:input_Nm').Get()==int(T)
            for key in list(group[0])[4:-1]:
                assert list(case.GetAttribute('study:'+key).Get())==[float(r[key]) for r in group]
            for r in group:
                out=float(r['gearbox_out_Nm'])
                assert abs(float(r['front_ring_Nm'])+float(r['rear_ring_Nm'])-31*out/9)<.00001
                assert abs(float(r['coupling_Nm'])-out*float(r['front_fraction']))<.00001
        induction = prim('Engine/SleeperInduction')
        assert induction.GetAttribute('study:downstreamConnectionsVerified').Get() is False
        assert induction.GetAttribute('study:lidClearanceVerified').Get() is False
        assert induction.GetAttribute('study:verifiedFit').Get() is False
        assert prim('GT/Climate').GetAttribute('study:coolingVerified').Get() is False
        meshes = [p for p in Usd.PrimRange(induction) if p.IsA(G.Mesh)]
        assert len(meshes)==(35 if mode=='GTFlatFan' else 36)
        flat=mode=='GTFlatFan'
        for path in ['Engine/Fan0','Engine/Duct0','Engine/Belts0','Engine/Cooler0','Engine/SleeperInduction/Distributor']:
            assert active(prim(path)) != flat
        for path in ['GT/Components/CoolingFan/G3550_P02/RotorAssembly','GT/Components/Alternator/SecondBelt',
                     'GT/Components/CoolingFan/FanGuide','GT/Components/CoolingFan/WindowFeeds',
                     'GT/Components/ChargeCooling/LeftGuide','GT/Components/ChargeCooling/RightGuide',
                     'Engine/Charge0/LeftCold','Engine/Charge0/RightCold','Engine/Wiring0/ChargeProbe']:
            assert active(prim(path)) == flat, path
        assert sum(p.GetName()=='Barrel' for p in meshes) == 6
        assert sum(p.GetName()=='Plenum' for p in meshes) == 2
    shell = prim('Exterior/body')
    assert G.Imageable(shell).ComputeVisibility() == G.Tokens.inherited
    if mode=='GTFlatFan':
        # Exact aperture reconstruction and subset replay run in rear_check.py.
        assert len(shell.GetAttribute('points').Get())==170885
        assert len(shell.GetAttribute('faceVertexCounts').Get())==337643
    else:
        for key in ('points','faceVertexIndices','faceVertexCounts'):
            a = basis.GetPrimAtPath(shell.GetPath()).GetAttribute(key)
            b = shell.GetAttribute(key)
            assert not a.GetNumTimeSamples() and not b.GetNumTimeSamples() and a.Get() == b.Get(), key
    count = 0
    for wheel in ('FrontL','FrontR','RearL','RearR'):
        path = '/Turbo/RunningGear/'+wheel
        a,b = [G.Xformable(s.GetPrimAtPath(path)) for s in (basis,stage)]
        times = a.GetTimeSamples()
        assert times == b.GetTimeSamples() == list(range(601)), path
        for t in times:
            assert a.GetLocalTransformation(t) == b.GetLocalTransformation(t), (path,t)
            assert a.ComputeLocalToWorldTransform(t) == b.ComputeLocalToWorldTransform(t), (path,t)
            count += 1
    assert count == 2404
    links = check_programme(stage,mode)
    strokes,worst = motion(stage,80 if gt else 76.4)
    issues = context.Validate(stage)
    assert not issues, [x.GetMessage() for x in issues[:6]]
    print(stage.GetRootLayer().GetDisplayName(),mode,'OK',count,'wheel poses,',
          len(shell.GetAttribute('points').Get()),'body points,',len(BRIEF),'entries,',len(links),'links,',
          'six wrist strokes %.4f–%.4f mm, max pin error %.2g mm'%(min(strokes),max(strokes),worst))
    return links, {str(p.GetPath()) for p in stage.Traverse() if p.IsA(G.Mesh)}


def run():
    for ext in ['usdc','usdz']:
        name='Standard.'+ext
        assert Path(name).read_bytes()==(Path('../993-turbo-gt-clearance-20270101')/name).read_bytes()
    digest = sha256(Path('../993-turbo-gt-driveline-20270101/Basis.usdc').read_bytes()).hexdigest()
    assert digest == '59f7d8faa05eab86102bde9ae698250db3cc420c0363259404aea8b5ad692fc0'
    basis = Usd.Stage.Open('../993-turbo-gt-driveline-20270101/Basis.usdc')
    validators = V.ValidationRegistry().GetOrLoadAllValidators()
    assert validators
    context = V.ValidationContext(validators)
    print('OpenUSD',Usd.GetVersion(),'validators',len(validators))
    twins = unpack_check('Twins')
    twins.SetEditTarget(twins.GetSessionLayer())
    design = twins.GetDefaultPrim().GetVariantSet('design')
    assert sorted(design.GetVariantNames()) == sorted(MODES)
    assert design.GetVariantSelection() == MODES[0]
    for mode in (*MODES,MODES[0]):
        assert design.SetVariantSelection(mode) and design.GetVariantSelection() == mode
        result = verify(twins,mode,basis,context)
        flat = unpack_check(mode)
        assert not flat.GetDefaultPrim().GetVariantSet('design').GetVariantNames()
        assert verify(flat,mode,basis,context) == result
    assert not twins.GetRootLayer().dirty
    print('Verified archive contents, alignment, design round trip and flattened equivalents.')


if __name__ == '__main__':
    run()
