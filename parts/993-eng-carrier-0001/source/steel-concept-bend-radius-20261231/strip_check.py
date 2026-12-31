#!/usr/bin/env python3
"""Bent strip against the exact solution for a curved bar in pure bending (Golovin).

The check on the bend sizes of plan.json: a strip 6 mm wide and 3 mm thick, two legs of 15 mm joined
by a quarter turn of each inside radius, clamped at one end, a couple at the other, Poisson's ratio 0,
meshed with ten-node tetrahedra of each bend size and with the mesher settings the carrier model uses
in its bends. The von Mises stress on the inside and the outside of the bend, between 30 and 60 degrees,
is compared with the exact stress there.

    strip_check.py WORK        writes WORK/strip-check.json and prints one line per strip

A check of the mesh, not of the part: it says how well a bend meshed this way returns a known stress.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import gmsh
import numpy as np

HERE = Path(__file__).resolve().parent
BASE = HERE.parent / "steel-concept-20261230"
sys.path.insert(0, str(BASE))
from shellfe import STEEL, RigidBody, Step, ccx_version, read_frd, run_ccx, sha256, von_mises  # noqa: E402
from solid_check import take_mesh, write_solid_deck  # noqa: E402

WIDTH, LEG, HELD, MOMENT = 6.0, 15.0, 4.0, 1000.0     # mm, mm, mm of each end that moves as one body, N.mm


def golovin(a: float, b: float, r: float, m: float) -> float:
    """Hoop stress at radius r of a curved bar of inside radius a and outside radius b under the couple m per width."""
    n = (b * b - a * a) ** 2 - 4 * a * a * b * b * math.log(b / a) ** 2
    return -(4 * m / n) * (-(a * a * b * b / (r * r)) * math.log(b / a) + b * b * math.log(r / b)
                           + a * a * math.log(a / r) + b * b - a * a)


def one(work: Path, t: float, r_i: float, size: float) -> dict:
    r_m, r_o = r_i + t / 2, r_i + t
    run_dir = work / f"strip_r{r_i:g}_b{size:g}"
    run_dir.mkdir(parents=True, exist_ok=True)
    gmsh.initialize()
    try:
        gmsh.option.setNumber("General.Terminal", 0)
        occ = gmsh.model.occ

        def point(x: float, z: float) -> int:
            return occ.addPoint(x, 0.0, z)

        centre = point(0.0, -r_m)
        p1, p2, p3, p4 = point(-LEG, t / 2), point(0.0, t / 2), point(r_o, -r_m), point(r_o, -r_m - LEG)
        p5, p6, p7, p8 = point(r_i, -r_m - LEG), point(r_i, -r_m), point(0.0, -t / 2), point(-LEG, -t / 2)
        curves = [occ.addLine(p1, p2), occ.addCircleArc(p2, centre, p3), occ.addLine(p3, p4), occ.addLine(p4, p5),
                  occ.addLine(p5, p6), occ.addCircleArc(p6, centre, p7), occ.addLine(p7, p8), occ.addLine(p8, p1)]
        occ.extrude([(2, occ.addPlaneSurface([occ.addCurveLoop(curves)]))], 0.0, WIDTH, 0.0)
        occ.synchronize()
        field = gmsh.model.mesh.field                       # one size everywhere: the bend size of the carrier model
        uniform = field.add("MathEval")
        field.setString(uniform, "F", f"{size:.9g}")
        field.setAsBackgroundMesh(uniform)
        gmsh.option.setNumber("Mesh.MeshSizeExtendFromBoundary", 0)
        gmsh.option.setNumber("Mesh.MeshSizeFromPoints", 0)
        gmsh.option.setNumber("Mesh.MeshSizeFromCurvature", 0)
        gmsh.option.setNumber("Mesh.MeshSizeMax", size)
        gmsh.option.setNumber("Mesh.MeshSizeMin", min(size, 1.0) / 2)
        gmsh.option.setNumber("Mesh.ElementOrder", 2)
        gmsh.option.setNumber("Mesh.HighOrderOptimize", 2)
        gmsh.model.mesh.generate(3)
        xyz, tets, quality = take_mesh()
    finally:
        gmsh.finalize()
    ids = np.arange(1, len(xyz) + 1)
    end = -r_m - LEG
    bodies = [RigidBody("clamp", ids[xyz[:, 0] <= -LEG + HELD], (-LEG, WIDTH / 2, 0.0)),
              RigidBody("tip", ids[xyz[:, 2] <= end + HELD], (r_m, WIDTH / 2, end))]
    boundary = [("clamp", kind, dof) for kind in ("ref", "rot") for dof in (1, 2, 3)]
    deck = run_dir / "strip.inp"
    write_solid_deck(deck, xyz, tets, bodies, [Step("couple", [("tip", "rot", 2, MOMENT)])], boundary, dict(STEEL, nu=0.0))
    solve = run_ccx(deck)
    frd = read_frd(deck.with_suffix(".frd"))
    pos, vm = frd["xyz"], von_mises(frd["steps"][0]["STRESS"])
    x, y, z = pos[:, 0], pos[:, 1], pos[:, 2]
    radius, angle = np.hypot(x, z + r_m), np.degrees(np.arctan2(x, z + r_m))
    middle = np.isfinite(vm) & (angle >= 30) & (angle <= 60) & (x > 0) & (z > -r_m)
    half = np.abs(y - WIDTH / 2) <= WIDTH / 4 + 1e-6
    leg = np.isfinite(vm) & (x >= -LEG + HELD + 3) & (x <= -4) & (np.abs(np.abs(z) - t / 2) < 1e-3)
    straight = 6 * MOMENT / (WIDTH * t ** 2)
    out = {"inside_radius_mm": r_i, "bend_size_mm": size, "nodes": int(len(xyz)), "elements": int(len(tets)),
           "min_element_quality_sicn": quality, "solve": solve,
           "leg_surface_over_straight_beam": [float(vm[leg].min() / straight), float(vm[leg].max() / straight)]}
    for label, r in (("inside", r_i), ("outside", r_o)):
        exact = abs(golovin(r_i, r_o, r, MOMENT / WIDTH))
        on_surface = middle & (np.abs(radius - r) < 2e-3)
        out[label] = {"exact_MPa": exact, "exact_over_straight_beam": exact / straight}
        for name, sel in (("whole_width", on_surface), ("middle_half_of_width", on_surface & half)):
            ratio = vm[sel] / exact
            out[label][name] = {"nodes": int(sel.sum()), "mean": float(ratio.mean()), "min": float(ratio.min()),
                                "max": float(ratio.max())}
    return out


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("work", type=Path)
    args = parser.parse_args()
    plan = json.loads((HERE / "plan.json").read_text())
    t = 3.0
    radii = sorted({v["inside_radius"] for v in plan["variants"].values()})
    levels = {name: level["bend_size_mm"] for name, level in plan["mesh"]["levels"].items()}
    levels[plan["mesh"]["extra_level"]["name"]] = plan["mesh"]["extra_level"]["bend_size_mm"]
    limit = plan["criteria"]["bent_strip"]["mean_inside_stress_within"]
    rows = []
    for r_i in radii:
        for level, size in levels.items():
            row = dict(one(args.work, t, r_i, size), level=level)
            rows.append(row)
            inside, outside = row["inside"]["whole_width"], row["outside"]["whole_width"]
            print(f"r {r_i:g} mm, {level} ({size:g} mm): {row['nodes']} nodes, quality {row['min_element_quality_sicn']:.2f}, "
                  f"legs {row['leg_surface_over_straight_beam'][0]:.3f} to {row['leg_surface_over_straight_beam'][1]:.3f}, "
                  f"inside mean {inside['mean']:.3f} ({inside['min']:.3f} to {inside['max']:.3f}, {inside['nodes']} nodes), "
                  f"outside mean {outside['mean']:.3f} ({outside['min']:.3f} to {outside['max']:.3f})", flush=True)
    fine = [row for row in rows if row["level"] == "fine"]
    verdict = {f"{row['inside_radius_mm']:g}": bool(abs(row["inside"]["whole_width"]["mean"] - 1) <= limit) for row in fine}
    out = {"schema": "993-eng-carrier-steel-concept-bend-radius-strip-check/1",
           "strip": {"width_mm": WIDTH, "thickness_mm": t, "leg_mm": LEG, "held_mm": HELD, "couple_Nmm": MOMENT, "nu": 0.0},
           "stamp": {"sources_sha256": {"strip_check.py": sha256(HERE / "strip_check.py"),
                                        **{name: sha256(BASE / name) for name in ("shellfe.py", "solid_check.py")}},
                     "plan_sha256": sha256(HERE / "plan.json"), "solver": f"CalculiX {ccx_version()}",
                     "mesher": f"Gmsh {gmsh.__version__}"},
           "criterion": {"mean_inside_stress_within": limit, "at": "fine", "met": verdict}, "rows": rows}
    (args.work / "strip-check.json").write_text(json.dumps(out, indent=1) + "\n")
    print("criterion at the fine bend size:", json.dumps(verdict), flush=True)


if __name__ == "__main__":
    main()
