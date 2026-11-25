"""Visual check of the whole-body B-rep: eight views with back faces culled (#695, private output).

The skill's preview.py shades both sides of every triangle, which hides a face
whose orientation is reversed. Here each triangle of the B-rep tessellation is
drawn with its own (flat) normal and only from its front: a reversed face, a
missing face or a gap shows as a see-through hole. Triangles are coloured by
the evidence class of their B-rep face when one is given (grey observed,
orange inferred closure, the colours of hypotheses.json), grey otherwise.
This is visual QA only: a render of the model says nothing about its accuracy.

The tessellation drawn need not be the scorecard's. "tess" meshes the B-rep
with coarser BRepMesh settings, outside the acceptance and for the render
only, writes it beside the B-rep under its own names and lists the faces
BRepMesh left without a triangulation (each would show as a hole).

Run "render" under GALLIUM_DRIVER=llvmpipe LIBGL_ALWAYS_SOFTWARE=1 PYOPENGL_PLATFORM=egl xvfb-run -a.

Usage: render_brep_check.py tess OUT_DIR LINEAR_MM ANGULAR_RAD
           (writes OUT_DIR/brep-body-render-tess.stl, -faces.npy and brep-body-render-tess.json)
       render_brep_check.py render TESS.stl TESS_FACES.npy FACE_TAGS.npy|none OUT.png
"""

from __future__ import annotations

import json
import math
import sys
import time
from pathlib import Path

import numpy as np

COLOURS = {0: (0.72, 0.72, 0.74), 1: (0.95, 0.55, 0.15)}
VIEWS = (("+x", 0, 0), ("-x", 0, 180), ("+y", 0, 90), ("-y", 0, -90),
         ("top (+z)", 89.9, -90), ("deck (-z)", -89.9, -90), ("iso +x-y", 30, -45), ("iso -x+y", 30, 135))
SIZE = 900
BACKGROUND = [0.10, 0.16, 0.30]   # dark blue: a gap, a missing or a reversed face shows this colour


def pose(elev, azim, centre, dist):
    e, a = math.radians(elev), math.radians(azim)
    eye = centre + dist * np.array([math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e)])
    fwd = centre - eye
    fwd /= np.linalg.norm(fwd)
    right = np.cross(fwd, [0.0, 0.0, 1.0])
    right /= np.linalg.norm(right)
    up = np.cross(right, fwd)
    m = np.eye(4)
    m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = right, up, -fwd, eye
    return m


def tessellate(out_dir, linear, angular):
    """Whole-shape BRepMesh at the given settings, one triangulation per face, wound outward."""

    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import brep_body
    from OCP.BRep import BRep_Tool
    from OCP.BRepMesh import BRepMesh_IncrementalMesh
    from OCP.TopAbs import TopAbs_REVERSED
    from OCP.TopLoc import TopLoc_Location
    from twin_common import sha256_file, write_json

    out = Path(out_dir)
    t0 = time.time()
    shape, faces = brep_body.read_shape(out)
    BRepMesh_IncrementalMesh(shape, linear, False, angular, True)
    t_mesh = time.time() - t0
    tris, owner, missing = [], [], []
    for fi, face in enumerate(faces):
        pt = BRep_Tool.Triangulation_s(face, TopLoc_Location())
        if pt is None or pt.NbTriangles() == 0:
            missing.append(fi)
            continue
        nodes = np.array([[pt.Node(i).X(), pt.Node(i).Y(), pt.Node(i).Z()] for i in range(1, pt.NbNodes() + 1)])
        tr = np.array([pt.Triangle(i).Get() for i in range(1, pt.NbTriangles() + 1)], dtype=np.int64) - 1
        if face.Orientation() == TopAbs_REVERSED:
            tr = tr[:, ::-1]
        tris.append(nodes[tr])
        owner.append(np.full(len(tr), fi, dtype=np.int32))
    tri = np.concatenate(tris)
    stl = out / "brep-body-render-tess.stl"
    brep_body.write_stl(stl, tri)
    np.save(out / "brep-body-render-tess-faces.npy", np.concatenate(owner))
    area = 0.5 * np.linalg.norm(np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]), axis=1)
    rec = {"purpose": "visual check only; not the scorecard's tessellation and outside the acceptance's settings",
           "tool": "BRepMesh_IncrementalMesh(shape, linear, relative=False, angular, parallel=True)",
           "linear_deflection_mm": linear, "angular_deflection_rad": angular,
           "triangles": int(len(tri)), "faces_without_triangulation": len(missing),
           "faces_without_triangulation_listed": missing[:50],
           "area_mm2": round(float(area.sum()), 1),
           "volume_mm3": round(float(np.einsum("ij,ij->i", tri[:, 0], np.cross(tri[:, 1], tri[:, 2])).sum() / 6.0), 1),
           "stl_sha256": sha256_file(stl), "seconds": {"mesh": round(t_mesh, 1), "total": round(time.time() - t0, 1)}}
    write_json(out / "brep-body-render-tess.json", rec)
    print(json.dumps(rec, indent=1))
    return rec


def render(stl, faces_npy, tags_npy, out_png):
    import pyrender
    import trimesh
    from PIL import Image, ImageDraw

    m = trimesh.load(stl, process=False, force="mesh")
    face_of = np.load(faces_npy)
    tags = np.zeros(int(face_of.max()) + 1, dtype=np.int8) if tags_npy == "none" else np.load(tags_npy)
    if len(face_of) != len(m.faces):
        raise SystemExit("face index does not match the tessellation")
    rgb = np.array([COLOURS[int(t)] for t in (0, 1)])[tags[face_of]]
    m.visual.face_colors = np.column_stack((rgb * 255, np.full(len(rgb), 255))).astype(np.uint8)
    # no material argument: pyrender then takes the face colours, with its default single-sided material
    mesh = pyrender.Mesh.from_trimesh(m, smooth=False)
    if any(pr.material.doubleSided for pr in mesh.primitives):
        raise SystemExit("material is double-sided: reversed faces would not show")
    lo, hi = m.bounds
    centre = 0.5 * (lo + hi)
    radius = 0.5 * float(np.linalg.norm(hi - lo))
    r = pyrender.OffscreenRenderer(SIZE, SIZE)
    tiles = []
    try:
        for label, elev, azim in VIEWS:
            sc = pyrender.Scene(bg_color=BACKGROUND + [1.0], ambient_light=[0.25, 0.25, 0.25])
            sc.add(mesh)
            p = pose(elev, azim, centre, 3 * radius)
            sc.add(pyrender.OrthographicCamera(xmag=1.05 * radius, ymag=1.05 * radius, znear=0.1, zfar=6 * radius), pose=p)
            sc.add(pyrender.DirectionalLight(color=np.ones(3), intensity=1.2), pose=p)
            img, _ = r.render(sc)
            im = Image.fromarray(img)
            ImageDraw.Draw(im).text((10, 10), label, fill=(255, 255, 255))
            tiles.append(im)
    finally:
        r.delete()
    sheet = Image.new("RGB", (4 * SIZE, 2 * SIZE), "black")
    for i, im in enumerate(tiles):
        sheet.paste(im, ((i % 4) * SIZE, (i // 4) * SIZE))
    sheet.save(out_png)
    print(out_png, len(m.faces), "triangles")


if __name__ == "__main__":
    if sys.argv[1] == "tess":
        tessellate(sys.argv[2], float(sys.argv[3]), float(sys.argv[4]))
    else:
        render(*sys.argv[2:6])
