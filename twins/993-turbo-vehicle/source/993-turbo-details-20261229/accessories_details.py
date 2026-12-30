"""PET 301-00, 403-02, 403-04 and 813-20. Display geometry in mm, see accessories_details.md."""
from math import cos, sin, pi
import numpy as np
import trimesh as tm
from fittings import bolt, nut, ring, stud, orient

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


def apply(place):
    # Same nine axes as accessories.CoverFasteners. Replace those dummy heads.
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

    place('1935 1936','HydraulicPump','Rack · M12 × 24 hollow bolts',
          [banjo((x,0,-12),Z,12,24) for x in (-15,15)],
          'Two separate rack ports. No steering rack datum. Hollow profile schematic.',state='loose')
    place('1937','HydraulicPump','Rack · D12 × 16 seals',
          [ring((x,y,0),Z,12,16,1.5) for x in (-10,10) for y in (-10,10)],
          'Two per rack banjo. 1.5 mm thickness assumed. Rack is outside the engine model.',state='loose',color=YELLOW)
    # PET p251, item 11. Graphic scale only. No hose position or nominal dimensions.
    symbol=tm.util.concatenate([ring((0,0,0),Z,18,20,5),
        tm.creation.box((6,3,5.5)).apply_translation([0,10,0])])
    place('1940','AssistReservoir','Steering return · clip symbol',[symbol],
          'Size unknown, symbol only, one vs two unresolved. PET lists one and draws two. No fitted count.',state='loose')

    # Unnumbered support hardware has no leader on 403-04.
    for rows,label,length,head,xs in [
        ('1951 1952','Combination screw',35,'flange',[0]),
        ('1953','Hex bolt',45,'hex',[0]),
        ('1954','Socket pair',45,'socket',[-8,8])]:
        place(rows,'HydraulicPump',f'Pump support · {label} M6 × {length}',
              [bolt((x,0,-length/2),Z,6,length,head) for x in xs],
              'Support fastener without a PET leader. Hole assignment, socket profile and grip unknown.',state='loose')

    # Isolator groove straddles the reservoir support shelf at z=197.
    points=[(192,-375),(224,-375),(203,-279)]
    place('1958','AssistReservoir','Reservoir · grooved isolators',
          [tm.util.concatenate([ring((x,y,197),Z,9,13,9),
                                ring((x,y,191),Z,9,17,3),ring((x,y,203),Z,9,17,3)]) for x,y in points],
          'Three grooved mounts. Dimensions, shelf plane and orientation estimated around M6 sleeves. No holes or preload.',color='354456')
    place('1959','AssistReservoir','Reservoir · M6 sleeve nuts',
          [tm.util.concatenate([ring((x,y,197),Z,6,9,15),ring((x,y,205),Z,6,15,1),
                                nut((x,y,207.9),Z,6)]) for x,y in points],
          'M6 per PET pages 127 and 249. Sleeve silhouette follows 403-04. Length and isolator compression unknown.')
    place('1960','AssistReservoir','Reservoir tab · M6 nut',[nut((286,-331.9,269),(0,-1,0),6)],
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
