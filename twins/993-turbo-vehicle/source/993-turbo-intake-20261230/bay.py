"""Illustrative M64/60 upper engine dress in the assembled vehicle, mm in engine frame."""
import numpy as np
import trimesh as tm
from cabin import contour
from finish import Surface, ribbon, strip
from fittings import bolt, orient, ring
from rims import ring as revolve
from systems import box, cyl


def install(proxy,shell,shift):
    def add(name,colour,parts,note):
        m=tm.util.concatenate(parts).apply_translation(shift)
        assert m.is_volume and np.isfinite(m.vertex_normals).all(),name
        proxy('Bay',name,colour,[m],note)

    # shortcut: line the browser section on the outer hull until the inner wings are surveyed.
    top=Surface(shell,2)
    y=np.linspace(-510,510,123)
    header=top(np.c_[-2641+.0002*y*y,y],-6)
    x=np.linspace(header[-1,0]-5,-3113,87)
    flank=top(np.c_[x,np.full_like(x,510)],-6)
    aft=Surface(shell.copy().apply_scale([-1,1,1]),0)
    sill=aft(np.c_[y[1:-1],np.full_like(y[1:-1],634)],-8)*[-1,1,1]
    border=np.vstack([header,flank,sill[::-1],flank[::-1]*[1,-1,1]])
    inside=border.copy()
    inside[:,0]=np.interp(border[:,0],[-3230,-3113,-2580],[-3160,-3075,-2420])
    inside[:,1]*=.93
    inside[:,2]=420
    inset=border.copy()
    inset[:,0]+=np.interp(border[:,0],[-3110,-3030,-2710,-2630],[38,0,0,-16])
    inset[:,1]*=.952
    inset[:,2]-=11
    seal=ribbon(np.vstack([inset,inset[0]]),7,12)
    # Keep the forward side open above the cooler instead of inventing a firewall.
    liner=strip(np.array([border,inset,inside]))
    forward=np.flatnonzero(np.abs(y[:-1])<435)
    keep=np.ones(len(border)*2,bool)
    keep[len(border)+forward]=False
    liner.update_faces(np.tile(keep,2))
    assert np.isfinite(liner.vertex_normals).all() and liner.area_faces.min()>1e-6
    proxy('Liner','SectionLip','171c20',[seal,liner],'Cutaway rim and internal shadow screen only. No bulkhead inferred.')
    # PET 107-45, items 1, 2 and 18. Keep the existing twin core positions and sender.
    def panel(x,y,w,d,z,h,e=.22):
        return contour([(q,x,y,w,d) for q in (z,z+h)],e,48)
    openings=[panel(33,s*170,240,235,380,36,.10) for s in (-1,1)]
    slots=[panel(27,s*347,143,42,380,36,.49) for s in (-1,1)]
    holes=[cyl((102,0,380),(102,0,416),60,48),
           *[cyl((119,s*327,380),(119,s*327,416),21,32) for s in (-1,1)]]
    guide=tm.boolean.difference([panel(22,0,318,802,392,3),*openings,*slots,*holes],engine='manifold')
    # Preserve the sensor lead exiting across the forward rim.
    lip=tm.boolean.difference([panel(22,0,318,802,395,5),panel(22,0,307,791,392,10),
                               box((180,61,398),(22,25,10))],engine='manifold')
    add('AirGuide','22282e',[guide,lip,box((-103,0,388),(8,567,8))],'107-45. Apertures follow the PET silhouette, scaled to the displayed cores.')
    add('GuideSeal','10151a',[box((176,-159,402),(8,409,4)),box((20,-397,402),(257,8,4))],
        '107-45/18. Illustrative sealing strip along two adjacent edges.')
    backing=[]
    fins=[]
    ridges=[]
    for s in (-1,1):
        backing.append(box((33,s*170,370),(250,241,1.8)))
        for x in -97+np.arange(2,34)*7.43:
            ridges.append(box((x,170*s,374),(2.2,241,7)))
        for y in np.arange(54,287,3.3):
            fins.append(box((33,s*y,372.5),(248,.8,3.4)))
    add('CoreDepth','10151a',backing,'Dark backing below the visible fin texture.')
    add('CoreFins','676f72',fins,'Fin pitch is illustrative. No flow area inferred.')
    add('CoreRibs','828a8f',ridges,'Follows the existing channel spacing. One intercooler, two exposed banks.')

    # 107-45/19..21. Dress the existing pressure lines without changing their stations.
    hose=[]
    clamps=[]
    fasteners=[]
    for s in (-1,1):
        path=np.array([[-28,442*s,-15],[-28,442*s,74],[-10,420*s,196],[10,354*s,278]],float)
        # End the ribbed finish short of the existing tank union and clamp.
        path[-1]+=.35*(path[-2]-path[-1])
        for a,b in zip(path,path[1:]):
            axis=b-a
            length=np.linalg.norm(axis)
            profile=[(25,0),(27,0)]
            for t in np.linspace(0,length,round(length/10)+1)[:-1]:
                profile.extend([(27,t+1),(30,t+3),(30,t+6),(27,t+8)])
            profile.extend([(27,length),(25,length),(25,0)])
            hose.append(orient(revolve(profile,28),a,axis))
        for p,q,d,w in [(path[-1],path[-2],62,12),(path[0],path[1],58,9)]:
            axis=(q-p)/np.linalg.norm(q-p)
            c=p+15*axis
            clamps.append(ring(c,axis,d-4,d+3,w))
            fasteners.append(cyl(c+[-d/2-3,-11,0],c+[-d/2-3,11,0],9,12))
    add('ChargeBellows','202528',hose,'107-45/19. Corrugated visual sleeves over existing risers, both sides estimated.')
    add('HoseBands','b3b5b3',clamps,'107-45/20 and 21. Catalogue band widths only. Diameters estimated.')

    # Blower coupling and vacuum socket follow the cross tubes in outlets.py.
    collars=[]
    ribs=[]
    for s,end,z,d in [(1,265,351,80),(-1,248,348.5,73)]:
        axis=np.array([0,s,0. if s==1 else 5/95])
        for y in np.linspace(164,end-8,11):
            c=np.array([-229,s*y,z+(abs(y)-200)*axis[2]])
            ribs.append(ring(c,axis,d-1,d+5,3.6))
        for y in [157,end]:
            c=np.array([-229,s*y,z+(y-200)*axis[2]])
            collars.append(ring(c,axis,d-2,d+7,8))
            fasteners.append(cyl(c+[-d/2-4,0,-8],c+[-d/2-4,0,8],8,10))
    add('HeaterBoots','252b30',ribs,'Visual texture on both upper air branches.')
    add('HeaterCollars','a4acae',collars,'Illustrative coupling bands at the blower and the vacuum socket.')
    add('BandHardware','b59c71',fasteners,'Screw housings. Unmeasured orientations.')

    # Leave the blade tips, centre and drive belts clear of the stationary housing lip.
    add('FanHousing','b5bbbc',[orient(revolve([(127,0),(127,4),(134,4),(137,2),(137,-2),
        (135,-4),(129,-4),(127,0)]),(-282,0,229),[1,0,0])],
        'Static rolled highlight on the existing fan housing.')
    add('BlowerFlange','546068',[ring((-314,345,315),[1,0,0],63,84,6),
        ring((-272,345,315),[1,0,0],108,128,5)],'Raised rings on the left auxiliary blower.')
    add('BlowerFasteners','bbc0be',[bolt((-275,345+61*np.cos(a),315+61*np.sin(a)),[1,0,0],5,9)
        for a in np.arange(6)*np.pi/3],'Indicative cover fasteners on the blower. Count and pattern unknown.')
