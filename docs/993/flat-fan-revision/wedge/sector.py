"""Body-fitted meridional grid for a two-degree, one-cell OpenFOAM wedge."""
from pathlib import Path
import sys
import json
import numpy as np

from foam_fields import listing,write_fields
from bay.reduce import sha,side

source=Path(__file__).resolve().parents[1]/"intake/Program.cs"
angle=np.deg2rad(2)
levels=(16,32,64)


def make(case,n,linear=False):
    assert sha(source)=="66b3ef9d75ab634835bffda02adbee777dfc54cbe4c0a23887cac717adda890e"
    # Inner meridian follows the ellipsoid. Outer runs up the bell then across the inlet.
    h=2*n
    a=np.arcsin(4/145)
    b=np.arccos(2/89.3)
    t=np.r_[np.full(h,a),np.linspace(a,1.,2*n+1),np.linspace(1.,b,n+1)[1:]]
    zi=np.r_[np.linspace(200,294,h+1)[:-1],290+145*np.sin(t[h:])]
    ri=89.3*np.cos(t)
    zo=np.r_[zi[:h],np.linspace(294,510,2*n-n//4+1),np.linspace(510,530,n//4+1)[1:],np.full(n,530)]
    u=np.clip((zo-294)/216,0.,1.)
    ro=152+39*u*u*(3-2*u)
    ro[4*n:]=np.linspace(191,2,n+1)
    ri[-1]=ro[-1]=2.
    ri[:h+1]=ri[h]
    zi[h]=294.
    def blend(x,y):
        return np.linspace(x,y,n+1,axis=1)
    rad,z=blend(ri,ro),blend(zi,zo)
    xyz=np.stack([np.stack([rad*np.cos(angle/2),s*rad*np.sin(angle/2),z],axis=-1) for s in (-1,1)],axis=2)
    ids=np.arange(xyz.size//3).reshape(xyz.shape[:-1])
    patch={k:[] for k in ("feed","window","walls","rod","front","back")}
    internal=[]
    mouth=[]
    for j in range(5*n):
        for i in range(n):
            start=(n+1)*2
            v=ids[j,i,0]+np.array([0,2,3,1,start,start+2,start+3,start+1])
            own=j*n+i
            def face(key,index,delta=0):
                f=tuple(v[list(index)])
                if key:
                    patch[key].append((own,f))
                else:
                    internal.append((own,own+delta,f))
            if i==0: face("walls",(0,4,7,3))
            if i==n-1:
                face("walls" if j<4*n else "window",(1,2,6,5))
            else:
                face(None,(1,2,6,5),1)
            if j==0: face("feed",(0,3,2,1))
            if j==h-1: mouth.append(len(internal))
            face("rod" if j==5*n-1 else None,(4,5,6,7),n)
            face("front",(0,1,5,4))
            face("back",(2,3,7,6))
    faces=[f for o,b,f in internal]
    owner=[o for o,b,f in internal]
    boundary=[]
    for name,group in patch.items():
        kind=dict(front="wedge",back="wedge",rod="symmetry",walls="wall").get(name,"patch")
        boundary.append(f"{name} {{ type {kind}; nFaces {len(group)}; startFace {len(faces)}; }}")
        faces.extend(f for o,f in group)
        owner.extend(o for o,f in group)
    mesh=case/"constant/polyMesh"
    mesh.mkdir(parents=True)
    def put(name,kind,items):
        (mesh/name).write_text(f"FoamFile\n{{ version 2.0; format ascii; class {kind}; object {name}; }}\n"+listing(items))
    put("points","vectorField",["(%.13g %.13g %.13g)"%tuple(p) for p in xyz.reshape(-1,3)*.001])
    put("faces","faceList",["4(%d %d %d %d)"%f for f in faces])
    put("owner","labelList",owner)
    put("neighbour","labelList",[b for o,b,f in internal])
    put("boundary","polyBoundaryMesh",boundary)
    area=np.pi*(152**2-ri[h]**2)*1e-6
    speed=side["q_m3_s"]/area
    write_fields(case,patch,np.full(n,speed),symmetry=("front","back","rod"))
    if linear:
        scheme=case/"system/fvSchemes"
        old="div(phi,U) bounded Gauss upwind;"
        assert old in scheme.read_text()
        scheme.write_text(scheme.read_text().replace(old,"div(phi,U) bounded Gauss linearUpwind grad(U);"))
    for path in (case/"0").iterdir():
        text=path.read_text()
        for key in ("front","back"):
            text=text.replace(key+" { type symmetry;",key+" { type wedge;")
        if path.name=="p":
            text=text.replace("window { type fixedValue;","window { type totalPressure; p0 uniform 0;")
        if path.name in ("k","omega"):
            old="feed { type fixedValue; value uniform "+("15" if path.name=="k" else "500")+";"
            assert old in text
            text=text.replace(old,"feed { type zeroGradient;")
        path.write_text(text)
    assert len(mouth)==n and len(patch["window"])==len(patch["feed"])==n
    (case/"input.json").write_text(json.dumps(dict(n=n,cells=5*n*n,mouth=mouth,speed=speed,
                                         section_m2=area,source_sha256=sha(source)),indent=2)+"\n")


if __name__=="__main__":
    for mode in ("first","second"):
        for n in levels:
            make(Path(sys.argv[1])/mode/str(n),n,linear=mode=="second")
