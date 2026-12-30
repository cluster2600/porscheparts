"""Offline consistency checks. No specimen validation is implied."""
import base64
import csv
from collections import Counter
from itertools import combinations
from scipy.spatial import cKDTree
import json
import re
import zipfile
from pathlib import Path
from math import pi
import numpy as np
from trimesh.triangles import closest_point
from pxr import Usd, UsdGeom, Gf
import engine as e
import calibration as c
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
names={g['name'] for g in data['objects']}
kinds={g['kind'] for g in data['objects']}
assert len(names)==len(data['objects'])>280
entries=list(csv.DictReader(open('pet_gaps.csv')))
assert len(data['audit'])==len(entries)==963
for entry in entries:
    a=data['audit'][entry['pet_row']]
    assert a['status']==entry['status'] and a['meshes']==entry['scene_ref']
assert sum(bool(entry['scene_ref']) for entry in entries)==530
for i,audit in data['audit'].items():
    assert set(audit['meshes'].split())<=names
    assert data['pet'][int(i)-1]['evidence'] in ('mixed','turbo_explicit')
baseline=Path('../993-turbo-calibration-20261229')
previous={r['pet_row'] for r in csv.DictReader((baseline/'pet_gaps.csv').open()) if r['status']=='detail'}
detail_rows=list(csv.DictReader(open('details.csv')))
assert len(detail_rows)==len(previous)==180 and previous=={r['pet_row'] for r in detail_rows}
assert len({r['part_number'] for r in detail_rows})==153
assert sum(bool(r['pdf_2010_pages']) for r in detail_rows)==147
assert sum(int(r['pf_hits'])>0 for r in detail_rows)==166
old=Path('../993-turbo-details-20261229')
loose=list(csv.DictReader((old/'loose.csv').open()))
placements=list(csv.DictReader(open('assembly24.csv')))
assert len(loose)==17 and len(placements)==len({r['piece'] for r in placements})==24
assert data['placements']==placements
assert Counter(r['status'] for r in placements)==dict(placed=11,vehicle=6,option=7)
parts={m['name']:m for m in data['objects']}
assert Counter(r['group'] for r in placements)=={r['group']:int(r['group_examples']) for r in loose}
for p in placements:
    a,b=np.array(parts[p['group']]['bounds'])
    middle=np.array([float(p['box_center_'+j+'_mm']) for j in 'xyz'])
    assert (middle>=a-.01).all() and (middle<=b+.01).all()
    assert not p['verified_position_mm'] and not p['verified_fit']
    assert set(p['pet_rows'].split())=={r['pet_row'] for r in loose if r['group']==p['group']}
    for k in p['pet_rows'].split():
        assert (p['status'],p['host'])==(data['audit'][k]['status'],data['audit'][k]['host'])
print('Reconciled 24 pieces with 17 previous catalogue rows. 11 engine / bay, 6 rack-local, 7 conditional.')

routes=list(csv.DictReader(open('routes.csv')))
stations=list(csv.DictReader(open('stations.csv')))
assert len(routes)==len(data['routes'])==len({r['name'] for r in stations})==46
lengths=[r['nominal_mm'] for r in data['routes'] if r['nominal_mm']]
assert len(lengths)==26 and sum(lengths)==7040
def table(name):
    with open(name+'.csv') as f:
        return list(csv.DictReader(f))
circuits={k:table(k) for k in ('dme','wiring_body','body_extra','vehicle_front','vehicle_other','supplemental','additions','brake_audio','lighting96','conflict_traces','continuation','additions2')}
assert data['circuits']==circuits and sum(map(len,circuits.values()))==1115
assert len({tuple(r.values()) for rows in circuits.values() for r in rows})==1115
assert table('circuits')==[dict(group=k,**r) for k,rows in circuits.items() for r in rows]
assert data['decisions']==table('decisions') and len(data['decisions'])==14
for pin,target,contact in [(57,'BoostCycleValve','2'),(61,'BleederValve','2'),(11,'Climate control unit','K23'),
                           (38,'A/C pressure switch','1'),(8,'Cluster D100','II/6'),(79,'X1/1','4')]+[
                           (n,'Injector '+str(i),'2') for i,n in enumerate([3,4,5,32,33,31],1)]:
    path=[circuits['conflict_traces'][i] for i in data['pinPaths'][str(pin)]]
    assert all(r['variant']=='MY97 Turbo workshop' for r in path)
    assert any((target,contact) in [(r['source'],r['source_pin']),(r['target'],r['target_pin'])] for r in path)
