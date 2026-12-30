"""Separate internal consistency from physical calibration. All lengths in mm."""
import csv,json,hashlib
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
import trimesh
from pxr import Usd
body=trimesh.load('body-mm.ply',process=False)
q=json.loads(Path('quality.json').read_text())
assert body.body_count==1 and body.euler_number==2 and body.is_watertight and body.is_winding_consistent
assert q['physical_accuracy_mm'] is None and q['eligible_for_fitment_or_cfd'] is False
assert len(q['held_out_front_px'])==5 and max(q['held_out_front_px'].values())<22
# Every triangle closer than the nearest vertex has a vertex within one max edge of that distance.
tree=cKDTree(body.vertices)
reach=body.edges_unique_length.max()
def distance(pt):
    close=tree.query_ball_point(pt,tree.query(pt)[0]+reach+.001)
    ids=np.unique(body.vertex_faces[close])
    triangles=body.triangles[ids[ids>=0]]
    nearest=trimesh.triangles.closest_point(triangles,np.tile(pt,(len(triangles),1)))
    return np.linalg.norm(pt-nearest,axis=1).min()

rows=[]
for path in ['landmarks.csv','features.csv']:
    for row in csv.DictReader(open(path)):
        name=row['feature']
        kind=row.get('method','body')
        if name.startswith('slot_'):kind='deck review' if name.startswith('slot_2_') else 'deck fit'
        elif name=='mirror_tip':kind='mirror omitted'
        pt=np.array([float(row[c+'_mm']) for c in 'xyz'])
        rows.append([name,kind,round(float(distance(pt)),2)])
with open('surface-check.csv','w',newline='') as f:
    w=csv.writer(f)
    w.writerow(['image_feature','group','unsigned_distance_to_mesh_mm'])
    w.writerows(rows)
assert len(rows)==61
for k in dict.fromkeys(r[1] for r in rows):
    group=[val for name,g,val in rows if g==k]
    print(k,len(group),'median max',np.round([np.median(group),max(group)],2))
assert max(v for name,k,v in rows if k=='deck review')<12
src=Path('993-Turbo-3D.html').read_text()
raw=src.split('systems,frame}=')[1]
data=json.JSONDecoder().raw_decode(raw)[0]
assert len(data['cases'])==6561 and len(data['rows'])==445 and len(data['systems'])==20
assert data['systems']==json.loads(Path('systems.json').read_text())
assert src.count('<section ')==5 and '__BODY__' not in src and 'Valder137' in src
from base64 import b64decode
arrays=json.JSONDecoder().raw_decode(data['frame'].split('const DATA=')[1])[0]
assert len(arrays['points'])==48
assert np.array_equal(body.vertices,np.frombuffer(b64decode(arrays['vertices']),'<f4').reshape(-1,3))
assert np.array_equal(body.faces,np.frombuffer(b64decode(arrays['faces']),'<u4').reshape(-1,3))
assert np.array_equal(body.visual.vertex_colors[:,:3],np.frombuffer(b64decode(arrays['colors']),'u1').reshape(-1,3))
scene=Usd.Stage.Open('993-Turbo.usdc')
geom=scene.GetPrimAtPath('/Drive/Car/PhotoEstimate')
assert np.array_equal(body.vertices,np.array(geom.GetAttribute('points').Get()))
assert not scene.GetCompositionErrors()
glb=trimesh.load('993-Turbo.glb',force='mesh',process=False)
assert len(glb.faces)==len(body.faces)
assert 'Valder137' in Path('993-Turbo.glb').read_bytes()[:8192].decode('utf8','ignore')
print("All replay mesh and data checks passed")
