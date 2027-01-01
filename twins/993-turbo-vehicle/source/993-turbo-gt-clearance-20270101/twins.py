"""Local design variants over the same immutable 993 Turbo study."""
import csv,hashlib,json,shutil
from pathlib import Path
from pxr import Usd,UsdGeom as G,UsdPhysics,Sdf,Gf,Vt
import numpy as np
import trimesh as tm
import mechanism as mech
import powertrain,internal

W=Path('../993-turbo-winter-20270101')
T=Sdf.ValueTypeNames
def sha(p):
    with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def attr(p,k,v):
    kind=T.Bool if isinstance(v,bool) else (T.String if isinstance(v,str) else T.Double)
    p.CreateAttribute('study:'+k,kind).Set(v)
def car(s,k):
    p=s.GetPrimAtPath('/Turbo/'+k)
    assert p and p.IsActive(),k
    return p

def shared(s):
    # This archive includes an earlier optional quarter-window bridge as an overlay.
    # The unmodified side glazing is part of Exterior/body beneath it.
    car(s,'Intake').SetActive(False)
    for k in ['Exterior/body','Exterior/mirrors','Trim/PaintHandle','Trim/PaintNacelle','Trim/RearPaintLip']:
        g=G.Mesh(car(s,k))
        colour=np.array(g.GetDisplayColorAttr().Get())
        mask=np.linalg.norm(colour-(np.array([201,20,25])/255)**2.2,axis=1)<.001
        assert mask.any()
        colour[mask]=(np.array([170,180,191])/255)**2.2
        g.GetDisplayColorAttr().Set(mech.vec(colour))
    root=s.GetDefaultPrim()
    attr(root,'source','https://porschefanatics.com/projects/993-turbo-gt-sleeper/')
    attr(root,'paint','Shared silver study finish. Exact donor paint code unknown.')
    attr(root,'measuredDonor',False)
    attr(root,'replay','601 inherited suspension poses and 241 slow-motion engine samples. No GT road-performance replay.')
    attr(root,'restraintsVerified',False)
    # Stowed webbing is visual context. Never infer an attachment from its endpoints.
    for j,(x,y,bottom,top) in enumerate([(-1480,619,407,982),(-1884,560,484,802)]):
        for side in (-1,1):
            a=np.array([x,side*y,bottom])
            b=np.array([x-96,side*(y-48),top])
            m=tm.creation.box([45,3,np.linalg.norm(b-a)])
            m.apply_transform(tm.geometry.align_vectors([0,0,1],b-a)).apply_translation((a+b)/2)
            p=mech.geometry(s,'/Turbo/Cabin/Belt'+('Rear' if j else 'Front')+('L' if side>0 else 'R'),m)
            G.Gprim(p).CreateDisplayColorAttr([(.012,.015,.019)])
            p.SetDocumentation('Stowed belt visual only. Anchor points, buckle fit and load paths unknown.')

def front(s):
    # The cut hood and both failed/visible duct trials stay in their original files.
    donor=Usd.Stage.Open(str(W/'Frunk.usdc'))
    for k in ('Cassette','Mk3','Flash','Core','VA15','LampGuide'):
        g=G.Mesh(car(donor,'FrunkStudy/'+k))
        pts=np.array(g.GetPointsAttr().Get())*1000
        faces=np.array(g.GetFaceVertexIndicesAttr().Get()).reshape(-1,3)
        p=mech.geometry(s,'/Turbo/GT/Climate/'+k,tm.Trimesh(pts,faces,process=False))
        mech.finish(s,p,'Front'+k,dict(Cassette='353d40',Mk3='263034',Flash='a09a8d',Core='7b8589',VA15='454f55',LampGuide='b99c63')[k],.2)
        attr(p,'verifiedFit',False)
        p.SetDocumentation('Inherited envelope only. The vented layout airflow and defrost results do not apply.')
    car(s,'Engine/AC0').SetActive(False)
    car(s,'Loom/LeftLamps').SetActive(False)
    attr(car(s,'GT/Climate'),'closedShell',True)
    attr(car(s,'GT/Climate'),'coolingVerified',False)
    attr(car(s,'Engine/Generator0/AlternatorBody'),'candidateRatingA',240)
    attr(car(s,'Engine/Belts0'),'referenceOnly',True)
    for belt in car(s,'Engine/Belts0').GetChildren():G.Imageable(belt).CreatePurposeAttr('guide')
    for k in ['Generator0','Belts0','Heating0']:
        car(s,'Engine/'+k).SetDocumentation('Legacy envelope. New drive not measured. Retain heater and after-run cooling pending proof of demist and cooling.')

