"""Check exchange units, geometry, drive synchronisation and inspection data."""
import csv,json,hashlib
from pathlib import Path
from base64 import b64decode
import numpy as np
import trimesh
from pxr import Usd,UsdGeom
body=trimesh.load('body-mm.ply',process=False)
pair=trimesh.load('mirrors-mm.ply',process=False)
src=Path('993-Turbo-3D.html').read_text()
raw=src.split('systems,frame}=')[1]
data=json.JSONDecoder().raw_decode(raw)[0]
assert len(data['cases'])==6561 and len(data['rows'])==445 and len(data['systems'])==20
assert data['systems']==json.loads(Path('systems.json').read_text())
assert src.count('<section ')==9 and '__BODY__' not in src and 'Valder137' in src

arrays=json.JSONDecoder().raw_decode(data['frame'].split('const DATA=')[1])[0]
assert len(arrays['points'])==48

assert '\n;(()=>{' in src
assert all(token not in src for token in ['__REVIEW__','__PHOTO__','__ENGINE__','__PAGE__','__AREA'])
scene=Usd.Stage.Open('993-Turbo.usdc')
assert not scene.GetCompositionErrors() and UsdGeom.GetStageMetersPerUnit(scene)==.001
glb=trimesh.load('993-Turbo.glb',force='scene',process=False)
bare=trimesh.load('exterior.glb',force='scene',process=False)
assert len(glb.geometry)==6 and set(bare.geometry)=={'PhotoEstimate','MirrorEstimates'}
assert 'Valder137' in Path('993-Turbo.glb').read_bytes()[:10000].decode('utf8','ignore')
def check(a,name,path,centre=None):
    v=np.frombuffer(b64decode(a['vertices']),'<f4').reshape(-1,3)
    f=np.frombuffer(b64decode(a['faces']),'<u4').reshape(-1,3)
    geom=scene.GetPrimAtPath('/Drive/Car/'+path)
    assert np.array_equal(v,np.array(geom.GetAttribute('points').Get()))
    assert np.array_equal(f.flatten(),np.array(geom.GetAttribute('faceVertexIndices').Get()))
    assert np.linalg.norm(np.frombuffer(b64decode(a['normals']),'<f4').reshape(-1,3),axis=1).min()>.99
    colors=np.frombuffer(b64decode(a['colors']),'u1').reshape(-1,3)
    if centre is None:
        m=body if name=='PhotoEstimate' else pair
        assert np.array_equal(v,m.vertices) and np.array_equal(f,m.faces)
        assert np.array_equal(colors,m.visual.vertex_colors[:,:3])
        assert np.array_equal(bare.geometry[name].vertices,glb.geometry[name].vertices)
    else:
        hub=scene.GetPrimAtPath('/Drive/Car/'+name)
        assert np.array_equal(hub.GetAttribute('xformOp:translate').Get(),centre)
        assert len(hub.GetChild('Gauge').GetAttribute('xformOp:rotateY').GetTimeSamples())==445
        v=v+centre
    assert np.allclose(v[:,[0,2,1]]*[.001,.001,-.001],glb.geometry[name].vertices,rtol=0,atol=5e-7)
    assert np.array_equal(f,glb.geometry[name].faces)

check(arrays,'PhotoEstimate','PhotoEstimate')
check(arrays['mirrors'],'MirrorEstimates','MirrorEstimates')
assert len(arrays['wheels'])==4
for a,name in zip(arrays['wheels'],['FrontLeft','FrontRight','RearLeft','RearRight']):
    check(a,name,name+'/Gauge/Display',a['centre'])
for path in ['../gpu993/drive.csv','../gpu993/returned.bin','../gpu993/inputs.json']:
    assert hashlib.sha256(Path(path).read_bytes()).hexdigest()+'  '+Path(path).name in Path('../gpu993/SHA256SUMS').read_text()
review=json.JSONDecoder().raw_decode(src.split('shifts,energy,epa}=')[1])[0]
assert review['slices']==json.loads(Path('sections.json').read_text())
assert review['projection']==json.loads(Path('projection.json').read_text())
assert len(review['intervals'])==17 and len(review['shifts'])==9
assert max(float(r['t130_140_s']) for r in review['shifts'])<4.8
assert abs(float(review['energy']['residual_J']))<50
assert abs(235.214583/float(review['epa']['combined_us_mpg'])-float(review['epa']['combined_L_per_100km']))<.01
assert review['projection']['n_check']==17 and review['projection']['physical_accuracy_mm'] is None
assert len([r for r in csv.DictReader(open('seams.csv')) if r['role']=='check'])==21
print('All six meshes, units, wheel animation, dashboard, drive and comparison records verified.')
