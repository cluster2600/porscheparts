"""993 Turbo suspension study. Everything calculated here is conditional on a proxy linkage."""
import csv
import hashlib
import json
from pathlib import Path
from math import sin, tan, radians, degrees

import numpy as np
from scipy.optimize import root, least_squares, brentq
from carrier_photo import placement, reconstruct, measured
from scipy.spatial.transform import Rotation
from scipy.interpolate import PchipInterpolator

OUT = Path(__file__).resolve().parent
SOURCE = OUT.parent/'993-turbo-estimates-20261229'
BODY = OUT.parent/'993-turbo-20261226'/'body'


def checked(path, digest):
    if hashlib.sha256(path.read_bytes()).hexdigest()!=digest:
        raise ValueError(f'Input changed: {path}')
    if path.suffix=='.json':
        return json.loads(path.read_text())


est = checked(SOURCE/'estimates.json','15bd6b58af569f33e4fcf5d0917f50bc3fd2777611cc0a76e43c56a2a77d18eb')
ref = checked(SOURCE/'evidence.json','9dadca5e7976a80a0c3995261e41389dede0e974355ef419309ccf9f1d3ea94d')
spec = checked(BODY/'pdf/verified-data.json','629b18ed86d5c2996b810f1f1c3fd4a228d73c30aea32860f271aa5118ad55f7')
diameter = spec['body']['FR_132_din_kerb_mm']['turning_diameter']
mounts = {r['point']:np.array([r[k+'_mm'] for k in 'xyz']) for r in est['mounts'] if r['side']=='L'}
shaft = {r['shaft']:np.array([[r[k+i+'_mm'] for k in 'xyz'] for i in '12']) for r in est['shafts'] if r['side']!='R'}
assert est['status']=='estimate' and ref['unavailable']['shaft_centres'] is None
norm = np.linalg.norm


