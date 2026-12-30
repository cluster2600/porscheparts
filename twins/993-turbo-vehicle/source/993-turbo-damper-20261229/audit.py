"""Verify the local drawing set, replay donor measurements and bound their use."""
from pathlib import Path
import hashlib
import json
import subprocess
import sys

import numpy as np
from pxr import Usd, UsdGeom

from carrier_photo import measured, reconstruct

out=Path(__file__).resolve().parent
src=out.parent/'993-turbo-estimates-20261229'
pdf=Path.home()/'Documents/993-Turbo-Restomod-Research/2026-10-02-multilingual/missions/11-en-data/assets/pet-993-en.pdf'
scan=out.parent/'993-turbo-20261227'/'Comparison.usdc'
expected={
    pdf:'b67cf3586f9a92bee5ccc8e84462515231c84ddd23c610e4a2e739fedb1166aa',
    scan:'0763f8336c57556a933c0fff5191ddebb1124edd51d836b0b737b2c522c0241f',
    src/'estimates.py':'22bb037d1af71f57d97d8d772d9fe268c795b22003432521a94e9e38ce495c23',
    src/'references.py':'a5f1b89c17b59d7a81a3a785f19f2c34164080c2e3b6bda30b7fca684bf6f1ef',
    src/'estimates.json':'15bd6b58af569f33e4fcf5d0917f50bc3fd2777611cc0a76e43c56a2a77d18eb',
    src/'review/workshop-II.pdf':'0b92f9e21a122f3c7acf7245226528ece531ad2b42099e415d1a030a7c65ad04',
    src/'review/workshop-III.pdf':'2a4f6e527649e7dd0106bacb7d6344fb166b02bc3cc8ee2a337d54e908840779',
    src/'review/TI7-16.pdf':'b51f7e4a7251f1919f4a38deadb1b54a38c42afc42a01da5dbcb75815364e977',
    src/'sources/gkn.pdf':'b6f1f3159ce716cff22e26ff3b6d2625d828606f14675368ff01dcae9961e160'}
for path,digest in expected.items():
    with path.open('rb') as stream:
        if hashlib.file_digest(stream,'sha256').hexdigest()!=digest:
            raise ValueError('Source changed '+path.name)

sys.path.insert(0,str(src))
from estimates import sample
stage=Usd.Stage.Open(str(scan))
points=np.asarray(UsdGeom.Mesh.Get(stage,'/Comparison/Donor964_OpenScan').GetPointsAttr().Get(),float)
assert points.shape==(2400031,3)
donor=sample(points)
old=json.loads((src/'estimates.json').read_text())
assert donor==old['donor']
details=donor['rear']
step=np.mean([d['longitudinal_step_mm'] for d in details])
inner=np.mean([d['inner']['station_mm'] for d in details])
assert abs(step-(old['shafts'][2]['x1_mm']-old['shafts'][2]['x2_mm']))<1e-6
assert abs(inner-old['shafts'][2]['y1_mm'])<1e-6

def page(path,n):
    text=subprocess.check_output(['pdftotext','-f',str(n),'-l',str(n),'-layout',str(path),'-'],text=True)
    return ''.join(text.split()).replace('.','')

catalogue={234:['96434903000','99334903803'],268:['99333115501','99333115601'],
           276:['99333203000','99333202412','99333202413'],284:['99333350300']}
for n,parts in catalogue.items():
    assert all(number in page(pdf,n) for number in parts),(n,parts)
ti=src/'review/TI7-16.pdf'
assert '99333305139' in page(ti,1) and '96433310582' in page(ti,3)
assert measured['tip_rms_px']<4 and measured['ear_rms_px']<5

# Body drawing 5-11 at 4600 px long side. Check P15 X against a separate raster pick.
p13,p15,p14=155,503,738
aft=(p15-p13)*590.6/(p14-p13)
stations={p['point']:p['x_mm'] for p in old['mounts']}
difference=aft-(stations['P13']-stations['P15'])
assert abs(difference)<10
report=dict(verdict='Estimate-only kinematic study. No measured Turbo pickup, end stop or CV capacity.',
            inputs={p.name:d for p,d in expected.items()},pet_pages=catalogue,
            scan='964 open underside in registered donor coordinates from Comparison.usdc',
            scan_vertex_count=len(points),scan_rear_shafts=details,transferred_assumptions_mm=dict(
                rear_longitudinal_step=step,rear_inner_station=inner),
            transfer_of_964_damper=False,p15_aft_of_p13_check_mm=aft,p15_difference_mm=difference,
            carrier_estimate=measured,calibration_checks=[reconstruct(f) for f in (1200,1700)],
            turbo_measurements=dict(eye=None,top_axis=None,stop_engagement=None,full_droop=None,
                                    cv_neutral_position=None,cv_axial_range=None))
(out/'audit.json').write_text(json.dumps(report,indent=2,allow_nan=False)+'\n')
print(report['verdict'], 'Donor rods replayed on',len(points),'vertices')
