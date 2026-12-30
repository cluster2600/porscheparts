"""Offline consistency checks. No specimen validation is implied."""
import csv
import json
import re
import zipfile
from pathlib import Path
from math import pi
import numpy as np
from pxr import Usd, UsdGeom, Gf
import engine as e
from trace_curve import trace

assert list(trace())==[dict(rpm=int(n),ink_Nm=t,ink_kW=p,merged_stroke=int(m)) for n,t,p,m in e.ink]
print('Porsche p134 re-extracted. All 42 rows and the 3750 rpm merge agree.')
e.checked(Path('../993-turbo-estimates-20261229/review/booklet.pdf'),'573f48c564014f501691c17e7444800eaa146eec731f600b339b274fc86e20f2')
e.checked(Path('../../twins/m64-engine-system/bom/m64-bom-v1.json'),'960bdfc9b9f49e8e0551098931343ed0636fca7dd20536f834c7766f5ede2af7')
e.checked(Path('../../docs/research/m64-dimensions-deep-20261024/README.md'),'4841f1e53478cec56cb1180ea5856d0759547135fa294f719aa197357994dd48')
html=Path('index.html').read_text()
for href in re.findall('href="([^"]+)"',html):
    if href.startswith('#'):
        assert f'id="{href[1:]}"' in html,href
    else:
        assert Path(href).is_file(),href
model=json.loads(Path('model.json').read_text())
data=json.loads(html.split('const data=',1)[1].split(';\n',1)[0])
assert all(data[k]==v for k,v in model.items())
assert all(model[k] is None for k in ['installed_transform','boost_map','cam_lift_curve'])
assert len(data['objects'])==84
assert data['sources']==json.loads(Path('sources.json').read_text())
assert all(not d['transfer_to_M64'] for d in data['sources']['scans'])
prior=Path('../993-turbo-engine-20261229')
for name in ['cycle.csv','full_load.csv','drive_compare.csv','engine.py','replay.py','trace_curve.py','raw.csv']:
    assert (prior/name).read_bytes()==Path(name).read_bytes()
print('Previous kinematics, both curves and archived drive comparison are byte-identical.')
s=model['systems']
assert s['installed_turbo_axes'] is None and s['cams_verified_lift'] is None and s['cooler_pose_measured'] is None
assert abs(s['case_deck_proxy_mm']-119.73)<1e-8
# Independently walk the directed circuit through both sides of every transition.
oil=s['oil']
assert oil['reference_C']=={'opening':83,'fan':110}
assert oil['reference_bar']=={'jets':3,'relief':5.3,'safety':9}
def reachable(edges,start):
    nodes={start}
    while True:
        more=nodes|{v for u,v in edges if u in nodes}
        if more==nodes:return nodes
        nodes=more
for hot in (True,False):
    for pressure in (2.9,3.,5.2,5.3,8.9,9.):
        groups=['suction','pressure','drain','return','cooling' if hot else 'bypass']
        groups+=[k for k,v in oil['reference_bar'].items() if pressure>=v]
        edges=[(u,v) for g in groups for u,v in oil['edges'][g]]
        all_nodes={v for uv in edges for v in uv}
        assert reachable(edges,'tank')==all_nodes==reachable([(v,u) for u,v in edges],'tank')
        assert ('jets' in all_nodes)==(pressure>=3) and ('front_cooler' in all_nodes)==hot
        assert (('pressure','inlet') in edges)==(pressure>=5.3)
        assert (('pressure','sump') in edges)==(pressure>=9)
        for side in 'LR':
            path=['main','cam_'+side,'bearing_'+side,'pot_'+side,'aux','sump','scavenge','return_filter','thermostat']
            assert all(hop in edges for hop in zip(path,path[1:]))
for start,bank in ((1,'L'),(4,'R')):
    for i in range(start,start+3):
        route=['air_cleaner','meter','split','compressor_'+bank,'core_'+bank,'collector','throttle',
               'manifold','cylinder_'+str(i),'turbine_'+bank,'catalyst_'+bank]
        assert all([u,v] in s['air_and_exhaust'] for u,v in zip(route,route[1:]))
        assert reachable(s['air_and_exhaust'],'cylinder_'+str(i))=={'cylinder_'+str(i),'turbine_'+bank,'catalyst_'+bank}
print('Charge paths converge at the common throttle feed. Each of six exhaust paths terminates on its own bank.')
print('Twelve pressure and cooler states. All active nodes receive from and return to tank. Both turbo paths traverse the shared recovery pump.')
assert e.order==[1,6,2,4,3,5] and e.events==dict(intake=[348,603],exhaust=[124,365])
curve=np.array([e.point(n) for n in range(1100,6251)])
assert curve[curve[:,1].argmax(),0]==4500 and curve[curve[:,2].argmax(),0]==5750
np.testing.assert_allclose([e.torque(2500),curve[3400,1],curve[4650,2]],[450,540,300])
assert np.all(np.diff(curve[:3401,1])>0) and np.all(np.diff(curve[3400:,1])<0)
assert np.all(np.diff(curve[:4651,2])>0) and np.all(np.diff(curve[4650:,2])<0)
np.testing.assert_allclose(curve[:,2],curve[:,0]*curve[:,1]*np.pi/30000)
np.testing.assert_allclose(data['load'],curve[::25])
np.testing.assert_allclose(data['load'],np.loadtxt('full_load.csv',delimiter=',',skiprows=1))
for n in (800,1099,6251,6720):
    try: e.torque(n)
    except ValueError: continue
    raise AssertionError(n)
print('5151 rpm points, ratings, monotonicity, range rejection, power and viewer table passed.')