def linkage(rear=False, tie_y=550., rack_z=265., rear_offset=np.zeros((5,3)), arm_x=-114., choice=None):
    """Left-hand kinematics. Right side mirrors Y and uses the opposite rack command."""
    w = ref['wheels'][int(rear)]
    x,y,z = w['x_mm'],w['track_mm']/2,w['display_unloaded_z_mm']
    hub = np.array([x,y,z])
    # Match the static wheel rotation Rz(toe) Rx(camber) in layout.py.
    base = Rotation.from_euler('ZX',[-w['toe_in_minutes']/60,-w['camber_minutes']/60],degrees=True).as_matrix()
    def point(dx,b,h):
        return np.array([x+dx,b,h],float)
    lower = point(0,y-113,w['diameter_mm']/2-83)
    upper = point(0,y-108,w['diameter_mm']/2+75)
    if rear:
        # Placeholder brackets from the prior LSA diagram, located relative to P13 and P14.
        a,b = mounts['P13'],mounts['P14']
        fixed = np.array([a+[-89,-142.5,-14], b+[235,-170.5,-217],
                          b+[155,-173.5,-199],b+[198,-139.5,0],a+[-52,-148.5,172]])
        fixed += rear_offset
        ends = np.array([lower,lower,point(-64,y-115,w['diameter_mm']/2-62),
                         point(-13,y-106,w['diameter_mm']/2+77),point(36,y-112,w['diameter_mm']/2+61)])
        top = mounts['P15'].copy()
        bottom,ends[2],_=placement(top,hub,base,w['ET_mm'],**(choice or {}))
    else:
        fixed = np.array([mounts['P5']+[0,-131,-37],mounts['P3']+[-37,-81,-38],
                          point(-123,315,rack_z)])
        ends = np.array([lower,lower,point(arm_x,tie_y,266)])
        bottom = upper
        top = mounts['P4'].copy()
        # P4 is a forward reference bore. Constrain steering-axis caster separately.
        top[0] = lower[0]-(top[2]-lower[2])*tan(radians(5+20/60))
    lengths = norm(fixed-ends,axis=1)
    normal = (top-bottom)/norm(top-bottom)
    u = np.cross(normal,[0,1,0])
    u /= norm(u)
    perps = np.array([u,np.cross(normal,u)])
    inner,outer = shaft['Rear' if rear else 'Front']
    def pose(q,travel,rack):
        center = hub+[q[0],q[1],travel]
        rot = Rotation.from_rotvec(q[2:]).as_matrix()
        pins = fixed.copy()
        if not rear:
            pins[2,1] -= rack
        moved = (ends-hub)@rot.T+center
        foot = rot@(bottom-hub)+center
        return center,rot,pins,moved,foot
    def residual(q,travel,rack):
        center,rot,pins,moved,foot = pose(q,travel,rack)
        e = norm(moved-pins,axis=1)-lengths
        return e if rear else np.r_[e,perps@rot.T@(top-foot)]
    def solve(travel=0.,rack=0.,seed=None):
        p = root(residual,np.zeros(5) if seed is None else seed,args=(travel,rack),
                 options={'xtol':1e-10,'diag':[1,1,250,250,250]})
        err = max(abs(p.fun))
        if not np.isfinite(p.fun).all() or err>1e-5 or not np.isfinite(p.x).all():
            raise ValueError((rear,travel,rack,err,p.x))
        center,rot,pins,moved,foot = pose(p.x,travel,rack)
        wheel = rot@base
        axis = wheel[:,1]
        cv = rot@(outer-hub)+center
        line = cv-inner
        length = norm(line)
        def angle(n):
            return degrees(np.arccos(np.clip(line@n/length,-1,1)))
        return dict(q=p.x,hub=center,R=wheel,pins=pins,ends=moved,foot=foot,top=top,
                    outer=cv,inner=inner,err=err,camber=-degrees(np.arcsin(axis[2])),
                    yaw=degrees(np.arctan2(-axis[0],axis[1])),inner_cv=angle([0,1,0]),
                    outer_cv=angle(axis),shaft=length,plunge=length-norm(outer-inner),
                    shock=norm(top-foot),compression=norm(top-bottom)-norm(top-foot))
    return solve




# Fig. 5, generic 993 rear axle. Approximate changes in arcminutes, never absolute alignment.
travel_ref = np.arange(-80,81,20)
toe_ref = np.array([-38,-25,-15,-7,0,6,14,23,35])
cam_ref = np.array([17,14,10,5,0,-5,-11,-18,-25])

def offsets(dz):
    return np.column_stack([np.zeros(5),[dz[5]]*3+[dz[6]]*2,dz[:5]])

def residual(dz,choice):
    f=linkage(True, rear_offset=offsets(dz),choice=choice)
    vals=[f(z) for z in travel_ref]
    return np.r_[[-v['yaw']*60-10 for v in vals]-toe_ref,
                 [v['camber']*60+70 for v in vals]-cam_ref, offsets(dz).ravel()/15]

def steer(params):
    x,y,z,rack=params
    f=linkage(tie_y=y,rack_z=z,arm_x=x)
    outer=f(0,-60)
    turn=2*((outer['hub'][0]-ref['wheels'][1]['x_mm'])/sin(radians(-outer['yaw']))+ref['wheels'][0]['width_mm']/2)
    return [f(0,rack)['yaw']-f()['yaw']-20, f(0,-rack)['yaw']-f()['yaw']+18.25,
            (f(1)['yaw']-f(-1)['yaw'])*10,(turn-diameter)/400]

def fit_rear(choice=None):
    # 42-22 tightening reference assumed at nominal ride. Make arm 2 level here.
    v=linkage(True,choice=choice)()
    shift=v['ends'][2,2]-v['pins'][2,2]
    def error(six):
        return residual(np.insert(six,2,shift),choice)
    fit=least_squares(error,[24,18,-40,-26,6,-4],bounds=(-65,65),ftol=1e-8)
    fit.x=np.insert(fit.x,2,shift)
    if not fit.success or max(abs(fit.fun[:18]))>4:
        raise ValueError('Rear fit outside comparison window',fit.fun[:18])
    return linkage(True,rear_offset=offsets(fit.x),choice=choice),fit


