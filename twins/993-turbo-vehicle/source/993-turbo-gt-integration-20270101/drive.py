"""GT04 mechanism studies. All offsets are illustrative millimetres in the existing frame."""
import csv, math
import numpy as np
import trimesh as tm
from pxr import Gf, UsdGeom as G
from build import PRE, attr, geometry

E='/Turbo/Engine/'
R='/Turbo/RunningGear/'
X,Y,Z=np.eye(3)
silver='a6afb5'
dark='3e4449'
bronze='b58b52'
steel='737f89'
join=tm.util.concatenate

def tube(a,b,r,bore=0,n=24):
    if bore:return tm.creation.annulus(bore,r,segment=[a,b],sections=n)
    return tm.creation.cylinder(radius=r,segment=[a,b],sections=n)

def ring(c,axis,r,w,bore=0,n=24):
    return tube(c-axis*w/2,c+axis*w/2,r,bore,n)

def source_mesh(s,path):
    g=G.Mesh.Get(s,path)
    return tm.Trimesh(np.asarray(g.GetPointsAttr().Get())*1000,
                      np.asarray(g.GetFaceVertexIndicesAttr().Get()).reshape(-1,3),process=False)

def axis(s,path,t=0):
    p=s.GetPrimAtPath(path)
    m=np.array(G.Xformable(p).GetLocalTransformation(t))
    assert G.Cylinder(p).GetHeightAttr().Get()==.002
    return m[3,:3]*1000-m[2,:3],m[3,:3]*1000+m[2,:3]

def moving(p,keyframes):
    op=G.Xformable(p).AddTransformOp()
    for frame,T in keyframes:
        mat=np.array(T).T.copy()
        mat[3,:3]*=.001
        value=Gf.Matrix4d(mat.tolist())
        if not frame:op.Set(value)
        op.Set(value,frame)

def rod_pose(a,b):
    t=tm.geometry.align_vectors(Z,b-a)
    t[:3,3]=(a+b)*.5
    return t

def toothed(axis,r,teeth,width,bore):
    # Trapezoidal witness teeth. No involute, bevel contact or helix inferred.
    d=r/teeth
    phase=(np.arange(teeth)[:,None]+np.array([-.34,-.16,.16,.34]))*2*np.pi/teeth
    radius=np.tile(r+d*np.array([-1.05,.85,.85,-1.05]),teeth)
    count=4*teeth
    xy=np.array([np.cos(phase.ravel()),np.sin(phase.ravel())]).T
    v=np.vstack([np.c_[xy*rr[:,None],np.full(count,z)] for rr,z in (
        (radius,-width/2),(radius,width/2),(np.full(count,bore),width/2),(np.full(count,bore),-width/2))])
    i=np.arange(len(v)); j=i//count*count+(i+1)%count
    k,l=(i+count)%len(v),(j+count)%len(v)
    m=tm.Trimesh(v,np.vstack([np.c_[i,j,l],np.c_[i,l,k]]),process=False)
    assert m.is_volume
    return m.apply_transform(tm.geometry.align_vectors(Z,axis))

