"""Engine-local display components. No surface defines an installed interface."""
from math import pi, sin, cos, radians
from collections import defaultdict
import numpy as np
import trimesh as tm
from engine import cylinders, events, rod, r

deck=r+rod+31.8-77.27
axis=327.
seat_y=210.  # Display only. See clearance.py for sensitivity to the assumed head depth.
cam_centres={'CamL':[0,axis,-5],'CamR':[0,-axis,-5]}
valves={'intake':(49.,110.1,25.5),'exhaust':(42.5,108.9,-30.25)}
flow={
    'suction':[['tank','inlet'],['inlet','pressure']],
    'pressure':[['pressure','engine_filter'],['engine_filter','main'],['main','crank'],['crank','intermediate'],['main','tensioner_L'],['main','tensioner_R'],
                ['cam_L','lash_L'],['cam_R','lash_R'],
                ['main','cam_L'],['main','cam_R'],['cam_L','bearing_L'],['cam_R','bearing_R']],
    'jets':[['main','jets'],['jets','sump']],
    'drain':[['crank','sump'],['intermediate','sump'],['tensioner_L','sump'],['tensioner_R','sump'],
             ['lash_L','sump'],['lash_R','sump'],['cam_L','sump'],['cam_R','sump'],
             ['bearing_L','pot_L'],['bearing_R','pot_R'],['pot_L','aux'],['pot_R','aux'],['aux','sump']],
    'return':[['sump','scavenge'],['scavenge','return_filter'],['return_filter','thermostat']],
    'bypass':[['thermostat','tank']],
    'cooling':[['thermostat','front_cooler'],['front_cooler','return_block'],['return_block','tank']],
    'relief':[['pressure','inlet']], 'safety':[['pressure','sump']]
}
oil=dict(edges=flow,reference_C=dict(opening=83,fan=110),reference_bar=dict(jets=3,relief=5.3,safety=9),
         capacities_L=dict(total_approx=11.5,drain_approx=9),measured_pressure_curve=None,
         measured_flow_L_min=None,duct_sections=None,installed_coordinates=None)
air_path=[['air_cleaner','meter'],['meter','split'],['collector','throttle'],['throttle','manifold']]
for bank,start in [('L',1),('R',4)]:
    air_path.extend([['split','compressor_'+bank],['compressor_'+bank,'core_'+bank],
                     ['core_'+bank,'collector'],['turbine_'+bank,'catalyst_'+bank]])
    for cyl_id in range(start,start+3):
        air_path.extend([['manifold','cylinder_'+str(cyl_id)],['cylinder_'+str(cyl_id),'turbine_'+bank]])
model=dict(air_and_exhaust=air_path,verified_interfaces_mm=None,
    evidence=dict(factory='PET identities and system topology. See sources.json for part references.',
        family='Chain plane separation, cam journal, intake valve, stud pitch and projection.',
        GT2='Valve angles only. Signed about the outward axis for display.',
        replacement='Exhaust valve, compressor wheel, two inferred cooler cores and case deck calculation.',
        illustration='All coordinates, lobes, passages, surfaces and routes except dimensions explicitly attributed in README.md.'),
    cam_centres_display_mm=cam_centres,cam_ratio=-.5,cam_planes_separation_proxy_mm=54.8,
    case_deck_proxy_mm=deck,valve_seat_display_mm=seat_y,measured_valve_seat_mm=None,stud_pitch_proxy_mm=90,head_valve_proxies_mm_deg=valves,
    cams_verified_lift=None,cam_axis_survey=None,cam_clocking_survey=None,
    compressor_replacement_mm=[40.5,60.5],turbine_service_mm=[54.96,48.97],
    intercooler_core_replacement_mm=[260,270,60],core_count_inferred=2,
    cooler_pose_measured=None,installed_turbo_axes=None,turbo_shaft_speed=None,oil=oil)

def cyl(a,b,d,n=20):
    return tm.creation.cylinder(radius=d/2,segment=[a,b],sections=n)
def box(at,d):
    return tm.creation.box(d).apply_translation(at)
def tube(points,d,n=14):
    # Round elbows without implying a bend radius.
    return [cyl(a,b,d,n) for a,b in zip(points,points[1:])]+[
        tm.creation.icosphere(subdivisions=1,radius=d/2).apply_translation(p) for p in points[1:-1]]
