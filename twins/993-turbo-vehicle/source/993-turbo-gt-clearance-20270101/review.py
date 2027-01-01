"""Cross-check the private GT revision and its reports without declaring physical readiness."""
from pathlib import Path
import csv,hashlib,json,re
from urllib.parse import unquote,urlparse
from pxr import Usd,UsdGeom as G
import numpy as np

def read(p):
    with open(p) as f:return list(csv.DictReader(f))

def digest(p):
    with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

previous=Path('../993-turbo-gt-sleeper-20270101')
for f in ['Standard.usdz','Standard.usdc','Basis.usdc']:
    assert digest(f)==digest(previous/f),f
stage=Usd.Stage.Open('GTSleeper.usdc')
cache=G.XformCache(0)
inv=cache.GetLocalToWorldTransform(stage.GetPrimAtPath('/Turbo/Engine')).GetInverse()
def vertices(k):
    p=stage.GetPrimAtPath('/Turbo/Engine/'+k)
    m=np.asarray(cache.GetLocalToWorldTransform(p)*inv)
    return (np.asarray(G.Mesh(p).GetPointsAttr().Get())@m[:3,:3]+m[3,:3])*1000

house=read('housing-contacts.csv')
added={(r['modified_mesh'],r['against']) for r in house if r['frame_zero']=='new'}
assert added=={('CaseL0/ShellL','Wiring0/EarthEyes'),('Seals0/CylinderBaseRings','CaseL0/SeatsL'),('Seals0/CylinderBaseRings','CaseR0/SeatsR')},added
# Check the three new static neighbours independently at their model planes.
# This is an uncompressed land and a grounding pad, not a seal or continuity test.
rings=vertices('Seals0/CylinderBaseRings')
for side,bank in [(1,'L'),(-1,'R')]:
    seat=vertices('Case'+bank+'0/Seats'+bank)
    y=rings[:,1]*side
    assert abs(y[y>0].min()-119.73)<.001 and abs((seat[:,1]*side).max()-119.73)<.001
eyes=vertices('Wiring0/EarthEyes')
target=eyes[np.linalg.norm(eyes-[179,75,85],axis=1)<10]
roof=vertices('CaseL0/ShellL')
assert len(target)>8 and abs(target[:,2].min()-84)<.001 and np.any(abs(roof[:,2]-84)<.001)
print('Original standard package identical. Seal land and eyelet contact planes checked.')
prior=read(previous/'sweep.csv')
now=read('sweep.csv')
extras=read('internal.csv')
assert len({(r['moving'],r['against']) for r in now+extras})==114
assert sum(int(r['gt_contact_samples'])>0 for r in prior)==22
assert sum(int(r['old_contact_samples'])>0 for r in extras)==52
assert not any(int(r['gt_contact_samples']) for r in now)
assert not any(int(r['revised_contact_samples']) for r in extras)
assert all(not r['physical_mm'] for r in now)
routes=read('routing-review.csv')
formerly=[r for r in routes if r['prior']=='True']
assert len(formerly)==20 and sum(r['status']=='separated' for r in formerly)==17
assert all(r['status']=='seat' or float(r['gap_mm'])>0 for r in routes)
assert len(read('seats.csv'))==5 and len(read('blades.csv'))==546
assert all(r['old_cut_mm']=='' or abs(float(r['difference_mm']))<.001 or r['label']=='107-20/30' for r in read('service-paths.csv'))
assert len(read('awd_loads.csv'))==144
assert all(not r['verified_input_capacity_Nm'] for r in read('awd_loads.csv'))
assert not json.load(open('awd.json'))['capacity_verified']
print('114 distinct moving pairs, five terminal faces, 20 previous flags, 546 blade samples and 144 AWD cases checked.')
for doc in Path().glob('*.md'):
    for u in re.findall(r'\]\(([^)]+)\)',doc.read_text()):
        ref=urlparse(u)
        if ref.scheme in ('file',''):
            assert Path(unquote(ref.path)).exists(),(doc,u)
print('Local report links OK.')
