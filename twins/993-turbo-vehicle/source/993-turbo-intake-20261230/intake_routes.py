"""M64/60 PET cut lengths and provisional paths in the engine display frame, mm."""
import numpy as np
import trimesh as tm
from scipy.interpolate import CubicSpline
from scipy.optimize import brentq


paths={}
rows=[]

def records():
    return rows


def route(mesh,name,length,inner,outer,start,end,note,*stations):
    """Bow the interior stations to preserve cut length, keeping both ends fixed."""
    points=np.array(stations,float)
    def arc(p):
        return np.linalg.norm(np.diff(p,axis=0),axis=1).sum()
    if len(points)>2 and mesh!='SecondaryHoses':
        t=np.r_[0,np.cumsum(np.linalg.norm(np.diff(points,axis=0),axis=1))]
        u=np.linspace(0,t[-1],81)
        spline=CubicSpline(t,points,bc_type='natural')(u)
        chord=np.linspace(points[0],points[-1],len(u))
        def bow(f):
            return chord+f*(spline-chord)
        f=1 if not length else brentq(lambda a:arc(bow(a))-length,0,5)
        points=bow(f)
    assert not length or abs(arc(points)-length)<.001,name
    assert name not in paths and np.isfinite(points).all()
    if len(points)>2 and mesh!='SecondaryHoses':
        unit=np.diff(points,axis=0)
        segments=np.linalg.norm(unit,axis=1)
        turn=np.linalg.norm(np.diff(unit/segments[:,None],axis=0),axis=1)
        assert np.all(segments[:-1]+segments[1:]>outer*turn),name
    paths[name]=(mesh,points,inner,outer)
    rows.append(dict(mesh=mesh,name=name,nominal_mm=length,model_mm=round(float(arc(points)),4),
                     start=start,end=end,note=note+' All positions estimated.'))


def at(name,distance):
    """Point, tangent and outside diameter at a distance from either hose end."""
    _,p,_,d=paths[name]
    s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]
    a=distance if distance>=0 else s[-1]+distance
    assert 0<=a<=s[-1]
    j=max(0,np.searchsorted(s,a)-1)
    v=(p[j+1]-p[j])/(s[j+1]-s[j])
    return p[j]+(a-s[j])*v,v,d


def hose(p,inner,outer):
    """Transport an annulus along the path. The two end faces close the wall."""
    n=16
    a=np.arange(n)*2*np.pi/n
    tangent=np.gradient(p,axis=0)
    tangent/=np.linalg.norm(tangent,axis=1)[:,None]
    u=np.eye(3)[np.argmin(abs(tangent[0]))]
    stations=[]
    for point,w in zip(p,tangent):
        v=np.cross(w,u)
        v/=np.linalg.norm(v)
        u=np.cross(v,w)
        radial=np.outer(np.cos(a),u)+np.outer(np.sin(a),v)
        stations.append(np.vstack([point+radial*r/2 for r in [inner,outer]]))
    # Outer wall forward, inner wall back. Consecutive sections meet at the ends.
    ids=np.arange(len(p)*2*n).reshape(len(p),2,n)
    rings=np.vstack([ids[:,1],ids[::-1,0]])
    a=rings.ravel()
    b=np.roll(rings,-1,axis=1).ravel()
    c,d=np.roll(b,-n),np.roll(a,-n)
    mesh=tm.Trimesh(np.vstack(stations),np.vstack([np.c_[a,b,c],np.c_[a,c,d]]),process=False)
    assert mesh.is_volume and mesh.euler_number==0
    return mesh


# PET 107-15. The outer limit of the engine study is left open on item 41.
route('BleedHoses','107-15/41',None,8,14,'F · left rear EVAP canister circuit','Joiner 30','P0444 locates the canister in the left rear wheel well. Body run and fitting omitted.',
      (410,270,239),(348,215,252),(316,212,260))
route('BleedHoses','107-15/42',37,8,14,'Joiner 30','Bleeder 26','8 × 3 treated as bore × wall.',
      (312,212,260),(275,212,260))
route('BleedHoses','107-15/31 purge',350,7.5,13.5,'Bleeder 26','Tee 27','One of two different 350 mm paths.',
      (230,212,260),(120,203,267),(36,154,285),(5,68,289),(38,8,257))
route('BleedHoses','107-15/32',60,7.5,13.5,'Tee 27','Throttle casting','Terminal assignment estimated.',
      (50,8,257),(110,8,257))
