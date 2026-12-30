"""PET 202-10, 202-15 and 202-16. Dimensions in mm. See exhaust_details.md."""
from math import pi, sin, cos

import numpy as np
import trimesh as tm

from engine import cylinders
from fittings import bolt, nut, orient, ring, stud
from systems import box, cyl, loft

X, Y, Z = np.eye(3)
sides = (1, -1)
copper = 'c58f66'
dark = '546170'
steel = 'b6c6cc'
join = tm.util.concatenate


def profile(p, axis, section):
    """Turn a closed (radius, axial distance) section around a display axis."""
    m = tm.creation.revolve([*section, section[0]], sections=48)
    return orient(m, p, axis)


def barrel_nut(p):
    # Recess faces away from the cylinder head. The socket is separate from the bore.
    m = profile((0,0,0), Z, [(4,-7),(7.3,-7),(8,-6.3),(8,6.3),(7.3,7),
                              (5,7),(5,2),(4,1.4)])
    v = m.vertices.copy()
    mask = np.isclose(np.hypot(v[:,0],v[:,1]),5)
    theta = np.arctan2(v[mask,1],v[mask,0])
    v[mask,:2] *= (4 / (5*np.cos(theta % (pi/3)-pi/6)))[:,None]
    m.vertices = v
    return orient(m,p,-Z)


def stations():
    inlet = [np.array([-133,s*442,-184]) for s in sides]
    outlet = [np.array([-210,s*442,-116]) for s in sides]
    in_studs = [p+36*np.array([cos(t),sin(t),0]) for p in inlet
                for t in (0,2*pi/3,4*pi/3)]
    out_studs = [p+np.array([0,i*40,j*40]) for p in outlet for i in sides for j in sides]
    return inlet,outlet,in_studs,out_studs


def hosts():
    # Split flange faces at the free seal envelope. Clearance, thickness and ears are estimates.
    inlet,outlet,in_studs,out_studs=stations()
    faces=[]
    for ports,axes,n,normal,bore,outer,seat in [
            (inlet,in_studs,3,Z,21,31,2.5),(outlet,out_studs,4,X,26,50,1.6)]:
        for i,p in enumerate(ports):
            holes=axes[n*i:n*(i+1)]
            for low,high in [(-6,-seat),(seat,10)]:
                def disc(q,r):
                    return cyl(q+low*normal,q+high*normal,2*r,40)
                blank=join([disc(p,outer),*[disc(q,8) for q in holes]]).convex_hull
                cuts=[cyl(p-7*normal,p+11*normal,2*bore,48)]
                cuts += [cyl(q-7*normal,q+11*normal,8.8,24) for q in holes]
                face=tm.boolean.difference([blank,*cuts],engine='manifold')
                assert face.is_volume and face.euler_number==-2*n
                faces.append(face)
    yield 'Exhaust','HotFlanges','988075',faces
    # PET 202-15 item 15, M150 only. In this variant the plug occupies the probe port.
    yield 'Option','RightProbeSeat','867665',[ring((-232,-442,-89),Z,18.4,27,11)]


