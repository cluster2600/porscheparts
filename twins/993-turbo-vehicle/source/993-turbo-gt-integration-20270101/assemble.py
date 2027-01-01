"""Build three independent GT compositions and the unmodified stock car."""
from build import *
import shutil,hashlib
from pxr import UsdShade
import engine, drive, electrical, shell
NAMES=['Standard','GTSleeper','GTAlternative','GTFlatFan']
def pack(name,extra=()):
    with Sdf.ZipFileWriter.CreateNew(name+'.usdz') as z:
        for path in [name+'.usdc',*extra]:z.AddFile(path,path)
def gt(alt,model):
    s=source()
    b=Builder(s,alt)
    docs={}
    for mod in (engine,drive,shell,electrical):
        before=set(b.records)
        mod.install(b)
        for key in set(b.records)-before:docs[key]=mod.__name__+'.md'
    if model=='GTFlatFan':
        import flat_fan, flat_alternator, flat_charge, rear_intake, quarter_cut, grille_cut
        flat_fan.install(b)
        flat_alternator.install(b)
        flat_charge.install(b)
        quarter_cut.install(b)
        grille_cut.install(b)
        rear_intake.install(b)
        docs['Quarters']='rear_intake.md'
        docs.update(CoolingFan='flat_fan.md',Heater='flat_fan.md',Alternator='flat_alternator.md',
                    ChargeCooling='flat_charge.md',Plenums='flat_charge.md')
    assert set(b.records)==set(b.links)==set(ITEMS),(set(ITEMS)-set(b.records),set(ITEMS)-set(b.links))
    c=s.GetPrimAtPath('/Turbo/Engine/Clutch0')
    d=s.GetPrimAtPath('/Turbo/GT/Driveline')
    if not alt:
        attr(c,'studyCandidate','FVD11610311')
        attr(c,'vendorRatingNm',790.)
        c.GetAttribute('study:catalogueSpline').Block()
        attr(d,'briefDeviation','Lightweight single-mass trial with sprung disc. 890 Nm exceeds the listing by 100 Nm.')
        attr(d,'qualification','Load cases only. No verified capacity. Sprung clutch falls short at peak.')
        for key in ['Flywheel','Clutch']:
            node=s.GetPrimAtPath(str(d.GetPath())+'/'+key)
            attr(node,'option',b.records[key]['description'])
            attr(node,'check',b.records[key]['unknown'])
        disc=s.GetPrimAtPath('/Turbo/Engine/Clutch0/DrivenDisc')
        finish(s,disc,'SprungLiningTrial','6c6863')
    else:
        attr(d,'briefDeviation','Alternative dual-mass and rigid disc trial. Open case intersections.')
    attr(s.GetDefaultPrim(),'designStudy',model)
    attr(s.GetDefaultPrim(),'replay','Kinematics, suspension and instrument test signals are independent of road speed. No common time or dynamic qualification.')
    attr(s.GetDefaultPrim(),'donorMassVerified',False)
    attr(s.GetDefaultPrim(),'engineeringRelease',False)
    for k,name in [('Steering','Engine/Assist0'),('Starter','Engine/Starter0'),('ECU','Engine/DME0')]:
        attr(s.GetPrimAtPath('/Turbo/'+name),'supersededBy',ROOT+'/'+k)
    data=[]
    for key,old in ITEMS.items():
        info=b.records[key]
        p=G.Scope.Define(s,ROOT+'/'+key).GetPrim()
        active=not (key=='Wheels' and alt or key=='MagnesiumWheels' and not alt)
        for a,val in dict(**info,report=docs[key],activeOption=active,fitVerified=False,massVerified=False,simulationQualified=False).items():attr(p,a,val)
        targets=b.links[key]
        assert len(targets)>0
        shapes=set()
        for path in targets:
            q=s.GetPrimAtPath(path)
            assert q and q.IsActive() and q.IsDefined(),(key,path)
            for mesh in Usd.PrimRange(q):
                if any(mesh.IsA(t) for t in [G.Mesh,G.Sphere,G.Cylinder]):
                    shapes.add(str(mesh.GetPath()))
        assert shapes,key
        assert p.CreateRelationship('study:parts').SetTargets(targets)
        item=s.GetPrimAtPath('/Turbo/Programme/'+key)
        assert item.GetRelationship('study:inspect').SetTargets([p.GetPath()])
        label='Study assembly' if active else 'Other build only'
        for a,val in dict(brief=info['description'],representation=label,gate=info['unknown'],status='Unverified').items():attr(item,a,val)
        data.append(dict(id=key,model=model,active=active,label=old['title'],prior=old['representation'],**info,report=docs[key],
                         paths=sorted(shapes),verified_mass_kg=None,verified_mounts=None,verified_limits=None))
    out=Path(model+'.usdc')
    assert s.Flatten(addSourceFileComment=False).Export(str(out))
    flat=Usd.Stage.Open(str(out))
    dangling=[str(rel.GetPath()) for p in flat.Traverse() for rel in p.GetRelationships() if rel.GetName().startswith('study:') for t in rel.GetTargets() if not flat.GetPrimAtPath(t)]
    assert not dangling,dangling
    pack(model)
    print(model,len(data),'program records,',len(b.new),'additional mesh prims,',len(b.removed),'superseded,',out.stat().st_size,'bytes')
    return data

def package(records):
    Path('components.json').write_text(json.dumps(records,indent=2,ensure_ascii=False)+'\n')
    with open('coverage.csv','w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(records[0]))
        w.writeheader()
        w.writerows(dict(r,paths=' '.join(r['paths'])) for r in records)
    s=Usd.Stage.CreateNew(str(HERE/'Twins.usdc'))
    s.SetStartTimeCode(0);s.SetEndTimeCode(600);s.SetFramesPerSecond(30);s.SetTimeCodesPerSecond(30)
    G.SetStageMetersPerUnit(s,1.0);G.SetStageUpAxis(s,G.Tokens.z)
    p=s.DefinePrim('/Turbo')
    s.SetDefaultPrim(p)
    v=p.GetVariantSets().AddVariantSet('design')
    for name in NAMES:
        v.AddVariant(name);v.SetVariantSelection(name)
        with v.GetVariantEditContext():assert p.GetReferences().AddReference('./'+name+'.usdc')
    v.SetVariantSelection('Standard')
    s.GetRootLayer().Save()
    pack('Twins',[n+'.usdc' for n in NAMES])

if __name__=='__main__':
    assert hashlib.sha256((PRE/'Twins.usdc').read_bytes()).hexdigest()==dict((n,h) for h,n in (line.split('  ') for line in (PRE/'SHA256SUMS').read_text().splitlines()))['Twins.usdc']
    for suffix in ['usdc','usdz']:shutil.copyfile(PRE/('Standard.'+suffix),'Standard.'+suffix)
    records=gt(False,NAMES[1])+gt(True,NAMES[2])+gt(False,NAMES[3])
    package(records)
