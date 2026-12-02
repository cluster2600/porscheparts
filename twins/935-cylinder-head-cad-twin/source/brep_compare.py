"""Where the whole-body B-rep differs from the v2 body, and the evidence class of each face (#695).

Runs in the scorecard's environment and measures with score_twin.py's own
functions: the scan is re-read and hash-checked, the hardware rule and the Warp
kernel are the checker's. Nothing is taken from the B-rep builder except the
tessellation it wrote and the face index of each of its triangles.

What it writes follows params/brep-acceptance.json ("differing_regions" and
"inferred_closure"):

- every non-hardware scan facet is measured to the B-rep tessellation and to
  the v2 body in one run; delta = distance to the B-rep - distance to v2;
- the share within 0.2 mm of both bodies by zone and surface class, and the
  change in points of the whole scan area;
- clusters of facets whose delta exceeds 0.05 mm in magnitude or whose 0.2 mm
  verdict changes, joined by single linkage at 2 mm;
- the B-rep tessellation against the v2 surface both ways;
- one evidence class per B-rep face: observed when at least half of its
  tessellated area lies within 0.2 mm of the bare scan, inferred_closure
  otherwise.

Usage: brep_compare.py SCAN.obj FRAME.json V2.stl BREP_TESS.stl TESS_FACES.npy FACE_KINDS.npy OUT_DIR
Outputs: OUT_DIR/brep-body-compare.json, OUT_DIR/brep-body-face-tags.npy (0 observed, 1 inferred_closure)
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import score_twin as sc  # noqa: E402
from error_breakdown import classes  # noqa: E402

DELTA_MM = 0.05
LINK_MM = 2.0
MIN_CLUSTER_MM2 = 1.0
MAX_ROWS = 30
KINDS = ("cap", "strip", "triangle", "segment", "planar")


def wq(d, w, q):
    o = np.argsort(d)
    cw = np.cumsum(w[o]) / w.sum()
    return float(d[o][min(len(o) - 1, np.searchsorted(cw, q))])


def zone_of(z):
    for name, lo, hi in sc.Z_BANDS:
        if lo <= z < hi:
            return name
    return "outside"


def main(scan, frame_path, v2_path, brep_path, faces_npy, kinds_npy, out_dir):
    import trimesh
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    from scipy.spatial import cKDTree

    t0 = time.time()
    out = Path(out_dir)
    if sc.sha256(scan) != sc.SCAN_SHA256:
        raise SystemExit("scan hash mismatch")
    frame = json.loads(Path(frame_path).read_text())
    sm = trimesh.load(scan, process=False, force="mesh")
    rot = np.array(frame["rotation_scan_to_twin_rows"])
    sv = (np.asarray(sm.vertices, dtype=np.float64) - np.array(frame["origin_scan"])) @ rot.T
    sf = np.asarray(sm.faces, dtype=np.int64)
    s_cen, s_area = sc.tri_props(sv, sf)
    obs = ~sc.hardware_mask(s_cen, frame)
    cen, area = s_cen[obs], s_area[obs]
    t = sv[sf[obs]]
    s_n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
    s_n /= np.maximum(np.linalg.norm(s_n, axis=1), 1e-30)[:, None]
    total = float(area.sum())

    def load(p):
        m = trimesh.load(p, process=False, force="mesh")
        return np.asarray(m.vertices, dtype=np.float64), np.asarray(m.faces, dtype=np.int64)

    v2v, v2f = load(v2_path)
    bv, bf = load(brep_path)
    face_of = np.load(faces_npy)
    kinds = np.load(kinds_npy)
    if len(face_of) != len(bf):
        raise SystemExit("face index does not match the tessellation")
    d_v2 = sc.warp_distances(cen, v2v, v2f)
    d_b = sc.warp_distances(cen, bv, bf)
    delta = d_b - d_v2

    # ---- by zone and surface class
    zid = np.full(len(cen), -1)
    for k, (_, lo, hi) in enumerate(sc.Z_BANDS):
        zid[(cen[:, 2] >= lo) & (cen[:, 2] < hi)] = k

    def row(sel):
        a = area[sel]
        if a.sum() == 0:
            return None
        iv = float(a[d_v2[sel] <= 0.2].sum())
        ib = float(a[d_b[sel] <= 0.2].sum())
        return {"scan_area_share": round(float(a.sum() / total), 4),
                "v2_within_0.2_mm": round(iv / float(a.sum()), 5),
                "brep_within_0.2_mm": round(ib / float(a.sum()), 5),
                "change_points_of_whole_scan": round(100 * (ib - iv) / total, 3)}

    by_class = {"all": row(np.ones(len(cen), dtype=bool))}
    for name, sel in classes(s_n):
        by_class[name] = row(sel)
        for k, (zone, _, _) in enumerate(sc.Z_BANDS):
            r = row(sel & (zid == k))
            if r is not None:
                by_class[f"{zone}/{name}"] = r

    # ---- clusters of differing facets
    flag = (np.abs(delta) > DELTA_MM) | ((d_v2 <= 0.2) != (d_b <= 0.2))
    idx = np.flatnonzero(flag)
    clusters = []
    n_comp = 0
    if len(idx):
        pairs = cKDTree(cen[idx]).query_pairs(LINK_MM, output_type="ndarray")
        g = coo_matrix((np.ones(len(pairs)), (pairs[:, 0], pairs[:, 1])), shape=(len(idx), len(idx)))
        n_comp, lab = connected_components(g, directed=False)
        for c in range(n_comp):
            m = idx[lab == c]
            a = area[m]
            p = cen[m]
            gained = float(a[(d_b[m] <= 0.2) & (d_v2[m] > 0.2)].sum())
            lost = float(a[(d_b[m] > 0.2) & (d_v2[m] <= 0.2)].sum())
            j = int(np.argmax(np.abs(delta[m])))
            c3 = (p * a[:, None]).sum(axis=0) / a.sum()
            clusters.append({"area_mm2": round(float(a.sum()), 2), "facets": int(len(m)),
                             "centroid_mm": [round(float(x)) for x in c3],
                             "extent_mm": [[round(float(x)) for x in p.min(axis=0)], [round(float(x)) for x in p.max(axis=0)]],
                             "zone": zone_of(float(c3[2])),
                             "mean_delta_mm": round(float((delta[m] * a).sum() / a.sum()), 4),
                             "largest_delta_mm": round(float(delta[m][j]), 4),
                             "net_change_within_0.2_mm2": round(gained - lost, 2)})
    clusters.sort(key=lambda r: -r["area_mm2"])
    listed = [r for r in clusters if r["area_mm2"] >= MIN_CLUSTER_MM2][:MAX_ROWS]

    # ---- body to body
    def tri_area_cen(vv, ff):
        tt = vv[ff]
        return tt.mean(axis=1), 0.5 * np.linalg.norm(np.cross(tt[:, 1] - tt[:, 0], tt[:, 2] - tt[:, 0]), axis=1)

    b_cen, b_area = tri_area_cen(bv, bf)
    v_cen, v_area = tri_area_cen(v2v, v2f)
    d_bv = sc.warp_distances(b_cen, v2v, v2f)
    d_vb = sc.warp_distances(v_cen, bv, bf)
    b_kind = kinds[face_of]

    def stats(d, w):
        return {"p50_mm": round(wq(d, w, 0.5), 5), "p99_mm": round(wq(d, w, 0.99), 5), "max_mm": round(float(d.max()), 5)}

    body = {"brep_to_v2": stats(d_bv, b_area), "v2_to_brep": stats(d_vb, v_area),
            "brep_area_mm2": round(float(b_area.sum()), 1), "v2_area_mm2": round(float(v_area.sum()), 1),
            "brep_area_farther_than_mm": {}}
    for lim in (0.01, 0.05):
        body["brep_area_farther_than_mm"][str(lim)] = {
            KINDS[k]: round(float(b_area[(b_kind == k) & (d_bv > lim)].sum()), 2) for k in range(len(KINDS))}

    # ---- evidence class per face, from the B-rep tessellation's distance to the bare scan
    keep_f = sf[obs]
    used = np.unique(keep_f)
    remap = -np.ones(len(sv), dtype=np.int64)
    remap[used] = np.arange(len(used))
    d_scan = sc.warp_distances(b_cen, sv[used], remap[keep_f])
    supported = d_scan <= sc.SUPPORT_MM
    nf = int(face_of.max()) + 1
    f_area = np.bincount(face_of, weights=b_area, minlength=nf)
    f_sup = np.bincount(face_of, weights=b_area * supported, minlength=nf)
    tags = (f_sup < 0.5 * np.maximum(f_area, 1e-30)).astype(np.int8)
    np.save(out / "brep-body-face-tags.npy", tags)
    tri_tag = tags[face_of]
    classes_rec = {
        "rule": "observed when at least half of the face's tessellated area lies within 0.2 mm of the bare scan",
        "faces": {"observed": int((tags == 0).sum()), "inferred_closure": int((tags == 1).sum())},
        "area_mm2": {"observed": round(float(b_area[tri_tag == 0].sum()), 1),
                     "inferred_closure": round(float(b_area[tri_tag == 1].sum()), 1)},
        "triangle_level_inferred_area_mm2": round(float(b_area[~supported].sum()), 1),
        "area_whose_triangle_class_differs_from_its_face_mm2": round(
            float(b_area[(tri_tag == 1) == supported].sum()), 1),
        "by_face_kind": {KINDS[k]: {"faces": int((kinds == k).sum()),
                                    "inferred_closure_faces": int(((kinds == k) & (tags == 1)).sum())}
                         for k in range(len(KINDS))},
    }

    rec = {
        "schema": "935-cad-twin-brep-compare/1",
        "checker": "score_twin.py functions (scan hash, hardware rule, Warp kernel); no code of the builder",
        "scan_area_mm2": round(total, 1),
        "delta_threshold_mm": DELTA_MM, "link_mm": LINK_MM,
        "scan_to_bodies": {
            "v2": {"p50": round(wq(d_v2, area, 0.5), 4), "p95": round(wq(d_v2, area, 0.95), 4),
                   "within_0.2": round(float(area[d_v2 <= 0.2].sum() / total), 5)},
            "brep": {"p50": round(wq(d_b, area, 0.5), 4), "p95": round(wq(d_b, area, 0.95), 4),
                     "within_0.2": round(float(area[d_b <= 0.2].sum() / total), 5)},
            "delta_mm": {"p1": round(wq(delta, area, 0.01), 5), "p50": round(wq(delta, area, 0.5), 5),
                         "p99": round(wq(delta, area, 0.99), 5),
                         "min": round(float(delta.min()), 4), "max": round(float(delta.max()), 4)},
            "area_with_abs_delta_above_mm2": {str(x): round(float(area[np.abs(delta) > x].sum()), 2)
                                              for x in (0.005, 0.01, 0.05, 0.1)},
        },
        "by_zone_and_class": by_class,
        "clusters": {"flagged_facets": int(len(idx)), "flagged_area_mm2": round(float(area[idx].sum()), 2),
                     "count": int(n_comp),
                     "count_at_least_1_mm2": sum(1 for r in clusters if r["area_mm2"] >= MIN_CLUSTER_MM2),
                     "net_change_within_0.2_mm2": round(sum(r["net_change_within_0.2_mm2"] for r in clusters), 2),
                     "listed": listed},
        "body_to_body": body,
        "evidence_classes": classes_rec,
        "seconds": round(time.time() - t0, 1),
    }
    (out / "brep-body-compare.json").write_text(json.dumps(rec, indent=1) + "\n")
    print(json.dumps({k: rec[k] for k in ("scan_to_bodies", "body_to_body")}, indent=1))
    print("clusters", rec["clusters"]["count"], rec["clusters"]["count_at_least_1_mm2"],
          "| classes", classes_rec["faces"], classes_rec["area_mm2"])


if __name__ == "__main__":
    main(*sys.argv[1:8])
