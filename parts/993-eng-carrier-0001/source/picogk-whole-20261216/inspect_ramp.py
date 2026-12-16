"""Build a local browser viewer from the audited Ramp STL. Never export its display mesh."""

import argparse
import base64
import hashlib
import json
from pathlib import Path

import numpy as np
from vtkmodules.util.numpy_support import vtk_to_numpy
from vtkmodules.vtkFiltersCore import vtkPolyDataNormals, vtkQuadricDecimation
from vtkmodules.vtkIOGeometry import vtkSTLReader

SOURCE = Path(__file__).resolve().parent
REPORT = SOURCE.parents[3] / "docs/reports/carrier-picogk-whole-20261216"


def reduce_mesh(path):
    with path.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    data = json.loads((REPORT / "ramp.json").read_text())
    if (
        digest != data["measure"]["stl_sha256"]
        or not data["reread"]["input_surface_pass"]
    ):
        raise ValueError("Select the retained Ramp 0.25 mm STL")
    reader = vtkSTLReader()
    reader.SetFileName(str(path))
    reader.Update()
    count = reader.GetOutput().GetNumberOfCells()
    if count != data["measure"]["triangles"]:
        raise ValueError("STL triangle count mismatch")
    decimate = vtkQuadricDecimation()
    decimate.SetInputConnection(reader.GetOutputPort())
    decimate.SetTargetReduction(1 - 65000 / count)
    decimate.VolumePreservationOn()
    normals = vtkPolyDataNormals()
    normals.SetInputConnection(decimate.GetOutputPort())
    normals.SetFeatureAngle(33)
    normals.SplittingOn()
    normals.ConsistencyOn()
    normals.ComputePointNormalsOn()
    normals.Update()
    mesh = normals.GetOutput()
    points = vtk_to_numpy(mesh.GetPoints().GetData())
    directions = vtk_to_numpy(mesh.GetPointData().GetNormals())
    indices = vtk_to_numpy(mesh.GetPolys().GetConnectivityArray())
    vertices = np.column_stack([points, directions]).astype("<f4")
    if (
        not np.isfinite(vertices).all()
        or vertices.shape[1] != 6
        or len(indices) % 3
        or indices.max() >= len(points)
        or indices.min() < 0
    ):
        raise ValueError("Invalid display geometry")
    return vertices, indices.astype("<u4")


def write_viewer(destination, vertices, indices):
    html = (SOURCE / "inspect.html.in").read_text()
    for token, data in (("VERTEX_DATA", vertices), ("INDEX_DATA", indices)):
        if html.count(token) != 1:
            raise ValueError("Missing geometry placeholder")
        html = html.replace(token, base64.b64encode(data).decode("ascii"))
    for name in (
        "ramp-studio",
        "transitions",
        "ramp-drawing",
        "ramp-sections",
        "ramp-fields",
    ):
        img = base64.b64encode((REPORT / (name + ".png")).read_bytes()).decode("ascii")
        html = html.replace(
            'src="' + name + '.png"', 'src="data:image/png;base64,' + img + '"'
        )
    with destination.open("x") as stream:
        stream.write(html)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stl", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    write_viewer(args.output, *reduce_mesh(args.stl))
