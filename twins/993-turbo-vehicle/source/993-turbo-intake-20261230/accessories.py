"""Engine-local accessory envelopes for the private motion study. See accessories.md."""
from math import asin, cos, pi, sin, sqrt
import numpy as np
import trimesh as tm
from scipy.optimize import brentq
from systems import box, cyl, washer, loft
from fittings import ring, stud

FAN_Z = 229.
FAN_RATIO = 1.80
ALTERNATOR_RATIO = 2.68
STEEL, DARK, GOLD = 'b2c8ce', '394956', 'cb9755'


def radial(mesh, theta, z=0):
    return mesh.apply_transform(tm.transformations.rotation_matrix(theta, [1,0,0])).apply_translation([0,0,z])


def blade():
    # Interpolate five sections of a curved, twisted display blade.
    sections = []
    for i in range(5):
        t = i/4
        r = 47 + 75.5*t
        pts = []
        for u in np.linspace(0, 2*pi, 24, endpoint=False):
            v = cos(u)
            a = .24*t*t + (.24-.08*t)*v + .048*(1-v*v)
            x = -245 + (17-5*t)*v + 2.2*sin(u)
            pts.append([x,r*cos(a),r*sin(a)])
        sections.append(pts)
    faces = []
    for level in range(4):
        for i in range(24):
            j, k = level*24+i, level*24+(i+1)%24
            faces.extend([[j,k,j+24],[k,k+24,j+24]])
    for j in range(1,23):
        faces.extend([[0,j+1,j],[96,96+j,97+j]])
    mesh = tm.Trimesh(np.vstack(sections),faces)
    mesh.fix_normals()
    assert mesh.is_volume
    return mesh


def belt_length(R,r,C=FAN_Z):
    return 2*sqrt(C**2-(R-r)**2)+pi*(R+r)+2*(R-r)*asin((R-r)/C)


def belt_pair(x,length,ratio,C=FAN_Z,width=9.5):
    """Solve one ideal open-belt path from a nominal length and illustrative centres."""
    r = brentq(lambda a: belt_length(a*ratio,a,C)-length, 10.,70.)
    R = r*ratio
    beta = asin((R-r)/C)
    paths, pulleys = [], []
    for rad,z,a,b in [(R,0,pi-beta,2*pi+beta),(r,C,beta,pi-beta)]:
        paths.extend(((cos(t),sin(t)),rad,z) for t in np.linspace(a,b,40))
        pulleys.append(washer(x,0,z,9,rad-3,11))
        for dx in (-6,6):
            pulleys.append(washer(x+dx,0,z,10,rad+3,2))
    verts,faces=[],[]
    for j,((c,s),rad,z) in enumerate(paths):
        for dx,dr in [(-width/2,3),(width/2,3),(3,-3),(-3,-3)]:
            verts.append((x+dx,(rad+dr)*c,z+(rad+dr)*s))
        for i in range(4):
            a,b = 4*j+i,4*j+(i+1)%4
            k,l = (a+4)%(4*len(paths)),(b+4)%(4*len(paths))
            faces.extend([[a,b,k],[b,l,k]])
    loop=tm.Trimesh(verts,faces)
    loop.fix_normals()
    assert loop.is_volume and abs(belt_length(R,r,C)-length)<1.e-8
    return loop,pulleys


