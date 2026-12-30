"""Terminal exhaust and heating display routes in engine coordinates. See outlets.md."""
from collections import defaultdict
from math import pi

import trimesh as tm
from systems import box, cyl, loft, tube


def shell(y,z,profile,aspect=1.,half=False):
    """Form a rolled rim, body or guard along X from (radius, X) stations."""
    mesh=tm.creation.revolve(profile,angle=pi if half else 2*pi,sections=36)
    if half:
        # Close the two straight edges of the four-station guard section.
        i=len(mesh.vertices)-4
        mesh.faces=mesh.faces.tolist()+[[0,1,2],[0,2,3],[i,i+2,i+1],[i,i+3,i+2]]
    return mesh.apply_transform([[0,0,1,0],[1,0,0,y],[0,aspect,0,z],[0,0,0,1]])


def shapes():
    parts=defaultdict(list)
    steel='bbc6cb'
    grey='4a5c68'
    rubber='283641'
    def add(kind,name,color,*items):
        parts[kind,name,color].extend(items)

    for s in (1,-1):
        # Connect at the free end of controls.ProbeOutlets.
        add('Silencers','SideBends','a28f81',*tube([
            (-375,442*s,-116),(-407,442*s,-116),(-430,469*s,-116),
            (-430,555*s,-108),(-403,591*s,-104),(-322,591*s,-104)],55,24))
        add('Silencers','ExhaustClips',steel,
            cyl((-391,442*s,-116),(-380,442*s,-116),64),
            cyl((-359,591*s,-104),(-346,591*s,-104),64),
            cyl((-384,687*s,-83),(-373,687*s,-83),67))
        y=640*s
        add('Silencers','SideMufflers','948e88',shell(y,-92,
            [(0,-322),(78,-322),(91,-311),(94,-301),(94,-35),(90,-24),(76,-16),(0,-16)],.76))
        for x in (-300,-38,-169):
            w=13 if x==-169 else 3
            add('Silencers','MufflerBands',steel,shell(y,-92,
                [(93,x-w),(97,x-w),(97,x+w),(93,x+w),(93,x-w)],.76))
        add('Silencers','MufflerHangers',grey,
            loft((-169,587*s,-33),(-169,551*s,34),(27,15,8),(36,9,8)),
            box((-169,551*s,42),(83,26,9)))
        for x in (-197,-141):
            add('Silencers','HangerHeads',steel,cyl((x,551*s,46),(x,551*s,53),15,6))
        add('Silencers','CatalystBands',steel,shell(442*s,-116,
            [(49,-301),(52,-301),(52,-283),(49,-283),(49,-301)]),
            loft((-292,488*s,-116),(-292,514*s,-36),(18,9,7),(22,9,7)),
            box((-292,514*s,-31),(51,20,6)))
        add('Silencers','TailElbows','9b8e85',*tube([
            (-322,687*s,-83),(-395,687*s,-83),(-419,675*s,-83),(-441,655*s,-83)],58,24))
        add('Silencers','TailShields',steel,shell(687*s,-83,
            [(39,-407),(42,-407),(42,-341),(39,-341),(39,-407)],1,True))
        add('Silencers','OvalTips','d5dee2',shell(655*s,-83,
            [(49,-536),(51,-539),(56,-539),(58,-535),(58,-476),(36,-436),
             (31,-436),(51,-477),(49,-536)],.70))
        add('Silencers','TipRecess',rubber,shell(655*s,-83,[(0,-477),(51,-477),(51,-473),(0,-473)],.70))

        # The transverse duct touches the air jackets around the schematic collectors.
        add('Heating','JacketFeeds',grey,*tube([(-326,0,-221),(-326,198*s,-221),
            (-304,250*s,-200),(-253,250*s,-179),(-207,250*s,-179),(-139,250*s,-196)],77,24))
        add('Heating','JacketSleeves',rubber,cyl((-201,250*s,-180),(-139,250*s,-196),84,28))
        for x in (-192,-153):
            z=-196-(x+139)*16/62
            add('Heating','HeaterClips',steel,cyl((x,250*s,z),(x+6,250*s,z-1.55),89,28))

    # Blower and separate vacuum-operated socket flank the fan shroud.
    add('Heating','HotAirSpout',grey,*tube([(-229,106,311),(-229,157,351),
        (-229,265,351),(-229,334,314)],80,24))
    add('Heating','AuxBlower','39515d',cyl((-269,345,315),(-186,345,315),143,44),
        cyl((-313,345,315),(-269,345,315),81,32),
        loft((-228,322,321),(-289,299,257),(75,70,18),(70,74,20)))
    for x,d in [(-268,147),(-192,147),(-308,83),(-293,83),(-278,83)]:
        add('Heating','BlowerSeams',steel,cyl((x,345,315),(x+4,345,315),d,36))
    add('Heating','AirManifold','465862',*tube([(-289,299,258),(-299,289,204),
        (-299,289,89),(-306,282,-117),(-304,250,-200)],77,24))
    add('Heating','HeaterBoot',rubber,cyl((-299,289,195),(-299,289,111),85,28))
    for z in (119,188):
        add('Heating','HeaterClips',steel,cyl((-299,289,z),(-299,289,z+7),90,28))

    add('Heating','AirSocket',grey,*tube([(-229,-106,311),(-229,-153,346),
        (-229,-248,351),(-229,-347,338)],73,24))
    add('Heating','IntakeBell',rubber,shell(-347,338,[(33,-320),(58,-320),
        (58,-310),(42,-265),(37,-217),(31,-217),(31,-275),(33,-320)],.76))
    add('Heating','AirFlap','7a9298',cyl((-286,-347,338),(-282,-347,338),60,32))
    add('Heating','VacuumCan','7d9198',cyl((-229,-417,311),(-229,-417,359),44),
        cyl((-229,-417,345),(-229,-417,350),49),
        cyl((-229,-417,312),(-276,-374,329),6),
        box((-229,-403,305),(33,62,12)))
    add('Heating','ChangeoverValve',rubber,box((-204,-402,295),(23,41,24)),
        *tube([(-229,-417,359),(-215,-427,370),(-204,-427,310),(-204,-408,295)],6))

    for (kind,name,color),items in parts.items():
        assert all(item.is_volume for item in items),name
        yield kind,name,color,items
