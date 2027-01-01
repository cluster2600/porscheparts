#!/usr/bin/env python3
"""Steel concept of the 993 Turbo engine carrier: height of the pad, and how the bolted joint is idealised.

Runs the frozen plan next to this file on the solid model of the bend-radius study of 31 December 2026
(bend_model.py, used as it is). A candidate is a sheet thickness with a pad height. Each candidate is
meshed once per level and solved three times on that mesh, with the bracket holding more or less of the
web: the walls of the bolt holes, the web under the washers, or the web under the whole bracket face. One
run at a time. It keeps what a later reading needs: the deck, the result file of the solver, the positions
of the nodes before the bar is bent and a record. It reads the travel of the bracket and the balance of
forces only. No stress is read here.

    pad_model.py WORK                          every run of plan.json, the coarse level first
    pad_model.py WORK --only NAME [NAME ...]   named runs, as VARIANT__JOINT__LEVEL
    pad_model.py WORK --mesh-only              build and mesh, solve nothing
    pad_model.py WORK --trial 6:2              the three runs of one candidate outside the plan (general size : bend size)
    pad_model.py WORK --strip                  the bent strip of the plan against its exact solution

Concept study only. Sheet thickness, pad height, edge depth and inside radius are choices of this concept,
not readings of the original part, and none of the three joints is the real joint. No fit, strength,
fatigue or manufacturing claim follows from a run.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

import gmsh
import numpy as np

HERE = Path(__file__).resolve().parent
BEND = HERE.parent / "steel-concept-bend-radius-20261231"
BASE = HERE.parent / "steel-concept-20261230"
sys.path.insert(0, str(BEND))
from bend_model import bodies_for, build, line  # noqa: E402    (it puts the study of 30 December on the path)
from carrier_model import UNIT_STEPS, bolt_centres, parameters, supports_for  # noqa: E402
from shellfe import STEEL, RigidBody, ccx_version, equilibrium, read_dat, ref_results, run_ccx, sha256  # noqa: E402
from solid_check import volume, write_solid_deck  # noqa: E402

REUSED = {"bend_model.py": BEND, "strip_check.py": BEND, "shellfe.py": BASE, "carrier_model.py": BASE,
          "solid_check.py": BASE}
JOB_SETTINGS = ("name", "variant", "joint", "level", "pad_blend", "t", "edge_depth", "inside_radius", "pad_height",
                "size", "bend_size", "memory_kb")
JOINTS = ("hole", "washer", "face")     # each holds the nodes of the one before it, and more
ON_THE_WALL = 0.02                      # mm: a node this close to the wall of a bolt hole counts as on it


def source_hashes() -> dict:
    return {"pad_model.py": sha256(HERE / "pad_model.py"),
            **{name: sha256(folder / name) for name, folder in REUSED.items()}}


def fingerprint(job: dict, stamp: dict) -> str:
    """SHA-256 of the source hashes, the plan, the tool versions and the settings of one run."""
    payload = {"stamp": stamp, "job": {key: job.get(key) for key in JOB_SETTINGS}}
    return hashlib.sha256(json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def bend_size(t: float, through: int) -> float:
    """Size in the bends: the sheet thickness over a whole number of elements, to a thousandth of a millimetre."""
    return round(t / through, 3)


def from_a_bolt(p: dict, flat: np.ndarray) -> np.ndarray:
    """Distance in plan of every node from the nearest bolt centre, before the bar is bent."""
    return np.min([np.hypot(flat[:, 0] - cx, flat[:, 1] - cy) for cx, cy in bolt_centres(p)], axis=0)


def from_the_bolt_field(p: dict, flat: np.ndarray) -> np.ndarray:
    """Distance in plan of every node from the quadrilateral through the four bolt centres; zero inside it."""
    upper_left, upper_right, lower_left, lower_right = bolt_centres(p)
    ring = np.array([upper_left, upper_right, lower_right, lower_left])         # clockwise, seen from the front
    points = flat[:, :2]
    inside = np.ones(len(points), dtype=bool)
    away = np.full(len(points), np.inf)
    for a, b in zip(ring, np.roll(ring, -1, axis=0)):
        side, rel = b - a, points - a
        inside &= side[0] * rel[:, 1] - side[1] * rel[:, 0] <= 0.0
        along = np.clip(rel @ side / (side @ side), 0.0, 1.0)
        away = np.minimum(away, np.hypot(rel[:, 0] - along * side[0], rel[:, 1] - along * side[1]))
    return np.where(inside, 0.0, away)


def held(p: dict, flat: np.ndarray, joint: str) -> np.ndarray:
    """The nodes the bracket holds rigid under one idealisation of the bolted joint, as a mask over the nodes."""
    in_web = np.abs(flat[:, 2]) <= p["t"] / 2 + 1e-6
    if joint == "hole":
        return in_web & (from_a_bolt(p, flat) <= p["bolt_hole"] / 2 + ON_THE_WALL)
    if joint == "washer":
        return in_web & (from_a_bolt(p, flat) <= p["washer"] / 2 + 1e-9)
    if joint == "face":
        return in_web & (from_the_bolt_field(p, flat) <= p["washer"] / 2 + 1e-9)
    raise ValueError(f"not a joint of this study: {joint}")


def bodies(p: dict, flat: np.ndarray, joint: str) -> list[RigidBody]:
    """Bracket and mounts: the mounts and the reference point of the bracket as in the earlier studies."""
    earlier = bodies_for(p, flat)
    ids = np.arange(1, len(flat) + 1)
    nodes = ids[held(p, flat, joint)]
    if joint == "washer" and not np.array_equal(nodes, earlier[0].nodes):
        raise ValueError("the washer joint does not hold the nodes the earlier studies held")
    if len(nodes) < 3:
        raise ValueError(f"the {joint} joint holds {len(nodes)} nodes")
    return [RigidBody("bracket", nodes, earlier[0].ref_xyz)] + earlier[1:]


def planned_jobs(plan: dict) -> list[dict]:
    """The runs plan.json asks for, in its order: the coarse level first, candidate by candidate, joint by joint."""
    if tuple(plan["joints"]) != JOINTS:
        raise SystemExit("the joints of the plan are not the ones this script knows, in its order")
    jobs = []
    for level, mesh in plan["mesh"]["levels"].items():
        for variant, v in plan["variants"].items():
            for joint in JOINTS:
                job = {"name": f"{variant}__{joint}__{level}", "variant": variant, "joint": joint, "level": level,
                       "pad_blend": v["pad_blend"], "t": v["t"], "edge_depth": v["edge_depth"],
                       "inside_radius": v["inside_radius"], "pad_height": v["pad_height"], "size": mesh["size_mm"],
                       "bend_size": bend_size(v["t"], mesh["elements_through_the_sheet_in_a_bend"])}
                if mesh.get("solver_memory_kb"):
                    job["memory_kb"] = mesh["solver_memory_kb"]
                jobs.append(job)
    return jobs


def mesh_of(job: dict, cache: dict) -> tuple[dict, dict]:
    """Parameters and mesh of a candidate at one pair of sizes: built once, used by its three runs."""
    key = (job["variant"], job["pad_blend"], job["t"], job["edge_depth"], job["inside_radius"], job["pad_height"],
           job["size"], job["bend_size"])
    if key not in cache:
        cache.clear()                                   # one mesh in memory at a time
        p = parameters(pad_blend=job["pad_blend"], t=job["t"], flange=job["edge_depth"], pad_height=job["pad_height"])
        cache[key] = (p, build(p, job["inside_radius"], job["size"], job["bend_size"]))
    return cache[key]


def one(job: dict, stamp: dict, mesh_only: bool, cache: dict) -> dict:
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
        p, mesh = mesh_of(job, cache)
        flat, xyz, tets = mesh["flat"], mesh["xyz"], mesh["tets"]
        mesh_volume = volume(xyz, tets)         # after the bar is bent: bending it stretches the arms a little
        record.update({"sheet": {"t_mm": p["t"], "edge_depth_mm": p["flange"], "pad_blend_mm": p["pad_blend"],
                                 "inside_radius_mm": job["inside_radius"], "pad_height_mm": p["pad_height"]},
                       "nodes": int(len(xyz)), "elements": int(len(tets)), "volume_mesh_mm3": mesh_volume,
                       "volume_flat_mesh_mm3": volume(flat, tets),
                       "mass_kg": mesh_volume * STEEL["rho_t_mm3"] * 1000.0, **mesh["info"]})
        record["held_nodes"] = {joint: int(held(p, flat, joint).sum()) for joint in JOINTS}
        if mesh_only:
            record["status"] = "meshed"
            return record
        rigid = bodies(p, flat, job["joint"])
        boundary, _ = supports_for("roller")
        record_path.unlink(missing_ok=True)             # an earlier record does not outlive the files it describes
        deck = work / "solid.inp"
        write_solid_deck(deck, xyz, tets, rigid, UNIT_STEPS, boundary, STEEL)
        np.save(work / "flat.npy", flat)
        cap = {"memory_kb": int(job["memory_kb"])} if job.get("memory_kb") else {}
        record["solve"] = run_ccx(deck, timeout_s=6 * 3600, **cap)
        results = ref_results(read_dat(deck.with_suffix(".dat")), rigid, len(UNIT_STEPS))
        record["rigid_nodes"] = {body.name: int(len(body.nodes)) for body in rigid}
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
                "equilibrium": equilibrium(step, res, rigid, rigid[0].ref_xyz)}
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


def strips(plan: dict, work: Path, stamp: dict) -> dict:
    """The bent strip of the bend-radius study at every thickness, inside radius and bend size of the plan."""
    from strip_check import one as strip              # reads stresses of the strip only, never of the carrier

    seen, rows = set(), []
    for v in plan["variants"].values():
        for level, mesh in plan["mesh"]["levels"].items():
            key = (v["t"], v["inside_radius"], bend_size(v["t"], mesh["elements_through_the_sheet_in_a_bend"]))
            if key in seen:
                continue
            seen.add(key)
            row = strip(work / f"t{key[0]:g}", *key)
            row.update({"t_mm": key[0], "level": level})
            rows.append(row)
            print(json.dumps({k: row[k] for k in ("t_mm", "inside_radius_mm", "bend_size_mm", "level", "nodes")}
                             | {"inside_mean": row["inside"]["whole_width"]["mean"]}), flush=True)
    limit = plan["criteria"]["bent_strip"]["mean_inside_stress_within"]
    fine = [row for row in rows if row["level"] == plan["criteria"]["bent_strip"]["at_level"]]
    return {"stamp": stamp, "limit": limit, "rows": rows,
            "met": {f"t{row['t_mm']:g}": abs(row["inside"]["whole_width"]["mean"] - 1.0) <= limit for row in fine}}


def shown(record: dict) -> str:
    """One line per run: what bend_model.py prints, with the joint and the nodes each joint would hold."""
    out = json.loads(line(record))
    out = {"name": out.pop("name"), "joint": record.get("joint"), **out}
    if "held_nodes" in record:
        out["held_nodes"] = record["held_nodes"]
    return json.dumps(out)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("work", type=Path)
    parser.add_argument("--only", nargs="+", default=[])
    parser.add_argument("--mesh-only", action="store_true")
    parser.add_argument("--strip", action="store_true")
    parser.add_argument("--trial", help="general size : bend size of the three runs of one candidate outside the plan")
    parser.add_argument("--trial-variant")
    args = parser.parse_args()
    plan = json.loads((HERE / "plan.json").read_text())
    sources = source_hashes()
    if {name: sources[name] for name in REUSED} != plan["reused_sources_sha256"]:
        raise SystemExit("the reused sources are not the ones the plan names")
    stamp = {"sources_sha256": sources, "plan_sha256": sha256(HERE / "plan.json"),
             "solver": f"CalculiX {ccx_version()}", "mesher": f"Gmsh {gmsh.__version__}"}
    if args.strip:
        args.work.mkdir(parents=True, exist_ok=True)
        result = strips(plan, args.work, stamp)
        (args.work / "strip-check.json").write_text(json.dumps(result, indent=1) + "\n")
        print(json.dumps(result["met"]))
        return
    jobs = planned_jobs(plan)
    if args.trial:
        size, in_bend = (float(v) for v in args.trial.split(":"))
        variant = args.trial_variant or next(iter(plan["variants"]))
        v = plan["variants"][variant]
        if any(job["variant"] == variant and (job["size"], job["bend_size"]) == (size, in_bend) for job in jobs):
            raise SystemExit("a trial must not use the sizes of a level of the plan")
        jobs = [{"name": f"trial__{variant}__{joint}__{size:g}_{in_bend:g}", "variant": variant, "joint": joint,
                 "level": "trial", "pad_blend": v["pad_blend"], "t": v["t"], "edge_depth": v["edge_depth"],
                 "inside_radius": v["inside_radius"], "pad_height": v["pad_height"], "size": size, "bend_size": in_bend,
                 "trial": True} for joint in JOINTS]
    else:
        unknown = set(args.only) - {job["name"] for job in jobs}
        if unknown:
            raise SystemExit(f"not a run of the plan: {sorted(unknown)}")
        if args.only:
            jobs = [job for job in jobs if job["name"] in args.only]
    if args.mesh_only:                                  # one mesh per candidate and level: shown once
        first = {}
        for job in jobs:
            first.setdefault((job["variant"], job["level"]), job)
        jobs = list(first.values())
    records, cache = [], {}
    for job in jobs:
        job["work"] = str(args.work / job["name"])
        job["fingerprint"] = fingerprint(job, stamp)
        record = one(job, stamp, args.mesh_only, cache)
        records.append(record)
        print(shown(record), flush=True)
    if not args.mesh_only and not args.trial and not args.only:
        (args.work / "runs.json").write_text(json.dumps({"stamp": stamp, "runs": records}, indent=1) + "\n")
    failed = [record["name"] for record in records if record.get("status") not in ("ok", "meshed")]
    if failed:
        raise SystemExit(f"failed: {failed}")


if __name__ == "__main__":
    main()
