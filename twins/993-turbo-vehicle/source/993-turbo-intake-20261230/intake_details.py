"""PET details for the intake, intercooler and secondary air display. See intake_details.md."""
import numpy as np
import trimesh as tm

from fittings import bolt, nut, ring, stud
from systems import box, cyl, tube
from intake_routes import at, routed

X,Y,Z=np.eye(3)
RUBBER='354651'
BRASS='ca9e63'
join=tm.util.concatenate


def band(p,axis,d,w):
    """A band with the screw barrel on its tangent. Size refers to the inside."""
    axis=np.asarray(axis,dtype=float)
    axis=axis/np.linalg.norm(axis)
    radial=np.cross(axis,Y if abs(axis[2])>.85 else Z)
    radial/=np.linalg.norm(radial)
    tangent=np.cross(axis,radial)
    centre=np.asarray(p)+radial*(d/2+2)
    return join([ring(p,axis,d,d+1.4,w),stud(centre-5*tangent,tangent,4.6,10),
                 stud(centre+5*tangent,tangent,5.7,2)])


def on_run(a,b,f,d,w=9):
    v=np.subtract(b,a)
    return band(a+f*v,v,d,w)


def tee(p,d):
    # Exterior only. Do not use the intersecting skins to infer any flow passage.
    p=np.array(p)
    return join([stud(p-1.7*d*X,X,d,3.4*d),stud(p,-Z,d,1.65*d),
                 stud(p-1.5*d*X,X,d*1.15,d*.2),stud(p+1.3*d*X,X,d*1.15,d*.2),
                 stud(p-1.5*d*Z,Z,d*1.15,d*.2)])


def clamp(name,d,w=9):
    p,v,od=at(name,d)
    return band(p,v,od,w)


def hosts():
    from hoses import shapes
    _,_,color,parts=next(row for row in shapes() if row[1]=='BleederValve')
    yield 'Routing','BleederValve',color,[m.apply_translation([236+4,212+167,260-245]) for m in parts]
    for name in ('BleedHoses','InletBreathers','ControlHoses','WastegateHoseL','WastegateHoseR'):
        yield 'Routing',name,'42878e' if name=='InletBreathers' else '38a8a4',routed(name)
    yield 'Routing','WastegateTee','b5c6cf',[
        cyl((79,-16,235),(79,16,235),11),cyl((65,0,235),(79,0,235),9)]
    yield 'Routing','WastegateClamps','b5c6cf',[
        clamp('107-15/'+key,d) for key,d in [
            ('31 boost',10),('31 boost',-10),('33',10),('33',-10),('37',10),('37',-10)]]
    valves=routed('Recirculation')
    for bank in 'LR':
        (x,y,z),_,_=at('107-20/11 '+bank,55)
        valves.extend([cyl((x,y,z),(x,y,z+36),44),cyl((x,y,z+34),(x,y,z+37),48),
                       cyl((x,y,z+36),(x,y,z+45),6)])
    yield 'Routing','Recirculation',RUBBER,valves
    yield 'Routing','BypassPilots','d6ad68',routed('BypassPilots')
    yield 'Routing','VacuumLines','d6ad68',routed('VacuumLines')+[
        *tube([(117,-5,211),(86,-37,216),(66,-59,214),(34,-59,214),(24,-59,253)],4),
        *tube([(-53,-32,217),(-53,-35,217)],4),
        *[stud(c-7*Y,Y,7,14) for c in map(np.array,[(24,-59,253),(-85,-21,216),(-53,-32,217),(124,-96,284)])]]
    # PET marks one seat on the inlet support. Repeat the slotted detail as a hypothesis only.
    rails=[box((x,0,169),(4,258,3)) for x in (283,313)]
    rails += [box((298,y,169),(26,48,3)) for y in (-90,-30,30,90)]
    rails += [box((274,y,169),(22,13,3)) for y in (-98,98)]
    yield 'Routing','PilotCarrier','87969c',rails


def twin_grommet(y):
    # Two D-shaped lobes share a flat face. The photo shows a peripheral groove.
    layers=[]
    for z,d,h in [(-3,15,2.5),(0,12,3.5),(3,15,2.5)]:
        for s in (-1,1):
            m=ring((0,0,z),Z,4,d,h)
            v=m.vertices.copy()
            inside=(s*v[:,0]<0)&(np.hypot(*v[:,:2].T)>2.5)
            v[inside,0]=s*(-6)
            m.vertices=v+[298+6*s,y,169]
            layers.append(m)
    return join(layers)


