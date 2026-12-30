"""Display-only 993 Turbo running gear in the original animated wheel frames."""
import json
from hashlib import sha256
from pathlib import Path
from math import pi, sin, cos
import numpy as np
import trimesh as tm
from pxr import UsdGeom, UsdShade, Sdf


def ring(profile, n=96):
    solid=tm.creation.revolve(profile, sections=n)
    if solid.volume<0:solid.invert()
    return solid


def turn(solid, angle, radius=0):
    solid.apply_translation([radius,0,0])
    return solid.apply_transform(tm.transformations.rotation_matrix(angle,[0,0,1]))


def skin(rows):
    """Join closed cross sections along a spoke, tread block or caliper."""
    v=np.asarray(rows)
    a=np.arange(v.shape[0]*v.shape[1]).reshape(v.shape[:2])
    b=np.roll(a,-1,axis=1)
    faces=[np.stack(x,axis=-1).reshape(-1,3) for x in
           [(a[:-1],b[:-1],b[1:]),(a[:-1],b[1:],a[1:])]]
    for edge in (a[0,::-1],a[-1]):
        faces.append([[edge[0],j,k] for j,k in zip(edge[1:-1],edge[2:])])
    solid=tm.Trimesh(v.reshape(-1,3),np.vstack(faces),process=False)
    if solid.volume<0:solid.invert()
    return solid


def polar(angle,r,z):
    return (r*cos(angle),r*sin(angle),z)


def tyre(radius,half):
    # The shoulder tread is separated from the main carcass by two lateral grooves.
    contour=[(229,0),(229,.84),(235,.88),(246,.949),(252,.969),
             (253,.958),(255,.958),(256,.975),(267,.992),(281,1),
             (radius-21,.991),(radius-13,.947),(radius-8,.895),
             (radius-7,.84),(radius-4,.71),(radius-4,.58),
             (radius-8,.575),(radius-8,.512),(radius-1,.498),
             (radius,.38),(radius,.221),(radius-7,.208),(radius-7,.14),
             (radius,.128),(radius,0)]
    wall=[(r,w*half) for r,w in contour]
    rubber=ring(wall+[(r,-w) for r,w in wall[-2::-1]])
    pieces=[]
    for side in (-1,1):
        for j in range(52):
            a=2*pi*j/52
            rows=[]
            for f in (0,.48,1):
                q=a+f*.107
                rows.append([polar(q+offset,radius-drop,side*half*w) for w,drop,offset in
                             [(.584,6,0),(.584,1.7,0),(.68,2,.008),(.80,3,.027),
                              (.867,5.5,.044),(.89,8,.055),(.89,10,.055),(.73,7,.016)]])
            pieces.append(skin(rows))
    return rubber,tm.util.concatenate(pieces)


