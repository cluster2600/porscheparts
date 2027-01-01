"""Nonfunctional package and network trials, in the existing world frame (mm)."""
from pathlib import Path
import os
from build import HERE,PRE,attr,G
from pxr import Gf
import csv,hashlib,itertools,json,math,subprocess
import numpy as np
import trimesh as tm
V=HERE.parent/'993-turbo-vehicle-20261230'
D=HERE.parent/'993-turbo-winter-20270101'
E='/Turbo/Engine/'
F='/Turbo/GT/Climate/'
alu,carbon,copper,rubber,red,blue='a6b0b7','393e46','bc7940','222931','ad392f','30617a'
def box(c,d):return tm.creation.box(d).apply_translation(c)
def cyl(a,b,r,inner=0):
    return tm.creation.annulus(inner,r,segment=[a,b],sections=32) if inner else tm.creation.cylinder(radius=r,segment=[a,b],sections=24)
merge=tm.util.concatenate
def route(points,r):
    return merge([cyl(a,b,r) for a,b in zip(points,points[1:])]+[tm.creation.icosphere(1,radius=r).apply_translation(c) for c in points[1:-1]])
def save(name,rows):
    with open(name+'.csv','w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def audit():
    pdf=Path(os.environ['TWIN_993_PET'])
    for f,h in [(pdf,json.loads((PRE/'awd.json').read_text())['source_sha256'][pdf.name]),
                (V/'circuits.csv','c302f249ac27f87b7b902538d8f6780784dbb7e75a874b9a80719efadb57b85c'),
                (V/'connector_positions.csv','760ce2a1f4e67fbb751dc47e2eeb971d1d7b656d8dce8bb9a7526f7014ac46ad')]:
        assert hashlib.sha256(f.read_bytes()).hexdigest()==h
    for n,num in [(246,'993 347 011 00'),(612,'12 V 75 AH'),(623,'993 612 173 19')]:
        assert num in subprocess.check_output(['pdftotext','-layout','-f',str(n),'-l',str(n),str(pdf),'-'],text=True)
    with (V/'circuits.csv').open() as f:rows=list(csv.DictReader(f))
    seen=set()
    for i,r in enumerate(rows,1):
        ends=(r['source'],r['source_pin'],r['target'],r['target_pin'])
        if 'Comparison' in r['variant']:label='comparison only'
        elif 'IdleAdjuster' in ends or 'Meter' in ends or 'ThrottleSwitch' in ends:label='review after electronic throttle and MAP conversion'
        elif 'DME' in ends:label='map through adapter'
        elif any(x in ' '.join(ends).lower() for x in ('climate','compressor','air conditioning','a/c')):label='review HVAC interface'
        else:label='retain pending trace'
        r.update(row=i,disposition=label,repeated_endpoints=ends in seen,verified_gt_pin=None,remove_authorized=False)
        seen.add(ends)
    assert len(rows)==1115 and sum('adapter' in r['disposition'] for r in rows)>30
    save('circuit_review',rows)

def schedule(t):
    # Illustrative speed trace, independent of the slow crank replay.
    rpm=float(np.interp(t,[0,100,230,300,480,600],[850,2600,6100,3400,6000,850]))
    kmh=float(np.interp(t,[0,120,300,480,600],[0,45,95,155,0]))
    return rpm,kmh
def signals(rpm,speed,map_kpa,temp_c,ve,valid):
    if not valid or not (0<=rpm<=7000 and 20<=map_kpa<=250 and -40<=temp_c<=125 and 0<=speed<=350):
        return None,None,None
    return (map_kpa*1000/(287.05*(temp_c+273.15))*.004*rpm/120*ve,rpm*3/60,speed/3.6/1.94)
def simulate():
    audit()
    curves=[]
    for t in range(601):
        rpm,speed=schedule(t)
        kpa=float(np.interp(rpm,[850,3000,6100],[40,100,180]))
        flow,hz,revs=signals(rpm,speed,kpa,35,.9,True)
        assert abs(hz*20-rpm)<1e-7 and abs(revs*1.94*3.6-speed)<1e-7
        curves.append(dict(frame=t,engine_rpm=rpm,vehicle_kmh=speed,MAP_kPa_abs=kpa,air_kg_s=flow,
                           tach_trial_Hz=hz,wheel_rev_s=revs,verified_pin=None))
    for bad in [(7500,0,80,25,.9,True),(850,0,500,35,.9,True),(850,0,60,35,.9,False)]:
        assert signals(*bad)==(None,None,None)
    save('instruments',curves)
    budgets=[]
    for idle,rpm,amps in [(True,850,75),(True,850,100),(True,850,125),(False,3000,180),(False,3000,240)]:
        for base,pump,ac in itertools.product([35,60],[0,25,60],[0,40,80]):
            demand=base+pump+ac+(24 if ac else 0)
            available=amps-base-pump
            usable=max(0,min(ac,available-24))
            deficit=max(0,demand-amps)
            assert 0<=usable<=ac and (not usable or usable+24<=available)
            budgets.append(dict(engine_rpm=rpm,common_drive_rpm=rpm*1.8,assumed_A=amps,base_A=base,
                   steering_A=pump,compressor_request_A=ac,total_A=demand,margin_A=amps-demand,
                   uncurtailed_deficit_60s_Ah=deficit/60,compressor_budget_A=usable,
                   after_shedding_margin_A=available-usable-(24 if usable else 0),
                   shaft_kW_if_65pct=min(amps,demand)*14/.65/1000,measured_margin_A=None))
    save('electrical_budget',budgets)
    for row in budgets:
        if row['steering_A']==60 and row['base_A']==60 and row['assumed_A']==100:assert row['after_shedding_margin_A']==-20
    save('start_load',[dict(bus_V=v,efficiency=eff,trial_kW=2,terminal_A=2000/v/eff,
          three_seconds_Ah=2000/v/eff/1200,verified_cold_current_A=None) for v,eff in itertools.product((9,11,12),(.60,.75,.85))])
    save('heater_flow',[dict(flow_m3h=q,temperature_rise_K=dt,sensible_W=1.2*1005*q/3600*dt,
                  measured_defrost_min=None) for q,dt in itertools.product((80,160,240),(15,35,55))])
    print('1,115 wiring evidence rows, 601 signal frames, 90 independent bus cases, 9 starter and 9 warm-air cases.')
def install(b):
    s=b.stage
    def add(key,name,mesh,col):
        if key=='ECU':mesh.apply_translation([-342,147,34])
        return b.mesh(key,name,mesh,col)
    # Replace the display DME with a 107.5 x 127.5 x 38.7 mm ECU study.
    for k in ('ControlUnit','ControlUnitLid','ControlUnitSocket'):b.hide(E+'DME0/'+k)
    add('ECU','Computer',box([-1028,355,243],[107.5,127.5,38.7]),carbon)
    add('ECU','Spreader',merge([box([-1028,y,264],[100,2,3]) for y in np.linspace(303,407,14)]),alu)
    add('ECU','AdapterPlate',box([-1028,355,221],[138,160,5]),alu)
    for key,rows,y in [('A',17,328),('B',13,387)]:
        add('ECU','Socket'+key,box([-1092,y,243],[20,rows*3+4,22]),rubber)
        add('ECU','Contacts'+key,merge([cyl([-1105,y+3*j,243+z],[-1102,y+3*j,243+z],.65)
             for j in range(-(rows//2),rows//2+1) for z in (-3,3)]),copper)
    b.info('ECU','M130 envelope, two connector groups, thermal fins and adapter plate','Aluminium and insulated terminal study',
           'DME cradle, engine grounds, ignition and injection channels, pedal and two throttle banks',
           'Speed-density airflow from absolute pressure, temperature and a trial volumetric efficiency. Invalid telemetry produces no output.',
           'Firmware, calibration, dual-bank actuator support, knock protection and actual pins')
    add('Gauges','Converter',box([-523,337,664],[82,112,28]),carbon)
    add('Gauges','Headers',merge([box([-569,y,664],[10,24,12]) for y in (307,337,367)]),copper)
    for name,y,z,top in [('DashRPM',384.4,715.5,8000),('DashSpeed',243.7,717.5,320)]:
        path='/Turbo/Cabin/'+name
        p=s.GetPrimAtPath(path)
        xf=G.Xformable(p)
        assert not xf.GetOrderedXformOps()
        a=xf.AddTranslateOp(opSuffix='pivot');a.Set(Gf.Vec3d(-.673,y*.001,z*.001))
        rot=xf.AddRotateXOp()
        xf.AddTranslateOp(opSuffix='pivot',isInverseOp=True)
        for t in range(601):
            value=schedule(t)[int(name=='DashSpeed')]
            rot.Set(float(65-250*value/top),t)
        b.link('Gauges',path)
    b.link('Gauges','/Turbo/Cabin/DashFaces')
    b.info('Gauges','Signal bridge driving two existing analogue needles','Sealed electronics and VDO reference',
           'Speed sender, tachometer signal, dash loom, lamp returns','601 rpm and speed samples animate both needles with provisional dial scaling.',
           'Waveforms, actual VDO indexing, pulse counts, isolation, warning lamp logic')
    # Keep the stock shell and substitute modules within its original packaging budgets.
    b.hide(F+'Cassette')
    for part in ('Core','VA15','Mk3'):b.link('Climate',F+part)
    if not b.alternate:b.hide(F+'Flash')
    else:b.link('Climate',F+'Flash')
    add('Climate','Cradle',box([495,-152,383],[220,460,8]),alu)
    add('Climate','Compressor',cyl([495,-373,488],[495,-116,488], 80),carbon)
    add('Climate','CompressorHoops',merge([cyl([495,y,488],[495,y+9,488],83,80) for y in (-340,-154)]),alu)
    add('Climate','Electronics',box([495,-244,582],[137,192,26]),alu)
    add('Climate','EvaporatorTubes',merge([cyl([-377,-181,z],[-377,181,z],3) for z in range(646,791,9)]),alu)
    add('Climate','Fins',merge([box([437,y,515],[5,.8,260]) for y in np.arange(97,459,6)]),alu)
    if not b.alternate:add('Climate','ReceiverDrier',cyl([655,-105,385],[655,-105,550],32),alu)
    for i,pts in enumerate([[(535,-116,495),(610,-92,495),(610,78,495),(452,90,495)],
                           [(452,90,420),(610,72,420),(655,-105,438)],
                           [(655,-105,540),(635,-400,570),(300,-410,580),(-120,-250,630),(-162,-146,679)],
                           [(-162,-109,700),(-82,-314,627),(200,-391,586),(400,-390,520),(473,-373,520)]]):
        add('Climate','Refrigerant'+str(i),route(pts,7 if i==3 else 5),rubber)
    b.info('Climate',('ElectroKlima heat pump with flash tank' if b.alternate else 'Electrocooler concept with receiver drier')+', compressor, fin packs and four line runs',
           'Aluminium and barrier hose studies','Front cassette, heat exchangers, blower, pressure interlocks and bus',
           'Electrical demand and shedding screen with 24 A auxiliaries. Refrigerant lines are routing proposals.',
           'Condenser count, blower, fittings, air path, pressure limits, actual hot and cold maps')
    add('Battery','LithiumCase',box([495,-12,474.5],[165,127,175]),rubber)
    add('Battery','ClampingRails',merge([box([495,y,393],[176,6,12]) for y in (-79,55)]),alu)
    add('Battery','Cover',box([495,-12,565],[165,127,6]),carbon)
    for side,y,col in [('Positive',-60,red),('Negative',35,blue)]:
        add('Battery',side,cyl([545,y,568],[545,y,580],9),col)
    b.info('Battery','Compact lithium envelope, separate terminals and hold-downs','ATX30-HD size study, 24 Ah actual',
           'Tray, BMS, starter supply, grounds and high-current protection','Computes uncurtailed Ah demand from bus deficits. No discharge credit in the load limit.',
           'Automotive compatibility, cold charging, crank voltage, reserve and BMS trip data')
    b.link('Alternator',E+'Generator0')
    add('Alternator','CoolingRings',merge([cyl([x,0,622],[x+2,0,622],58,54) for x in np.arange(-2938,-2890,6)]),alu)
    add('Alternator','OutputStud',cyl([-2785,23,622],[-2768,23,622],5),copper)
    add('Alternator','Rectifier',cyl([-2785,0,622],[-2778,0,622],48,33),carbon)
    b.info('Alternator','240 A study with common pulley axis, cooling ribs, output stud and rectifier',
           'Aluminium, copper and reference housing','Fan hub, belt plane, B+ protection, excitation and return',
           'Uses 1.80 shaft ratio and independent current bounds. Converts electrical demand to shaft load.',
           'Hot output vs rpm, speed limit, belt forces, cooling, actual envelope')
    for k in ['AuxBlower','BlowerSeams']:b.hide(E+'Heating0/'+k)
    add('Heater','Bypass',route([[-2900,322,712],[-2940,343,697],[-2960,309,653]],31),rubber)
    add('Heater','Clamps',merge([cyl([-2900,322,712],[-2906,325.15,709.75],33,31),cyl([-2957,314.1,659.6],[-2960,309,653],33,31)]),alu)
    b.link('Heater',E+'Heating0/AirManifold')
    b.info('Heater','Rear blower bypass and two collars with heat exchanger path retained','Duct and steel collar study',
           'Fan takeoff, warm air manifold, flap controls and defrost outlets','Nine sensible-heat cases vary delivered flow and temperature rise.',
           'Actual joint axes, after-run cooling, heat at idle, outlet distribution and glass clearing')
    b.hide(E+'Starter0/StarterMotor')
    add('Starter','MotorBarrel',cyl([-2390,129,249],[-2306,129,249],37),carbon)
    add('Starter','Solenoid',cyl([-2398,130,305],[-2320,130,305],17),alu)
    add('Starter','PowerPost',cyl([-2328,144,305],[-2328,161,305],5),copper)
    add('Starter','Reduction',cyl([-2428,129,249],[-2390,129,249],41),alu)
    add('Starter','Pinion',merge([cyl([-2454,129,249],[-2428,129,249],12)]+[box([-2441,129,262],[24,4,4]).apply_transform(tm.transformations.rotation_matrix(a,[1,0,0],[-2441,129,249])) for a in np.arange(10)*math.pi/5]),copper)
    b.info('Starter','Gear reduction starter with solenoid and pinion envelope','2 kW class motor and aluminium case',
           'Bellhousing, ring gear, battery and start relay','Terminal current and three-second energy demand for nine voltage and efficiency combinations.',
           'True tooth count, centre distance, engagement, cold torque, terminals and overrunning clutch')
    assist(b)
    harness(b)

def assist(b):
    for p in list(b.stage.GetPrimAtPath(E+'Assist0').GetChildren()):b.hide(p.GetPath())
    def add(key,name,mesh,col):
        if name in ('Pump','Motor','Cap','Reservoir'):mesh.apply_translation([112,0,38.5])
        return b.mesh(key,name,mesh,col)
    add('Steering' ,'RackBody',cyl([-123,-276,225.6],[-123,276,225.6],18,11),alu)
    add('Steering','RackGuides',merge([cyl([-123,i*276,225.6],[-123,i*315,225.6],16,10) for i in (-1,1)]),rubber)
    add('Steering','Motor',cyl([188,-266,337],[188,-266,453],61),carbon)
    add('Steering','Pump',cyl([188,-266,453],[188,-266,484],57),alu)
    add('Steering','Reservoir',cyl([188,-266,484],[188,-266,541],55),rubber)
    add('Steering','Cap',cyl([188,-266,541],[188,-266,550],26),copper)
    for idx,offset in enumerate((0,23)):
        pts=[[300,-320+offset*.16,506+offset*.35],[274+offset,-347,501],[258+offset,-369,300],[125,-356+offset,282],
          [-105,-253+offset,287],[-123,-246+offset,243]]
        add('Steering',['Pressure','Return'][idx],route(pts,6+idx),[carbon,blue][idx])
    b.info('Steering','Front electrohydraulic pump, rack tube, pressure and return paths','Hydraulic trial with integral reservoir',
           'Original tie rod axes, rack, power and chassis brackets','0, 25 and 60 A assist requests compete with HVAC in the bus model.',
           'Pump and rack compatibility, flow, pressure, assistance law, fault response, centring and stops')

def harness(b):
    # These are geometric routing nodes, never terminal assignments.
    nodes=dict(battery=[545,-60,580],pdu=[334,-370,530],earth=[545,35,580],ground=[342,-314,434],
          starter=[-2328,161,305],generator=[-2768,23,622],ecu=[-1447,475,274],
          gateway=[-569,337,664],cluster=[-616,335,743],steering=[300,-325,447.5],
          compressor=[495,-244,595],blower=[-162,30,691],condenser=[570,276,514],
          front=[-416,-478,550],rear=[-2270,294,341],dbwL=[-2749.77,287,525.92],dbwR=[-2750.77,-287,525.92],
          speed=[-2400,258,394],map=[-2554.77,287,525.92],audio=[-545,-162,584])
    wire=[
     ('BatteryBus','battery','pdu',6,red,[(600,-60,585),(611,-390,585),(345,-390,542)]),
     ('Return','earth','ground',6,rubber,[(364,35,580),(344,24,490)]),
     ('StarterFeed','pdu','starter',5,red,[(359,-330,312),(350,315,300),(133,315,300),(-234,315,300),(-526,286,296),(-810,286,288),(-1380,286,283),(-1840,286,283),(-2220,222,318),(-2280,189,317)]),
     ('Charge','starter','generator',5,red,[(-2268,184,397),(-2336,215,578),(-2431,276,571),(-2650,369,569),(-2780,384,613),(-2842,212,623),(-2766,95,618)]),
     ('ClimateFeed','pdu','compressor',4,red,[(362,-377,608),(466,-342,607)]),
     ('AssistFeed','pdu','steering',4,red,[(315,-350,447.5)]),
     ('BlowerFeed','pdu','blower',3,blue,[(230,-384,609),(-135,-305,620)]),
     ('CoilFan','pdu','condenser',3,blue,[(339,-392,334),(615,-381,363),(616,275,390)]),
     ('DashSupply','pdu','front',4,carbon,[(252,-400,542),(-128,-442,547)]),
     ('ECUFeed','front','ecu',4,rubber,[(-494,-565,382),(-689,-590,298),(-784,588,283),(-1285,598,279),(-1423,583,275)]),
     ('CANTwistedPair','ecu','gateway',3,blue,[(-1433,608,277),(-687,604,278),(-534,524,517)]),
     ('Instruments','gateway','cluster',3,copper,[(-582,351,706)]),
     ('AudioBranch','front','audio',3,carbon,[(-499,-336,565)]),
     ('EngineTrunk','ecu','rear',7,rubber,[(-1470,475,279),(-1700,475,274),(-2212,345,283)]),
     ('LeftActuator','rear','dbwL',3,blue,[(-2332,348,510),(-2550,368,532),(-2730,333,532)]),
     ('RightActuator','rear','dbwR',3,blue,[(-2162,245,597),(-2187,-335,597),(-2464,-359,570),(-2710,-366,523)]),
     ('Position','speed','rear',3,copper,[(-2336,278,382)]),
     ('Pressure','map','rear',3,copper,[(-2542,328,539),(-2358,355,531)])]
    rows=[]
    for name,a,z,r,color,via in wire:
        pts=[nodes[a],*via,nodes[z]]
        p=b.mesh('CustomLoom',name,route(pts,r),color)
        attr(p,'fromNode',a);attr(p,'toNode',z)
        length=float(np.linalg.norm(np.diff(pts,axis=0),axis=1).sum())
        attr(p,'centrelineMm',length)
        rows.append(dict(branch=name,source=a,target=z,display_length_mm=round(length,2),
                         display_diameter_mm=2*r,polyline_mm=json.dumps(pts),verified_cut_mm=None,terminal=None,fuse_A=None))
    reached={'battery','earth'}
    for _ in nodes:
        for r in rows:
            if {r['source'],r['target']}&reached:reached.update((r['source'],r['target']))
    assert reached==set(nodes) and len(rows)==len(wire)
    save('branches',rows)
    b.mesh('LoomAudit','PowerDistribution',box(nodes['pdu'],[72,56,82]),carbon)
    b.mesh('LoomAudit','ProtectionWays',merge([box([315+i*10,-370,576],[6,26,10]) for i in range(5)]),red)
    b.mesh('LoomAudit','AdapterSockets',merge([box([x-342,502,277],[18,110,25]) for x in (-1116,-1140)]),rubber)
    b.link('LoomAudit','/Turbo/Plugs')
    b.info('LoomAudit','Distribution block, protection positions and conversion adapter sockets','Insulated conductor and enclosure trial',
       'Factory connectors, body relays, high-current rail and ground network','Classifies every original circuit row and marks repeated endpoints. Does not delete undocumented branches.',
       'Variant-specific continuity, unused branches, cavity mapping, protection and brackets')
    b.hide('/Turbo/Loom/StarterSupply')
    for n in ('Actuation','EngineLoom'):b.link('CustomLoom',E+'Wiring0/'+n)
    b.info('CustomLoom','18 routed signal and power branches with separate battery poles','Sleeved copper bundle study',
       'Front distribution, ECU, throttle banks, instruments, pump, starter, alternator, HVAC and audio','Checks graph reachability and segment lengths. Retains reference wiring for comparison.',
       'Exact pins, fuses, current ratings, grounds, EMC, retention, clips, chafe and service access')

if __name__=='__main__':
    from build import Builder,source
    simulate()
    for alt in [False,True]:
        b=Builder(source(),alt)
        install(b)
        print(alt,len(b.records),len(b.new))
        assert len(b.records)==10