def calibrate():
    p=root(steer,[-125,550,223,43])
    assert max(abs(p.fun))<1e-7
    x,y,z,rack20=p.x
    rear,fit=fit_rear()
    return [linkage(arm_x=x,tie_y=y,rack_z=z),rear],p,fit


def arch(rear,shift=0):
    """Intersect observed edge rays with the pre-cut body width envelope."""
    uv=np.array(obs['arch_cutouts'][int(rear)][1:-1])
    az,el,roll,z,u,v=pose[:6]
    sa,se,sr=np.sin([az,el,roll])
    ca,ce,cr=np.cos([az,el,roll])
    out=np.array([sa*ce,ca*ce,se])
    right=np.array([-ca,sa,0])
    up=np.cross(out,right)
    axes=np.stack((right*cr+up*sr,right*sr-up*cr,-out))
    eye=np.array([-1136,0,600])-np.array([u,v,z])@axes
    f,k=pose[-2:]
    raw=(uv-[600,401.5])/f
    xy=raw.copy()
    for _ in range(8):
        xy=raw/(1+k*(xy*xy).sum(1)[:,None])
    rays=np.c_[xy,np.ones(len(xy))]@axes
    waist=PchipInterpolator(*zip(*[(-3640,0),(-3322,100),(-3260,455),(-3150,660),(-3000,785),
                 (-2670,874),(-2450,897.5),(-2210,890),(-1887,842),(-1650,815),
                 (-1100,803),(-720,807),(-415,825),(0,849),(291,825),(530,753),
                 (735,607),(854,390),(905,265),(923,110),(1240,0)]))
    depth=885 if rear else 820
    for _ in range(15):
        lip=eye+rays*((depth-eye[1])/rays[:,1])[:,None]
        depth=waist(lip[:,0])-.00034*np.maximum(430-lip[:,2],0)**2+shift
    assert len(lip)==13 and max(abs(lip[:,1]-depth))<.001
    return lip


obs=checked(BODY/'observations.json','0b2d96fae0ca9a27341881cc641a1b92fedfdad521ad3a1c4625b4a88c432c2e')
pose=checked(BODY/'quality.json','86cbc95eecd0e24f3930db8c406e403bac4db9b23249e3df1f8d02e90caa1bfa')['pose']
checked(BODY/'reconstruct.py','9fb865aea51115598cb24b6595ff30a6ec8434b84ef09f78484d55cd18637ccd')
checked(BODY/'fit.py','2308a1c1ea8ce0035f9e3ec9c0db587c09128c3d4a272ae8e90d6bdbb573b74a')
checked(SOURCE/'layout.py','9c4baed7ed37943cfccf5c309d4a7e1dbf2a75b0073ba72376f525ea8f93be4b')


def tyre_distance(points,w):
    # Smooth prior section across tread grooves. Fold about wheel midplane.
    r,t,b=w['diameter_mm']/2,w['width_mm']/2,w['rim_mm']/2
    rho=np.hypot(points[:,0],points[:,2])
    y=abs(points[:,1])
    section=[(228.6,0),(228.6,b),(234,b+4),(r-43,t),(r-15,t-6),(r-4,t-19),(r,t-29),(r,0)]
    distance=np.full(len(y),np.inf)
    inside=np.ones(len(y),bool)
    for (x0,y0),(x1,y1) in zip(section,section[1:]):
        dx,dy=x1-x0,y1-y0
        x,h=rho-x0,y-y0
        a=np.clip((x*dx+h*dy)/(dx*dx+dy*dy),0,1)
        distance=np.minimum(distance,(x-dx*a)**2+(h-dy*a)**2)
        inside &= dx*h<=dy*x
    return np.where(inside,-1,1)*np.sqrt(distance)


