"""Check the integrated release against this study's documented results."""
import csv, json, re, zipfile
import numpy as np
import trimesh as tm
from pathlib import Path
from urllib.parse import unquote
from pxr import Usd,UsdGeom
def records(name):return list(csv.DictReader(open(name+'.csv')))
for f in ('Vehicle','M64'):
    with zipfile.ZipFile(f+'.usdz') as z:
        assert z.testzip() is None and z.read(f+'.usdc')==Path(f+'.usdc').read_bytes()
    s=Usd.Stage.Open(f+'.usdz')
    print(f,s.GetDefaultPrim().GetName(),s.GetEndTimeCode(),UsdGeom.GetStageMetersPerUnit(s))
    assert not s.GetRootLayer().GetExternalReferences()
    assert UsdGeom.GetStageMetersPerUnit(s)==.001
    assert s.GetEndTimeCode()==(600 if f=='Vehicle' else 240)
    if f=='Vehicle':
        for name in ('Exterior/body','Engine','RunningGear','Fluid/EvapF','Fluid/CaseVent','Fluid/TankVent','Fluid/Canister','Powertrain/Gearcase','Loom/LeftLamps','Plugs/X60'):
            assert s.GetPrimAtPath('/Turbo/'+name),name
        for name in ['body','mirrors']:
            source=tm.load('../993-turbo-20261226/body/'+name+'-mm.ply',process=False)
            shell=UsdGeom.Mesh.Get(s,'/Turbo/Exterior/'+name)
            assert np.array_equal(np.asarray(shell.GetPointsAttr().Get()),source.vertices.astype(np.float32))
            assert np.array_equal(np.asarray(shell.GetFaceVertexIndicesAttr().Get()),source.faces.ravel())
            assert np.isfinite(shell.GetNormalsAttr().Get()).all()
        print('Body and mirror positions and triangles match both archived PLY inputs.')
        extra={}
        for group,count in [('Intake',7),('Bay',13),('Liner',1)]:
            children=s.GetPrimAtPath('/Turbo/'+group).GetChildren()
            assert len(children)==count
            for prim in children:
                m=UsdGeom.Mesh(prim)
                a=np.array(m.GetPointsAttr().Get())
                f=np.array(m.GetFaceVertexIndicesAttr().Get()).reshape(-1,3)
                assert np.isfinite(a).all() and np.isfinite(m.GetNormalsAttr().Get()).all()
                assert f.min()>=0 and f.max()<len(a)
                assert tm.triangles.area(a[f]).min()>1e-7,prim
                extra[prim.GetName()]=a
                if group=='Intake' and prim.GetName() not in ['CarbonBridge','RevealLip']:
                    left,right=np.split(a,2)
                    assert np.array_equal(left*[1,-1,1],right)
        from scipy.spatial import cKDTree
        from finish import Surface
        bridge=extra['CarbonBridge']
        ends=bridge[np.abs(bridge[:,1])==536]
        sockets=np.vstack([side[:64] for side in np.split(extra['CarbonSocket'],2)])
        assert len(ends)==128
        seam=cKDTree(ends).query(sockets)[0]
        print('Maximum bridge to socket edge error in mm',seam.max())
        assert seam.max()<.001
        cover=tm.load('../993-turbo-20261226/body/body-mm.ply',process=False)
        top=Surface(cover,2)
        gaps=[]
        for points in np.array_split(bridge,25):
            gaps.extend(top(points[:,:2],0)[:,2]-points[:,2])
        assert min(gaps)>0
        print('Min vertical separation at bridge vertices from photo shell in mm',min(gaps))
        side=Surface(cover,1)
        for k in ['QuarterGlass','QuarterBright','CarbonSocket']:
            v=np.split(extra[k],2)[0]
            rise=v[:,1]-side(v[:,[2,0]],0)[:,1]
            if k=='CarbonSocket':assert rise.max()<0
            print(k,'min and max display offset in mm',rise.min(),rise.max())
        def world(prim,t):
            matrix=np.asarray(UsdGeom.Xformable(prim).ComputeLocalToWorldTransform(t))
            return np.asarray(UsdGeom.Mesh(prim).GetPointsAttr().Get())@matrix[:3,:3]+matrix[3,:3]
        port=world(s.GetPrimAtPath('/Turbo/Engine/Induction0/IntakeTrumpet'),0)
        low=bridge[:,2].min()
        assert low>max(extra['GuideSeal'][:,2].max(),extra['AirGuide'][:,2].max(),port[:,2].max())
        print('Lowest bridge Z, highest guide seal and trumpet in mm',low,extra['GuideSeal'][:,2].max(),port[:,2].max())
        tyres=[s.GetPrimAtPath('/Turbo/RunningGear/Rear'+side+'/TyreWall') for side in 'LR']
        high=max(world(p,t)[:,2].max() for p in tyres for t in range(601))
        assert high<low
        print(f'Rear TyreWall maximum Z {high:.2f} mm across 601 frames.')
        from manifold3d import CrossSection
        def projected(root):
            m=UsdGeom.Mesh.Get(s,'/Turbo/'+root)
            tri=np.asarray(m.GetPointsAttr().Get())[np.asarray(m.GetFaceVertexIndicesAttr().Get()).reshape(-1,3)]
            up=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])[:,2]>0
            return CrossSection(list(tri[up,:,:2]))
        openings=projected('Bay/CoreDepth')-projected('Bay/AirGuide')
        overlap=openings^projected('Intake/CarbonBridge')
        print(f'Core exposure in plan {openings.area():.1f} mm². Bridge overlap {overlap.area():.1f} mm² ({100*overlap.area()/openings.area():.2f}%). No airflow inference.')
        assert 108000<openings.area()<114000 and 0<overlap.area()<openings.area()
        original=Usd.Stage.Open('../993-turbo-damper-20261229/993-Travel.usdc')
        for axle in ('Front','Rear'):
            for side in ('L','R'):
                path='/Turbo/RunningGear/'+axle+side
                old=UsdGeom.Xformable(original.GetDefaultPrim().GetChild(axle+side))
                new=UsdGeom.Xformable(s.GetPrimAtPath(path))
                for i in range(601):
                    assert old.ComputeLocalToWorldTransform(i)==new.ComputeLocalToWorldTransform(i)
                for tag in ('TyreTread','RimTwists','RimValve','BrakeRotor','BrakeCaliper'):
                    assert s.GetPrimAtPath(path+'/'+tag)
        for key in ('Cabin/DashRPM','Cabin/DashSpeed','Cabin/Footwell','Trim/ModelPlate','Trim/RearMetalTips'):
            assert UsdGeom.Mesh.Get(s,'/Turbo/'+key)
        print('2,404 wheel carrier transforms identical to the archived suspension sweep.')
        for name in ('road.csv','travel.csv','circuits.csv','body_vents.csv','wheel_guides.csv','vehicle_pairs.csv','continuous.csv'):
            assert Path(name).read_bytes()==(Path('../993-turbo-vehicle-20261230')/name).read_bytes(),name