assert '7' not in data['pinPaths'] and len(data['pinPaths']['46'])==4
assert {r['target'] for rows in circuits.values() for r in rows if r['source']=='Climate control unit' and r['source_pin']=='K11'}=={'Rear shift valve','Condenser blower'}
assert sum(r['confidence']=='cross-year estimate' for r in circuits['brake_audio'])==14
assert {(r['source_pin'],r['target_pin']) for r in circuits['supplemental'] if r['target']=='Driver window motor'}=={('1','2'),('2','1')}
assert all(None not in row and None not in row.values() for rows in circuits.values() for row in rows)
pins={r['source_pin'] for r in circuits['dme']}
assert len(pins)==53 and '7' not in pins and all(1<=int(k)<=88 for k in pins)
assert all('Japan only' in r['variant'] for r in circuits['dme'] if r['source_pin']=='9')
assert {r['function']:int(r['source_pin']) for r in circuits['dme'] if r['target']=='InjectorPlugs'}=={
    'Cylinder '+str(i):pin for i,pin in enumerate((3,4,5,32,33,31),1)}
plugs=table('plug_grid')
assert len(plugs)==len({p['name'] for p in plugs})==25
assert data['locations']==plugs+table('component_grid')
assert all(re.fullmatch(r'(?:[1-9]|1[0-8])[a-e][K-R]',r['grid']) for r in data['locations'])
assert {p['name']:p['contacts'] for p in plugs if p['grid']=='16cP'}=={'X3':'14','X60':'21'}
print(len(data['locations']),'vehicle grid entries including 25 plug locations checked.')
assert data['drawings']==table('vehicle_sheets') and len(data['drawings'])==33
assert data['electrical']['installed_harness'] is data['electrical']['conductor_continuity_verified'] is None
assert data['connections']==table('hose_connections') and len(data['connections'])==22
assert {r['interface'] for r in data['connections'] if r['endpoint_status']=='open'}=={'C','D'}
assert all(not r['verified_position_mm'] for r in data['connections'])
assert data['mounts']==table('mount_screen') and Counter(r['screen'] for r in data['mounts'])==dict(near=23,gap=1)
assert {r['piece'] for r in data['mounts']}=={r['piece'] for r in placements}
assert all(not r['verified_fit'] and not r['measured_mount_mm'] and float(r['max_pair_intersection_mm3'])==0
           and (r['screen']=='gap')==(r['piece']=='PET1110-1') for r in data['mounts'])
bundles=table('bundles')
points=table('bundle_stations')
assert len(bundles)==len(data['wires'])==len({s['name'] for s in points})==54
for r in data['wires']:
    assert set(r['reference_pins'].split())<=pins and set(r['context'].split())<=names and r['cut_length_mm'] is None
trees={}
for row,r in zip(routes+bundles,data['routes']+data['wires']):
    key=r['name']
    assert not r['verified_route'] and key not in trees
    assert all(str(r[k] if r[k] is not None else '')==v for k,v in row.items()),key
    m=parts[r['mesh']]
    assert (m['kind']=='Vehicle')==(r.get('frame')=='rack-local')
    v=np.frombuffer(base64.b64decode(m['p']),dtype='<i2').reshape(-1,3)/32
    f=np.frombuffer(base64.b64decode(m['f']),dtype='<u4')
    x=v[f[r['first']:r['first']+r['indices']]]
    assert len(x)==r['indices']>0
    np.testing.assert_allclose([x.min(0),x.max(0)],r['bounds'],atol=.02)
    path=[s for s in (stations if 'frame' in r else points) if s['name']==key]
    assert all(s.get('frame')==r.get('frame') and int(s['station'])==i for i,s in enumerate(path))
    p=np.array([[float(s[j+'_mm']) for j in 'xyz'] for s in path])
    arc=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]
    if 'frame' in r:
        np.testing.assert_allclose(arc,[float(s['arc_mm']) for s in path],atol=.0005)
    else:assert abs(arc[-1]-r['model_mm'])<.001
    assert np.all(np.diff(arc)>0) and abs(arc[-1]-r['model_mm'])<.007,key
    if r.get('nominal_mm'):assert abs(arc[-1]-r['nominal_mm'])<.02,key
    t=np.linspace(0,arc[-1],int(arc[-1]+2))
    trees[key]=cKDTree(np.column_stack([np.interp(t,arc,u) for u in p.T]))
