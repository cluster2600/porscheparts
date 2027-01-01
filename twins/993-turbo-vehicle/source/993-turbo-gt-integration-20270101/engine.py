"""GT 4.0-litre private study. All new sections use the prior M64 display frame in mm."""
import csv, hashlib, json, math, subprocess, sys
from pathlib import Path
import os
import numpy as np
import trimesh as tm
from pxr import Gf, UsdGeom as G
from build import PRE, attr, geometry, finish

E='/Turbo/Engine/'
CAL=PRE.parent/'993-turbo-calibration-20261229'
PET=Path(os.environ['TWIN_993_PET'])
SPEED=1.80
BORE,STROKE,ROD=103.,80.,127.
DISP=6*math.pi/4*BORE**2*STROKE/1000
PITCH=25.4/math.sqrt(200)
CORE_RADIUS=46.
WALL=.12
join=tm.util.concatenate

def block(c,d):
    return tm.creation.box(d).apply_translation(c)

def ring(a,b,ri,ro,n=48):
    return tm.creation.annulus(ri,ro,segment=[a,b],sections=n)

def axial(x,y,z,ri,ro,w):
    return ring((x-w/2,y,z),(x+w/2,y,z),ri,ro)

def raw(s,name):
    g=G.Mesh.Get(s,E+name)
    assert g and g.GetPrim().IsActive(),name
    return tm.Trimesh(np.asarray(g.GetPointsAttr().Get(),float)*1000,
                      np.asarray(g.GetFaceVertexIndicesAttr().Get()).reshape(-1,3),process=False)

def replace(b,key,name,m):
    old=raw(b.stage,name)
    p=geometry(b.stage,E+name,m)
    assert len(old.faces)!=len(m.faces) and len(raw(b.stage,name).faces)==len(m.faces)
    attr(p,'component',key)
    attr(p,'physicalFitVerified',False)
    b.link(key,E+name)
    return p

def spin(p,y,z,ratio):
    # Rotation about the inherited axis. One 720 degree engine cycle over 600 frames.
    xf=G.Xformable(p)
    op=xf.AddTransformOp(opSuffix='trialSpin')
    for i in range(241):
        move=Gf.Matrix4d().SetTranslate(Gf.Vec3d(0,y/1000,z/1000))
        rotation=Gf.Matrix4d().SetRotate(Gf.Rotation(Gf.Vec3d(1,0,0),3*i*ratio))
        op.Set(move.GetInverse()*rotation*move,2.5*i)
    attr(p,'displayRatio',float(ratio))

def cooling(b):
    # Select the original fan-side loop and split pulleys. Remove the faster
    # independent alternator sheaves, leaving the large crank stub in place.
    for name in ('AccessoryLoops','PulleyHalves'):
        path='Belts0/'+name
        m=raw(b.stage,path)
        keep=m.triangles[:,:,0].min(axis=1)>-311
        if name=='PulleyHalves':keep|=m.triangles[:,:,0].max(axis=1)>-226
        cut=m.submesh([keep],append=True,repair=False)
        assert np.allclose(cut.bounds[:,0],[-306.75,-297.25] if name=='AccessoryLoops' else [-335,-225],atol=.001)
        replace(b,'CoolingFan',path,cut)
    # The inherited box foot protrudes into the 127 mm-radius shroud bore.
    # Continue that bore through the foot. Keep its seat face and the three rings.
    shroud=raw(b.stage,'Duct0/Shroud')
    is_foot=np.isclose(shroud.triangles[:,:,0],-277.5,atol=.001)|np.isclose(shroud.triangles[:,:,0],-192.5,atol=.001)
    mask=is_foot.all(axis=1)
    assert mask.sum()==12
    rings=shroud.submesh([~mask],append=True,repair=False)
    foot=block((-235,0,102),(85,85,10))
    bore=tm.creation.cylinder(radius=127,segment=[(-279,0,229),(-191,0,229)],sections=144)
    revised=foot.difference(bore)
    assert revised.is_volume and revised.volume<foot.volume and np.allclose(revised.bounds,foot.bounds)
    replace(b,'CoolingFan','Duct0/Shroud',join([rings,revised]))
    fan=b.stage.GetPrimAtPath(E+'Fan0')
    spin(fan,0,229,SPEED)
    b.mesh('CoolingFan','SingleDriveHub',join([axial(-282,0,229,9.2,16,27),
        axial(-286.25,0,229,16,31,3.5),axial(-311.5,0,229,9.2,15,5),
        axial(-321,0,229,9.2,12,14),axial(-318.5,0,0,11.2,17,19)]),'958e84',E+'Belts0')
    ribs=[]
    for sign in (-1,1):
        ribs.append(block((-4,sign*384,10),(414,3,4)))
        ribs.append(block((-4,sign*362,45),(414,4,3)))
        for x in range(-191,204,57):
            ribs.append(block((x,sign*384,9),(4,3,55)))
    b.mesh('CoolingTin','EdgeReturns',join(ribs),'333d40',E+'Tin0')

