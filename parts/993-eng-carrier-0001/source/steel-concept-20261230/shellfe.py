#!/usr/bin/env python3
"""CalculiX S6 shell decks, runs and result readers for the carrier concept study.

Linear statics only. A run answers a stated load on a stated idealisation; it says
nothing about fit, strength in service, fatigue life or safety.
"""
from __future__ import annotations

import hashlib
import os
import re
import shutil
import subprocess
import time
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

STEEL = {"E_MPa": 210000.0, "nu": 0.3, "rho_t_mm3": 7.85e-9}


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


@dataclass
class ShellMesh:
    """Second-order triangles. Node ids are 1..n in the order of `xyz`."""

    xyz: np.ndarray                               # (n, 3) mm
    groups: dict[str, np.ndarray]                 # name -> (m, 6) node ids, S6 order
    flat: np.ndarray | None = None                # (n, 3) coordinates before the bow, if any

    @property
    def n_nodes(self) -> int:
        return int(self.xyz.shape[0])

    @property
    def n_elements(self) -> int:
        return int(sum(len(v) for v in self.groups.values()))


@dataclass
class RigidBody:
    name: str
    nodes: np.ndarray            # node ids tied to the body
    ref_xyz: tuple[float, float, float]
    ref_node: int = 0            # filled by the deck writer
    rot_node: int = 0


@dataclass
class Step:
    name: str
    cloads: list[tuple[str, str, int, float]]            # (body name, "ref" | "rot", dof 1..3, value)


