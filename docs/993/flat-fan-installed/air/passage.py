"""CPU sector of one unmeasured PicoGK fin pitch. Both half-planes are symmetry cuts."""
import hashlib
import json
from pathlib import Path
import sys

import numpy as np
from scipy.ndimage import label
import vtk
from vtk.util.numpy_support import vtk_to_numpy

from prepare import write_mesh
from foam_fields import write_fields

here = Path(__file__).resolve().parent


def section(meshes, kind, level, extended):
    # X starts at a fin centre and ends halfway to the next fin. Y runs from centre to baffle.
    station, pitch, gap = {"Barrel": (147,10,5), "Head": (238,8,13)}[kind]
    assert level in (1,2,3)
    audit = json.loads((here.parent/"geometry/results.json").read_text())
    assert not audit["fit_verified"] and not any(audit["interfaces"].values())
    ref = audit["prototypes"][kind]
    file = meshes/(kind+".stl")
    if hashlib.sha256(file.read_bytes()).hexdigest()!=ref["sha256"]:
        raise ValueError("Unrecognised PicoGK geometry")
    stl=vtk.vtkSTLReader()
    stl.SetFileName(str(file))
    stl.Update()
    assert stl.GetOutput().GetNumberOfCells()==ref["triangles"]
    nx,ny,nz=round(pitch/2*level),29*level,78*level
    x=np.linspace(station,station+pitch/2,nx+1)
    y=np.linspace(0,58,ny+1)
    z=np.linspace(-144,12,nz+1)
    stencil=vtk.vtkPolyDataToImageStencil()
    stencil.SetInputConnection(stl.GetOutputPort())
    stencil.SetOutputSpacing(1/level,2/level,2/level)
    stencil.SetOutputOrigin(x[0]+.5/level,1/level,z[0]+1/level)
    stencil.SetOutputWholeExtent(0,nx-1,0,ny-1,0,nz-1)
    image=vtk.vtkImageStencilToImage()
    image.SetInputConnection(stencil.GetOutputPort())
    image.SetInsideValue(0)
    image.SetOutsideValue(1)
    image.Update()
    fluid=vtk_to_numpy(image.GetOutput().GetPointData().GetScalars()).reshape(nz,ny,nx).astype(bool)
    # Independent nominal slot area and connectivity checks before the solve.
    area=fluid.sum(axis=(1,2))*2/level**2
    nominal=gap*(pitch/2-2)
    assert abs(area.min()/nominal-1)<.24 and label(fluid)[1]==1
    assert fluid[0].all() and fluid[-1].all()
    if extended:
        n=36*level
        z=np.r_[np.linspace(-324,-144,n+1)[:-1],z]
        fluid=np.pad(fluid,((n,0),(0,0),(0,0)),constant_values=True)
    return fluid,x,y,z,ref,nominal,area


def generate(meshes, case, kind, level, throat_speed, extended=False):
    assert throat_speed in (30,60)
    fluid,x,y,z,ref,nominal,area=section(meshes,kind,level,extended)
    def patch(cx,cy,cz):
        if cz==z[-1]: return "feed"
        if cz==z[0]: return "out"
        if cx==x[0] or cx==x[-1] or cy==0: return "cut"
        return "walls"
    patch_map,feed,cells=write_mesh(case,fluid,x,y,z,["feed","out","cut"],patch,symmetry=("cut",))
    speed=throat_speed*nominal/area[0]
    write_fields(case,patch_map,np.full(len(feed),speed),symmetry=("cut",))
    # 5% inlet turbulence intensity, 1 mm length scale.
    k=1.5*(.05*speed)**2
    for field,old,value in (("k",15,k),("omega",500,k**.5/.09**.25/.001)):
        path=case/"0"/field
        text=path.read_text()
        assert text.count(f"uniform {old};")==1
        path.write_text(text.replace(f"uniform {old};",f"uniform {value:.10g};"))
    meta=dict(part=kind,level=level,cells=cells,source=ref["sha256"],nominal_mm2=nominal,
              throat_mm2=area.min(),inlet_mm2=area[0],speed_m_s=speed,nominal_speed_m_s=throat_speed,
              full_pack_m3_s=4*ref["fins_observed"]*throat_speed*nominal*1e-6)
    if extended:
        meta["outlet_z_mm"]=z[0]
    (case/"input.json").write_text(json.dumps(meta,indent=2)+"\n")
    print(meta)


if __name__=="__main__":
    assert sys.argv[6:] in ([],["--extended"])
    generate(Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3],int(sys.argv[4]),int(sys.argv[5]),sys.argv[6:]==["--extended"])
