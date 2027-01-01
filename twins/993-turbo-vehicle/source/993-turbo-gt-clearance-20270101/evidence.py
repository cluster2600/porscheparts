"""Admission checks on the previous GT study's inspection regions. No scan fit."""
import csv, hashlib, json, subprocess
import os
from pathlib import Path
import numpy as np
from pxr import Usd, UsdGeom as G
import trimesh as tm

here = Path(__file__).resolve().parent
root = here.parents[1]
cache = Path(os.environ['TWIN_964_REVIEW'])
pet = Path(os.environ['TWIN_993_PET'])
handbook = Path(os.environ['TWIN_993_DOCUMENTS']) / 'P993-Manuel de Bord.pdf'
body = here.parent/'993-turbo-20261226/body/body-mm.ply'
gt = here.parent/'993-turbo-gt-sleeper-20270101/GTSleeper.usdc'
pose = json.loads((root/'twins/964-chassis/derived/scan-recalage-20260925.json').read_text())
ref = json.loads((root/'catalog/scans/scan-964-widebody-underside.json').read_text())
source = Path(os.environ['TWIN_964_SCAN'])
hashes = {}

def check(path, expected):
    with path.open('rb') as f:
        digest = hashlib.file_digest(f,'sha256').hexdigest()
    if digest != expected:
        raise ValueError('Source changed, review '+path.name)
    hashes[path.name] = digest

check(gt,'8b87261b6723fce15318d072b9a6bc1923f3759f9c4585f60b2e4927f948bbe4')
check(body,'7b9d6ca623dbc74cafc40199771b26b87b619f338d1dc282f5affe2330eab6db')
check(pet,'b67cf3586f9a92bee5ccc8e84462515231c84ddd23c610e4a2e739fedb1166aa')
check(handbook,'830c01f09918d82d3907d9a7a5c849a7bf014446fd70cfb1bf2328895103c032')
check(source,ref['sha256'])
assert pose['source_sha256'] == ref['sha256'] and not pose['structural_datums_registered']
for name in ('verts_vehicle.npy','faces.npy'):
    check(cache/name,pose['outputs'][name])
v = np.load(cache/'verts_vehicle.npy')
f = np.load(cache/'faces.npy')
assert v.shape==(2400031,3) and f.shape==(4684929,3) and np.isfinite(v).all()
assert f.min()==0 and f.max()==len(v)-1
# Check raw coordinates against the rounded archived tyre-frame transform.
with source.open() as obj:
    xyz = np.array([[float(k) for k in next(obj).split()[1:]] for _ in range(500)])
mat = np.array(pose['vehicle_transform']).reshape(4,4)
residual = abs(xyz @ mat[:3,:3].T + mat[:3,3] - v[:len(xyz)]).max()
assert residual < .003

def pages(path):
    extracted = subprocess.check_output(['pdftotext','-layout',str(path),'-']).decode()
    return {n:''.join(p.split()).lower() for n,p in enumerate(extracted.split('\f'),1)}

catalogue = pages(pet)
anchors = {10:['g64.51'],54:['99310403352','99310405352'],90:['99360612200','99311041556','99311004051','99311004052'],
           101:['96411095002','93011025602','700mm'],102:['111971911a'],104:['99311033751','99360610301','99311011352','99311011451'],
           106:['99311033053','99311034054','99360611400'],191:['96433902101','96430211206'],
           234:['99334903803'],276:['99333202410','99333202412','99333202413'],
           404:['99351251100','99351250100','99351262901'],596:['99360209200','91160209100','99360206027'],
           622:['99360701610','99360701612']}
for page, tokens in anchors.items():
    for token in tokens:
        assert token in catalogue[page],(page,token)
book = pages(handbook)
assert all(k in book[124] for k in ('540nm','76,4mm','3600cm3'))

s = Usd.Stage.Open(str(gt))
assert G.GetStageMetersPerUnit(s)==1.
points = np.asarray(G.Mesh.Get(s,'/Turbo/Exterior/body').GetPointsAttr().Get())*1000
body_error = abs(points-tm.load(body,process=False).vertices).max()
assert len(points)==170980 and body_error < .001
windows = ('Engine/SleeperInduction','Engine/Cooler0/Matrix','Trim/RearMetalGrille','Engine/Heads0/Casting',
           'Engine/CaseL0/ShellL','Engine/CaseR0/ShellR','Powertrain/Gearcase','RunningGear/Centre','Powertrain/FrontDrive')
bbox = G.BBoxCache(0,['default','render','proxy'])
# This broad phase overcounts. A zero excludes even an overlapping triangle
# box in these independent frames. A positive result proves no identity.
lo = np.minimum.reduce([v[f[:,i]] for i in range(3)])
hi = np.maximum.reduce([v[f[:,i]] for i in range(3)])
rows = []
for window in windows:
    box = bbox.ComputeWorldBound(s.GetPrimAtPath('/Turbo/'+window)).ComputeAlignedBox()
    a,b = np.array([box.GetMin(),box.GetMax()])*1000
    assert (a<b).all()
    xy=(hi[:,0]>=a[0])&(lo[:,0]<=b[0])&(hi[:,1]>=a[1])&(lo[:,1]<=b[1])
    xyz=xy&(hi[:,2]>=a[2])&(lo[:,2]<=b[2])
    row=dict(prim=window,**{axis+'_'+side:round(float(n),3) for side,corner in [('min',a),('max',b)] for axis,n in zip('xyz',corner)},
             donor_xy_boxes=int(xy.sum()),donor_xy_highest_z=round(float(hi[xy,2].max()),3),
             donor_xyz_boxes=int(xyz.sum()),registered_993_clearance_mm=None)
    rows.append(row)
    print(window,row['donor_xy_highest_z'],row['donor_xyz_boxes'])
assert all(not r['donor_xyz_boxes'] for r in rows[:3])
with (here/'evidence.csv').open('w',newline='') as out:
    w=csv.DictWriter(out,fieldnames=rows[0])
    w.writeheader()
    w.writerows(rows)
files=[source.name]
report=dict(sha256=hashes,pet_anchors=anchors,raw_meshes=files,body_roundtrip_max_mm=float(body_error),
            raw_to_archived_sample_max=float(residual),structural_registration=None,dimensional_fit=None)
(here/'evidence.json').write_text(json.dumps(report,indent=2)+'\n')
