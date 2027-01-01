"""Compose the GT-only driveline study over the checked r02 vehicle."""
import csv, hashlib, json, shutil, sys
from pathlib import Path
from pxr import Usd, UsdGeom, Sdf, Vt
prior=Path('../993-turbo-gt-clearance-20270101')
sys.path.append(str(prior.resolve()))
from mechanism import finish
if not __debug__:raise RuntimeError('Assertions required')
pins={name:h for h,name in (line.split('  ') for line in (prior/'SHA256SUMS').read_text().splitlines())}
for name in ['Basis.usdc','Twins.usdc','Standard.usdc','Standard.usdz','powertrain.json','learning.json','learning_importance.csv']:
    assert hashlib.sha256((prior/name).read_bytes()).hexdigest()==pins[name]
    shutil.copyfile(prior/name,name)
assert pins['Twins.usdc']=='49820f77e07a4815027ebaf47aec213fbe6b5e18da701fd4879fe367b495b79a'
def rows(file):
    with open(file) as f:return list(csv.DictReader(f))
loads=rows('awd_comparison.csv')
demand=json.loads(Path('awd.json').read_text())
brief=json.loads((prior/'brief.json').read_text())
s=Usd.Stage.Open('Twins.usdc')
v=s.GetDefaultPrim().GetVariantSet('design')
assert v.SetVariantSelection('GTSleeper')
def prim(path):
    p=s.GetPrimAtPath('/Turbo/'+path)
    assert p,path
    return p
def setval(p,name,value):
    dtype={str:Sdf.ValueTypeNames.String,bool:Sdf.ValueTypeNames.Bool,float:Sdf.ValueTypeNames.Double,
           Vt.DoubleArray:Sdf.ValueTypeNames.DoubleArray}[type(value)]
    a=p.CreateAttribute('study:'+name,dtype)
    assert a.Set(value) and a.Get()==value,(p,name)
def axles(side):
    return ['RunningGear/'+side+lr+n for lr in 'LR' for n in ('InnerCV','Shaft','OuterCV')]
# Each demand is at the named station. The scenario maxima are not simultaneous.
study=[
('Clutch','SACHS 999764.999944G · 240 mm rigid sintered trial','input_Nm',['Engine/Clutch0'],
 'Confirm disc, 23-tooth spline, cover, release, hot slip, wear, launch energy and shock.','clutch.md'),
('Flywheel','996 114 012 50 dual-mass reference','input_Nm',['Engine/Flywheel0'],
 'Measure rear case and starter interfaces. Verify damper travel, heat, speed and crank torsion.','clutch.md'),
('Gearbox','G64.51 · screen CMS billet side cover and thrust support','input_Nm',['Powertrain/Gearcase'],
 'Identify side cover, check all gears, bearing loads, deflection and hot endurance.','gearbox.md'),
('Coupling','964 339 021 01 viscous unit · bench map before replacement','coupling_Nm',['Powertrain/FrontDrive'],
 'Measure torque vs slip, time and temperature, recovery and hot life.','coupling.md'),
('Centre','964 302 112 06 and shaft within 964 421 012 24','coupling_Nm',['RunningGear/Centre'],
 'Check splines, compliance, critical speed, bearings and balance. Repair gives no strength credit.','coupling.md'),
('RearDiff','31/9 rear · compare GKN 22/40 with OS Giken Type-B','rear_ring_Nm',['Powertrain/Gearcase'],
 'Check crownwheel offset, preload, tooth contact, locking and hot durability.','gearbox.md'),
('FrontDiff','Z64.20 · retain 31/9, evaluate Drexler only for traction','front_ring_Nm',['Powertrain/FrontDrive'],
 'Check matched rollout, pinion, bearings, locking, steering and coupling heat.','gearbox.md'),
('FrontShafts','Custom fixed outer and long-travel plunging inner · 50 mm study','front_equal_Nm',axles('Front'),
 'Measure extension reserves, steering angle, hubs and fatigue under drive.','shafts.md'),
('RearShafts','KCPerformance KCP-0297 manual G64 fit enquiry','rear_61pct_Nm',axles('Rear'),
 'Verify exact flanges, travel, torque at angle, hot CV endurance and fasteners.','shafts.md')]
