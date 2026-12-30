"""Static display envelopes in the previous M64 engine frame. See supports.md."""
from collections import defaultdict
import numpy as np
import trimesh as tm
from systems import axis, box, cyl, loft


def pad(x, thickness, polygon):
    pts=[[x+u,y,z] for u in (-thickness/2,thickness/2) for y,z in polygon]
    return tm.convex.convex_hull(np.array(pts))


def shapes():
    groups=defaultdict(list)
    def add(kind,name,color,*parts):
        groups[kind,name,color].extend(parts)

    silver='beccd3'; iron='607585'; seal='364653'
    for s in (1,-1):
        # Same chain reference planes and straight runs as systems.shapes().
        x=29.5*s-(213.5 if s>0 else 209.3)
        path=[(36,-171),(266,-111),(364,-66),(386,-34),(386,22),
              (348,59),(293,65),(41,-13)]
        polygon=[(s*y,z) for y,z in path]
        add('ChainBoxes','ChainCastings',iron,pad(x+16,5,polygon))
        add('ChainBoxes','TimingGaskets',seal,pad(x-17,2,polygon))
        add('ChainBoxes','TimingLids','95aab8',pad(x-21,6,polygon))
        for i,(y,z) in enumerate(polygon):
            y1,z1=polygon[(i+1)%len(polygon)]
            add('ChainBoxes','CastEdges',iron,
                loft((x,y,z),(x,y1,z1),(34,5,5),(34,5,5)))
            add('ChainBoxes','TimingBeads',silver,
                cyl((x-25,y,z),(x-25,y1,z1),6,10))
            add('ChainBoxes','LidBosses',silver,
                cyl((x-31,y,z),(x-20,y,z),17))
            add('ChainBoxes','LidNuts',seal,
                cyl((x-36,y,z),(x-30,y,z),11,6))
        for y in (106,187,272,344):
            bottom=-170+.257*(y-36) if y<=266 else -110+.456*(y-266)
            top=-14+.306*(y-41) if y<=293 else 65-.106*(y-293)
            add('ChainBoxes','CastRibs',silver,cyl((x-24,y*s,bottom),(x-24,y*s,top),7,10))
        add('ChainBoxes','CastRibs',silver,cyl((x-24,40*s,-86),(x-24,384*s,13),7,10))

        # Upper tensioning blade on the left, lower on the right.
        for side in (-1,1):
            def along(t,offset):
                return np.array([x,s*axis*t,-103+98*t+side*(40+7*t+offset)])
            tension=side==s
            points=[along(t,10+(66*(t-.56)**2 if tension else 0))
                    for t in np.linspace(.27,.84,9)]
            for p,q in zip(points,points[1:]):
                add('Guides','TensionerShoes' if tension else 'ChainRails',
                    'bf8545' if tension else 'c5a478',loft(p,q,(18,3,8),(18,3,8)))
            pivot=points[-1]
            add('Guides','GuidePivots',silver,cyl(pivot-[13,0,0],pivot+[13,0,0],15))
            if tension:
                base=along(.55,36)
                add('Guides','ChainPlungers','748896',
                    cyl(base,along(.55,20),19),cyl(along(.55,20),along(.55,10),11),
                    box(base,(24,34,6)))
                for h in (22,26,30):
                    add('Guides','AdjusterBands',silver,cyl(along(.55,h),along(.55,h+1.6),21))
        add('Guides','BridgeFeed','b69460',
            cyl((x,267*s,55),(x,267*s,78),12),
            cyl((x,267*s,78),(x+45,267*s,78),12))

        # Schematic load path around the belt end. No engine-side hole pattern.
        add('Carrier','CarrierWeb','475863',
            pad(-373,11,[(0,-126),(s*154,-102),(s*361,-12),(s*361,10),(0,-48)]))
        for h0,h1 in [(-48,10),(-126,-12)]:
            p=(-370,0,h0)
            q=(-370,s*154,-102 if h0==-126 else -23)
            end=(-370,s*361,h1)
            add('Carrier','CarrierLips',iron,
                loft(p,q,(28,4,6),(28,4,6)),loft(q,end,(28,4,6),(28,4,6)))
        add('Carrier','SupportPlate',iron,
            pad(-352,12,[(0,-157),(s*112,-142),(s*126,-80),(s*77,-47),(s*45,-87),(0,-91)]),
            loft((-350,s*86,-122),(-230,s*83,-117),(8,46,51),(8,32,37)))
        for h in (-66,-105):
            add('Carrier','CarrierBolts',silver,cyl((-387,s*79,h),(-378,s*79,h),15,6),
                cyl((-379,s*79,h),(-350,s*79,h),10))
        y=s*361
        add('Carrier','SupportEnds',iron,cyl((-370,y,-22),(-370,y,16),38),
            cyl((-370,y,-32),(-370,y,-22),20,6))
        add('Carrier','MountCores',silver,cyl((-370,y,16),(-370,y,42),14),
            cyl((-370,y,40),(-370,y,52),73,36),cyl((-370,y,103),(-370,y,112),62,36))
        add('Carrier','MountElastomer',seal,cyl((-370,y,52),(-370,y,103),78,36),
            cyl((-370,y,71),(-370,y,89),82,36))
        for sign in (-1,1):
            add('Carrier','MountTabs',iron,box((-370,y+sign*40,82),(29,36,9)),
                cyl((-370,y+sign*50,86),(-370,y+sign*50,94),14,6))

    for (kind,name,color),items in groups.items():
        assert all(part.is_volume for part in items),name
        yield kind,name,color,items
