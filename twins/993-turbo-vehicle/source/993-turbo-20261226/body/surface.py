"""Separate internal consistency from physical calibration. All lengths in mm."""
import csv,json
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
import trimesh

body=trimesh.load('body-mm.ply',process=False)
q=json.loads(Path('quality.json').read_text())
assert body.body_count==1 and body.euler_number==2 and body.is_watertight and body.is_winding_consistent
assert q['physical_accuracy_mm'] is None and q['eligible_for_fitment_or_cfd'] is False
assert len(q['held_out_front_px'])==5 and max(q['held_out_front_px'].values())<22
# Every triangle closer than the nearest vertex has a vertex within one max edge of that distance.
pair=trimesh.load('mirrors-mm.ply',process=False)
assert pair.is_watertight and pair.is_winding_consistent and pair.body_count==2
grids=[(m,cKDTree(m.vertices),m.edges_unique_length.max()) for m in [body,pair]]
def distance(pt,mirror):
    body,tree,reach=grids[mirror]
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
        elif name in ('mirror_tip','mirror_base'):kind='mirror'
        pt=np.array([float(row[c+'_mm']) for c in 'xyz'])
        rows.append([name,kind,round(float(distance(pt,kind=='mirror')),2)])
with open('surface-check.csv','w',newline='') as f:
    w=csv.writer(f)
    w.writerow(['image_feature','group','unsigned_distance_to_mesh_mm'])
    w.writerows(rows)
assert len(rows)==61
for k in dict.fromkeys(r[1] for r in rows):
    group=[val for name,g,val in rows if g==k]
    print(k,len(group),'median max',np.round([np.median(group),max(group)],2))
assert max(v for name,k,v in rows if k=='deck review')<12

# Retain the comparison on the 13 landmarks never used as displacement anchors.
def by_name(path):
    with open(path) as f:
        return {r['image_feature']:float(r['unsigned_distance_to_mesh_mm']) for r in csv.DictReader(f) if r['group']=='body'}
first=by_name('baseline/surface-check.csv')
current=by_name('surface-check.csv')
with open('landmarks.csv') as f:
    groups={r['feature']:r['camera_fit_role'] for r in csv.DictReader(f)}
assert set(first)==set(current)==set(groups)
with open('landmark-change.csv','w',newline='') as f:
    out=csv.writer(f)
    out.writerow(['feature','surface_role','original_gap_mm','new_gap_mm','change_mm'])
    for name,role in groups.items():
        out.writerow([name,'anchor' if role=='tie' else 'check',first[name],current[name],round(current[name]-first[name],2)])
for group in ('all','check'):
    subset=[k for k in groups if group=='all' or groups[k]==group]
    assert len(subset)==(20 if group=='all' else 13)
    for data in (first,current):
        d=np.array([data[k] for k in subset])
        print(group,'median, RMS, max',np.median(d),np.sqrt(np.mean(d*d)),d.max())
