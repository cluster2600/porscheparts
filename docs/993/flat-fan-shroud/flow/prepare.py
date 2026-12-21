"""Build a cell-centred Cartesian approximation of the checked PicoGK fluid STL."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import vtk
from scipy.ndimage import label
from vtk.util.numpy_support import vtk_to_numpy

from foam_fields import listing, write_fields
from report import ports, reduce_case
from match import match, trade, f

study = Path(__file__).resolve().parents[1]


def mask(file, ref, h):
    if (hashlib.sha256(file.read_bytes()).hexdigest() != ref["checked_sha256"]
            or ref["regions"] != 1 or ref["open_or_nonmanifold"] or ref["min_triangle"] <= 0):
        raise ValueError("Unverified air volume")
    stl = vtk.vtkSTLReader()
    stl.SetFileName(str(file))
    stl.Update()
    assert np.allclose(stl.GetOutput().GetBounds(), ref["bounds"])
    height = ref["bounds"][5]
    # Resolve the 4 mm bottom plate with its own cell layer on every grid.
    nx, ny = 2*int(np.ceil(325/h)), 2*int(np.ceil(194/h))
    nz = round((height-4)/h)
    x = (np.arange(nx+1)-nx/2)*h
    y = (np.arange(ny+1)-ny/2)*h
    z = np.r_[0,np.linspace(4,height,nz+1)]

    def sample(origin, dz, layers):
        stencil = vtk.vtkPolyDataToImageStencil()
        stencil.SetInputConnection(stl.GetOutputPort())
        stencil.SetOutputSpacing(h, h, dz)
        stencil.SetOutputOrigin(x[0]+h/2, y[0]+h/2, origin)
        stencil.SetOutputWholeExtent(0,nx-1,0,ny-1,0,layers-1)
        image = vtk.vtkImageStencilToImage()
        image.SetInputConnection(stencil.GetOutputPort())
        image.SetInsideValue(1)
        image.SetOutsideValue(0)
        image.Update()
        return vtk_to_numpy(image.GetOutput().GetPointData().GetScalars()).reshape(layers,ny,nx).astype(bool)

    dz = z[2]-z[1]
    active = np.vstack((sample(2,4,1),sample(4+dz/2,dz,nz)))
    assert label(active)[1]==1 and label(active[0])[1]==6 and label(active[-1])[1]==1
    volume = float(active.sum(axis=(1,2)) @ np.diff(z)*h*h)
    assert abs(volume/ref["volume_mm3"]-1)<.025
    return active,x,y,z,volume


model=json.loads((study.parent/"flat-fan-study/results.json").read_text())["300"]["model"]
row=next(r for r in trade["best_by_size"] if r["radius_mm"]==model["radius"])
rho=f.load_model(model["radius"]).air_density()


def rematch(case):
    # Re-estimate the quadratic resistance using the last CFD demand at its own input flow.
    previous=json.loads((case/"input.json").read_text())
    assert previous["trial"]=="matched" and previous["layout"]=="tuned" and previous["h_mm"]==6
    assert previous["source_sha256"]==json.loads((study/"checks.json").read_text())["tuned-1"]["air"]["checked_sha256"]
    c=reduce_case(case)
    assert c["max_balance_pct"]<.1 and c["max_window_shift_pct"]<1
    assert np.isclose(-c["mean_m3_s"]["feed"],previous["flow"])
    return match(model,{**previous,**c},row,include_point=True)["point"]


def write_mesh(case,active,x,y,z,patches,identify,*,symmetry=()):
    pts=np.stack(np.meshgrid(z,y,x,indexing="ij"),axis=-1).reshape(-1,3)[:,::-1]
    v=np.arange(len(pts)).reshape(len(z),len(y),len(x))
    corners=np.stack([v[k:k+len(z)-1,j:j+len(y)-1,i:i+len(x)-1][active] for k in (0,1)
                      for i,j in ((0,0),(1,0),(1,1),(0,1))],axis=1)
    used,corners=np.unique(corners.ravel(),return_inverse=True)
    corners=corners.reshape(-1,8)
    pts=pts[used]
    ids=np.full(active.shape,-1)
    ids[active]=np.arange(len(corners))
    padded=np.pad(ids,1,constant_values=-1)
    patch={key:[] for key in patches+["walls"]}
    internal=[]
    for axis,pos,neg in ((2,[1,2,6,5],[0,4,7,3]),(1,[3,7,6,2],[0,1,5,4]),(0,[4,5,6,7],[0,3,2,1])):
        for offset,order in ((-1,pos),(1,neg)):
            adj=np.roll(padded,offset,axis)[1:-1,1:-1,1:-1][active]
            if offset==-1:
                a=np.flatnonzero(adj>=0)
                internal.append(np.column_stack((a,adj[a],corners[a][:,order])))
            walls=np.flatnonzero(adj<0)
            faces=corners[walls][:,order]
            for cell,face,(cx,cy,cz) in zip(walls,faces,pts[faces].mean(axis=1)):
                key=identify(cx,cy,cz)
                patch[key].append((cell,*face))
    inside=np.vstack(internal)
    inside=inside[np.lexsort((inside[:,1],inside[:,0]))]
    boundary=[]
    first=len(inside)
    for key,pairs in patch.items():
        assert pairs
        kind="wall" if key=="walls" else "symmetry" if key in symmetry else "patch"
        boundary.append(f"{key} {{ type {kind}; nFaces {len(pairs)}; startFace {first}; }}")
        first+=len(pairs)
    out=np.vstack(list(patch.values()))
    case.mkdir()
    mesh=case/"constant/polyMesh"
    mesh.mkdir(parents=True)
    def put(name,kind,items):
        (mesh/name).write_text(f"FoamFile\n{{ version 2.0; format ascii; class {kind}; object {name}; }}\n"+listing(items))

    put("points","vectorField",["(%.10g %.10g %.10g)"%tuple(p) for p in pts*.001])
    put("faces","faceList",["4(%d %d %d %d)"%tuple(f) for f in np.vstack((inside[:,2:],out[:,1:]))])
    put("owner","labelList",np.r_[inside[:,0],out[:,0]])
    put("neighbour","labelList",inside[:,1])
    put("boundary","polyBoundaryMesh",boundary)
    feed=pts[np.array(patch["feed"])[:,1:]].mean(axis=1)
    return patch,feed,len(corners)


def generate(source, layout, h, case, trial):
    ref = json.loads((study/"checks.json").read_text())[layout+"-1"]["air"]
    active,x,y,z,volume=mask(source,ref,h)
    point=model["points"][1]
    if trial=="corrected":
        assert layout=="tuned" and h==6
        point=rematch(case.parent/"tuned-matched6")
    if trial=="matched":
        baseline=case.parent/(layout+str(h))
        inputs=json.loads((baseline/"input.json").read_text())
        assert inputs["source_sha256"]==ref["checked_sha256"] and inputs["flow"]==point["flow"]
        assert inputs["h_mm"]==h and "trial" not in inputs
        point=match(model,{**inputs,**reduce_case(baseline)},row,include_point=True)["point"]
    def identify(cx,cy,cz):
        key="walls"
        if cz==z[-1]:
            key="feed"
            assert 86<np.hypot(cx,cy)<155
        if cz==0:
            j=round(cy/120)
            rx = (78 if j==0 else 84) if layout=="tuned" else (74 if layout=="split" else 54)
            ry = {"oval":58,"split":56,"tuned":56}.get(layout,54) if j==0 else 54
            assert abs(j)<=1 and np.hypot((abs(cx)-205)/rx,(cy-120*j)/ry)<1.02
            if layout in ("split","tuned"):
                assert np.hypot(abs(cx)-215,cy-118*j)>33
            key=("L" if cx<0 else "R")+str(j+2)
        return key
    patch,feed,cells=write_mesh(case,active,x,y,z,ports,identify)
    profile=point["exit_profile"]
    speed=np.interp(np.hypot(feed[:,0],feed[:,1]),[e["radius_mm"] for e in profile],
                    [e["axial_velocity_m_s"] for e in profile])
    speed*=point["flow"]/(speed.sum()*(h*.001)**2)
    swirl_deg = 5 if trial=="swirl" else 0
    bank_pa = 250 if trial=="bank" else 0
    tangent = np.tan(np.radians(swirl_deg))*speed
    xy = None
    if swirl_deg:
        xy = feed[:,[1,0]]*[-1,1]*(tangent/np.hypot(feed[:,0],feed[:,1]))[:,None]
    write_fields(case,patch,speed,transverse=xy,left_pressure=bank_pa/rho)
    receipt=dict(layout=layout, h_mm=h, cells=cells, source_sha256=ref["checked_sha256"],
                 volume_error_pct=100*(volume/ref["volume_mm3"]-1), flow=point["flow"],
                 kinetic_m2_s2=float(.5*((speed**2+tangent**2)*speed).sum()/speed.sum()),
                 area_mm2={k:len(patch[k])*h*h for k in ports})
    if trial:
        receipt.update(trial=trial, swirl_deg=swirl_deg, left_pa=bank_pa,
                       rpm=point["rpm"], available_pa=point["pressure_pa"])
    (case/"input.json").write_text(json.dumps(receipt,indent=2)+"\n")
    print(receipt)


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("file",type=Path)
    p.add_argument("layout",choices=("low","tall","oval","split","tuned"))
    p.add_argument("pitch",type=int,choices=(10,8,6))
    p.add_argument("case",type=Path)
    p.add_argument("--trial",choices=("matched","swirl","bank","corrected"))
    a=p.parse_args()
    generate(a.file,a.layout,a.pitch,a.case,a.trial)