def loft(a,b,da,db):
    return tm.util.concatenate([box(a,da),box(b,db)]).convex_hull
def washer(x,y,z,inner,outer,w):
    return tm.creation.annulus(inner,outer,height=w,sections=36,
        segment=[[x-w/2,y,z],[x+w/2,y,z]])

def deck_plate(x,s):
    # Four radial loops around a true circular opening in a rectangular seat.
    vertices=[]; faces=[]
    for y,outer in [(deck,False),(deck,True),(deck-13,True),(deck-13,False)]:
        for j in range(64):
            a=j*pi/32
            R=min(59/max(abs(cos(a)),1e-8),65/max(abs(sin(a)),1e-8)) if outer else 53.5
            vertices.append([x+R*cos(a),s*y,R*sin(a)])
    for k in range(4):
        for j in range(64):
            a,b=k*64,(k+1)%4*64
            u=(j+1)%64
            faces.extend([[a+j,a+u,b+j],[b+j,a+u,b+u]])
    m=tm.Trimesh(vertices,faces)
    if m.volume<0:m.invert()
    assert m.is_volume
    return m

motion={}
def transforms(phase):
    """Affine transforms in YZ. Rigid valve motion, axial coil compression and rocker aim."""
    import calibration
    for group,info in motion.items():
        kind,key,fire,u,base,pivot,tip=info
        h=float(calibration.lift((phase-fire)%720,key,calibration.peaks[key]))
        if kind=='Valve':
            m=np.eye(2);t=-h*u
        elif kind=='Spring':
            m=np.eye(2)-h/40*np.outer(u,u);t=base-m@base
        else:
            d=tip-pivot;end=d-h*u
            a=np.arctan2(end[1],end[0])-np.arctan2(d[1],d[0])
            m=np.array([[cos(a),-sin(a)],[sin(a),cos(a)]])
            t=pivot-m@pivot
        yield group,[*m.flatten(),*t]

