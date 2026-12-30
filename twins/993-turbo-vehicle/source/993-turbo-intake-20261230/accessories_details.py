"""PET 301-00, 403-02, 403-04 and 813-20. Display geometry in mm, see accessories_details.md."""
from math import cos, sin, pi
import numpy as np
import trimesh as tm
from fittings import bolt, nut, ring, stud, orient
from systems import box, cyl, tube

X=(1,0,0)
Z=(0,0,1)
DOWN=(0,0,-1)
STEEL='b8c8d3'
YELLOW='d3ae6b'


def banjo(p, axis, d, length):
    """Hollow bolt with four radial windows and a blind end under a hex head.

    The photo establishes the hollow profile and two visible side openings.
    The other side, bore sizes and unthreaded band are schematic.
    """
    # Sweep inner and outer walls on matching stations around the shaft.
    # Skip window panels. Join the two skins at the four openings.
    n=48
    vertices=[]
    faces=[]
    def quad(a,b,c,e):
        faces.extend([(a,b,c),(a,c,e)])
    for i in range(n):
        a=2*pi*i/n
        dist=min(i%12,12-i%12)
        h=.18*d*np.sqrt(max(0,1-(dist/3)**2)) if dist<3 else .025*d
        for r in (.30*d,.47*d):
            vertices.extend([(r*cos(a),r*sin(a),z) for z in (0,.51*d-h,.51*d+h,d)])
    for i in range(n):
        a=8*i
        b=8*((i+1)%n)
        window=(i+3)%12<6
        for j in (0,1,2):
            if j==1 and window:
                quad(a+1,a+5,b+5,b+1)
                quad(a+2,b+2,b+6,a+6)
            else:
                quad(a+j,a+j+1,b+j+1,b+j)
                quad(a+4+j,b+4+j,b+5+j,a+5+j)
        if i%12==9:
            quad(a+1,a+2,a+6,a+5)
        if i%12==3:
            quad(a+1,a+5,a+6,a+2)
        quad(a,b,b+4,a+4)
        quad(a+3,a+7,b+7,b+3)
    body=tm.Trimesh(vertices=vertices,faces=faces)
    assert body.is_volume and body.euler_number==-8
    head=tm.creation.cylinder(.87*d,.45*d,sections=6).apply_translation([0,0,-.225*d])
    end=ring((0,0,(length+d)/2),Z,.6*d,d,length-d)
    return orient(tm.util.concatenate([head,body,end]),p,axis)


# Rear portions use the engine display frame. Vehicle points live in an independent
# rack frame. The two open boundaries have no known relative transform.
lines=[
 ('AssistIntake','702-09 / 21 · tandem intake','Reservoir','M16 pump eye',17,
  [(295,-537,211),(331,-537,211),(331,-466,211),(267,-439,202),(267,-378,171),(267,-341,171)]),
 ('AssistServoSupply','702-09 / 16 · assist pressure','M12 pump eye','Valve 23',10,
  [(231,-338,174),(231,-409,174),(250,-448,240),(294,-465,244)]),
 ('AssistServoReturn','702-09 / 20 · assist return','Valve 23','Reservoir',9,
  [(294,-477,244),(241,-477,244),(201,-456,221),(201,-485,221)]),
 ('AssistPressure','403-02 / 4 · steering pressure','M14 pump eye','To line 5',13,
  [(299,-327,143),(299,-327,166),(318,-370,210),(381,-395,225),(468,-395,225)]),
 ('AssistReturn','403-02 / 1 and 10 · steering return','From line 10','Reservoir',14,
  [(468,-426,225),(350,-426,225),(278,-414,223),(221,-409,206),(221,-461,206),(233,-485,221)]),
 ('RackPressure','403-02 / 7 · rack pressure','From line 5','Pressure eye',10,
  [(-159,-28,38),(-99,-28,38),(-84,-44,22),(-22,-44,6),(-22,-11,6)]),
 ('RackReturn','403-02 / 6 · rack return','Return eye','To line 10',12,
  [(25.6,-10,14.8),(25.6,-72,14.8),(-70,-72,14),(-80,-55,6),(-159,-55,6)])]


