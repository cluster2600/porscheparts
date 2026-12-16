"""Re-tessellate the fitted 935 STEP without moving a single analytic surface.

Run check_rotor_mesh.py on the result before using the triangles for inspection.
The focus is the common endpoint of the six pairs in the December 16 audit.
It is a coordinate in the specimen frame, not an interface datum.
"""
import argparse
import hashlib
import json
from pathlib import Path

from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeVertex
from OCP.BRepExtrema import BRepExtrema_DistShapeShape
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.BRepTools import BRepTools
from OCP.IMeshData import IMeshData_Reused
from OCP.StlAPI import StlAPI_Writer
from OCP.gp import gp_Pnt
from build123d import Compound, import_step

FOCUS = (5.846, -37.707, -26.500)
WINDOW = 0.030
LOCAL = (0.00025, 0.012)
SETTINGS = {"inspection": (0.020, 0.10), "fine": (0.005, 0.05)}


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def adjacent_faces(shape):
    vertex = BRepBuilderAPI_MakeVertex(gp_Pnt(*FOCUS)).Vertex()
    selected = []
    for face in shape.faces():
        box = face.bounding_box()
        if any(p < low - WINDOW or p > high + WINDOW
               for p, low, high in zip(FOCUS, box.min, box.max)):
            continue
        query = BRepExtrema_DistShapeShape(vertex, face.wrapped, 1e-7)
        query.Perform()
        if not query.IsDone():
            raise ValueError("failed to locate the rear pad junction")
        if query.Value() < WINDOW:
            selected.append(face)
    kinds = sorted(face.geom_type.name for face in selected)
    if kinds != ["CONE", "CONE", "PLANE", "PLANE"]:
        raise ValueError(f"unexpected specimen junction {kinds}")
    return selected


def tessellate(shape, settings):
    distance, angle = settings
    mesher = BRepMesh_IncrementalMesh(shape.wrapped, distance, False, angle, False)
    flags = mesher.GetStatusFlags()
    if not mesher.IsDone() or flags & ~int(IMeshData_Reused):
        raise ValueError(f"OCCT triangulation flags {flags}")
    return flags


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step", type=Path)
    parser.add_argument("sha256")
    parser.add_argument("output", type=Path)
    parser.add_argument("--resolution", choices=SETTINGS, default="inspection")
    args = parser.parse_args()
    if digest(args.step) != args.sha256:
        raise SystemExit("STEP digest mismatch")
    args.output.mkdir(parents=True, exist_ok=False)
    shape = import_step(args.step)
    if not shape.is_valid or len(shape.solids()) != 1:
        raise ValueError("expected a single valid specimen rotor solid")
    faces = adjacent_faces(shape)
    BRepTools.Clean_s(shape.wrapped)
    local_flags = tessellate(Compound(children=faces), LOCAL)
    settings = SETTINGS[args.resolution]
    flags = tessellate(shape, settings)
    if not flags & int(IMeshData_Reused):
        raise ValueError("local face triangulation was not reused")
    mesh = args.output / "rotor.stl"
    writer = StlAPI_Writer()
    writer.ASCIIMode = False
    if not writer.Write(shape.wrapped, str(mesh)):
        raise ValueError("failed to export STL")
    if digest(args.step) != args.sha256:
        raise ValueError("source changed during export")
    row = {
        "step_sha256": args.sha256, "stl_sha256": digest(mesh),
        "step_faces": len(shape.faces()), "focus_mm": FOCUS, "window_mm": WINDOW,
        "local_mm_rad": LOCAL, "global_mm_rad": settings, "relative": False,
        "local_flags": local_flags, "global_flags": flags,
        "scale_basis": "owner_declared_mm", "status": "requires_mesh_audit",
        "manufacturing_authorised": False,
    }
    (args.output / "export.json").write_text(json.dumps(row, indent=2) + "\n")


if __name__ == "__main__":
    main()