def seat_centre(rear,neutral):
    # Separate PSS10 geometry comparison, upper face 195–210 mm above eye, 12 mm plate.
    return 202.5-6 if rear else .37*neutral['shock']


def clearance_model(rear,initial,step=2,seat_override=None):
    w=ref['wheels'][int(rear)]
    lips=[]
    for shift in (0,-15,15):
        edge=arch(rear,shift)
        lips.append(np.vstack([np.linspace(a,b,1+int(np.ceil(norm(b-a)/step))) for a,b in zip(edge,edge[1:])]))
    # Sample the barrel, coil envelope and both seats in the damper frame.
    n=round(144/step)
    theta=np.linspace(0,2*np.pi,n,endpoint=False)
    seat=seat_centre(rear,initial) if seat_override is None else seat_override
    top_gap=.07*initial['shock']
    arm_radii=np.array([18]*5 if rear else [23,23,13])
    stroke=np.linspace(0,1,1+int(800/step))[:,None]
    def measure(v):
        bottom=v['foot']
        length=v['shock']
        axis=(v['top']-bottom)/length
        u=np.cross(axis,[1,0,0])
        u/=norm(u)
        ring=np.cos(theta)[:,None]*u+np.sin(theta)[:,None]*np.cross(axis,u)
        top=length-top_gap
        assert top>seat+12
        surfaces=[]
        for a,b,r in [(0,seat-6,29),(seat-6,seat+6,76),(seat+6,top-6,68),
                      (top-6,top+6,76),(top+6,length,17)]:
            if not rear and r==76 and a==seat-6:
                # Resolve the narrow barrel edge against the lower perch in the upright frame.
                phi=np.linspace(0,2*np.pi,int(720/step),endpoint=False)
                tangent=np.cross(axis,v['R'][:,0])
                tangent/=norm(tangent)
                circle=np.cos(phi)[:,None]*tangent+np.sin(phi)[:,None]*np.cross(axis,tangent)
                count=1+round(24/step)
            else:
                circle,count=ring,1+int(np.ceil((b-a)/(4*step)))
            heights=np.linspace(a,b,count)
            surfaces.append((bottom+heights[:,None,None]*axis+circle*r).reshape(-1,3))
        links=np.linspace(v['pins'],v['ends'],1+int(500/step)).reshape(-1,3)
        assert norm(v['pins']-v['ends'],axis=1).max()<500
        points=(np.vstack([*lips,*surfaces,links])-v['hub'])@v['R']
        d=tyre_distance(points,w)
        g=np.minimum.reduceat(d[:-len(links)],np.cumsum([0]+list(map(len,lips))))
        def arm_gap(values):
            return (values[-len(links):].reshape(-1,len(arm_radii))-arm_radii).min()
        # Smooth annulus of the previous barrel. Excludes spokes, flange and rotor.
        q=points[sum(map(len,lips)):]
        dr=abs(np.hypot(q[:,0],q[:,2])-223.3)-5.3
        dy=abs(q[:,1])-w['rim_mm']/2
        rim=np.hypot(np.maximum(dr,0),np.maximum(dy,0))+np.minimum(np.maximum(dr,dy),0)
        loc=lips[0][np.argmin(d[:len(lips[0])])]
        # Distance from sampled shaft centreline to each finite capsule axis and housing centres.
        pts=v['inner']+stroke*(v['outer']-v['inner'])
        assert norm(pts[-1]-pts[0])<800
        def segment(a,b):
            h=b-a
            q=pts-a
            t=np.clip((q@h)/(h@h),0,1)
            dist=norm(q-t[:,None]*h,axis=1)
            return np.array([dist.min()-16,dist[0]-51,dist[-1]-51])
        arms=np.array([segment(a,b) for a,b in zip(v['pins'],v['ends'])])-arm_radii[:,None]
        damper=segment(bottom,v['top'])-29
        # Signed capped-cylinder distances for the coil envelope and both spring seats.
        def drum(points,a,b,r):
            axial=(points-bottom)@axis
            x=norm(points-bottom-axial[:,None]*axis,axis=1)-r
            y=np.maximum(a-axial,axial-b)
            return np.hypot(np.maximum(x,0),np.maximum(y,0))+np.minimum(np.maximum(x,y),0)
        def coils(points):
            return np.minimum.reduce([drum(points,seat-6,seat+6,76),drum(points,seat+6,top-6,68),
                                      drum(points,top-6,top+6,76)])
        dist=coils(pts)
        spring=np.array([dist.min()-16,dist[0]-51,dist[-1]-51])
        link_coil=coils(links).reshape(-1,len(arm_radii)).min(axis=0)-arm_radii
        link_body=drum(links,0,seat-6,29).reshape(-1,len(arm_radii)).min(axis=0)-arm_radii
        if rear:
            link_body[2]=np.inf  # Shared arm 2 stud and damper eye.
        gaps=np.vstack([arms,damper,spring])
        row,col=np.unravel_index(gaps.argmin(),gaps.shape)
        return dict(arm_spring=link_coil.min(),arm_damper=link_body.min(),
                    struck=int(link_coil.argmin()),body_arm=int(link_body.argmin()),lip=g[0],lip_minus15=g[1],lip_plus15=g[2],tyre_strut=g[3],tyre_arm=arm_gap(d),
                    rim_suspension=min(arm_gap(rim),rim[:-len(links)].min()),
                    shaft_arm=arms[:,0].min(),shaft_damper=damper[0],cv_arm=arms[:,1:].min(),
                    cv_damper=damper[1:].min(),drive_spring=spring.min(),minimum_drive=gaps[row,col],
                    nearest_drive=['shaft','inner CV','outer CV'][col]+' / '+
                      (['arm 1','arm 5','arm 2','arm 3','arm 4','damper','spring'] if rear else ['P5 arm','P3 arm','tie rod','damper','spring'])[row],
                    closest=loc)
    return measure


