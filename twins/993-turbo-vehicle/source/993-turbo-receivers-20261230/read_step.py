"""Inspect STEP solids with the local OCCT binding, then tessellate."""
from pathlib import Path
import json, numpy as np
from build123d import import_step, Compound, export_step
from itertools import combinations
run=Path(Path('active.txt').read_text().strip())
assembly=import_step(run/'model.step')
ref=import_step('../993-turbo-mounts-20261230/CAD/SupportGroup_study.step')
vol=json.loads((run/'report.json').read_text())['parts']
solids=assembly.children
assert {s.label for s in solids}==set(vol) and len(ref.solids())==32
arrays={}
for p in solids:
    assert p.is_valid and abs(p.volume-vol[p.label])<.01
    v,f=p.tessellate(.065,.12)
    arrays[p.label+'_p']=np.array([tuple(a) for a in v])
    arrays[p.label+'_t']=np.array(f)
    print(p.label,len(f))
np.savez('shelf.npz',**arrays)
contacts=[]
for p,q in [*combinations(solids,2),*((a,b)for a in solids for g in ref.children for b in g.children)]:
    a,b=p.bounding_box(),q.bounding_box()
    if any(m<n-1e-6 or o<l-1e-6 for l,m,n,o in zip(a.min,a.max,b.min,b.max)):continue
    gap=p.distance_to(q)
    if gap>.00001:continue
    common=p.intersect(q)
    overlap=sum(s.volume for piece in common or [] for s in piece.solids())
    print('touch',p.label,q.label,overlap)
    contacts.append([p.label,q.label,overlap])
    assert overlap<.00001
assert len(contacts)==8
Path('contacts.json').write_text(json.dumps(contacts,indent=2)+'\n')

# Preserve the two subassemblies and their units for direct CAD inspection.
combined=Compound(children=[assembly,ref],label="Illustrative mount stack")
assert export_step(combined,'SupportAndRearStructure.step')
read=import_step('SupportAndRearStructure.step')
assert read.is_valid and len(read.solids())==37
assert abs(read.volume-combined.volume)<.01
for expected,reloaded in zip(combined.solids(),read.solids(),strict=True):
    assert abs(expected.volume-reloaded.volume)<.01
    for field in ('min','max'):
        a=getattr(expected.bounding_box(),field)
        b=getattr(reloaded.bounding_box(),field)
        assert (a-b).length<.001
print('Read back 37 solids, volume and location agreement')