def shapes():
    parts=defaultdict(list)
    def add(group,name,rgb,*meshes):
        parts[group,name,rgb].extend(meshes)
    steel='bdcdd5'; dark='475969'; alloy='90a8b5'; bronze='e3a55d'
    for s,bank in [(1,'L'),(-1,'R')]:
        case='Case'+bank
        bankc=[c for c in cylinders if c['side']==s]
        mid=bankc[1]['x']
        drive=mid-213.5 if s>0 else mid-209.3
        cam='Cam'+bank
        # Split shell, perimeter flange, sump, seven main webs and end hoops.
        add(case,'Shell'+bank,alloy,
            loft((mid,s*53,88),(mid,s*53,65),(370,92,4),(397,130,6)),
            loft((mid,s*52,-141),(mid,s*52,-67),(355,84,6),(397,127,5)),
            box((mid,s*5,93),(390,10,10)),box((mid,s*5,-144),(370,10,8)))
        for x in np.arange(mid-177,mid+178,59):
            add(case,'Ribs'+bank,steel,box((x,s*55,88),(6,97,8)),box((x,s*58,-119),(6,94,23)))
        for x in np.arange(mid-177,mid+178,118):
            add(case,'Ribs'+bank,steel,box((x,s*112,0),(6,16,135)))
        for dx in (-1,1):
            x=mid+dx*187
            add(case,'Shell'+bank,alloy,box((x,s*86,0),(19,45,134)))
            for j in range(-2,3):
                add(case,'Ribs'+bank,steel,box((x,s*91,j*25),(23,41,4)))
        for i in range(-3,4):
            x=mid+56*i
            add(case,'Ribs'+bank,steel,cyl((x,s*16,90),(x,s*16,101),13,6),
                cyl((x,s*16,-141),(x,s*16,-152),13,6))
        for c in bankc:
            x=c['x']
            add(case,'Seats'+bank,'7993a3',deck_plate(x,s))
            for dx in (-45,45):
                for z in (-45,45):
                    add('Fasteners'+bank,'Studs'+bank,steel,cyl((x+dx,s*deck,z),(x+dx,s*(deck+130.2),z),10,12),
                        cyl((x+dx,s*241,z),(x+dx,s*252,z),16,6))
            # Upper half of the barrel complements the earlier cut surface.
            profile=[(50,82.5),(53.5,82.5),(53.5,deck),(57.5,deck),(57.5,deck+4),(53.5,deck+4),(53.5,197),(50,197),(50,82.5)]
            for y in [None,*np.arange(deck+7,195.3,5.5)]:
                p=profile if y is None else [(53,y),(58,y),(58,y+1.7),(53,y+1.7),(53,y)]
                m=tm.creation.revolve(p,sections=28,angle=pi)
                m.apply_transform(tm.transformations.rotation_matrix(pi/2,[1,0,0]))
                if s>0:m.apply_transform(tm.transformations.rotation_matrix(pi,[0,0,1]))
                add('Barrels','CylinderFins','587689',m.apply_translation((x,0,0)))
            # Six individual heads and fin stacks with exposed registers.
            add('Heads','Casting',alloy,loft((x,s*201,0),(x,s*274,0),(100,8,97),(108,8,115)),
                cyl((x,s*197,0),(x,s*203,0),106,40))
            for j in range(11):
                y=206+j*6.5
                add('Heads','Fins','aec5ce',box((x,s*y,0),(115,2.1,126-abs(j-5)*2)))
            for z in (-1,1):
                add('Heads','PortFaces',steel,cyl((x,s*241,z*48),(x,s*241,z*83),52,24))
            add('Valves','Ignition','f4eee0',cyl((x+36,s*222,6),(x+43,s*302,16),14,12))
            for name,(dia,length,alpha) in valves.items():
                sign=1 if name=='intake' else -1
                u=np.array([0,s*cos(radians(alpha)),sin(radians(alpha))])
                seat=np.array([x,s*seat_y,sign*23.5])
                tip=seat+u*length
                code=name[0].upper()+str(c['id'])
                pivot=np.array([x,s*315,sign*58-5])
                for kind in ('Valve','Spring','Follower'):
                    motion[kind+code]=(kind,name,c['fire'],u[1:],(seat+65*u)[1:],pivot[1:],tip[1:])
                add('Valve'+code,'ValveHead'+code,'69d6c2' if sign>0 else 'e18d65',
                    cyl(seat,seat+4*u,dia,36),cyl(seat+4*u,tip,8),cyl(tip-3*u,tip,26))
                add('Valves','Retainers',steel,cyl(seat+29*u,seat+63*u,13))
                # Spring, rocker pivot, lever and lash adjuster are visual references.
                cross=np.cross(u,[1,0,0])
                coil=[seat+u*(65+j*.5)+12*(cos(j*pi/8)*np.array([1,0,0])+sin(j*pi/8)*cross) for j in range(81)]
                add('Spring'+code,'Coil'+code,dark,*[cyl(a,b,3.3,7) for a,b in zip(coil,coil[1:])])
                add('Follower'+code,'Rocker'+code,'a5b4bf',cyl((x-15,*pivot[1:]),(x+15,*pivot[1:]),19),
                    *tube([tip,pivot,(x+sign*16,s*327,sign*27-5)],12),cyl(tip-2*u,tip+10*u,16))
                # Lobe nose reaches the rocker side at the midpoint of its 1 mm window.
                phi=sign*pi/2+radians((c['fire']+sum(events[name])/2)/2)
                pos=x+sign*16
                add(cam,'Lobes'+bank,bronze,tm.util.concatenate([
                    cyl((pos-8,0,0),(pos+8,0,0),33,32),
                    cyl((pos-8,17*cos(phi),17*sin(phi)),(pos+8,17*cos(phi),17*sin(phi)),14,24)]).convex_hull)
        add(cam,'Shaft'+bank,steel,cyl((drive-9,0,0),(mid+184,0,0),24,32))
        for dx in (-177,-59,59,177):
            x=mid+dx
            add(cam,'Journals'+bank,steel,cyl((x-9,0,0),(x+9,0,0),48.934,36))
            add('Carriers','BearingCaps','77919e',washer(x,s*axis,-5,24.5,34,16),
                box((x,s*296,-5),(14,37,99)))
        add('Shields','CamHeatPlates','9facb0',box((mid,s*314,-122),(370,84,2)))
        add('Carriers','Housings',dark,box((mid,s*282,-5),(366,12,105)))
        for z in (-1,1):
            add('Covers','Rails',alloy,box((mid,s*314,z*91-5),(370,82,8)),
                box((mid,s*314,z*98-5),(353,62,7)))
            for dy in (-19,0,19):
                add('Covers','LidFins',steel,box((mid,s*314+dy,z*104-5),(338,4,6)))
            for dx in (-162,-103,-45,45,103,162):
                add('Covers','Bolts',steel,cyl((mid+dx,s*338,z*95-5),(mid+dx,s*338,z*102-5),12,6))
        add(cam,'Sprocket'+bank,'b8c8cc',washer(drive,0,0,28,47,14))
        for j in range(6):
            a=j*pi/3
            add(cam,'Spokes'+bank,dark,cyl((drive,0,0),(drive,31*cos(a),31*sin(a)),8,10))
        add('Chains','Drive',dark,washer(drive,0,-103,13,40,14))
        for z in (-1,1):
            for j in range(1,28):
                f=j/28
                y=f*s*axis;h=-103+z*40+f*(98+z*7)
                add('Chains','Pins',steel,cyl((drive-10,y,h),(drive+10,y,h),8,8))
            for dx in (-5,5):
                add('Chains','Duplex','c1a072',cyl((drive+dx,0,-103+z*40),(drive+dx,s*axis,-5+z*47),7,10))
    for x in range(-177,178,59):
        add('Main','Saddles','879dab',washer(x,0,0,30,74,13))
    add('Main','Intermediate',steel,cyl((-253,0,-103),(153,0,-103),25),
        washer(-201,0,0,16,39,16),washer(-201,0,-103,13,64,16),washer(204,0,0,46,99,12))
    charge(add)
    lubrication(add)
    for (group,name,color),meshes in parts.items():
        yield group,name,color,meshes

