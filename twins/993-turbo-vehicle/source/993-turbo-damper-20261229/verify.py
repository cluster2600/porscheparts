"""Recheck saved poses, symmetry, alignment at zero and sensitivity to grid spacing."""
import csv
import json

import numpy as np
from sweep import OUT, calibrate, clearance_model, diameter, norm, racks, ref, travel, tyre_distance

result=json.loads((OUT/'motion.json').read_text())
with (OUT/'corners.csv').open() as stream:
    rows=list(csv.DictReader(stream))
assert len(rows)==2*len(travel)*(len(racks)+1)==10044
index={(r['corner'],int(r['travel_mm']),int(r['rack_mm'])):r for r in rows}
assert len(index)==len(rows)
fs,p,fit=calibrate()
front=fs[0]
assert abs(front(0,p.x[3])['yaw']-front()['yaw']-20)<1e-6
assert abs(front(0,-p.x[3])['yaw']-front()['yaw']+18.25)<1e-6
outer=front(0,-60)
assert abs((2272+outer['hub'][0])/np.sin(-np.radians(outer['yaw']))+112.5-diameter/2)<1e-4
assert result['confirmed_travel_stops'] is None and result['verified_mounts'] is None
assert result['cv_limits'] is None and result['measured_clearances'] is None
for i,f in enumerate(fs):
    entry=result['axles'][i]
    axle=entry['axle']
    w=ref['wheels'][i]
    r=w['diameter_mm']/2
    np.testing.assert_allclose(tyre_distance(np.array([[0,0,0],[r+3,0,0],[r-2,0,0]]),w),[228.6,3,-2],atol=1e-8)
    neutral=index[axle+'_L',0,0]
    assert abs(float(neutral['camber_deg'])*60-(-20,-70)[i])<=(10,15)[i]
    assert abs(float(neutral['axle_toe_equal_travel_deg'])*60-(5,20)[i])<=(5,10)[i]
    print(axle, 'closure mm',entry['max_closure_mm'])
    initial=f()
    rods=norm(initial['pins']-initial['ends'],axis=1)
    for t in travel:
        for rack in ([0] if i else racks):
            left=index[axle+'_L',t,rack]
            right=index[axle+'_R',t,-rack]
            for key in ['steer_heading_deg','hub_y_mm','outer_y_mm']:
                assert abs(float(left[key])+float(right[key]))<1e-6
            for key in ['camber_deg','fixed_rack_toe_change_deg','inner_cv_deg','outer_cv_deg','lip_mm','plunge_mm']:
                assert left[key]==right[key]
            assert bool(left['toe_in_deg'])==(rack==0)
            assert abs(float(left['shaft_mm'])-float(left['plunge_mm'])-initial['shaft'])<1e-5
            if t%10 or rack%10:
                continue
            v=f(t,rack)  # independent zero seed
            assert max(abs(norm(v['pins']-v['ends'],axis=1)-rods))<1e-6
            assert abs(float(left['camber_deg'])-v['camber'])<1e-6
            axis=v['R'][:,1]
            line=v['outer']-v['inner']
            cv=np.degrees(np.arctan2(norm(np.cross(axis,line)),axis@line))
            assert abs(float(left['outer_cv_deg'])-cv)<1e-6
    fine=clearance_model(i,initial,step=1)
    for k in ('lip','tyre_strut','tyre_arm','rim_suspension','shaft_arm','shaft_damper','drive_spring','arm_spring','arm_damper','outer_cv'):
        event=entry['extrema_left'][k][int(k=='outer_cv')]
        t,r=event['travel'],event['rack']
        near=[]
        for z in range(max(-80,t-2),min(80,t+2)+1):
            for s in ([0] if i else range(max(-60,r-2),min(60,r+2)+1)):
                v=f(z,s)
                near.append(v[k] if k=='outer_cv' else fine(v)[k])
        best=(max if k=='outer_cv' else min)(near)
        print(k,round(event['value'],4),'refined',round(best,4))
        assert abs(event['value']-best)<(.05 if k=='outer_cv' else .3)
    hits=[r for r in rows if r['corner']==axle+'_L' and float(r['lip_mm'])<0]
    print('lip overlap samples',len(hits),'first bump',min(int(r['travel_mm']) for r in hits))
    budget=entry['screen']
    assert abs(budget['within']['required_shock_mm']-budget['stroke_mm'])<1e-6
    assert budget['full']['required_shock_mm']>budget['stroke_mm']
    assert budget['within']['required_plunge_mm']<=budget['full']['required_plunge_mm']
    assert all(int(r['inside_centred_stroke'])==int(abs(float(r['compression_mm']))<=budget['stroke_mm']/2)
               for r in rows if r['corner'].startswith(axle))
with (OUT/'stroke-endpoints.csv').open() as stream:
    stops=list(csv.DictReader(stream))
assert len(stops)==124
for row in stops:
    i=int(row['axle']=='rear')
    v=fs[i](float(row['travel_mm']),float(row['rack_mm']))
    sign=1 if row['boundary']=='bump' else -1
    assert abs(v['compression']-sign*(51.5,54.5)[i])<1e-5
    assert abs(v['plunge']-float(row['plunge']))<1e-5

zero=fs[1]()
pin=zero['ends'][2]-zero['foot']
assert abs(pin@(zero['top']-zero['foot']))<1e-5
assert abs(zero['pins'][2,2]-zero['ends'][2,2])<1e-7
for t in travel:
    v=fs[1](t)
    delta=v['R']@zero['R'].T
    for k in ('foot','outer'):
        np.testing.assert_allclose(v[k],v['hub']+delta@(zero[k]-zero['hub']),atol=1e-6)
    np.testing.assert_allclose(v['ends'][2]-v['foot'],delta@pin,atol=1e-6)
assert abs(result['axles'][1]['carrier']['droop_motion_ratio']-.86)<.05
assert result['plunge_limits'] is None and result['confirmed_rack_limits'] is None
print('Verified 124 comparison endpoints, arm 2 eye constraint and mirrored records')
print('All numerical checks passed')