def write_deck(path: Path, mesh: ShellMesh, thickness: dict[str, float], bodies: list[RigidBody],
               steps: list[Step], springs: list[tuple[str, int, float]] | None = None,
               material: dict | None = None, clamp_nodes: np.ndarray | None = None,
               boundary: list[tuple[str, str, int]] | None = None,
               buckle: int = 0, frequency: int = 0, stress_output: bool = True) -> dict:
    """Write one deck with one *STATIC step per load case.

    Supports are model data and stay the same in every step: `boundary` fixes (body, "ref" | "rot", dof).
    Changing supports between steps with OP=NEW crashed ccx 2.24 on a shell model with knots, so a
    different support set means a different deck.
    """
    material = material or STEEL
    lines: list[str] = ["*HEADING", "993 Turbo carrier concept study - shell model (S6)"]
    lines.append("*NODE, NSET=NALL")
    for i, (x, y, z) in enumerate(mesh.xyz, start=1):
        lines.append(f"{i}, {x:.9g}, {y:.9g}, {z:.9g}")
    next_node = mesh.n_nodes + 1
    for body in bodies:
        body.ref_node, body.rot_node = next_node, next_node + 1
        next_node += 2
        x, y, z = body.ref_xyz
        lines.append(f"{body.ref_node}, {x:.9g}, {y:.9g}, {z:.9g}")
        lines.append(f"{body.rot_node}, {x:.9g}, {y:.9g}, {z:.9g}")
    element = 1
    for name, tris in mesh.groups.items():
        lines.append(f"*ELEMENT, TYPE=S6, ELSET=E{name.upper()}")
        for row in tris:
            lines.append(f"{element}, " + ", ".join(str(int(v)) for v in row))
            element += 1
    lines += ["*MATERIAL, NAME=MAT", "*ELASTIC", f"{material['E_MPa']:.9g}, {material['nu']:.9g}",
              "*DENSITY", f"{material['rho_t_mm3']:.9g}"]
    for name in mesh.groups:
        lines += [f"*SHELL SECTION, ELSET=E{name.upper()}, MATERIAL=MAT", f"{thickness[name]:.9g}"]
    for body in bodies:
        lines.append(f"*NSET, NSET=N{body.name.upper()}")
        ids = [str(int(v)) for v in body.nodes]
        lines += [", ".join(ids[i:i + 12]) for i in range(0, len(ids), 12)]
        lines.append(f"*RIGID BODY, NSET=N{body.name.upper()}, REF NODE={body.ref_node}, ROT NODE={body.rot_node}")
    refs = [str(b.ref_node) for b in bodies] + [str(b.rot_node) for b in bodies]
    lines += ["*NSET, NSET=NREFS", ", ".join(refs)]
    by_name = {b.name: b for b in bodies}
    spring_element = element
    for k, (body_name, dof, stiffness) in enumerate(springs or []):
        node = by_name[body_name].ref_node
        # The constant must be written as a real number: CalculiX 2.24 takes a line without a
        # decimal point for another line of degrees of freedom and stops with "card without data".
        lines += [f"*ELEMENT, TYPE=SPRING1, ELSET=ESPR{k}", f"{spring_element}, {node}",
                  f"*SPRING, ELSET=ESPR{k}", f"{dof}", repr(float(stiffness))]
        spring_element += 1
    if clamp_nodes is not None and len(clamp_nodes):
        lines.append("*NSET, NSET=NCLAMP")
        ids = [str(int(v)) for v in clamp_nodes]
        lines += [", ".join(ids[i:i + 12]) for i in range(0, len(ids), 12)]
    if (clamp_nodes is not None and len(clamp_nodes)) or boundary:
        lines.append("*BOUNDARY")
        if clamp_nodes is not None and len(clamp_nodes):
            lines.append("NCLAMP, 1, 6, 0.")
        for body_name, kind, dof in boundary or []:
            body = by_name[body_name]
            node = body.ref_node if kind == "ref" else body.rot_node
            lines.append(f"{node}, {dof}, {dof}, 0.")
    for step in steps:
        lines += ["*STEP", "*STATIC"]
        lines.append("*CLOAD, OP=NEW")
        for body_name, kind, dof, value in step.cloads:
            body = by_name[body_name]
            node = body.ref_node if kind == "ref" else body.rot_node
            lines.append(f"{node}, {dof}, {value:.9g}")
        lines += ["*NODE PRINT, NSET=NREFS", "U", "*NODE PRINT, NSET=NREFS", "RF"]
        lines += ["*NODE FILE, OUTPUT=3D", "U"]
        if stress_output:
            lines += ["*EL FILE, OUTPUT=3D", "S"]
        lines.append("*END STEP")
    if buckle:
        lines += ["*STEP", "*BUCKLE", f"{buckle}", "*NODE FILE, OUTPUT=3D", "U", "*END STEP"]
    if frequency:
        lines += ["*STEP", "*FREQUENCY", f"{frequency}", "*NODE FILE, OUTPUT=3D", "U", "*END STEP"]
    Path(path).write_text("\n".join(lines) + "\n", encoding="ascii")
    return {"nodes": mesh.n_nodes, "elements": mesh.n_elements, "steps": [s.name for s in steps]}


def ccx_binary() -> str:
    found = os.environ.get("CCX") or shutil.which("ccx") or str(Path.home() / "carrier-env/bin/ccx")
    if not Path(found).exists():
        raise FileNotFoundError("ccx not found; set CCX")
    return found


def ccx_version(binary: str | None = None) -> str:
    out = subprocess.run([binary or ccx_binary(), "-v"], capture_output=True, text=True).stdout
    match = re.search(r"Version\s+([0-9.]+)", out)
    return match.group(1) if match else "unknown"


