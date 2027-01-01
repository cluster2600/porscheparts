"""GTFlatFan accessory trial, independent 1.80 belt train in car mm."""
import math, json
import numpy as np
import trimesh as tm
from build import attr, geometry, ROOT
from engine import spin, raw, E
from electrical import cyl, route, alu, rubber

X=-3014.
CRANK=np.array([0.,392.91689218])
ALT=np.array([-224.,608.])
R,r=37.8,21.

def belt():
    delta=ALT-CRANK
    d=np.linalg.norm(delta)
    theta=math.atan2(delta[1],delta[0])
    a=math.acos((R-r)/d)
    path=[]
    for center,pitch,lo,hi in [(CRANK,R,theta+a,theta+2*math.pi-a),(ALT,r,theta-a,theta+a)]:
        for u in np.linspace(lo,hi,81):
            n=np.array([math.cos(u),math.sin(u)])
            path.extend([[X+x,*(center+(pitch+t)*n)] for x,t in [(-3.25,-1.65),(3.25,-1.65),(3.25,1.65),(-3.25,1.65)]])
    ids=np.arange(len(path))
    across=ids//4*4+(ids+1)%4
    end=(ids+4)%len(path)
    opposite=(across+4)%len(path)
    m=tm.Trimesh(path,np.vstack([np.c_[ids,across,end],np.c_[across,opposite,end]]),process=False)
    if m.volume<0:m.invert()
    length=2*math.sqrt(d*d-(R-r)**2)+2*R*(math.pi-a)+2*r*a
    points=np.array(path).reshape((-1,4,3)).mean(1)
    assert m.is_volume and abs(np.linalg.norm(points-np.roll(points,1,axis=0),axis=1).sum()-length)<.05
    return m,length,math.degrees(2*a)

def install(b):
    s=b.stage
    alt=ROOT+'/Alternator/'
    # Use the generator's inherited engine frame. Replace the old remote shaft
    # with a short shaft between its new body and its independent sheave.
    old=raw(s,'Generator0/AlternatorBody')
    keep=old.triangles[:,:,0].min(axis=1)>-230
    case=old.submesh([keep],append=True,repair=False)
    assert np.allclose(case.bounds[:,0],[-222,-117],atol=.002)
    adjust=np.array([-2991.,*ALT])-np.array([-2889.772849096497,0.,621.91689218])
    for name,m in [('AlternatorBody',case),('AlternatorCooling',raw(s,'Generator0/AlternatorCooling'))]:
        path=E+'Generator0/'+name
        p=geometry(s,path,m.apply_translation(adjust))
        attr(p,'component','Alternator');attr(p,'physicalFitVerified',False)
        b.new[path]='Alternator'
    for suffix,mesh in [
        ('CoolingRings',tm.util.concatenate([cyl([x,*ALT],[x+2,*ALT],59,57.25) for x in (-2975,-2964,-2953,-2925,-2912)])),
        ('Rectifier',cyl([-2886,*ALT],[-2879,*ALT],48,33)),
        ('OutputStud',cyl([-2886,ALT[0]+23,ALT[1]],[-2869,ALT[0]+23,ALT[1]],5))]:
        geometry(s,alt+suffix,mesh)
    def add(name,m,color):return b.mesh('Alternator',name,m,color)
    for name,point,pitch,hub,factor in [('Driver',CRANK,R,11.,1.),('Driven',ALT,r,9.,R/r)]:
        m=tm.creation.annulus(hub,pitch-1.8,segment=[[X-4,*point],[X+4,*point]],sections=96)
        # Small witness inlay carries phase on an axisymmetric pulley.
        mark=cyl([X-4.5,point[0]+hub+4,point[1]],[X-4,point[0]+hub+4,point[1]],1.75)
        p=add(name+'Pulley',tm.util.concatenate([m,mark]),alu)
        attr(p,'pitchRadiusMm',pitch)
        spin(p,*point,factor)
    add('InputAdapter',cyl([X-4,*CRANK],[X+6,*CRANK],11,5),alu)
    add('RotorShaft',cyl([X-4,*ALT],[-2991,*ALT],9),alu)
    m,length,wrap=belt()
    p=add('SecondBelt',m,rubber)
    attr(p,'pitchLengthMm',length);attr(p,'smallWrapDeg',wrap)
    attr(p,'trialRatio',R/r);attr(p,'axialPlaneMm',X)
    assert math.isclose(R/r,1.80)
    path=ROOT+'/CustomLoom/Charge'
    pts=[[-2328,161,305],[-2268,184,397],[-2296,195,518],[-2431,276,571],[-2650,369,569],[-2780,384,613],
         [-2842,212,643],[-2940,95,655],[-2940,-120,655],[-2860,-165,608],[-2860,ALT[0]+23,ALT[1]],[-2869,ALT[0]+23,ALT[1]]]
    p=geometry(s,path,route(pts,5))
    attr(p,'centrelineMm',float(np.linalg.norm(np.diff(pts,axis=0),axis=1).sum()))
    attr(p,'trialPolylineMm',json.dumps(pts))
    attr(p,'routingStudy','Offset generator branch, no cut length or terminal verification')
    b.records['Alternator'].update(description='Offset 240 A trial, second pulley plane and independent accessory belt',
        interfaces='Crank extension, separate belt, generator support, B+ and ground',
        behavior=f'1.80 speed ratio over 241 crank poses. Pitch length {length:.1f} mm and driven wrap {wrap:.1f} degrees.',
        unknown='Load path, bracket and tensioner, hot current, bearings, speed limits and terminal clearance')
    b.records['CustomLoom']['description']='18 front and rear supply and signal branches with offset alternator takeoff'

