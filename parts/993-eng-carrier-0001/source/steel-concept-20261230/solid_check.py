#!/usr/bin/env python3
"""Second model of the carrier concept with solid elements: the third independent check of plan.json.

The folded sheet of one open variant is built as a solid of the sheet thickness and meshed with
second-order tetrahedra (CalculiX C3D10). The bracket under the washers, the end strips, the
supports and the four unit loads are those of the shell model. The outline, the bow and the
reading of the results come from carrier_model.py; the elements, the mesh and the deck do not.

Its own plan, solid-check-plan.json, was written before its first run. Concept study only: an
agreement between two models of the same idealisation says nothing about fit, strength,
fatigue life or safety.
"""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import gmsh
import numpy as np

from carrier_model import UNIT_STEPS, bolt_centres, bow, edge_y, parameters, stress_report, supports_for
from shellfe import STEEL, RigidBody, Step, ccx_version, equilibrium, read_dat, read_frd, ref_results, run_ccx, sha256

HERE = Path(__file__).resolve().parent
SOURCES = ("solid_check.py", "carrier_model.py", "shellfe.py")


def offset(chain: list[tuple[float, float]], distance: float) -> list[tuple[float, float]]:
    """A polyline moved sideways by `distance`, mitred at its corners and cut square at its ends."""
    points = [np.array(point, dtype=float) for point in chain]
    normals = []
    for a, b in zip(points[:-1], points[1:]):
        d = (b - a) / np.linalg.norm(b - a)
        normals.append(np.array([-d[1], d[0]]))
    out = []
    for i, point in enumerate(points):
        if i == 0 or i == len(points) - 1:
            n = normals[0] if i == 0 else normals[-1]
            out.append((float(point[0]), float(point[1] + distance / n[1])))     # stays on the end plane x = const
        else:
            a, b = normals[i - 1], normals[i]
            moved = point + distance * (a + b) / (1.0 + float(a @ b))
            out.append((float(moved[0]), float(moved[1])))
    return out


def take_mesh() -> tuple[np.ndarray, np.ndarray, float]:
    """Nodes, ten-node tetrahedra in CalculiX order and the worst element quality of the current Gmsh model."""
    tags, coords, _ = gmsh.model.mesh.getNodes()
    order = {int(tag): i + 1 for i, tag in enumerate(tags)}
    xyz = np.array(coords).reshape(-1, 3)
    types, element_tags, nodes = gmsh.model.mesh.getElements(3)
    rows, all_tags = [], []
    for etype, etags, enodes in zip(types, element_tags, nodes):
        if etype != 11:
            raise ValueError(f"unexpected element type {etype}")
        rows.append(np.array([order[int(n)] for n in enodes]).reshape(-1, 10))
        all_tags.extend(int(tag) for tag in etags)
    tets = np.vstack(rows)
    tets = tets[:, [0, 1, 2, 3, 4, 5, 6, 7, 9, 8]]      # Gmsh numbers the last two mid-edge nodes the other way round
    quality = float(np.min(gmsh.model.mesh.getElementQualities(all_tags, "minSICN")))
    used = np.unique(tets.ravel())
    if len(used) != len(xyz):
        remap = np.zeros(len(xyz) + 1, dtype=int)
        remap[used] = np.arange(1, len(used) + 1)
        xyz, tets = xyz[used - 1], remap[tets]
    return xyz, tets, quality


def mesh_options(size: float) -> None:
    gmsh.option.setNumber("General.Terminal", 0)
    gmsh.option.setNumber("Mesh.MeshSizeMax", size)
    gmsh.option.setNumber("Mesh.MeshSizeMin", min(size, 1.0))
    gmsh.option.setNumber("Mesh.MeshSizeFromCurvature", 16)
    gmsh.option.setNumber("Mesh.ElementOrder", 2)
    gmsh.option.setNumber("Mesh.HighOrderOptimize", 2)