def run_ccx(deck: Path, timeout_s: int = 3600, memory_kb: int = 16_000_000) -> dict:
    """One solver thread (multi-threaded SPOOLES has returned wrong solves; docs/AGENT_TOOL_GUIDE.md)."""
    deck = Path(deck)
    memory_kb = int(os.environ.get("CCX_MEMORY_KB", memory_kb))     # address-space cap of the solver
    env = dict(os.environ, OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1", MKL_NUM_THREADS="1",
               CCX_NPROC_EQUATION_SOLVER="1", CCX_NPROC_STIFFNESS="1", CCX_NPROC_RESULTS="1")
    command = f"ulimit -v {memory_kb}; exec '{ccx_binary()}' -i '{deck.stem}'"
    start = time.time()
    done = subprocess.run(["bash", "-c", command], cwd=deck.parent, env=env, capture_output=True, text=True,
                          timeout=timeout_s)
    wall = time.time() - start
    (deck.parent / f"{deck.stem}.log").write_text(done.stdout + done.stderr)
    finished = "Job finished" in done.stdout
    if done.returncode or not finished:
        raise RuntimeError(f"ccx failed for {deck} (exit {done.returncode}); see {deck.stem}.log")
    return {"wall_s": round(wall, 2), "deck_sha256": sha256(deck)}


_FLOAT = re.compile(r"[-+]?\d+\.\d+(?:[EeDd][-+]?\d+)?")


def read_dat(path: Path) -> list[dict]:
    """Blocks of *NODE PRINT output: one dict per block with kind ('U' | 'RF'), time and {node: [3 values]}."""
    blocks: list[dict] = []
    current = None
    for raw in Path(path).read_text().splitlines():
        line = raw.strip()
        lower = line.lower()
        if lower.startswith("displacements") or lower.startswith("forces"):
            kind = "U" if lower.startswith("displacements") else "RF"
            time_value = float(lower.split("time")[-1].strip().replace("d", "e")) if "time" in lower else None
            current = {"kind": kind, "time": time_value, "values": {}}
            blocks.append(current)
        elif line and current is not None:
            words = line.split()
            if words[0].isdigit() and len(words) >= 4:
                current["values"][int(words[0])] = [float(w.replace("D", "E").replace("d", "e")) for w in words[1:4]]
            elif not words[0].isdigit():
                current = None
    return blocks


def read_frd(path: Path) -> dict:
    """Nodes and per-step result blocks of an OUTPUT=3D .frd file.

    Returns {"ids": (n,), "xyz": (n, 3), "steps": [{"DISP": (n, 3), "STRESS": (n, 6)}, ...]}.
    Blocks are grouped into steps in file order; a new DISP block starts a new step.
    """
    ids: list[int] = []
    xyz: list[list[float]] = []
    steps: list[dict] = []
    block = None
    name = None
    ncomp = 0
    rows: dict[int, list[float]] = {}

    def flush():
        nonlocal rows, name
        if name is None:
            return
        if name == "DISP" or not steps:
            steps.append({})
        steps[-1][name] = rows
        rows, name = {}, None

    with Path(path).open() as stream:
        for line in stream:
            head = line[:6]
            if head.startswith("    2C"):
                block = "nodes"
            elif head.startswith("    3C"):
                block = "elements"
            elif line.startswith(" -4"):
                words = line.split()
                name, ncomp, block, rows = words[1], int(words[2]), "result", {}
                if name == "DISP":
                    ncomp = 3
                elif name == "STRESS":
                    ncomp = 6
                else:
                    ncomp = min(ncomp, 6)
            elif line.startswith(" -3"):
                if block == "result":
                    flush()
                block = None
            elif line.startswith(" -1"):
                if block == "nodes":
                    ids.append(int(line[3:13]))
                    xyz.append([float(line[13 + 12 * k:25 + 12 * k]) for k in range(3)])
                elif block == "result":
                    rows[int(line[3:13])] = [float(line[13 + 12 * k:25 + 12 * k]) for k in range(ncomp)]
    ids_array = np.array(ids, dtype=np.int64)
    order = {node: i for i, node in enumerate(ids)}
    out_steps = []
    for step in steps:
        entry = {}
        for key, values in step.items():
            width = len(next(iter(values.values()))) if values else 0
            array = np.full((len(ids), width), np.nan)
            for node, row in values.items():
                if node in order:
                    array[order[node]] = row
            entry[key] = array
        out_steps.append(entry)
    return {"ids": ids_array, "xyz": np.array(xyz), "steps": out_steps}


