"""PET details for the intake, intercooler and secondary air display. See intake_details.md."""
import numpy as np
import trimesh as tm

from fittings import bolt, nut, ring, stud
from systems import box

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


# Detached hose layouts. Straight cuts preserve the PET lengths. The positions on
# the display shelf and the short overlaps at the barbs carry no car coordinates.
def bleed(x):
    return np.array((x,0.,220.))


def vent(x,z):
    return np.array((x,0.,z-230.))


def hosts():
    from hoses import shapes
    # Reuse the prior valve once, on this layout in place of the isolated valve.
    _,_,color,parts=next(row for row in shapes() if row[1]=='BleederValve')
    yield 'Bench','BleederValve',color,[
        m.apply_translation(bleed(-267)-[-4,-167,245]) for m in parts]
    yield 'Bench','BleedHoses','4a8086',[
        ring(bleed(-323),X,8,14,22),         # 41 cutaway end only
        ring(bleed(-289.5),X,8,14,37),       # 42
        ring(bleed(-49),X,7.5,13.5,350),     # 31 on the bleeder side
        ring(bleed(168),X,7.5,13.5,60)]      # 32
    yield 'Bench','InletBreathers','597783',[
        ring(vent(s*120.5,375),X,10,15,145) for s in (-1,1)]+[
        ring(vent(-200,253),Z,10,15,230),    # 25
        ring(vent(200,213),Z,10,15,310),     # 26
        ring(vent(253.5,51),X,12,20,93)]     # 34


def twin_grommet(x):
    # Two D-shaped lobes share a flat face. The photo shows a peripheral groove.
    layers=[]
    for z,d,h in [(-3,15,2.5),(0,12,3.5),(3,15,2.5)]:
        for s in (-1,1):
            m=ring((0,0,z),Z,4,d,h)
            v=m.vertices.copy()
            inside=(s*v[:,0]<0)&(np.hypot(*v[:,:2].T)>2.5)
            v[inside,0]=s*(-6)
            m.vertices=v+[x+6*s,0,0]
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
        [bolt((x,-59,264.5),-Z,4,10,'pan') for x in (-25,-7)],
        'Two pan heads at the changeover assembly. PET omits dimensions. Display scale only, using the nearby switch screws as a proxy.')
    place('1073','VacuumLines','Straight vacuum connectors',
        [ring((x,-59,214),X,4,8,18) for x in (28,1)]+
        [ring((-16,-59,229),Z,4,8,18),ring((-16,-28,253),Y,4,8,18)]+
        [ring((-16,s*20,252.8),Y,4,8,18) for s in (-1,1)],
        'Six straight sleeves on the pilot lines. The 4 mm pipe proxy governs the bore. Positions and length are schematic.',color=RUBBER)
    place('1088','BleedHoses','Bleed hose clamps',
        [band(bleed(x),X,14 if x<-224 else 13.5,7) for x in (-319,-301,-278,-217,119,145,191)],
        'Detached layout. Seven clamps at the hose ends marked 25 on page 100. PET range 13.1–15.3 mm. Width assumed.')
    place('1090','BleedHoses','Bleed tee',[tee(bleed(132),8)],
        'Detached layout. Tee joins items 31 and 32 with a capped side branch. Barb sizes are illustrative.',color=RUBBER)
    place('1091','BleedHoses','Bleed tee cap',
        [join([ring(bleed(132)-12*Z,Z,8,13,14),stud(bleed(132)-21*Z,Z,13,2)])],
        'Detached layout. Closed end on the side branch of tee 27. Cap scaled to its clamp.',color=RUBBER)
    place('1092 1093','BleedHoses','Bleed cap clamp',
        [band(bleed(132)-10*Z,Z,13,9)],
        'Detached layout. One 13/9 clamp on the cap. Both catalogue alternatives describe one position.')
    place('1094','BleedHoses','Bleed hose joiner',
        [join([stud(bleed(-323),X,8,26),stud(bleed(-312),X,11,4)])],
        'Detached layout. Straight connector between 41 and 42. Only the end of 41 is shown. The 8 mm hose bore sets scale.',color=RUBBER)
    place('1101','CycleSupport','Cycle valve bracket nuts',
        [nut((x,-98,224),Y,5) for x in (101,121)],
        'M5 pair on the support return. The tab and hole spacing are illustrative.')
    place('1110','VacuumLines','Pilot hose grommet',
        [join([ring((0,0,0),Z,6,12,5)]+[ring((0,0,z),Z,6,16.5,2) for z in (-3,3)])],
        'Loose sample. A shared-number listing gives 16.5 mm without a datum. Lip, bore and panel thickness remain unknown.',
        color=RUBBER,state='loose')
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
        [ring((253,67,212),Y,5,10,7)],'Single seal as listed. No connector cavity count inferred.',color=RUBBER)
    place('1125','Meter','Meter contact bush',
        [ring((253,58,212),Y,2,4,12)],'Single catalogue contact sample in the connector envelope. Pinout unresolved.',color=BRASS)
    place('1126','Meter','Meter plug shell',
        [join([ring((253,53,212),Y,12,23,21),ring((253,46,212),Y,12,26,4),
               box((253,54,224),(8,13,4))])],
        'At the meter loom exit. Outer shell, latch and clocking are schematic. The meter listing runs through MY96.',color=RUBBER)
    clamps=[]
    for s in (1,-1):
        for a,b,f in [((14,418*s,101),(103,411*s,95),.56),
                      ((14,418*s,101),(103,411*s,95),.90),
                      ((103,411*s,95),(186,399*s,30),.12),
                      ((103,411*s,95),(186,399*s,30),.84)]:
            clamps.append(on_run(a,b,f,25))
    place('1131','Recirculation','Bypass hose clamps',clamps,
        'Four per side on the existing return hoses. PET 25–40/9. The display separates the pairs along the visible runs because the short hoses are unresolved.')
    place('1132','FreshAir','Twin-hole intake grommets',[twin_grommet(x) for x in (-64,-32,0,32,64)],
        'Five loose oval grommets. Two passages and a recessed waist follow the supplier photo. No panel seats or dimensions verified.',
        color=RUBBER,state='loose')
    place('1135','BoostSender','Pressure sender seal',[ring((112,169,185),Y,18,24,1.5)],
        'A18 × 24. Thickness assumed. The existing sender sits on a schematic manifold port.',color=BRASS)
    place('1145 1146','InletBreathers','Breather tee clamps',
        [band(vent(186*s,375),X,17,9) for s in (-1,1)]+
        [band(vent(200*s,361),Z,17,9) for s in (-1,1)]+
        [band(vent(200,65),Z,17,9),band(vent(214,51),X,20,9)],
        'Detached layout. Six clamp sites per plate 107-20. Nominal 17 × 9 rings are drawn open over item 34, whose stock OD is 20 mm. Fit unresolved.')
    place('1147','InletBreathers','Breather tees',[tee(vent(s*200,375),10) for s in (-1,1)],
        'Detached layout. The two TS10 tees link 24 to 25 and 26. Unidentified ends remain open.',color=RUBBER)
    place('1159','InletBreathers','Breather distributor',
        [join([tee(vent(200,51),10),stud(vent(200,51),Z,10,17),
               stud(vent(200,51),X,12,18)])],
        'Detached layout. Page 103 shows four branches. Only hoses 26 and 34 have explicit leaders here. Two ports remain open.',color=RUBBER)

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
        [band((325,67,233),-Z,30,9)],'25–40/9 clamp at the air cleaner side of the pump inlet hose.')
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
