#!/usr/bin/env python3
"""Steel concept of the 993 Turbo engine carrier with its folds drawn as bends, as one solid (C3D10).

Runs the frozen plan next to this file, one run at a time, and keeps what a later reading needs:
the deck, the result file of the solver, the positions of the nodes before the bar is bent and a
record. It reads the travel of the bracket and the balance of forces only. No stress is read here.

    bend_model.py WORK                          every run of plan.json, the coarse level first
    bend_model.py WORK --only NAME [NAME ...]   named runs, as VARIANT__LEVEL
    bend_model.py WORK --mesh-only              build and mesh, solve nothing
    bend_model.py WORK --trial 6:2              one run outside the plan (general size : bend size), to try the script

Concept study only. The inside radius of a bend is a declared assumption, not a reading of the
original part. No fit, strength, fatigue or manufacturing claim follows from a run.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from pathlib import Path

import gmsh
import numpy as np

HERE = Path(__file__).resolve().parent
BASE = HERE.parent / "steel-concept-20261230"
sys.path.insert(0, str(BASE))
from carrier_model import UNIT_STEPS, bolt_centres, bow, edge_y, parameters, supports_for  # noqa: E402
from shellfe import STEEL, RigidBody, ccx_version, equilibrium, read_dat, ref_results, run_ccx, sha256  # noqa: E402
from solid_check import take_mesh, volume, write_solid_deck  # noqa: E402

REUSED = ("shellfe.py", "carrier_model.py", "solid_check.py")
JOB_SETTINGS = ("name", "variant", "level", "pad_blend", "inside_radius", "size", "bend_size", "memory_kb")
POOR_QUALITY = 0.1


def source_hashes() -> dict:
    return {"bend_model.py": sha256(HERE / "bend_model.py"), **{name: sha256(BASE / name) for name in REUSED}}


def fingerprint(job: dict, stamp: dict) -> str:
    """SHA-256 of the source hashes, the plan, the tool versions and the settings of one run."""
    payload = {"stamp": stamp, "job": {key: job.get(key) for key in JOB_SETTINGS}}
    return hashlib.sha256(json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def long_curves(z_level: float) -> list[int]:
    """Curves at one height that run along the bar: the lines where the web meets a folded edge."""
    found = []
    for _, tag in gmsh.model.getEntities(1):
        x0, _, z0, x1, _, z1 = gmsh.model.getBoundingBox(1, tag)
        if abs(z0 - z_level) < 2e-3 and abs(z1 - z_level) < 2e-3 and x1 - x0 > 20.0:
            found.append(tag)
    return found


def draw(p: dict, r_i: float) -> dict:
    """The sheet as one solid in the open Gmsh model, flat (before the bar is bent). Returns what was built."""
    t, b = p["t"], p["flange"]
    xp, xe, w = p["pad_half_length"], p["x_end"], p["pad_blend"]
    if w <= 0 or p["closed_back"]:
        raise ValueError("this model covers the open section with the rounded outline only")
    occ = gmsh.model.occ
    # Web: the rounded outline (lines and parabolas, as in carrier_model) with the four bolt holes, 3 mm thick.
    xs = [-xe, -xp - w, -xp, -xp + w, xp - w, xp, xp + w, xe]
    curves, ends = {}, {}
    for side in (-1, 1):
        level = float(edge_y(0.0, p, side))
        pts = [occ.addPoint(x, level if abs(x) == xp else float(edge_y(x, p, side)), -t / 2) for x in xs]
        curves[side] = [occ.addLine(pts[0], pts[1]), occ.addBezier(pts[1:4]), occ.addLine(pts[3], pts[4]),
                        occ.addBezier(pts[4:7]), occ.addLine(pts[6], pts[7])]
        ends[side] = (pts[0], pts[7])
    right, left = occ.addLine(ends[-1][1], ends[1][1]), occ.addLine(ends[1][0], ends[-1][0])
    loops = [occ.addCurveLoop(curves[-1] + [right] + curves[1][::-1] + [left])]
    for cx, cy in bolt_centres(p):
        loops.append(occ.addCurveLoop([occ.addCircle(cx, cy, -t / 2, p["bolt_hole"] / 2)]))
    solids = [e for e in occ.extrude([(2, occ.addPlaneSurface(loops))], 0, 0, t) if e[0] == 3]
    # Folded edges: a band of the sheet thickness whose mid-surface stands on the outline, from the free edge
    # up to the top face of the web. Each face is lines and parabolas again, tangent where they meet, so
    # that a bend can follow it: the parabola is tangent to the two offset lines at the ends of the rounding.
    for side in (-1, 1):
        pad = p["group_up"] + side * p["pad_height"] / 2
        k = (side * p["tip_height"] / 2 - pad) / (xe - xp)
        lean = float(np.hypot(1.0, k))
        faces = []
        for sign in (-1, 1):
            level = pad + sign * t / 2
            corner = xp + sign * t / 2 * (1 - lean) / k
            at_end, at_blend = pad + k * (xe - xp) + sign * t / 2 * lean, pad + k * w + sign * t / 2 * lean
            spots = [(-xe, at_end), (-xp - w, at_blend), (-corner, level), (-xp + w, level),
                     (xp - w, level), (corner, level), (xp + w, at_blend), (xe, at_end)]
            pts = [occ.addPoint(a, c, -b) for a, c in spots]
            faces.append((pts, [occ.addLine(pts[0], pts[1]), occ.addBezier(pts[1:4]), occ.addLine(pts[3], pts[4]),
                                occ.addBezier(pts[4:7]), occ.addLine(pts[6], pts[7])]))
        (low_pts, low), (high_pts, high) = faces
        loop = occ.addCurveLoop(low + [occ.addLine(low_pts[-1], high_pts[-1])] + high[::-1]
                                + [occ.addLine(high_pts[0], low_pts[0])])
        solids += [e for e in occ.extrude([(2, occ.addPlaneSurface([loop]))], 0, 0, b + t / 2) if e[0] == 3]
    occ.fuse(solids[:1], solids[1:])
    occ.synchronize()
    if len(gmsh.model.getEntities(3)) != 1:
        raise ValueError("web and folded edges did not fuse into one solid")
    # The folds as bends of constant thickness: rounded on the inside with the inside radius, at the bottom
    # of the web, and on the outside with that radius plus the thickness, at its top; both about one axis.
    info = {}
    for level, radius, key in ((-t / 2, r_i, "inside"), (t / 2, r_i + t, "outside")):
        edges = long_curves(level)
        info[f"{key}_edges"] = len(edges)
        occ.fillet([gmsh.model.getEntities(3)[0][1]], edges, [radius])
        occ.synchronize()
        if len(gmsh.model.getEntities(3)) != 1:
            raise ValueError(f"rounding the {key} of the folds left {len(gmsh.model.getEntities(3))} solids")
    bends = []
    for _, tag in gmsh.model.getEntities(2):
        x0, _, z0, x1, _, z1 = gmsh.model.getBoundingBox(2, tag)
        if x1 - x0 > 20.0 and z1 - z0 > 1.0 and z0 > -(t / 2 + r_i) - 0.01:
            bends.append(tag)
    info["bend_surfaces"] = len(bends)
    if (info["inside_edges"], info["outside_edges"], len(bends)) != (10, 10, 20):
        raise ValueError(f"the bends were not built as planned: {info}")
    info["volume_drawn_mm3"] = float(occ.getMass(3, gmsh.model.getEntities(3)[0][1]))
    info["bends"] = bends
    return info


def build(p: dict, r_i: float, size: float, bend_size: float) -> dict:
    """Mesh of the sheet with its bends: flat and bent node positions, tetrahedra, quality and what was built."""
    gmsh.initialize()
    try:
        gmsh.option.setNumber("General.Terminal", 0)
        info = draw(p, r_i)
        bends = info.pop("bends")
        field = gmsh.model.mesh.field
        distance = field.add("Distance")
        field.setNumbers(distance, "SurfacesList", bends)       # the bend size in the bends only, then growing
        field.setNumber(distance, "Sampling", 250)
        threshold = field.add("Threshold")
        field.setNumber(threshold, "InField", distance)
        field.setNumber(threshold, "SizeMin", bend_size)
        field.setNumber(threshold, "SizeMax", size)
        field.setNumber(threshold, "DistMin", 0.3)
        field.setNumber(threshold, "DistMax", 0.3 + 3 * size)
        field.setAsBackgroundMesh(threshold)
        gmsh.option.setNumber("Mesh.MeshSizeExtendFromBoundary", 0)
        gmsh.option.setNumber("Mesh.MeshSizeFromPoints", 0)
        gmsh.option.setNumber("Mesh.MeshSizeFromCurvature", 0)
        gmsh.option.setNumber("Mesh.MeshSizeMax", size)
        gmsh.option.setNumber("Mesh.MeshSizeMin", min(bend_size, 1.0) / 2)
        gmsh.option.setNumber("Mesh.ElementOrder", 2)
        gmsh.option.setNumber("Mesh.HighOrderOptimize", 2)
        start = time.time()
        gmsh.model.mesh.generate(3)
        info["mesh_s"] = round(time.time() - start, 1)
        flat, tets, quality = take_mesh()
        _, element_tags, _ = gmsh.model.mesh.getElements(3)
        tags = [int(tag) for block in element_tags for tag in block]
        each = np.array(gmsh.model.mesh.getElementQualities(tags, "minSICN"))
    finally:
        gmsh.finalize()
    poor = np.flatnonzero(each < POOR_QUALITY)
    worst = poor[np.argsort(each[poor])]
    info.update({"min_element_quality_sicn": quality, "elements_below_quality": int(len(poor)),
                 "poor_elements": [{"element": int(i) + 1, "quality": round(float(each[i]), 4),
                                    "nodes": [int(n) for n in tets[i]]} for i in worst]})
    return {"flat": flat, "xyz": bow(flat, p), "tets": tets, "info": info}


def bodies_for(p: dict, flat: np.ndarray) -> list[RigidBody]:
    """Bracket and mounts as in the solid check of the study of 30 December."""
    ids = np.arange(1, len(flat) + 1)
    near_bolt = np.zeros(len(flat), dtype=bool)
    for cx, cy in bolt_centres(p):
        near_bolt |= np.hypot(flat[:, 0] - cx, flat[:, 1] - cy) <= p["washer"] / 2 + 1e-9
    in_web = np.abs(flat[:, 2]) <= p["t"] / 2 + 1e-6
    joint = p["x_end"] - p["joint_strip"] - 1e-9
    ref = bow(np.array([[p["group_side"], p["group_up"], 0.0]]), p)[0]
    mount = {s: bow(np.array([[s * p["x_tube"], p["mount_height"], p["tube_offset"]]]), p)[0] for s in (-1, 1)}
    return [RigidBody("bracket", ids[in_web & near_bolt], tuple(ref)),
            RigidBody("mount_l", ids[flat[:, 0] <= -joint], tuple(mount[-1])),
            RigidBody("mount_r", ids[flat[:, 0] >= joint], tuple(mount[1]))]


def one(job: dict, stamp: dict, mesh_only: bool) -> dict:
    work = Path(job["work"])
    work.mkdir(parents=True, exist_ok=True)
    record_path = work / "record.json"
    if record_path.exists() and not mesh_only:
        try:
            earlier = json.loads(record_path.read_text())
        except ValueError:
            earlier = {}
        if (earlier.get("fingerprint") == job["fingerprint"] and earlier.get("status") == "ok"
                and (work / "solid.frd").exists()):
            return earlier
    record = {key: job.get(key) for key in JOB_SETTINGS}
    record.update({"fingerprint": job["fingerprint"], "stamp": stamp, "trial": bool(job.get("trial"))})
    try:
        p = parameters(pad_blend=job["pad_blend"])
        mesh = build(p, job["inside_radius"], job["size"], job["bend_size"])
        flat, xyz, tets = mesh["flat"], mesh["xyz"], mesh["tets"]
        mesh_volume = volume(xyz, tets)         # after the bar is bent: bending it stretches the arms a little
        record.update({"sheet": {"t_mm": p["t"], "edge_depth_mm": p["flange"], "pad_blend_mm": p["pad_blend"]},
                       "nodes": int(len(xyz)), "elements": int(len(tets)), "volume_mesh_mm3": mesh_volume,
                       "volume_flat_mesh_mm3": volume(flat, tets),
                       "mass_kg": mesh_volume * STEEL["rho_t_mm3"] * 1000.0, **mesh["info"]})
        if mesh_only:
            record["status"] = "meshed"
            return record
        bodies = bodies_for(p, flat)
        boundary, _ = supports_for("roller")
        deck = work / "solid.inp"
        write_solid_deck(deck, xyz, tets, bodies, UNIT_STEPS, boundary, STEEL)
        np.save(work / "flat.npy", flat)
        cap = {"memory_kb": int(job["memory_kb"])} if job.get("memory_kb") else {}
        record["solve"] = run_ccx(deck, timeout_s=6 * 3600, **cap)
        results = ref_results(read_dat(deck.with_suffix(".dat")), bodies, len(UNIT_STEPS))
        record["rigid_nodes"] = {body.name: int(len(body.nodes)) for body in bodies}
        record["cases"] = {}
        for i, step in enumerate(UNIT_STEPS):
            res = results[i]
            kind, dof, value = step.cloads[0][1], step.cloads[0][2], step.cloads[0][3]
            moved = res["bracket"]["u_mm" if kind == "ref" else "rot_rad"][dof - 1]
            record["cases"][step.name] = {
                "load": {"kind": "force_N" if kind == "ref" else "moment_Nmm", "dof": dof, "value": value},
                "bracket_u_mm": res["bracket"]["u_mm"], "bracket_rot_rad": res["bracket"]["rot_rad"],
                "bracket_holding_moment_Nmm": res["bracket"]["rm_Nmm"], "mount_l": res["mount_l"],
                "mount_r": res["mount_r"], "compliance": moved / value,
                "equilibrium": equilibrium(step, res, bodies, bodies[0].ref_xyz)}
        frd = deck.with_suffix(".frd")
        record["kept"] = {"result_file": frd.name, "result_file_bytes": frd.stat().st_size,
                          "result_file_sha256": sha256(frd), "flat_positions": "flat.npy",
                          "flat_positions_sha256": sha256(work / "flat.npy")}
        record["status"] = "ok"
    except Exception as error:                                   # a failed run is recorded, not replaced
        record.update({"status": "failed", "error": f"{type(error).__name__}: {error}"[:2000]})
    if source_hashes() != stamp["sources_sha256"]:
        raise RuntimeError("the sources are not the stamped ones: run stopped, nothing recorded")
    if not mesh_only:
        record_path.write_text(json.dumps(record, indent=1) + "\n")
    return record


def line(record: dict) -> str:
    keys = ("name", "status", "nodes", "elements", "min_element_quality_sicn", "elements_below_quality",
            "mass_kg", "volume_drawn_mm3", "volume_flat_mesh_mm3", "volume_mesh_mm3", "mesh_s", "error")
    out = {key: record[key] for key in keys if key in record}
    if "solve" in record:
        out["solve_s"] = record["solve"]["wall_s"]
    if "cases" in record:
        out["travel_per_unit_load"] = {name: case["compliance"] for name, case in record["cases"].items()}
        out["balance"] = max(max(case["equilibrium"]["relative_force"], case["equilibrium"]["relative_moment"])
                             for case in record["cases"].values())
    return json.dumps(out)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("work", type=Path)
    parser.add_argument("--only", nargs="+", default=[])
    parser.add_argument("--mesh-only", action="store_true")
    parser.add_argument("--trial", help="general size : bend size of one run outside the plan")
    parser.add_argument("--trial-variant", default="G_round30_r4p5")
    args = parser.parse_args()
    plan = json.loads((HERE / "plan.json").read_text())
    sources = source_hashes()
    if {name: sources[name] for name in REUSED} != plan["reused_sources_sha256"]:
        raise SystemExit("the sources of the study of 30 December are not the ones the plan names")
    stamp = {"sources_sha256": sources, "plan_sha256": sha256(HERE / "plan.json"),
             "solver": f"CalculiX {ccx_version()}", "mesher": f"Gmsh {gmsh.__version__}"}
    jobs = []
    if args.trial:
        size, bend_size = (float(v) for v in args.trial.split(":"))
        if {"size_mm": size, "bend_size_mm": bend_size} in plan["mesh"]["levels"].values():
            raise SystemExit("a trial must not use the sizes of a level of the plan")
        v = plan["variants"][args.trial_variant]
        jobs.append({"name": f"trial__{args.trial_variant}__{size:g}_{bend_size:g}", "variant": args.trial_variant,
                     "level": "trial", "pad_blend": v["pad_blend"], "inside_radius": v["inside_radius"],
                     "size": size, "bend_size": bend_size, "trial": True})
    else:
        for level, sizes in plan["mesh"]["levels"].items():         # the plan lists the coarse level first
            for variant, v in plan["variants"].items():
                jobs.append({"name": f"{variant}__{level}", "variant": variant, "level": level,
                             "pad_blend": v["pad_blend"], "inside_radius": v["inside_radius"],
                             "size": sizes["size_mm"], "bend_size": sizes["bend_size_mm"]})
        extra = plan["mesh"]["extra_level"]                         # one variant once more, finer in the bends, last
        v = plan["variants"][extra["variant"]]
        jobs.append({"name": f"{extra['variant']}__{extra['name']}", "variant": extra["variant"], "level": extra["name"],
                     "pad_blend": v["pad_blend"], "inside_radius": v["inside_radius"], "size": extra["size_mm"],
                     "bend_size": extra["bend_size_mm"], "memory_kb": extra["solver_memory_kb"]})
        unknown = set(args.only) - {job["name"] for job in jobs}
        if unknown:
            raise SystemExit(f"not a run of the plan: {sorted(unknown)}")
        if args.only:
            jobs = [job for job in jobs if job["name"] in args.only]
    records = []
    for job in jobs:
        job["work"] = str(args.work / job["name"])
        job["fingerprint"] = fingerprint(job, stamp)
        record = one(job, stamp, args.mesh_only)
        records.append(record)
        print(line(record), flush=True)
    if not args.mesh_only and not args.trial and not args.only:
        (args.work / "runs.json").write_text(json.dumps({"stamp": stamp, "runs": records}, indent=1) + "\n")
    failed = [record["name"] for record in records if record.get("status") not in ("ok", "meshed")]
    if failed:
        raise SystemExit(f"failed: {failed}")


if __name__ == "__main__":
    main()