travel=range(-80,81,2)
racks=range(-60,61,2)
metrics='camber yaw toe_delta inner_cv outer_cv shaft plunge shock compression lip lip_minus15 lip_plus15 tyre_strut tyre_arm rim_suspension shaft_arm shaft_damper cv_arm cv_damper drive_spring minimum_drive arm_spring arm_damper'.split()
geometry='hub R pins ends foot top inner outer closest'.split()


def encode(obj):
    if isinstance(obj,np.ndarray):
        return obj.tolist()
    if isinstance(obj,np.generic):
        return obj.item()
    raise TypeError(type(obj))


def save_csv(name,rows):
    with (OUT/name).open('w',newline='') as fh:
        table=csv.DictWriter(fh,fieldnames=rows[0].keys())
        table.writeheader()
        for row in rows:
            table.writerow({k:round(float(x),7) if isinstance(x,(float,np.floating)) else x for k,x in row.items()})


def sensitivity(v,rear,span):
    # Keep the upright fixed. Perturb the inboard station to match the alternative static span.
    inner,outer=shaft['Rear' if rear else 'Front'].copy()
    inner[1]=outer[1]-np.sqrt(span**2-(outer[0]-inner[0])**2)
    line=v['outer']-inner
    length=norm(line)
    unit=line/length
    return [degrees(np.arccos(np.clip(j,-1,1))) for j in (unit[1],unit@v['R'][:,1])]+[length-span]


# Separate catalogue screens. These strokes do not locate either stop on this car.
b8=[524.-421.,484.-375.]
vl_plunge=50.