def charge(add):
    steel='c6d4dc'; hot='ab6748'; cold='68bdbd'; rubber='314454'
    for s,bank in [(1,'L'),(-1,'R')]:
        y=442*s; z=-116
        # Twin volutes, common bearing and internal wheels shown separately.
        for x,sign,diam,tip,colour in [(-28,1,60.5,40.5,steel),(-133,-1,54.96,48.97,hot)]:
            section=('Compressor' if sign==1 else 'Turbine')+bank
            add('K16',section,colour,washer(x,y,z,32,68,39),washer(x+sign*32,y,z,25,41,32),
                washer(x+sign*59,y,z,23,30,32),washer(x+sign*74,y,z,23,37,6))
            scroll=[]
            for j in range(29):
                a=j*pi/14
                radius=45+12*j/28
                scroll.append((x,y+s*radius*sin(a),z+sign*radius*cos(a)))
            for j in range(28):
                add('K16',section,colour,cyl(scroll[j],scroll[j+1],26+j*.83,18))
            add('Rotors',section+'Wheel',colour,
                cyl((x-sign*12,y,z),(x-sign*10,y,z),diam,42),
                cyl((x-sign*10,y,z),(x+sign*15,y,z),12,16))
            for j in range(12):
                t=j*pi/6;v=t+.37
                h=5 if j%2 and sign==1 else 14
                blade=tm.convex.convex_hull(np.array([[x+sign*a,y+q*cos(b),z+q*sin(b)]
                    for a,R,B in [(-10,diam/2,t),(h,tip/2,v)] for b in [B,B+.055] for q in [6,R]]))
                add('Rotors',section+'Wheel',colour,blade)
        add('Rotors','CommonShaft'+bank,steel,cyl((-164,y,z),(2,y,z),6))
        add('K16','BearingHousings'+bank,'53616e',cyl((-113,y,z),(-48,y,z),58),
            washer(-103,y,z,13,39,12),washer(-58,y,z,13,39,12))
        add('K16','Wastegates'+bank,'c5a672',cyl((-50,y+s*71,z+43),(23,y+s*71,z+43),41),
            cyl((-146,y+s*71,z+43),(-50,y+s*71,z+43),7),cyl((-146,y+s*71,z+43),(-146,y+s*54,z+15),9))
        add('Exhaust','Headers','a16d55',
            *tube([(-133,y,z-48),(-133,y,-211),(-119,s*350,-218),(-95,s*250,-197)],43))
        for c in cylinders:
            if c['side']!=s:continue
            x=c['x']
            add('Exhaust','Headers','a16d55',*tube([(x,241*s,-79),(x,241*s,-131),
                (.72*x-28,s*250,-167),(-95,250*s,-197)],34))
            add('Induction','Runners','729596',*tube([(x,241*s,79),(x,241*s,128),
                (x,s*212,169),(x,s*133,185)],43))
        add('Exhaust','Collectors','8a8480',cyl((-139,s*250,-196),(109,s*250,-196),79,28))
        # The right inlet is also the context for the separate M150 port section.
        inlet=cyl((-255,y,z),(-210,y,z),55,28)
        if s<0:
            inlet=tm.boolean.difference([inlet,cyl((-232,y,-101),(-232,y,-78),18.4,32)],engine='manifold')
        add('Exhaust','Catalysts','867665',inlet,cyl((-327,y,z),(-255,y,z),99,32))
        add('Induction','Manifold',rubber,cyl((-171,132*s,185),(173,132*s,185),76,32),
            *tube([(112,132*s,185),(151,81*s,190),(151,0,199)],62))
        add('Induction','FreshAir','577389',*tube([(49,y,z),(135,y,z),(212,s*431,58),
            (318 if s<0 else 245,s*391,111),(335 if s<0 else 245,s*240,111),(265,s*97,140),(253,0,150)],54))
        # A single saddle with two laterally fed matrices and a central outlet.
        add('Cooler','Matrix','496a7c',box((33,s*170,338),(270,260,60)))
        for i in range(36):
            x=-97+i*7.43
            add('Cooler','Channels',steel,box((x,s*170,338),(2.4,260,62)))
        for x in (-100,166):
            add('Cooler','Endplates','9bb5c1',box((x,s*170,338),(6,260,68)))
        add('Cooler','Tanks','8faab6',
            loft((33,s*300,338),(10,357*s,317),(264,4,60),(70,20,66)),
            cyl((10,s*354,319),(10,s*354,278),64),cyl((10,s*354,287),(10,s*354,295),71))
        add('Charge','Risers'+bank,cold,*tube([(-28,y,-59),(-28,y,74),(-10,420*s,196),(10,s*354,278)],50))
        for x,v,h,d in [(-28,y,-25,55),(10,354*s,271,62)]:
            add('Charge','Clamps'+bank,steel,cyl((x,v,h),(x,v,h+10),d))
        add('Cooler','Guide',rubber,box((33,s*298,377),(280,10,14)))
    for x in (-103,169):
        add('Cooler','Guide',rubber,box((x,0,377),(8,600,14)))
    add('Cooler','Centre','a3bbc2',box((33,0,338),(270,80,64)))
    add('Cooler','ChargeSensor','d5b876',cyl((100,0,370),(100,0,389),21,12))
    add('Inlet','Throttle',cold,*tube([(124,0,315),(134,0,264),(151,0,199)],70),
        washer(151,0,219,10,48,29))
    # Looking aft from the flywheel, the cleaner sits over the right bank.
    add('Induction','CleanerBody',rubber,
        loft((254,-182,274),(254,-356,277),(100,4,98),(107,5,122)),
        box((254,-368,277),(107,18,122)),box((254,-356,277),(112,6,126)),
        *[box((254,y,332+(abs(y)-230)*.06),(106,5,10)) for y in range(-335,-212,16)])
    add('Induction','IntakeTrumpet',rubber,
        loft((248,-318,312),(238,-321,382),(84,73,20),(99,68,5)),
        box((238,-321,385),(104,74,5)))
    add('Induction','Meter',rubber,cyl((253,-184,258),(253,-61,258),88,36),
        cyl((253,-172,258),(253,-165,258),95,36))
    add('Induction','MeterBend','98acb6',
        *tube([(253,-61,258),(253,-37,257),(253,-18,250),(253,-5,232),
               (253,0,209),(253,0,150)],84,32))