def alloy(half,et,angle):
    # The crown is outboard of the recessed hub. Each blade twists into the lip.
    lip=ring([(200,half-18),(209,half-6),(216,half+1),(224,half+5),
              (232,half+6),(235,half+4),(236,half),(233,half-2),
              (227,half-5),(217,half-16),(205,half-24),(200,half-18)])
    barrel=ring([(209,-half),(219,-half-4),(230,-half-4),(232,-half),
                 (225,-half+4),(225,half-5),(218,half-4),(198,half-17),
                 (197,half-32),(205,half-53),(210,-half+7),(209,-half)])
    c=et+29
    hub=ring([(34,et),(78,et),(86,c-9),(83,c-3),(78,c-1),(58,c),
              (39,c+1),(36,c+2),(34,c),(34,et)])
    cap=ring([(0,c-3),(33,c-3),(33,c+1),(31,c+2),(0,c+3)])
    blades=[]
    recess=[ring([(28,c-4),(37,c-4),(37,c-2),(28,c-2),(28,c-4)])]
    stem=turn(ring([(0,half-26),(5,half-26),(5,half-11),(4,half-6),(0,half-6)],12),
              angle+pi/10,203)
    nuts=[]
    for i in range(5):
        a=angle+2*pi*i/5
        rows=[]
        # Radius, half-width, angle, crown and thickness of each rounded section.
        for r,w,b,z,t in [(68,39,0,c-3,22),(81,42,0,c+1,24),(95,36,-.03,c+6,27),
                          (113,30,-.077,c+.38*(half-c),29),(134,27,-.137,c+.68*(half-c),32),
                          (155,26,-.205,c+.9*(half-c),30),(171,27,-.247,half-2,27),
                          (184,30,-.284,half-3,25),(193,36,-.312,half-5,23),
                          (200,48,-.33,half-8,21),(207,66,-.339,half-10,17),
                          (214,83,-.35,half-10,15)]:
            row=[]
            for u,h in [(-1,.56),(-.94,.33),(-.79,.18),(-.43,.062),(0,0),
                        (.52,.02),(.86,.085),(.98,.24),(1,.48),(.93,.79),
                        (.7,.96),(0,1),(-.8,.92)]:
                row.append(polar(a+b+w*u/r,r,z-h*t))
            rows.append(row)
        blades.append(skin(rows))
        a+=pi/5
        recess.append(turn(ring([(0,c-4),(20,c-4),(19,c+1),(16,c+2),(13,c+1),(0,c)],24),a,65))
        nuts.append(turn(ring([(0,c),(10.7,c),(11,c+4),(9,c+8),(0,c+8)],6),a,65))
    return [('RimBarrel','565b62',[barrel]),('RimLip','d2d6d9',[lip]),
            ('RimTwists','bbc2c9',[hub,cap,*blades]),('RimSockets','34373a',recess),
            ('RimNuts','797e84',nuts),('RimValve','2a2b2d',[stem])]


def brake(spec,side):
    back=spec['ET_mm']-spec['rotor_height_mm']
    front=back+spec['rotor_width_mm']
    radius=spec['rotor_od_mm']/2
    hat=ring([(51.5,front-12),(108,front-12),(108,front-4),(99,front+1),
              (94,spec['ET_mm']-5),(89,spec['ET_mm']),(51.5,spec['ET_mm']),(51.5,front-12)])
    # One drilled plate, repeated across the ventilation channel.
    plate=tm.creation.annulus(104,radius,9,sections=96)
    bores=[]
    for i in range(20):
        for j in range(3):
            hole=tm.creation.cylinder(radius=3.3,height=16,sections=10)
            bores.append(turn(hole,2*pi*i/20+.055*j*side,114+18*j))
    drilled=tm.boolean.difference([plate,tm.util.concatenate(bores)],engine='manifold')
    assert drilled.is_watertight and drilled.euler_number==-120
    # Keep the swept faces flat at the drilled edges.
    drilled.unmerge_vertices()
    faces=[drilled.copy().apply_translation([0,0,z]) for z in (back+4.5,front-4.5)]
    channel=front-back-18
    vanes=[]
    for i in range(36):
        block=tm.creation.box(extents=[53,3,channel])
        block.apply_translation([0,0,(back+front)/2])
        vanes.append(turn(block,i*pi/18+.025,132))
    a=0 if (spec['axle']=='front')==(side>0) else pi
    a+=cos(a)*.07
    bodies=[]
    for z,s in [(front,1),(back,-1)]:
        rows=[]
        for b,r in [(-.54,9),(-.49,23),(-.38,29),(-.23,32),(0,33),
                    (.23,32),(.38,29),(.49,23),(.54,9)]:
            rows.append([polar(a+b,149+r*x,z+s*y) for x,y in
                        [(-1,4),(-1,17),(-.78,26),(-.52,29),(.47,29),(.87,25),(1,16),(1,4)]])
        bodies.append(skin(rows))
    for offset in (-.35,0,.35):
        bridge=tm.creation.box(extents=[14,24,front-back+21])
        bridge.apply_translation([0,0,(front+back)/2])
        bodies.append(turn(bridge,a+offset,171))
    bolts=[]
    for sign in (-1,1):
        for r in (135,160):
            bolt=ring([(0,front+19),(5,front+19),(5,front+29),(4,front+30),(0,front+30)],10)
            bolts.append(turn(bolt,a+sign*.37,r))
        rib=tm.creation.capsule(radius=8,height=28,count=[8,10])
        rib.apply_transform(tm.transformations.rotation_matrix(pi/2,[0,1,0]))
        rib.apply_translation([0,0,front+24])
        bodies.append(turn(rib,a+sign*.24,146))
    return [('BrakeRotor','797a7b',faces),('BrakeVanes','514e49',vanes),
            ('BrakeHat','68696b',[hat]),('BrakeCaliper','c3191e',bodies),
            ('BrakeHardware','464647',bolts)]


