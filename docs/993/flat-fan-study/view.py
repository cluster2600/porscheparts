"""Private decimated inspection scenes in metres. Original STL coordinates are mm."""
import sys
from pathlib import Path

import trimesh
import vtk
from vtk.util.numpy_support import vtk_to_numpy

for n in ("270","300"):
    folder = Path(sys.argv[1])/n
    scene = trimesh.Scene()
    for part, color in (("rotor",[33,101,132,255]),("stator",[187,123,65,255])):
        reader = vtk.vtkSTLReader()
        reader.SetFileName(str(folder/(part+".stl")))
        reader.Update()
        dec = vtk.vtkQuadricDecimation()
        dec.SetInputConnection(reader.GetOutputPort())
        dec.SetTargetReduction(1-90000/reader.GetOutput().GetNumberOfCells())
        dec.Update()
        out = dec.GetOutput()
        mesh = trimesh.Trimesh(vtk_to_numpy(out.GetPoints().GetData())*.001,
                               vtk_to_numpy(out.GetPolys().GetConnectivityArray()).reshape(-1,3),process=False)
        mesh.visual.face_colors = color
        scene.add_geometry(mesh,geom_name=part,node_name=part)
    scene.apply_transform(trimesh.transformations.rotation_matrix(-1.5707963267948966,[1,0,0]))
    scene.export(folder/"assembled.glb")
    assert len(trimesh.load_scene(folder/"assembled.glb").geometry)==2