def limits(d,mode):
    values=list(d.values())
    def interval(k):
        return [min(v[k] for v in values),max(v[k] for v in values)]
    c=interval('compression')
    p=interval('plunge')
    return dict(case=mode,positions=len(values),required_shock_mm=c[1]-c[0],compression_mm=c,
                required_plunge_mm=p[1]-p[0],delta_mm=p,
                hypothetical_50mm_neutral_interval_mm=[-p[0],vl_plunge-p[1]],
                peak_inner_deg=interval('inner_cv')[1],peak_outer_deg=interval('outer_cv')[1],
                camber_deg=interval('camber'),toe_delta_deg=interval('toe_delta'),
                min_lip_mm=interval('lip')[0],min_shaft_damper_mm=interval('shaft_damper')[0],
                min_drive_spring_mm=interval('drive_spring')[0],min_arm_spring_mm=interval('arm_spring')[0],
                min_arm_damper_mm=interval('arm_damper')[0])


def compare_stroke(f,rear,data,stops,endpoints,gap):
    half=b8[rear]/2
    rack_grid=[0] if rear else racks
    valid={k:v for k,v in data.items() if abs(v['compression'])<=half}
    intervals={}
    for r in rack_grid:
        assert np.all(np.diff([data[r,t]['compression'] for t in travel])>0)
        intervals[r]=[brentq(lambda t:f(t,r)['compression']-goal,-80.,80.) for goal in [-half,half]]
        for t,label in zip(intervals[r],['droop','bump']):
            v=f(t,r)
            v.update(gap(v))
            v['toe_delta']=data[r,0]['yaw']-v['yaw']
            valid[r,t]=v
            endpoints.append(dict(axle=ref['wheels'][rear]['axle'],side='L',rack_mm=r,
                boundary=label,travel_mm=t,**{k:v[k] for k in metrics}))
    for r in rack_grid:
        a,b=intervals[r]
        c,d=intervals[-r]
        stops.append(dict(axle=ref['wheels'][rear]['axle'],rack_mm=r,
            b8_full_stroke_mm=half*2,left_min_mm=a,left_max_mm=b,right_min_mm=c,right_max_mm=d,
            common_min_mm=max(a,c),common_max_mm=min(b,d)))
    return dict(stroke_mm=half*2,neutral_assumption='centred, zero reserve, illustrative',
                straight_mm=intervals[0],all_rack_common_mm=[max(x[0] for x in intervals.values()),
                min(x[1] for x in intervals.values())],full=limits(data,'extended grid'),
                within=limits(valid,'centred comparison with endpoints and interior 2 mm grid'))


def rear_cases(rear,fit):
    cases=[('nominal',{}),('f1200',dict(photo=reconstruct(1200))),('f1700',dict(photo=reconstruct(1700))),
           ('clock0',dict(clock=0)),('clock-15',dict(clock=-15)),('hat5',dict(hat=5)),('hat11',dict(hat=11))]
    records=[]
    for label,choice in cases:
        f,adjustment=fit_rear(choice) if choice else (rear,fit)
        static=f()
        gap=clearance_model(True,static)
        alternatives=[clearance_model(True,static,seat_override=h) for h in (189.,204.,.37*static['shock'])]
        for t in travel:
            v=f(t)
            g=gap(v)
            low,high,old=[test(v)['drive_spring'] for test in alternatives]
            records.append(dict(case=label,travel_mm=t,eye_x_mm=v['foot'][0],eye_y_mm=v['foot'][1],eye_z_mm=v['foot'][2],
               peak_fit_error_arcmin=max(abs(adjustment.fun[:18])),shock_mm=v['shock'],shaft_damper_mm=g['shaft_damper'],
               drive_seat195_mm=low,drive_seat202_5_mm=g['drive_spring'],drive_seat210_mm=high,
               arm_spring_mm=g['arm_spring'],arm_damper_mm=g['arm_damper'],
               drive_old_fraction_mm=old,cv_damper_mm=g['cv_damper'],tyre_strut_mm=g['tyre_strut'],
               inside_centred_stroke=int(abs(v['compression'])<=b8[1]/2)))
    return records