def transmission(b):
    s=b.stage
    for part in ('Flywheel0/SingleMass','Clutch0/DamperSpringStudy','Clutch0/SprungHub'):
        if not b.alternate:assert s.GetPrimAtPath(E+part).SetActive(True)
    if not b.alternate:
        for part in ('Flywheel0/PrimaryMass','Flywheel0/SecondaryMass','Clutch0/ClutchHub'):
            b.hide(E+part)
    for key in ('Flywheel','Clutch'):
        b.link(key,E+key+'0')
    # Input rotation follows the 720 degree engine display. First gear engaged, the rest free.
    engine=G.XformCache(0).GetLocalToWorldTransform(s.GetPrimAtPath(E.rstrip('/')))
    z0=engine.ExtractTranslation()[2]*1000
    rear,front=[np.array(G.XformCache(0).GetLocalToWorldTransform(s.GetPrimAtPath(R+q+'LInnerCV')))[3,:3]*1000 for q in ('Rear','Front')]
    shaft0,shaft1=axis(s,R+'Centre')
    assert shaft0[0]>shaft1[0]
    z1=shaft1[2]
    with (PRE/'gears.csv').open() as f:
        pairs=[(int(r['driver_teeth']),int(r['driven_teeth'])) for r in csv.DictReader(f)
               if r['configuration']=='G64.51' and r['crank_Nm']=='712']
    assert pairs==[(11,42),(20,43),(25,39),(33,40),(37,36),(40,30)]
    ratio=-11/42
    def spin(key,name,m,col,c,vec,factor,theta=0):
        p=b.mesh(key,name,m,col)
        attr(p,'turnsPerCrank',float(factor))
        def frames():
            for i in range(241):
                t=tm.transformations.rotation_matrix(factor*i*np.pi/60+theta,vec)
                t[:3,3]=c
                yield 2.5*i,t
        moving(p,frames())
        return p
    b.mesh('Gearbox','InputShaft',tube([-2425,0,z0],[-1695,0,z0],9.5),steel)
    b.mesh('Gearbox','OutputShaft',tube([-2152,0,z1],[-1582,0,z1],11.5),steel)
    for i,(a,d) in enumerate(pairs):
        x=-2075+69*i
        m=(z0-z1)/(a+d)
        for top,n,phi in ((True,a,0),(False,d,math.pi/d)):
            # Align the input tooth and the corresponding driven space on the two pitch circles.
            ang=(0 if top else np.pi)+phi
            p=spin('Gearbox',('Driver' if top else 'Driven')+str(i+1),
                   toothed(X,m*n,n,22,10 if top else 12),bronze if i==0 else silver,
                   [x,0,z0 if top else z1],X,1 if top else -a/d,ang)
            attr(p,'teeth',float(n))
            attr(p,'selectedPair',i==0)
    b.mesh('Gearbox','SynchroSleeves',join([ring(np.array([x,0,z1]),X,18,18,12)
                              for x in (-2040.5,-1902.5,-1764.5)]),bronze)
    b.mesh('Gearbox','ShaftBearingPairs',join([ring(np.array([x,0,z]),X,22,15,r)
               for z,r in ((z0,10),(z1,12)) for x in (-2110,-1698)]),dark)
    for name,c in [('Rear',rear),('Front',front)]:
        cx=c.copy();cx[1]=0
        pin=1 if name=='Rear' else -1
        # Symbols of perpendicular final drives. No claim about measured hypoid offsets.
        spin('AWD',name+'Crown31',toothed(Y,62,31,11,38),bronze,cx+Y*24,Y,ratio*9/31)
        spin('AWD',name+'Pinion9',toothed(X,18,9,15,10),silver,cx+pin*X*62,X,ratio)
        b.mesh('AWD',name+'Differential',join([ring(cx,Y,35,63,20),ring(cx+Y*24,Y,38,11,35),
               ring(cx,Y,19.5,2*c[1],5)]),steel)
        if name=='Rear':
            b.mesh('AWD','RearLockPlates',join([ring(cx+i*Y,Y,31,2,20) for i in range(-46,-32,3)]),bronze)
    b.mesh('AWD','ViscousDrum',ring(np.array([-1638,0,z1]),X,46,70,43),dark)
    for n in (0,1):
        b.mesh('AWD',('OuterPack','InnerPack')[n],join([ring(np.array([x,0,z1]),X,
          (43,40)[n],1.6,(17,11.5)[n]) for x in range(-1668+3*n,-1607,6)]),(silver,bronze)[n])
    for path in (R+'Centre',*[R+q+h+p for q in ('Front','Rear') for h in 'LR' for p in ('InnerCV','OuterCV','Shaft')]):
        b.link('AWD',path)
    b.info('AWD','31/9 front and rear, segmented viscous pack, rear lock plates','Steel and friction plate trials',
      'Pinions to rings, differential stubs to CV joints, centre shaft to viscous pack',
      'Equal-roll 31/9 display. GT03 imposed slip and split energy grid.','Hypoid contact, viscous law, locking curve, joint life')
    b.info('Gearbox','Six G64.51 pairs, three sleeves, shafts and bearings','Steel gear representation',
      'Input hub to selected gear and output shaft to final drives','First engaged, other gears free. Exact tooth-count speed ratios.',
      'Face width, involutes, synchronization, shaft centers and load rating')
    b.info('Flywheel','Dual mass reference' if b.alternate else 'Single mass with starter band','Metal proxy',
      'Crank flange, ring gear, friction face','Follows 241 crank poses. Compare launch work at fixed speed.',
      'Crank attachment, inertia, starter mesh, torsional modes, case clearance')
    b.info('Clutch','Rigid sintered disc study' if b.alternate else 'Sprung hub with torsion springs','Sintered trial' if b.alternate else 'Organic trial',
      'Disc to input spline and pressure plate','GT03 slip work. 1300 Nm listing only.' if b.alternate else '790 Nm listing falls 100 Nm short of the peak.',
      'Friction, temperature, release travel, installed torque capacity')