def path(points):
    # Round the illustrated bends without inferring a physical bend radius.
    v=np.array(points,float)
    out=[v[0]]
    for a,b,c in zip(v,v[1:],v[2:]):
        p=b+.39*(a-b)
        q=b+.39*(c-b)
        out.extend((1-t)**2*p+2*t*(1-t)*b+t*t*q for t in np.linspace(0,1,6))
    out.append(v[-1])
    return np.array(out)


def routes():
    return [dict(mesh=mesh,name=label,nominal_mm=None,
                 model_mm=round(float(np.linalg.norm(np.diff(path(points),axis=0),axis=1).sum()),2),
                 start=start,end=end,
                 note=('Separate LHD rack study. ' if mesh.startswith('Rack') else 'Engine bay study. ')+
                      'Estimated centreline between illustrated ends only. Chassis span unknown.')
            for mesh,label,start,end,_,points in lines]


def hosts():
    centres=[]
    for mesh,_,_,_,diameter,points in lines:
        kind='Vehicle' if mesh.startswith('Rack') else 'Assist'
        arc=path(points)
        # A 2 mm sample screen only rejects gross crossings of the displayed runs.
        samples=np.vstack([np.linspace(p,q,1+int(np.ceil(np.linalg.norm(q-p)/2)))
                           for p,q in zip(arc,arc[1:])])
        for frame,other,width in centres:
            if frame==kind:
                distances=np.linalg.norm(samples[:,None]-other,axis=2)
                assert distances.min()>(diameter+width)/2,mesh
        centres.append((kind,samples,diameter))
        colour='a98057' if 'Pressure' in mesh or mesh=='AssistServoSupply' else '418689'
        yield kind,mesh,colour,tube(arc,diameter,12)
    # 403-04 unnumbered support. Use the four external pads as candidates only.
    ears=[]
    for y,z in [(281,158),(373,158),(281,104),(373,104)]:
        ears.extend([ring((225,-y,z),X,6.6,16,28),
                     box((218,-(y+np.sign(327-y)*8),z),(14,9,11))])
    yield 'Assist','PumpSupportBridge','82a5ad',ears
    yield 'Assist','AssistValve','879fad',[
        box((314,-477,244),(40,36,23)),cyl((334,-477,244),(342,-477,244),16,6),
        cyl((309,-459,244),(309,-419,244),10),
        cyl((326,-459,244),(326,-419,244),10)]
    # PET 403-02 pressure line 7 and return 6 use different seat axes.
    # Display clearances only. Use the nominal M12 axis through the section.
    bores=[cyl(p-17*a,p+2*a,12.4,32) for p,a in rack]
    ports=[tm.boolean.difference([body,*bores],engine='manifold')
           for body in (cyl((-125,0,-22),(94,0,-22),25),box((0,0,-16),(74,37,25)))]
    for p,axis in rack:
        ports.extend([ring(p-8*axis,axis,12,25,16),ring(p+6*axis,axis,12.2,22,9)])
    yield 'Vehicle','RackPorts','889ca7',ports
    yield 'Vehicle','VehicleCouplings','b2bfcd',[
        cyl((-210,y,z),(-158,y,z),d) for y,z,d in [(-28,38,10),(-55,6,12)]]+[
        cyl((-166,y,z),(-151,y,z),d,6) for y,z,d in [(-28,38,16),(-55,6,18)]]


rack=[(np.array([-22.,0,0]),np.array(Z)),(np.array([22.,0,10]),np.array([.6,0,.8]))]


