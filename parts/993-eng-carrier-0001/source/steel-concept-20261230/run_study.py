#!/usr/bin/env python3
"""Runs the frozen plan of the steel concept study and collects the receipts.

Solver output stays in the private work directory. Only numbers, settings and hashes are collected.
"""
from __future__ import annotations

import argparse
import json
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import gmsh

from carrier_model import parameters, run
from shellfe import ccx_version, sha256

HERE = Path(__file__).resolve().parent


def one(job: dict) -> dict:
    work = Path(job["work"])
    done = work / "report.json"
    if done.exists():
        return json.loads(done.read_text())
    p = parameters(**job["changes"])
    start = time.time()
    try:
        result = run(p, job["size"], job["support"], work, tuple(job["stiffness"]) if job.get("stiffness") else None,
                     keep_fields=job.get("keep_fields", False))
        out = {"job": job["name"], "status": "ok", "parameters": p, "run": result}
    except Exception as error:      # a failed run is a result: keep it
        out = {"job": job["name"], "status": "failed", "error": repr(error)[:400], "parameters": p}
    out["seconds"] = round(time.time() - start, 1)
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
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plan", type=Path, required=True)
    parser.add_argument("--work", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    plan = json.loads(args.plan.read_text())
    jobs = jobs_from(plan, args.work)
    for job in jobs:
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
    report = {"schema": "993-eng-carrier-steel-concept-results/1", "plan_sha256": sha256(args.plan),
              "solver": f"CalculiX {ccx_version()}", "mesher": f"Gmsh {gmsh.__version__}",
              "sources_sha256": {name: sha256(HERE / name) for name in ("shellfe.py", "carrier_model.py", "run_study.py")},
              "runs": results}
    args.output.write_text(json.dumps(report, indent=1) + "\n")
    print("runs", len(results), "failed", sum(r["status"] != "ok" for r in results))


if __name__ == "__main__":
    main()
