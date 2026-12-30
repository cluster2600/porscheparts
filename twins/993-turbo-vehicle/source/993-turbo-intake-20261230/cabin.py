"""Illustrative trim in vehicle coordinates. No surveyed cabin or restraint interfaces."""
from collections import defaultdict
from math import cos, sin, radians, pi
import numpy as np
import trimesh as tm
from systems import box, cyl, tube

def contour(rows, exponent=.52, n=24):
    """Stack superellipse (z, x, y, width X, width Y) sections."""
    a=np.arange(n)*2*pi/n
    uv=np.column_stack([np.cos(a),np.sin(a)])
    uv=np.sign(uv)*abs(uv)**exponent
    v=np.vstack([np.column_stack([uv*[w/2,d/2]+[x,y],np.full(n,z)]) for z,x,y,w,d in rows])
    faces=[]
    for j in range(0,len(v)-n,n):
        for i in range(n):
            lo,hi=j+i,j+(i+1)%n
            faces.extend([(lo,hi,hi+n),(lo,hi+n,lo+n)])
    last=len(v)-n
    for i in range(1,n-1):
        faces.extend([(0,i+1,i),(last,last+i,last+i+1)])
    return tm.Trimesh(vertices=v,faces=faces,process=False)

def pad(c,d,power=.45):
    x,y,z=c
    w,h,t=d
    return contour([(z+a*t,x,y,w*b,h*b) for a,b in
            [(-.50,.55),(-.46,.84),(-.32,.98),(0,1),(.32,.98),(.46,.84),(.50,.55)]],power)

def turn(m,axis,angle,origin):
    return m.apply_transform(tm.transformations.rotation_matrix(angle,axis,origin))