def supports(b):
    base=E+'SupportStudy/'
    for sign,side in [(1,'L'),(-1,'R')]:
        parent=base+'Mount21_'+side
        b.hide(parent+'/IsolatorEnvelope')
        centre=np.array([-370,sign*374,16])
        b.mesh('Mounts','Rubber'+side,join([ring(centre+Z*(9+18*i),Z,33-i*3,18,14) for i in (0,1)]),'29292b',parent)
        b.mesh('Mounts','Sleeve'+side,ring(centre+Z*18,Z,14,36,10),silver,parent)
        b.link('Mounts',parent+'/StudAndFoot')
        b.link('Mounts',parent+'/CupFlange')
    b.link('Crossmember',base+'Carrier17/FoldedCrossmember')
    b.link('Crossmember',base+'Bracket18/SteppedPlate')
    b.link('Crossmember',base+'Hardware19')
    b.info('Mounts','Two stepped elastomer and sleeve concepts in retained cup envelopes','Rubber and steel trial',
      'Threaded feet, cup flanges, body seats','Torque-only opposed reaction demand at assumed 748 mm spacing.',
      'Dynamic stiffness, installed compression, body axes, hardware torque')
    b.info('Crossmember','Folded carrier, stepped plate and hardware from six-interface study','Titanium candidate',
      'Case to bracket to carrier to mounts','Reaction couple calculation uses the retained support study centres.',
      'Actual load sharing, titanium process and fatigue qualification')

def link_ends(b,key,path,name,r):
    # Keep original link axes and shaft body, rigidly animate new end detail around the midpoint.
    body=G.Cylinder.Get(b.stage,path)
    a,z=axis(b.stage,path)
    length=np.linalg.norm(z-a)
    body.GetRadiusAttr().Set(r*.001)
    parts=[ring(i*Z*length/2,X,1.35*r,2.2*r,r*.62) for i in (-1,1)]
    parts.extend(ring(i*Z*(length/2-r*2.1),Z,r*1.2,r*1.4,r*.98,6) for i in (-1,1))
    p=b.mesh(key,name,join(parts),silver)
    poses=[]
    for t in range(601):
        a,z=axis(b.stage,path,t)
        assert abs(np.linalg.norm(z-a)-length)<.01
        poses.append((t,rod_pose(a,z)))
    moving(p,poses)
    b.link(key,path)

def roll(side,s):
    path=R+'Front'+side+'FrontLeg'
    sign=1 if side=='L' else -1
    pivot=np.array([216.,500*sign,335.])
    arm=175.
    for t in range(601):
        a,z=axis(s,path,t)
        lower=a+.72*(z-a)
        d=lower-pivot
        if t==0:length=np.linalg.norm(d+arm*X)
        # Solve for the upper rod-end position in the arm plane at fixed drop-link length.
        q=d[[0,2]]
        span=np.linalg.norm(q)
        u=q/span
        along=(arm*arm+span*span+d[1]**2-length**2)/(2*span)
        across=math.sqrt(arm*arm-along**2)
        v=along*u+across*np.array([u[1],-u[0]])
        upper=pivot+np.array([v[0],0,v[1]])
        assert abs(np.linalg.norm(upper-lower)-length)<1e-6
        yield pivot,upper,lower

