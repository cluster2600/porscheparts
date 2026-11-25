"""Judge a whole-body B-rep attempt against the acceptance fixed before it (#695).

Reads params/brep-acceptance.json, the reference scorecard, the B-rep's
scorecard written by score_twin.py, and the private build, export and
comparison receipts of each attempt; writes params/brep-body.json. Every
verdict is recomputed from the numbers by evaluate(), which the tests call
again on the committed record. Standard library only.

The control of the acceptance (the reference body re-scored in the same
environment first) is params/scorecard-v2-loft-s025-rescore.json; control()
decides whether the committed reference numbers or the re-scored ones judge
the B-rep.

Usage: brep_record.py PARAMS_DIR ACCEPTANCE_COMMIT ACCEPTANCE_TIME RENDER.json ATTEMPT_DIR [ATTEMPT_DIR ...]
       (the last attempt directory is the one judged; the earlier ones are kept as failed attempts)
"""

from __future__ import annotations

import json
import sys
from datetime import datetime
from pathlib import Path

# acceptance key -> (path in a scorecard, True when higher is better)
METRICS = {
    "scan_to_twin_share_within_0.1_mm": (("scan_to_twin", "area_share_within_mm", "0.1"), True),
    "scan_to_twin_share_within_0.2_mm": (("scan_to_twin", "area_share_within_mm", "0.2"), True),
    "scan_to_twin_share_within_0.5_mm": (("scan_to_twin", "area_share_within_mm", "0.5"), True),
    "scan_to_twin_share_within_1.0_mm": (("scan_to_twin", "area_share_within_mm", "1.0"), True),
    "scan_to_twin_p50_mm": (("scan_to_twin", "p50"), False),
    "scan_to_twin_p95_mm": (("scan_to_twin", "p95"), False),
    "scan_to_twin_p99_mm": (("scan_to_twin", "p99"), False),
    "twin_area_observed_supported_share": (("twin_area_observed_supported_share",), True),
}
ZONES = ("deck_zone", "fin_zone", "cam_zone")
METHOD = {
    "tool": "source/brep_body.py: OCCT (OCP 7.9) BRep_Builder, no Boolean; source/brep_validity.py and "
            "source/brep_tess_probe.py for the checks that ran; source/score_twin.py and source/brep_compare.py "
            "are the scorecard and the comparison of a scored attempt (they need the acceptance's tessellation "
            "and did not run on b2); source/render_brep_check.py for the visual check",
    "scripts": {"build": "source/brep_body.py as committed in 3297bd40 (SHA-256 67a6d841...), unchanged for "
                         "check and tess; export() changed afterwards and was not run on b2"},
    "input": "the v2 body v2-loft-s025 (closed triangle solid, double precision) and the ends of its 410 band files",
    "steps": [
        "walls cut at the 411 section heights where a triangle crosses one (none did)",
        "caps: connected horizontal triangles at one height and normal sign, one planar face each",
        "strips: a band's wall that is an annulus between one bottom and one top ring becomes two degree (1, 1) "
        "B-spline faces ruled between the rings, the map between the rings by closest points and a longest "
        "increasing subsequence",
        "segments: inside a wall that is not an annulus, runs of triangles between one bottom and one top ring "
        "become ruled faces bounded by the body's own rulings",
        "planar polygons (from attempt b2): leftover wall triangles that are exactly coplanar with a neighbour "
        "are merged into one planar face; the rest stay single planar triangles",
        "edges: the polylines where two faces meet, as degree-1 B-splines in chord length, with exact pcurves",
        "shells from face connectivity; the largest is the outer shell, the others are the enclosed voids",
    ],
    "inferred_closure": "each face carries observed or inferred_closure by the rule of the acceptance file, "
                        "written into the STEP as a name and a display colour",
}


def dig(d, path):
    for k in path:
        d = d[k]
    return d


def score_rows(acc, ref, new):
    """One row per tolerated metric: reference, B-rep, how much worse, allowed, passed."""

    tol = acc["scorecard"]["the_brep_may_be_worse_than_the_reference_by_at_most"]
    rows = {}
    for key, (path, higher) in METRICS.items():
        r, n = dig(ref, path), dig(new, path)
        worse = (r - n) if higher else (n - r)
        rows[key] = {"reference": r, "brep": n, "worse_by": round(worse, 6), "allowed": tol[key],
                     "passed": worse <= tol[key] + 1e-12}
    for z in ZONES:
        path = ("scan_to_twin_by_zone", z, "area_share_within_mm", "0.2")
        r, n = dig(ref, path), dig(new, path)
        allowed = tol["share_within_0.2_mm_in_each_zone_deck_fin_cam"]
        rows[f"{z}_share_within_0.2_mm"] = {"reference": r, "brep": n, "worse_by": round(r - n, 6),
                                            "allowed": allowed, "passed": r - n <= allowed + 1e-12}
    rows["oracle"] = {"brep": new["oracle_check"]["passed"], "passed": bool(new["oracle_check"]["passed"])}
    return rows


