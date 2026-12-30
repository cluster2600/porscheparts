"""Schematic M64.60 pneumatic circuits and a detached control unit. See auxiliaries.md."""
from collections import defaultdict

from systems import box, cyl, tube


def shapes():
    parts = defaultdict(list)
    def add(name, color, *items):
        parts[name,color].extend(items)

    metal='b5c6cf'
    body='536978'
    dark='354453'
    pilot='d6ad68'
    boost='38a8a4'
    air='65b7dd'

    # 107-15. The existing throttle axis is near (151, 0, 219).
    add('ThrottleSwitch',dark,box((151,45,240),(25,14,20)),
        cyl((151,34,235),(151,43,235),14))
    add('IdleAdjuster',body,cyl((5,70,253),(73,70,253),42),
        box((1,70,253),(15,21,18)))
    add('IdleClamp',metal,cyl((26,70,253),(35,70,253),47),
        box((31,70,227),(13,28,12)))
    add('IdleBypass',boost,
        *tube([(70,70,253),(87,70,253),(111,48,258),(121,28,260)],26),
        *tube([(53,70,244),(53,99,219),(53,118,208)],26))

    # The cycle valve connects the throttle tapping, front intake and a common tee.
    add('BoostCycleValve',body,cyl((111,-75,235),(111,-75,267),29),
        box((132,-75,253),(18,21,16)))
    add('CycleSupport',metal,box((111,-81,231),(39,31,4)),
        box((111,-96,224),(39,4,17)))
    add('ControlHoses',boost,
        *tube([(111,-75,264),(111,-64,265),(133,-29,257)],11),
        *tube([(139,-75,253),(188,-103,242),(246,-110,146)],11),
        *tube([(99,-75,247),(90,-46,246),(80,-46,246)],11))
    add('WastegateTee',metal,cyl((68,-60,246),(68,-32,246),15),
        cyl((68,-46,246),(83,-46,246),14))
    for s,bank in [(1,'L'),(-1,'R')]:
        # The diaphragm cans already exist in systems.K16.
        add('WastegateHose'+bank,boost,*tube([(68,-46+12*s,246),
            (93,17,229) if s>0 else (72,-72,245),
            (96 if s>0 else 76,112*s,243),(76,304*s,227),(74,403*s,187),
            (61,483*s,138),(48,513*s,55),(39,513*s,-73),(22,513*s,-73)],10.8))
        add('WastegateClamps',metal,cyl((30,513*s,-73),(37,513*s,-73),14))

    # Vacuum tank, check valve, change-over valve and both existing recirculation cans.
    add('VacuumTank',body,cyl((-53,-59,163),(-53,-59,230),52),
        cyl((-53,-59,224),(-53,-59,231),57))
    add('VacuumCheck',metal,cyl((41,-59,214),(65,-59,214),17))
    add('VacuumSolenoid',dark,box((-16,-59,253),(38,22,23)),
        cyl((-35,-59,253),(-38,-59,253),18))
    add('VacuumLines',pilot,
        *tube([(117,-5,211),(86,-37,216),(66,-59,214),(-53,-59,214)],4),
        *tube([(-16,-59,214),(-16,-59,244)],4),
        *tube([(-16,-48,253),(-16,0,253)],4))
    for s in (-1,1):
        add('BypassPilots',pilot,*tube([(-16,0,253),(-16,122*s,252),
            (-11,301*s,244),(24,388*s,211),(24,418*s,119)],4))

    # 108-07. Offset below the meter, on the clear side of the clutch.
    add('SecondaryPump',body,cyl((325,181,66),(325,270,66),54,28),
        cyl((325,173,66),(325,204,66),81,32),
        box((325,249,94),(22,26,13)))
    add('PumpBands',metal,
        *[cyl((325,y,66),(325,y+5,66),d) for y,d in [(175,85),(197,85),(255,57)]])
    add('PumpSupport',metal,box((325,219,12),(69,112,6)),
        box((325,266,30),(69,6,36)))
    for x,y,h in [(301,188,37),(349,188,37),(325,249,42)]:
        add('PumpIsolators',dark,cyl((x,y,15),(x,y,h),17))
    add('SecondaryHoses',air,
        *tube([(325,177,66),(325,108,66),(325,67,107),(325,67,249),(304,67,256)],30),
        *tube([(325,191,96),(325,204,151),(291,210,221),(261,210,221)],23))
    add('SecondaryValve',metal,cyl((246,210,194),(246,210,236),35),
        cyl((246,210,233),(246,210,247),51),
        cyl((246,188,193),(246,232,193),24))
    add('SecondarySolenoid',dark,box((340,249,125),(34,21,23)),
        box((340,235,113),(39,45,4)))
    add('SecondaryPilot',pilot,
        *tube([(246,227,240),(284,251,229),(340,249,135)],4),
        *tube([(339,239,125),(357,185,197),(337,116,315),
               (205,101,317),(181,85,236),(83,84,176),(-16,-59,214)],4))
    add('SecondaryTubeL',air,*tube([(246,230,193),(260,223,172),
        (264,195,70),(246,211,-48),(209,211,-48),(204,211,-24),(196,211,-24)],14))
    add('SecondaryTubeR',air,*tube([(246,190,193),(220,174,217),
        (197,152,312),(188,110,335),(188,-139,335),(188,-198,236),
        (175,-208,175),(173,-211,12),(163,-211,-24),(137,-211,-24)],14))
    for x,y in [(198,211),(139,-211)]:
        add('HeadAirFittings',metal,cyl((x-3,y,-24),(x+11,y,-24),22,6))

    for (name,color),meshes in parts.items():
        yield 'Auxiliary',name,color,meshes

    # 901-03. Detached display inset. No physical location in the vehicle frame.
    yield 'DME','ControlUnit',body,[box((386,414,219),(149,175,43)),
        box((386,414,198),(157,183,5))]
    yield 'DME','ControlUnitLid',metal,[box((386,414,242),(149,175,5)),
        box((369,414,247),(65,98,5))]
    yield 'DME','ControlUnitSocket',dark,[box((308,414,219),(24,118,28)),
        box((296,414,219),(5,111,20))]