def lubrication(add):
    pressure='f0a344'; ret='45b9ae'; drain='8ea7dc'
    def pipe(group,tint,pts,d=12):
        add(group,group+'Lines',tint,*tube(pts,d))
    # Remote items are folded back alongside the engine for legibility.
    add('Oil','Tank','677888',loft((395,-375,-115),(395,-375,149),(116,106,14),(132,140,14)),
        cyl((395,-375,142),(395,-375,189),48),cyl((395,-375,185),(395,-375,198),61))
    add('Oil','Pumps','a2b7c5',box((48,0,-104),(145,72,76)))
    add('Recovery','RecoveryPump','a2b7c5',box((-270,0,-103),(38,84,76)))
    add('Oil','Filters','dbd8c6',cyl((121,-154,-118),(121,-154,-4),74,32),
        cyl((407,-92,53),(407,-92,168),81,32))
    add('Oil','Thermostat','95a6b8',box((407,-92,24),(80,77,60)))
    add('Oil','FrontCooler','879fa9',box((462,190,55),(45,246,205)))
    for h in range(-45,157,10):
        add('Oil','Radiator','b9ccd2',box((462,190,h),(53,246,4)))
    for h in [-1,1]:
        add('Oil','TurboBearings','7e8da1',cyl((-113,h*442,-116),(-48,h*442,-116),58))
    add('Oil','Pickup','7e8da1',cyl((20,0,-159),(20,0,-121),78),
        washer(425,187,55,69,79,16),cyl((410,187,55),(436,187,55),35))
    for j in range(8):
        a=j*pi/4
        add('Oil','Fan','546d7f',cyl((424,187,55),(424,187+65*cos(a),55+65*sin(a)),17))
    pipe('Supply',pressure,[(395,-375,-121),(386,-280,-139),(255,-173,-130),(220,-62,-111),(87,0,-103)],21)
    pipe('Supply',pressure,[(87,0,-103),(121,-154,-103),(121,-154,-18),(151,-71,71),(155,0,115),(-175,0,115)],15)
    for x in range(-177,178,59):
        pipe('Supply',pressure,[(x,0,115),(x,0,39)],8)
    pipe('Supply',pressure,[(-177,0,39),(-218,0,0),(-219,0,-103)],10)
    for c in cylinders:
        s=c['side'];x=c['x']
        pipe('Jets',pressure,[(x,0,115),(x,s*58,87),(x,s*79,32)],6)
    for s in (1,-1):
        pipe('Supply',pressure,[(-175,0,115),(-204,s*122,126),(-171,s*300,110),(180,s*300,110)])
        pipe('Supply',pressure,[(-204,s*122,126),(-213,s*174,65),(-211,s*197,-33)],9)
        for x in (-110,0,110):
            pipe('Supply',pressure,[(x,s*300,110),(x,s*317,16)],6)
        pipe('Supply',pressure,[(-86,s*300,110),(-82,s*375,101),(-81,s*407,8),(-81,s*442,-88)],10)
        for x in (-95,95):
            pipe('Drain',drain,[(x,s*286,-87),(x,s*175,-108),(x,s*45,-145),(x,0,-152),(25,0,-152)],17)
        add('Oil','CollectionPots','af9e80',box((-81,s*442,-189),(53,60,49)),
            cyl((-81,s*442,-219),(-81,s*442,-211),21,6))
        pipe('Drain',drain,[(-81,s*442,-142),(-81,s*442,-172)],16)
        pipe('Drain',drain,[(-81,s*442,-192),(-111,s*398,-242),(-202,s*260,-244),(-270,s*68,-142),(-270,0,-103)],15)
    pipe('Drain',drain,[(-270,0,-103),(-231,0,-155),(25,0,-152),(25,0,-103)],21)
    pipe('Return',ret,[(25,0,-103),(25,-90,-159),(326,-91,-162),(407,-92,0),(407,-92,75)],20)
    pipe('Relief',pressure,[(101,-64,-103),(154,-80,-72),(156,-47,-111),(87,0,-103)],11)
    pipe('Safety',pressure,[(101,-64,-103),(107,-43,-154),(25,0,-152)],11)
    pipe('Bypass',ret,[(407,-92,27),(407,-249,27),(395,-375,83)],20)
    pipe('Cooling',ret,[(407,-92,27),(432,27,29),(462,68,115)],20)
    pipe('Cooling',ret,[(462,289,-41),(504,289,-67),(504,-92,-67),(407,-92,44),(467,-320,90),(395,-375,83)],20)
