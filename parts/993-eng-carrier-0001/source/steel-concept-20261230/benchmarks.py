#!/usr/bin/env python3
"""Closed-form witnesses for the S6 shell pipeline, run before any carrier model.

1. A flat strip cantilever, bent in its plane and across its thickness (Timoshenko beam, nu = 0).
2. A channel cantilever twisted with warping held at both ends (Vlasov), and loaded through and
   beside its shear centre.

The second witness is the behaviour the bowed carrier depends on: an open folded section
that twists when the load misses its shear centre.
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import gmsh
import numpy as np

from shellfe import RigidBody, ShellMesh, Step, ccx_version, read_dat, ref_results, run_ccx, write_deck

E, NU = 210000.0, 0.3


def _mesh(surfaces: dict[str, list[int]], size: float) -> ShellMesh:
    gmsh.option.setNumber("Mesh.MeshSizeMax", size)
    gmsh.option.setNumber("Mesh.MeshSizeMin", size / 4)
    gmsh.option.setNumber("Mesh.ElementOrder", 2)
    gmsh.option.setNumber("Mesh.Algorithm", 6)
    gmsh.model.mesh.generate(2)
    tags, coords, _ = gmsh.model.mesh.getNodes()
    order = {int(t): i + 1 for i, t in enumerate(tags)}
    xyz = np.array(coords).reshape(-1, 3)
    groups = {}
    for name, surface_tags in surfaces.items():
        rows = []
        for tag in surface_tags:
            types, _, nodes = gmsh.model.mesh.getElements(2, tag)
            for etype, enodes in zip(types, nodes):
                if etype != 9:
                    raise ValueError(f"unexpected element type {etype}")
                rows.append(np.array([order[int(n)] for n in enodes]).reshape(-1, 6))
        groups[name] = np.vstack(rows)
    used = np.unique(np.concatenate([g.ravel() for g in groups.values()]))
    if len(used) != len(xyz):
        remap = np.zeros(len(xyz) + 1, dtype=int)
        remap[used] = np.arange(1, len(used) + 1)
        xyz = xyz[used - 1]
        groups = {k: remap[v] for k, v in groups.items()}
    return ShellMesh(xyz=xyz, groups=groups)


def strip(run_dir: Path, size: float) -> dict:
    """Strip 240 x 40 x 3 mm in the X-Y plane; clamped for x <= 0, rigid tip patch for x >= 200."""
    length, height, t, free = 240.0, 40.0, 3.0, 200.0
    gmsh.initialize()
    gmsh.option.setNumber("General.Terminal", 0)
    occ = gmsh.model.occ
    a = occ.addRectangle(-10.0, -height / 2, 0.0, 10.0, height)
    b = occ.addRectangle(0.0, -height / 2, 0.0, free, height)
    c = occ.addRectangle(free, -height / 2, 0.0, length - free, height)
    occ.fragment([(2, a), (2, b), (2, c)], [])
    occ.synchronize()
    surfaces = [tag for _, tag in gmsh.model.getEntities(2)]
    mesh = _mesh({"web": surfaces}, size)
    gmsh.finalize()
    x = mesh.xyz[:, 0]
    ids = np.arange(1, mesh.n_nodes + 1)
    clamp = ids[x <= 1e-6]
    tip = RigidBody("tip", ids[x >= free - 1e-6], (free, 0.0, 0.0))
    material = {"E_MPa": E, "nu": 0.0, "rho_t_mm3": 7.85e-9}
    steps = [Step("in_plane_force", [("tip", "ref", 2, 100.0)]),
             Step("flatwise_force", [("tip", "ref", 3, 10.0)]),
             Step("in_plane_moment", [("tip", "rot", 3, 10000.0)]),
             Step("flatwise_moment", [("tip", "rot", 2, 1000.0)])]
    deck = run_dir / "strip.inp"
    write_deck(deck, mesh, {"web": t}, [tip], steps, material=material, clamp_nodes=clamp, stress_output=False)
    run = run_ccx(deck)
    res = ref_results(read_dat(run_dir / "strip.dat"), [tip], len(steps))
    g = E / 2.0
    area = height * t
    i_strong, i_weak = t * height ** 3 / 12, height * t ** 3 / 12
    kappa = 5.0 / 6.0
    exact = {
        "in_plane_force": 100.0 * free ** 3 / (3 * E * i_strong) + 100.0 * free / (kappa * g * area),
        "flatwise_force": 10.0 * free ** 3 / (3 * E * i_weak) + 10.0 * free / (kappa * g * area),
        "in_plane_moment": 10000.0 * free / (E * i_strong),
        "flatwise_moment": -1000.0 * free / (E * i_weak),
    }
    got = {
        "in_plane_force": res[0]["tip"]["u_mm"][1],
        "flatwise_force": res[1]["tip"]["u_mm"][2],
        "in_plane_moment": res[2]["tip"]["rot_rad"][2],
        "flatwise_moment": res[3]["tip"]["rot_rad"][1],
    }
    # A positive moment about Y turns the tip towards -Z, so the rotation about Y is positive.
    exact["flatwise_moment"] = abs(exact["flatwise_moment"])
    rows = {k: {"exact": exact[k], "fe": got[k], "ratio": got[k] / exact[k]} for k in exact}
    return {"size_mm": size, "nodes": mesh.n_nodes, "elements": mesh.n_elements, "wall_s": run["wall_s"], "cases": rows}


def channel_constants(h: float, b: float, t: float) -> dict:
    """Thin-walled channel: web height h between flange mid-lines, flange width b from the web mid-line."""
    g = E / (2 * (1 + NU))
    e = 3 * b ** 2 / (h + 6 * b)
    j = t ** 3 * (h + 2 * b) / 3
    cw = t * b ** 3 * h ** 2 / 12 * (3 * b + 2 * h) / (6 * b + h)
    area = t * (h + 2 * b)
    xbar = b ** 2 / (h + 2 * b)
    i_strong = t * h ** 3 / 12 + 2 * b * t * (h / 2) ** 2
    return {"G": g, "e": e, "J": j, "Cw": cw, "A": area, "xbar": xbar, "I_strong": i_strong,
            "k": math.sqrt(g * j / (E * cw))}


def channel(run_dir: Path, size: float) -> dict:
    """Channel, web 60, flanges 30 towards -Z, t = 3, free length 600; clamped root, rigid tip patch."""
    h, b, t, free, patch = 60.0, 30.0, 3.0, 600.0, 12.0
    gmsh.initialize()
    gmsh.option.setNumber("General.Terminal", 0)
    occ = gmsh.model.occ
    parts = []
    for x0, dx in ((-patch, patch), (0.0, free), (free, patch)):
        parts.append((2, occ.addRectangle(x0, -h / 2, 0.0, dx, h)))
        for y in (-h / 2, h / 2):
            p1 = occ.addPoint(x0, y, 0.0)
            p2 = occ.addPoint(x0 + dx, y, 0.0)
            line = occ.addLine(p1, p2)
            out = occ.extrude([(1, line)], 0.0, 0.0, -b)
            parts += [d for d in out if d[0] == 2]
    occ.fragment(parts, [])
    occ.synchronize()
    web, flange = [], []
    for _, tag in gmsh.model.getEntities(2):
        com = occ.getCenterOfMass(2, tag)
        (web if abs(com[2]) < 1e-6 else flange).append(tag)
    mesh = _mesh({"web": web, "flange": flange}, size)
    gmsh.finalize()
    x = mesh.xyz[:, 0]
    ids = np.arange(1, mesh.n_nodes + 1)
    clamp = ids[x <= 1e-6]
    c = channel_constants(h, b, t)
    tip_nodes = ids[x >= free - 1e-6]
    results = {}
    cases = {
        "torque": ((free, 0.0, c["e"]), [("tip", "rot", 1, 10000.0)]),
        "force_through_shear_centre": ((free, 0.0, c["e"]), [("tip", "ref", 2, 100.0)]),
        "force_in_web_plane": ((free, 0.0, 0.0), [("tip", "ref", 2, 100.0)]),
    }
    wall = 0.0
    for name, (ref, loads) in cases.items():
        tip = RigidBody("tip", tip_nodes, ref)
        deck = run_dir / f"channel_{name}.inp"
        write_deck(deck, mesh, {"web": t, "flange": t}, [tip], [Step(name, loads)], clamp_nodes=clamp,
                   stress_output=False)
        wall += run_ccx(deck)["wall_s"]
        results[name] = ref_results(read_dat(deck.with_suffix(".dat")), [tip], 1)[0]["tip"]
    k, gj = c["k"], c["G"] * c["J"]
    twist_per_nmm = (free - 2.0 / k * math.tanh(k * free / 2.0)) / gj
    exact_twist = 10000.0 * twist_per_nmm
    exact_bend = 100.0 * free ** 3 / (3 * E * c["I_strong"]) + 100.0 * free / (c["G"] * h * t)
    exact_offset_twist = 100.0 * c["e"] * twist_per_nmm
    rows = {
        "twist_under_torque_rad": {"exact": exact_twist, "fe": results["torque"]["rot_rad"][0]},
        "deflection_through_shear_centre_mm": {"exact": exact_bend,
                                               "fe": results["force_through_shear_centre"]["u_mm"][1],
                                               "note": "bending plus shear of the web area (h t)"},
        "twist_through_shear_centre_rad": {"exact": 0.0, "fe": results["force_through_shear_centre"]["rot_rad"][0],
                                           "scale": abs(exact_offset_twist)},
        "twist_force_in_web_plane_rad": {"exact": exact_offset_twist,
                                         "fe": results["force_in_web_plane"]["rot_rad"][0]},
    }
    for row in rows.values():
        if row["exact"]:
            row["ratio"] = row["fe"] / row["exact"]
        else:
            row["relative_to_scale"] = row["fe"] / row["scale"]
    return {"size_mm": size, "nodes": mesh.n_nodes, "elements": mesh.n_elements, "wall_s": round(wall, 2),
            "section": c, "cases": rows}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--work", type=Path, required=True, help="private directory for decks and solver output")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--sizes", type=float, nargs="+", default=[8.0, 4.0, 2.0])
    args = parser.parse_args()
    args.work.mkdir(parents=True, exist_ok=True)
    report = {"schema": "993-eng-carrier-shell-benchmarks/1", "solver": f"CalculiX {ccx_version()}",
              "mesher": f"Gmsh {gmsh.__version__}", "element": "S6", "material": {"E_MPa": E, "nu": NU},
              "strip": [], "channel": []}
    for size in args.sizes:
        run_dir = args.work / f"h{size:g}"
        run_dir.mkdir(exist_ok=True)
        report["strip"].append(strip(run_dir, size))
        report["channel"].append(channel(run_dir, size))
        print(f"h={size:g} done", flush=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n")
    for kind in ("strip", "channel"):
        for row in report[kind]:
            summary = {k: round(v.get("ratio", v.get("relative_to_scale", float("nan"))), 4) for k, v in row["cases"].items()}
            print(kind, f"h={row['size_mm']:g}", f"n={row['nodes']}", f"{row['wall_s']}s", summary)


if __name__ == "__main__":
    main()
