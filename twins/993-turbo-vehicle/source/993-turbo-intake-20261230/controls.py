"""Documentary accessories in the M64 display frame. See controls.md for limitations."""
from collections import defaultdict
from math import cos, sin, pi

import numpy as np
import trimesh as tm

from engine import cylinders
from wiring import cable
from systems import box, cyl, tube


def guard(x1, x2, y, radius):
    """Open-bottom heat shield over an existing longitudinal body."""
    section=[(r,z) for r,z in [(radius,x1),(radius+2,x1),(radius+2,x2),(radius,x2),(radius,x1)]]
    shell=tm.creation.revolve(section,angle=pi,sections=28)
    # Local Z is the shaft. The open edges at y=0 face the floor.
    return shell.apply_transform([[0,0,1,0],[1,0,0,y],[0,1,0,-116],[0,0,0,1]])


def shapes():
    parts=defaultdict(list)
    def add(kind,name,rgb,*items):
        parts[kind,name,rgb].extend(items)

    metal='c8d0d7'
    connector='343f4c'
    def loom(label,host,points,d=6,pins='',note=''):
        add('Wiring','EngineLoom','477b7c',*cable('EngineLoom',label,host,points,d,pins,'Engine',note))

    # Single-coil, single-distributor M64.60 arrangement.
    add('IgnitionGear','Distributor',metal,
        cyl((-171,84,88),(-214,190,149),44),
        cyl((-214,190,131),(-214,190,163),76,36))
    add('IgnitionGear','DistributorRotor','d7a260',
        cyl((-214,190,163),(-214,190,173),30),box((-199,190,171),(34,11,5)))
    add('IgnitionGear','DistributorDustCover','71848b',
        tm.creation.annulus(15,33,height=2).apply_translation((-214,190,164)),
        tm.creation.annulus(31,33,height=3).apply_translation((-214,190,166.5)))
    add('IgnitionGear','DistributorCap','9f4c39',
        tm.creation.annulus(36,39.5,height=26).apply_translation((-214,190,176)),
        cyl((-214,190,189),(-214,190,192),79,36),
        cyl((-214,190,192),(-214,190,222),15))
    add('IgnitionGear','SingleCoil',connector,
        cyl((-231,245,127),(-231,245,195),47),
        cyl((-231,245,195),(-231,245,216),18))
    add('IgnitionGear','CoilProtectionCap','647781',
        tm.creation.annulus(9,23.5,height=4).apply_translation((-231,245,197)),
        tm.creation.annulus(9,12,height=10).apply_translation((-231,245,204)),
        box((-231,261,200),(31,10,9)))
    add('IgnitionGear','CoilLead','be6548',
        *cable('CoilLead','Coil to cap','SingleCoil DistributorCap',[(-231,245,216),(-241,215,247),(-221,190,244),(-214,190,222)],8,scope='Ignition'))
    loom('Coil primary','SingleCoil',[(-209,245,187),(-191,265,169),(-166,287,133)],6,'49')
    leads={}
    for c in cylinders:
        s,x=c['side'],c['x']
        y=s*268
        add('Injection','InjectorBodies','cd8f46',
            cyl((x,s*247,101),(x,y,152),18),
            cyl((x,s*252,114),(x,s*263,141),24))
        add('Injection','InjectorPlugs',connector,box((x,s*271,127),(18,20,16)))
        loom('Injector '+str(c['id']),'InjectorPlugs InjectorBodies',[(x,s*278,127),(x,s*287,133)],6,str((3,4,5,32,33,31)[c['id']-1]))
        add('Sensors','BridgeStuds',metal,cyl((x,161*s,51),(x,161*s,82),17),
            cyl((x,161*s,82),(x,161*s,90),11,6))
        a=c['fire']*pi/360
        lead=(-214+28*cos(a),190+28*sin(a),212)
        add('IgnitionGear','CableBoots',connector,
            cyl((*lead[:2],191),lead,14),
            cyl((x+43,s*302,16),(x+46,s*367,24),19))
        # Each lead terminates at the existing Valves/Ignition plug, in firing sequence.
        lane=c['id']-1 if s>0 else c['id']-4
        if s>0:
            guide=[((-171,219,235),(-167,281,218)),((-220,234,241),(-189,289,228)),
                   ((-223,169,271),(-264,261,238))]
            route=[lead,*guide[lane],(-189-9*lane,331+lane*10,166+lane*3)]
        else:
            # Cross ahead of the generator and pass round the compressor housing.
            route=[lead,((-247,150,242),(-200,156,256),(-183,207,274))[lane],
                   (-109,144,254+9*lane),(-109,-169,254+9*lane),
                   (-136,-306,207+11*lane),(-198,-346-lane*9,169+3*lane)]
        route.extend([(x+16,s*(362+lane*8),134),(x+46,s*382,75),
                      (x+46,s*351,57),(x+46,s*351,29),(x+46,s*367,24)])
        add('IgnitionGear','IgnitionLeads','e37f58',*cable('IgnitionLeads','Plug '+str(c['id']),'DistributorCap CableBoots Ignition',route,7,scope='Ignition'))
        leads[c['id']]=np.asarray(route)

    # PET 901-01. Intersect the displayed cable segments with each clip plane.
    def holder(ids,leg,axis,position):
        name='TripleLeadHolders' if len(ids)==3 else 'TwinLeadHolder'
        centres=[]
        for ident in ids:
            a,b=leads[ident][leg:leg+2]
            d=b-a
            t=(position-a[axis])/d[axis]
            assert 0<t<1
            p=a+t*d
            half=3*d/np.linalg.norm(d)
            add('IgnitionGear',name,connector,
                tm.creation.annulus(3.5,4.1,segment=[p-half,p+half],sections=14))
            centres.append(p)
        offset=[-3,0,3] if axis==1 else [0,-3*np.sign(centres[0][1]),3]
        add('IgnitionGear',name,connector,*tube([p-offset for p in centres],3))
        return centres[0]-offset

    for y in (-120,120):
        holder((4,5,6),2,1,y)
    for s,bank,ids,x in [(1,'L',(1,2,3),-88),(-1,'R',(4,5,6),-153)]:
        p=holder(ids,3 if s>0 else 5,0,x)
        add('IgnitionGear','LeadSupport'+bank,'93a8b1',
            box((x,s*346,93),(15,15,4)),
            *tube([(x,s*346,95),(x,s*346,p[2]-17),p-[0,0,2],
                   p-[0,0,1]],4))
    holder((2,3),3,0,-24)

    # PET 104-01 item 40. The two tank-side runs are illustrative hosts.
    a=np.array([407,-200,27])
    b=np.array([407,-92,44])+108/228*np.array([60,-228,46])
    u=np.array([60,-228,46])/np.linalg.norm([60,-228,46])
    add('Oil','OilHoseHolder','83979f',
        tm.creation.annulus(10,13,segment=[a-[0,6,0],a+[0,6,0]]),
        tm.creation.annulus(10,13,segment=[b-6*u,b+6*u]),
        cyl(a+.24*(b-a),a+.76*(b-a),8))
    add('Injection','FuelCrossover','bd9b66',*tube(
        [(-119,268,152),(-199,256,151),(-161,145,99),
         (-161,-23,98),(-161,-175,100),(-178,-268,152)],10))
    add('Injection','Regulator',metal,cyl((182,268,129),(182,268,173),36),
        cyl((182,268,173),(182,268,183),22))
    loom('Bank crossover','BodyConnector',[(207,287,133),(221,124,131),(188,86,135),(178,-31,119),(220,-161,112),(190,-287,133)],14)
    # Explicit connector boundary at the body side. No ECU pin assignment.
    loom('Body connector','BodyConnector',[(221,124,131),(220,181,173),(264,190,171),(316,149,167)],17)
    add('Wiring','BodyConnector',connector,box((320,149,167),(32,56,37)))
    loom('Charge temperature','ChargeSensor',[(100,0,389),(114,32,401),(186,64,401),(209,76,307),(210,111,224),(221,124,131)],6,'16 34')
    loom('Air mass meter','Meter PET1126',[(253,-117,321),(279,-101,312),(303,-72,293),(298,21,222),(239,85,177),(221,124,131)],6,'17 45')
    loom('Throttle position','ThrottleSwitch',[(151,50,240),(151,59,247),(185,60,258),(213,78,249),(223,115,213),(235,127,166),(221,124,131)],6,'44 34 53')
    add('Sensors','HeadNTC','d6b175',cyl((196,245,-18),(217,245,-18),16,6),
        cyl((217,245,-18),(230,245,-18),12))
    loom('Cylinder head temperature','HeadNTC',[(230,245,-18),(224,282,20),(236,338,67),(206,301,111),(207,287,133)],6,'74 34')
    for s in (1,-1):
        mid=29.5*s
        add('Injection','RailPair','dbc396',
            cyl((mid-148,s*268,152),(mid+153,s*268,152),20,16))
        add('Sensors','KnockBridges','95afc6',box((mid,s*161,78),(256,19,9)))
        add('Sensors','KnockPickups',connector,
            cyl((mid,s*161,83),(mid,s*161,103),32),
            box((mid+21,s*161,95),(24,13,12)))
        add('Sensors','PickupBolts',metal,cyl((mid,s*161,103),(mid,s*161,110),13,6))
        loom('Knock '+('1' if s>0 else '2'),'KnockPickups',[(mid+31,s*161,95),(mid+50,s*217,105),(mid+53,s*287,133)],6,'70 71' if s>0 else '40 71')
        loom('Bank '+('1–3' if s>0 else '4–6'),'InjectorPlugs',[(-209,s*311,135),(-166,s*287,133),(142,s*287,133),(174,s*(296 if s>0 else 287),133),(207 if s>0 else 190,s*287,133)],11)
        # Retain the parent catalytic envelope. Add a short outlet reference for the rear probe.
        add('Sensors','ProbeOutlets','99897e',cyl((-327,442*s,-116),(-375,442*s,-116),55))
        for j,x in enumerate((-232,-350)):
            y=s*442
            add('Sensors','LambdaProbes',metal,cyl((x,y,-97),(x,y,-72),20,6),
                cyl((x,y,-72),(x,y,-37),13))
            loom('Lambda '+('left ' if s>0 else 'right ')+('post-cat' if j else 'pre-cat'),'LambdaProbes',
                 [(x,y,-37),(x,s*(424-12*j),22),(-293,s*(374-15*j),76),(-228,s*(349-31*j),104+23*j),(-209,s*311,135)],6,
                 (('77 1 46' if s>0 else '76 1 46') if j else ('19 30 46' if s>0 else '18 30 46')),
                 'MY97 Turbo reference. Sensor 1 on cylinders 1-3 and sensor 2 on 4-6. P0130, P0150, P1102 and P1105.')
        add('Shields','TurbineGuards','adb6c1',guard(-169,-103,s*442,89))
        add('Shields','CatalystGuards','b5bec6',guard(-326,-257,s*442,58))

    # PET 107-20, item 14. Recirculation valves follow the inlet wyes in intake_details.
    add('Sensors','BoostSender',metal,cyl((112,166,185),(112,192,185),23,6),
        cyl((112,192,185),(112,221,185),39),cyl((112,221,185),(112,234,185),10))
    loom('Boost sender','BoostSender',[(112,234,185),(128,279,203),(117,303,170),(113,287,133)])
    # Display only. Shorten the +X end to clear the illustrative throttle and outlet.
    # The related intake_details.py fasteners follow these pad axes.
    add('CoolerMount','BridgeArch','7d91a3',
        box((-8,0,288),(98,72,12)))
    for sign in (-1,1):
        x=-8+sign*71
        add('CoolerMount','BridgeArch','7d91a3',
            box((x,0,274),(31,80,9)),
            tm.util.concatenate([box((-8+46*sign,0,288),(6,72,12)),
                                 box((x,0,274),(6,72,9))]).convex_hull)
        for y in (-24,24):
            add('CoolerMount','RubberMounts',connector,cyl((x,y,278),(x,y,306),24))
            add('CoolerMount','Sleeves',metal,cyl((x,y,305),(x,y,309),26),
                cyl((x,y,263),(x,y,270),13,6))

    assert len(parts['IgnitionGear','CableBoots',connector])==12
    assert len(parts['Injection','InjectorPlugs',connector])==6
    assert len(parts['Sensors','LambdaProbes',metal])==8
    assert len(parts['CoolerMount','RubberMounts',connector])==4
    for (kind,name,rgb),meshes in parts.items():
        assert all(np.isfinite(m.vertices).all() and m.area>0 for m in meshes)
        yield kind,name,rgb,meshes