def install(stage,mesh):
    """Replace only the dated visual primitives and retain their carrier poses."""
    def verified(path):
        f=Path(__file__).parent/path
        assert sha256(f.read_bytes()).hexdigest()+'  '+f.name in (f.parent/'SHA256SUMS').read_text().splitlines()
        return json.loads(f.read_text())
    specs=verified('../993-turbo-awd-20261227/evidence.json')['wheels']
    axles=verified('../993-turbo-damper-20261229/motion.json')['axles']
    root='/Turbo/RunningGear'
    materials={}
    rotating={}
    for spec,axle in zip(specs,axles,strict=True):
        assert spec['axle']==axle['axle']
        static=axle['static']
        R=np.asarray(static['R'])
        hub=np.asarray(static['hub'])
        radius=spec['diameter_mm']/2
        half=spec['width_mm']/2
        wall,blocks=tyre(radius,half)
        phase=.26 if spec['axle']=='front' else .6
        wheel=[('TyreWall','25272b',[wall]),('TyreTread','292b2d',[blocks])]
        wheel+=alloy(spec['rim_mm']/2,spec['ET_mm'],phase)
        for suffix,side in [('L',1),('R',-1)]:
            path=root+'/'+spec['axle'].title()+suffix
            carrier=stage.GetPrimAtPath(path)
            assert len(UsdGeom.Xformable(carrier).GetTimeSamples())==601
            mirror=np.diag([1,side,1])
            axis=mirror@R@np.array([[-side,0,0],[0,0,1],[0,1,0]])
            assert np.isclose(np.linalg.det(axis),1)
            centre=mirror@hub
            for old in carrier.GetChildren():
                name=old.GetName()
                if name.startswith('Tyre_'):
                    v=(np.asarray(UsdGeom.Mesh(old).GetPointsAttr().Get())-centre)@axis
                    assert np.allclose(np.max(abs(v),axis=0),[radius,radius,half],atol=.02)
                if name.startswith(('Tyre_','Rim_','Brake_')):old.SetActive(False)
            transform=np.eye(4)
            transform[:3,:3]=axis
            transform[:3,3]=centre
            for tag,tint,parts in wheel+brake(spec,side):
                m=tm.util.concatenate(parts)
                if tag=='TyreWall':
                    assert np.allclose(m.bounds[1],[radius,radius,half])
                m.apply_transform(transform)
                p=mesh(path+'/'+tag,m,tint)
                if tag.startswith(('Rim','Tyre')) or tag in ('BrakeRotor','BrakeVanes','BrakeHat'):
                    rotating[str(p.GetPath())]=[centre.tolist(),(side*axis[:,2]).tolist()]
                if tint not in materials:
                    key=root+'/Paint/C'+tint
                    mat=UsdShade.Material.Define(stage,key)
                    sh=UsdShade.Shader.Define(stage,key+'/Surface')
                    sh.CreateIdAttr('UsdPreviewSurface')
                    sh.CreateInput('diffuseColor',Sdf.ValueTypeNames.Color3f).Set(
                        UsdGeom.Mesh(p).GetDisplayColorAttr().Get()[0])
                    sh.CreateInput('metallic',Sdf.ValueTypeNames.Float).Set(
                        0. if tag.startswith('Tyre') or tag=='BrakeCaliper' else .65)
                    sh.CreateInput('roughness',Sdf.ValueTypeNames.Float).Set(.69 if tag.startswith('Tyre') else .34)
                    mat.CreateSurfaceOutput().ConnectToSource(sh.ConnectableAPI(),'surface')
                    materials[tint]=mat
                UsdShade.MaterialBindingAPI.Apply(p).Bind(materials[tint])
                p.SetDocumentation('Display only. Unknown tyre construction, wheel sections, recesses, vents and brake mounts.')
    assert len(rotating)==44
    return rotating
