"""Free edges, orientation and area by face kind of the whole-body B-rep (#695).

params/brep-acceptance.json asks "closed": ShapeAnalysis_FreeBounds finds no
free edge in the solid. brep_body.py's own check counts the faces of every
edge; this script asks OCCT's shape-healing analysis instead, in a process of
its own, so that the builder's check stage stays as it ran for the attempt.

- ShapeAnalysis_FreeBounds, topological constructor (no sewing tolerance):
  edges referenced by one face only, assembled into closed and open wires;
- ShapeAnalysis_Shell.CheckOrientedShells: free edges, and "bad" edges that
  two faces of a shell use in the same direction (a face whose orientation
  disagrees with its neighbour, i.e. an inverted face);
- where the faces that BRepCheck listed lie (when brep_body.py check has run):
  bounding-box centre and size to 0.1 mm, wires and edges of each;
- "not_a_triangle_copy" counts the B-rep's area in faces that are single
  triangles of the reference body: the area of every face by BRepGProp, summed
  by face kind (no tessellation is involved).

Usage: brep_validity.py OUT_DIR   (reads OUT_DIR/brep-body.bin and the face kinds; adds "free_bounds" and
       "area_by_face_kind" to brep-body-build.json)
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np  # noqa: E402
from twin_common import write_json  # noqa: E402

AREA_EPS = 1e-6   # relative error asked of the adaptive area integration (brep_body.VOLUME_EPS)


def count(shape, kind):
    from OCP.TopExp import TopExp_Explorer

    if shape is None or shape.IsNull():
        return 0
    ex, n = TopExp_Explorer(shape, kind), 0
    while ex.More():
        n += 1
        ex.Next()
    return n


def locate(shape, listed):
    """Bounding box, wires and edges of the faces BRepCheck listed, by explorer index."""

    from OCP.Bnd import Bnd_Box
    from OCP.BRepBndLib import BRepBndLib
    from OCP.TopAbs import TopAbs_EDGE, TopAbs_FACE, TopAbs_WIRE
    from OCP.TopExp import TopExp_Explorer

    want = {int(r[0]): r for r in listed}
    rows, ex, i = [], TopExp_Explorer(shape, TopAbs_FACE), 0
    while ex.More():
        if i in want:
            fc = ex.Current()
            box = Bnd_Box()
            BRepBndLib.Add_s(fc, box)
            x0, y0, z0, x1, y1, z1 = box.Get()
            rows.append({"face": i, "kind": want[i][1], "status": want[i][2],
                         "centre_mm": [round(0.5 * (a + b), 1) for a, b in ((x0, x1), (y0, y1), (z0, z1))],
                         "size_mm": [round(b - a, 1) for a, b in ((x0, x1), (y0, y1), (z0, z1))],
                         "wires": count(fc, TopAbs_WIRE), "edges": count(fc, TopAbs_EDGE)})
        ex.Next()
        i += 1
    return rows


def area_by_kind(faces, kinds, v2_area=None):
    """Area of every face by BRepGProp, summed by face kind, and set beside the area of its v2 triangles."""

    from OCP.BRepGProp import BRepGProp
    from OCP.GProp import GProp_GProps

    names = {0: "cap", 1: "strip", 2: "triangle", 3: "segment", 4: "planar"}      # brep_body.KIND_CODE
    t0 = time.time()
    area = np.empty(len(faces))
    for i, fc in enumerate(faces):
        pr = GProp_GProps()
        # adaptive, as brep_body.check() integrates the volume: the default Gauss rule is not exact on
        # these degree-1 surfaces and polyline pcurves
        BRepGProp.SurfaceProperties_s(fc, pr, AREA_EPS, False)
        area[i] = pr.Mass()
    # BRepGProp returns a negative area for a face whose wires run against its material side; the shares
    # are taken on absolute areas so that such faces still count where they are
    mag = np.abs(area)
    total = float(mag.sum())
    neg = area < 0
    return {"tool": f"BRepGProp.SurfaceProperties_s per face, adaptive, eps {AREA_EPS}; shares on absolute areas", "total_mm2": round(total, 1),
            "signed_total_mm2": round(float(area.sum()), 1),
            "area_mm2": {n: round(float(mag[kinds == k].sum()), 1) for k, n in names.items()},
            "share": {n: round(float(mag[kinds == k].sum() / total), 5) for k, n in names.items()},
            "faces": {n: int((kinds == k).sum()) for k, n in names.items()},
            "faces_with_negative_area": {n: int((neg & (kinds == k)).sum()) for k, n in names.items()},
            "negative_area_mm2": {n: round(float(-area[neg & (kinds == k)].sum()), 2) for k, n in names.items()},
            "against_v2_triangles": None if v2_area is None else against_v2(area, v2_area, kinds, names),
            "seconds": round(time.time() - t0, 1)}, area


def against_v2(area, v2_area, kinds, names):
    """Faces whose signed B-rep area differs from the area of the v2 triangles they were built from.

    A cap, a planar polygon or a triangle should not differ at all. A strip is
    compared whole: the build's face table gives each of its two halves (one
    after the other in face order) half the strip's v2 area. A strip half or a
    segment is a ruled patch where v2 has fans of triangles, so its area may
    differ. A face or strip is counted when the difference exceeds 1% of its v2
    area and 0.01 mm2.
    """

    strip = [k for k, n in names.items() if n == "strip"][0]
    units, unit_kind = [], []
    st = np.flatnonzero(kinds == strip)
    paired = len(st) % 2 == 0 and bool(np.all(st[1::2] - st[0::2] == 1))         and bool(np.allclose(v2_area[st[0::2]], v2_area[st[1::2]]))
    for i in np.flatnonzero(kinds != strip):
        units.append((area[i], v2_area[i]))
        unit_kind.append(kinds[i])
    if paired:
        for i, j in zip(st[0::2], st[1::2]):
            units.append((area[i] + area[j], v2_area[i] + v2_area[j]))
            unit_kind.append(strip)
    else:
        for i in st:
            units.append((area[i], v2_area[i]))
            unit_kind.append(strip)
    a, v = np.array(units).T
    uk = np.array(unit_kind)
    d = a - v
    off = (np.abs(d) > 0.01 * v) & (np.abs(d) > 0.01)
    return {"rule": "signed BRepGProp area minus the v2 area of the triangles it was built from; a strip counted "
                    "whole (its two halves); counted when beyond 1% and 0.01 mm2",
            "strips_compared_whole": paired,
            "compared": {n: int((uk == k).sum()) for k, n in names.items()},
            "differing": {n: int((off & (uk == k)).sum()) for k, n in names.items()},
            "sum_abs_difference_mm2": {n: round(float(np.abs(d[uk == k]).sum()), 2) for k, n in names.items()},
            "sum_signed_difference_mm2": {n: round(float(d[uk == k].sum()), 2) for k, n in names.items()},
            "relative_difference_p01_p50_p99": {n: [round(float(x), 4) for x in np.percentile(d[uk == k] / v[uk == k],
                                                                                          (1, 50, 99))]
                                                for k, n in names.items() if (uk == k).any()},
            "largest_abs_difference_mm2": round(float(np.abs(d).max()), 2)}


def main(out_dir):
    from OCP.BinTools import BinTools
    from OCP.ShapeAnalysis import ShapeAnalysis_FreeBounds, ShapeAnalysis_Shell
    from OCP.TopAbs import TopAbs_EDGE, TopAbs_FACE, TopAbs_SHELL, TopAbs_SOLID
    from OCP.TopoDS import TopoDS_Shape

    out = Path(out_dir)
    t0 = time.time()
    shape = TopoDS_Shape()
    BinTools.Read_s(shape, str(out / "brep-body.bin"))
    root = str(shape.ShapeType()).split(".")[-1]
    fb = ShapeAnalysis_FreeBounds(shape, False, True, False)
    closed_w, open_w = fb.GetClosedWires(), fb.GetOpenWires()
    t_fb = time.time() - t0
    sas = ShapeAnalysis_Shell()
    sas.LoadShells(shape)
    bad = bool(sas.CheckOrientedShells(shape, True, False))
    rec = {
        "tool": "ShapeAnalysis_FreeBounds(shape, splitclosed=False, splitopen=True, checkinternaledges=False), "
                "topological (no sewing tolerance); ShapeAnalysis_Shell.CheckOrientedShells(alsofree=True)",
        "root_shape_type": root,
        "solids": count(shape, TopAbs_SOLID), "shells": count(shape, TopAbs_SHELL), "faces": count(shape, TopAbs_FACE),
        "free_edges_in_closed_wires": count(closed_w, TopAbs_EDGE),
        "free_edges_in_open_wires": count(open_w, TopAbs_EDGE),
        "shell_free_edges": count(sas.FreeEdges(), TopAbs_EDGE) if sas.HasFreeEdges() else 0,
        "shell_bad_edges_same_direction_twice": count(sas.BadEdges(), TopAbs_EDGE) if bad else 0,
        "seconds": {"free_bounds": round(t_fb, 1), "total": round(time.time() - t0, 1)},
    }
    p = out / "brep-body-build.json"
    s = json.loads(p.read_text())
    listed = s.get("check", {}).get("brepcheck_problems", {}).get("faces_listed", [])
    if listed:
        rec["brepcheck_faces_located"] = locate(shape, listed)
    s["free_bounds"] = rec
    kp = out / "brep-body-face-kinds.npy"
    if kp.exists():
        from OCP.TopExp import TopExp_Explorer

        faces, ex = [], TopExp_Explorer(shape, TopAbs_FACE)
        while ex.More():
            faces.append(ex.Current())
            ex.Next()
        kinds = np.load(kp)
        if len(kinds) != len(faces):
            raise ValueError("face table does not match the shape")
        vp = out / "brep-body-face-v2-area.npy"
        s["area_by_face_kind"], area = area_by_kind(faces, kinds, np.load(vp) if vp.exists() else None)
        np.save(out / "brep-body-face-area.npy", area)
    write_json(p, s)
    print(json.dumps(rec, indent=1))
    return rec


if __name__ == "__main__":
    main(sys.argv[1])
