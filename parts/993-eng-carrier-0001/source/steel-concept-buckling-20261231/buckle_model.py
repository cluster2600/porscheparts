#!/usr/bin/env python3
"""Steel concept of the 993 Turbo engine carrier: linear buckling of the folded sheet (shell model).

Runs the frozen plan next to this file with the shell model of the study of 30 December 2026 (shellfe.py
and carrier_model.py, used as they are), one run at a time. A run is one *BUCKLE step of CalculiX under
one load: a unit load in one sense, or a load case of loads-v2.json at one load level with one
combination of signs. It reads the buckling factors and where the first mode is largest. No stress is
read in this study.

    buckle_model.py WORK                            every run of plan.json, the coarse level first
    buckle_model.py WORK --only PREFIX [PREFIX ...] the runs whose name starts with one of these
    buckle_model.py WORK --plate                    the flat plate of the plan against its closed form
    buckle_model.py WORK --trial 8                  the unit loads of one candidate at a size outside the plan

Concept study only. A buckling factor of the ideal elastic model is not a collapse load: yielding,
imperfections, joints and contact are not in it. No fit, strength, fatigue or manufacturing claim
follows from a run.
"""
from __future__ import annotations

import argparse
import hashlib
import itertools
import json
import math
import re
import sys
from pathlib import Path

import gmsh
import numpy as np

HERE = Path(__file__).resolve().parent
BASE = HERE.parent / "steel-concept-20261230"
sys.path.insert(0, str(BASE))
from carrier_model import UNIT_STEPS, bodies_for, build_mesh, edge_y, parameters, supports_for, unbow  # noqa: E402
from shellfe import STEEL, ShellMesh, ccx_version, read_frd, run_ccx, sha256, write_deck  # noqa: E402

REUSED = ("shellfe.py", "carrier_model.py")
LOADS = BASE / "loads-v2.json"
UNIT = {step.name: step.cloads[0][1:] for step in UNIT_STEPS}          # name -> ("ref" | "rot", dof, value)
COMPONENT = {"FY": "FY_N", "FZ": "FZ_N", "FX": "FX_N", "MZ": "MZ_Nmm"}
BOUNDS = ("nominal", "max")
JOB_SETTINGS = ("name", "variant", "level", "pad_blend", "t", "edge_depth", "size", "load", "modes", "accuracy")
FACTOR = re.compile(r"^\s+(\d+)\s+([-+]?\d\.\d+E[-+]\d+)\s*$")
KEPT = (".inp", ".dat", ".log")


def source_hashes() -> dict:
    return {"buckle_model.py": sha256(HERE / "buckle_model.py"), **{name: sha256(BASE / name) for name in REUSED}}


