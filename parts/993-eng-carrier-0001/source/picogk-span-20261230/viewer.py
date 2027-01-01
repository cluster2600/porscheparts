"""Generate a self-contained stock inspection page from the nominal coarse run."""

import argparse
import base64
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image
from vtkmodules.util.numpy_support import vtk_to_numpy
from vtkmodules.vtkFiltersCore import vtkPolyDataNormals, vtkQuadricDecimation
from vtkmodules.vtkIOGeometry import vtkSTLReader


def display(run):
    build = json.loads((run / "build.json").read_bytes())
    check = json.loads((run / "reread.json").read_bytes())
    path = run / "retained.stl"
    with path.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    if (
        build["status"] != "unmachined_concept_only"
        or build["corner"] != "nominal"
        or build["manufacturing_authorized"] is not False
        or build["stl_sha256"] != digest
        or build["pitch_mm"] != 0.5
        or check["input_surface_pass"] is not True
        or check["retained_surface_pass"] is not True
        or check["removed_repeated_corner_faces"] != 0
        or check["input_triangles"] != check["triangles"]
        or build["triangles"] != check["triangles"]
        or path.stat().st_size != 84 + 50 * check["triangles"]
    ):
        raise ValueError("Expected the unchanged audited 0.5 mm nominal concept")
    reader = vtkSTLReader()
    reader.SetFileName(str(path))
    reader.Update()
    original = reader.GetOutput()
    if reader.GetErrorCode() or original.GetNumberOfPolys() != check["triangles"]:
        raise ValueError("STL triangle count mismatch")
    bounds = np.array(original.GetBounds()).reshape(3, 2)
    reduce = vtkQuadricDecimation()
    reduce.SetInputConnection(reader.GetOutputPort())
    reduce.SetTargetReduction(max(0, 1 - 80000 / check["triangles"]))
    reduce.VolumePreservationOn()
    normals = vtkPolyDataNormals()
    normals.SetInputConnection(reduce.GetOutputPort())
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
        or not len(indices)
        or len(indices) % 3
        or indices.max() >= len(points)
        or indices.min() < 0
    ):
        raise ValueError("Invalid display mesh")
    values = build["inputs_mm"]
    meta = {
        "centre": bounds.mean(axis=1).tolist(),
        "size": np.ptp(bounds, axis=1).tolist(),
        "sha256": digest,
    }
    return {
        "VERTEX_DATA": base64.b64encode(vertices).decode("ascii"),
        "INDEX_DATA": base64.b64encode(indices.astype("<u4")).decode("ascii"),
        "METADATA": json.dumps(meta, allow_nan=False),
        "SPAN": f"{float(values['span']):g}",
        "UPPER": f"{float(values['upper_pair_apart']):g}",
        "LOWER": f"{float(values['lower_pair_apart']):g}",
        "ROWS": f"{float(values['rows_apart']):g}",
        "LENGTH": f"{meta['size'][0]:.1f}",
        "COUNT": f"{len(indices) // 3:,}",
    }


def write(run, png, output):
    with Image.open(png, formats=("PNG",)) as image:
        image.verify()
    data = display(run)
    data["FALLBACK"] = base64.b64encode(png.read_bytes()).decode("ascii")
    html = Path(__file__).with_name("inspect.html.in").read_text()
    for key, value in data.items():
        token = "{{" + key + "}}"
        if html.count(token) != 1:
            raise ValueError(f"Missing or repeated placeholder {token}")
        html = html.replace(token, value)
    with output.open("x", encoding="utf-8") as stream:
        stream.write(html)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path, help="Nominal coarse run directory")
    parser.add_argument("png", type=Path, help="Fallback studio image")
    parser.add_argument("output", type=Path, help="New private .html file")
    args = parser.parse_args()
    write(args.run, args.png, args.output)