def build_solid(p: dict, size: float) -> tuple[np.ndarray, np.ndarray, np.ndarray, float]:
    """Flat coordinates, bowed coordinates, tetrahedra and worst quality of the folded sheet as a solid."""
    if p["closed_back"] or p["pad_blend"] > 0:
        raise ValueError("the solid model covers the open sections with the cornered outline only")
    gmsh.initialize()
    mesh_options(size)
    occ = gmsh.model.occ
    t, b = p["t"], p["flange"]
    stations = [-p["x_end"], -p["pad_half_length"], p["pad_half_length"], p["x_end"]]
    bottom = [(x, float(edge_y(x, p, -1))) for x in stations]
    top = [(x, float(edge_y(x, p, +1))) for x in stations]
    outline = [occ.addPoint(x, y, -t / 2) for x, y in bottom + top[::-1]]
    loops = [occ.addCurveLoop([occ.addLine(outline[i], outline[(i + 1) % len(outline)]) for i in range(len(outline))])]
    for cx, cy in bolt_centres(p):
        loops.append(occ.addCurveLoop([occ.addCircle(cx, cy, -t / 2, p["bolt_hole"] / 2)]))
    solids = [entity for entity in occ.extrude([(2, occ.addPlaneSurface(loops))], 0, 0, t) if entity[0] == 3]
    for chain in (bottom, top):
        ring = offset(chain, t / 2) + offset(chain, -t / 2)[::-1]
        corners = [occ.addPoint(x, y, -b) for x, y in ring]
        loop = occ.addCurveLoop([occ.addLine(corners[i], corners[(i + 1) % len(corners)]) for i in range(len(corners))])
        solids += [entity for entity in occ.extrude([(2, occ.addPlaneSurface([loop]))], 0, 0, b + t / 2) if entity[0] == 3]
    occ.fuse(solids[:1], solids[1:])
    occ.synchronize()
    if len(gmsh.model.getEntities(3)) != 1:
        raise ValueError("the sheet did not fuse into one solid")
    gmsh.model.mesh.generate(3)
    flat, tets, quality = take_mesh()
    gmsh.finalize()
    return flat, bow(flat, p), tets, quality


def volume(xyz: np.ndarray, tets: np.ndarray) -> float:
    a, b, c, d = (xyz[tets[:, k] - 1] for k in range(4))
    return float(np.abs(np.einsum("ij,ij->i", np.cross(b - a, c - a), d - a)).sum() / 6.0)


def write_solid_deck(path: Path, xyz: np.ndarray, tets: np.ndarray, bodies: list[RigidBody], steps: list[Step],
                     boundary: list[tuple[str, str, int]], material: dict) -> None:
    """One *STATIC step per load case on C3D10 elements; supports are model data, as in the shell decks."""
    lines = ["*HEADING", "993 Turbo carrier concept study - second model with solid elements (C3D10)", "*NODE, NSET=NALL"]
    lines += [f"{i}, {x:.9g}, {y:.9g}, {z:.9g}" for i, (x, y, z) in enumerate(xyz, start=1)]
    next_node = len(xyz) + 1
    for body in bodies:
        body.ref_node, body.rot_node = next_node, next_node + 1
        next_node += 2
        x, y, z = body.ref_xyz
        lines += [f"{body.ref_node}, {x:.9g}, {y:.9g}, {z:.9g}", f"{body.rot_node}, {x:.9g}, {y:.9g}, {z:.9g}"]
    lines.append("*ELEMENT, TYPE=C3D10, ELSET=EALL")
    lines += [f"{i}, " + ", ".join(str(int(v)) for v in row) for i, row in enumerate(tets, start=1)]
    lines += ["*MATERIAL, NAME=MAT", "*ELASTIC", f"{material['E_MPa']:.9g}, {material['nu']:.9g}",
              "*SOLID SECTION, ELSET=EALL, MATERIAL=MAT"]
    for body in bodies:
        ids = [str(int(v)) for v in body.nodes]
        lines.append(f"*NSET, NSET=N{body.name.upper()}")
        lines += [", ".join(ids[i:i + 12]) for i in range(0, len(ids), 12)]
        lines.append(f"*RIGID BODY, NSET=N{body.name.upper()}, REF NODE={body.ref_node}, ROT NODE={body.rot_node}")
    lines += ["*NSET, NSET=NREFS", ", ".join([str(b.ref_node) for b in bodies] + [str(b.rot_node) for b in bodies])]
    by_name = {body.name: body for body in bodies}
    lines.append("*BOUNDARY")
    for name, kind, dof in boundary:
        node = by_name[name].ref_node if kind == "ref" else by_name[name].rot_node
        lines.append(f"{node}, {dof}, {dof}, 0.")
    for step in steps:
        lines += ["*STEP", "*STATIC", "*CLOAD, OP=NEW"]
        for name, kind, dof, value in step.cloads:
            node = by_name[name].ref_node if kind == "ref" else by_name[name].rot_node
            lines.append(f"{node}, {dof}, {value:.9g}")
        lines += ["*NODE PRINT, NSET=NREFS", "U", "*NODE PRINT, NSET=NREFS", "RF", "*NODE FILE", "U", "*EL FILE", "S",
                  "*END STEP"]
    Path(path).write_text("\n".join(lines) + "\n", encoding="ascii")


