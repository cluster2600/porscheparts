"""Case, heads, controls and ignition. See case_details.md before reading off a size."""
import numpy as np
import trimesh as tm
from engine import cylinders
from accessories import FAN_Z, ALTERNATOR_RATIO, belt_pair
from fittings import bolt, nut, stud, ring, orient
from systems import box, cyl

X,Y,Z=np.eye(3)
bronze='ce9554'
rubber='354452'
join=tm.util.concatenate
# Display-only axes on the upper intake and cylinder 1 plug. See case_details.md.
cap_seat=np.array([-100.,132.,253.])
plug_end=np.array([next(c['x'] for c in cylinders if c['id']==1)+43,302,16])
plug_axis=np.array([7.,80.,10.])
plug_axis/=np.linalg.norm(plug_axis)


def deflector():
    # The FVD photographs show turned edges, a forked opening, combs and a folded rib.
    flat=box((0,0,0),(84,62,1.2))
    slots=[cyl((0,-6,-3),(0,-6,3),20),box((0,-21,0),(20,30,5)),
           cyl((0,13,-3),(0,13,3),6.6)]
    for s in (-1,1):
        slots.extend([box((40*s,y,0),(10,2,5)) for y in range(-28,10,5)])
    slots.append(box((0,31,0),(16,10,5)))
    panel=tm.boolean.difference([flat,*slots],engine='manifold')
    rim=[box((0,21,2.5),(84,1.2,5))]
    for s in (-1,1):
        rim.append(box((26*s,-30.4,2.3),(30,1.2,4.6)))
        for y in range(-25,10,5):
            rim.append(box((42*s,y,1.55),(1.2,2.8,3.1)))
    part=join([panel,*rim])
    assert part.is_volume
    return part


def hosts():
    # Reuse only the driven halves. Split the solid web around the inner shim in this cutaway.
    _,pulleys=belt_pair(-320,753,ALTERNATOR_RATIO)
    web,outer,inner=pulleys[-3:]
    cut=box((-320,-20,FAN_Z+20),(60,40,40))
    seats=[outer,inner,ring((-333.5,0,FAN_Z),X,18.4,23,11)]
    seats.extend(ring(((a+b)/2,0,FAN_Z),X,18.4,web.extents[1],b-a)
                 for a,b in [(-325,-320.25),(-319.75,-315),(-328,-327.7)])
    exposed=[tm.boolean.difference([m,cut],engine='manifold') for m in seats]
    yield 'Option','AlternatorSeats','9faaa9',exposed+[cyl((-339,0,FAN_Z),(-313,0,FAN_Z),18)]
    boss=ring(cap_seat-15*Z,Z,6.4,16,30)
    yield 'Option','IntakeCapBoss','607285',[
        tm.boolean.difference([boss,box(cap_seat+[-6,-6,-15],(12,12,34))],engine='manifold')]
    post=tm.creation.cylinder(2,8,sections=36).apply_translation([0,0,4])
    # Crop the existing plug at its cable end and open the boot to expose the optional terminal.
    boot=ring((0,0,7),Z,8,19,14)
    section=tm.boolean.difference([boot,box((-6,0,7),(12,24,16))],engine='manifold')
    yield 'Option','PlugTerminal','899eae',[orient(m,plug_end,plug_axis)
        for m in [post,cyl((0,0,-19),(0,0,0),14,12),section]]
    guide=deflector()
    yield 'Barrels','AirDeflectors','b9cacf',[
        guide.copy().apply_transform(tm.transformations.rotation_matrix(0 if c['side']==1 else np.pi,Z))
            .apply_translation((c['x'],c['side']*167,59)) for c in cylinders]
    yield 'ChainBoxes','GalleryFeet','829ea8',[
        box((x-29,s*317,29),(10,45,22)) for x,s in [(-184,1),(-238.8,-1)]]
    yield 'ChainBoxes','ChainHeatLip','9fb4bc',[
        box((-277.8,-259,-70),(2,113,26)),box((-259,-259,-83),(40,113,2))]
    yield 'Induction','HarnessTabs','829aa4',[
        box((x,s*149,218),(26,20,6)) for x,s in [(80,1),(80,-1)]]
    yield 'IgnitionGear','CoilBaseplate','79919c',[
        box((-231,269,159),(65,5,56)),
        *[stud((-231+dx,270,158),Y,6,11) for dx in (-24,24)]]
    yield 'IgnitionGear','DistributorFoot','87999e',[
        box((-167,102,93),(47,24,6)),stud((-151,102,93),Z,8,13)]


