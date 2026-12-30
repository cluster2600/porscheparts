"""Draw datum envelopes and separate illustrative paths. Diagram joints have no survey authority."""
import math
import numpy as np
import trimesh as tm
from trimesh.transformations import rotation_matrix
from references import BASE

def build(wheels):
    groups={}
    def add(tag,color,m):
        groups.setdefault((tag,color),[]).append(m)
    def tube(tag,color,a,b,r,n=18):
        add(tag,color,tm.creation.cylinder(radius=r,segment=[a,b],sections=n))
    def ring(tag,color,a,b,r,h):
        add(tag,color,tm.creation.annulus(r_min=h,r_max=r,segment=[a,b],sections=56))
    def ball(tag,color,pt,r):
        add(tag,color,tm.creation.icosphere(subdivisions=2,radius=r).apply_translation(pt))
    def link(tag,color,pts,r):
        for a,b in zip(pts,pts[1:]):
            tube(tag,color,a,b,r)
        for p in pts[1:-1]:
            ball(tag,color,p,r)
    def block(tag,color,pt,d):
        add(tag,color,tm.creation.box(extents=d).apply_translation(pt))
    def lathe(tag,color,profile):
        add(tag,color,tm.creation.revolve(np.asarray(profile),sections=88).apply_transform(rotation_matrix(-math.pi/2,[1,0,0])))
    steel='90a5af'
    dark='465968'
    cream='e4ecec'
    amber='ffad4c'
    sea='48c2c4'
    pink='fc725d'
    red='df493c'
    tyre='30404c'
    suspension='71bafe'
    # All coordinates of the coloured routing glyphs below are graphic layout choices.
    for w in wheels:
        x=w['x_mm']
        z=w['diameter_mm']/2
        rear=x!=0
        ax='Rear' if rear else 'Front'
        for side,s in [('L',1),('R',-1)]:
            k=ax+side
            y=w['track_mm']/2*s
            rim=w['rim_mm']/2
            tw=w['width_mm']/2
            et=w['ET_mm']
            # The sidewall, grooves and spokes are artwork. Only major sizes are constrained.
            profile=[(228.6,-rim),(234,-rim-4),(z-43,-tw),(z-15,-tw+6),(z-4,-tw+19),(z,-tw+29)]
            for u in [-.52,-.18,.18,.52]:
                q=u*tw
                profile.extend([(z,q-4),(z-6,q-3),(z-6,q+3),(z,q+4)])
            profile.extend([(z,tw-29),(z-4,tw-19),(z-15,tw-6),(z-43,tw),(234,rim+4),(228.6,rim),(228.6,-rim)])
            lathe('Tyre_'+k,tyre,profile)
            tag='Rim_'+k
            ring(tag,steel,(0,-rim,0),(0,rim,0),228.6,218)
            ring(tag,cream,(0,s*(rim-7),0),(0,s*(rim+4),0),235,216)
            tube(tag,steel,(0,s*et,0),(0,s*(et+31),0),86,48)
            tube(tag,dark,(0,s*(et+31),0),(0,s*(et+35),0),45,36)
            for a in np.arange(5)*2*math.pi/5:
                for r1,r2,da in [(68,150,.135),(150,222,.24)]:
                    a0=a if r1==68 else a+s*.135
                    a1=a+s*da
                    tube(tag,steel,(r1*math.sin(a0),s*(et+13 if r1==68 else rim-34),r1*math.cos(a0)),
                         (r2*math.sin(a1),s*(rim-34 if r1==68 else rim-16),r2*math.cos(a1)),26)
                bx,bz=65*math.sin(a),65*math.cos(a)
                tube(tag,dark,(bx,s*(et+31),bz),(bx,s*(et+38),bz),10,6)
            # Nominal rotor height is taken from the wheel face. The bearing station is illustrative.
            tag='Brake_'+k
            thick=w['rotor_width_mm']
            offset=et-w['rotor_height_mm']+thick/2
            for t in (-1,1):
                ring(tag,cream,(0,s*(offset+t*thick/2),0),(0,s*(offset+t*4),0),161,100)
            ring(tag,dark,(0,s*(offset-4),0),(0,s*(offset+4),0),152,100)
            ring(tag,steel,(0,s*(offset-7),0),(0,s*et,0),106,w['rotor_centring_mm']/2)
            block(tag,red,(135 if rear else -135,s*offset,12),(64,thick+32,127))
            tag='Bearing_'+k
            ring(tag,amber,(0,s*(et-86),0),(0,s*(et-86-w['bearing_width_mm']),0),
                 w['bearing_od_mm']/2,w['bearing_id_mm']/2)
            # Wheel-centre positions use unloaded tyre radii solely for display.
            R=rotation_matrix(math.radians(-s*w['toe_in_minutes']/60),[0,0,1])@rotation_matrix(math.radians(-s*w['camber_minutes']/60),[1,0,0])
            R[:3,3]=[x,y,z]
            tyre_mesh=groups[('Tyre_'+k,tyre)][0]
            R[2,3]=-float((tyre_mesh.vertices@R[2,:3]).min())
            w['display_unloaded_z_mm']=float(R[2,3])
            for (name,_),meshes in groups.items():
                if name.endswith('_'+k):
                    for mesh in meshes: mesh.apply_transform(R)
            def pt(dx,dy,h):
                return np.array([x+dx,s*dy,h],float)
            drive=ax+'CV'
            outer=abs(y)-78
            tube(drive,amber,pt(0,126,z),pt(0,outer,z),16)
            for u,sg in [(148,1),(outer,-1)]:
                tube(drive,steel,pt(0,u-18,z),pt(0,u+18,z),51)
                for j in range(6):
                    q=u+sg*(20+j*9)
                    tube(drive,dark,pt(0,q,z),pt(0,q+sg*7,z),44-j*4)
            arms=ax+'Links'
            tube(arms,steel,pt(0,outer-16,z),pt(0,outer+43,z),63,24)
            lower=pt(0,outer-35,z-83)
            upper=pt(0,outer-30,z+75)
            link(arms,steel,[lower,pt(0,outer,z),upper],26)
            if rear:
                # Workshop 44-13. Arms 1 and 5 converge, arm 2 has its own outer joint.
                for n,a,b in [(1,pt(204,325,185),lower),(5,pt(-62,316,200),lower),
                              (2,pt(-142,313,218),pt(-64,outer-37,z-62)),
                              (3,pt(-99,347,417),pt(-13,outer-28,z+77)),
                              (4,pt(241,319,371),pt(36,outer-34,z+61))]:
                    tube('RearArm'+str(n),suspension,a,b,18)
                    ball(arms,steel,a,26)
                    if n!=5: ball(arms,steel,b,26)
                tube(arms,steel,pt(-142,313,218),pt(204,325,185),23)
                link(arms,steel,[lower,pt(-64,outer-37,z-62)],18)
                link(arms,steel,[pt(-13,outer-28,z+77),upper,pt(36,outer-34,z+61)],16)
                tube(arms,steel,pt(204,325,185),pt(241,319,371),22)
                tube(arms,steel,pt(-142,313,218),pt(-99,347,417),22)
            else:
                for dx in (-168,152):
                    a=pt(dx,254,189)
                    tube(arms,suspension,a,lower,23)
                    ball(arms,steel,a,31)
                tube(arms,steel,pt(-168,254,189),pt(152,254,189),23)
                tube('Steering',sea,pt(-123,315,265),pt(-84,outer-42,266),13)
                tube('Steering',steel,pt(-84,outer-42,266),lower,19)
            tag=ax+'Struts'
            bottom=pt(5,outer-78,232) if rear else upper
            top=pt(-52 if rear else -34,442 if rear else 448,766)
            axis=top-bottom
            u=axis/np.linalg.norm(axis)
            b1=np.cross(u,[1,0,0]); b1/=np.linalg.norm(b1)
            b2=np.cross(u,b1)
            tube(tag,dark,bottom,bottom+.69*axis,29)
            tube(tag,cream,bottom+.65*axis,top,17)
            if rear: tube(tag,steel,bottom,lower,24)
            for t in [.37,.93]:
                p=bottom+t*axis
                tube(tag,steel,p-u*6,p+u*6,76,36)
            for t in np.linspace(.39,.91,111):
                q=bottom+axis*t+60*(math.cos(t*67)*b1+math.sin(t*67)*b2)
                if t>.39:tube(tag,pink,last,q,8,9)
                last=q
            ring(tag,cream,top-u*11,top+u*11,57,25)
            bar=ax+'Bar'
            v=-205 if rear else 215
            foot=pt(-92 if rear else 25,508,190)
            link(bar,sea,[pt(v,0,161),pt(v,418,161),pt(.84*v,475,163),foot],w['bar_mm']/2)
            if rear:
                # TI 7/16 Fig. 11. The link meets the strut below the spring seat.
                eye=bottom+.32*axis
                joint=eye+np.array([-78,-s*37,0])
                tube('RearJointBearing',steel,eye,joint,17)
                tube('RearDropLink',amber,foot,joint,10)
                for p in (foot,joint): ball('RearDropLink',steel,p,17)
            else:
                link(bar,steel,[foot,pt(69,outer-60,z-18),pt(0,outer-26,z+19)],9)
        if rear:
            for dx,h in [(-142,218),(204,185),(-99,417),(241,371)]:
                tube('RearLinks',dark,pt(dx,-313,h),pt(dx,313,h),23)
        else:
            tube('Steering',sea,(-123,-315,265),(-123,315,265),27)
            tube('FrontLinks',dark,(-168,-254,189),(-168,254,189),26)
        t=ax+'Final'
        ball(t,steel,[x,0,z],127)
        tube(t,amber,[x,-138,z],[x,138,z],87,30)
        for j in (-1,1): tube(t,dark,[x,j*112,z],[x,j*129,z],101)
    # Gearcase, engine symbol, central tube and coupling are illustrative connectivity.
    for a,b,r in [(-2550,-2420,182),(-2420,-2150,143),(-2150,-1900,126),(-1900,-1730,115)]:
        tube('Transaxle',steel,(a,0,314),(b,0,314),r,32)
        tube('Transaxle',dark,(b-12,0,314),(b,0,314),r+8,32)
    tube('Coupling',amber,(-1730,0,314),(-1560,0,314),88,28)
    for X in range(-1715,-1560,28):tube('Coupling',dark,(X,0,314),(X+9,0,314),90,28)
    tube('Tube',sea,(-1560,0,314),(-96,0,318.6),43,32)
    for x in (-1555,-122):
        tube('Tube',steel,(x,0,316),(x+23,0,316),67)
    # Plate 307-00. Separate resilient forward support and transverse carrier.
    tube('FrontSupport',steel,(-167,0,319),(-167,0,202),36)
    tube('FrontSupport',dark,(-168,-55,190),(-168,55,190),34)
    link('Carrier',steel,[(-1800,-242,251),(-1800,-130,170),(-1800,130,170),(-1800,242,251)],24)
    tube('Carrier',dark,(-1800,-54,186),(-1800,54,186),45)
    block('Engine',dark,[-2760,0,316],[424,333,268])
    for s in [-1,1]:
        for x in [-2900,-2760,-2620]:
            tube('Engine',steel,(x,142*s,316),(x,370*s,316),66)
            for r in range(180,356,22):tube('Engine',dark,(x,r*s,316),(x,(r+7)*s,316),72)
        block('Engine',steel,[-2760,s*388,316],[430,76,154])
    for name in ['body','mirrors']:
        add('PhotoBody','aabdd6',tm.load_mesh(BASE/'body'/(name+'-mm.ply'),process=False))
    return [(tag,color,tm.util.concatenate(meshes)) for (tag,color),meshes in groups.items()]