print(len(stations),'stations and 46 viewer selections checked. 26 nominal lengths total 7040 mm.')
wires={r['name'] for r in bundles}
hoses={r['name'] for r in routes if r['frame']=='engine study'}
ww=table('wiring_pairs')
assert len(ww)==1431 and {frozenset((r['first_bundle'],r['bundle'])) for r in ww}==set(map(frozenset,combinations(wires,2)))
assert all(not r['measured_clearance_mm'] for r in ww)
print(len(ww),'wire pairs. Overlap flags by shared station',Counter(int(r['shared_stations'])>0 for r in ww if r['screen']=='overlap'))
# A minimum at a shared node can hide a second overlap along the same pair.
od={r['name']:float(r['display_od_mm']) for r in bundles}
for row in ww:
    if row['screen']!='overlap':continue
    k,l=row['first_bundle'],row['bundle']
    a,b=trees[k],trees[l]
    radius=(od[k]+od[l])/2
    hits=a.sparse_distance_matrix(b,radius-.01,output_type='coo_matrix')
    depth=np.minimum(np.minimum(hits.row,a.n-1-hits.row),np.minimum(hits.col,b.n-1-hits.col))
    if depth.size and max(depth)>2*radius:
        print('Interior bundle review',k,'/',l,'up to',int(max(depth)),'sampling steps from closer end')
    assert int(row['shared_stations']) or k.startswith('Bank ') or l.startswith('Bank '),(k,l)
hw=table('hose_wiring')
assert len(hw)==2376 and {(r['hose'],r['bundle']) for r in hw}=={(h,w) for h in hoses for w in wires}
assert all(float(r['lower_bound_display_mm'])>0 and not r['measured_clearance_mm'] for r in hw)
assert data['nearby']==[r for r in hw if r['screen']!='separated'] and len(data['nearby'])==6
spin=table('rotating_screen')
assert len(spin)==98 and {r['path'] for r in spin}==hoses|wires
assert all(float(r['lower_bound_display_mm'])>0 and not r['verified_clearance_mm'] for r in spin)
print(len(points),'stations for 54 bundles. 53 DME positions, circuit register, 24 mount checks and 22 connections reconciled.')
print('Hose to wire and rotation screens. Smallest model bounds in mm',
      min(float(r['lower_bound_display_mm']) for r in hw),min(float(r['lower_bound_display_mm']) for r in spin))
pairs=hits=0
for r,s in combinations(data['routes'],2):
    if r['frame']!=s['frame']:continue
    pairs+=1
    a,b=trees[r['name']],trees[s['name']]
    radius=(r['display_od_mm']+s['display_od_mm'])/2
    near=a.sparse_distance_matrix(b,radius-.01,output_type='coo_matrix')
    if not near.nnz:continue
    hits+=1
    da=np.minimum(near.row,a.n-1-near.row)
    db=np.minimum(near.col,b.n-1-near.col)
    depth=max(da.max(),db.max())
    print('Overlap near ends',r['name'],s['name'],int(depth),'sampling steps')
    assert depth<=2*radius+1,(r['name'],s['name'],depth)