def cabin(s):
    # Preserve rails, controls and rear access envelope. Illustrate a slimmer,
    # leather-trimmed shell with recessed stitching and manual tilt release.
    for k in ['SeatsLeather','SeatsSquabs','SeatsPiping']:
        g=G.Mesh(car(s,'Cabin/'+k))
        v=np.array(g.GetPointsAttr().Get(),float)*1000
        q=np.clip((v[:,2]-465)/140,0,1)
        v[:,0]+=q*.23*(-1270-(v[:,2]-480)*.245-v[:,0])
        v[:,1]+=(350*np.sign(v[:,1])-v[:,1])*q*.045
        m=tm.Trimesh(v,np.array(g.GetFaceVertexIndicesAttr().Get()).reshape(-1,3),process=False)
        p=mech.geometry(s,str(g.GetPath()),m)
        attr(p,'candidate','Light reclining front seat. Matching leather. No rail or belt clearance approval.')
    bars=[]; seams=[]
    for sign in (-1,1):
        y=sign*350
        bars.append(tm.creation.box([38,12,42]).apply_translation([-1350,y+sign*193,788]))
        for offset in (-85,-42,0,42,85):
            seams.append(tm.creation.cylinder(1.4,segment=[[-1154,y+offset,485],[-1248,y+offset,835]],sections=8))
    for k,m,col in [('ReclineRelease',bars,'575c62'),('SeatStitch',seams,'646970')]:
        mech.finish(s,mech.geometry(s,'/Turbo/Cabin/'+k,tm.util.concatenate(m)),k,col,.1)

def panels(s):
    # Face groups only. Do not split a continuous body mesh into fake manufacturing seams.
    p=car(s,'Exterior/body')
    g=G.Mesh(p)
    f=np.asarray(g.GetFaceVertexIndicesAttr().Get()).reshape(-1,3)
    v=np.array(g.GetPointsAttr().Get())*1000
    x,y,z=v[f].mean(1).T
    y=abs(y)
    free=(np.array(g.GetDisplayColorAttr().Get())[f,0]>.35).all(1)
    zones={'SlickRoof':(z>1175)&(y<575)&(x<-950)&(x>-2180),
           'StockSpoiler':(x<-2750)&(z>740),
           'RearQuarters':(x<-1710)&(x>-2930)&(y>560)&(z>410),
           'FrontWings':(x>-620)&(x<640)&(y>552)&(z>420),
           'Bonnet':(x>-520)&(x<700)&(y<440)&(z>580)}
    for name,mask in zones.items():
        ids=np.flatnonzero(mask&free)
        assert len(ids)>20
        free[ids]=False
        subset=G.Subset.CreateGeomSubset(g,name,'face',Vt.IntArray.FromNumpy(ids.astype('i')),'studyPanels',G.Tokens.nonOverlapping)
        q=subset.GetPrim()
        attr(q,'materialOption','Aluminium RS or composite, mutually exclusive' if name=='Bonnet' else 'Composite under factory paint')
        attr(q,'insideFinish','Satin black target')
        attr(q,'estimatedRegionOnly',True)

def materials(s):
    for label,col,paths in [
        ('CeramicStudy','464744',[f'RunningGear/{n}/BrakeRotor' for n in ('FrontL','FrontR','RearL','RearR')]),
        ('TitaniumFasteners','868889',[f'RunningGear/{n}/RimNuts' for n in ('FrontL','FrontR','RearL','RearR')]),
        ('InconelStudy','928375',['Engine/Exhaust0/Headers','Engine/Exhaust0/Collectors']),
        ('TitaniumCarrier','a6a5a1',['Engine/SupportStudy/Carrier17/FoldedCrossmember']),
        ('SatinCarbon','25292b',['Engine/Duct0/Shroud','Engine/Fan0/CoolingBlades','Engine/Tin0/SidePanels','Engine/Tin0/EndPanels']),
        ('TitaniumValveGear','b7b4ae',['Engine/Valves0/Retainers']),
        ('LightSilencer','959c9e',['Engine/Silencers0/SideMufflers']),
        ('ControllerStudy','303839',['Engine/DME0/ControlUnit','Engine/DME0/ControlUnitLid']),
        ('GearReductionStudy','525d60',['Engine/Starter0/StarterMotor']),
        ('TitaniumLinks','898c91',[f'RunningGear/Rear{n}Arm{i}' for n in ('L','R') for i in range(1,6)])]:
        for path in paths:
            p=car(s,path)
            mech.finish(s,p,label,col,.05 if label in ('SatinCarbon','CeramicStudy') else .55)
            attr(p,'materialQualified',False)
    attr(car(s,'Engine/Exhaust0/Catalysts'),'targetCellsPerSquareInch',200)