def validity_rows(build, export, ref_volume):
    """The validity items of the acceptance, from the build and export receipts."""

    chk = build["check"]
    fb = build.get("free_bounds")
    vol = chk["volume_mm3"]
    # the B-rep's own area by face kind (BRepGProp, brep_validity.py); the tessellation's when that is absent
    kinds = build["area_by_face_kind"]["share"] if "area_by_face_kind" in build else build.get("area_share_by_face_kind")
    if fb is None:
        one_solid = {"value": {"solids": chk["solids"], "root_shape_type": None}, "passed": False}
        closed = {"value": None, "passed": False}
    else:
        one_solid = {"value": {"solids": chk["solids"], "root_shape_type": fb["root_shape_type"],
                               "shells": fb["shells"]},
                     "passed": chk["solids"] == 1 and fb["solids"] == 1 and fb["root_shape_type"] == "TopAbs_SOLID"}
        free = fb["free_edges_in_closed_wires"] + fb["free_edges_in_open_wires"]
        closed = {"value": {"shapeanalysis_free_edges": free, "edges_with_one_face": chk["edges_with_one_face"]},
                  "passed": free == 0 and chk["edges_with_one_face"] == 0}
    rows = {
        "brepcheck": {"value": chk["brepcheck_valid"],
                      "problems": {k: v for k, v in chk["brepcheck_problems"].items() if k != "faces_listed"},
                      "passed": bool(chk["brepcheck_valid"])},
        "one_solid": one_solid,
        "closed": closed,
        "volume": {"value": vol, "reference": ref_volume,
                   "relative_difference": round((vol - ref_volume) / ref_volume, 6),
                   "passed": vol > 0 and abs(vol - ref_volume) <= 0.005 * ref_volume},
        "not_a_triangle_copy": {"value": kinds["triangle"] if kinds else None, "area_share_by_face_kind": kinds,
                                "faces_by_kind": build["faces"], "executed": bool(kinds),
                                "passed": bool(kinds) and kinds["triangle"] <= 0.10},
    }
    if export is None:
        rows["step_round_trip"] = {"value": None, "executed": False, "passed": False}
    else:
        rb = export["read_back"]
        rows["step_round_trip"] = {"value": rb, "passed": rb["solids"] == 1 and rb["brepcheck_valid"]
                                   and rb["faces"] == chk["faces"]}
    return rows


def numbers(d, path=()):
    """Every share and percentile of a scorecard, keyed by its path."""

    out = {}
    for k, x in d.items():
        p = path + (k,)
        if isinstance(x, dict):
            out.update(numbers(x, p))
        elif isinstance(x, float) and ("area_share_within_mm" in p or k == "twin_area_observed_supported_share"
                                       or k in ("p50", "p90", "p95", "p99")):
            out["/".join(p)] = x
    return out


def control(ref, rescore):
    """The acceptance's control: the reference body re-scored in the same environment before the B-rep."""

    a, b = numbers(ref), numbers(rescore)
    share = [abs(a[k] - b[k]) for k in a if "share" in k]
    pct = [abs(a[k] - b[k]) for k in a if "share" not in k]
    worst_share, worst_pct = max(share), max(pct)
    ok = set(a) == set(b) and worst_share <= 0.0005 and worst_pct <= 0.001
    return {"compared": len(a), "largest_share_difference": round(worst_share, 6),
            "largest_percentile_difference_mm": round(worst_pct, 6),
            "same_surface": ref["twin_surface_sha256"] == rescore["twin_surface_sha256"],
            "reproduced": bool(ok and ref["twin_surface_sha256"] == rescore["twin_surface_sha256"]),
            "reference_used": "committed" if ok else "re-scored"}


