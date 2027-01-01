"""Compare two binary STLs in mm after each has passed surface.cpp.

All vertices and all face centroids are queried against the opposite triangles.
The sampled maximum is not an upper bound on continuous Hausdorff distance.
"""

import argparse
import hashlib
import json
import math
from pathlib import Path
import struct

import numpy as np
from vtkmodules.util.numpy_support import vtk_to_numpy
from vtkmodules.vtkCommonCore import reference, vtkVersion
from vtkmodules.vtkCommonDataModel import vtkGenericCell, vtkStaticCellLocator
from vtkmodules.vtkIOGeometry import vtkSTLReader


def describe(path):
    with path.open("rb") as stream:
        header = stream.read(84)
        if len(header) != 84:
            raise ValueError("Missing binary STL header")
        count = struct.unpack_from("<I", header, 80)[0]
        if not count or path.stat().st_size != 84 + 50 * count:
            raise ValueError("Invalid binary STL size")
        stream.seek(0)
        digest = hashlib.file_digest(stream, "sha256").hexdigest()

    raw = np.memmap(path, mode="r", offset=84, dtype="(3,)<f4,(3,3)<f4,<u2")["f1"]
    if not np.isfinite(raw).all():
        raise ValueError("Nonfinite STL coordinates")
    reader = vtkSTLReader()
    reader.SetFileName(str(path))
    reader.MergingOn()
    reader.Update()
    mesh = reader.GetOutput()
    if reader.GetErrorCode() or mesh.GetNumberOfPolys() != count:
        raise ValueError("VTK changed the triangle count")
    points = vtk_to_numpy(mesh.GetPoints().GetData())
    faces = vtk_to_numpy(mesh.GetPolys().GetConnectivityArray()).reshape(count, 3)
    centroids = np.empty((count, 3))
    angles = np.empty(count)
    origin = points[0].astype(float)
    volume, area = [], []
    for start in range(0, count, 100_000):
        batch = slice(start, start + 100_000)
        tri = points[faces[batch]]
        if not np.array_equal(tri, raw[batch]):
            raise ValueError("VTK changed vertices or winding")
        centroids[batch] = tri.mean(axis=1, dtype=float)
        a, b, c = tri.astype(float).transpose(1, 0, 2)
        ab, ac, bc = b - a, c - a, c - b
        cross = np.cross(ab, ac)
        twice_area = np.linalg.norm(cross, axis=1)
        if not np.all(twice_area > 0):
            raise ValueError("Degenerate triangle")
        area.append(twice_area.sum() / 2)
        volume.append(np.einsum("ij,ij->", a - origin, cross) / 6)
        # At every corner the cross magnitude is twice the same area.
        # The largest dot product therefore gives the smallest angle.
        dot = np.maximum.reduce([
            np.einsum("ij,ij->i", ab, ac),
            -np.einsum("ij,ij->i", ab, bc),
            np.einsum("ij,ij->i", ac, bc),
        ])
        angles[batch] = np.degrees(np.arctan2(twice_area, dot))

    signed = math.fsum(volume)
    if signed <= 0:
        raise ValueError("Expected positive signed volume")
    stats = {
        "stl_sha256": digest,
        "vertices": len(points),
        "triangles": count,
        "signed_volume_mm3": signed,
        "surface_area_mm2": math.fsum(area),
        "min_angle_deg": {
            "minimum": float(angles.min()),
            "p01": float(np.percentile(angles, 1)),
            "median": float(np.median(angles)),
            "fraction_below": {
                str(t): float(np.mean(angles < t)) for t in (10, 20, 30)
            },
        },
    }
    return stats, mesh, (points, centroids)


def distances(samples, target):
    locator = vtkStaticCellLocator()
    locator.SetDataSet(target)
    locator.BuildLocator()
    cell = vtkGenericCell()
    near = [0.0] * 3
    index, sub, squared = reference(-1), reference(0), reference(0.0)
    result = {}
    for label, points in zip(("vertices", "face_centroids"), samples, strict=True):
        dist = np.empty(len(points))
        for i, point in enumerate(points):
            index.set(-1)
            locator.FindClosestPoint(point, near, cell, index, sub, squared)
            if index.get() < 0:
                raise ValueError("No nearest triangle found")
            dist[i] = squared.get()
        if not np.isfinite(dist).all() or np.any(dist < 0):
            raise ValueError("Invalid squared distance")
        np.sqrt(dist, out=dist)
        peak = int(np.argmax(dist))
        median, p95, p99 = np.percentile(dist, [50, 95, 99])
        result[label] = {
            "samples": len(dist),
            "median_mm": float(median),
            "p95_mm": float(p95),
            "p99_mm": float(p99),
            "max_mm": float(dist[peak]),
            "max_at_mm": points[peak].tolist(),
        }
    return result


def compare(retained, remeshed):
    a, raw, p = describe(retained)
    b, new, q = describe(remeshed)
    return {
        "vtk_version": vtkVersion.GetVTKVersion(),
        "retained": a,
        "remeshed": b,
        "volume_change_percent": 100 * (b["signed_volume_mm3"] / a["signed_volume_mm3"] - 1),
        "sampled_retained_to_remeshed": distances(p, new),
        "sampled_remeshed_to_retained": distances(q, raw),
        "continuous_hausdorff_upper_bound_mm": None,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("retained", type=Path)
    parser.add_argument("remeshed", type=Path)
    parser.add_argument("output_json", type=Path)
    args = parser.parse_args()
    report = compare(args.retained, args.remeshed)
    with args.output_json.open("x") as out:
        json.dump(report, out, indent=2, allow_nan=False)
        out.write("\n")