assert pairs==947
print(pairs,'same-frame pairs screened at <=1 mm spacing.',hits,'end regions overlap. No solid clearance test.')
# Static review only. Sampling near surfaces misses contained runs and motion.
routed={r['mesh'] for r in data['routes']+data['wires']}
print('Surface flags in the display meshes, including intended contacts. No clearance credit.')
for m in data['objects']:
    if m['name'] in routed or m['kind'] in ('Option','rod','piston','liner','crank','Clutch','Flywheel','CamL','CamR',*data['valveFrames']):continue
    v=np.frombuffer(base64.b64decode(m['p']),dtype='<i2').reshape(-1,3)/32
    tri=v[np.frombuffer(base64.b64decode(m['f']),dtype='<u4').reshape(-1,3)]
    low,high=tri.min(1),tri.max(1)
    for r in data['routes']+data['wires']:
        if (m['kind']=='Vehicle')!=(r.get('frame')=='rack-local'):continue
        radius=r['display_od_mm']/2
        p=trees[r['name']].data[::3]
        a,b=m['bounds']
        idx=np.flatnonzero(((p>=np.array(a)-radius)&(p<=np.array(b)+radius)).all(1))
        if not idx.size:continue
        i,j=np.where(((p[idx,None]>=low-radius)&(p[idx,None]<=high+radius)).all(2))
        if not i.size:continue
        points=p[idx[i]]
        distance=np.linalg.norm(closest_point(tri[j],points)-points,axis=1)
        hit=idx[i[distance<radius-.2]]
        if hit.size:print('Surface' if 'frame' in r else 'Cable',r['name'],m['name'],'samples',hit.min(),hit.max(),'of',len(p))

assert not set(parts)&{'LooseRubberCap','LooseM6Screw','CoverFasteners'}
for state,expected in [('placed',(170,136,390)),('vehicle',(3,2,6)),('option',(7,7,7))]:
    records=[r for r in detail_rows if r['status']==state]
    groups={r['group']:int(r['group_examples']) for r in records}
    assert (len(records),len(groups),sum(groups.values()))==expected
    assert data['coverage'][state]==dict(zip(('rows','groups','examples'),expected))
    for r in records:
        k=r['pet_row']
        a=data['audit'][k]
        assert not r['verified_fit'] and not r['verified_position_mm']
        assert a['meshes']==r['group'] and a['status']==state and a['host']==r['host']
        assert set(a['related'].split())<=names and a['related']==r['related_meshes']
        assert a['rows'].split()==[row['pet_row'] for row in detail_rows if row['group']==r['group']]
        kind=parts[r['group']]['kind']
        assert (kind=='Vehicle')==(state=='vehicle') and (kind=='Option')==(state=='option')
        assert kind==parts[r['host']]['kind']
assert data['audit']['1699']['meshes']==data['audit']['1812']['meshes']
assert {r['group'] for r in detail_rows if 'repeated plates' in r['relation']}=={'PET1699','PET1923','PET1924'}
assert not data['audit']['2124']['meshes']
assert all(data['audit'][k]['meshes']=='ACSupport RecoveryPump' for k in ('1806','1807','2125','2126'))
for name,h in [('PET710',.5),('PET712',.7)]:
    np.testing.assert_allclose(np.diff(parts[name]['bounds'],axis=0),[[h,40,40]],atol=.002)
print('All 180 former detail rows indexed once. 145 distinct groups, including vehicle and equipment alternatives.')
assert len(data['inventory'])==57 and len(data['pet'])==2897
assert sum(p['evidence']=='turbo_explicit' for p in data['pet'])==181
assert {r['id'] for r in data['inventory'] if not r['meshes']}=={'M64B-CR-002','M64B-FW-002'}
for item in data['inventory']:
    assert set(item['meshes'].split())<=names and item['verified_fit'] is None
assert data['pet']==list(csv.DictReader(open('pet.csv')))
assert data['bench']['params']==json.loads(Path('assumptions.json').read_text())==model['calibration']['inputs']
print(len(names),'mesh names, 57 register entries, 2897 PET rows. No verified assembly fits.')

assert data['sources']==json.loads(Path('sources.json').read_text())
assert all(not d['transfer_to_M64'] for d in data['sources']['scans'])
assert len(data['sources']['scans'])==5
for scan in data['sources']['scans']:
    if scan['id']=='Impeller':assert scan['vertices']==624492
    else:
        pic=Path(scan['id']+'.png')
        assert pic.read_bytes()==(baseline/pic).read_bytes()