def valves(b):
    # Reuse the reconstructed valve axes and face envelopes. Keep the movable
    # retainer separate from the stationary valve guide.
    guides=[]
    for i,x in enumerate((-88.5,29.5,147.5,-147.5,-29.5,88.5),1):
        for kind,r,L,angle,sign in [('I',24.5,110.1,25.5,1),('E',21.25,108.9,-30.25,-1)]:
            a=math.radians(angle)
            u=np.array([0,(1 if i<=3 else -1)*math.cos(a),math.sin(a)])
            seat=np.array([x,(1 if i<=3 else -1)*210,sign*23.5])
            code=kind+str(i)
            parent='Valve'+code+'0'
            path=parent+'/ValveHead'+code
            points=raw(b.stage,path).vertices
            assert np.allclose(np.unique(np.round((points-seat)@u,2)),[0,4,L-3,L])
            face=tm.creation.cylinder(radius=r,segment=[seat,seat+u*4],sections=36)
            stem=ring(seat+u*4,seat+u*(L-3),2.2,4)
            assert abs(stem.volume/(math.pi*(16-2.2**2)*(L-7))-1)<.004
            replace(b,'ValveGear',path,join([face,stem]))
            guides.append(ring(seat+29*u,seat+63*u,4.2,6.5))
            b.mesh('ValveGear','Retainer'+code,ring(seat+(L-3)*u,seat+L*u,4,13),'c0b8a7',E+parent)
    replace(b,'ValveGear','Valves0/Retainers',join(guides)).SetDocumentation('Reconstructed guide sleeves. Retainers move with each valve.')

def oil(b):
    # Display one stack per window between the inherited 59 mm webs.
    # The 25 mm intermediate shaft is the common drive reference.
    original=raw(b.stage,'Oil0/Pumps')
    assert np.allclose(original.bounds[:,0],[-24.5,120.5])
    housing=[]
    for x,w,name in [(-29.5,36,'SumpScavenge'),(29.5,36,'ReturnScavenge'),(88.5,30,'Pressure')]:
        stage=[]
        housing.extend([block((x,-15,-125),(w,72,4)),block((x,-15,-81),(w,72,4)),
                        block((x,-49,-103),(w,4,40))])
        for sign in [-1,1]:
            u=x+sign*(w/2+1.5)
            plate=block((u,-15,-103),(3,72,48))
            port=tm.creation.cylinder(radius=12.6,segment=[[u-3,0,-103],[u+3,0,-103]],sections=64)
            housing.append(plate.difference(port))
        housing.append(tm.creation.cylinder(radius=4,segment=[[x-w/2,-30,-103],[x+w/2,-30,-103]]))
        for offset in (-30,0):
            stage.append(axial(x,offset,-103,4 if offset else 12.6,13.6,w-1))
            for i in range(16):
                a=i*math.pi/8+(math.pi/16 if offset==0 else 0)
                t=block((x,14.9,0),(w-1,3,2.8))
                t.apply_transform(tm.transformations.rotation_matrix(a,[1,0,0]))
                stage.append(t.apply_translation([0,offset,-103]))
        b.mesh('OilPump',name,join(stage),'9d7947' if name=='Pressure' else '727e88',E+'Oil0')
    replace(b,'OilPump','Oil0/Pumps',join(housing))
    b.mesh('OilPump','PortCollars',join([axial(-267,0,-103,10,14,8),
        ring((25,0,-143),(25,0,-127),10.6,13.5),ring((87,-62,-103),(87,-51,-103),9,12),
        ring((25,-62,-103),(25,-51,-103),10.1,13)]),'b99668',E+'Oil0')