# Per-entry representation records what the GT layer actually changes.
representation={
    'Kinematic study':'Crankcase Cylinders Pistons Rods',
    'Trial geometry':'Throttles Plenums Flywheel Clutch FrontSeats',
    'Material study':'ValveGear CoolingFan Exhaust Crossmember RearLinks Brakes WheelBolts CoolingTin',
    'Housing finish only':'ECU Starter',
    'Package envelope':'Climate',
    'Shared battery space only':'Battery',
    'Body region only':'Roof Quarters Spoiler Bonnet FrontWings',
    'Retained reference':'AWD Gearbox Heater Wheels',
    'Load estimate only':'Alternator',
    'Thermal study':'ChargeCooling',
    'Proposal only':'OilPump Gauges Turbo Mounts Carriers TieRods Beams Decklid Doors Acoustics RollBar LoomAudit Audio CustomLoom TrimSupports Steering LampCarriers MagnesiumWheels'
}
coverage={k:label for label,ids in representation.items() for k in ids.split()}
assert len(coverage)==sum(len(v.split()) for v in representation.values())==50

def link(s,gt):
    # Group-level links are inspection context, never evidence that a part fits.
    area={'Constraints':'Exterior/body','Engine':'Engine','Air and controls':'Engine/Induction0',
          'Electrical':'Loom','Driveline':'Powertrain','Chassis':'RunningGear','Body':'Exterior/body',
          'Options':'Exterior/body','Development':'Chassis','Body process':'Exterior/body'}
    exact={'Donor':'Exterior/body','Seats':'Cabin/SeatsRear','Belts':'Cabin/BeltRearL','Comfort':'Cabin','Gauges':'Cabin/DashFaces',
          'CoolingFan':'Engine/Fan0','OilPump':'Engine/Oil0/Pumps','ECU':'Engine/DME0','Cylinders':'Engine/liner1',
          'Pistons':'Engine/piston1','Rods':'Engine/rod1','ValveGear':'Engine/Valves0','Crankcase':'Engine/CaseL0',
          'Throttles':'Engine/SleeperInduction' if gt else 'Engine/Inlet0','Plenums':'Engine/SleeperInduction' if gt else 'Engine/Induction0',
          'Turbo':'Engine/K160','Exhaust':'Engine/Exhaust0','Climate':'GT/Climate' if gt else 'Engine/AC0',
          'Battery':'GT/Climate/Cassette' if gt else 'Loom/StarterSupply','Alternator':'Engine/Generator0','Heater':'Engine/Heating0',
          'Starter':'Engine/Starter0','AWD':'Powertrain/FrontDrive','Gearbox':'Powertrain/Gearcase','Flywheel':'Engine/Flywheel0',
          'Clutch':'Engine/Clutch0','Mounts':'Engine/SupportStudy','Crossmember':'Engine/SupportStudy/Carrier17',
          'Carriers':'RunningGear/FrontL','TieRods':'RunningGear/FrontLTieRod','RearLinks':'RunningGear/RearLArm1',
          'Brakes':'RunningGear/FrontL/BrakeRotor','WheelBolts':'RunningGear/FrontL/RimNuts','FrontSeats':'Cabin/SeatsLeather',
          'Wheels':'RunningGear/FrontL/RimTwists','CoolingTin':'Engine/Tin0','LoomAudit':'Loom','CustomLoom':'Loom',
          'Audio':'Cabin/CardsDetail','TrimSupports':'Cabin','Steering':'Engine/Assist0','LampCarriers':'Trim/Headlight',
          'MagnesiumWheels':'RunningGear/FrontL/RimTwists','ChargeCooling':'Engine/Cooler0','Acoustics':'Cabin/SeatsParcel'}
    if gt:exact.update(Roof='Exterior/body/SlickRoof',Quarters='Exterior/body/RearQuarters',
                       Spoiler='Exterior/body/StockSpoiler',Bonnet='Exterior/body/Bonnet',FrontWings='Exterior/body/FrontWings')
    spec=json.load(open('performance.json'))['sleeper' if gt else 'standard']
    for field,val in spec.items():
        if val is not None:attr(s.GetDefaultPrim(),('target:' if gt else 'reference:')+field,val)
    if gt:
        for name,value in [('bore_mm',103),('stroke_mm',80),('rod_mm',127),('wristHeightChange_mm',-1.8)]:
            attr(car(s,'Engine'),'trial:'+name,value)
        attr(car(s,'Engine'),'physicalFitVerified',False)
        attr(car(s,'Engine'),'outputVerified',False)
        duty=json.load(open('awd.json'))
        assert duty['verified_capacity_Nm'] is None and not duty['capacity_verified']
        axle=car(s,'Powertrain')
        for k in ('input_Nm','first_output_Nm','first_combined_axle_Nm','load_cases','capacity_verified','status'):
            attr(axle,'demand:'+k,duty[k])
        attr(car(s,'Engine/Clutch0'),'studyCandidate',duty['sprung_clutch_candidate'])
        attr(car(s,'Engine/Clutch0'),'vendorRatingNm',duty['sprung_clutch_vendor_Nm'])
        attr(car(s,'Engine/Clutch0'),'capacityVerified',False)
        attr(car(s,'Engine/SleeperInduction'),'downstreamConnectionsVerified',False)
        attr(car(s,'Engine/SleeperInduction'),'sealedSystem',False)
        attr(car(s,'Engine/SleeperInduction'),'lidClearanceVerified',False)
    attr(s.GetDefaultPrim(),'configuration','GT Sleeper' if gt else 'Standard Turbo')
    rows=json.load(open('brief.json'))
    assert set(coverage)=={r['id'] for r in rows if r['group'] not in ('Constraints','Precedents','Body process','Release')}
    for r in rows:
        k=r['id']
        q=G.Scope.Define(s,'/Turbo/Programme/'+k).GetPrim()
        for name in ('group','title','source'):attr(q,name,r[name])
        attr(q,'brief',r['sleeper'] if gt else r['stock'])
        if gt:
            if k in coverage:attr(q,'representation',coverage[k])
            attr(q,'gate',r['check']);attr(q,'status',r['status'])
        item=exact.get(k,area.get(r['group']))
        if item:q.CreateRelationship('study:inspect').SetTargets([car(s,item).GetPath()])