for filename in ('rpm.csv','warm_pull.csv','lift.csv','pet.csv','assumptions.json'):
    assert Path(filename).read_bytes()==(baseline/filename).read_bytes(),filename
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
    if g['kind'] not in ('rod','piston','liner','Vehicle','Option'):mesh_points(g['kind'],g['name'])
usd={p.GetName():p for p in stage.Traverse() if p.IsA(UsdGeom.Mesh)}
assert usd.keys()=={m['name'] for m in data['objects'] if m['kind'] not in ('Vehicle','Option')}
assert {k for k in usd if k.startswith('PET')}=={r['group'] for r in detail_rows if r['status']=='placed'}
assert all(usd[r['group']].GetDocumentation().startswith(r['label']) for r in detail_rows if r['status']=='placed')
assert usd['PET1849'].GetParent().GetName()=='Clutch0'
assert len(UsdGeom.Xform(usd['PET1849'].GetParent()).GetTimeSamples())==241
np.testing.assert_allclose(np.ptp(mesh_points('CaseR','PET166'),axis=0),[34,19,19],atol=.11)
for name,length in [('PET2127',15),('PET2128',40)]:
    points=mesh_points('AC',name)
    np.testing.assert_allclose([points[:,2].max(),points[:,2].min()],[-89,-89-length])
np.testing.assert_allclose(mesh_points('Assist','PET1960')[:,1].max(),-539.5)
guides=mesh_points('Barrels','AirDeflectors')
assert guides[:,2].min()>58 and guides[:,2].max()>63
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
    for sub in ['Clutch0','Flywheel0']:
        np.testing.assert_allclose(np.array(xf(sub,t)),np.array(shaft),atol=1e-9)
    for group,frames in data['valveFrames'].items():
        a,b,cc,d,y,z=frames[t*3]
        mat=np.array(xf(group+'0',t))
        expected=[[1,0,0,0],[0,a,cc,0],[0,b,d,0],[0,y,z,1]]
        assert np.max(np.abs(mat-expected))<6e-7
        if group.startswith('Valve'):
            phase=(t*3-e.cylinders[int(group[-1])-1]['fire'])%720
            lift=data['bench']['lift']['intake' if group[-2]=='I' else 'exhaust'][phase]
            assert abs(np.hypot(y,z)-lift)<2e-6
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

assert len(data['valveFrames'])==36
series=np.loadtxt('lift.csv',delimiter=',',skiprows=1,usecols=range(1,15))
assert series.shape==(721,14)
for i,cyl in enumerate(e.cylinders):
    for j,(key,peak) in enumerate(c.peaks.items()):
        v=series[:,1+i*2+j]
        np.testing.assert_allclose(v,np.take(data['bench']['lift'][key],(np.arange(721)-cyl['fire'])%720),atol=1e-6)
        np.testing.assert_allclose(v[(np.array(e.events[key])+cyl['fire'])%720],1,atol=1e-8)
        assert v[0]==v[-1] and v.min()==0
        mid=np.mean(e.events[key])
        dense=c.lift(np.arange(0,720,.1),key,peak)
        assert np.all(np.diff(dense[:int(mid*10)+1])>=-1.e-10)
        assert np.all(np.diff(dense[int(mid*10):])<=1.e-10)
        assert abs(dense.max()-peak)<1e-9
    assert abs(series[(360+cyl['fire'])%720,1+2*i]-.10-1.01)<1e-7