def apply(place):
    for keys,host,p,L in [('12 13','ShellL',(-166,79,-35),60),
                          ('145 146','ShellR',(-224,-80,-43),60),
                          ('160','ShellR',(-224,-72,39),38)]:
        place(keys,host,'Case stud · BM10 × '+str(L),[stud(p,-X,10,L)],
              'Pulley end per case drawing. Exposed length, grip and thread engagement unresolved.')
    place('161','SenderOilPipe','Case sender adapter',
          [join([ring((41,0,103),Z,8,18,13),nut((41,0,112),Z,12),ring((41,0,118),Z,7,10,6)])],
          'A10 to M18 × 1.5 from PET. Assumed tap on centre seam under the displayed pressure pipe.')
    place('162','SenderOilPipe','Adapter seal · A18 × 24',[ring((41,0,98.75),Z,18,24,1.5)],
          'Flat seal. ID and OD listed. Free thickness and seat estimated.',color=bronze)
    place('165','ShellR','Oil return bridge',
          [join([ring((-245,-73,-14),X,11,15,48),ring((-245,-73,-14),X,15,19,23)])],
          'Lower right case at the pulley end. The 15 mm tube is inferred from two O-rings. Mating ports unresolved.')
    place('166','ShellR','Two oil return seals',
          [orient(tm.creation.torus(8.5,1,major_sections=40,minor_sections=10),(x,-73,-14),X)
           for x in (-261,-229)],'Listed free size 15 × 2. Ring spacing and compression unverified.',color=rubber)
    place('304','AirDeflectors','Cylinder air guide screws',
          [bolt((c['x'],180*c['side'],59.6),-Z,6,10,'flange') for c in cylinders],
          'One M6 × 10 per upper guide. Slots follow the part photographs. Sole hole location is illustrative.')
    place('371','ChainHeatLip','Timing cover spacers',
          [ring((-270.3,y,-70),X,6.5,12,13) for y in (-218,-301)],
          'Two spacers in the shield stack. Bore follows M6. Axial offset is a display choice.')
    place('376','ChainHeatLip','Chain shield screws',
          [bolt((-278.8,y,-70),X,6,15) for y in (-218,-301)],
          'M6 × 15 in the spacer stack. Grip length and threaded receiver unverified.')
    place('375','GalleryFeet','Oil gallery screws',
          [bolt((x-34,s*(317+dy),29),X,6,22,'flange')
           for x,s in [(-184,1),(-238.8,-1)] for dy in (-14,14)],
          'Two M6 × 22 per gallery. The supporting feet represent the gallery bosses only.')
    place('392','Housings','Cam housing closure balls',
          [tm.creation.icosphere(subdivisions=3,radius=4.76).apply_translation((29.5*s+dx,282*s,35))
           for s in (1,-1) for dx in (-182,182)],'9.52 mm per PET. Four gallery-end proxies. No oil drilling or press fit.')
    place('408 409','CamHeatPlates','Shield to cam cover screws',
          [bolt((29.5*s+dx,s*300,-123),Z,6,35,'flange') for s in (1,-1) for dx in (-129,129)],
          'M6 × 35. Four positions selected across the two plates. Other item 20 screws have different lengths.')
    place('412','Housings','Cam housing oil nipples',
          [join([ring((29.5*s-125,282*s,52),Z,8,12,22),nut((29.5*s-125,282*s,54),Z,12)])
           for s in (1,-1)],'A12 fitting at the top of each housing. Socket, flank geometry and clocking unresolved.')
    place('413','Housings','Oil nipple seals',
          [ring((29.5*s-125,282*s,48.25),Z,16,22,1.5) for s in (1,-1)],
          'A16 × 22 per catalogue. Display thickness 1.5 mm. Actual shoulder absent.',color=bronze)
    place('687','FanStrap','Fan retaining strap screw',[bolt((-225,-15,366),Y,8,55,'pan')],
          'M8 × 55 crosses the illustrated strap ears. Head profile, strap adjustment and load unknown.')
    # PET 105-00 and workshop I pp. 28–29. The exterior station only applies to the earlier pulley.
    for key,h,x,seat in [('710',.5,-320,'Between the halves'),('712',.7,-327.35,'Outside the forward half')]:
        shim=ring((0,0,0),Z,18.4,40,h)
        if h>.6:
            shim=tm.boolean.difference([shim,cyl((15,0,-1),(15,0,1),2,32)],engine='manifold')
        assert shim.euler_number==(-2 if h>.6 else 0)
        place(key,'AlternatorSeats',f'Alternator shim · {h} mm',[orient(shim,(x,0,FAN_Z),X)],
              seat+'. Example on the early 753 mm drive. Thickness choice, quantity and diameter unknown. No outside storage on the later pulley per 7/97a.',
              state='option')
    place('779','SidePanels','Side tin grommets',
          [join([ring((x,s*381,11),Y,15,19,3),*[ring((x,s*381+d,11),Y,15,23.5,1) for d in (-2,2)]])
           for x in (-142,155) for s in (-1,1)],
          'PET 15 × 23.5 × 1. Groove inferred. Side panel thickness, relief and cutouts unmeasured.',color=rubber)
    place('894','HarnessTabs','Intake support bolts',
          [bolt((80,149*s,221),-Z,6,18) for s in (-1,1)],
          'Turbo M6 × 18 at item 16. Actual support location, ear pattern and load path open.')
    cup=tm.creation.revolve([(0,4.6),(5.85,4.6),(5.85,0),(9,0),(9,1.4),
                             (7.5,1.4),(7.5,5.3),(6.2,6.5),(0,6.5)],sections=36)
    place('931','IntakeCapBoss','Rubber cap · intake hypothesis',[cup.apply_translation(cap_seat)],
          'No Turbo leader. The same cap is above a 6 × 30 pin on Carrera plate 107-12. Pairing it with item 47 and this intake boss is conjectural.',
          color=rubber,state='option')
    place('932','IntakeCapBoss','Shank screw · intake hypothesis',[bolt(cap_seat,-Z,6,30,'pan')],
          'M6 × 30 on 107-10. No Turbo leader. The upper manifold seat, head shape and association with item 46 are unconfirmed.',state='option')
    axis=np.array([-43,106,61],float)
    place('2170','Distributor','Distributor sealing ring',
          [orient(tm.creation.torus(23.5,1.5),(-171,84,88)+axis*.11,axis)],
          'Round section follows the part photo. The abutment follows the sloping display shaft, not a measured bore.',color=rubber)
    place('2171','DistributorFoot','Distributor foot nut',[nut((-151,102,99.2),Z,8)],
          'VM8 nut shown on a representative hold-down ear. Stud location unknown.')
    place('2174 2175','CoilBaseplate','Ignition coil mounting nuts',
          [nut((-231+x,273.9,158),Y,6) for x in (-24,24)],
          'Two M6 nuts on the coil base. The second listing is an alternative. The spark plug instruction belongs to the next entry.')
    terminal=tm.creation.revolve([(2,0),(3.5,0),(3.5,1.8),(2.6,3),(2.6,5),
                                  (3.2,6.5),(3.2,7.5),(2.7,8),(2,8),(2,0)],sections=36)
    place('2176','PlugTerminal','Spark plug terminal nut · cylinder 1 example',
          [orient(terminal,plug_end,plug_axis)],
          'As-required nut on an illustrative removable M4 terminal inside the plug boot. Confirm plug and connector types before selecting a count.',
          state='option')