def von_mises(stress: np.ndarray) -> np.ndarray:
    """Columns: SXX, SYY, SZZ, SXY, SYZ, SZX."""
    sxx, syy, szz, sxy, syz, szx = (stress[:, k] for k in range(6))
    return np.sqrt(0.5 * ((sxx - syy) ** 2 + (syy - szz) ** 2 + (szz - sxx) ** 2)
                   + 3.0 * (sxy ** 2 + syz ** 2 + szx ** 2))


def principal_max_abs(stress: np.ndarray) -> np.ndarray:
    """Largest principal stress by magnitude, signed, per node."""
    tensors = np.zeros((len(stress), 3, 3))
    tensors[:, 0, 0], tensors[:, 1, 1], tensors[:, 2, 2] = stress[:, 0], stress[:, 1], stress[:, 2]
    tensors[:, 0, 1] = tensors[:, 1, 0] = stress[:, 3]
    tensors[:, 1, 2] = tensors[:, 2, 1] = stress[:, 4]
    tensors[:, 0, 2] = tensors[:, 2, 0] = stress[:, 5]
    good = np.isfinite(tensors).all(axis=(1, 2))
    out = np.full(len(stress), np.nan)
    values = np.linalg.eigvalsh(tensors[good])
    pick = np.where(np.abs(values[:, 0]) > np.abs(values[:, 2]), values[:, 0], values[:, 2])
    out[good] = pick
    return out


def ref_results(dat_blocks: list[dict], bodies: list[RigidBody], n_steps: int) -> list[dict]:
    """Per step: displacement and rotation of every body, reaction force and moment at its nodes."""
    u_blocks = [b for b in dat_blocks if b["kind"] == "U"]
    rf_blocks = [b for b in dat_blocks if b["kind"] == "RF"]
    if len(u_blocks) < n_steps or len(rf_blocks) < n_steps:
        raise ValueError("fewer printed blocks than steps")
    out = []
    for i in range(n_steps):
        entry = {}
        for body in bodies:
            entry[body.name] = {
                "u_mm": u_blocks[i]["values"].get(body.ref_node, [0.0, 0.0, 0.0]),
                "rot_rad": u_blocks[i]["values"].get(body.rot_node, [0.0, 0.0, 0.0]),
                "rf_N": rf_blocks[i]["values"].get(body.ref_node, [0.0, 0.0, 0.0]),
                "rm_Nmm": rf_blocks[i]["values"].get(body.rot_node, [0.0, 0.0, 0.0]),
            }
        out.append(entry)
    return out


def equilibrium(step: Step, results: dict, bodies: list[RigidBody], origin=(0.0, 0.0, 0.0)) -> dict:
    """Sum of the printed nodal forces and moments over all reference nodes, about `origin`.

    CalculiX prints the applied load at a loaded node and the reaction at a supported one, so the
    sum itself is the residual. At a sprung node it prints the force in the spring instead: the
    caller puts the reaction of the spring on the model in `rf_N` before calling.
    """
    origin = np.array(origin, dtype=float)
    force = np.zeros(3)
    moment = np.zeros(3)
    scale_f = sum(abs(v) for _, kind, _, v in step.cloads if kind == "ref")
    scale_m = sum(abs(v) for _, kind, _, v in step.cloads if kind == "rot")
    lever = max(np.linalg.norm(np.array(b.ref_xyz) - origin) for b in bodies)
    for body in bodies:
        r = results[body.name]
        rf = np.array(r["rf_N"])
        force += rf
        moment += np.cross(np.array(body.ref_xyz) - origin, rf) + np.array(r["rm_Nmm"])
    scale_f = max(scale_f, scale_m / max(lever, 1.0), 1e-9)
    scale_m = max(scale_m, scale_f * max(lever, 1.0))
    return {"force_residual_N": force.tolist(), "moment_residual_Nmm": moment.tolist(),
            "relative_force": float(np.linalg.norm(force) / scale_f),
            "relative_moment": float(np.linalg.norm(moment) / scale_m)}