def sweep():
    audit=json.loads((OUT/'audit.json').read_text())
    assert audit['carrier_estimate']==measured and audit['transfer_of_964_damper'] is False
    fs,p,fit=calibrate()
    model=dict(status='estimated quasi-static kinematics only',units='mm, degrees',
               confirmed_travel_stops=None,confirmed_rack_limits=None,cv_limits=None,plunge_limits=None,
               measured_clearances=None,verified_mounts=None,
               travel_mm=list(travel),rack_mm=list(racks),steer_calibration=p.x,rear_bracket_delta=offsets(fit.x),
               centre_endpoints=shaft['Centre'],centre_span=norm(shaft['Centre'][1]-shaft['Centre'][0]),
               centre_span_change=0.,axles=[])
    packet=dict(strokes=b8,axles=[], travel=list(travel),racks=list(racks),centre=shaft['Centre'])
    rows,comparison,checkpoints,stops,endpoints=[],[],[],[],[]
    for rear,f in enumerate(fs):
        w=ref['wheels'][rear]
        axle=w['axle']
        zero=f()
        assert abs(zero['camber']*60-w['camber_minutes'])<1e-7
        assert abs(-zero['yaw']*60-w['toe_in_minutes'])<1e-7 and abs(zero['plunge'])<1e-8
        bounds=est['shafts'][2*rear]
        assert bounds['shaft'].lower()==axle and bounds['side']=='L'
        gap=clearance_model(rear,zero)
        if rear:
            alt_seats=[clearance_model(True,zero,seat_override=h) for h in (189.,204.,.37*zero['shock'])]
        prev=OUT.parent/'993-turbo-travel-20261229'/'linkage-comparison.csv'
        checked(prev,'0d85f3afecfd1c9d7b9304db497e7f7b2ce63f825a8b1eae92e8af2ce6811327')
        with prev.open() as stream:
            old={int(a['travel_mm']):a for a in csv.DictReader(stream) if a['axle']==axle}
        data={}
        for r in ([0] if rear else racks):
            seed=None
            y0=f(0,r)['yaw']
            for t in travel:
                v=f(t,r,seed)
                # A near-zero seed collapses MINPACK's initial trust radius at neutral.
                seed=v['q'] if norm(v['q'])>1e-7 else None
                v.update(gap(v))
                if rear:
                    v['seat_cases']=[g(v)['drive_spring'] for g in alt_seats]
                v['toe_delta']=y0-v['yaw']
                for tag in ['low','high']:
                    v[tag]=sensitivity(v,rear,bounds[tag+'_mm'])
                assert abs(np.linalg.det(v['R'])-1)<1e-8
                for key in [(r,t-2),(r-2,t)]:
                    if key in data:
                        adjacent=data[key]
                        assert norm(v['hub']-adjacent['hub'])<4 and norm(v['R']-adjacent['R'])<.08
                data[r,t]=v
                if r==0:
                    alt=old[t]
                    j=(t+80)//20
                    comparison.append(dict(axle=axle,travel_mm=t,raw_camber_deg=alt['raw_camber_deg'],raw_toe_deg=alt['raw_toe_deg'],
                        fitted_camber_deg=v['camber'],fitted_toe_deg=-v['yaw'],
                        raw_outer_cv_deg=alt['raw_outer_cv_deg'],fitted_outer_cv_deg=v['outer_cv'],
                        figure5_camber_change_min=cam_ref[j] if rear and t%20==0 else None,
                        figure5_toe_change_min=toe_ref[j] if rear and t%20==0 else None))
        for (r,t),v in data.items():
            other=data[-r,t]
            for side,sign in [('L',1),('R',-1)]:
                row=dict(corner=axle+'_'+side,travel_mm=t,rack_mm=r*sign,steer_heading_deg=sign*v['yaw'],
                         toe_in_deg=-v['yaw'] if not r else None,
                         axle_toe_equal_travel_deg=-v['yaw']-other['yaw'] if not r else None,
                         fixed_rack_toe_change_deg=v['toe_delta'],nearest_drive=v['nearest_drive'],
                         inside_centred_stroke=int(abs(v['compression'])<=b8[rear]/2))
                labels=['1','5','2','3','4'] if rear else ['P5','P3','tie rod']
                row.update(coil_nearest_link=labels[v['struck']],damper_nearest_link=labels[v['body_arm']])
                row.update({k+('_deg' if k in ('camber','inner_cv','outer_cv') else '_mm'):v[k] for k in metrics if k not in ('yaw','toe_delta')})
                for key in ['hub','outer','closest','foot']:
                    for axis,value in zip('xyz',v[key]*[1,sign,1]):
                        row[key+'_'+axis+'_mm']=value
                for tag in ['low','high']:
                    row.update(dict(zip([tag+'_'+k for k in ['inner_cv_deg','outer_cv_deg','plunge_mm']],v[tag])))
                rows.append(row)
                if t in (-80,-40,0,40,80) and r in (-60,0,60):
                    checkpoints.append(row)
        extrema={}
        for k in metrics:
            def event(func):
                r,t=func(data,key=lambda i:data[i][k])
                return dict(value=data[r,t][k],travel=t,rack=r)
            extrema[k]=[event(min),event(max)]
        assert all(np.isfinite([v[k] for k in metrics]).all() for v in data.values())
        assert max(v['err'] for v in data.values())<1e-5
        curve=[data[0,t] for t in travel]
        for mode in ['low','high']:
            a=np.array([v[mode] for v in data.values()])
            extrema[mode+'_span_case']={'static_mm':bounds[mode+'_mm'],'peak_inner_deg':a[:,0].max(),
                                        'peak_outer_deg':a[:,1].max(),'plunge_mm':[a[:,2].min(),a[:,2].max()]}
        info=dict(axle=axle,states=len(data),static={k:data[0,0][k] for k in geometry+metrics},
                  max_closure_mm=max(v['err'] for v in data.values()),extrema_left=extrema,
                  straight_toe_deg=[min(-v['yaw'] for v in curve),max(-v['yaw'] for v in curve)],
                  straight_camber_deg=[min(v['camber'] for v in curve),max(v['camber'] for v in curve)])
        info['screen']=compare_stroke(f,rear,data,stops,endpoints,gap)
        if rear:
            eye,ball,clock=placement(zero['top'],zero['hub'],zero['R'],w['ET_mm'])
            info['carrier']=dict(status='photo proxy',eye=eye,arm2_ball=ball,clock_deg=clock,
                     seat_top_mm=202.5,peak_curve_fit_difference_arcmin=max(abs(fit.fun[:18])),
                     droop_motion_ratio=(f(-76.2)['shock']-f(-25.4)['shock'])/50.8)
        model['axles'].append(info)
        packet['axles'].append(dict(w=w,edge=arch(rear),screen=info['screen'],peak=extrema['outer_cv'][1],
             worst=extrema['lip'][0],plunge=extrema['plunge'],shock=zero['shock'],seat=seat_centre(rear,zero),
             states=[dict(nearest_drive=v['nearest_drive'],seat_cases=v.get('seat_cases'),struck=v['struck'],body_arm=v['body_arm'],**{k:np.round(v[k],5) for k in geometry+metrics}) for v in data.values()]))
    footprint=rear_cases(fs[1],fit)
    save_csv('stroke-comparison.csv',stops)
    save_csv('stroke-endpoints.csv',endpoints)
    save_csv('corners.csv',rows)
    save_csv('checkpoints.csv',checkpoints)
    save_csv('linkage-comparison.csv',comparison)
    save_csv('rear-damper.csv',footprint)
    (OUT/'motion.json').write_text(json.dumps(model,default=encode,indent=2,allow_nan=False)+'\n')
    template=OUT/'viewer.in'
    if template.exists():
        data=json.dumps(packet,default=encode,separators=(',',':'),allow_nan=False)
        (OUT/'index.html').write_text(template.read_text().replace('__PACKET__',data))
    print('Solved',len(rows),'corner records')


if __name__=='__main__':
    sweep()
