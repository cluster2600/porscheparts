"""Stationary case details in engine-local display coordinates. See hardware.md."""
from math import cos, sin, pi

import numpy as np
import trimesh as tm

from engine import cylinders
from systems import box, cyl, deck, tube


def shapes():
    bases, heads, covers = [], [], []
    for c in cylinders:
        x, s = c['x'], c['side']
        ring = tm.creation.torus(major_radius=52, minor_radius=1,
                                 major_sections=56, minor_sections=10)
        ring.apply_transform(tm.transformations.rotation_matrix(pi/2, [1,0,0]))
        bases.append(ring.apply_translation((x,s*deck,0)))
        heads.append(tm.creation.annulus(50,56,height=1.4,sections=56,
            segment=[(x,s*196.3,0),(x,s*197.7,0)]))
    for s in (-1,1):
        mid = np.mean([c['x'] for c in cylinders if c['side']==s])
        # Three individual upper seals and a common lower seal per bank.
        for centre in (mid-118,mid,mid+118):
            path = [(centre+dx,314*s+dy,81) for dx,dy in
                    [(-48,-39),(48,-39),(57,-30),(57,30),(48,39),
                     (-48,39),(-57,30),(-57,-30),(-48,-39)]]
            covers.extend(tube(path,4,10))
        path = [(mid+dx,s*(314+dy),-91) for dx,dy in
                [(-173,-39),(-77,-39),(-70,-5),(-48,-5),(-41,-39),
                 (41,-39),(48,-5),(70,-5),(77,-39),(173,-39),(183,-29),
                 (183,29),(173,39),(-173,39),(-183,29),(-183,-29),(-173,-39)]]
        covers.extend(tube(path,4,10))
    yield 'Seals','CylinderBaseRings','ea8657',bases
    yield 'Seals','HeadJointRings','dbb073',heads
    yield 'Seals','CamCoverSeals','57c6ac',covers

    # Transverse ties are independent of the head studs and the split-line bolts.
    ties, ends = [], []
    for z,xs in [(74,(-147.5,-88.5,-29.5,29.5,88.5,147.5)),(-78,(-118,-59,0,59,118))]:
        for x in xs:
            ties.append(cyl((x,-114,z),(x,114,z),10,12))
            for s in (-1,1):
                ends.append(cyl((x,107*s,z),(x,111*s,z),19))
                ends.append(cyl((x,111*s,z),(x,120*s,z),16,12 if s>0 else 6))
    yield 'Fastening','CaseThroughBolts','7795a7',ties
    yield 'Fastening','CaseBoltEnds','c6d9db',ends

    # The local Z axis points into the case. Spring coils are visual symbols.
    for name,origin,direction,length in [
            ('PressureReliefPlug',(156,-47,-147),(0,0,1),45),
            ('OilSafetyPlug',(107,101,-108),(0,-1,0),28)]:
        pose = tm.geometry.align_vectors([0,0,1],direction)
        pose[:3,3] = origin
        coil = [(5*cos(a),5*sin(a),8+length*a/(10*pi)) for a in np.linspace(0,10*pi,51)]
        parts = [cyl((0,0,-9),(0,0,-2),22,6),cyl((0,0,-2),(0,0,8),18),
                 cyl((0,0,length+8),(0,0,length+26),15),*tube(coil,2,8)]
        if name=='PressureReliefPlug':
            parts.append(cyl((0,0,8),(0,0,33),6))
        yield 'Plugs',name,'b6c2c7',[m.apply_transform(pose) for m in parts]
        seal = tm.creation.annulus(9,12,height=2).apply_translation((0,0,-1))
        yield 'Plugs',name+'Seal','dc965d',[seal.apply_transform(pose)]
    yield 'Plugs','CaseDrainPlug','c9b189',[
        cyl((-76,30,-151),(-76,30,-139),20),cyl((-76,30,-158),(-76,30,-151),24,6)]

    yield 'Vents','CaseBreatherLid','a1b4c0',[
        box((103,41,94),(71,54,8)),cyl((103,41,98),(103,41,125),28)]
    yield 'Seals','BreatherSeal','57c6ac',[box((103,41,90),(73,56,2))]
    yield 'Vents','CaseToTank','42878e',tube([(103,41,121),(149,49,136),
        (209,32,129),(339,-94,168),(359,-258,178),(359,-351,148)],20)
    yield 'Vents','TankToIntake','42878e',tube([(428,-347,148),(428,-296,208),
        (374,-159,221),(323,-65,177),(253,0,150)],18)
    for s,bank in [(1,'L'),(-1,'R')]:
        yield 'Vents','PotBreather'+bank,'42878e',tube([(-63,s*458,-179),
            (-51,s*494,-185),(62,s*499,-161),(109,s*442,-116)],10)