rows=np.loadtxt('cycle.csv',delimiter=',',skiprows=1).reshape(721,6,13)
np.testing.assert_allclose(rows[0,:,1:],rows[-1,:,1:],atol=1e-10)
np.testing.assert_allclose(np.hypot(rows[:,:,4],rows[:,:,5]),38.2)
np.testing.assert_allclose(np.hypot(rows[:,:,4]-rows[:,:,6],rows[:,:,5]),127)
np.testing.assert_allclose(np.ptp(rows[:,:,7],axis=0),76.4)
np.testing.assert_allclose(rows[:,:,8].max(axis=0)/rows[:,:,8].min(axis=0),8)
np.testing.assert_allclose(rows[:,:3,6],-rows[:,3:,6])
np.testing.assert_allclose(np.sum(rows[:720,:,11]*rows[:720,:,12],axis=0),17)
assert abs(6*e.swept-3600.26518)<1e-5
for i in range(6):
    fire=120*e.order.index(i+1)
    assert rows[fire,i,2]==0 and rows[fire,i,7]==0
    assert rows[(fire+360)%720,i,11:].sum()==2
for a in range(360):
    yes,v,acc,vol=e.motion(a)
    diff=(np.array(e.motion(a+.001))-np.array(e.motion(a-.001)))/(2*pi/180000)
    np.testing.assert_allclose([v,acc],[-diff[0],diff[1]],atol=1e-7)
    np.testing.assert_allclose(data['motion'][a],[yes,v,acc,vol])
print('4326 poses. Throw, rod length, TDC order, stroke, opposed pairs, CR, derivatives, 17 degree overlap and cycle closure passed.')

with zipfile.ZipFile('M64.usdz') as arc:
    assert arc.namelist()==['M64.usdc'] and arc.read('M64.usdc')==Path('M64.usdc').read_bytes()
stage=Usd.Stage.Open(str(Path('M64.usdz').resolve()))
assert stage.GetEndTimeCode()==240 and stage.GetFramesPerSecond()==30
assert UsdGeom.GetStageUpAxis(stage)=='Z' and UsdGeom.GetStageMetersPerUnit(stage)==.001
def xf(name,t):
    return UsdGeom.Xform.Get(stage,'/M64/'+name).GetLocalTransformation(t)
origin=Gf.Vec3d(0)
errs=[]
def mesh_points(group,name):
    m=UsdGeom.Mesh.Get(stage,'/M64/'+group+'0/'+name)
    pts=np.array(m.GetPointsAttr().Get())
    assert np.isfinite(pts).all()
    return pts
assert len(list(stage.Traverse()))>100
for g in data['objects']:
    if g['kind'] not in ('rod','piston','liner'):mesh_points(g['kind'],g['name'])
cores=mesh_points('Cooler','Matrix')
for k,sign in [('L',1),('R',-1)]:
    np.testing.assert_allclose(np.ptp(cores[cores[:,1]*sign>0],axis=0),[270,260,60])
    lobes=mesh_points('Cam'+k,'Lobes'+k)
    slots=sorted(set(round(float(x),2) for x in lobes[:,0]))
    assert len(slots)==12
    for cyl in data['cylinders']:
        if cyl['side']!=sign:continue
        for side,midpoint in [(1,475.5),(-1,244.5)]:
            lobe=lobes[np.abs(lobes[:,0]-cyl['x']-side*16)<8.01]
            nose=lobe[np.linalg.norm(lobe[:,1:],axis=1).argmax()]
            angle=np.arctan2(nose[2],nose[1])-(cyl['fire']+midpoint)*pi/360
            assert side*np.sin(angle)>.9995
    studs=mesh_points('Fasteners'+k,'Studs'+k)
    assert np.isclose(abs(studs[:,1]).min(),119.73)
planes=[mesh_points('Cam'+k,'Sprocket'+k)[:,0].min() for k in 'LR']
assert abs(planes[0]-planes[1]-54.8)<1e-4
print('Two core envelopes, twelve lobe orientations, both stud decks and 54.8 mm sprocket plane spacing checked.')
for t in range(241):
    for k,sign in [('L',1),('R',-1)]:
        m=xf('Cam'+k+'0',t)
        np.testing.assert_allclose(m.Transform(origin),[0,327*sign,-5])
        np.testing.assert_allclose(m.TransformDir(Gf.Vec3d.YAxis()),[0,np.cos(t*pi/120),-np.sin(t*pi/120)],atol=1e-12)
    shaft=xf('crank0',t)
    for i in range(1,7):
        row=rows[3*t,i-1]
        at0=Gf.Vec3d(*rows[0,i-1,3:6])
        crankpin=Gf.Vec3d(*row[3:6])
        rod=xf('rod'+str(i),t)
        piston=xf('piston'+str(i),t)
        wrist=Gf.Vec3d(row[3],row[6],0)
        errs.extend([(shaft.Transform(at0)-crankpin).GetLength(),(rod.Transform(origin)-crankpin).GetLength(),
                     (rod.Transform(Gf.Vec3d(0,127,0))-wrist).GetLength(),(piston.Transform(origin)-wrist).GetLength()])
        assert xf('liner'+str(i),t).TransformDir(Gf.Vec3d.ZAxis())[2]>.999
assert max(errs)<1e-7
print(f'Reopened USDZ. Checked all 241 frames, both banks, six crankpins and wrist axes. Max transform error {max(errs):.3g} mm.')
with open('drive_compare.csv') as f:
    replay=[{k:float(v) for k,v in row.items()} for row in csv.DictReader(f)]
assert replay==data['replay'] and replay[0]['delta_s']==0
np.testing.assert_allclose([replay[-1]['old_s'],replay[-1]['new_s'],replay[-1]['new_m']],
                           [29.211687993,28.7763566411,1480.748805225],rtol=4e-8)
print('Six gear exits and independent integrated time and distance matched. Physics of the car remains unvalidated.')
