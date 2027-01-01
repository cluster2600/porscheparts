"""Offline read-back of the three 993 study packages. Run with Python assertions enabled."""
import json
import math
import struct
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile, ZIP_STORED
from pxr import Gf, Usd, UsdGeom as G, UsdValidation as V

if not __debug__:
    raise RuntimeError('Assertions required')
BRIEF = json.loads(Path('brief.json').read_text())
POWERTRAIN = json.loads(Path('powertrain.json').read_text())
MODES = ('Standard', 'GTSleeper')


def unpack_check(name):
    expected = [name+'.usdc'] + (['Basis.usdc'] if name == 'Twins' else [])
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


def check_programme(stage, gt):
    items = {p.GetName():p for p in stage.GetPrimAtPath('/Turbo/Programme').GetChildren()}
    assert len(items) == len(BRIEF) == 73 and set(items) == {r['id'] for r in BRIEF}
    links = {}
    for row in BRIEF:
        key = row['id']
        item = items[key]
        fields = dict(group='group', title='title', source='source', brief='sleeper' if gt else 'stock')
        if gt and row['group'] not in ('Constraints','Precedents','Body process','Release'):
            assert item.GetAttribute('study:representation').Get(),key
        else:
            assert not item.HasAttribute('study:representation')
        if gt:
            fields.update(gate='check', status='status')
        else:
            assert not item.HasAttribute('study:gate') and not item.HasAttribute('study:status')
        for field, column in fields.items():
            assert item.GetAttribute('study:'+field).Get() == row[column], (key, field)
        rel = item.GetRelationship('study:inspect')
        if not rel:
            assert row['group'] in ('Precedents','Release'), key
            continue
        target, = rel.GetTargets()
        assert str(target).startswith('/Turbo/') and active(stage.GetPrimAtPath(target)), (key, target)
        links[key] = str(target)
    assert links['Climate'] == ('/Turbo/GT/Climate' if gt else '/Turbo/Engine/AC0')
    assert links['Throttles'] == '/Turbo/Engine/'+('SleeperInduction' if gt else 'Inlet0')
    assert links['Plenums'] == '/Turbo/Engine/'+('SleeperInduction' if gt else 'Induction0')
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
    gt = mode == 'GTSleeper'
    root = stage.GetDefaultPrim()
    assert root.GetPath() == '/Turbo' and not stage.GetCompositionErrors()
    assert root.GetAttribute('study:configuration').Get() == ('GT Sleeper' if gt else 'Standard Turbo')
    assert G.GetStageMetersPerUnit(stage) == 1 and G.GetStageUpAxis(stage) == 'Z'
    assert (stage.GetStartTimeCode(),stage.GetEndTimeCode(),stage.GetTimeCodesPerSecond(),stage.GetFramesPerSecond()) == (0,600,30,30)
    def prim(k):
        return stage.GetPrimAtPath('/Turbo/'+k)
    assert not active(prim('Intake'))
    for k in ['Engine/AC0','Engine/AC0/ACBody','Engine/Inlet0/Throttle','Engine/Induction0/Runners',
              'Engine/Flywheel0/PrimaryMass','Engine/Flywheel0/SecondaryMass','Engine/Clutch0/ClutchHub']:
        assert active(prim(k)) != gt, k
    for k in ['GT/Climate/Core','GT/Climate/Cassette','Engine/SleeperInduction','Engine/Clutch0/SprungHub',
              'Engine/Flywheel0/SingleMass','Exterior/body/SlickRoof','Cabin/ReclineRelease']:
        assert active(prim(k)) == gt, k
    if gt:
        axle=prim('Powertrain')
        assert axle.GetAttribute('study:demand:input_Nm').Get()==712
        assert axle.GetAttribute('study:demand:capacity_verified').Get() is False
        assert not axle.HasAttribute('study:demand:verified_capacity_Nm')
        assert prim('Engine/Clutch0').GetAttribute('study:vendorRatingNm').Get()==790
        assert prim('Engine/Clutch0').GetAttribute('study:capacityVerified').Get() is False
        induction = prim('Engine/SleeperInduction')
        assert induction.GetAttribute('study:downstreamConnectionsVerified').Get() is False
        assert induction.GetAttribute('study:lidClearanceVerified').Get() is False
        assert induction.GetAttribute('study:verifiedFit').Get() is False
        assert prim('GT/Climate').GetAttribute('study:coolingVerified').Get() is False
        meshes = [p for p in Usd.PrimRange(induction) if p.IsA(G.Mesh)]
        assert len(meshes) == POWERTRAIN['meshes']
        assert sum(p.GetName()=='Barrel' for p in meshes) == 6
        assert sum(p.GetName()=='Plenum' for p in meshes) == 2
    shell = prim('Exterior/body')
    assert G.Imageable(shell).ComputeVisibility() == G.Tokens.inherited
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
    links = check_programme(stage,gt)
    strokes,worst = motion(stage,80 if gt else 76.4)
    issues = context.Validate(stage)
    assert not issues, [x.GetMessage() for x in issues[:6]]
    print(stage.GetRootLayer().GetDisplayName(),mode,'OK',count,'wheel poses,',
          len(shell.GetAttribute('points').Get()),'body points,',len(BRIEF),'entries,',len(links),'links,',
          'six wrist strokes %.4f–%.4f mm, max pin error %.2g mm'%(min(strokes),max(strokes),worst))
    return links, {str(p.GetPath()) for p in stage.Traverse() if p.IsA(G.Mesh)}


def run():
    digest = sha256(Path('Basis.usdc').read_bytes()).hexdigest()
    assert digest == POWERTRAIN['source_sha256'] == '59f7d8faa05eab86102bde9ae698250db3cc420c0363259404aea8b5ad692fc0'
    basis = Usd.Stage.Open('Basis.usdc')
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
