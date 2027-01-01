"""Replay prior GT half-shaft poses against independent GKN travel and angle data."""
import csv
import hashlib
import json
import os
from pathlib import Path
import subprocess

HERE = Path(__file__).resolve().parent
BASE = HERE.parent / '993-turbo-damper-20261229'
PET = Path(os.environ['TWIN_993_PET'])
pins = {
    PET: 'b67cf3586f9a92bee5ccc8e84462515231c84ddd23c610e4a2e739fedb1166aa',
    BASE/'corners.csv': '5c86260d5c128cb08492ae2216c30748dcc7622aee50708c46fe4b971bc5d01d',
    BASE/'stroke-endpoints.csv': '92f3215a6a5c2980217432327cf018e2a0dc69258d3290e6dada6ba29c9d95e9',
}
for path, digest in pins.items():
    if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
        raise ValueError(f'Changed input {path}')

for page, marks in {
    '174': ['G64.51','Z = 42 : 11','31 : 9'],
    '188': ['22/40 %'],
    '193': ['31 : 9'],
    '234': ['M339','993 349 038 03','964 349 030 00','M 8 X 50'],
    '276': ['993 332 024 10','993 332 024 12','993 332 024 13','993 332 030 00','M 10 X 50'],
}.items():
    data = subprocess.check_output(['pdftotext','-layout','-f',page,'-l',page,str(PET),'-'], text=True)
    assert all(mark in data for mark in marks), page


def read(name):
    with (BASE/name).open() as stream:
        return list(csv.DictReader(stream))


grid, ends = read('corners.csv'), read('stroke-endpoints.csv')
assert len(grid) == 10044 and len(ends) == 124
# One plunging inboard, fixed outboard. Separate GKN family and Motorsport data.
# Each tuple holds inboard total stroke (mm), inner angle and outer angle (deg).
options = {
    'front': {'MS3K038': (16,None,None), 'MS3K002': (40,None,None), 'DO_AC': (50,26,47)},
    'rear': {'MS3N020': (16,None,None), 'MS3N014': (28,None,None), 'VL_AC': (50,22,47)},
}
rows = []
for corner in ('front_L','front_R','rear_L','rear_R'):
    axle = corner.split('_')[0]
    samples = [p for p in grid if p['corner'] == corner]
    for station, prefix in [('nominal',''),('low','low_'),('high','high_')]:
        for sweep in ('extended','centred'):
            poses = [(float(p[prefix+'plunge_mm']), float(p[prefix+'inner_cv_deg']),
                      float(p[prefix+'outer_cv_deg'])) for p in samples
                     if sweep == 'extended' or p['inside_centred_stroke'] == '1']
            # Endpoint file is left only. Rack reversal mirrors this set on the right.
            if sweep == 'centred' and station == 'nominal':
                poses.extend((float(p['plunge']),float(p['inner_cv']),float(p['outer_cv']))
                             for p in ends if p['axle'] == axle)
                sweep = 'centred_with_ends'
            span, inner, outer = zip(*poses)
            lo, hi = min(span), max(span)
            for candidate, (stroke, a, b) in options[axle].items():
                # Positive offset means initial extension relative to stroke midpoint.
                low = -stroke/2 - lo
                high = stroke/2 - hi
                rows.append(dict(corner=corner, station=station, sweep=sweep, samples=len(poses),
                    candidate=candidate, min_delta_mm=lo, max_delta_mm=hi, required_mm=hi-lo,
                    stroke_mm=stroke, centred_violations=sum(abs(s)>stroke/2 for s in span),
                    feasible_offset_min_mm=low if low<=high else None,
                    feasible_offset_max_mm=high if low<=high else None,
                    best_offset_mm=(low+high)/2 if low<=high else None,
                    best_end_margin_mm=(high-low)/2, inner_peak_deg=max(inner), outer_peak_deg=max(outer),
                    inner_limit_deg=a, outer_limit_deg=b,
                    angle_violations=None if a is None else sum(i>a or o>b for _,i,o in poses),
                    outer_over_22deg=sum(o>22 for o in outer),
                    rated_torque_at_pose_Nm=None, exact_fit_verified=None))
assert len(rows) == 72
for axle in options:
    left = [r for r in rows if r['corner']==axle+'_L']
    right = [r for r in rows if r['corner']==axle+'_R']
    assert right == [dict(r,corner=axle+'_R') for r in left]
assert all(r['angle_violations']==0 for r in rows if r['inner_limit_deg'])
assert all(r['best_end_margin_mm']<0 for r in rows if r['candidate']=='MS3K038')
clean = [{k: round(v,6) if isinstance(v,float) else v for k,v in r.items()} for r in rows]
with (HERE/'shafts.csv').open('w',newline='') as stream:
    writer = csv.DictWriter(stream,fieldnames=list(clean[0]))
    writer.writeheader()
    writer.writerows(clean)
loads = []
for crank in (712,890):
    combined = crank * (42/11) * (31/9)
    loads.append(dict(crank_Nm=crank, front_equal_40pct_front_Nm=round(combined*.4*.5,2),
                      rear_equal_5pct_front_Nm=round(combined*.95*.5,2),
                      rear_high_61pct_0pct_front_Nm=round(combined*.61,2)))
summary = dict(first_gear_loads=loads, status='kinematic_screen_only', installed_part=None, verified_capacity_Nm=None,
               measured_neutral_mm=None, measured_joint_limits=None, grid_rows=len(grid),
               left_endpoints=len(ends), source_sha256={p.name:d for p,d in pins.items()},
               extended_worst={k:min((r for r in clean if r['candidate']==k and r['sweep']=='extended'),
                                     key=lambda r:r['best_end_margin_mm'])
                               for axle in options.values() for k in axle})
(HERE/'shafts.json').write_text(json.dumps(summary,indent=2)+'\n')