def exhaust(b):
    headers=[]; catalysts=[]; cores=[]; bolts=[]; silencers=[]
    for s in (-1,1):
        y=442*s
        for x in ([-88.5,29.5,147.5] if s==1 else [-147.5,-29.5,88.5]):
            p=[(x,241*s,-83),(x,241*s,-131),(.72*x-28,s*250,-167),(-95,250*s,-197)]
            headers.extend(ring(a,c,15.8,17,24) for a,c in zip(p,p[1:]))
            for dx in (-23,23):
                bolts.append(tm.creation.cylinder(radius=4,segment=[(x+dx,241*s,-91),(x+dx,241*s,-83)],sections=6))
        p=[(-133,y,-164),(-133,y,-211),(-119,s*350,-218),(-95,s*250,-197)]
        headers.extend(ring(a,c,20.3,21.5,24) for a,c in zip(p,p[1:]))
        catalysts.extend([axial(-232.5,y,-116,26,27.5,45),axial(-291,y,-116,48,49.5,72),
                          axial(-256,y,-116,26,48,2),axial(-326,y,-116,26,48,2)])
        # Square-cell pitch corresponding to 200 cpsi. End faces share the
        # same lattice through the monolith. Approximate the circular boundary.
        for j in range(-25,26):
            d=j*PITCH
            span=2*math.sqrt(CORE_RADIUS**2-d**2)
            cores.append(block((-291,y+d,-116),(62,WALL,span)))
            cores.append(block((-291,y,-116+d),(62,span,WALL)))
        shell=axial(-169,640*s,-92,92.8,94,306)
        shell.apply_translation([0,0,92]).apply_scale([1,1,.76]).apply_translation([0,0,-92])
        def ovalcap(x):
            disk=tm.creation.cylinder(radius=92.8,segment=[(x,640*s,-92),(x+1.2,640*s,-92)],sections=48)
            disk.apply_translation([0,0,92]).apply_scale([1,1,.76]).apply_translation([0,0,-92])
            return disk
        ports=[tm.creation.cylinder(radius=27.5,segment=[(-324,591*s,-104),(-318,591*s,-104)]),
               tm.creation.cylinder(radius=29,segment=[(-324,687*s,-83),(-318,687*s,-83)])]
        silencers.extend([shell,ovalcap(-322).difference(ports),ovalcap(-17.2)])
        for z,dy,ro in [(-104,591,27.5),(-83,687,29)]:
            silencers.append(axial(-191,dy*s,z,ro-1.2,ro,260))
        side='L' if s>0 else 'R'
        for k,old in [('Compressor',20.25),('Turbine',24.485)]:
            path='Rotors0/'+k+side+'Wheel'
            wheel=raw(b.stage,path)
            base=np.array([y,-116])
            radius=np.linalg.norm(wheel.vertices[:,1:]-base,axis=1)
            tip=np.isclose(radius,old,atol=.001)
            assert tip.sum()>40 and np.all((wheel.vertices[tip,0]<-10))
            wheel.vertices[tip,1:]=base+(wheel.vertices[tip,1:]-base)*(25/old)
            assert np.allclose(np.linalg.norm(wheel.vertices[tip,1:]-base,axis=1),25,atol=.001)
            rotor=geometry(b.stage,E+path,wheel)
            attr(rotor,'studyTipDiameterMm',50.)
            attr(rotor,'physicalFitVerified',False)
            spin(rotor,y,-116,2)
            # Display-only bore clearance on the original inlet and exit sleeves.
            path='K160/'+k+side
            case=raw(b.stage,path)
            radii=np.linalg.norm(case.vertices[:,1:]-base,axis=1)
            for prior in [23,25]:
                bore=np.isclose(radii,prior,atol=.001)
                assert bore.sum()>=96
                case.vertices[bore,1:]=base+(case.vertices[bore,1:]-base)*(26/prior)
            attr(geometry(b.stage,E+path,case),'physicalFitVerified',False)
        spin(b.stage.GetPrimAtPath(E+'Rotors0/CommonShaft'+side),y,-116,2)
    replace(b,'Exhaust','Exhaust0/Headers',join(headers))
    replace(b,'Exhaust','Exhaust0/Catalysts',join(catalysts))
    replace(b,'Exhaust','Silencers0/SideMufflers',join(silencers))
    b.mesh('Exhaust','Core200',join(cores),'a98d77',E+'Exhaust0')
    b.mesh('Exhaust','HeaderFasteners',join(bolts),'b6b0a8',E+'Exhaust0')
    # Two journal sleeves in the centre housing with bore for the common shaft.
    for side,y in [('L',442),('R',-442)]:
        replace(b,'Turbo','K160/BearingHousings'+side,join([axial(-80.5,y,-116,9,29,65),
          axial(-103,y,-116,29,39,12),axial(-58,y,-116,29,39,12)]))
        b.mesh('Turbo','BearingPair'+side,join([axial(x,y,-116,3.2,9,11) for x in (-103,-58)]),'a98d60',E+'K160')
    replace(b,'Turbo','Oil0/TurboBearings',join([axial(-80.5,y,-116,3.6,8.9,34) for y in (-442,442)]))

