"""Independent readback of the two packaging fields and the saved 300 mm stage."""
from pathlib import Path
import hashlib
import json
import sys

import numpy as np
import vtk

root = Path(sys.argv[1])
study = Path(__file__).resolve().parents[1]/"flat-fan-study"
bank = json.loads((study.parents[2]/"twins/993-installed-cooling-f1/study-r2d.json").read_text())["geometry"]
layout=sys.argv[2]
split=layout in ("split","tuned")
seat={"tall":222,"low":174,"oval":174,"split":174,"tuned":174}[layout]
checks = {}
for part in ("shroud","air"):
    file = root/(part+".stl")
    reader = vtk.vtkSTLReader()
    reader.SetFileName(str(file))
    reader.Update()
    mesh = reader.GetOutput()
    edges = vtk.vtkFeatureEdges()
    edges.SetInputData(mesh)
    edges.FeatureEdgesOff()
    edges.ManifoldEdgesOff()
    edges.Update()
    regions = vtk.vtkPolyDataConnectivityFilter()
    regions.SetInputData(mesh)
    regions.SetExtractionModeToAllRegions()
    regions.Update()
    mass = vtk.vtkMassProperties()
    mass.SetInputData(mesh)
    mass.Update()
    report = dict(bounds=mesh.GetBounds(), triangles=mesh.GetNumberOfCells(),
                  regions=regions.GetNumberOfExtractedRegions(), open_or_nonmanifold=edges.GetOutput().GetNumberOfCells(),
                  volume_mm3=mass.GetVolume(), min_triangle=mass.GetMinCellArea(),
                  sha256=hashlib.sha256(file.read_bytes()).hexdigest())
    print(part,report,flush=True)
    # PicoGK writes collapsed facets. Preserve the raw STL and export VTK's exact-weld readback separately.
    report["raw_triangles"]=int.from_bytes(file.read_bytes()[80:84],"little")
    checks[part]=report
    assert report["min_triangle"]>0 and report["open_or_nonmanifold"]==0 and report["regions"]==1
    assert abs(report["bounds"][4])<.1 and abs(report["bounds"][5]-seat)<.1
    # Probe the outlet bores from bottom to roof and the dry intake clearances throughout.
    distance=vtk.vtkImplicitPolyDataDistance()
    distance.SetInput(mesh)
    def inside(x,y,z):
        return distance.EvaluateFunction(x,y,z)<0
    for sign in (-1,1):
        for cy in bank["outlet_y_mm"]:
            y=cy-120
            for z in range(2,seat,4):
                assert not inside(sign*(215 if split else 292),y*(118/120 if split else 1),z)
            for z in (2,10,45):
                assert bool(inside(sign*(bank["outlet_x_mm"]-(45 if split else 0)),y,z)) == (part=="air")
            rx = (78 if y==0 else 84) if layout=="tuned" else (74 if split else 54)
            ry = {"split":56,"tuned":56,"oval":58}.get(layout,54) if y==0 else 54
            for a in np.arange(0,360,15)*np.pi/180:
                for r in (51,57):
                    x=sign*bank["outlet_x_mm"]+r*np.cos(a)*rx/54
                    v=y+r*np.sin(a)*ry/54
                    assert bool(inside(x,v,2)) == ((r==51)==(part=="air")), (part,x,v)
    for z in (1,35,120,160,seat-1):
        assert not inside(0,0,z)
    for a in np.arange(0,360,10)*np.pi/180:
        for r in (87,93,120,149,154):
            assert bool(inside(r*np.cos(a),r*np.sin(a),seat-1)) == ((89.3<r<152)==(part=="air"))

    output=root/(part+"-checked.stl")
    writer=vtk.vtkSTLWriter()
    writer.SetFileName(str(output))
    writer.SetFileTypeToBinary()
    writer.SetInputData(mesh)
    assert writer.Write()==1
    report["checked_sha256"]=hashlib.sha256(output.read_bytes()).hexdigest()
    assert output.stat().st_size==84+50*report["triangles"]

(root/"checks.json").write_text(json.dumps(checks,indent=2)+"\n")