def fingerprint(job: dict, stamp: dict) -> str:
    """SHA-256 of the source hashes, the plan, the load cases, the tool versions and the settings of one run."""
    payload = {"stamp": stamp, "job": {key: job.get(key) for key in JOB_SETTINGS}}
    return hashlib.sha256(json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def planned_loads(cases: list) -> list[dict]:
    """Every load of a candidate: the unit loads in both senses, then the load cases with more than one component."""
    loads = []
    for name, (kind, dof, value) in UNIT.items():
        for sense in (1, -1):
            loads.append({"label": f"{name}{'+' if sense > 0 else '-'}", "kind": "unit", "unit": name, "sense": sense,
                          "cloads": [[kind, dof, sense * value]]})
    for case in cases:
        flips = [c for c in UNIT if c in case.get("run_both_signs_of", [])]
        for bound in BOUNDS:
            parts = {c: case[COMPONENT[c]][bound] for c in UNIT if case.get(COMPONENT[c], {}).get(bound)}
            if len(parts) < 2:
                continue                                # one component: follows from the unit load, read later
            for signs in itertools.product((1, -1), repeat=len(flips)):
                sign = dict(zip(flips, signs))
                tail = "".join(f"{c}{'+' if s > 0 else '-'}" for c, s in sign.items()) or "as_given"
                loads.append({"label": f"{case['name']}__{bound}__{tail}", "kind": "case", "case": case["name"],
                              "bound": bound, "signs": sign,
                              "cloads": [[UNIT[c][0], UNIT[c][1], value * sign.get(c, 1)] for c, value in parts.items()]})
    return loads


def planned_jobs(plan: dict, cases: list) -> list[dict]:
    jobs = []
    for level, mesh in plan["mesh"]["levels"].items():                  # the plan lists the coarse level first
        for variant, v in plan["variants"].items():
            for load in planned_loads(cases):
                jobs.append({"name": f"{variant}__{level}__{load['label']}", "variant": variant, "level": level,
                             "pad_blend": v["pad_blend"], "t": v["t"], "edge_depth": v["edge_depth"],
                             "size": mesh["size_mm"], "load": load, "modes": plan["solver"]["modes"],
                             "accuracy": plan["solver"]["accuracy"]})
    return jobs


def factors(dat: Path) -> list[float]:
    out, on = [], False
    for raw in dat.read_text().splitlines():
        if "B U C K L I N G" in raw:
            on = True
            continue
        match = FACTOR.match(raw) if on else None
        if match:
            out.append(float(match.group(2)))
    return out


def buckle_step(cloads: list, modes: int, accuracy: float) -> str:
    lines = ["*STEP", "*BUCKLE", f"{modes}, {accuracy:g}", "*CLOAD"]
    lines += [f"{node}, {dof}, {value:.9g}" for node, dof, value in cloads]
    return "\n".join(lines + ["*NODE FILE, OUTPUT=3D", "U", "*END STEP"]) + "\n"


def tidy(run_dir: Path) -> None:
    for path in run_dir.iterdir():
        if path.suffix not in KEPT and path.name != "record.json":
            path.unlink()


class Model:
    """Mesh, bodies and the deck without its step, for one candidate at one size; built once, used by its runs."""

    def __init__(self, job: dict):
        self.p = parameters(pad_blend=job["pad_blend"], t=job["t"], flange=job["edge_depth"])
        self.mesh = build_mesh(self.p, job["size"])
        self.thickness = {"web": self.p["t"], "flange": self.p["t"], "back": self.p["back_t"]}
        self.bodies = bodies_for(self.mesh, self.p)
        self.boundary, _ = supports_for("roller")
        self.base = None

    def deck(self, path: Path, job: dict) -> None:
        if self.base is None:
            write_deck(path, self.mesh, self.thickness, self.bodies, [], boundary=self.boundary)
            self.base = path.read_text()
        bracket = self.bodies[0]
        node = {"ref": bracket.ref_node, "rot": bracket.rot_node}
        cloads = [(node[kind], dof, value) for kind, dof, value in job["load"]["cloads"]]
        path.write_text(self.base + buckle_step(cloads, job["modes"], job["accuracy"]))

    def where(self, frd: dict) -> dict:
        """Where the first mode is largest, by the position before the bar is bent."""
        disp = frd["steps"][1]["DISP"]                 # the first block is the state before buckling, then the modes
        size = np.linalg.norm(disp, axis=1)
        i = int(np.nanargmax(size))
        x, y, z = (float(v) for v in unbow(frd["xyz"], self.p)[i])
        middle = 0.5 * (float(edge_y(x, self.p, 1)) + float(edge_y(x, self.p, -1)))
        part = "web" if z >= -self.p["t"] else "upper edge" if y > middle else "lower edge"
        return {"part": part, "at_flat_mm": [round(x, 1), round(y, 1), round(z, 1)],
                "direction": [round(float(v), 2) for v in disp[i] / size[i]], "blocks_in_result_file": len(frd["steps"])}


def one(job: dict, stamp: dict, models: dict) -> dict:
    work = Path(job["work"])
    work.mkdir(parents=True, exist_ok=True)
    record_path = work / "record.json"
    if record_path.exists():
        try:
            earlier = json.loads(record_path.read_text())
        except ValueError:
            earlier = {}
        if earlier.get("fingerprint") == job["fingerprint"] and earlier.get("status") == "ok":
            return earlier
    record = {key: job.get(key) for key in JOB_SETTINGS}
    record.update({"fingerprint": job["fingerprint"], "stamp": stamp, "trial": bool(job.get("trial"))})
    try:
        key = (job["variant"], job["size"])
        if key not in models:
            models.clear()                              # one model in memory at a time
            models[key] = Model(job)
        model = models[key]
        deck = work / "buckle.inp"
        model.deck(deck, job)
        record.update({"nodes": model.mesh.n_nodes, "elements": model.mesh.n_elements,
                       "min_element_quality_sicn": model.mesh.min_quality,
                       "rigid_nodes": {body.name: int(len(body.nodes)) for body in model.bodies}})
        record["solve"] = run_ccx(deck, timeout_s=2 * 3600)
        record["factors"] = factors(deck.with_suffix(".dat"))
        if len(record["factors"]) != job["modes"]:
            raise ValueError(f"{len(record['factors'])} buckling factors in the output, {job['modes']} asked for")
        record["first_mode"] = model.where(read_frd(deck.with_suffix(".frd")))
        record["kept"] = {"deck_sha256": sha256(deck), "factors_file": "buckle.dat",
                          "factors_file_sha256": sha256(deck.with_suffix(".dat"))}
        record["status"] = "ok"
    except Exception as error:                                   # a failed run is recorded, not replaced
        record.update({"status": "failed", "error": f"{type(error).__name__}: {error}"[:2000]})
    tidy(work)
    if source_hashes() != stamp["sources_sha256"]:
        raise RuntimeError("the sources are not the stamped ones: run stopped, nothing recorded")
    record_path.write_text(json.dumps(record, indent=1) + "\n")
    return record


def line(record: dict) -> str:
    out = {key: record[key] for key in ("name", "status", "nodes", "factors", "error") if key in record}
    if "first_mode" in record:
        out["first_mode"] = [record["first_mode"]["part"], record["first_mode"]["at_flat_mm"]]
    if "solve" in record:
        out["solve_s"] = record["solve"]["wall_s"]
    return json.dumps(out)


def plate(work: Path, t: float, size: float, plan: dict) -> dict:
    """A square plate, simply supported on its four edges, pressed evenly on two opposite edges."""
    b = plan["flat_plate"]["width_over_thickness"] * t
    gmsh.initialize()
    try:
        gmsh.option.setNumber("General.Terminal", 0)
        gmsh.model.occ.addRectangle(0, 0, 0, b, b)
        gmsh.model.occ.synchronize()
        gmsh.option.setNumber("Mesh.MeshSizeMax", size)             # the settings of the carrier's shell mesh
        gmsh.option.setNumber("Mesh.MeshSizeMin", min(size, 1.0))
        gmsh.option.setNumber("Mesh.MeshSizeFromCurvature", 16)
        gmsh.option.setNumber("Mesh.ElementOrder", 2)
        gmsh.option.setNumber("Mesh.Algorithm", 6)
        gmsh.model.mesh.generate(2)
        tags, coords, _ = gmsh.model.mesh.getNodes()
        _, _, nodes = gmsh.model.mesh.getElements(2)
    finally:
        gmsh.finalize()
    order = {int(tag): i + 1 for i, tag in enumerate(tags)}
    xyz = np.array(coords).reshape(-1, 3)
    tris = np.array([order[int(n)] for n in nodes[0]]).reshape(-1, 6)
    run_dir = work / f"plate_t{t:g}_s{size:g}"
    run_dir.mkdir(parents=True, exist_ok=True)
    deck = run_dir / "plate.inp"
    write_deck(deck, ShellMesh(xyz=xyz, groups={"web": tris}, flat=xyz), {"web": t}, [], [], material=STEEL)
    x, y, tol = xyz[:, 0], xyz[:, 1], 1e-6
    rim = np.flatnonzero((x < tol) | (x > b - tol) | (y < tol) | (y > b - tol)) + 1
    held_x = np.flatnonzero(x < tol) + 1
    held_y = int(np.argmin(np.hypot(x, y - b / 2))) + 1
    load: dict[int, float] = {}                         # 1 N/mm on the edge x = b, as the nodal loads of its edges
    for row in tris:
        for a, c, m in ((0, 1, 3), (1, 2, 4), (2, 0, 5)):
            na, nc, nm = int(row[a]), int(row[c]), int(row[m])
            if x[na - 1] > b - tol and x[nc - 1] > b - tol:
                length = abs(y[na - 1] - y[nc - 1])
                for node, share in ((na, 1 / 6), (nc, 1 / 6), (nm, 2 / 3)):
                    load[node] = load.get(node, 0.0) - share * length
    lines = [text for text in deck.read_text().splitlines() if text.strip() and not text.startswith("*NSET, NSET=NREFS")]
    lines += ["*BOUNDARY"] + [f"{n}, 3, 3, 0." for n in rim] + [f"{n}, 1, 1, 0." for n in held_x] + [f"{held_y}, 2, 2, 0."]
    deck.write_text("\n".join(lines) + "\n"
                    + buckle_step([(n, 1, v) for n, v in sorted(load.items())], plan["solver"]["modes"],
                                  plan["solver"]["accuracy"]))
    solve = run_ccx(deck)
    found = factors(deck.with_suffix(".dat"))
    exact = 4 * math.pi ** 2 * STEEL["E_MPa"] * t ** 3 / (12 * (1 - STEEL["nu"] ** 2)) / b ** 2      # N/mm, k = 4
    tidy(run_dir)
    return {"t_mm": t, "width_mm": b, "size_mm": size, "nodes": int(len(xyz)), "elements": int(len(tris)),
            "load_N": -sum(load.values()), "exact_N_per_mm": exact, "factors": found,
            "first_over_exact": found[0] / exact, "solve": solve}


def plates(plan: dict, work: Path, stamp: dict) -> dict:
    rows = []
    for t in sorted({v["t"] for v in plan["variants"].values()}):
        for level, mesh in plan["mesh"]["levels"].items():
            row = plate(work, t, mesh["size_mm"], plan)
            row["level"] = level
            rows.append(row)
            print(json.dumps({k: row[k] for k in ("t_mm", "width_mm", "size_mm", "level", "nodes", "first_over_exact")}),
                  flush=True)
    limit = plan["criteria"]["flat_plate"]["first_factor_within"]
    fine = [row for row in rows if row["level"] == plan["criteria"]["flat_plate"]["at_level"]]
    return {"stamp": stamp, "limit": limit, "rows": rows,
            "met": {f"t{row['t_mm']:g}": abs(row["first_over_exact"] - 1.0) <= limit for row in fine}}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("work", type=Path)
    parser.add_argument("--only", nargs="+", default=[])
    parser.add_argument("--plate", action="store_true")
    parser.add_argument("--trial", type=float, help="mesh size of one candidate's unit loads outside the plan")
    parser.add_argument("--trial-variant")
    args = parser.parse_args()
    plan = json.loads((HERE / "plan.json").read_text())
    sources = source_hashes()
    if {name: sources[name] for name in REUSED} != plan["reused_sources_sha256"]:
        raise SystemExit("the sources of the study of 30 December are not the ones the plan names")
    if sha256(LOADS) != plan["load_cases"]["sha256"]:
        raise SystemExit("loads-v2.json is not the file the plan names")
    stamp = {"sources_sha256": sources, "plan_sha256": sha256(HERE / "plan.json"), "loads_sha256": sha256(LOADS),
             "solver": f"CalculiX {ccx_version()}", "mesher": f"Gmsh {gmsh.__version__}"}
    args.work.mkdir(parents=True, exist_ok=True)
    if args.plate:
        result = plates(plan, args.work, stamp)
        (args.work / "plate-check.json").write_text(json.dumps(result, indent=1) + "\n")
        print(json.dumps(result["met"]))
        return
    cases = json.loads(LOADS.read_text())["cases"]
    jobs = planned_jobs(plan, cases)
    if args.trial:
        if any(mesh["size_mm"] == args.trial for mesh in plan["mesh"]["levels"].values()):
            raise SystemExit("a trial must not use the size of a level of the plan")
        variant = args.trial_variant or next(iter(plan["variants"]))
        level = next(iter(plan["mesh"]["levels"]))
        jobs = [dict(job, name=job["name"].replace(f"__{level}__", f"__trial{args.trial:g}__"), level="trial",
                     size=args.trial, trial=True)
                for job in jobs if job["variant"] == variant and job["level"] == level and job["load"]["kind"] == "unit"]
    elif args.only:
        jobs = [job for job in jobs if any(job["name"].startswith(prefix) for prefix in args.only)]
        if not jobs:
            raise SystemExit("no run of the plan starts with that")
    records, models = [], {}
    for job in jobs:
        job["work"] = str(args.work / f"{job['variant']}__{job['level']}" / job["load"]["label"])
        job["fingerprint"] = fingerprint(job, stamp)
        record = one(job, stamp, models)
        records.append(record)
        print(line(record), flush=True)
    if not args.trial and not args.only:
        (args.work / "runs.json").write_text(json.dumps({"stamp": stamp, "runs": records}, indent=1) + "\n")
    failed = [record["name"] for record in records if record.get("status") != "ok"]
    if failed:
        raise SystemExit(f"failed: {failed}")


if __name__ == "__main__":
    main()
