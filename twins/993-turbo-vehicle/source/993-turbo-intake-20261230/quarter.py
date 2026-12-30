"""Quarter-glass scoops from the supplied reference views, projected onto the 993 study."""
import numpy as np
import trimesh as tm
from finish import Surface, oval, ribbon, strip


def install(proxy,shell):
    flank=Surface(shell,1)
    def add(name,colour,part):
        assert np.isfinite(part.vertex_normals).all() and part.area_faces.min()>1e-7,name
        proxy('Intake',name,colour,[part,part.copy().apply_scale([1,-1,1])],
              'Illustrative paired quarter-panel installation. Window cuts, seals and attachment geometry unmeasured.')

    # Same rounded intersection as the side glazing in the viewer, aft of the B pillar.
    def joint(a,b,r):
        return np.minimum(a,b)-.25*np.maximum(0,r-abs(a-b))**2/r
    def edge(x,z):
        roof=1165-.000108*(x+1370)**2-.00046*np.maximum(-x-1770,0)**2
        belt=809-.023*(x+1420)+.00009*np.maximum(-x-1710,0)**2
        return joint(joint(roof-z,z-belt,68),-x-1698-.249*(z-810),15)

    # Nest the window, moulding and mouth contours about one pole.
    def contour(margin,mouth=False):
        theta=np.linspace(0,2*np.pi,64 if mouth else 256,endpoint=False)
        dx,dz=np.cos(theta),np.sin(theta)
        lo,hi=0,550
        for _ in range(22):
            d=(lo+hi)/2
            x,z=-2160+d*dx,932+d*dz
            inside=edge(x,z)-margin
            if mouth:inside=joint(inside,-x-2084-.14*(z-940),47)
            lo,hi=np.where(inside>0,d,lo),np.where(inside>0,hi,d)
        return flank(np.c_[z,x],0)

    # Radiused alloy reveal seated on a deeper black surround.
    def surround(profile):
        return strip(np.array([contour(m)+[0,y,0] for m,y in profile]))
    # Share samples through the turn of the rear fender to keep the gasket under the trim.
    moulding=[(10,6.2),(9,7.5),(7,8.5),(5,8.5),(3,8.5),(1,8.5),(0,8.5),(-2,7),(-3,6.2)]
    add('QuarterRubber','14191a',surround([(14,2),(13,5)]+[(m,4.5) for m,_ in moulding]+[(-6,4),(-7,-2)]))
    add('QuarterBright','c6c5bc',surround(moulding))

    mouth=contour(24,True)
    rim=contour(14)
    # Recess the forward part of the glazing into the duct instead of adding a scoop on top.
    def recess(ring):
        x,y,z=ring.T
        t=np.clip((-x-1770)/320,0,1)**2*np.clip((x+2230)/118,0,1)
        t*=np.clip((edge(x,z)-14)/47,0,1)
        return np.c_[x,y+2-.78*t*(y-547),z]
    lip=recess(mouth)
    inset=np.stack([np.interp(np.arange(256)/4,np.arange(64),a,period=64) for a in lip.T],axis=1)
    glass=[inset]
    for t in np.linspace(0,1,25)[1:]:
        x,_,z=((1-t)*inset+t*rim).T
        glass.append(recess(flank(np.c_[z,x],0)))
    add('QuarterGlass','314e52',strip(np.array(glass)))
    end=oval([-2160,536,948],[79,0,0],[0,0,53])
    assert np.all(lip[:,1]>end[:,1])
    shadow=strip(np.array([.85*lip+.15*end,lip]))
    add('QuarterShadow','0b1012',tm.util.concatenate([shadow,ribbon(np.vstack([lip,lip[0]]),2.8,10)]))
    add('CarbonSocket','191d20',strip(np.array([end,.65*lip+.35*end,.85*lip+.15*end])))