def apply(place):
    # 107-15. Throttle, idle air, bleed and vacuum controls.
    place('1061','ThrottleSwitch','Switch screws',
        [bolt((x,52,240),-Y,4,10,'round') for x in (143,159)],
        'M4 × 10 pair at the switch housing. Hole spacing and head form are illustrative.')
    place('1064','IdleBypass','Idle hose clamps',
        [on_run((87,70,253),(111,48,258),.85,30,7),on_run((53,70,244),(53,99,219),.65,30,7)],
        'One at each side of the displayed bypass. PET gives a 29.2–35 mm range. Width and actual hose ends are unknown.')
    place('1065','IdleClamp','Idle adjuster strap',
        [band((30.5,70,253),X,47,20)],
        'PET 46 × 20. The band surrounds the previous 47 mm collar to retain its support pad. This represents one strap.')
    place('1070','IdleClamp','Adjuster clamp bolt',[bolt((31,84,227),-Y,8,20)],
        'M8 × 20 across the lower support pad. The clamping ears are unresolved.')
    place('1071','IdleClamp','Support screws',
        [bolt((31,y,221),Z,6,14,'pan') for y in (62,78)]+[bolt((189,-32,218),Y,6,14,'pan')],
        'M6 × 14. The drawing repeats 13 near the idle control and separator. The two plus one allocation is assumed.')
    place('1072','VacuumSolenoid','Changeover support screws',
        [bolt((x,-59,264.5),-Z,4,10,'pan') for x in (-44,-26)],
        'Two pan heads at the changeover assembly. PET omits dimensions. Display scale only, using the nearby switch screws as a proxy.')
    place('1073','VacuumLines','Straight vacuum connectors',
        [ring(*at('107-15/'+key,d)[:2],4,8,18) for key,d in
         [('20',12),('21',14),('22',12),('23 a',12),('23 b',12),('24',12)]],
        'Six straight sleeves on the pilot lines. Positions and length are schematic.',color=RUBBER)
    place('1088','BleedHoses','Bleed hose clamps',
        [clamp('107-15/'+key,d,7) for key,d in
         [('41',-9),('42',8),('42',-8),('31 purge',10),('31 purge',-10),('32',9),('32',-9)]],
        'Seven item 25 clamps. PET range 13.1–15.3 mm. Width and clocking assumed.')
    p=np.array([44,8,257])
    place('1090','BleedHoses','Bleed tee',[tee(p,8)],
        'Tee joins items 31 and 32 with a capped side branch. Barb sizes are illustrative.',color=RUBBER)
    place('1091','BleedHoses','Bleed tee cap',
        [join([ring(p-12*Z,Z,8,13,14),stud(p-21*Z,Z,13,2)])],
        'Closed end on the side branch of tee 27. Cap scaled to its clamp.',color=RUBBER)
    place('1092 1093','BleedHoses','Bleed cap clamp',[band(p-10*Z,Z,13,9)],
        'One 13/9 clamp on the cap. Both catalogue alternatives describe one position.')
    place('1094','BleedHoses','Bleed hose joiner',
        [join([stud((301,212,260),X,8,26),stud((312,212,260),X,11,4)])],
        'Straight connector between 41 and 42. Vehicle end of 41 stops on the EVAP canister side. The 8 mm hose bore sets scale.',color=RUBBER)
    place('1101','CycleSupport','Cycle valve bracket nuts',
        [nut((x,-98,224),Y,5) for x in (101,121)],
        'M5 pair on the support return. The tab and hole spacing are illustrative.')
    pos,axis,_=at('107-15/22',-28)
    place('1110','VacuumLines','Pilot hose grommet',
        [join([ring(pos,axis,6,12,5)]+[ring(pos+z*axis,axis,6,16.5,2) for z in (-3,3)])],
        'Near the second tee at the item 22 approach per PET 43. Exact branch, clip and panel unknown.',
        color=RUBBER)
    place('1111','OilSeparator','Throttle separator seal',[ring((182,-19,215),X,10,16,1.5)],
        'Between the small separator fitting and throttle body. The fitting envelope sets both diameters.',color=BRASS)
    place('1114 1115','SeparatorBracket','Separator support bolt',
        [bolt((183,-41,227),-Z,6,12)],
        'One M6 × 12 fastener. PET says nut but its drawing and service listings show a bolt. Bracket hole unresolved.')

    # 107-20. Meter and intake branches upstream of the compressors.
    bosses=[(265,98*s,167) for s in (1,-1)]
    place('1118','FreshAir','Intake adapter seals',[ring(p,Z,16,22,1.5) for p in bosses],
        'Two A16 × 22 seals on the common inlet branches. Thickness and tap locations unknown.',color=BRASS)
    place('1119','FreshAir','Intake adapters',
        [join([stud(p-6*Z,Z,16,8),nut(p+5*Z,Z,12),stud(p+7*Z,Z,12,10)]) for p in bosses],
        'A12 connection pieces scaled to their item 2 seals. Hex, projection, bore and thread form unresolved.',color=BRASS)
    place('1124','Meter','Meter plug wire seal',
        [ring((253,-117,325),Z,5,10,7)],'Single seal as listed. No connector cavity count inferred.',color=RUBBER)
    place('1125','Meter','Meter contact bush',
        [ring((253,-117,316),Z,2,4,12)],'Single catalogue contact sample in the connector envelope. Pinout unresolved.',color=BRASS)
    place('1126','Meter','Meter plug shell',
        [join([ring((253,-117,311),Z,12,23,21),ring((253,-117,304),Z,12,26,4),
               box((253,-129,312),(8,4,13))])],
        'At the meter loom exit. Outer shell, latch and clocking are schematic. The meter listing runs through MY96.',color=RUBBER)
    clamps=[clamp('107-20/'+key,d) for key in ('11 L','11 R','31 L','32 R') for d in (10,-10)]
    place('1131','Recirculation','Bypass hose clamps',clamps,
        'Two per short sleeve and two per moulded branch on the intake valves. PET 25–40/9.')
    place('1132','PilotCarrier','Twin-hole intake grommets',[twin_grommet(y) for y in (-120,-60,0,60,120)],
        'One inlet support location suggested on PET 107-20. Five repeated seats and passage axes are a layout hypothesis.',
        color=RUBBER)
    place('1135','BoostSender','Pressure sender seal',[ring((112,169,185),Y,18,24,1.5)],
        'A18 × 24. Thickness assumed. The existing sender sits on a schematic manifold port.',color=BRASS)
    place('1145 1146','InletBreathers','Breather tee clamps',
        [clamp('107-20/'+key,d) for key,d in
         [('24 L',-10),('24 R',-10),('25',9),('26',9),('26',-9),('34',9)]],
        'Six 17 × 9 clamp symbols. Drawn on 15 mm and 20 mm display diameters. Fit unresolved.')
    place('1147','InletBreathers','Breather tees',[tee((353,s*167,180),10) for s in (-1,1)],
        'TS10 junctions between the inlet stubs, pot lines and hoses 25 and 26. Connector clocking inferred.',color=RUBBER)
    p=np.array([333,24,116])
    place('1159','InletBreathers','Breather distributor',
        [join([stud(p-17*Y,Y,10,34),stud(p-17*X,X,12,34)])],
        'PET identifies 26 and 34. Hose 25 and the provisional fourth route to the throttle separator follow the service diagrams. Branch order unverified.',color=RUBBER)

    # 107-45. Charge cooler, guide and isolated mounting bridge.
    edges=[(x,y,377) for x in (-107,173) for y in (-248,0,248)]
    place('1165 1166','Guide','Air guide screws',
        [bolt(p,-np.sign(p[0])*X,5.5,16,'flange') for p in edges],
        'Six ST5.5 × 16 guide screws. Three per long rail for display. Actual attachment pattern unresolved.')
    place('1167','Guide','Air guide speed nuts',
        [join([box((x-d*9,y,z),(1,12,11)),box((x-d*12,y,z),(1,12,11)),
               box((x-d*10.5,y,z-5),(4,12,1))]) for x,y,z in edges for d in [np.sign(x)]],
        'Six folded clips behind the guide screws. The ST5.5 designation gives no clip thickness or tab geometry.')
    place('1170','BridgeArch','Bridge and sensor screws',
        [bolt((x,0,282),Z,6,20,'flange') for x in (-34,23)]+[bolt((119,0,370),-Z,6,20,'flange')],
        'M6 × 20 group. PET points to the sensor and bracket. Two at the bridge and one by the sensor is an illustrative split.')
    place('1171','BridgeArch','Bridge captive nuts',
        [nut((x,24,309),Z,8) for x in (-79,63)],
        'Two nuts sized to the M8 companion screws. Captive form and washer order unresolved.')
    place('1172 1173','BridgeArch','Bridge through screws',
        [bolt((x,24,264),Z,8,45,'pan') for x in (-79,63)],
        'One M8 × 45 screw per end. The positive X pad was moved with its hardware to clear the displayed throttle. Actual stack unknown.')
    place('1176','RubberMounts','Mount washers',
        [ring((x,24,z),Z,8.4,17,1.6) for x in (-79,63) for z in (265,306)],
        'Four 8.4 mm bore washers. Two per displayed through screw. Outer diameter and thickness assumed.')
    place('1178','Throttle','Cooler outlet seal',
        [ring((127,0,301),(10,0,-51),70,78,4)],
        'Envelope around the existing 70 mm throttle duct. The section and actual mating diameter are unresolved.',color=RUBBER)
    place('1179','Centre','Cooler port O-rings',
        [tm.creation.torus(major_radius=16.5,minor_radius=1.5,major_sections=40,minor_sections=10)
         .apply_translation((18,s*21,306)) for s in (-1,1)],
        '30 mm bore and 3 mm section in the free state. Approximate seat pair under the centre. No groove or squeeze data.',color=RUBBER)
    place('1180 1181','Centre','Long cooler screw',[bolt((-8,0,372),-Z,8,110,'pan')],
        'One M8 × 110 through the central housing towards the support. End thread and stack unresolved.')
    place('1182 1183','Centre','Long screw washer',[ring((-8,0,371),Z,8.4,18,2)],
        '8.4 mm bore at the long screw. Thickness, outside diameter and service variant unresolved.')
    place('1184 1185','Centre','Cooler end screws',[bolt((126,y,370),-Z,8,35,'pan') for y in (-30,30)],
        'Two M8 × 35 screws near the outlet end. PET lists different head descriptions. One silhouette shown.')

    # 108-07. Electric secondary-air pump, valve and head feeds.
    place('1213','PumpSupport','Pump lock nuts',
        [nut((x,y,6.6),Z,6) for x,y in [(301,188),(349,188),(325,249)]]+[nut((325,271.4,32),Y,6)],
        'Four M6 lock nuts. Three below the isolators and one on the support return. Fourth seat assumed.')
    place('1218','SecondaryHoses','Secondary air delivery clamps',
        [on_run((325,191,96),(325,204,151),.36,23),on_run((291,210,221),(261,210,221),.64,23)],
        '20–32/9 pair on the displayed 23 mm pump delivery path. Clamp stations illustrative.')
    place('1220','SecondaryHoses','Secondary intake hose clamp',
        [band((318,-203,247),-X,30,9)],'25–40/9 clamp at the air cleaner side of the pump inlet hose.')
    place('1221','SecondaryHoses','Pump inlet clamp',
        [band((325,160,66),Y,32,9)],'32–50/9 clamp. The existing 30 mm hose proxy lacks the local spigot flare.')
    place('1230','SecondarySolenoid','Solenoid support bolt',
        [bolt((340,223,111),Z,6,10)],'M6 × 10 at the valve support pad. Actual orientation unresolved.')
    place('1236','SecondaryValve','Secondary valve gasket',
        [ring((246,210,205),Z,18,36,2)],
        'Thin annular stand-in at the valve base. No measured profile, holes or compressed thickness.',color=RUBBER)
    place('1238','SecondaryValve','Valve mounting screws',
        [bolt((x,210,207),-Z,6,20,'flange') for x in (230,262)],
        'Two M6 × 20 screws flanking the valve gasket. Illustrated pitch only.')
    place('1239','HeadAirFittings','Head feed seals',
        [ring((x,y,-24),X,16,22,1.5) for x,y in ((196,211),(137,-211))],
        'A16 × 22 pair at the two displayed bank connections. Thickness and true head port seats unresolved.',color=BRASS)
