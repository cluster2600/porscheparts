"""Fresh air window pair, quarter-domain suction diagnostic. Coordinates in mm."""
import json
from pathlib import Path
import sys

import numpy as np
from scipy.ndimage import label, binary_dilation

from prepare import write_mesh
from foam_fields import write_fields

here=Path(__file__).resolve().parent
side=json.loads((here.parent/"geometry/inlet.json").read_text())["side"]
model=json.loads((here.parents[1]/"flat-fan-study/results.json").read_text())["300"]["model"]


def mid(a):
    return .5*(a[1:]+a[:-1])


def domain(h,roof,extension):
    # Symmetric quarter, break at window lip, runner tip and inlet plane.
    def grid(*points):
        segments=[np.linspace(a,b,max(1,round((b-a)/h))+1)[:-1] for a,b in zip(points,points[1:])]
        return np.r_[*segments,points[-1]]
    x,y,z=grid(0,550),grid(0,166,350),grid(164,200,294,300,roof)
    Z,Y,X=np.meshgrid(mid(z),mid(y),mid(x),indexing="ij")
    housing=(np.hypot(X,Y)<157)&(Z<294)
    tubes=(np.hypot(X-215,np.minimum(Y,abs(Y-118)))<23)&(Z<200)
    fluid=~(housing|tubes)
    assert label(fluid)[1]==1
    if extension:
        annulus=(np.hypot(X,Y)<model["radius"])&(np.hypot(X,Y)>model["hub"])
        # Preserve one wall cell even where the nominal 7 mm lip is sub-grid.
        lip=binary_dilation(annulus)&~annulus
        fluid[lip & (Z<294)]=False
        fluid|=annulus & (Z>=294-extension)
        assert not (binary_dilation(annulus)&fluid&~annulus&(Z<294)).any()
    assert label(fluid)[1]==1
    return x,y,z,fluid


def generate(case,h,roof,extension,half_width=166):
    x,y,z,fluid=domain(h,roof,extension)
    def patch(cx,cy,cz):
        if cx==0 or cy==0: return "sym"
        if cz==294-extension and model["hub"]<np.hypot(cx,cy)<model["radius"]: return "feed"
        if cx==550 and np.hypot(max(0,cy-half_width+22),max(0,abs(cz-232)-46))<22: return "window"
        return "walls"
    patches,feed,cells=write_mesh(case,fluid,x,y,z,["feed","window","sym"],patch,symmetry=("sym",))
    assert cells<200000
    area=4*len(feed)*x[1]*y[1]*1e-6
    assert abs(area/(np.pi*(150**2-89.3**2)*1e-6)-1)<.04
    window=4*sum(dz*dy for zc,dz in zip(mid(z),np.diff(z)) for yc,dy in zip(mid(y),np.diff(y))
                 if patch(550,yc,zc)=="window")*1e-6
    expected=side["section_area_m2"]+4*(half_width-166)*136e-6
    assert abs(window/expected-1)<.02
    speed=side["q_m3_s"]/area
    write_fields(case,patches,np.full(len(feed),speed),symmetry=("sym",))
    # 'feed' names the prescribed velocity patch in the shared writer, here the extraction plane.
    for name,old,new in [("p","window { type fixedValue; value uniform 0;",
                         "window { type totalPressure; p0 uniform 0; value uniform 0;"),
                        ("k","feed { type fixedValue; value uniform 15;","feed { type zeroGradient;"),
                        ("omega","feed { type fixedValue; value uniform 500;","feed { type zeroGradient;")]:
        path=case/"0"/name
        initial=path.read_text()
        assert initial.count(old)==1
        path.write_text(initial.replace(old,new))
    values=dict(extraction_mm=294-extension,h_target_mm=h,roof_mm=roof,cells=cells,window_m2=window,annulus_m2=area,
                speed_m_s=speed,feed_faces=len(feed),window_faces=len(patches["window"]))
    (case/"input.json").write_text(json.dumps(values,indent=2)+"\n")
    print(values)


if __name__=="__main__":
    base=Path(sys.argv[1])
    variant=sys.argv[2:]
    assert variant in ([],["--extended"],["--wide"],["--raised"],["--both"])
    grids=[("coarse",12),("medium",9),("fine",7)]
    if variant:
        grids.append(("refined",6))
    for name,h in grids:
        generate(base/name,h,378 if variant in (["--raised"],["--both"]) else 336,94 if variant else 0,
                 330 if variant in (["--wide"],["--both"]) else 166)