def apply(place):
    # 202-10. The head layout has one opposed pair of fasteners per exhaust port.
    ports = [np.array([c['x'],241*c['side'],-83.]) for c in cylinders]
    head_seal = [(22.65,-1.75),(25.3,-1.75),(25.95,-1.2),(25.95,1.1),
                 (25.5,1.1),(25.5,1.75),(23.5,1.75),(22.65,1.1)]
    place('1696','Headers','Heat exchanger port rings',
          [profile(p,Z,head_seal) for p in ports],
          'Reinz 45.3 × 51.9 × 3.5 service proxy, stepped lip from photo. No groove survey.')
    lock, socket = [], []
    for p,c in zip(ports,cylinders):
        for sign in sides:
            end = p+sign*np.array([21,c['side']*12,0])
            if sign<0 and c['id'] not in (2,5):
                socket.append(barrel_nut(end-7*Z))
            else:
                lock.append(nut(end-3.2*Z,Z,8))
    place('1697','Headers','Port flange locknuts',lock,
          'M8. Eight external nuts distributed over the six schematic port flanges.',color=copper)
    place('1698','Headers','Port flange socket nuts',socket,
          'M8. Photo-based barrel shape. Four positions inferred. Service listings disagree on height.',color=copper)

    # Both plates refer to the same pair. Three inlet and four outlet studs per turbo.
    inlet,outlet,in_studs,out_studs=stations()
    place('1699 1812','Headers','Heat exchanger to turbine inlet seals',
          [profile(p,Z,[(26,-2),(28,-2.5),(30,-1),(30,1),(29,1.7),
                        (29,2.5),(26.5,2.5),(26,1)]) for p in inlet],
          'Same pair on both plates. FVD 60 × 60 × 5 product envelope. Bore and lip estimated.')
    place('1700','Headers','Turbine inlet flange locknuts',
          [nut(p-9.2*Z,Z,8) for p in in_studs],
          'M8. Three per inlet. Bolt pattern radius and clocking are illustrative.',color=copper)
    duct = [np.array([-364.5,s*85,-221]) for s in sides]
    place('1706 1707','JacketFeeds','Transverse heater duct washers',
          [ring(p-X,X,8.4,16,2) for p in duct],
          'A8.4 alternatives. Outer diameter and seats follow the schematic duct.')
    place('1708 1709','JacketFeeds','Transverse heater duct nuts',
          [nut(p-5.2*X,X,8) for p in duct],
          'M8 alternatives. Both mounting tabs are absent from the parent duct.',color=copper)

    # 202-15. Exposed ends of the existing straps and pipe clamp envelopes.
    place('1711','MufflerBands','Silencer strap screws',
          [bolt((-169,s*555,-62),Y*s,8,50,'pan') for s in sides],
          'AM8 × 50. Tangential station on the central strap, latch shape unmeasured.')
    place('1721 1722','SideBends','Silencer inlet seals',
          [profile((-352.5,s*591,-104),X,[(27.5,-10),(29,-10),(31,-3),
                    (31,3),(29,10),(27.5,10)]) for s in sides],
          'Dealer cross-reference for 51 and 52. Section sized to the inlet tube proxy only.',color=dark)
    clamps = [np.array([x,s*y,z]) for s in sides
              for x,y,z in [(-352.5,591,-140),(-378.5,687,-121)]]
    place('1724','ExhaustClips','Inlet and tailpipe clamp screws',
          [bolt(p-29*Y,Y,8,65) for p in clamps],
          'M8 × 65. One tangential screw per inlet or outlet clamp. Ears are implicit.')
    place('1725 1726','ExhaustClips','Pipe clamp washer pairs',
          [ring(p+offset*Y,Y,8.4,17,3) for p in clamps for offset in (-27.5,24.5)],
          'PET 8.4 × 17 × 3. Two per screw, one part variant shown.')
    place('1727','ExhaustClips','Pipe clamp locknuts',
          [nut(p+29.2*Y,Y,8) for p in clamps],
          'M8. End positions follow the four schematic clamp screws.',color=copper)
    place('1744','CatalystBands','Catalyst strap locknuts',
          [nut((-292,514*s,-25),Z,8) for s in sides],
          'VF M8. One per existing strap foot. Fastening axis estimated.',color=copper)
    # A single formed support. Its position within the simplified pair of guards is provisional.
    support = [box((-291,442,-50),(18,39,4))]
    for s in sides:
        support.extend([loft((-291,442+18*s,-50),(-291,442+37*s,-61),(18,4,4),(18,4,4)),
                        box((-291,442+44*s,-61),(20,17,4))])
    place('1748','CatalystGuards','Formed exhaust cover support',[join(support)],
          'One support as drawn. Left cover chosen for display. Parent omits the transverse cover.')
    tails = [np.array([x,s*687,-41]) for s in sides for x in (-399,-349)]
    fixed = [np.array([x,s*442,-56]) for s in sides for x in (-312,-270)]
    place('1752 1753','CatalystGuards','Tail and catalyst cover screws',
          [bolt(p+Z,-Z,6,14,'flange') for p in tails+fixed],
          'M6 × 14. Four tail and four catalyst points assumed. Revisions share one set.')
    shield = []
    for s in sides:
        for x in (-320,-263):
            for t in (.28,1.03,pi-1.03,pi-.28):
                normal = np.array([0,cos(t),sin(t)])
                shield.append((np.array([x,s*442,-116])+60*normal,normal))
    place('1754 1755','CatalystGuards','Catalyst shield washers',
          [ring(p+.8*n,n,7.4,15,1.6) for p,n in shield],
          '7.4 bore from same part on PET pages 83 and 132. OD, thickness and array estimated.')
    place('1756','CatalystGuards','Catalyst locking bolts',
          [bolt(p+1.6*n,-n,6,12,'round') for p,n in shield],
          'PET 6 × 12. Head and locking mechanism are schematic.')
    clips = []
    for p,n in shield:
        tangent = np.cross(n,X)
        # A clip pads the inside of the shell and meets its nearest free edge.
        lip = np.sign(p[0]+291.5)*6.5*X
        clips.append(join([ring(p-3*n,n,6.1,14,2),
                           cyl(p-3*n+lip,p+1*n+lip,2.5),
                           cyl(p-3*n+lip-4*tangent,p-3*n+lip+4*tangent,2.5)]))
    place('1757 1758','CatalystGuards','Catalyst retaining clips',clips,
          'Six-millimetre clip alternatives. Bent edge shown without locking geometry.',color=dark)
    place('1759','TailShields','Tail shield captive nuts',
          [nut(p-5.4*Z,Z,6) for p in tails],
          'M6. Below four tail shield screws. Cage and retention detail unresolved.',color=dark)
    place('1762','CatalystGuards','Cover support screws',
          [bolt((-291,442+s*45,-64),Z,6,14,'flange') for s in sides],
          'M6 × 14. Aligned to the two assumed support feet.')
    taps = [np.array([-333,s*442,-143.5]) for s in sides]
    place('1763','ProbeOutlets','Exhaust test port seals',
          [ring(p-.75*Z,Z,8,11.5,1.5) for p in taps],
          'A8 × 11.5. Assumed thickness and lower test-port stations.',color=copper)
    place('1764','ProbeOutlets','Exhaust test port bolts',
          [bolt(p-1.5*Z,Z,8,10) for p in taps],
          'M8 × 1 × 10. Smooth shank represents the thread. The outlets have no tapped features.')
    place('1766','Catalysts','Turbine outlet locknuts',
          [nut(p-9.2*X,X,8) for p in out_studs],
          'M8. Four per outlet. Flange faces and stud centres estimated.',color=copper)
    place('1767','RightProbeSeat','M150 port seal',[ring((-232,-442,-82.75),Z,18,24,1.5)],
          'M150 only. At the right catalyst inlet probe location per p. 140. A18 × 24, estimated thickness and clocking.',
          color=copper,state='option')
    place('1768','RightProbeSeat','M150 threaded plug',[join([
        cyl((-232,-442,-82),(-232,-442,-93),18,32),  # Match the facets on the mating seal.
        cyl((-232,-442,-82),(-232,-442,-70.3),18*1.86,6)])],
          'M150 only. M18 × 1.5 in the alternative port. Smooth shank and assumed grip. The four-probe baseline excludes this plug.',state='option')
    # The two existing left lambda leads pass through (-293, 359/374, 76).
    holder = [box((-293,366.5,68),(24,47,4))]
    holder.extend(box((-293,y,77),(13,3,16)) for y in (353,365,368,380))
    place('1769','EngineLoom','Lambda lead support',[join(holder)],
          'One forked support on the left probe lead pair. Prong spacing derived from the loom.',color=dark)
    place('1770','EngineLoom','Lambda support plastic nuts',
          [nut((-293,y,72),Z,5) for y in (347,386)],
          'PET T5/16 × 10. Nominal five-millimetre symbol, no thread conversion assumed.',color=dark)
    place('1771 1772','TailElbows','Tailpipe barrel seals',
          [profile((-378.5,s*687,-83),X,[(26.135,-13.225),(29,-13.225),(31,-2),
                    (32,-1),(32,1),(31,2),(29,13.225),(26.135,13.225)]) for s in sides],
          'Dansk ID 52.27 and width 26.45. Photo-based raised centre. Overlaps unsplit pipe proxy.',
          color=dark)

    # 202-16. The generic host includes paired hardware. The individual stud arrays
    # follow the same centres as the nuts on plates 202-10 and 202-15 above.
    place('1780','Catalysts','Turbine outlet seals',
          [profile(p,X,[(44.85,-1),(46,-1.6),(47.6,-1.6),(48.5,-.6),
                        (48.5,.6),(47.6,1.6),(46,1.6),(44.85,1)]) for p in outlet],
          'FA1 161-989 proxy 89.7 × 97. Width estimated. The four-ear flange is an estimated display seat.')
    guards = [np.array([-136,s*533,-116]) for s in sides]
    place('1781','TurbineGuards','Turbo shield fasteners',
          [bolt(p,-s*Y,8,16) for s,p in zip(sides,guards)],
          'M8 × 16. One at the outboard skirt of each turbo cover. Ear shape omitted.')
    place('1782','TurbineGuards','Turbo shield washers',
          [ring(p-3*s*Y,Y,8.4,16,2) for s,p in zip(sides,guards)],
          'PET washer 8. Display dimensions inferred from the M8 fastener.')
    place('1783','TurbineGuards','Turbo shield locknuts',
          [nut(p-7.2*s*Y,Y,8) for s,p in zip(sides,guards)],
          'M8. Shown on the underside of the provisional shield joint.',color=copper)
    place('1786','Headers','Turbo inlet and outlet studs',
          [stud(p+10*Z,-Z,8,26) for p in in_studs]+[stud(p+10*X,-X,8,26) for p in out_studs],
          'M8 × 26. Three inlet and four outlet studs per bank inferred from the two locknut counts.')
    place('1790','CollectionPots','Collector plug seals',
          [ring((-81,s*442,-213.5),Z,18,24,1.5) for s in sides],
          'A18 × 24. Thickness assumed. Envelope intersects existing plug shoulders.',color=copper)
    place('1791','CollectionPots','Collector neck O-rings',
          [tm.creation.torus(major_radius=(18.65+2.45)/2,minor_radius=2.45/2,
                             major_sections=36,minor_sections=10).apply_translation((-81,s*442,-164.5))
           for s in sides],
          'PET free ID 18.65 and section 2.45. No groove or squeeze dimensions.',color=dark)
    place('1792','CollectionPots','Collector mounting screws',
          [bolt((-81+17*i,s*442,-168),Z,8,20,'pan') for s in sides for i in sides],
          'M8 × 20. Paired about each neck. Existing box omits the mounting ears.')
    place('1795','WastegatesL','Actuator rod adjustment nuts',
          [nut((x,513*s,-73),X,6) for s in sides for x in (-137,-130)],
          'M6. Two on each actuator rod. Rod diameter is a larger display envelope.',color=copper)
    clips = []
    for s in sides:
        p = np.array([-146,513*s,-73])
        clips.append(join([cyl(p+[-6,0,-6],p+[6,0,-6],2),
                           *[cyl(p+[d,0,-6],p+[d,0,5],2) for d in (-5,5)]]))
    place('1796','WastegatesL','Bypass linkage retaining clips',clips,
          'One U-shaped clip per rod pivot. Both banks shown. Pin and groove unresolved.',color=dark)
    place('1797 1798','WastegatesL','Actuator mounting screws',
          [bolt((-52,513*s,-73+14*i),X,6,12,'pan') for s in sides for i in sides],
          'M6 × 12 alternatives. Two per actuator on assumed faces. Both banks shown.')
    place('1808','RecoveryPump','Turbo scavenge pump bracket screws',
          [bolt((-289,y,-103+dz),X,6,16,'pan') for y in (-31,31) for dz in (-29,29)],
          'M6 × 16. Four illustrative positions on the pump housing. Actual bracket pattern unknown.')
    place('1809','RecoveryPump','Turbo scavenge pump O-ring',
          [orient(tm.creation.torus(major_radius=32.5,minor_radius=1,
                  major_sections=48,minor_sections=10),(-251,0,-103),X)],
          'Free ID 63 and section 2. Housing interface and groove unmeasured.',color=dark)
    place('1810 1811','RecoveryPump','Scavenge pump secondary screw',
          [bolt((-289,0,-133),X,6,16,'pan')],
          'M6 × 16. One additional fixing. PET does not dimension its position.')
    # Use the existing pair of return runs from the two turbo oil pots to the pump.
    clamps,fasteners = [],[]
    for s in sides:
        a = np.array([-202,s*260,-244])
        b = np.array([-270,s*68,-142])
        p = .6*a+.4*b
        axis = (b-a)/np.linalg.norm(b-a)
        out = np.cross(axis,Z)*s
        out /= np.linalg.norm(out)
        ear = p+17*out
        clamps.append(join([ring(p,axis,15,19,10),
                            box(ear,(16,14,3)),cyl(p+8*out,ear,4)]))
        fasteners.append(bolt(ear+1.5*Z,-Z,6,12))
    place('1813 1814','DrainLines','Turbo return pipe clips',clamps,
          'PET 10 × 15. Ten-wide band around each 15 mm display line. Right position mirrored.')
    place('1815 1816','DrainLines','Return clip fasteners',fasteners,
          'M6 × 12. PET calls these nuts. Drawing and 99907200501 service listing indicate bolts.')