def bars(b):
    b.mesh('RollBar','HollowBar',ring(np.array([216,0,335]),Y,12.7,1000,9.7),'282d31')
    b.mesh('RollBar','PivotBushes',join([ring(np.array([216,i*337,335]),Y,23,38,12.7) for i in (-1,1)]),dark)
    for side in 'LR':
        poses=list(roll(side,b.stage))
        for k,name,r in [(0,'Lever',12.7),(1,'DropLink',7.5)]:
            a,z=poses[0][k:k+2]
            length=np.linalg.norm(z-a)
            part=ring(np.zeros(3),Z,r,length,9.7 if not k else 0)
            if k:
                part=join([part,*[ring(i*Z*length/2,Y,13,20,6) for i in (-1,1)]])
            p=b.mesh('RollBar',name+side,part,'292e32' if not k else steel)
            moving(p,((t,rod_pose(*pose[k:k+2])) for t,pose in enumerate(poses)))
    b.info('RollBar','25.4 mm hollow front bar with two rigid swinging levers and drop links','Steel tube, 3 mm trial wall',
       'Two bushings, levers, ball ends, candidate front arm pickups','Two-circle solution at 601 poses. Section polar moment and twist proxy.',
       'Actual bar profile, drop pickups, wall, wheel clearance, bushes and wheel rate')

def upright(b,path,c,ax,side):
    joints=[axis(b.stage,path+n)[i] for n,i in [('RearLeg',1),('Damper',0),('TieRod',1)]]
    # Branches terminate on the reconstructed steering, wishbone and strut datums.
    webs=[tube(c+[0,0,-41],joints[0],18),tube(c+[0,0,41],joints[1],19),
          tube(c+[-41,0,0],joints[2],13),ring(joints[0],Z,23,30,10),
          ring(joints[1],Z,31,32,22),ring(joints[2],Z,19,18,9)]
    for dz in (-53,53):
        end=c+np.array([-116,0,dz])
        webs.extend([tube(c+np.array([-41,0,0]),end,11),ring(end,ax,15,20,6)])
    b.mesh('Carriers','BearingWeb'+side,join([ring(c,ax,51,30,38,48),*webs]),silver,path)
    link_ends(b,'TieRods',path+'TieRod','Adjuster'+side,11)

