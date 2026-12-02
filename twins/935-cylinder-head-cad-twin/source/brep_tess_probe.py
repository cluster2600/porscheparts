"""How many triangles the acceptance's tessellation would give on the whole-body B-rep (#695).

params/brep-acceptance.json scores the B-rep on a BRepMesh_IncrementalMesh
tessellation with a linear deflection of at most 0.01 mm and an angular
deflection of at most 0.1 rad. On attempt b2 the whole-shape run was killed
by its 6 GiB cap about a minute in. This probe measures why without meshing
the whole shape: it draws a fixed random sample of faces of each kind, meshes
each face alone with the most lenient parameters the acceptance admits (any
admissible setting is finer and gives more triangles), counts the triangles,
frees the face's mesh, and extrapolates to all faces of that kind by their
share of the v2 area. Two coarser settings, outside the acceptance, are
measured for the visual check only.

Usage: brep_tess_probe.py OUT_DIR [PER_KIND]   (writes OUT_DIR/brep-body-tess-probe.json)
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import brep_body  # noqa: E402
from twin_common import write_json  # noqa: E402

SEED = 695
ACCEPTANCE_SETTING = (0.01, 0.1)              # the most lenient tessellation the acceptance admits
VISUAL_SETTINGS = ((0.1, 0.5), (0.25, 1.0))   # outside the acceptance: for the visual check only
V2_TRIANGLES = 2262390


def main(out_dir, per_kind=25):
    from OCP.BRep import BRep_Tool
    from OCP.BRepMesh import BRepMesh_IncrementalMesh
    from OCP.BRepTools import BRepTools
    from OCP.GeomAbs import GeomAbs_BSplineSurface
    from OCP.BRepAdaptor import BRepAdaptor_Surface
    from OCP.TopLoc import TopLoc_Location

    out = Path(out_dir)
    t0 = time.time()
    _, faces = brep_body.read_shape(out)
    kinds = np.load(out / "brep-body-face-kinds.npy")
    v2_area = np.load(out / "brep-body-face-v2-area.npy")
    names = {v: k for k, v in brep_body.KIND_CODE.items()}
    rng = np.random.default_rng(SEED)
    picks = {k: np.sort(rng.choice(np.flatnonzero(kinds == k), size=min(per_kind, int((kinds == k).sum())),
                                   replace=False)) for k in sorted(names) if (kinds == k).any()}
    settings = [ACCEPTANCE_SETTING, *VISUAL_SETTINGS]
    by_setting = []
    for lin, ang in settings:
        rows, total, secs = {}, 0.0, 0.0
        for k, pick in picks.items():
            n, t1, per_face = 0, time.time(), []
            for i in pick:
                f = faces[int(i)]
                BRepMesh_IncrementalMesh(f, lin, False, ang, False)
                pt = BRep_Tool.Triangulation_s(f, TopLoc_Location())
                c = pt.NbTriangles() if pt is not None else 0
                n += c
                per_face.append(c)
                BRepTools.Clean_s(f)
            est = n / v2_area[pick].sum() * v2_area[kinds == k].sum()
            total += est
            secs += time.time() - t1
            rows[names[k]] = {"faces_of_kind": int((kinds == k).sum()), "sampled": int(len(pick)),
                              "sample_v2_area_mm2": round(float(v2_area[pick].sum()), 2),
                              "sample_triangles": int(n), "sample_largest_face_triangles": int(max(per_face)),
                              "estimated_triangles": int(round(est)), "sample_seconds": round(time.time() - t1, 1)}
        by_setting.append({"linear_deflection_mm": lin, "angular_deflection_rad": ang,
                           "admitted_by_acceptance": (lin, ang) == ACCEPTANCE_SETTING,
                           "by_kind": rows, "estimated_triangles": int(round(total)),
                           "times_v2_triangles": round(total / V2_TRIANGLES, 1),
                           "sample_seconds": round(secs, 1)})
        print(json.dumps(by_setting[-1]), flush=True)
    # poles of the sampled ruled faces: the strips are only C0 at every knot
    poles = []
    for k in (brep_body.KIND_CODE["strip"], brep_body.KIND_CODE["segment"]):
        for i in picks.get(k, []):
            s = BRepAdaptor_Surface(faces[int(i)])
            if s.GetType() == GeomAbs_BSplineSurface:
                poles.append(int(s.NbUPoles()))
    rec = {"schema": "935-cad-twin-brep-tess-probe/1", "seed": SEED, "per_kind": per_kind,
           "method": "each sampled face meshed alone with BRepMesh_IncrementalMesh(face, linear, relative=False, "
                     "angular, parallel=False), its mesh freed after counting; estimate = sample triangles per mm2 "
                     "of v2 area times the v2 area of all faces of the kind",
           "ruled_faces_sampled_u_poles": {"min": min(poles), "median": float(np.median(poles)), "max": max(poles)},
           "settings": by_setting, "seconds": round(time.time() - t0, 1)}
    write_json(out / "brep-body-tess-probe.json", rec)
    return rec


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 25)
