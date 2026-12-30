"""Cable centre lines in the engine study. Branches describe bundles, never copper continuity."""
from collections import defaultdict
from pathlib import Path
import csv
import numpy as np
from systems import box,cyl,tube

paths=[]
def cable(mesh,label,context,p,d,pins='',scope='Engine',note=''):
    points=np.asarray(p,float)
    lengths=np.linalg.norm(np.diff(points,axis=0),axis=1)
    assert min(lengths)>0 and np.isfinite(points).all()
    parts=tube(points,d,10)
    paths.append((dict(mesh=mesh,name=label,context=context,system=scope,reference_pins=pins,
                       model_mm=round(float(lengths.sum()),3),display_od_mm=d,
                       verified_route=None,cut_length_mm=None,note=note),points,parts))
    return parts

def branches():
    # Junctions below are bundle stations, not splices. The body, battery and gearbox
    # are outside this engine frame. Stop the illustration at those interfaces.
    junction=(221,124,131)
    loom=defaultdict(list)
    def run(group,name,targets,p,d=6,pins='',note=''):
        loom[group].extend(cable(group,name,targets,p,d,pins,group,note))
    run('Actuation','Idle regulator','IdleAdjuster EngineLoom',
        [(-5,70,253),(-48,76,266),(-91,146,252),(-72,218,230),(-75,287,192),(-82,287,133)],6,'2 29')
    run('Actuation','Boost control valve','BoostCycleValve EngineLoom',
        [(130,-85,253),(139,-136,245),(182,-108,221),(199,-106,171),(220,-161,112)],5,'57','MY97 Turbo P0236 traces this control through X60/4 to valve pin 2. Installed loom unknown.')
    run('Actuation','Tank ventilation','BleederValve EngineLoom',
        [(247,191,260),(267,185,249),(283,193,186),(264,190,171)],5,'61')
    run('Actuation','Vacuum changeover','VacuumSolenoid EngineLoom',
        [(-35,-68,253),(-39,-89,251),(-41,-183,238),(-56,-292,189),(-56,-287,133)],5,'','Solenoid function and relay path unresolved.')
    run('Actuation','Secondary air changeover','SecondarySolenoid BodyConnector',
        [(331,242,125),(295,239,140),(288,183,135),(312,140,150)],5)
    run('Feeds','Secondary air pump','SecondaryPump BodyConnector',
        [(325,254,99),(307,254,118),(301,190,139),(309,169,155)],8,'37','DME 37 controls the relay. The pump feed is separate.')
    run('Actuation','Compressor clutch','ACBody EngineLoom',
        [(-328,-260,263),(-315,-293,306),(-321,-358,268),(-247,-351,146),(-209,-311,135)],6,'62','Relay command only. Clutch supply through vehicle loom.')
    run('Feeds','Heater blower','AuxBlower EngineLoom',
        [(-311,345,315),(-338,348,282),(-349,357,200),(-273,356,152),(-209,311,135)],8)
    run('Actuation','Heater flap solenoid','ChangeoverValve EngineLoom',
        [(-198,-383,295),(-215,-381,267),(-212,-356,159),(-209,-311,135)],5)
    run('Pickups','Phase signal','Distributor EngineLoom',
        [(-189,216,148),(-174,231,146),(-166,287,133)],6,'21 53','Illustrative Hall connector at the distributor.')
    run('Pickups','Crank speed','SpeedPickup EngineLoom',
        [(224,163,64),(201,165,81),(207,154,103),junction],6,'78 20','Bellhousing bracket and radial air gap unmeasured.')
    run('Pickups','Oil pressure','OilTransmitter EngineLoom',
        [(68,50,157),(66,66,172),(130,83,154),(169,132,131),junction],5)
    run('Pickups','Oil temperature','OilTempPoint EngineLoom',
        [(-157,-110,40),(-188,-164,112),(-179,-166,127),(-193,-197,135),(-179,-252,127),(-166,-287,133)],5,'','Right case location indicative, connector unverified.')
    run('Pickups','Oil level','Tank EngineLoom',
        [(407,-439,49),(403,-465,85),(342,-449,120),(310,-391,177),(259,-361,203),(160,-328,210),(143,-287,133)],6,'','Tank displaced. Body route schematic.')
    run('Pickups','Fan belt monitor','BeltMonitor EngineLoom',
        [(-291,110,87),(-273,141,129),(-274,179,129),(-250,206,104),(-209,257,114),(-209,311,135)],5)
    run('Feeds','Battery boundary to starter','StarterMotor PowerBoundary',
        [(499,206,-132),(436,201,-145),(408,156,-193),(364,153,-168)],13,'','Only rear end of harness 22. Battery in front luggage compartment.')
    run('Feeds','Starter control','StarterMotor BodyConnector',
        [(364,140,-168),(391,143,-165),(396,122,-88),(357,133,26),(327,147,149)],5)
    run('Feeds','Generator B+ to starter junction','AlternatorBody StarterMotor',
        [(-118,-5,242),(-106,-36,183),(-90,-59,157),(-80,-15,139),(-51,54,155),(-36,119,135),(-40,178,119),
         (150,180,117),(195,176,96),(251,173,51),(299,171,-45),(386,195,-86),(386,180,-165),(364,153,-168)],10)
    run('Pickups','Charging warning','AlternatorBody EngineLoom',
        [(-117,-15,243),(-108,-48,226),(-96,-93,242),(-106,-187,245),(-110,-294,200),(-103,-287,133)],5)
    run('Returns','Engine harness earth','EngineLoom EarthEyes',
        [junction,(204,114,118),(192,93,102),(179,75,86)],7,'6 28 55','Ground families shown together. Their individual lugs are unknown.')
    run('Returns','Alternator ground','AlternatorBody EarthEyes',
        [(-117,-36,214),(-99,-69,200),(-76,-89,147),(-61,-71,95)],8,'','Crankcase stud position estimated.')
    run('Returns','Starter ground','StarterMotor EarthEyes',
        [(241,126,-148),(247,148,-170),(263,174,-173),(281,194,-164)],9,'','Lower attachment and far end unmeasured.')
    run('Returns','Gearbox to body strap','EarthEyes PowerBoundary',
        [(364,-120,-52),(396,-138,-70),(446,-138,-76),(500,-136,-53)],13,'','Both vehicle-side mounting points unsurveyed.')
    run('Feeds','Rear relay panel boundary','PowerBoundary BodyConnector',
        [(309,175,166),(286,200,148),(293,233,172),(268,258,187),(214,326,180),(190,427,198),(188,485,202)],12,'26 27 54 56 63','Folded route to vehicle electrics. No measured panel position.')
    for group,color in [('Actuation','8f71be'),('Feeds','cf5c40'),('Pickups','33a3aa'),('Returns','ba8951')]:
        yield 'Wiring',group,color,loom[group]
    yield 'Wiring','SpeedPickup','a9b3be',[cyl((224,143,57),(224,164,64),14)]
    yield 'Wiring','OilTempPoint','dca951',[cyl((-157,-93,40),(-157,-110,40),12)]
    yield 'Wiring','BeltMonitor','b9b9b3',[box((-291,110,87),(21,26,29))]
    yield 'Wiring','EarthEyes','d6b370',[cyl((-61,-71,92),(-61,-71,97),17),cyl((281,194,-168),(281,194,-162),19),cyl((179,75,84),(179,75,87),16),cyl((364,-120,-54),(364,-120,-50),20)]
    yield 'Wiring','PowerBoundary','586779',[box((499,206,-132),(12,26,24)),box((500,-136,-53),(12,26,24)),box((188,485,202),(28,22,20))]

def export(base):
    names={name for _,name,_,_ in base}
    offsets=defaultdict(int)
    runs=[]
    stations=[]
    for row,p,meshes in paths:
        mesh=row['mesh']
        assert set(row['context'].split())<=names,(row['name'],set(row['context'].split())-names)
        assert mesh in names
        count=sum(len(m.faces)*3 for m in meshes)
        bounds=np.array([m.bounds for m in meshes])
        runs.append(dict(row,first=offsets[mesh],indices=count,bounds=[bounds[:,0].min(0).tolist(),bounds[:,1].max(0).tolist()]))
        offsets[mesh]+=count
        for i,(x,y,z) in enumerate(p):
            stations.append(dict(name=row['name'],station=i,x_mm=x,y_mm=y,z_mm=z))
    assert len({r['name'] for r in runs})==len(runs)
    for name,rows in [('bundles',[r for r,_,_ in paths]),('bundle_stations',stations)]:
        with Path(name+'.csv').open('w',newline='') as f:
            writer=csv.DictWriter(f,fieldnames=rows[0])
            writer.writeheader()
            writer.writerows(rows)
    return runs