def charge(b):
    # Replace solid charge blocks with alternating sheet and flow gaps. Keep
    # the exact outer bounds, inlet tanks and split collector of the reference.
    layers=[]
    for s in (-1,1):
        for z in np.linspace(308.35,367.65,15):
            layers.append(block((33,s*170,z),(270,260,.7)))
    replace(b,'ChargeCooling','Cooler0/Matrix',join(layers))

def install(b):
    for fn in (cooling,valves,oil,exhaust,charge):
        fn(b)
    def register(key,paths,*info):
        for path in paths.split():
            prim=b.stage.GetPrimAtPath(E+path)
            assert prim and prim.IsActive(),path
            b.link(key,E+path)
        b.info(key,*info)
    register('Crankcase','CaseL0 CaseR0 Main0 crank0 Heads0',
        'Split case, crank and seven web positions in the 4.0 L section study.',
        'Aluminium case and steel crank study','Crank saddles, deck, heads and bellhousing',
        '720° crank motion and case clearance sweep','Casting sections, bore alignment, oil clearances and flywheel contacts')
    register('Cylinders','Barrels0 Seals0/CylinderBaseRings '+' '.join('liner%d'%i for i in range(1,7)),
        'Six split 103 mm liner sections with fins and base seals.','Billet aluminium candidate',
        'Spigots, studs, case registers and head faces','Swept volume and moving ring gap screen','Material, plating, installed bore distortion and seal compression')
    register('Pistons',' '.join('piston%d'%i for i in range(1,7)),
        'Six crowns and ring packs with revised pin height for 80 mm stroke.','Forged aluminium candidate',
        'Pin, rod small end, bore and combustion space','Crank-slider lift, mean speed and crown gaps','Box struts, ring gaps, pin bosses and hot dimensions')
    register('Rods',' '.join('rod%d'%i for i in range(1,7)),
        'Six articulated 127 mm centre-distance rod studies.','Titanium candidate with steel hardware',
        'Crank journals, shells, bolts and wrist pins','Rigid-body rod swing and web proximity','Big-end width, section, alloy, fasteners, balance and fatigue')
    register('ValveGear','CamL0 CamR0 '+' '.join('Valve'+k+str(i)+'0' for k in 'IE' for i in range(1,7)),
        'Twelve hollow valve stems, fixed guide sleeves and moving retainers.','Steel valve and titanium retainer hypothesis',
        'Cam, rocker, guide, spring, seat and piston','Inherited dial-constrained 720° lift and moving clearances','Wall section, stem ends, lash, spring force, guide fit and thermal growth')
    register('OilPump','Main0/Intermediate Recovery0 Supply0 Drain0 Jets0',
        'One pressure pair and two scavenge gear pairs in section. Separate turbo recovery retained.','Aluminium body and steel gear study',
        'Intermediate drive, case windows, sump, tank, feed and recovery galleries','Pressure and scavenge flow sensitivity with oil energy balance','Actual GT3 part revision, gear profile, drive, pickup, port registration, pressure and aeration')
    register('CoolingFan','Fan0 Duct0 Belts0/ShaftNuts',
        'Eleven-blade fan, stator and one shared fan and alternator belt.','Carbon composite impeller and duct candidate, metal hub',
        'Crank, hub, generator shaft, fan band and belt plane','Common 1.80 speed ratio and fan tip speed','Drive design, pulley alignment, hot idle charging, balance, airflow and overspeed')
    register('Throttles',' '.join('SleeperInduction/'+('Left' if i<=3 else 'Right')+'/ITB'+str(i) for i in range(1,7)),
        'Six individual 45 mm throttle sections and injector sockets.','Alloy bodies and metal blades',
        'Heads, runner flanges, actuator and plenums','Separate blade articulation and full-open area velocity','Shaft leakage, throttle map, sensor correlation and fault response')
    register('Plenums','SleeperInduction/Left/Plenum SleeperInduction/Right/Plenum SleeperInduction/Distributor SleeperInduction/Left/Feed SleeperInduction/Right/Feed',
        'Two rounded low charge chambers with centre distributor and feeds.','Carbon composite candidate with alloy feeds',
        'Cooler throat, hoses, runners and lid','Per-bank volumetric demand and feed velocity','Flow distribution, lid and seal geometry, cyclic pressure strength')
    register('Turbo','K160 Rotors0',
        'TTE650-inspired 50 mm inlet and outlet study with twin bearing sections and 6+6 compressors.','Steel journal and bronze sleeve studies',
        'Collectors, turbine outlet, oil feed and drain, wastegate and charge riser','Family-map interpolation in range only. USD rotor motion is slowed for inspection.','Exact compressor and turbine maps, trim, loaded clearances, overspeed and wastegate response')
    register('Exhaust','Exhaust0/Collectors Exhaust0/HotFlanges Silencers0/SideBends Silencers0/TailElbows Silencers0/OvalTips',
        'Hollow header sections, paired 200 cpsi matrices and thin-wall silencers.','Nickel alloy headers, titanium fastener candidate and metal cans',
        'Heads, collectors, turbine, catalysts, silencer straps and tips','Catalyst open-area and per-bank superficial velocity screen','Joint transitions, backpressure, emissions, hanger loads and thermal isolation')
    register('CoolingTin','Tin0/SidePanels Tin0/EndPanels',
        'Side closures with returns and edge stiffeners.','Black composite concept',
        'Case edges, surrounding bay ledge and seal','Fixed closure geometry and assumed leakage sensitivity','Seam gaps, air bypass, heat shields and laminate integrity')
    register('ChargeCooling','Cooler0/Channels Cooler0/Tanks Cooler0/Endplates Cooler0/Centre Charge0 CoolerMount0',
        'Twin channel packs in the original saddle with 15 layer sheets per side.','Aluminium core and tank study',
        'Risers, tanks, support bridge, plenum inlet and deck seal','Charge heat balance and matrix proximity','Actual core conductance, pressure drop, mounts and duct flow')