route('ControlHoses','107-15/31 boost',350,7.5,13.5,'Cycle valve 34','Wastegate tee 40','Second 350 mm path.',
      (109,-75,236),(113,-135,246),(59,-152,235),(0,-91,230),(33,-25,228),(72,0,235))
route('ControlHoses','107-15/33',300,7.5,13.5,'Cycle valve 34','Front intake Y','33/37 port assignment provisional.',
      (111,-75,267),(90,-117,280),(115,-191,276),(180,-215,195),(263,-139,145))
route('ControlHoses','107-15/37',None,7.5,13.5,'Cycle valve 34','Throttle casting','Moulded hose, port assignment provisional.',
      (138,-75,253),(144,-55,243),(133,-41,242),(117,-27,236))

for s,bank in [(1,'L'),(-1,'R')]:
    route('WastegateHose'+bank,'107-15/38 '+bank,700,4.8,10.8,'Tee 40','Actuator '+bank,
          'Both diaphragms share the same tee.',
          (79,8*s,235),(93,128,223) if s>0 else (73,-127,243),(45,292*s,172),(54,430*s,106),(55,508*s,12),(23,513*s,-73))
    # PET 107-20. Two 55 mm couplers at the base of the recirculation valves.
    x=259 if s>0 else 312
    inner_z=210 if s>0 else 189
    route('Recirculation','107-20/11 '+bank,55,25,35,'Intake Y '+bank,'Recirculation valve '+bank,
          '25 × 5 interpreted as bore × wall.',(x,148*s,inner_z-55),(x,148*s,inner_z))
    route('Recirculation','107-20/'+('31 L' if s>0 else '32 R'),None,25,35,'Recirculation valve '+bank,
          'Throttle charge branch '+bank,'Moulded profile and terminal site unverified.',
          (x-18,148*s,inner_z+20),(222,133,244) if s>0 else (233,-150,184),
          (186,121,252) if s>0 else (182,-131,259),(164,58*s,280),(149,20*s,268))
    route('BypassPilots','107-20/'+('28 L' if s>0 else '29 R'),350 if s>0 else 230,2,4,
          'Bypass pilot fork','Recirculation valve '+bank,'Assumed common signal from 107-15/24. Fork and branch positions illustrative.',
          (124,-96,284),(199,-107,309) if s>0 else (154,-89,230),
          (225,97,278) if s>0 else (246,-97,193),(x,148*s,inner_z+43))
    route('InletBreathers','107-20/24 '+bank,145,10,15,'Inlet adapter '+bank,'TS10 '+bank,
          'A12 adapter assignments inferred.',(265,98*s,181),(280,94*s,198),(351,110,201) if s>0 else (348,-100,185),(346,167*s,180))
    route('PotBreather'+bank,'202-16/19 '+bank,None,7,10,'Oil collector '+bank,'TS10 '+bank,
          'Branch A via assumed upper connector, path unmeasured.',
          (-63,s*458,-179),(-51,s*494,-185),(130,s*492,-143),(329,413,51) if s>0 else (487,-419,55),(365,260,110) if s>0 else (490,-269,122),(360,s*167,180))

route('BypassPilots','107-20/30',400,2,4,'Pressure sender 14','Throttle pressure reference',
      'Service 12 has a lateral sensing connection. Treat PET 27 at the inlet as the sender elbow.',
      (128,205,185),(140,232,230),(182,122,222),(199,56,239),(188,-20,251),(160,-25,241))
route('VacuumLines','107-05/2 reference',None,2,4,'Throttle pressure reference','Fuel pressure regulator',
      'Service 7, dedicated pressure reference to PET 107-05/2. Both diameters assumed.',
      (124,31,240),(124,67,239),(133,159,231),(156,237,221),(182,268,183))
route('InletBreathers','107-15/45 breather',None,10,15,'Distributor 33','Throttle separator 45',
      'G is a probable oil tank vent branch at the separator tee. Its limb, hose sections and tap are unmeasured.',
      (317,24,116),(318,12,125),(327,-1,159),(325,-9,195),(293,-36,192),(276,-58,190),(225,-66,194),(204,-19,215))
route('InletBreathers','107-20/25',230,10,15,'TS10 L','Distributor 33 estimated limb',
      'The far end is inferred from the service diagram.',(353,167,173),(370,168,122),(373,59,70),(333,39,116))
