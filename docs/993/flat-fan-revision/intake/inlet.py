"""Sample the axial inlet from the private PicoGK air solid and reuse the bay CFD stations."""
from pathlib import Path
import json
import sys

import numpy as np
import trimesh
from scipy.ndimage import label
import vtk
from vtk.util.numpy_support import vtk_to_numpy

from prepare import write_mesh
from foam_fields import write_fields
from bay.reduce import check, sha, side, source

here=Path(__file__).resolve().parent
levels=(8,6,5,4)


def audit(out):
    data={}
    for name in ("Bell","Spinner","Lid","Air"):
        file=out/"mesh"/(name+".stl")
        mesh=trimesh.load_mesh(file)
        mesh.update_faces(mesh.area_faces>0)
        mesh.remove_unreferenced_vertices()
        assert mesh.is_volume and mesh.body_count==1
        assert mesh.euler_number=={"Bell":0,"Spinner":2,"Lid":-64,"Air":2}[name]
        data[name]=dict(sha256=sha(file),volume_mm3=mesh.volume,triangles=len(mesh.faces),
                        bounds_mm=mesh.bounds.tolist())
        if name!="Air":
            mesh.export(out/"final"/file.name)
            data[name]["output_sha256"]=sha(out/"final"/file.name)
    return data


def domain(out,h,ref):
    path=out/"mesh/Air.stl"
    assert sha(path)==ref["sha256"]
    reader=vtk.vtkSTLReader()
    reader.SetFileName(str(path))
    reader.Update()
    x=np.arange(0,200+h,h,dtype=float)
    n=len(x)-1
    def fluid(lo,hi):
        count=1 if lo==294 else round((hi-lo)/h)
        dz=(hi-lo)/count
        stencil=vtk.vtkPolyDataToImageStencil()
        stencil.SetInputConnection(reader.GetOutputPort())
        stencil.SetOutputSpacing(h,h,dz)
        stencil.SetOutputOrigin(h/2,h/2,lo+dz/2)
        stencil.SetOutputWholeExtent(0,n-1,0,n-1,0,count-1)
        image=vtk.vtkImageStencilToImage()
        image.SetInputConnection(stencil.GetOutputPort())
        image.SetInsideValue(1)
        image.SetOutsideValue(0)
        image.Update()
        return vtk_to_numpy(image.GetOutput().GetPointData().GetScalars()).reshape(count,n,n).astype(bool)
    # Same annular measurement plane and adjacent layer spacing as bay.reduce.fan_plane.
    air=np.vstack((fluid(294,300),fluid(300,530)))
    z=np.r_[294,np.linspace(300,530,round(230/h)+1)]
    error=100*(4*air.sum(axis=(1,2))@np.diff(z)*h*h/ref["volume_mm3"]-1)
    assert abs(error)<1 and label(air)[1]==1
    r=np.hypot(x[:-1]+h/2,(x[:-1]+h/2)[:,None])
    extension=(r>89.3)&(r<150)
    assert np.all(air[0][extension])
    ns=round(94/h)
    active=np.vstack((np.broadcast_to(extension,(ns,n,n)),air))
    return x,np.r_[np.linspace(200,294,ns+1)[:-1],z],active,error


def generate(out,h,ref):
    case=out/str(h)
    x,z,active,error=domain(out,h,ref)
    def patch(a,b,c):
        if a==0 or b==0: return "sym"
        if c==200: return "feed"
        if c==530: return "window"
        return "walls"
    patches,feed,cells=write_mesh(case,active,x,x,z,["feed","window","sym"],patch,symmetry=("sym",))
    area=4*len(feed)*h*h*1e-6
    entry=4*len(patches["window"])*h*h*1e-6
    assert abs(area/(np.pi*(.15**2-.0893**2))-1)<.025 and abs(entry/(np.pi*.191**2)-1)<.01
    speed=side["q_m3_s"]/area
    write_fields(case,patches,np.full(len(feed),speed),symmetry=("sym",))
    for name,old,new in [("p","window { type fixedValue; value uniform 0;",
                         "window { type totalPressure; p0 uniform 0; value uniform 0;"),
                        ("k","feed { type fixedValue; value uniform 15;","feed { type zeroGradient;"),
                        ("omega","feed { type fixedValue; value uniform 500;","feed { type zeroGradient;")]:
        path=case/"0"/name
        text=path.read_text()
        assert text.count(old)==1
        path.write_text(text.replace(old,new))
    meta=dict(extraction_mm=200,h_target_mm=h,cells=cells,window_m2=entry,annulus_m2=area,
              speed_m_s=speed,feed_faces=len(feed),window_faces=len(patches["window"]),
              air_sha256=ref["sha256"],air_volume_error_pct=error)
    print(meta,flush=True)
    (case/"input.json").write_text(json.dumps(meta,indent=2)+"\n")


def reduce(out):
    build=json.loads((out/"geometry.json").read_text())
    assert build["source_sha256"]==sha(here/"Program.cs")
    cases=[check(out/str(h),True) for h in levels]
    for h,c in zip(levels,cases,strict=True):
        assert c["mesh"]["air_sha256"]==build["parts"]["Air"]["sha256"] and c["mesh"]["h_target_mm"]==h
    loss=np.array([[r["mouth"]["loss_pa"] for r in c["history"]] for c in cases])
    change=100*abs(loss[-2,-1]/loss[-1,-1]-1)
    shift=100*abs(loss[:,-2]/loss[:,-1]-1)
    stable=max(c["max_imbalance_pct"] for c in cases)<.1 and max(shift)<1
    return dict(**build,window_sha256=sha(source),flow_m3_s=side["q_m3_s"],cases=cases,
                pressure_change_pct=change,pressure_shift_pct=shift.tolist(),
                mouth_checks_pass=bool(stable and change<3),installed_verified=False)


if __name__=="__main__":
    root=Path(sys.argv[1])
    if sys.argv[2:]==["--build"]:
        (root/"final").mkdir()
        build=dict(source_sha256=sha(here/"Program.cs"),parts=audit(root))
        (root/"geometry.json").write_text(json.dumps(build,indent=2)+"\n")
        for h in levels:
            generate(root,h,build["parts"]["Air"])
    else:
        assert len(sys.argv)==2
        print(json.dumps(reduce(root),indent=2,allow_nan=False))