for f in ['index.html','Vehicle.html']:
    t=Path(f).read_text()
    for u in re.findall('href="([^"]+)"',t.split('<script>')[0]):
        if u.startswith(('http','#')):continue
        assert Path(unquote(u.split('#')[0])).exists(),u
    assert 'http' not in ''.join(re.findall('src="([^"]+)"',t.split('<script>')[0]))
for f in ['browser_checks.txt','vehicle_browser.txt']:
    assert {line.split()[0] for line in Path(f).read_text().splitlines()}>={'chromium','webkit'}
for f in ['usdcheck.txt','vehicle_usd.txt']:assert 'Success!' in Path(f).read_text()
car=json.loads(Path('vehicle.json').read_text())
assert car['mesh_count']==834 and car['circuit_records']==1115 and len(car['systems'])==20
assert all(car['custom_intake'][k] is None for k in ['measured_interfaces','airbox_connection','airflow','performance_delta'])
for name in ['M64.usdc','M64.usdz','index.html','road.csv','travel.csv','circuits.csv']:
    assert Path(name).read_bytes()==(Path('../993-turbo-realism-20261230')/name).read_bytes(),name
for r in records('road'):
    if int(r['gear'])==0:assert not r['oil_kW'] and float(r['wheel_thrust_N'])==0
    else:assert float(r['oil_kW'])>0 and float(r['k16_proxy_rpm'])>0
for k,n in dict(travel=484,road=445,continuous=4754,vehicle_pairs=4674,terminals=241,circuits=1115,scan_audit=1345).items():assert len(records(k))==n,k
wheel=records('wheel_guides')
assert len(wheel)==164 and sum(int(r['states']) for r in wheel)==411804
assert min(float(r['model_gap_mm']) for r in wheel)==29.601 and all(int(r['overlap_states'])==0 for r in wheel)
for label,k in [('continuous','trimmed_gap_if_overlapping_mm'),('vehicle_pairs','trimmed_if_overlapping_mm')]:
    rr=records(label)
    overlaps=[r for r in rr if float(r['model_gap_mm'])<0]
    missing=[r for r in overlaps if not r[k]]
    assert all(float(r[k])>=0 for r in overlaps if r[k])
    print(label,'full overlaps, trim unassessed',len(overlaps),len(missing))
    assert (len(overlaps),len(missing))==((92,9) if label=='continuous' else (85,10))
assert not any('SidePanels' in l or 'PET1061' in l for l in Path('checks.txt').read_text().splitlines() if l.startswith('Cable '))
print('Vehicle and engine packages, local HTML targets, coverage, assembly, and numerical summaries passed.')