def screen():
    """No output files. Compare the assembled trial to the surrounding triangle surfaces."""
    from unittest.mock import patch
    from build import Builder,source, G
    from probe import Surface, fcl
    import engine,drive,shell,electrical,flat_fan,flat_charge
    s=source()
    b=Builder(s)
    with patch.object(electrical,'save'):
        for mod in (engine,drive,shell,electrical,flat_fan):mod.install(b)
        install(b)
        flat_charge.install(b)
    stamp=G.XformCache(0)
    models={}
    charge=ROOT+'/CustomLoom/Charge'
    for p in s.Traverse():
        if not p.IsA(G.Mesh):continue
        m=G.Mesh(p)
        T=np.asarray(stamp.GetLocalToWorldTransform(p))
        v=(np.asarray(m.GetPointsAttr().Get())@T[:3,:3]+T[3,:3])*1000
        if np.any(v.min(0)>[-2240,500,810]) or np.any(v.max(0)<[-3070,-500,280]):continue
        models[str(p.GetPath())]=Surface(v,np.asarray(m.GetFaceVertexIndicesAttr().Get()).reshape(-1,3))
    changed={path for path in models if b.new.get(path)=='Alternator'}
    assert len(changed)==10 and charge in models
    base=ROOT+'/Alternator/'
    seat=flat_fan.RIG+'/CrankFastener'
    assert abs(models[seat].lo[0]-models[base+'InputAdapter'].hi[0])<.001
    def touches(a,c):return fcl.collide(a.obj,c.obj,fcl.CollisionRequest(),fcl.CollisionResult())>0
    external=[]
    for name in sorted(changed|{charge}):
        a=models[name]
        for k,c in models.items():
            if k in changed or k==name or (a.hi<c.lo).any() or (a.lo>c.hi).any():continue
            if touches(a,c):external.append((name,k))
    allowed={(base+'InputAdapter',seat),(base+'OutputStud',charge),(charge,ROOT+'/Starter/PowerPost'),(charge,ROOT+'/CustomLoom/StarterFeed')}
    print('External groups',external)
    assert set(external)<=allowed
    strap=models[base+'SecondBelt']
    for name,center,ratio in [('DriverPulley',CRANK,1.),('DrivenPulley',ALT,1.8)]:
        prim=s.GetPrimAtPath(base+name)
        moving=models[base+name]
        times=G.Xformable(prim).GetTimeSamples()
        assert len(times)==241
        for t in times:
            T=np.asarray(G.XformCache(t).GetLocalToWorldTransform(prim))
            q=np.r_[X,center]
            assert np.allclose(q@T[:3,:3]+T[3,:3]*1000,q,atol=1e-5)
            assert math.isclose(T[1,1],math.cos(math.radians(t*1.2*ratio)),abs_tol=1e-7)
            moving.obj.setTransform(fcl.Transform(T[:3,:3].T,T[3,:3]*1000))
            assert not touches(moving,strap)
    print('482 pulley poses. Fixed axes and speed ratios checked.')
if __name__=='__main__':screen()