screen=np.loadtxt('crown_screen.csv',delimiter=',',skiprows=1)
np.testing.assert_allclose(screen[:,[2,4]]-screen[:,[1,3]],4,atol=1e-6)
assert s['measured_valve_seat_mm'] is None
for k,code,column in [('intake','I',2),('exhaust','E',4)]:
    actual=mesh_points('Valve'+code+'1','ValveHead'+code+'1')
    face=actual[actual[:,1]<230]
    assert np.min(face[:,1])<210 and np.max(face[:,1])>210
    assert screen[:,column-1].min()<0<screen[:,column].min()
    assert np.isclose(screen[:,column].min(),model['crown_display_test'][k]['after_mm'],atol=1.e-4)
    # Cross-check the actual USD front rim against the independent radial envelope calculation.
    a=np.radians(s['head_valve_proxies_mm_deg'][k][2])
    tip=np.array([e.cylinders[0]['x'],210,np.sign(a)*23.5])
    axis=np.array([0.,np.cos(a),np.sin(a)])
    rim=face[abs((face-tip)@axis)<.001]
    assert len(rim)>=36
    for t in range(241):
        p=rim+np.array(xf('Valve'+code+'10',t).Transform(origin))
        r=np.hypot(p[:,0]-tip[0],p[:,2])
        gap=p[:,1]-rows[3*t,0,6]-np.interp(r,[0,6,19,32,41,48,49],[41.3,41.3,39.5,36,31.8,31.8,30.5])
        assert gap.min()>=screen[t*3,column]-.005
print('Display crown screen checked against USD valve rims at 241 frames. No measured clearance assigned.')
print('12 valve curves, 36 animated components at 241 frames, 1 mm crossings, dial target and locked clutch passed.')
for line in c.speed_lines:
    q,pr,n=line.T
    v=c.speed(q,pr)
    inside=q>=np.interp(pr,*c.bound)
    assert np.array_equal(np.isfinite(v),inside)
    np.testing.assert_allclose(v[inside],n[inside])
assert np.isnan(c.speed(np.array([0,300,80,80]),np.array([1.4,1.5,.8,4]))).all()
np.testing.assert_allclose(c.air(np.array([c.ref_n]),c.retain)['charge_C'],45,atol=.001)
print('Digitised speed lines reproduced inside support. Outside points rejected. Charge anchor matched.')
rpm_rows=list(csv.DictReader(open('rpm.csv')))
warm_rows=list(csv.DictReader(open('warm_pull.csv')))
assert len(rpm_rows)==3555 and len(warm_rows)==3093
for case in c.params['cases']:
    n=np.arange(800,6721,5)
    s=c.run(n,case)
    mask=(n>=1100)&(n<=6250)
    assert c.rows(s)==data['bench']['cases'][case]
    for table,stored in [(s,rpm_rows),(c.thermal(s),warm_rows)]:
        assert c.rows(table)==[[float(row[k]) if row[k] else None for k in table] for row in stored if row['case']==case]
        assert all(not np.isinf(a).any() for a in table.values())
    for field in ['brake_Nm','brake_kW','fuel_kW','oil_kW','oil_rise_K','other_heat_kW']:
        assert np.array_equal(np.isfinite(s[field]),mask)
    ok=np.isfinite(s['k16_proxy_rpm'])
    assert np.all(np.diff(np.flatnonzero(ok))==1) and not ok[0] and ok[-1]
    assert np.nanmax(abs(np.diff(s['k16_proxy_rpm'])))<350
    np.testing.assert_allclose(s['brake_kW'][mask],curve[::5,2])
    np.testing.assert_allclose(s['cooler_kW'],s['total_air_g_s']*1.e-6*1005*(s['compressor_C']-s['charge_C']))
    np.testing.assert_allclose(s['fuel_kW'],s['brake_kW']+s['cooler_kW']+s['oil_kW']+s['other_heat_kW'])
    np.testing.assert_allclose(s['oil_kW'],s['assumed_supply_L_min']*.85*2.1*s['oil_rise_K']/60)
    assert s['pump_capacity_L_min'][n==6000]==65 and s['scavenge_capacity_L_min'][n==6000]==120
    ramp=c.thermal(s)
    assert c.rows(ramp)[::5]==data['bench']['ramps'][case]
    np.testing.assert_allclose(ramp['rpm'],n[mask])
    cap=11.5*2.1*.85+25
    np.testing.assert_allclose(np.diff(ramp['reservoir_C'])*cap/.05,(ramp['oil_kW']-ramp['rejected_kW'])[:-1],atol=1e-9)
    delta=max(abs(ramp['reservoir_C']-c.thermal(s,.025)['reservoir_C'][::2]))
    assert delta<.02
    print(case,'1185 rpm points, 1031 ramp steps, energy balance and range checks. Half-step change',round(delta,5),'K.')