def inputs():
    pins={PET:'b67cf3586f9a92bee5ccc8e84462515231c84ddd23c610e4a2e739fedb1166aa',
          PRE/'GTSleeper.usdc':'6569bab139f75033fa8742f7d914da37ff056bf9b8bbd2661b3f6461a201919a',
          PRE/'performance_heat.csv':'29b531f12af8ac92151816f1ae1f3ff47c93c305427eb848fe68ce6f8262e085',
          CAL/'assumptions.json':'cdfebf84b43bfa85a628b006d34ad365b1813ad40a2eabd2645cac7eda94e046',
          CAL/'k16.json':'2b7e757593e321f71fd28eccb01058766a6d6dc03f5de07bb0ab400e90c341a5',
          CAL/'calibration.py':'84b39de0c38da3099b1a31ff0ff9bb331c06bd31f0ddbeb82794349ded2817a6',
          CAL/'engine.py':'0e92828d876728a74f93a5f4e19b36da53596f2be90dffea5f1c0b4077a17761'}
    for p,h in pins.items():
        with p.open('rb') as fp:assert hashlib.file_digest(fp,'sha256').hexdigest()==h,p
    for n,ids in [('55',['993 105 901 51']),('67',['964 107 011 14']),('78',['999 192 343 50','999 192 373 50'])]:
        txt=subprocess.check_output(['pdftotext','-layout','-f',n,'-l',n,str(PET),'-'],text=True)
        assert all(k in txt for k in ids)
    return {p.name:h for p,h in pins.items()}

