"""Estimated rear trim for the private vehicle view. No attachment or optical model."""
import csv
from collections import defaultdict
from pathlib import Path

import numpy as np
import trimesh as tm
from scipy.interpolate import LinearNDInterpolator, RegularGridInterpolator
from scipy.ndimage import gaussian_filter, maximum_filter


def install(proxy, body):
    x, y, z = np.asarray(body.vertices).T
    patches = defaultdict(list)

    # shortcut: drape trim over the visual hull until measured rear panels exist.
    def outer(a, b, h, mask, grid):
        samples = LinearNDInterpolator(np.c_[a[mask], b[mask]], h[mask])
        raw = samples(*np.meshgrid(*grid, indexing='ij'))
        assert np.isfinite(raw).all()
        smooth = gaussian_filter(raw, 2)
        raised = smooth + gaussian_filter(maximum_filter(raw-smooth, 5), 1)
        return RegularGridInterpolator(grid, raised)

    r = np.hypot(x+2550, y)
    angle = np.degrees(np.arctan2(y,-2550-x))
    rear = outer(angle,z,r,(x < -2770) & (z > 212) & (z < 715),
                 (np.arange(-70,71,.5),np.arange(245,666,5)))
    top = outer(y,-x,z,(x < -1890) & (x > -3180) & (z > 620) & (abs(y) < 570),
                (np.arange(-490,491,6),np.arange(1960,3119,6)))

    def panel(name, colour, u, v, surface, reverse=False):
        a,b = np.meshgrid(u, v)
        pts = np.stack(surface(a,b),-1).reshape(-1,3)
        i = np.arange(a.size).reshape(a.shape)[:-1,:-1].ravel()
        f = np.vstack([np.c_[i,i+1,i+1+len(u)],np.c_[i,i+1+len(u),i+len(u)]])
        m = tm.Trimesh(pts,f[:,::-1] if reverse else f,process=False)
        assert np.isfinite(pts).all() and m.area_faces.min() > 1e-7, name
        patches[name,colour].append(m)

    def back(a,h,offset):
        radius = rear((a,h))+offset
        return -2550-radius*np.cos(np.radians(a)),radius*np.sin(np.radians(a)),h

    step = np.linspace
    # The angular cut follows the two-view lamp corner and upper termination.
    def lens(name,col,lo,hi,bottom,cap,out,segments,rows=2):
        def surface(a,t):
            f = np.abs(a)/65
            az = a - np.sign(a)*f**4*(4.6*t*t)
            height = 519 + 3*f + (105 + 3*f)*t
            return back(az,height,out+2.5*np.sin(t*np.pi))
        panel('Rear'+name,col,step(lo,hi,segments+1),step(bottom,cap,rows+1),surface,True)

    lens('SealLamp','230e13',-65,65,-.04,1.06,3,152,15)
    lens('LensReflector','861329',-41,41,.02,.98,5,96,12)
    for s in (-1,1):
        def pair(name,col,a,b,base,cap,depth,n=12,rows=2):
            lens(name,col,*sorted([s*a,s*b]),base,cap,depth,n,rows)
        pair('LensBrake','c40b1b',41.4,52.2,.03,.97,5.5,17,10)
        pair('LensCorners','710d19',52.5,64.5,.03,.97,5.5,16,10)
        pair('LensFog','b70e22',36.2,40.5,.13,.90,7,8,8)
        pair('SealReverse','5d2126',29,35.8,.18,.68,7,10,5)
        pair('LensReverse','dfdad0',29.4,35.4,.23,.63,8,10,5)
        for frac in (.31,.41,.51):
            pair('LensPrisms','968a83',29.4,35.4,frac,frac+.018,8.8)
        for frac in (.16,.28,.40,.52,.64,.76,.88):
            pair('LensOptics','eb3738',42.1,51.8,frac,frac+.017,6.2)
        for frac in (.21,.34,.47,.60,.73,.86):
            pair('LensFluting','a92529',53.1,63.1,frac,frac+.025,6.3)
    for frac in (.09,.89):
        lens('LensEdge','c22a30',-41,41,frac,frac+.024,6.5,86)

    # A subdued moulded inscription. Each stroke follows the reflector curvature.
    glyphs = ['abefg','abcdef','abefgr','acdfg','adef','bcefg','adefg']
    strokes = dict(a=(0,7,8,8), b=(7,4,8,7), c=(7,1,8,4), d=(0,0,8,1),
                   e=(0,1,1,4), f=(0,4,1,7), g=(0,3.5,8,4.5), r=(6,0,7,3.5))
    for i,glyph in enumerate(glyphs):
        for ch in glyph:
            l,bot,right,high = strokes[ch]
            u = step(l,right,6) if right-l>1 else [l,right]
            def mark(a,t):
                if ch=='r':
                    a = a + 1-1.15*t
                az = (3-i)*6.95-(a-4)*.7
                return back(az,554+t*4,9)
            panel('RearSealScript','5c0b1a',u,step(bot,high,3),mark)

    # A blank recessed-looking panel, with no identifier or dealer artwork.
    for name,col,w,base,cap,d in [('RearSealPlate','190e11',24,257,414,4),
                                 ('RearMetalFrame','817b78',21.6,273,404,7),
                                 ('RearSealInset','101419',21,281,398,9)]:
        panel(name,col,step(-w,w,55),step(base,cap,14),lambda a,h:back(a,h,d),True)

    # Four longitudinal tracks from two photographs. Mirror the three outer tracks.
    with (Path('../993-turbo-20261226/body')/'features.csv').open() as f:
        points = {r['feature']: [float(r[k+'_mm']) for k in 'xyz'] for r in csv.DictReader(f)}
    for j in range(7):
        for track in range(-3,4):
            anchor,lateral,height = points[f'slot_{abs(track)}_{j}']
            cy = np.sign(track)*lateral
            depth = (15,15,14,13,12,11,10)[j]
            def xy(u,v):
                width = 53 if abs(track)<3 else 45
                yy = cy+u*width*(1-.08*v**6)
                xx = -anchor + depth*v*(1-.18*u**8) - (yy-cy)*track*.022
                return yy,xx
            # A shallow sloping face suppresses the hull's twelve-mm grid ripple.
            yy,xx = xy(*np.meshgrid(step(-1,1,11),step(-1,1,5)))
            slope = lambda a,b: -.04*track*(a-cy)-.21*(b+anchor)
            support = np.max(top((yy,xx))-slope(yy,xx))
            assert abs(support-height) < 25
            def slot(u,v,lift):
                yy,xx = xy(u,v)
                return -xx, yy, np.minimum(top((yy,xx))+5,support+slope(yy,xx))+lift
            panel('RearSealSlots','0a0d10',step(-1,1,11),step(-1,1,5),lambda u,v:slot(u,v,3))
            panel('RearPaintLip','c91419',step(-1,1,11),[.92,1.26],lambda u,v:slot(u,v,4+3*(1.26-v)))
            panel('RearMetalGrille','495055',step(-.97,.97,9),[-.25,-.14],lambda u,v:slot(u,v,4))
    for name,c,w,d0,d1,h in [('RearSealUpper','2b1115',365,2058,2095,4),
                             ('RearLensUpper','be1422',352,2064,2088,6)]:
        panel(name,c,step(-w,w,51),step(d0,d1,5),lambda yy,xx:(-xx,yy,top((yy,xx))+h))

    # Wheel-side exhaust silhouettes only. Detailed mechanical outlets stay separate.
    def tips(name,col,rings):
        for side in (-1,1):
            def tip(a,t):
                xx,zz,scale = np.asarray(rings)[t].transpose(2,0,1)
                return xx,side*628+62*scale*np.cos(a),zz+37*scale*np.sin(a)
            panel(name,col,step(0,2*np.pi,49),np.arange(len(rings)),tip,True)
    tips('RearMetalTips','bcbab6',[(-3084,211,.84),(-3126,205,1),(-3166,203,1),(-3171,203,.975),(-3172,203,.89)])
    tips('RearSealBores','111316',[(-3172,203,.89),(-3169,203,.86),(-3165,203,.83),(-3165,203,.002)])
    tips('RearSealReturn','47454a',[(-2930,249,.66),(-3016,224,.72),(-3084,211,.84)])
    for (name,colour),meshes in patches.items():
        proxy('Trim',name,colour,meshes,'Rear fascia visualization only. See tail.md for observations and limits.')
