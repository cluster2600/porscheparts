"""Review only. Arguments are the audited shroud folder and the 300 mm stage folder."""
from pathlib import Path
import sys
import json

import numpy as np
import trimesh
import vtk
from vtk.util.numpy_support import numpy_to_vtk, vtk_to_numpy

base, stage = map(Path,sys.argv[1:])
height=json.loads((base/"checks.json").read_text())["shroud"]["bounds"][5]+60
scene = trimesh.load_scene(stage/"assembled.glb")
assert set(scene.geometry)=={"rotor","stator"}
for name in scene.geometry:
    M,node=scene.graph[name]
    M=M.copy()
    M[1,3]=height/1000
    scene.graph.update(frame_to=name, matrix=M, geometry=node)
reader=vtk.vtkSTLReader()
reader.SetFileName(str(base/"shroud.stl"))
reader.Update()
dec=vtk.vtkDecimatePro()
dec.SetInputConnection(reader.GetOutputPort())
dec.PreserveTopologyOn()
dec.SplittingOff()
dec.SetTargetReduction(.90)
dec.Update()
out=dec.GetOutput()
shell=trimesh.Trimesh(vtk_to_numpy(out.GetPoints().GetData())*.001,
                      vtk_to_numpy(out.GetPolys().GetConnectivityArray()).reshape(-1,3),process=False)
assert shell.is_volume, "Rejected review simplification"
shell.visual.face_colors=[208,147,65,255]
scene.add_geometry(shell,geom_name="shroud",node_name="shroud",
                   transform=trimesh.transformations.rotation_matrix(-np.pi/2,[1,0,0]))
scene.export(base/"shroud-300.glb")
preview=trimesh.load_scene(base/"shroud-300.glb")
assert len(preview.geometry)==3 and np.allclose(preview.extents,[.678,(height+60)/1000,.416],atol=.001)
print("GLB", preview.extents,len(shell.faces),shell.is_watertight,flush=True)

def draw(filename, eye, up, scale, centre, parts, section=False):
    win=vtk.vtkRenderWindow()
    win.SetOffScreenRendering(1)
    win.SetSize(1400,940)
    win.SetMultiSamples(4)
    frame=vtk.vtkRenderer()
    frame.SetBackground(.95,.96,.97)
    win.AddRenderer(frame)
    for name in parts:
        body=scene.geometry[name]
        mesh=vtk.vtkPolyData()
        pts=vtk.vtkPoints()
        points=body.vertices*1000
        if name!="shroud":
            points[:,2]+=height
        pts.SetData(numpy_to_vtk(points,deep=True))
        mesh.SetPoints(pts)
        cells=vtk.vtkCellArray()
        cells.SetData(3,numpy_to_vtk(np.ascontiguousarray(body.faces.ravel(),dtype=np.int64),deep=True))
        mesh.SetPolys(cells)
        surface=vtk.vtkPolyDataNormals()
        surface.SetInputData(reader.GetOutput() if name=="shroud" else mesh)
        surface.SetFeatureAngle(42)
        mapper=vtk.vtkPolyDataMapper()
        mapper.SetInputConnection(surface.GetOutputPort())
        if section:
            plane=vtk.vtkPlane()
            plane.SetNormal(0,1,0)
            mapper.AddClippingPlane(plane)
        actor=vtk.vtkActor()
        actor.SetMapper(mapper)
        mat=actor.GetProperty()
        mat.SetColor(*{"rotor":(.17,.35,.45),"stator":(.39,.45,.49),"shroud":(.86,.60,.26)}[name])
        mat.SetSpecular(.22)
        mat.SetSpecularPower(22)
        mat.SetAmbient(.13)
        frame.AddActor(actor)
    camera=frame.GetActiveCamera()
    camera.SetPosition(*eye)
    camera.SetFocalPoint(*centre)
    camera.SetViewUp(*up)
    camera.ParallelProjectionOn()
    camera.SetParallelScale(scale)
    frame.ResetCameraClippingRange()
    win.Render()
    snap=vtk.vtkWindowToImageFilter()
    snap.SetInput(win)
    snap.Update()
    save=vtk.vtkPNGWriter()
    save.SetInputConnection(snap.GetOutputPort())
    save.SetFileName(str(base/filename))
    save.Write()
    win.Finalize()

parts=("rotor","stator","shroud")
draw("assembly.png",(380,-950,1040),(0,0,1),334,(0,0,116),parts)
draw("underside.png",(0,0,-950),(0,1,0),265,(0,0,0),("shroud",))
draw("section.png",(0,-1000,260),(0,0,1),265,(0,0,159),parts,True)
draw("shell.png",(320,-1000,950),(0,0,1),303,(0,0,70),("shroud",))