def savezip(filename,parts):
    with Sdf.ZipFileWriter.CreateNew(filename) as z:
        for n in parts:z.AddFile(n,n)

def run():
    assert sha(W/'Base.usdc')=='59f7d8faa05eab86102bde9ae698250db3cc420c0363259404aea8b5ad692fc0'
    shutil.copyfile(W/'Base.usdc','Basis.usdc')
    s=Usd.Stage.CreateNew(str(Path('Twins.usdc').resolve()))
    p=G.Xform.Define(s,'/Turbo').GetPrim()
    s.SetDefaultPrim(p)
    s.SetFramesPerSecond(30);s.SetTimeCodesPerSecond(30)
    s.SetStartTimeCode(0);s.SetEndTimeCode(600)
    G.SetStageUpAxis(s,G.Tokens.z);G.SetStageMetersPerUnit(s,1)
    UsdPhysics.SetStageKilogramsPerUnit(s,1.)
    p.GetReferences().AddReference('./Basis.usdc','/Turbo')
    shared(s)
    v=p.GetVariantSets().AddVariantSet('design')
    for mode in ('Standard','GTSleeper'):
        v.AddVariant(mode)
        v.SetVariantSelection(mode)
        with v.GetVariantEditContext():
            if mode=='GTSleeper':
                G.Xform.Define(s,'/Turbo/GT')
                mech.install(s);internal.install(s);powertrain.install(s);front(s);materials(s);cabin(s);panels(s)
            link(s,mode=='GTSleeper')
        assert not s.GetCompositionErrors()
        print(mode,mech.check(s,80 if mode=='GTSleeper' else 76.4)[0])
        s.Flatten(addSourceFileComment=False).Export(mode+'.usdc')
        if mode=='Standard':
            archived=Path('../993-turbo-gt-sleeper-20270101')
            assert sha('Standard.usdc')==sha(archived/'Standard.usdc')
            shutil.copyfile(archived/'Standard.usdz','Standard.usdz')
        else:savezip(mode+'.usdz',[mode+'.usdc'])
    v.SetVariantSelection('Standard')
    s.GetRootLayer().Save()
    savezip('Twins.usdz',['Twins.usdc','Basis.usdc'])
if __name__=='__main__':run()