def strip_benchmark(work: Path, size: float) -> dict:
    """A straight strip as a cantilever between two rigid end caps, with these tetrahedra, against beam theory.

    Poisson's ratio is zero, so beam theory with shear deflection is the reference for all three loads.
    """
    work.mkdir(parents=True, exist_ok=True)
    length, width, t, cap = 140.0, 12.0, 3.0, 10.0
    gmsh.initialize()
    mesh_options(size)
    occ = gmsh.model.occ          # three boxes, so that mesh faces lie on the two planes where the caps end
    boxes = [(3, occ.addBox(x0, -width / 2, -t / 2, x1 - x0, width, t))
             for x0, x1 in ((0.0, cap), (cap, length - cap), (length - cap, length))]
    occ.fragment(boxes, [])
    occ.synchronize()
    gmsh.model.mesh.generate(3)
    xyz, tets, quality = take_mesh()
    gmsh.finalize()
    ids = np.arange(1, len(xyz) + 1)
    bodies = [RigidBody("clamp", ids[xyz[:, 0] <= cap + 1e-9], (cap, 0.0, 0.0)),
              RigidBody("tip", ids[xyz[:, 0] >= length - cap - 1e-9], (length - cap, 0.0, 0.0))]
    steps = [Step("axial", [("tip", "ref", 1, 1000.0)]), Step("through_the_thickness", [("tip", "ref", 3, 100.0)]),
             Step("in_the_plane", [("tip", "ref", 2, 1000.0)])]
    boundary = [("clamp", kind, dof) for kind in ("ref", "rot") for dof in (1, 2, 3)]
    material = dict(STEEL, nu=0.0)
    deck = work / "strip.inp"
    write_solid_deck(deck, xyz, tets, bodies, steps, boundary, material)
    solve = run_ccx(deck)
    results = ref_results(read_dat(deck.with_suffix(".dat")), bodies, len(steps))
    free, e = length - 2 * cap, material["E_MPa"]
    area, shear = width * t, 5.0 / 6.0 * e / 2.0 * width * t
    closed = {"axial": 1000.0 * free / (e * area),
              "through_the_thickness": 100.0 * free ** 3 / (3 * e * width * t ** 3 / 12) + 100.0 * free / shear,
              "in_the_plane": 1000.0 * free ** 3 / (3 * e * t * width ** 3 / 12) + 1000.0 * free / shear}
    cases = {}
    for i, step in enumerate(steps):
        moved = results[i]["tip"]["u_mm"][step.cloads[0][2] - 1]
        cases[step.name] = {"model_mm": moved, "beam_theory_mm": closed[step.name], "ratio": moved / closed[step.name]}
    return {"size_mm": size, "nodes": int(len(xyz)), "elements": int(len(tets)), "min_element_quality_sicn": quality,
            "strip_mm": {"free_length": free, "width": width, "thickness": t}, "solve": solve, "cases": cases}


