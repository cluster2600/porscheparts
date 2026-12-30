#!/usr/bin/env python3
"""Runs the frozen plan of the steel concept study and collects the receipts.

Solver output stays in the private work directory. Only numbers, settings and hashes are collected.

Every record carries a fingerprint of what it depends on: the model sources, the solver and
mesher versions and the settings of its run. A record found in the work directory is used again
only if that fingerprint matches and the run succeeded. Anything else is run again from an
empty folder.

The sources are hashed before and after the model is loaded and again around every run, in the
process that runs it. A run is recorded only if the sources on disk were the stamped ones each time.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
SOURCES = ("shellfe.py", "carrier_model.py", "run_study.py")
JOB_SETTINGS = ("name", "changes", "size", "support", "stiffness", "keep_fields")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def fingerprint(job: dict, stamp: dict) -> str:
    """SHA-256 of the source hashes, the tool versions and the settings of one run."""
    payload = {"stamp": stamp, "job": {key: job.get(key) for key in JOB_SETTINGS}}
    return hashlib.sha256(json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def source_hashes() -> dict:
    return {name: sha256(HERE / name) for name in SOURCES}


def stamped(expected: dict) -> None:
    """Stop if the sources on disk are no longer the ones the fingerprints vouch for."""
    if source_hashes() != expected:
        raise RuntimeError("the sources are not the stamped ones: run stopped, nothing recorded")


def one(job: dict) -> dict:
    work = Path(job["work"])
    done = work / "report.json"
    if done.exists():
        try:
            earlier = json.loads(done.read_text())
        except ValueError:
            earlier = {}
        if earlier.get("fingerprint") == job["fingerprint"] and earlier.get("status") == "ok":
            return earlier
    stamped(job["sources_sha256"])
    from carrier_model import parameters, run      # numpy and Gmsh are needed only to run

    stamped(job["sources_sha256"])                  # whatever this process loaded, it loaded the stamped bytes
    work.mkdir(parents=True, exist_ok=True)
    for stale in work.iterdir():
        if stale.is_file():
            stale.unlink()
    p = parameters(**job["changes"])
    start = time.time()
    try:
        result = run(p, job["size"], job["support"], work, tuple(job["stiffness"]) if job.get("stiffness") else None,
                     keep_fields=job.get("keep_fields", False))
        out = {"job": job["name"], "status": "ok", "parameters": p, "run": result}
    except Exception as error:      # a failed run is a result: keep it
        out = {"job": job["name"], "status": "failed", "error": repr(error)[:400], "parameters": p}
    out["seconds"] = round(time.time() - start, 1)
    out["fingerprint"] = job["fingerprint"]
    stamped(job["sources_sha256"])
    done.write_text(json.dumps(out, indent=1) + "\n")
    return out


def jobs_from(plan: dict, work: Path) -> list[dict]:
    jobs = []
    finest = min(plan["sizes_mm"])
    for name, changes in plan["variants"].items():
        for size in plan["sizes_mm"]:
            jobs.append({"name": f"{name}/h{size:g}/roller", "changes": changes, "size": size, "support": "roller",
                         "keep_fields": size == finest})
    size = plan["support_and_range_size_mm"]
    for name in plan["support_and_range_variants"]:
        changes = plan["variants"][name]
        jobs.append({"name": f"{name}/h{size:g}/pinned", "changes": changes, "size": size, "support": "pinned"})
        for k in plan["mount_stiffness_N_per_mm"]:
            jobs.append({"name": f"{name}/h{size:g}/springs{k:g}", "changes": changes, "size": size,
                         "support": "springs", "stiffness": [k, k, k]})
        for key, values in plan["interface_cover"].items():
            for value in values:
                jobs.append({"name": f"{name}/h{size:g}/cover/{key}={value:g}", "changes": dict(changes, **{key: value}),
                             "size": size, "support": "roller"})
        for key, values in plan["idealisation_checks"].items():
            for value in values:
                jobs.append({"name": f"{name}/h{size:g}/ideal/{key}={value:g}", "changes": dict(changes, **{key: value}),
                             "size": size, "support": "roller"})
    for job in jobs:
        job["work"] = str(work / job["name"].replace("=", "_"))
    return jobs


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--plan", type=Path, required=True)
    parser.add_argument("--work", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--workers", type=int, default=2, help="runs at once on the coarser meshes; the finest run alone")
    args = parser.parse_args()
    plan = json.loads(args.plan.read_text())
    sources = source_hashes()
    import gmsh

    import carrier_model  # noqa: F401  loaded here, between two hashes, so that every later run uses these bytes
    from shellfe import ccx_version

    stamped(sources)
    stamp = {"sources_sha256": sources, "solver": f"CalculiX {ccx_version()}", "mesher": f"Gmsh {gmsh.__version__}"}
    jobs = jobs_from(plan, args.work)
    for job in jobs:
        job["fingerprint"] = fingerprint(job, stamp)
        job["sources_sha256"] = sources
        Path(job["work"]).mkdir(parents=True, exist_ok=True)
    finest = min(plan["sizes_mm"])
    light = [j for j in jobs if j["size"] > finest]
    heavy = [j for j in jobs if j["size"] <= finest]
    results = []
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        for out in pool.map(one, light):
            results.append(out)
            print(time.strftime("%H:%M:%S"), out["job"], out["status"], out.get("seconds"), flush=True)
    for job in heavy:                      # one at a time: the fine meshes need the memory
        out = one(job)
        results.append(out)
        print(time.strftime("%H:%M:%S"), out["job"], out["status"], out.get("seconds"), flush=True)
    if source_hashes() != sources:
        raise SystemExit("the sources changed while the study ran: nothing collected")
    report = {"schema": "993-eng-carrier-steel-concept-results/2", "plan_sha256": sha256(args.plan), **stamp,
              "runs": results}
    args.output.write_text(json.dumps(report, indent=1) + "\n")
    print("runs", len(results), "failed", sum(r["status"] != "ok" for r in results))


if __name__ == "__main__":
    main()