def simulate():
    # Use the pinned earlier map evaluator in a fresh process to avoid aliasing
    # its separate engine.py. The outlet pressure required for power is solved
    # here. No extrapolated shaft speeds are permitted.
    src=inputs()
    prior=json.loads((CAL/'assumptions.json').read_text())
    air,oil=prior['air'],prior['oil']
    with (PRE/'performance_heat.csv').open() as fp:
        eff=float(next(r for r in csv.DictReader(fp) if r['case']=='central')['assumed_efficiency'])
    assert .27<eff<.28
    rated=650*.7456998715822702
    ambient=air['ambient_C']+273.15
    cp=air['cp']
    rows=[]
    for ceiling in (712,890):
        for rpm in range(800,6721,5):
            tip=.245*math.pi*SPEED*rpm/60
            q=oil['pressure_proxy_L_min']*rpm/oil['proxy_rpm']
            sc=oil['scavenge_proxy_L_min']*rpm/oil['proxy_rpm']
            row=dict(request_Nm=ceiling,rpm=rpm,mean_piston_m_s=2*.08*rpm/60,
                     tdc_piston_accel_m_s2=.04*(2*math.pi*rpm/60)**2*(1+40/ROD),
                     fan_generator_rpm=SPEED*rpm,fan_tip_m_s=tip,
                     pressure_ref_L_min=q,scavenge_ref_L_min=sc,
                     measured_pressure_bar=None,measured_oil_flow_L_min=None)
            rows.append(row)
            if rpm<3500:continue
            power=min(rated,ceiling*rpm*math.pi/30000)
            fuel=power/eff
            m=fuel*12.3/44000
            volume=DISP*1e-6*rpm/120*np.interp(rpm,*np.asarray(prior['ve_schedule']).T)
            charge=ambient
            for _ in range(50):
                pr=(m/volume*air['gas_constant']*charge+10000)/air['pressure_Pa']
                comp=ambient*(1+(pr**(1-1/air['gamma'])-1)/.7)
                update=ambient+(comp-ambient)*.35
                if abs(update-charge)<1e-7:break
                charge=update
            else:raise ArithmeticError('charge convergence failed')
            assert comp>charge>ambient and pr>1
            cooling=cp*m*(comp-charge)/1000
            oil_heat=(fuel-power-cooling)*.1
            supply=q*.82
            rise=oil_heat*60000/(supply*oil['density_kg_L']*oil['cp'])
            assert abs(cooling+power+10*oil_heat-fuel)<1e-6
            # Assumed 900 K catalyst inlet and one atmosphere. Surrogate gas properties.
            exhaust_v=(m+fuel/44000)*air['gas_constant']*900/air['pressure_Pa']/2
            face=math.pi*(CORE_RADIUS/1000)**2
            each=m/2*air['gas_constant']*ambient/air['pressure_Pa']*1000*math.sqrt(293/ambient)
            row.update(input_Nm=power*30000/(rpm*math.pi),power_kW=power,bmep_bar=4*math.pi*power*30000/(rpm*math.pi*DISP*1e-6)/1e5,
                       corrected_inlet_L_s_each=each,pr=pr,compressor_C=comp-273.15,
                       required_mass_kg_s=m,charge_C=charge-273.15,cooler_kW=cooling,oil_heat_kW=oil_heat,oil_rise_K=rise,
                       ITB_full_open_m_s=volume/(6*math.pi*.0225**2),feed_each_m_s=volume/(2*math.pi*.022**2),
                       catalyst_face_m_s=exhaust_v/face,catalyst_channel_m_s=exhaust_v/(face*(1-WALL/PITCH)**2),
                       duct_feed_no_leak_kg_s=cooling*1000/(cp*40),duct_feed_15pct_leak_kg_s=cooling*1000/(cp*40*.85),
                       verified_turbo_speed_rpm=None)
    demand=[x for x in rows if 'pr' in x]
    pairs=[[x['corrected_inlet_L_s_each'],x['pr']] for x in demand]
    code="""import json,sys,numpy as np,calibration as c
q,p=np.array(json.load(sys.stdin)).T
rpm=1000*c.speed(q,p)*np.sqrt(c.T/c.chart['reference_K'])
print(json.dumps([v if np.isfinite(v) else None for v in rpm],allow_nan=False))"""
    speed=json.loads(subprocess.check_output([sys.executable,'-B','-c',code],cwd=CAL,text=True,input=json.dumps(pairs)))
    assert len(rows)==2370 and len(speed)==len(demand)==1290
    for point,v in zip(demand,speed):point['family_k16_rpm']=v
    assert all(p['duct_feed_15pct_leak_kg_s']>p['duct_feed_no_leak_kg_s'] for p in demand)
    assert abs(demand[-1]['power_kW']-rated)<1e-6
    with open('engine_sim.csv','w',newline='') as fp:
        w=csv.DictWriter(fp,fieldnames=demand[-1].keys())
        w.writeheader()
        for r in rows:w.writerow({k:round(v,6) if isinstance(v,float) else v for k,v in r.items()})
    prior_map=json.loads((CAL/'k16.json').read_text())
    chart_peak=max(pair[1] for line in prior_map['krpm'].values() for pair in line)
    min_pr=min(point['pr'] for point in demand)
    assert min_pr>chart_peak and all(v is None for v in speed)
    return dict(inputs=src,chart_peak_pr=chart_peak,min_required_pr=min_pr,listing_PS=650,
                listing_kW=650*.73549875,target_mechanical_hp=650,target_kW=rated,displacement_cc=DISP,drive_ratio=SPEED,trace_rows=len(rows),demand_rows=len(demand),
                supported_map_rows=sum(v is not None for v in speed),verified_turbo_rpm=None,verified_oil_flow_L_min=None,
                verified_power_kW=None,verified_capacity_Nm=None,
                comparison=[r for r in demand if r['rpm'] in (3500,4500,6500)])

def check():
    from build import source,Builder
    b=Builder(source())
    install(b)
    assert len(b.records)==13 and set(b.records)==set(b.links)
    for path in b.new:
        g=G.Mesh.Get(b.stage,path)
        assert np.isfinite(g.GetPointsAttr().Get()).all()
    xf=G.Xformable(b.stage.GetPrimAtPath(E+'Fan0'))
    assert len(xf.GetTimeSamples())==241
    for j,t in enumerate(xf.GetTimeSamples()):
        m=np.array(xf.GetLocalTransformation(t))
        axis=np.array([0,0,.229,1])
        assert np.allclose(axis@m,axis,atol=1e-7)
        assert np.isclose(m[1,1],math.cos(math.radians(j*3*SPEED)),atol=1e-7)
    return dict(entries=len(b.records),added_meshes=len(b.new),fan_poses=241)

if __name__=='__main__':
    report=simulate()
    report.update(check())
    Path('engine_results.json').write_text(json.dumps(report,indent=2,allow_nan=False)+'\n')
    print(report['supported_map_rows'],'map-covered points of',report['demand_rows'],'demand points')