def run_solid(p: dict, size: float, work: Path) -> dict:
    work.mkdir(parents=True, exist_ok=True)
    flat, xyz, tets, quality = build_solid(p, size)
    ids = np.arange(1, len(xyz) + 1)
    near_bolt = np.zeros(len(flat), dtype=bool)
    for cx, cy in bolt_centres(p):
        near_bolt |= np.hypot(flat[:, 0] - cx, flat[:, 1] - cy) <= p["washer"] / 2 + 1e-9
    in_web = np.abs(flat[:, 2]) <= p["t"] / 2 + 1e-6
    joint = p["x_end"] - p["joint_strip"] - 1e-9
    ref = bow(np.array([[p["group_side"], p["group_up"], 0.0]]), p)[0]
    mount = {s: bow(np.array([[s * p["x_tube"], p["mount_height"], p["tube_offset"]]]), p)[0] for s in (-1, 1)}
    bodies = [RigidBody("bracket", ids[in_web & near_bolt], tuple(ref)),
              RigidBody("mount_l", ids[flat[:, 0] <= -joint], tuple(mount[-1])),
              RigidBody("mount_r", ids[flat[:, 0] >= joint], tuple(mount[1]))]
    boundary, _ = supports_for("roller")
    deck = work / "solid.inp"
    write_solid_deck(deck, xyz, tets, bodies, UNIT_STEPS, boundary, STEEL)
    solve = run_ccx(deck)
    results = ref_results(read_dat(deck.with_suffix(".dat")), bodies, len(UNIT_STEPS))
    frd = read_frd(deck.with_suffix(".frd"))
    thickness = {"web": p["t"], "flange": p["t"], "back": p["back_t"]}
    stresses = stress_report(frd, p, thickness)
    report = {"size_mm": size, "nodes": int(len(xyz)), "elements": int(len(tets)), "min_element_quality_sicn": quality,
              "mass_kg": volume(xyz, tets) * STEEL["rho_t_mm3"] * 1000.0,
              "rigid_nodes": {body.name: int(len(body.nodes)) for body in bodies}, "solve": solve, "cases": {}}
    for i, step in enumerate(UNIT_STEPS):
        res = results[i]
        kind, dof, value = step.cloads[0][1], step.cloads[0][2], step.cloads[0][3]
        moved = res["bracket"]["u_mm" if kind == "ref" else "rot_rad"][dof - 1]
        report["cases"][step.name] = {
            "load": {"kind": "force_N" if kind == "ref" else "moment_Nmm", "dof": dof, "value": value},
            "bracket_u_mm": res["bracket"]["u_mm"], "bracket_rot_rad": res["bracket"]["rot_rad"],
            "bracket_holding_moment_Nmm": res["bracket"]["rm_Nmm"], "mount_l": res["mount_l"], "mount_r": res["mount_r"],
            "compliance": moved / value, "equilibrium": equilibrium(step, res, bodies, bodies[0].ref_xyz),
            "stress": stresses[i]}
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--plan", type=Path, default=HERE / "solid-check-plan.json")
    parser.add_argument("--work", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    plan = json.loads(args.plan.read_text(encoding="utf-8"))
    study = json.loads((HERE / "plan.json").read_text(encoding="utf-8"))
    out = {"schema": "993-eng-carrier-solid-check/1", "plan_sha256": sha256(args.plan),
           "study_plan_sha256": sha256(HERE / "plan.json"),
           "sources_sha256": {name: sha256(HERE / name) for name in SOURCES},
           "solver": f"CalculiX {ccx_version()}", "mesher": f"Gmsh {gmsh.__version__}", "variant": plan["variant"],
           "strip": [], "runs": []}
    p = parameters(**study["variants"][plan["variant"]])
    for size in plan["sizes_mm"]:
        start = time.time()
        try:
            entry = {"status": "ok", **strip_benchmark(args.work / f"strip-h{size:g}", size)}
        except Exception as error:      # a failed run is a result: keep it
            entry = {"status": "failed", "size_mm": size, "error": repr(error)[:400]}
        out["strip"].append(entry)
        print(time.strftime("%H:%M:%S"), "strip", size, entry["status"], round(time.time() - start, 1), flush=True)
    for size in plan["sizes_mm"]:
        start = time.time()
        try:
            entry = {"status": "ok", **run_solid(p, size, args.work / f"solid-h{size:g}")}
        except Exception as error:
            entry = {"status": "failed", "size_mm": size, "error": repr(error)[:400]}
        entry["seconds"] = round(time.time() - start, 1)
        out["runs"].append(entry)
        print(time.strftime("%H:%M:%S"), "solid", size, entry["status"], entry["seconds"], flush=True)
    if {name: sha256(HERE / name) for name in SOURCES} != out["sources_sha256"]:
        raise SystemExit("the sources changed while the check ran: nothing collected")
    args.output.write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