def evaluate(acc, ref, new, build, export, ref_volume):
    """Every item of the acceptance: passed, failed on a measured value, or not executed."""

    if "check" not in build:
        return {"validity": {}, "scorecard": {}, "failed": [f"not completed: {build.get('outcome', 'no check')}"],
                "not_executed": [], "accepted": False}
    val = validity_rows(build, export, ref_volume)
    sco = score_rows(acc, ref, new) if new is not None else {}
    failed = [f"validity:{k}" for k, r in val.items() if r.get("executed", True) and not r["passed"]]
    failed += [f"scorecard:{k}" for k, r in sco.items() if not r["passed"]]
    not_executed = [f"validity:{k}" for k, r in val.items() if not r.get("executed", True)]
    if new is None:
        not_executed += ["scorecard:tolerances_and_oracle", "differing_regions", "inferred_closure"]
    return {"validity": val, "scorecard": sco, "failed": failed, "not_executed": not_executed,
            "accepted": not failed and not not_executed}


def why_not_scored(probe, costs):
    """The acceptance's tessellation measured on a sample, when it could not be produced for the whole body."""

    if probe is None:
        return None
    adm = next(s for s in probe["settings"] if s["admitted_by_acceptance"])
    return {"tessellation_rule": "BRepMesh_IncrementalMesh, absolute linear deflection at most 0.01 mm, angular at "
                                 "most 0.1 rad (params/brep-acceptance.json)",
            "most_lenient_admitted_setting": [adm["linear_deflection_mm"], adm["angular_deflection_rad"]],
            "estimated_triangles": adm["estimated_triangles"], "times_v2_triangles": adm["times_v2_triangles"],
            "estimated_triangles_by_kind": {k: r["estimated_triangles"] for k, r in adm["by_kind"].items()},
            "whole_shape_run": (costs or {}).get("stages", {}).get("tess"),
            "reading": "every admitted setting is finer than the one measured and gives more triangles; the ruled "
                       "faces are only C0 at every knot and the angular rule refines at each crease"}


def load(p):
    p = Path(p)
    return json.loads(p.read_text()) if p.exists() else None


def main(params, commit, committed, render, *attempts):
    params = Path(params)
    acc = json.loads((params / "brep-acceptance.json").read_text())
    ref = json.loads((params / "scorecard-v2-loft-s025.json").read_text())
    rescore = json.loads((params / "scorecard-v2-loft-s025-rescore.json").read_text())
    ctl = control(ref, rescore)
    ref_used = ref if ctl["reference_used"] == "committed" else rescore
    ref_volume = acc["reference_body"]["volume_mm3"]
    runs = []
    for i, d in enumerate(attempts):
        d = Path(d)
        build = load(d / "brep-body-build.json")
        export = load(d / "brep-body-export.json")
        compare = load(d / "brep-body-compare.json")
        probe = load(d / "brep-body-tess-probe.json")
        costs = load(d / "brep-body-costs.json")
        new = load(params / f"scorecard-brep-body-{d.name}.json")
        run = {"attempt": d.name, "build": build, "export": export}
        if build is not None:
            run["evaluation"] = evaluate(acc, ref_used, new, build, export, ref_volume)
            started = datetime.fromisoformat(build["started_utc"])
            run["built_after_acceptance"] = started > datetime.fromisoformat(committed)
        if compare is not None:
            run["comparison"] = compare
        if probe is not None:
            run["tessellation_probe"] = probe
            run["why_not_scored"] = why_not_scored(probe, costs)
        if costs is not None:
            run["costs"] = costs
        if new is not None:
            run["scorecard"] = f"params/scorecard-brep-body-{d.name}.json"
        runs.append(run)
    final = runs[-1]
    rec = {
        "schema": "935-cad-twin-brep-body/1",
        "issue": "#695",
        "acceptance": {"file": "params/brep-acceptance.json", "commit": commit, "committed": committed},
        "reference": {"body": "v2-loft-s025", "scorecard": "params/scorecard-v2-loft-s025.json",
                      "control": "params/scorecard-v2-loft-s025-rescore.json", "control_result": ctl},
        "method": METHOD,
        "render": json.loads(Path(render).read_text()) if render and Path(render).exists() else None,
        "attempts": runs,
        "verdict": {"attempt": final["attempt"],
                    "accepted": bool(final.get("evaluation", {}).get("accepted", False)),
                    "failed_items": final.get("evaluation", {}).get("failed", ["not built"]),
                    "not_executed_items": final.get("evaluation", {}).get("not_executed", []),
                    "why_not_executed": final.get("why_not_scored")},
        "limits": "distances to the acquired scan and to the v2 body only; says nothing about unobserved "
                  "geometry, physical calibration or function. The B-rep's own checks never certify it",
    }
    (params / "brep-body.json").write_text(json.dumps(rec, indent=1) + "\n")
    print(json.dumps(rec["verdict"], indent=1))


if __name__ == "__main__":
    main(*sys.argv[1:])