def apply(place):
    # Reuse the nine axes of the earlier cover fastener markers.
    place('1849 1850','PressureRing','Clutch cover · M8 × 40',
          [bolt((287,126*cos(2*pi*i/9),126*sin(2*pi*i/9)),(-1,0,0),8,40,'pan')
           for i in range(9)],
          'Nine screws toward flywheel. The cover face and 252 mm pitch circle follow the display. Uncut holes and generic drive.',color=YELLOW)

    # The M14 pressure connector appears on both steering plates.
    # Two upper bosses and the end face follow the current pump envelope.
    for rows,sealrows,label,face,axis,d,length,od,notes in [
        ('1924 1925 1966 1967','1923 1968','Steering pressure',(292,-327,131),(-1,0,0),14,28,18,
         'One joint on two plates. M14 corroborated for N0210747. 28 mm length and end face assumed.'),
        ('1961 1962','1963','Small upper port',(231,-327,168),DOWN,12,24,15.5,
         'M12 × 24 per matching 403-02 part numbers. Pump housing top seat assumed.'),
        ('1964','1965','Large upper port',(267,-327,163),DOWN,16,28,20,
         'M16 nominal. Length 28 mm and reservoir connection assumed.')]:
        seat=np.array(face)-np.array(axis)*d
        place(rows,'HydraulicPump',label+' · hollow bolt',[banjo(seat,axis,d,length)],
              notes+' Passage sizes and clocking illustrative.',color=STEEL)
        place(sealrows,'HydraulicPump',label+' · seal pair',
              [ring(seat+np.array(axis)*v,axis,d,od,1.5) for v in (.75,d-.75)],
              notes+' Assumed 1.5 mm seal thickness. Seating faces and eye geometry unverified.',color=YELLOW)

    place('1935 1936','RackPorts','Rack · M12 × 24 hollow bolts',
          [banjo(p+12*a,-a,12,24) for p,a in rack],
          'One per local rack seat per PET. Position, inclination and clocking estimated.',state='vehicle')
    place('1937','RackPorts','Rack · D12 × 16 seals',
          [ring(p+v*a,a,12,16,1.5) for p,a in rack for v in (.75,11.25)],
          'One on each side of each eye. Thickness 1.5 mm and seat locations estimated.',state='vehicle',color=YELLOW)
    clip=tm.util.concatenate([orient(tm.creation.annulus(7,8,height=7,sections=12),(403,-426,225),X),box((403,-426,234),(7,8,4))])
    place('1940','AssistReturn','Steering return · hose clip',[clip],
          'One at rear joint 1–10. PET draws a second at the front but lists only one. Width and diameter estimated.')

    # 403-04 lists the support screws without numbered leaders.
    for rows,label,length,head,sites in [
        ('1951 1952','Combination screw',35,'flange',[(281,158)]),
        ('1953','Hex bolt',45,'hex',[(373,158)]),
        ('1954','Socket pair',45,'socket',[(281,104),(373,104)])]:
        place(rows,'PumpSupportBridge',f'Pump support · {label} M6 × {length}',
              [bolt((239,-y,z),(-1,0,0),6,length,head) for y,z in sites],
              'Unnumbered support screws. Four proposed seats only. Orientation, hole assignment and grip unknown.')

    # Isolator groove straddles the reservoir support shelf at z=197.
    points=[(192,-585),(224,-585),(203,-489)]
    place('1958','AssistReservoir','Reservoir · grooved isolators',
          [tm.util.concatenate([ring((x,y,197),Z,9,13,9),
                                ring((x,y,191),Z,9,17,3),ring((x,y,203),Z,9,17,3)]) for x,y in points],
          'Three grooved mounts. Dimensions, shelf plane and orientation estimated around M6 sleeves. No holes or preload.',color='354456')
    place('1959','AssistReservoir','Reservoir · M6 sleeve nuts',
          [tm.util.concatenate([ring((x,y,197),Z,6,9,15),ring((x,y,205),Z,6,15,1),
                                nut((x,y,207.9),Z,6)]) for x,y in points],
          'M6 per PET pages 127 and 249. Sleeve silhouette follows 403-04. Length and isolator compression unknown.')
    place('1960','AssistReservoir','Reservoir tab · M6 nut',[nut((286,-541.9,269),(0,-1,0),6)],
          'Item 7 at the side lug. Offset cap and lug follow 99331402030 photo. Tab axis and support stud are estimates.')

    for key,l,points in [('2127',15,[(-321,-36),(-321,36),(-297,36)]),('2128',40,[(-297,-36)])]:
        place(key,'ACSupport',f'Lower A/C bracket · BM6 × {l}',
              [stud((x,y,-89),DOWN,6,l) for x,y in points],
              'Nominal projection below the foot. PET depicts only two short stud leaders. Third stud, long-stud corner and pad dimensions inferred.')

    place('2131','ACBody','A/C tensioner · M8 × 55',
          [bolt((-169.5,-313,152),(-1,0,0),8,55)],
          'Assumed horizontal adjuster axis in the display base plate. Revision and slot require inspection.')
    place('2132 2133','ACBody','A/C tensioner · M8 nut',[nut((-215,-313,152),X,8)],
          'One alternative M8 nut on the assumed adjuster axis. No machined plate slot.')

    # The sides of the simplified compressor casting omit the four mounting ears.
    # Show the two long sides as a slightly spread stack about the plate edges.
    points=[(-294,-323.5,125),(-182,-323.5,125),(-182,-196.5,125),(-294,-196.5,85)]
    for key,subset in [('2135',points[:3]),('2138',points[3:])]:
        length=subset[0][2]
        place(key,'ACBody',f'Compressor plate · M8 × {length}',
              [bolt((x,y,136+l),DOWN,8,l) for x,y,l in subset],
              'Display axes spread outside compressor barrel. Mounting ears, supports, grip and short bolt corner unverified.')
    place('2136 2137','ACBody','A/C plate · 8.4 × 17 × 3.1 washers',
          [ring((x,y,136+l-1.55),Z,8.4,17,3.1) for x,y,l in points],
          'Four washers total. Assumed one per vertical bolt. PET also shows item 9 at the brace. Distribution unresolved.')
    place('2139','ACBody','Compressor plate · M8 captive nuts',
          [_square_nut(x,y) for x,y,l in points],
          'Four square nut silhouettes underneath display plate. Confirm shape, retaining slots and assembly order.')
    place('2141','ACSupport','Strut tab · M8 × 14',[bolt((-274,-172,131),DOWN,8,14)],
          'Approximate support elbow only. Tab and mating thread absent.')
    place('2143','ACSupport','Angle · locking M8 × 40',
          [bolt((-258,-255,128),(-1,0,0),8,40,'pan')],
          'Side fastener on the display support block. Angle geometry, grip and locking treatment unknown.')
    for key,label,make in [
        ('2144','6.4 washers',lambda y:ring((-275,y,147.8),Z,6.4,12,1.6)),
        ('2145','BM6 × 20 studs',lambda y:stud((-275,y,137),Z,6,20)),
        ('2146','M6 lock nuts',lambda y:nut((-275,y,151),Z,6))]:
        place(key,'ACSupport','A/C angle · '+label,[make(y) for y in (-280,-225)],
              'Pair on support block top. Angle seat and stud embedment assumed. Washer OD 12 and thickness 1.6 estimated. Locking insert omitted.')


def _square_nut(x,y):
    # Square perimeter on the PET captive nut. Keep the bore cylindrical.
    m=ring((0,0,0),Z,8,14,7)
    v=m.vertices.copy()
    outer=np.linalg.norm(v[:,:2],axis=1)>6
    v[outer,:2]*=7/np.abs(v[outer,:2]).max(axis=1)[:,None]
    m.vertices=v
    return m.apply_translation([x,y,143.5])