def install(proxy):
    parts=defaultdict(list)
    leather='30343c'
    light='464b53'
    dark='202329'
    rubber='13151a'
    metal='90999f'
    ivory='eee7cd'
    vermilion='f45431'
    def add(name,tint,*shapes):
        parts[name,tint].extend(shapes)

    # These remain references inside the earlier seating and door envelopes.
    for s in (-1,1):
        y=s*350
        add('SeatsBases',dark,pad((-1050,y,330),(476,464,70)),
            *[box((-1050,y+t,274),(436,36,64)) for t in (-154,154)])
        add('SeatsSquabs',light,pad((-889,y,392),(166,328,100)),
            pad((-1092,y,381),(254,330,87)))
        add('SeatsLeather',leather,pad((-1048,y,359),(472,453,84)),
            contour([(356,-1247,y,92,389),(478,-1268,y,122,429),(688,-1328,y,127,439),
              (811,-1360,y,122,394),(871,-1379,y,107,303),(922,-1390,y,105,261),
              (977,-1397,y,98,248),(1015,-1403,y,73,206),(1022,-1404,y,45,137)]))
        for t in (-1,1):
            add('SeatsLeather',leather,pad((-1053,y+t*184,414),(450,105,117),.65),
                contour([(397,-1185,y+t*171,80,92),(474,-1177,y+t*176,170,99),
                         (593,-1228,y+t*176,183,107),(718,-1281,y+t*178,175,106),
                         (815,-1334,y+t*161,139,107),(862,-1366,y+t*140,90,73),
                         (882,-1376,y+t*121,54,41)],.8))
            add('SeatsPiping','575c62',*tube([(-841,y+t*143,439),(-921,y+t*141,457),
                   (-1105,y+t*142,466),(-1180,y+t*141,449)],3,7))
        # Independently tilted cushions give a recessed seam between each panel.
        for x,z,w,h in [(-1191,483,289,137),(-1232,632,294,173),
                        (-1275,785,289,140),(-1334,928,211,154)]:
            c=(x,y,z)
            add('SeatsSquabs',light,turn(pad(c,(77,w,h),.48),(0,1,0),-.27,c))
        add('SeatsBases',dark,pad((-1173,y-s*239,381),(63,47,124)),
            pad((-1044,y+s*227,351),(240,28,66)))
        add('SeatsRelease','ba3027',pad((-1172,y-s*239,447),(51,34,15)))
        for x in (-1122,-1050,-980):
            add('SeatsSwitches',rubber,cyl((x,y+s*236,351),(x,y+s*247,351),44))
            add('SeatsSwitchFaces',metal,cyl((x,y+s*247,351),(x,y+s*249,351),14))
        # Rear jump seats and their two separate folding backrests.
        r=s*308
        add('SeatsRear',leather,pad((-1674,r,459),(341,396,100)),
            pad((-1720,s*559,577),(365,122,395),.38),
            turn(pad((-1872,r,634),(99,402,342)),(0,1,0),-.27,(-1872,r,634)))
        for j in range(-2,3):
            add('SeatsRearPads',light,pad((-1669,r+j*59,498),(286,60,37)),
                turn(pad((-1821,r+j*59,633),(31,60,277)),(0,1,0),-.27,(-1821,r+j*59,633)))
        # Door applique, armrest, pull, storage pocket and loudspeaker.
        add('CardsLeather',leather,pad((-1111,s*695,526),(1080,58,486),.21),
            pad((-1110,s*676,748),(1090,74,58),.38),pad((-1256,s*652,474),(638,95,70)),
            pad((-1106,s*665,344),(935,79,105)))
        add('CardsInsets',dark,pad((-1120,s*667,569),(956,19,287),.34),
            pad((-1074,s*668,388),(953,20,62)))
        add('CardsPull',leather,*tube([(-1101,s*629,480),(-1018,s*630,509),
            (-933,s*628,597),(-872,s*636,625),(-794,s*666,624)],39,14))
        add('CardsSwitches',rubber,*[box((-823-j*46,s*648,679),(33,18,45)) for j in range(2 if s==1 else 1)],
            cyl((-806,s*680,471),(-806,s*645,471),145,40))
        add('CardsDetail',light,cyl((-806,s*645,471),(-806,s*642,471),123,40),
            cyl((-1019,s*682,681),(-1019,s*651,681),53,28))
        for dz in range(-49,50,9):
            add('CardsSwitches',rubber,box((-806,s*641,471+dz),(2*(58**2-dz**2)**.5,3,4)))
        add('SeatsCarpet','24262c',pad((-942,y,226),(1120,598,39),.22))
    add('SeatsParcel',dark,pad((-2012,0,790),(274,1167,54),.35),
        pad((-1724,0,437),(377,371,138)))

    # Dashboard overhang, instrument nacelle, glove box and knee bolster.
    add('DashShell',leather,pad((-503,0,743),(237,1363,124),.35),
        pad((-518,0,518),(218,1326,105),.28),pad((-527,0,627),(196,1345,193),.24),
        pad((-552,331,738),(213,642,184),.46))
    add('DashSurround',dark,pad((-639,335,738),(35,624,160),.46),
        pad((-614,-355,536),(63,488,122),.26))
    add('DashPanel','4a4b4d',box((-628,0,619),(19,1307,74)))
    add('DashLatch',rubber,pad((-648,-225,559),(20,95,40)))
    add('DashBright',metal,box((-661,-225,563),(10,47,10)))
    for y,z,w,h in [(-142,732,219,68),(-613,620,82,68),(613,620,82,68)]:
        add('DashInlets',rubber,box((-636,y,z),(30,w,h)))
        for dz in [-23,-12,0,12,23]:
            add('DashVanes',light,box((-654,y,z+dz),(8,w-7,4)))
        for t in [-.31,0,.31]:
            add('DashVanes',light,box((-656,y+w*t,z),(9,4,h-4)))
        add('DashBright',metal,box((-661,y,z),(7,20,6)))
    add('DashInlets',rubber,box((-645,-125,618),(27,201,60)),
        box((-645,102,618),(27,210,60)))
    for x in [-199,-169,-139,-109,-79,-49]:
        add('DashVanes',light,box((-664,x,603),(12,21,13)))
    add('DashDisplay','9e7241',box((-662,-124,629),(10,107,11)))
    for y in [-222,-166,-110,-54,37,101,163,543]:
        z=618 if y>0 else 675
        add('DashInlets',rubber,cyl((-613,y,z),(-673,y,z),35,24))
        add('DashVanes',light,cyl((-673,y,z),(-678,y,z),27,24))
        add('DashMarks',ivory,box((-679,y, z+8),(3,3,6)))
    # Instruments face the driver along -X. All markers use the same angular basis.
    def radial(y,z,deg,r):
        return y-r*sin(radians(deg)),z+r*cos(radians(deg))
    for i,(y,z,r) in enumerate([(580,730,48),(466,741,58),(335,744,68),(203,741,58),(89,730,48)]):
        add('DashBezels',rubber,cyl((-616,y,z),(-665,y,z),2*r,56))
        add('DashFaces','292c31',cyl((-665,y,z),(-666,y,z),2*r-10,56))
        add('DashVanes',light,turn(tm.creation.torus(r-4,2,major_sections=48,minor_sections=8),
            (0,1,0),pi/2,(0,0,0)).apply_translation((-666,y,z)))
        marks=60 if i==4 else 32 if i in (2,3) else 16
        for j in range(marks+(i!=4)):
            angle=360*j/marks if i==4 else -120+240*j/marks
            key=j%(5 if i==4 else 4)==0
            t=9 if key else 4
            u,v=radial(y,z,angle,r-10-t/2)
            red=i==2 and j>=27
            add('DashRed' if red else 'DashMarks',vermilion if red else ivory,
                turn(box((-668,u,v),(2,2 if key else 1.35,t)),(1,0,0),radians(angle),(-668,u,v)))
        if i in (2,3):
            # Compact outlined numerals, with the major ticks at 1000 rpm or 40 km/h.
            for j in range(1,8):
                label=str(j if i==2 else 40*j)
                u,v=radial(y,z,-120+30*j,r-23)
                for k,d in enumerate(label):
                    centre=u-5.5*(k-(len(label)-1)/2)
                    for edge in ['abcdef','bc','abdeg','abcdg','bcfg','acdfg','acdefg','abc','abcdefg','abcdfg'][int(d)]:
                        a,b='abcdefg'.index(edge),edge in 'adg'
                        add('DashMarks',ivory,box((-669,centre+[0,-2,-2,0,2,2,0][a],
                            v+[4,2,-2,-4,-2,2,0][a]),(1.4,4.2 if b else 1.3,1.35 if b else 4.2)))
            add('DashReadout','8b6840',box((-669,y,z+(-29 if i==2 else 14)),(3,38,11)))
        angle=[-60,22,-120,-120,71][i]
        key=['DashRed','DashRed','DashRPM','DashSpeed','DashRed'][i]
        add(key,vermilion,cyl((-673,*radial(y,z,angle,-7)),(-673,*radial(y,z,angle,r-11)),3,8))
        if i==4:
            add('DashRed',vermilion,cyl((-672,y,z),(-672,*radial(y,z,-55,22)),3,8))
        add('DashInlets',rubber,cyl((-671,y,z),(-678,y,z),11))

    # Four-spoke wheel, stalks and ignition surround.
    hub=(-811,335,681)
    add('ControlsColumn',rubber,cyl((-606,335,595),hub,88,32))
    def wheel(m):
        return turn(m,(0,1,0),1.22,(0,0,0)).apply_translation(hub)
    add('ControlsRim',dark,wheel(tm.creation.torus(170,17,major_sections=72,minor_sections=14)))
    # Local X points down after the rim is tilted into the dash.
    for s in (-1,1):
        add('ControlsRim',dark,wheel(cyl((-22,s*61,0),(-37,s*166,0),45)),
            wheel(cyl((50,s*60,0),(112,s*128,0),38)))
        add('ControlsColumn',rubber,cyl((-683,335+s*28,630),(-724,335+s*174,664),14),
            pad((-724,335+s*182,666),(38,77,32)))
    add('ControlsPad',leather,wheel(pad((0,0,0),(123,186,76),.48)),
        wheel(pad((-20,0,-15),(71,199,57),.42)))
    add('ControlsColumn',rubber,wheel(box((7,0,-38),(2.5,145,4))))
    add('ControlsEmboss',light,wheel(pad((-24,0,-43),(26,20,5))),
        wheel(box((32,0,-38),(5,42,3))))
    add('ControlsMetal',metal,cyl((-615,468,614),(-664,468,614),46))
    add('ControlsColumn',rubber,cyl((-664,468,614),(-668,468,614),33),box((-669,468,614),(4,22,6)))

    # Six-speed lever with tapered gaiter and console switches.
    add('ControlsTunnel',dark,pad((-1130,0,325),(1140,202,201),.37),
        contour([(291,-783,0,232,192),(401,-766,0,279,197),(504,-708,0,154,181),(554,-653,0,102,154)]))
    add('ControlsPad',leather,pad((-913,0,418),(261,190,45)))
    for x,z in [(-739,527),(-811,476)]:
        for y in [-48,0,48]:
            center=(x,y,z)
            add('ControlsColumn',rubber,turn(box(center,(52,35,20)),(0,1,0),-.62,center))
    add('ControlsWarning','af3022',pad((-746,48,537),(22,23,19)))
    add('ControlsBoot','282b30',contour([(422,-902,0,157,137),(446,-910,0,132,118),
        (453,-915,0,116,97),(467,-925,0,127,104),(473,-929,0,98,89),
        (501,-934,0,65,76),(514,-936,0,68,66),(553,-945,0,37,37)],.78))
    add('ControlsMetal',metal,cyl((-942,0,534),(-957,0,580),26,24),cyl((-956,0,605),(-956,0,613),49,32))
    add('ControlsKnob',dark,pad((-956,0,574),(68,64,72),.75),
        box((-956,0,615),(3,30,3)),*[box((-956,y,615),(19,3,3)) for y in (-14,0,14)],
        cyl((-1338,49,422),(-1051,55,475),34,24))
    add('ControlsMetal',metal,cyl((-1059,55,474),(-1042,55,477),22))
    for y,w,h in [(493,68,84),(374,68,78),(253,42,133)]:
        c=(-467,y,330)
        add('ControlsColumn',rubber,cyl((-422,y,249),c,23),
            turn(pad(c,(24,w,h),.28),(0,1,0),.25,c))
        for d in [-.27,0,.27]:
            add('ControlsEmboss',light,box((-478-.25*d*h,y,330+d*h),(6,w-9,5)))

    # Display carpet and toe boards close the visual gap behind the pedals.
    add('Footwell','23272b',pad((-1180,0,234),(1520,1280,37),.18),
        pad((-388,0,396),(62,1190,320),.24))
    for sign in (-1,1):
        add('Footwell','23272b',pad((-578,sign*630,400),(469,86,352),.34))
        add('FloorMats','171c20',pad((-704,sign*351,258),(416,424,15),.27))
    names=set()
    for (name,colour),meshes in parts.items():
        assert name not in names and meshes and all(np.isfinite(m.vertices).all() for m in meshes)
        names.add(name)
        proxy('Cabin',name,colour,meshes,'Handbook-informed silhouette. Estimated location and size, display only.')
    assert {'DashRPM','DashSpeed','SeatsLeather','ControlsRim','CardsLeather'}<=names
