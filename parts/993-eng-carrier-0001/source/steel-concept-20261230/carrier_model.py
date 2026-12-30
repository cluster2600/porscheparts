#!/usr/bin/env python3
"""Shell model of a bowed, folded-sheet carrier concept for 993 115 021 53.

The interface values (span, bolt pattern, bend) are the declared assumptions of
`web-geometry-20261223/study-inputs.json`, photo estimates included (decision 0026).
Everything else is a design variable of the concept, not a reading of the original part:
sheet thickness, flange depth, outline, joints. Concept study only: no fit, strength,
fatigue or manufacturing claim follows from a run.

Frame: X along the bar, Y along the end tubes (up on the car), Z normal to the central pad.
The web is built flat at z = 0 and its nodes are then moved onto the bowed shape.
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import gmsh
import numpy as np

from shellfe import (RigidBody, ShellMesh, Step, ccx_version, equilibrium, principal_max_abs, read_dat, read_frd,
                     ref_results, run_ccx, von_mises, write_deck)

INTERFACE = {           # study-inputs.json, "study" values
    "span": 748.0, "bolt_upper": 139.5, "bolt_lower": 136.0, "bolt_rows": 58.5,
    "group_up": 3.0, "group_side": 0.0, "bow": 19.0, "lean_from": 130.0,
}
DESIGN = {              # concept design variables
    "t": 3.0, "flange": 40.0, "pad_half_length": 100.0, "pad_height": 95.0, "tip_height": 46.0,
    "bolt_hole": 11.0, "washer": 20.0, "joint_radius": 16.0, "joint_strip": 8.0, "tube_offset": 0.0,
    "blend": 10.0, "closed_back": False, "back_t": 2.0, "back_from": 135.0, "mount_height": 0.0,
    "pad_blend": 0.0,   # half-length of a rounding of the outline where the pad meets the arms; 0 keeps the corner
}
FOLD_REACH = 2.5        # sheet thicknesses either side of a fold line in which no stress is quoted
UNIT_STEPS = [
    Step("FY", [("bracket", "ref", 2, -1000.0)]),      # 1 kN down, in the plane of the pad
    Step("FZ", [("bracket", "ref", 3, 1000.0)]),       # 1 kN front to back, through the pad
    Step("FX", [("bracket", "ref", 1, 1000.0)]),       # 1 kN along the bar
    Step("MZ", [("bracket", "rot", 3, 1.0e6)]),        # 1 kN.m about the crank direction
]


def parameters(**changes) -> dict:
    p = dict(INTERFACE, **DESIGN)
    unknown = set(changes) - set(p)
    if unknown:
        raise KeyError(f"unknown parameters: {sorted(unknown)}")
    p.update(changes)
    p["x_tube"] = p["span"] / 2
    p["x_end"] = p["x_tube"] - p["joint_radius"]
    if not p["pad_half_length"] < p["lean_from"] - p["blend"]:
        raise ValueError("the pad must end before the arms start to lean")
    if not 0.0 <= p["pad_blend"] < p["pad_half_length"]:
        raise ValueError("the rounding of the outline must stay inside the pad")
    if 0.0 < p["pad_blend"] < FOLD_REACH * p["t"]:
        raise ValueError("a rounding shorter than the reach of a fold line is still a crease")
    if p["closed_back"] and p["back_from"] < p["pad_half_length"] + p["pad_blend"]:
        raise ValueError("the back plate must start on the tapered part")
    return p


def edge_y(x, p, side: int):
    """Top (side=+1) or bottom (side=-1) edge of the web at station x, flat coordinates.

    With `pad_blend` the corner where the pad meets an arm is replaced by a parabola that starts
    `pad_blend` before it, ends `pad_blend` after it and is tangent to both edges.
    """
    a = np.abs(np.asarray(x, dtype=float))
    xp, xe = p["pad_half_length"], p["x_end"]
    pad = p["group_up"] + side * p["pad_height"] / 2
    tip = side * p["tip_height"] / 2
    w = p.get("pad_blend", 0.0)
    if w <= 0:
        s = np.clip((a - xp) / (xe - xp), 0.0, 1.0)
        return pad + (tip - pad) * s
    run = np.where(a <= xp - w, 0.0, np.where(a >= xp + w, a - xp, (a - xp + w) ** 2 / (4 * w)))
    return pad + (tip - pad) / (xe - xp) * np.minimum(run, xe - xp)


def rounded_outline(occ, p: dict) -> tuple[int, list[tuple[int, int]]]:
    """Curve loop of the web and the surfaces of the folded edges for an outline with `pad_blend`.

    Each rounding is a quadratic Bezier curve, which is a parabola: its middle control point is
    the corner it replaces, so it follows `edge_y` exactly. The folded edges are the outline
    curves swept through the depth of the edge, so they are curved where the outline is.
    """
    xp, xe, w, b = p["pad_half_length"], p["x_end"], p["pad_blend"], p["flange"]
    xs = [-xe, -xp - w, -xp, -xp + w, xp - w, xp, xp + w, xe]
    curves, ends = {}, {}
    for side in (-1, 1):
        level = float(edge_y(0.0, p, side))
        pts = [occ.addPoint(x, level if abs(x) == xp else float(edge_y(x, p, side)), 0.0) for x in xs]
        curves[side] = [occ.addLine(pts[0], pts[1]), occ.addBezier(pts[1:4]), occ.addLine(pts[3], pts[4]),
                        occ.addBezier(pts[4:7]), occ.addLine(pts[6], pts[7])]
        ends[side] = (pts[0], pts[7])
    right = occ.addLine(ends[-1][1], ends[1][1])
    left = occ.addLine(ends[1][0], ends[-1][0])
    loop = occ.addCurveLoop(curves[-1] + [right] + curves[1][::-1] + [left])
    edges = []
    if b > 0:
        for side in (-1, 1):
            for curve in curves[side]:
                edges += [entity for entity in occ.extrude([(1, curve)], 0.0, 0.0, -b) if entity[0] == 2]
    return loop, edges


def centreline(x, p):
    """Offset of the web mid-surface from the pad plane, and its slope, at station x."""
    x = np.asarray(x, dtype=float)
    a = np.abs(x)
    x0, w = p["lean_from"], p["blend"]
    m = p["bow"] / (p["x_tube"] - x0)
    z = np.where(a <= x0 - w, 0.0, np.where(a >= x0 + w, m * (a - x0), m * (a - x0 + w) ** 2 / (4 * w)))
    dz = np.where(a <= x0 - w, 0.0, np.where(a >= x0 + w, m, m * (a - x0 + w) / (2 * w))) * np.sign(x)
    return z, dz


def bow(flat: np.ndarray, p) -> np.ndarray:
    """Flat (x, y, zeta) to bowed (X, Y, Z): zeta is carried along the local normal of the web."""
    x, y, zeta = flat[:, 0], flat[:, 1], flat[:, 2]
    z, dz = centreline(x, p)
    norm = np.sqrt(1 + dz ** 2)
    return np.column_stack([x - zeta * dz / norm, y, z + zeta / norm])


def unbow(xyz: np.ndarray, p) -> np.ndarray:
    """Inverse of `bow` by fixed-point iteration (the slopes are a few degrees)."""
    big_x, y, big_z = xyz[:, 0], xyz[:, 1], xyz[:, 2]
    x = big_x.copy()
    zeta = np.zeros_like(x)
    for _ in range(12):
        z, dz = centreline(x, p)
        norm = np.sqrt(1 + dz ** 2)
        zeta = (big_z - z) * norm
        x = big_x + zeta * dz / norm
    return np.column_stack([x, y, zeta])


def bolt_centres(p) -> np.ndarray:
    gx, gy, rows = p["group_side"], p["group_up"], p["bolt_rows"]
    return np.array([[gx - p["bolt_upper"] / 2, gy + rows / 2], [gx + p["bolt_upper"] / 2, gy + rows / 2],
                     [gx - p["bolt_lower"] / 2, gy - rows / 2], [gx + p["bolt_lower"] / 2, gy - rows / 2]])


def build_mesh(p: dict, size: float) -> ShellMesh:
    gmsh.initialize()
    gmsh.option.setNumber("General.Terminal", 0)
    occ = gmsh.model.occ
    xp, xe, b = p["pad_half_length"], p["x_end"], p["flange"]
    rounded = p["pad_blend"] > 0
    if rounded:
        loop, edges = rounded_outline(occ, p)
        loops = [loop]
    else:
        stations = [-xe, -xp, xp, xe]
        bottom = [(x, float(edge_y(x, p, -1))) for x in stations]
        top = [(x, float(edge_y(x, p, +1))) for x in reversed(stations)]
        outline = [occ.addPoint(x, y, 0.0) for x, y in bottom + top]
        lines = [occ.addLine(outline[i], outline[(i + 1) % len(outline)]) for i in range(len(outline))]
        loops = [occ.addCurveLoop(lines)]
    for cx, cy in bolt_centres(p):
        loops.append(occ.addCurveLoop([occ.addCircle(cx, cy, 0.0, p["bolt_hole"] / 2)]))
    parts = [(2, occ.addPlaneSurface(loops))]
    if rounded:
        parts += edges
    for chain in (() if rounded else (bottom, top)):
        for (x1, y1), (x2, y2) in zip(chain[:-1], chain[1:]):
            if b <= 0:
                continue
            pts = [occ.addPoint(x1, y1, 0.0), occ.addPoint(x2, y2, 0.0), occ.addPoint(x2, y2, -b), occ.addPoint(x1, y1, -b)]
            loop = occ.addCurveLoop([occ.addLine(pts[i], pts[(i + 1) % 4]) for i in range(4)])
            parts.append((2, occ.addPlaneSurface([loop])))
    if p["closed_back"]:
        for sign in (-1, 1):
            xa, xb = sign * p["back_from"], sign * xe
            corners = [(xa, float(edge_y(xa, p, -1))), (xb, float(edge_y(xb, p, -1))),
                       (xb, float(edge_y(xb, p, +1))), (xa, float(edge_y(xa, p, +1)))]
            pts = [occ.addPoint(x, y, -b) for x, y in corners]
            loop = occ.addCurveLoop([occ.addLine(pts[i], pts[(i + 1) % 4]) for i in range(4)])
            parts.append((2, occ.addPlaneSurface([loop])))
    occ.fragment(parts, [])
    occ.synchronize()
    groups: dict[str, list[int]] = {"web": [], "flange": [], "back": []}
    for _, tag in gmsh.model.getEntities(2):
        z = occ.getCenterOfMass(2, tag)[2]
        name = "web" if abs(z) < 1e-6 else "back" if abs(z + b) < 1e-6 else "flange"
        groups[name].append(tag)
    groups = {k: v for k, v in groups.items() if v}
    gmsh.option.setNumber("Mesh.MeshSizeMax", size)
    gmsh.option.setNumber("Mesh.MeshSizeMin", min(size, 1.0))
    gmsh.option.setNumber("Mesh.MeshSizeFromCurvature", 16)
    gmsh.option.setNumber("Mesh.ElementOrder", 2)
    gmsh.option.setNumber("Mesh.Algorithm", 6)
    gmsh.model.mesh.generate(2)
    tags, coords, _ = gmsh.model.mesh.getNodes()
    order = {int(t): i + 1 for i, t in enumerate(tags)}
    flat = np.array(coords).reshape(-1, 3)
    out = {}
    for name, surface_tags in groups.items():
        rows = []
        for tag in surface_tags:
            types, _, nodes = gmsh.model.mesh.getElements(2, tag)
            for etype, enodes in zip(types, nodes):
                if etype != 9:
                    raise ValueError(f"unexpected element type {etype}")
                rows.append(np.array([order[int(n)] for n in enodes]).reshape(-1, 6))
        out[name] = np.vstack(rows)
    quality = gmsh.model.mesh.getElementQualities(list(gmsh.model.mesh.getElementsByType(9)[0]), "minSICN")
    gmsh.finalize()
    used = np.unique(np.concatenate([g.ravel() for g in out.values()]))
    if len(used) != len(flat):
        remap = np.zeros(len(flat) + 1, dtype=int)
        remap[used] = np.arange(1, len(used) + 1)
        flat = flat[used - 1]
        out = {k: remap[v] for k, v in out.items()}
    mesh = ShellMesh(xyz=bow(flat, p), groups=out, flat=flat)
    mesh.min_quality = float(np.min(quality))
    return mesh


def mass_kg(mesh: ShellMesh, thickness: dict[str, float], rho: float = 7.85e-9) -> dict:
    out = {}
    for name, tris in mesh.groups.items():
        a, b, c = (mesh.xyz[tris[:, k] - 1] for k in range(3))
        area = 0.5 * np.linalg.norm(np.cross(b - a, c - a), axis=1).sum()
        out[name] = float(area * thickness[name] * rho * 1000.0)
    out["total"] = float(sum(out.values()))
    return out


def bodies_for(mesh: ShellMesh, p: dict) -> list[RigidBody]:
    flat = mesh.flat
    ids = np.arange(1, mesh.n_nodes + 1)
    on_web = np.abs(flat[:, 2]) < 1e-6
    near_bolt = np.zeros(len(flat), dtype=bool)
    for cx, cy in bolt_centres(p):
        near_bolt |= np.hypot(flat[:, 0] - cx, flat[:, 1] - cy) <= p["washer"] / 2 + 1e-9
    joint = p["x_end"] - p["joint_strip"] - 1e-9
    ref = bow(np.array([[p["group_side"], p["group_up"], 0.0]]), p)[0]
    mount = {s: bow(np.array([[s * p["x_tube"], p["mount_height"], p["tube_offset"]]]), p)[0] for s in (-1, 1)}
    return [RigidBody("bracket", ids[on_web & near_bolt], tuple(ref)),
            RigidBody("mount_l", ids[flat[:, 0] <= -joint], tuple(mount[-1])),
            RigidBody("mount_r", ids[flat[:, 0] >= joint], tuple(mount[1]))]


def supports_for(kind: str, stiffness: tuple[float, float, float] | None = None):
    """Model-level supports. The bracket cannot pitch or yaw: the engine and gearbox hold it."""
    boundary = [("bracket", "rot", 1), ("bracket", "rot", 2)]
    springs = []
    if kind == "roller":          # statically determinate: the right mount is free along the bar
        boundary += [("mount_l", "ref", d) for d in (1, 2, 3)] + [("mount_r", "ref", d) for d in (2, 3)]
    elif kind == "pinned":
        boundary += [(m, "ref", d) for m in ("mount_l", "mount_r") for d in (1, 2, 3)]
    elif kind == "springs":
        springs = [(m, d, k) for m in ("mount_l", "mount_r") for d, k in zip((1, 2, 3), stiffness)]
    else:
        raise ValueError(kind)
    return boundary, springs


def station_table(p: dict) -> dict[str, float]:
    return {"pad_edge": p["pad_half_length"], "lean_start": p["lean_from"],
            "arm_mid": 0.5 * (p["lean_from"] + p["x_end"]), "arm_outer": p["x_end"] - 40.0}


def on_fold_line(x, y, zeta, p: dict, t: float, reach: float = FOLD_REACH):
    """Nodes within `reach` sheet thicknesses of a line where two pieces of sheet meet at an angle.

    Flat coordinates. Three families of lines: the folds between the web and the folded edges;
    the creases where the edge of the pad meets the edge of an arm (the outline turns there, so two
    flat pieces of the same folded edge meet; a rounded outline has no such crease); and, with a
    closed back, the joints between the folded edges and the back plate, where that plate exists.

    The reach is a distance across the line. In the web and in a back plate it is tested along y,
    and the outline slopes on the arms, so the band is taken wider by that slope everywhere: it
    is never narrower than the reach, and up to 0.6 % wider on the pad.
    """
    r = reach * t
    out = np.zeros(len(x), dtype=bool)
    for side in (-1, 1):
        pad = p["group_up"] + side * p["pad_height"] / 2
        slope = (side * p["tip_height"] / 2 - pad) / (p["x_end"] - p["pad_half_length"])
        near_edge = np.abs(y - edge_y(x, p, side)) <= r * math.hypot(1.0, slope)
        out |= near_edge & (zeta >= -r)
        if p.get("pad_blend", 0.0) <= 0:
            out |= near_edge & (np.abs(np.abs(x) - p["pad_half_length"]) <= r)
        if p["closed_back"]:
            out |= near_edge & (zeta <= -p["flange"] + r) & (np.abs(x) >= p["back_from"] - r)
    return out


def stress_report(frd: dict, p: dict, thickness: dict[str, float], strip: float = 4.0) -> list[dict]:
    """Per step: largest von Mises stress at named stations and in the field away from idealised joints."""
    flat = unbow(frd["xyz"], p)
    x, y, zeta = flat[:, 0], flat[:, 1], flat[:, 2]
    t = thickness["web"]
    near_bolt = np.zeros(len(x), dtype=bool)
    for cx, cy in bolt_centres(p):
        near_bolt |= np.hypot(x - cx, y - cy) <= p["washer"] / 2 + 2 * t
    near_bolt &= zeta >= -t         # a washer sits on the web: deeper down a folded edge nothing is under one
    joint = np.abs(x) >= p["x_end"] - p["joint_strip"] - 10.0
    junction = on_fold_line(x, y, zeta, p, t)
    admissible = ~(near_bolt | joint)
    # Nodes of a folded edge below the web. Off the folds they are the part of an edge a station can read.
    on_edge = (zeta < -t) & (np.minimum(np.abs(y - edge_y(x, p, -1)), np.abs(y - edge_y(x, p, 1))) <= t / 2 + 0.1)
    stations = station_table(p)
    out = []
    for step in frd["steps"]:
        if "STRESS" not in step:
            out.append({})
            continue
        vm = von_mises(step["STRESS"])
        ok = np.isfinite(vm)
        entry = {"stations": {}}
        for name, xs in stations.items():
            for sign, label in ((-1, "left"), (1, "right")):
                mask = ok & admissible & (np.abs(x - sign * xs) <= strip)
                smooth = mask & ~junction
                top = int(np.argmax(np.where(smooth, vm, -1.0))) if smooth.any() else None
                entry["stations"][f"{name}_{label}"] = {
                    "x_mm": sign * xs,
                    "von_mises_MPa": float(vm[mask].max()) if mask.any() else None,
                    "von_mises_off_fold_MPa": float(vm[top]) if top is not None else None,
                    "off_fold_at_flat_mm": [round(float(v), 1) for v in flat[top]] if top is not None else None,
                    "nodes": int(mask.sum()), "nodes_off_fold": int(smooth.sum()),
                    "nodes_off_fold_on_edges": int((smooth & on_edge).sum())}
        field = ok & admissible
        peak = int(np.argmax(np.where(field, vm, -1.0)))
        entry["field_peak"] = {"von_mises_MPa": float(vm[peak]), "at_flat_mm": [float(v) for v in flat[peak]],
                               "on_fold_line": bool(junction[peak])}
        smooth = field & ~junction
        peak2 = int(np.argmax(np.where(smooth, vm, -1.0)))
        entry["field_peak_off_fold"] = {"von_mises_MPa": float(vm[peak2]), "at_flat_mm": [float(v) for v in flat[peak2]]}
        entry["overall_peak_MPa"] = float(vm[ok].max())
        out.append(entry)
    return out


def run(p: dict, size: float, support: str, work: Path, stiffness=None, keep_fields: bool = True,
        buckle: int = 0, frequency: int = 0) -> dict:
    work.mkdir(parents=True, exist_ok=True)
    mesh = build_mesh(p, size)
    thickness = {"web": p["t"], "flange": p["t"], "back": p["back_t"]}
    bodies = bodies_for(mesh, p)
    boundary, springs = supports_for(support, stiffness)
    deck = work / "carrier.inp"
    write_deck(deck, mesh, thickness, bodies, UNIT_STEPS, springs=springs, boundary=boundary,
               buckle=buckle, frequency=frequency)
    solve = run_ccx(deck)
    results = ref_results(read_dat(deck.with_suffix(".dat")), bodies, len(UNIT_STEPS))
    frd = read_frd(deck.with_suffix(".frd"))
    stresses = stress_report(frd, p, thickness)
    report = {"size_mm": size, "support": support, "spring_N_per_mm": stiffness, "nodes": mesh.n_nodes,
              "elements": mesh.n_elements, "expanded_nodes": int(len(frd["ids"])),
              "min_element_quality_sicn": mesh.min_quality, "mass_kg": mass_kg(mesh, thickness),
              "rigid_nodes": {b.name: int(len(b.nodes)) for b in bodies}, "solve": solve, "cases": {}}
    origin = bodies[0].ref_xyz
    for i, step in enumerate(UNIT_STEPS):
        res = results[i]
        if springs:
            # At a sprung node CalculiX prints the force in the spring, not a reaction. The reaction of
            # the support on the model is stiffness times travel, reversed; the printed value is kept.
            for body in {name for name, _, _ in springs}:
                res[body]["spring_force_printed_N"] = list(res[body]["rf_N"])
                res[body]["rf_N"] = list(res[body]["rf_N"])
            for body, dof, k in springs:
                res[body]["rf_N"][dof - 1] = -k * res[body]["u_mm"][dof - 1]
        kind, dof, value = step.cloads[0][1], step.cloads[0][2], step.cloads[0][3]
        moved = res["bracket"]["u_mm" if kind == "ref" else "rot_rad"][dof - 1]
        report["cases"][step.name] = {
            "load": {"kind": "force_N" if kind == "ref" else "moment_Nmm", "dof": dof, "value": value},
            "bracket_u_mm": res["bracket"]["u_mm"], "bracket_rot_rad": res["bracket"]["rot_rad"],
            "bracket_holding_moment_Nmm": res["bracket"]["rm_Nmm"],
            "mount_l": res["mount_l"], "mount_r": res["mount_r"],
            "compliance": moved / value,            # mm/N for forces, rad/(N.mm) for the moment
            "equilibrium": equilibrium(step, res, bodies, origin),
            "stress": stresses[i],
        }
    if keep_fields:
        np.savez_compressed(work / "fields.npz", xyz=frd["xyz"],
                            **{f"S_{s.name}": frd["steps"][i]["STRESS"] for i, s in enumerate(UNIT_STEPS)},
                            **{f"U_{s.name}": frd["steps"][i]["DISP"] for i, s in enumerate(UNIT_STEPS)})
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--work", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--size", type=float, default=6.0)
    parser.add_argument("--support", default="roller", choices=["roller", "pinned", "springs"])
    parser.add_argument("--stiffness", type=float, nargs=3)
    parser.add_argument("--set", nargs="*", default=[], help="name=value overrides of interface or design values")
    args = parser.parse_args()
    changes = {}
    for item in args.set:
        key, value = item.split("=", 1)
        changes[key] = json.loads(value)
    p = parameters(**changes)
    report = {"schema": "993-eng-carrier-shell-run/1", "solver": f"CalculiX {ccx_version()}",
              "mesher": f"Gmsh {gmsh.__version__}", "parameters": p,
              "run": run(p, args.size, args.support, args.work, tuple(args.stiffness) if args.stiffness else None)}
    args.output.write_text(json.dumps(report, indent=1) + "\n")
    r = report["run"]
    print(f"nodes {r['nodes']} expanded {r['expanded_nodes']} mass {r['mass_kg']['total']:.3f} kg wall {r['solve']['wall_s']} s")
    for name, case in r["cases"].items():
        st = case["stress"]
        mid = max(st["stations"]["arm_mid_left"]["von_mises_MPa"], st["stations"]["arm_mid_right"]["von_mises_MPa"])
        print(f"{name}: compliance {case['compliance']:.4e} u={np.round(case['bracket_u_mm'], 4).tolist()} "
              f"Ry L/R {case['mount_l']['rf_N'][1]:.1f}/{case['mount_r']['rf_N'][1]:.1f} "
              f"eq {case['equilibrium']['relative_force']:.1e}/{case['equilibrium']['relative_moment']:.1e} "
              f"arm_mid {mid:.1f} MPa field {st['field_peak_off_fold']['von_mises_MPa']:.1f} MPa "
              f"at {np.round(st['field_peak_off_fold']['at_flat_mm'], 1).tolist()}")


if __name__ == "__main__":
    main()
