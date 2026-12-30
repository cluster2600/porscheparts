"""M64/60, engine-local millimetres. See README.md for evidence and limits."""
import csv
import json
from hashlib import sha256
from math import pi, radians, cos, sin, atan2, sqrt
from pathlib import Path

import numpy as np
from scipy.interpolate import PchipInterpolator, CubicHermiteSpline

base = Path('../993-turbo-20261226')
def checked(path, digest):
    data = path.read_bytes()
    if sha256(data).hexdigest() != digest:
        raise ValueError(f'Review changed reference {path}')
    return data

profile = json.loads(checked(base/'job/profile.json', 'f4f5b6274e4cb48b7aa2b0ba3f79485a8e5a2cea3b2a6124420813e95de45da0'))
gpu = json.loads(checked(base/'gpu993/inputs.json', '74c69294978fe83d111c7dc3a3b2eea61bec016bdaea2a67ced1af874c36f29d'))
spec, box = profile['engine'], profile['transmission']
assert spec['type']=='M64/60' and box['type']=='G64.51' and profile['id']==gpu['profile']
fd = box['rear_final']
ratios = [a/b*fd[0]/fd[1] for a,b in box['teeth_forward']]
np.testing.assert_allclose(ratios, gpu['gear_ratios_including_final'], atol=1e-12, rtol=0)
circ = gpu['grid']['circ_m'][1]
r = spec['stroke_mm']/2
area = pi*spec['bore_mm']**2/4
swept = area*2*r/1000
clearance = swept/(spec['compression_ratio']-1)
order = [1,6,2,4,3,5]
slots = [4,1,5,2,6,3]
rod = 127.
events = dict(intake=[348,603],exhaust=[124,365])
limit = 6720
cylinders = [dict(id=i,side=1 if i<=3 else -1,x=(slots.index(i)-2.5)*59,
                  fire=order.index(i)*120) for i in range(1,7)]

def motion(angle):
    """Wrist radius, displacement derivatives per radian, chamber cc."""
    a = radians(angle)
    s, c = sin(a), cos(a)
    q = sqrt(rod**2-(r*s)**2)
    y = r*c+q
    v = r*s+r*r*s*c/q
    acc = r*c+r*r*(c*c-s*s)/q+r**4*(s*c)**2/q**3
    return y, v, acc, clearance+(r+rod-y)*area/1000

def pose(kind, i, angle):
    if kind=='crank':
        return radians(angle), (0.,0.,0.)
    cyl = cylinders[i-1]
    x, side = cyl['x'], cyl['side']
    a = radians(angle-cyl['fire'])
    y, z = side*r*cos(a), side*r*sin(a)
    pin = side*motion(angle-cyl['fire'])[0]
    if kind=='rod':
        return atan2(-z,pin-y), (x,y,z)
    assert kind in ('piston','liner')
    return 0. if side==1 else pi, (x, pin if kind=='piston' else 0., 0.)

ink = np.loadtxt(Path('raw.csv'),delimiter=',',skiprows=1)
checked(Path('raw.csv'),'8f7fe5a62a75932468dc74eab28ba6a6b1bcee4de40c97f0db7e37eff9e5de5a')
n, t, p = ink[:,:3].T
k = pi/30000
peak, rated = spec['torque_rpm'], spec['power_rpm']
# Taper corrections to zero at 2000 and 3500, leaving the raw file intact.
lo = n<=peak
tlow = t[lo]+np.interp(n[lo],[2000,2500,3500,peak],
        [0,450-np.interp(2500,n,t),0,spec['torque_Nm']-np.interp(peak,n,t)])
mid = np.array([5000,5250,5500,rated])
tmid = np.r_[np.interp(mid[:-1],n,p),spec['power_kW']]/(mid*k)
nt, tt = np.r_[n[lo],mid], np.r_[tlow,tmid]
dt = PchipInterpolator(nt,tt).derivative()(nt)
dt[nt==peak],dt[-1] = 0,-tt[-1]/rated
torque_branch = CubicHermiteSpline(nt,tt,dt,extrapolate=False)
npow, pp = n[n>=rated], np.r_[spec['power_kW'],p[n>rated]]
dp = PchipInterpolator(npow,pp).derivative()(npow)
dp[0] = 0
power_branch = CubicHermiteSpline(npow,pp,dp,extrapolate=False)

def torque(rpm):
    if not n[0]<=rpm<=n[-1]:
        raise ValueError(f'No full-load curve at {rpm} rpm')
    return float(torque_branch(rpm) if rpm<=rated else power_branch(rpm)/(k*rpm))

def point(rpm):
    t = torque(rpm)
    return [rpm,t,k*rpm*t,4*pi*t*10/(6*swept),4*pi*t/6,4*r*rpm/60000]

def export():
    load = [point(i) for i in range(int(n[0]),int(n[-1])+1,25)]
    with open('full_load.csv','w',newline='') as f:
        w=csv.writer(f)
        w.writerow(['rpm','brake_Nm','brake_kW','BMEP_bar','mean_brake_J_per_cyl_cycle','mean_piston_m_s'])
        w.writerows(load)
    with open('cycle.csv','w',newline='') as f:
        w=csv.writer(f)
        w.writerow(['crank_deg','cylinder','relative_deg','pin_x_mm','pin_y_mm','pin_z_mm',
                    'wrist_y_mm','from_TDC_mm','volume_cc','inward_mm_per_rad','inward_mm_per_rad2',
                    'intake_1mm','exhaust_1mm'])
        for a in range(721):
            for c in cylinders:
                phase = (a-c['fire'])%720
                y,v,acc,vol = motion(phase)
                w.writerow([a,c['id'],phase,*pose('rod',c['id'],a)[1],c['side']*y,
                            r+rod-y,vol,v,acc,*[int(start<=phase<end) for start,end in events.values()]])
    data = dict(profile=profile['id'],engine=spec,transmission=box['type'],ratios=ratios,
                rolling_m=circ,order=order,cylinders=cylinders,events=events,limit=limit,
                illustrative_geometry_mm=dict(rod=rod,pitch=118,stagger=59,pin_offset=0),
                installed_transform=None,boost_map=None,cam_lift_curve=None,
                full_load_rpm=[int(n[0]),int(n[-1])],swept_cc=6*swept,clearance_cc_per_cylinder=clearance,
                boost_gauge_bar=dict(handbook_4_or_5_near_4000=0.7,design_reference=0.8))
    Path('model.json').write_text(json.dumps(data,indent=2)+'\n')
    return dict(**data,load=load,ink=ink.tolist(),motion=[motion(a) for a in range(360)])
