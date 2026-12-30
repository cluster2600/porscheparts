"""Verify the local sources and compare donor scans without transferring geometry."""
import json
from pathlib import Path
import subprocess
from hashlib import file_digest

import numpy as np
from pxr import Usd, UsdGeom
from PIL import Image

home=Path.home()
pet=home/'Documents/993-Turbo-Restomod-Research/2026-10-02-multilingual/missions/11-en-data/assets/pet-993-en.pdf'
book=Path('../993-turbo-estimates-20261229/review/booklet.pdf')
usd=Path('../993-turbo-20261227/Comparison.usdc')
links={}
def check(path,digest):
    with path.open('rb') as f:
        actual=file_digest(f,'sha256').hexdigest()
    if actual!=digest:
        raise ValueError(f'Changed evidence {path.name}')
    links[path.name]=digest

check(pet,'b67cf3586f9a92bee5ccc8e84462515231c84ddd23c610e4a2e739fedb1166aa')
check(book,'573f48c564014f501691c17e7444800eaa146eec731f600b339b274fc86e20f2')
check(home/'Downloads/P993-Manuel de Bord.pdf','830c01f09918d82d3907d9a7a5c849a7bf014446fd70cfb1bf2328895103c032')
check(usd,'0763f8336c57556a933c0fff5191ddebb1124edd51d836b0b737b2c522c0241f')
check(Path('../993-turbo-engine-20261229/SHA256SUMS'),'1bf516ca72b6b1fba12826507d309b7311b2b738ca25a98ca1db8c80a02532ea')
pages=subprocess.check_output(['pdftotext','-layout',str(pet),'-'],text=True).split('\f')
parts={35:'96410190510 99310117051',39:'96410190511',41:'99310720304',54:'99310403352 99310405352 99310540902',55:'99310541952',
    59:'99310501150 99310501250 99310536203',61:'99310554601 99310552900',62:'99310524751 99310524753',
    64:'99310554602 99310552900 99310524651 99310524653',67:'96410701114',69:'99320707051',73:'99320705803 99320720102',
    75:'96420722002',101:'99311002654',104:'99311063154 99311063052',106:'99311033053 99311034054 99311063356 99311063256 99360611400',
    139:'99321103955 99321104055',144:'99312301352 99312301452 99310712751 99310712851 99310700553 99310712553 99310712653 99310733953 99310733853'}
parts.update({
    86:'99311003252 99311011850 99978204390 99311036051',
    142:'90012300920 90021901500',160:'96430101055 99311606100',
    79:'96410626830 96410626832',93:'99970342240 90038200402',
    102:'111971911A',104:parts[104]+' 91160640700',
    338:'99331429013 99331423200 99331415302 99331418000',
    252:'90017502002 90017502001 90012302620 99951246300',
    256:'90007534502 90007534501 90007534302 90006733202',596:'54709222 99360201600 99360207300 99360206027',
    40:'91160611200',78:'99310603500',603:'99660610500',
    612:'99361202202 99361179900',613:'99361260902',
    622:'99360701610 99360701612 99361217317 96461211001',623:'99361217319 99361217318'})
assert 'M150' in pages[15] and 'Operation with leaded gas' in pages[15]
for page,group in parts.items():
    for number in group.split():
        assert number in ''.join(pages[page-1].split()),(page,number)

def obj(path):
    rows=path.read_bytes()
    points=np.fromstring(rows.split(b'\nf ',1)[0].replace(b'v ',b' '),sep=' ',dtype=float).reshape(-1,3)
    assert np.isfinite(points).all() and len(points)==rows.count(b'\nv ')+1
    return points
scans=[]
def review(name,points,scope):
    # Principal axes are limited to donor comparison. No fitting to the M64 frame.
    centered=points-points.mean(axis=0)
    axes=np.linalg.eigh(centered.T@centered)[1][:,::-1]
    proj=centered@axes
    span=np.ptp(proj,axis=0)
    img=np.zeros((180,300),int)
    scale=min(290/span[0],170/span[1])
    xy=np.rint((proj[:,:2]-(proj[:,:2].max(0)+proj[:,:2].min(0))/2)*scale+[149,89]).astype(int)
    np.add.at(img,(xy[:,1],xy[:,0]),1)
    mapped=np.clip(np.log1p(img)/np.log1p(np.percentile(img[img>0],95)),0,1)
    Image.fromarray((np.array([20,38,51])+mapped[:,:,None]*[155,183,169]).astype('uint8')).save(name+'.png')
    scans.append(dict(id=name,vertices=len(points),scope=scope,principal_spans_native_units=span.round(2).tolist(),transfer_to_M64=None))
    print(name,len(points),span.round(2))

cloud=home/'Library/Mobile Documents/com~apple~CloudDocs/Downloads'
for name,path,entry,label in [
    ('Case917',cloud/'917+engine+case+w+cyl+0.5mm.obj','917-engine-case-with-cylinders','Flat twelve · different case and register layout'),
    ('Head935',home/'Downloads/935+Xtreme+Cyl+head.obj','935-xtreme-cylinder-head','Billet head · no common head datum'),
    ('Drive',home/'Downloads/Fan+Drive+0.21mm.obj','fan-drive-0p21mm','Fan drive · engine identity and scale unresolved')]:
    record=json.loads(Path('../../catalog/scans/scan-'+entry+'.json').read_text())
    check(path,record['sha256'])
    review(name,obj(path),label)
fan=cloud/'Fan+0.5mm+back+not+lined+up+with+center.obj'
check(fan,'244d4caeb2c4ac4a692b650ec9d766bee2a8124335a0236a55a1d30c1b2b98ba')
impeller=obj(fan)
assert len(impeller)==624492
review('Impeller',impeller,'Fan sold as 935 · unregistered rear surface, no 993 shim or strap datum')
stage=Usd.Stage.Open(str(usd))
mesh=UsdGeom.Mesh.Get(stage,'/Comparison/Donor964_OpenScan')
points=np.asarray(mesh.GetPointsAttr().Get(),float)
assert len(points)==2400031
rear=points[(points[:,0]<-2360)&(points[:,0]>-3200)&(abs(points[:,1])<520)]
assert len(rear)>10000
review('Rear964',rear,'964 underside · cropped exterior, no internal datums')
print(len(parts),'PET pages,',sum(len(v.split()) for v in parts.values()),'part references')
Path('sources.json').write_text(json.dumps(dict(hashes=links,pet_pages=parts,scans=scans),indent=2,ensure_ascii=False)+'\n')
