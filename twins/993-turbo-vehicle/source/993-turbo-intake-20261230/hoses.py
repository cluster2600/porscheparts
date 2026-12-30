"""Turbo intake and small fittings, static display geometry in mm. See hoses.md."""
from math import pi, sin, cos
import numpy as np
import trimesh as tm

from engine import cylinders
from systems import box, cyl, loft, tube


def flex():
    # Trial clutch vent path. The two tangents meet opposing X-axis spigots.
    a,b=np.array([350,-252,290]),np.array([350,-95,217])
    radius=np.linalg.norm(b-a)/2
    u=(b-a)/(2*radius)
    normal=np.cross([1,0,0],u)
    leg=(300-pi*radius)/2
    vertices=[]
    faces=[]
    count=24
    for j,d in enumerate(np.linspace(0,300,121)):
        theta=np.clip((d-leg)/radius,0,pi)
        centre=a+radius*(1-cos(theta))*u+[min(d,leg,300-d)+radius*sin(theta),0,0]
        radial=cos(theta)*u-np.array([sin(theta),0,0])
        for r in (22.35+.65*cos(d*pi/5),20.5):
            for i in range(count):
                t=i*2*pi/count
                vertices.append(centre+r*(cos(t)*normal+sin(t)*radial))
        for i in range(count):
            n=2*j*count+i
            m=2*j*count+(i+1)%count
            if j:
                for h,k in [(n,m),(m+count,n+count)]:
                    faces.extend([[h,k,k-2*count],[k-2*count,h-2*count,h]])
            if j in (0,120):
                h,k=(m,n) if j else (n,m)
                faces.extend([[h,k,k+count],[k+count,h+count,h]])
    mesh=tm.Trimesh(vertices,faces)
    if mesh.volume<0:
        mesh.invert()
    assert np.isclose(2*leg+pi*radius,300) and leg>0
    return mesh


def sleeve(start,end,inner,outer):
    # The bands are part of the sleeve silhouette, with no assigned clamp variant.
    a,b=np.asarray(start),np.asarray(end)
    rings=[tm.creation.annulus(inner,outer,segment=[a,b],sections=32)]
    for t in (.16,.39,.61,.84):
        p=a+t*(b-a)
        rings.append(tm.creation.annulus(outer-.3,outer+1.2,
            segment=[p-.042*(b-a),p+.042*(b-a)],sections=32))
    return rings


def cross_duct():
    # Exterior envelope only. Flatten the middle to clear the pneumatic controls.
    mesh=tm.creation.revolve([(0,-81),(32,-81),(32,-71),(32,-49),
                              (32,49),(32,71),(32,81),(0,81)],sections=40)
    v=mesh.vertices.copy()
    ratio=1-.45*np.clip((71-abs(v[:,2]))/22,0,1)
    mesh.vertices=np.column_stack([10+v[:,0],v[:,2],176-v[:,1]*ratio])
    return mesh


def intake_bands(ports,inner,outer):
    sleeves=[]
    bands=[]
    for a,b in ports:
        a,b=np.array(a),np.array(b)
        axis=(b-a)/np.linalg.norm(b-a)
        sleeves.append(tm.creation.annulus(inner,outer,segment=[a,b],sections=36))
        for point in (a+7*axis,b-7*axis):
            bands.append(tm.creation.annulus(outer,outer+.7,sections=36,
                segment=[point-4.5*axis,point+4.5*axis]))
    return sleeves,bands


def shapes():
    rubber='364453'
    fittings='c2a26e'
    parts=[
        ('CleanerElbow','415262',tube([(282,-304,285),(308,-287,289),
            (312,-263,290),(320,-252,290),(350,-252,290)],41,24)),
        ('ClutchVent','546370',tube([(350,-95,217),(336,-95,217),
            (336,-56,209),(346,-35,176)],41,24)+[
            cyl((343,-41.3,185.9),(346,-35,176),52,32)]),
        ('CleanerFlex','485b69',[flex()]),
        ('UpperCouplers',rubber,[m for s in (1,-1) for m in
            sleeve((151,57*s,193),(151,74*s,191),31,41)]),
        ('LowerCouplers',rubber,[m for s in (1,-1) for m in
            sleeve((10,71*s,176),(10,101*s,176),32,35.5)]),
        ('LowerCrossDuct','577389',[cross_duct()]),
        ('RunnerCouplers',rubber,[m for c in cylinders for m in
            sleeve((c['x'],241*c['side'],88),(c['x'],241*c['side'],103),21.5,26)]),
        ('BleederValve','536778',[
            cyl((-4,-167,245),(35,-167,245),25,28),
            cyl((22,-167,245),(26,-167,245),29),
            cyl((-19,-167,245),(-4,-167,245),9),
            cyl((35,-167,245),(49,-167,245),9),
            box((7,-183,245),(20,13,13))]),
        ('OilSeparator',fittings,[
            cyl((180,-19,215),(204,-19,215),10,20),
            cyl((187,-19,215),(196,-19,215),19,6),
            cyl((183,-19,215),(187,-19,215),16,24),
            cyl((200,-19,215),(203,-19,215),12,20)]),
        ('SeparatorBracket','9faeb6',[
            loft((175,-45,226),(189,-31,225),(8,10,4),(12,10,4)),
            box((189,-30,218),(12,4,16)),
            cyl((175,-45,227),(175,-45,232),8,6)])]
    # PET 107-20. Follow the existing Meter and FreshAir paths in systems.py.
    for sleeve_name,band_name,ports,inner,outer in [
        ('MeterSleeve','MeterBands',[((253,-73,258),(253,-50,258))],44,48),
        ('BranchSleeves','BranchBands',[
            tuple((265+t*dx,(97+143*t)*s,140-29*t) for t in (.62,.83))
            for s,dx in ((1,-20),(-1,70))],27,30.2),
        ('CompressorSleeves','CompressorBands',[
            ((50,442*s,-116),(83,442*s,-116)) for s in (1,-1)],27,30)]:
        sleeves,bands=intake_bands(ports,inner,outer)
        parts.extend([(sleeve_name,rubber,sleeves),(band_name,'bccbd2',bands)])
    for name,color,meshes in parts:
        assert all(m.is_volume for m in meshes),name
        yield 'Hoses',name,color,meshes