route('InletBreathers','107-20/26',310,10,15,'TS10 R','Distributor 33',
      'Branch shape estimated.',(353,-167,173),(366,-145,131),(326,-34,63),(333,9,116))
route('InletBreathers','107-20/34',93,12,20,'Distributor 33','Tank vent interface',
      '12 × 4 interpreted as bore × wall. Tank limb provisional. The two main distributor limbs could be reversed.',(348,24,116),(441,24,116))
route('CaseToTank','104-01 case vent',None,14,20,'Crankcase lid','Displaced tank',
      'Remote tank folded in for display. Both diameters assumed.',
      (103,41,121),(149,49,136),(154,28,145),(190,22,157),(203,34,186),(229,61,227),(277,63,228),
      (317,50,196),(331,36,178),(327,40,146),(316,49,109),(328,45,75),
      (360,35,37),(354,-31,16),(345,-113,7),(369,-223,52),(420,-306,106))
route('TankToIntake','104-01 tank vent',None,12,18,'Displaced tank','107-20/34',
      'Remote tank folded in for display only.',(428,-347,148),(467,-350,167),(485,-82,152),(470,24,116),(441,24,116))


# 107-15 small-bore circuit. B, C and D denote off-sheet continuations.
for item,length,start,end,points in [
    ('20',250,'Changeover','B · possible secondary air pilot',[(-29,-48,253),(-78,5,255),(-40,116,253),(-86,172,256)]),
    ('21',40,'First tee','Changeover',[(24,-59,253),(-16,-59,253)]),
    ('22',400,'First tee','Second tee',[(24,-59,253),(21,-165,268),(-83,-191,254),(-94,-66,256),(-85,-21,216)]),
    ('23 a',300,'Second tee','Reservoir tee',[(-85,-21,216),(-129,54,212),(-49,105,229),(36,50,222),(-53,-32,217)]),
    ('23 b',300,'Reservoir tee','Reservoir branch D',[(-53,-32,217),(-112,2,234),(-77,122,242),(-125,194,202)]),
    ('24',500,'Throttle pilot','Bypass pilot fork',[(114,11,211),(76,31,215),(16,110,218),(-23,120,236),(-73,83,253),(11,-84,278),(124,-96,284)])]:
    route('VacuumLines','107-15/'+item,length,2,4,start,end,
          '4 × 1 pipe. '+('Possible alternate depiction of AIR pilot 108-07/18. No verified part match.' if item=='20' else
                         'C and D remain unassigned between heater circuits.' if item in ('22','23 a','23 b') else
                         'Check valve and signal paths remain schematic.'),*points)


# 108-07. PET supplies two 4 × 1 cuts and shows the endpoints in the exploded view.
# The cross-sheet reservoir connection is illustrative.
route('SecondaryPilot','108-07/17',300,2,4,'Secondary solenoid 14','Vacuum tee 13',
      '4 × 1 pilot supply. Tee location and elbow engagement assumed.',
      (347,239,125),(343,205,163),(319,145,206),(235,105,209),(181,86,221))
route('SecondaryPilot','108-07/18',140,2,4,'Secondary solenoid 14','Secondary valve 19',
      '4 × 1 switched pilot. Elbow orientation assumed.',
      (333,250,136),(316,254,173),(291,253,210),(258,231,240))
route('SecondaryPilot','108-07/13 feed',None,2,4,'Reservoir network at middle tee','Vacuum tee 13',
      'AIR 2283-24 shows a check valve on the third limb. This reservoir link may duplicate 107-15/22. No cut assigned.',
      (-85,-21,216),(-84,-7,216),(-56,10,204),(21,23,205),(78,44,201),(115,78,228),(181,86,221))

# The legacy round-elbow display uses the same stations as these two records.
route('SecondaryHoses','108-07/inlet',None,None,30,'Secondary pump inlet','Right airbox',
      'Piecewise path to the assumed airbox spigot. Bore and bends unknown.',
      (325,177,66),(325,108,66),(340,67,107),(340,67,249),(342,67,258),
      (344,-120,258),(344,-203,247),(304,-203,247))
route('SecondaryHoses','108-07/delivery',None,None,23,'Secondary pump outlet','Secondary valve',
      'Piecewise path. Bore and bends unknown.',
      (325,191,96),(325,204,151),(291,210,221),(261,210,221))


def routed(mesh):
    return [hose(p,i,o) for m,p,i,o in paths.values() if m==mesh and i is not None]