def shapes():
    z=FAN_Z
    wheel=blade()
    yield 'Fan','CoolingBlades','b8c5c5',[radial(wheel.copy(),i*2*pi/11,z) for i in range(11)]
    yield 'Fan','CoolingCentre','879ea9',[washer(-245,0,z,10,48,45),washer(-267,0,z,11,45,3)]
    yield 'Duct','Shroud','5a727f',[washer(-238,0,z,127,132,84),washer(-278,0,z,126,136,7),
        washer(-201,0,z,126,133,11),box((-235,0,102),(85,85,10))]
    yield 'Duct','FanStrap',STEEL,[washer(-225,0,z,132,134,21),box((-225,0,z+137),(20,28,9))]
    yield 'Duct','StatorWebs',DARK,[radial(box((-207,90,0),(15,77,5)),i*pi/4,z) for i in range(8)]
    yield 'Generator','AlternatorBody',DARK,[cyl((-222,0,z),(-117,0,z),108,48),
        cyl((-333,0,z),(-253,0,z),18,24)]
    yield 'Generator','AlternatorCooling',STEEL,[washer(x,0,z,53,58,6) for x in (-212,-166,-126)]+[
        radial(box((-168,54,0),(78,6,4)),i*pi/10,z) for i in range(20)]
    fan,top=belt_pair(-302,760,FAN_RATIO)
    gen,front=belt_pair(-320,753,ALTERNATOR_RATIO)
    yield 'Belts','AccessoryLoops','1f2a33',[fan,gen]
    yield 'Belts','PulleyHalves','93a6b2',top+front+[cyl((-335,0,0),(-225,0,0),22,32)]
    yield 'Belts','ShaftNuts',GOLD,[cyl((-339,0,h),(-328,0,h),24,6) for h in (0,z)]
    yield 'Flywheel','PrimaryMass',DARK,[washer(203,0,0,22,54,14),washer(221,0,0,27,141,22),washer(225,0,0,138,148,12)]
    yield 'Starter','StarterMotor','7d8f98',[cyl((235,126,-110),(368,126,-110),80,32),
        cyl((274,149,-168),(364,149,-168),44),cyl((212,126,-110),(235,126,-110),29)]
    yield 'Flywheel','SecondaryMass',STEEL,[washer(245,0,0,41,134,20),washer(234,0,0,39,111,5)]
    yield 'Flywheel','StarterBand','899da7',[washer(225,0,0,147,151,10)]
    yield 'Clutch','DrivenDisc','826549',[washer(259,0,0,79,120,8)]
    yield 'Clutch','ClutchHub',STEEL,[washer(259,0,0,16,82,4),washer(260,0,0,13,24,38)]
    yield 'Clutch','PressureRing',DARK,[washer(268,0,0,77,120,10),washer(270,0,0,125,133,29),
        washer(284,0,0,92,133,6)]
    yield 'Clutch','Diaphragm','a2b4bb',[radial(cyl((284,99,0),(301,37,0),10,10),i*pi/9) for i in range(18)]
    # PET 108-00 and 403-04. R cam drive origin follows the display axes.
    x,y=193,-327
    belt,wheels=belt_pair(x,136*2+2*pi*27,1,136)
    for m in [belt,*wheels]:
        m.apply_translation([0,y,-5])
    yield 'Assist','AssistDrive',STEEL,wheels+[cyl((153,y,-5),(193,y,-5),18),
        cyl((193,y,131),(219,y,131),18)]
    yield 'Assist','AssistBelt',DARK,[belt]
    yield 'Assist','HydraulicPump','73969e',[box((207,y,63),(8,74,207)),
        box((232,y,131),(42,76,74)),cyl((250,y,131),(292,y,131),64,24),
        # Proxy banjo eyes between the two seal faces in accessories_details.
        tm.creation.annulus(6.1,12,height=9,sections=32).apply_translation([231,y,174]),
        tm.creation.annulus(8.1,15,height=13,sections=32).apply_translation([267,y,171]),
        washer(299,y,131,7.1,13,11)]
    # PET 403-04/7 and 99331402030 photo. The tab axis is illustrative.
    # Turbo handbook p. 84 places this reservoir on the wheelhouse. Display offset only.
    y=-537
    fins=[box((0,0,0),(49,3,11)).apply_transform(
        tm.transformations.rotation_matrix(i*pi/4,[0,0,1])).apply_translation((253,y,302)) for i in range(4)]
    yield 'Assist','AssistReservoir',DARK,[
        loft((228,y,282),(233,y,208),(100,78,4),(82,69,13)),box((228,y,287),(104,84,8)),
        cyl((253,y,291),(253,y,306),38),*fins,cyl((253,y,305),(253,y,317),11),
        box((208,y,197),(57,106,9)),box((276,y,269),(12,5,17)),
        ring((286,y,269),(0,1,0),6.6,19,5),stud((286,y+4,269),(0,-1,0),6,14),
        box((208,y-57,206),(75,8,32)),
        cyl((253,y,211),(295,y,211),19),cyl((233,y+31,221),(233,y+52,221),13),
        cyl((201,y+30,221),(201,y+52,221),12)]
    # PET 813-20. The pulley ratio, angle and three structural members are illustrative.
    a=np.arctan2(260,214)
    belt,wheels=belt_pair(-343,1085,1.15,np.hypot(260,214),12.5)
    yield 'AC','ACDrive',DARK,[radial(belt,a)]+[radial(m,a) for m in wheels]
    yield 'AC','ACBody',STEEL,[cyl((-337,-260,214),(-168,-260,214),119,40),
        box((-237,-260,271),(74,60,22)),box((-238,-260,152),(137,113,10)),
        *[cyl((-238,h,282),(-238,h,302),22,6) for h in (-240,-280)]]
    # Shared pump and A/C mounting foot, one bracket on plates 202-16 and 813-20.
    yield 'AC','ACSupport','859fa7',[
        box((-309,0,-85),(40,88,8)),
        loft((-270,-36,-84),(-274,-172,120),(26,10,23),(28,12,15)),
        loft((-274,-172,120),(-274,-240,139),(28,14,15),(27,12,10)),
        box((-275,-248,131),(32,90,32)),
        *[loft((x,-42,-77),(x,-168,117),(4,12,29),(4,14,26)) for x in (-282,-262)]]
    yield 'Tin','SidePanels','435866',[box((-4,s*381,10),(414,3,65)) for s in [-1,1]]+[box((-4,s*372,42),(414,21,3)) for s in [-1,1]]
    yield 'Tin','EndPanels','3c4c56',[box((-399,0,-23),(3,677,45)),
        *[box((215,s*249,17),(3,87,86)) for s in [-1,1]],box((215,353,53),(5,54,74))]
    yield 'Tin','Undertray','657983',[box((0,0,-249),(512,742,3)),
        *[box((0,s*371,-220),(512,3,59)) for s in [-1,1]],
        *[box((x,0,-252),(19,693,4)) for x in [-190,-81,81,190]]]
    yield 'Sensors','OilTransmitter',GOLD,[cyl((68,50,103),(68,50,147),38),
        cyl((68,50,96),(68,50,104),24,6),cyl((68,50,147),(68,50,157),14)]
    yield 'Clutch','ReleaseBearing','6d8791',[washer(311,0,0,25,41,17),washer(319,0,0,22,36,7)]