def wheels(b):
    for k,side in [('FrontL',1),('FrontR',-1),('RearL',1),('RearR',-1)]:
        path=R+k
        front=k.startswith('Front')
        twists=path+'/RimTwists'
        m=source_mesh(b.stage,twists)
        spokes=[q for q in m.split(only_watertight=False) if len(q.vertices)==156]
        assert len(spokes)==5
        if not b.alternate:
            # Twelve rings per blade on the incoming rim. Recess end rings and shrink each section.
            for q in spokes:
                rings=q.vertices.copy().reshape(12,13,3)
                roots=rings.mean(axis=1,keepdims=True)
                assert np.linalg.norm(np.diff(roots[:,0,:],axis=0),axis=1).max()<45
                cavity=roots+.48*(rings-roots)
                station=np.linspace(2,8,12)
                i=station.astype(int)
                inset=cavity[i]+(station-i)[:,None,None]*(cavity[i+1]-cavity[i])
                q.vertices=inset.reshape(-1,3)
                q.invert()
                assert q.volume<0
            geometry(b.stage,twists,join([m,*spokes]))
        attr(b.stage.GetPrimAtPath(twists),'constructionTrial','Solid magnesium' if b.alternate else 'Hollow aluminium')
        for key in ('Wheels','MagnesiumWheels'):
            for tag in ('RimTwists','RimBarrel','RimSockets'):
                b.link(key,path+'/'+tag)
        nuts=path+'/RimNuts'
        sites=np.array([q.vertices.mean(0) for q in source_mesh(b.stage,nuts).split(only_watertight=False)])
        centre=sites.mean(0)
        assert len(sites)==5 and np.allclose(np.linalg.norm(sites-centre,axis=1),65,atol=.001)
        ax=np.linalg.svd(sites-centre)[-1][-1]
        if ax[1]*side<0:ax=-ax
        b.mesh('WheelBolts','StudSet'+k,join([tube(p-ax*44,p-ax*4,6.8) for p in sites]),steel,path)
        b.mesh('WheelBolts','StudHeads'+k,join([ring(p-ax*46,ax,10,4) for p in sites]),dark,path)
        b.link('WheelBolts',nuts)
        rotor=source_mesh(b.stage,path+'/BrakeRotor')
        v=rotor.vertices
        c=v.mean(0)
        w=np.ptp(v@ax)
        assert abs(w-(32 if front else 28))<.01
        loc=source_mesh(b.stage,path+'/BrakeCaliper').vertices.mean(0)-c
        loc=loc-ax*(loc@ax)
        radial=loc/np.linalg.norm(loc)
        tangent=np.cross(ax,radial)
        pads=[]
        for i in (-1,1):
            T=np.eye(4)
            T[:3,:3]=np.column_stack([radial,tangent,ax])
            T[:3,3]=c+radial*135+i*(w/2+2)*ax
            pads.append(tm.creation.box([33,84,3.5],transform=T))
        b.mesh('Brakes','PadSet'+k,join(pads),dark,path)
        for n in ('BrakeRotor','BrakeVanes','BrakeHat','BrakeCaliper','BrakeHardware'):
            b.link('Brakes',path+'/'+n)
        if front:
            bearing_path,=[str(p.GetPath()) for p in b.stage.GetPrimAtPath(path).GetChildren() if p.GetName().startswith('Bearing_')]
            b.link('Carriers',bearing_path)
            bearing=source_mesh(b.stage,bearing_path)
            upright(b,path,bearing.vertices.mean(0),ax,k[-1])
        else:
            for i in range(1,6):
                link_ends(b,'RearLinks',path+'Arm'+str(i),'Ends'+k+str(i),13.5)
    b.info('Carriers','Two billet-style bearing housings with arm, strut and radial brake webs','Aluminium trial',
       'Bearing, lower ball joint, tie end, damper and brake lugs','Attached to the steering transform at 601 poses. No bump-steer correction credited.',
       'Turbo bearing and CV fit, exact ear offsets, real scrub and deflection')
    b.info('TieRods','Two adjustable links with sleeve collars and end envelopes','Steel trial',
       'Rack to steering arms','601 fixed-length linkage transforms. Original pickup retained.',
       'GT2 joint offset, usable angles, rack limits and bump steer correction')
    b.info('RearLinks','Ten trial links with rod ends and collars','Titanium trial',
       'Subframe pivots to rear uprights','601 fixed-length linkage transforms, rigid joints.',
       'Loaded steer, compliance, retention, fatigue and exact pivots')
    b.info('Brakes','Four ventilated rotor and hat assemblies with opposing pad pairs','Carbon ceramic rotor trial',
       'Hat to hub, pads to caliper, caliper to upright','Per-corner stop energy at three front shares. No measured thermal limit.',
       'Piston areas, pad curve, rotor stack, thermal capacity, ABS and hydraulic compatibility')
    b.info('WheelBolts','Twenty trial retention shanks and heads behind five-lug faces','Titanium trial',
       'Stud to flange, wheel seat and nut. No thread geometry.','Equal-share tangential demand at 65 mm display radius if friction is lost.',
       'Fastener type, engagement, clamp load, seat and fatigue')
    for key,active,kind in [('Wheels',not b.alternate,'Hollow aluminium'),('MagnesiumWheels',b.alternate,'Solid magnesium')]:
        b.info(key,kind+' study. '+('Active construction.' if active else 'Companion build only. Shared exterior reference here.'),
           kind+' density assumption','18 inch barrel, five spoke face, existing seats and tyre',
           'Volume and polar inertia contrast using the same visible profile.',
           'Forging or cast sections, measured mass, seats, offsets, fatigue and impact strength')

def install(b):
    transmission(b)
    supports(b)
    wheels(b)
    bars(b)