with v.GetVariantEditContext():
    for part in ('Flywheel0/SingleMass','Clutch0/DamperSpringStudy','Clutch0/SprungHub'):
        assert prim('Engine/'+part).SetActive(False)
    for part in ('Flywheel0/PrimaryMass','Flywheel0/SecondaryMass','Clutch0/ClutchHub'):
        assert prim('Engine/'+part).SetActive(True)
    clutch=prim('Engine/Clutch0')
    setval(clutch,'studyCandidate',demand['candidate_kit'])
    setval(clutch,'vendorRatingNm',float(demand['candidate_vendor_Nm']))
    setval(clutch,'catalogueSpline','23.3 x 26.3 - 23N')
    setval(clutch,'catalogueDiameterMm',240.)
    setval(clutch,'fitVerified',False)
    finish(s,prim('Engine/Clutch0/DrivenDisc'),'SinterStudy','b1774c',.68)
    root=UsdGeom.Scope.Define(s,'/Turbo/GT/Driveline').GetPrim()
    setval(root,'qualification','Study only. No verified 712 or 890 Nm operating envelope. Unresolved flywheel contact flags.')
    setval(root,'peakDurationKnown',False)
    setval(root,'configuration','Original G64.51 ratios. Alternate ratios are independent sensitivity cases.')
    setval(root,'geometry','Reconstructed interfaces and proxy envelopes. No vendor CAD or measured capacity.')
    for key in ['input_Nm','peak_Nm','first_output_Nm','peak_first_output_Nm','first_combined_axle_Nm','peak_first_combined_axle_Nm','load_cases']:
        setval(prim('Powertrain'),'demand:'+key,float(demand[key]))
    setval(root,'briefDeviation','The original lightweight flywheel and sprung hub remain in GT02. GT03 tests an alternative with torsional damping at the flywheel.')
    setval(root,'releaseBlocked',True)
    summary=[]
    for name,option,field,paths,gate,doc in study:
        node=UsdGeom.Scope.Define(s,root.GetPath().AppendChild(name)).GetPrim()
        assert node.CreateRelationship('study:inspect').SetTargets([prim(p).GetPath() for p in paths])
        record=dict(component=name,option=option,station=field,check=gate,report=doc,capacityVerified=False)
        for key,val in record.items():setval(node,key,val)
        for T in (712,890):
            val=max(float(r[field]) for r in loads if r['configuration']=='G64.51' and int(r['input_Nm'])==T)
            key='maxAt%dNm'%T
            setval(node,key,val)
            record[key]=val
            if name in ('FrontShafts','RearShafts'):
                case=name[:-6].lower()+'_75pct_Nm'
                high=max(float(r[case]) for r in loads if r['configuration']=='G64.51' and int(r['input_Nm'])==T)
                assert high>val
                setval(node,'bias75At%dNm'%T,high)
                record['bias75At%dNm'%T]=high
        if name=='Coupling':
            grid=rows('coupling.csv')
            assert len(grid)==486
            for T in (712,890):
                row=max((r for r in grid if float(r['input_Nm'])==T),key=lambda r:float(r['slip_heat_kW']))
                assert float(row['vc_slip_rpm'])==100
                setval(node,'kWAt100rpmF40First%d'%T,float(row['slip_heat_kW']))
        if name in ('FrontShafts','RearShafts'):
            group=[r for r in rows('shafts.csv') if r['corner'].startswith(name[:-6].lower()) and r['sweep']=='extended']
            assert len(group)==18
            for metric in ('inner_peak_deg','outer_peak_deg','required_mm'):
                setval(node,'simulated_'+metric,max(float(r[metric]) for r in group))
        record['verified_capacity_Nm']=None
        summary.append(record)
    cases=UsdGeom.Scope.Define(s,root.GetPath().AppendChild('Cases')).GetPrim()
    setval(cases,'order','Each array contains gears 1 to 6. Independent imposed front fractions. Rear 61 and 75 percent are lateral sensitivities.')
    for config,tag in [('G64.51','Reference'),('Guard_1_to_4_concept','TallerFirst')]:
        for torque in (712,890):
            for share in (0,5,20,40):
                block=[r for r in loads if r['configuration']==config and int(r['input_Nm'])==torque and float(r['front_fraction'])==share/100]
                assert [int(r['gear']) for r in block]==list(range(1,7))
                p=UsdGeom.Scope.Define(s,cases.GetPath().AppendChild(f'{tag}_{torque}_F{share}')).GetPrim()
                setval(p,'frontFraction',share/100)
                setval(p,'input_Nm',float(torque))
                for key in list(block[0])[4:-1]:
                    setval(p,key,Vt.DoubleArray([float(r[key]) for r in block]))
    changes={
        'Clutch':(study[0][1],study[0][4],'Reference disc with candidate finish'),
        'Flywheel':(study[1][1],study[1][4],'Dual-mass reference with open contacts'),
        'Gearbox':(study[2][1],study[2][4],'Original geometry and ratio trial'),
        'AWD':('Retain passive AWD. Screen both differentials, shaft sets and coupling for 712 and 890 Nm.',
               'Test torque bias, transfer heat, splines and joint duty through steering and travel.','Reference geometry with separate load cases')}
    for row in brief:
        if row['id'] not in changes:continue
        a,b,c=changes[row['id']]
        row.update(sleeper=a,check=b,status='Candidate')
        node=prim('Programme/'+row['id'])
        for key,value in dict(brief=a,gate=b,status=row['status'],representation=c).items():setval(node,key,value)
Path('brief.json').write_text(json.dumps(brief,indent=2,ensure_ascii=False)+'\n')
with open('upgrades.csv','w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=list(summary[0])+['bias75At712Nm','bias75At890Nm'])
    w.writeheader()
    w.writerows(summary)
assert s.Flatten(addSourceFileComment=False).Export('GTSleeper.usdc')
assert v.SetVariantSelection('Standard') and not s.GetPrimAtPath('/Turbo/GT/Driveline')
s.GetRootLayer().Save()
for name,files in [('GTSleeper',['GTSleeper.usdc']),('Twins',['Twins.usdc','Basis.usdc'])]:
    with Sdf.ZipFileWriter.CreateNew(name+'.usdz') as z:
        for n in files:z.AddFile(n,n)
print(len(study),'components,',len(loads),'GT loads. Standard preserved.')
