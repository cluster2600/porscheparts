"""Render the split shroud's material masks from the same checked triangles as the take-off."""
import hashlib
import json
from pathlib import Path
import sys

import numpy as np
import vtk
from vtk.util.numpy_support import numpy_to_vtk, vtk_to_numpy

from screen import HERE, zones

path = Path(sys.argv[1])/"split-1/shroud-checked.stl"
expected = json.loads((HERE.parent/"checks.json").read_text())["split-1"]["shroud"]
with path.open("rb") as stream:
    assert hashlib.file_digest(stream, "sha256").hexdigest() == expected["checked_sha256"]
reader = vtk.vtkSTLReader()
reader.SetFileName(str(path))
reader.Update()
mesh = reader.GetOutput()
assert mesh.GetNumberOfCells() == expected["triangles"]
centres = vtk.vtkCellCenters()
centres.SetInputData(mesh)
centres.Update()
ids = zones(*vtk_to_numpy(centres.GetOutput().GetPoints().GetData()).T, expected["bounds"][5], split=True)
colours = np.array([[77,96,113], [28,169,172], [243,171,56], [243,171,56]], dtype=np.uint8)
mesh.GetCellData().SetScalars(numpy_to_vtk(colours[ids], deep=True))
mapper = vtk.vtkPolyDataMapper()
mapper.SetInputData(mesh)
mapper.SetScalarModeToUseCellData()
mapper.SetColorModeToDirectScalars()
actor = vtk.vtkActor()
actor.SetMapper(mapper)
actor.GetProperty().SetAmbient(.28)
actor.GetProperty().SetDiffuse(.72)
window = vtk.vtkRenderWindow()
window.SetOffScreenRendering(1)
window.SetSize(1600,660)
window.SetMultiSamples(4)
for j, (height, title) in enumerate(((1150, "Upper shell"), (-1300, "Underside"))):
    frame = vtk.vtkRenderer()
    frame.SetViewport(.5*j,0,.5*(j+1),1)
    frame.SetBackground(.95,.965,.98)
    window.AddRenderer(frame)
    frame.AddActor(actor)
    cam = frame.GetActiveCamera()
    cam.SetPosition(240,-600,height)
    cam.SetViewUp(0,1,0)
    cam.SetFocalPoint(0,0,65)
    cam.ParallelProjectionOn()
    cam.SetParallelScale(330)
    frame.ResetCameraClippingRange()
    for x, y, label, color in [(32,608,title,(.09,.14,.2)),
                               (32,22,"C8    /    field",(.2,.31,.39)),
                               (250,22,"C12    /    inlet",(.0,.36,.38)),
                               (478,22,"C8A4    /    wells + tunnel",(.55,.31,.02))]:
        text = vtk.vtkTextActor()
        text.SetInput(label)
        text.SetPosition(x,y)
        text.GetTextProperty().SetFontSize(26 if y>100 else 21)
        text.GetTextProperty().SetColor(*color)
        text.GetTextProperty().BoldOn()
        frame.AddViewProp(text)
window.Render()
capture = vtk.vtkWindowToImageFilter()
capture.SetInput(window)
capture.Update()
writer = vtk.vtkPNGWriter()
writer.SetInputConnection(capture.GetOutputPort())
writer.SetFileName(str(HERE/"zones.png"))
writer.Write()
