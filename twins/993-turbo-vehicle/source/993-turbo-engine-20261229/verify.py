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
    assert Path(href).is_file(),href
model=json.loads(Path('model.json').read_text())
data=json.loads(html.split('const data=',1)[1].split(';\n',1)[0])
assert all(data[k]==v for k,v in model.items())
assert all(model[k] is None for k in ['installed_transform','boost_map','cam_lift_curve'])
assert len(data['objects'])==7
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
for t in range(241):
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
