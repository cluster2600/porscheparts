"""Reintegrate the 0.75 to 0.375 mm correction by region, directly from saved fields.

    python -B regions.py REFINED_FOLDER THIRD_FOLDER NEW_JSON

No solver or cached prolongation is used. All energy shares refer to the measured
change between these grids. They do not estimate error relative to an exact field.
"""

import argparse
import json
from pathlib import Path

import hexa as h
import nested
import numpy as np
from hexa import CASES, CORNERS, require, sha

EDGES = (0, 65, 105, 240, 268, 300)
PITCH = 0.375


def mesh_keys(xyz, cells, scale):
    """Integer lower corners, validated against the ordered physical nodes."""
    low = np.rint(xyz[cells[:, 0]] / scale).astype(np.int32)
    for j, offset in enumerate(CORNERS):
        require(
            np.array_equal(xyz[cells[:, j]], (low + offset) * scale),
            "Malformed Cartesian brick",
        )
    return low


def partition(parent, fine):
    """Index all children by their exact parent and octant, including X<0."""
    origin = parent.min(0)
    shape = parent.max(0) - origin + 1
    index = np.full(shape, -1, np.int32)
    index[tuple((parent - origin).T)] = np.arange(len(parent))
    require(
        (index >= 0).sum() == len(parent) and len(fine) == 8 * len(parent),
        "Invalid parent count",
    )
    key = fine // 2 - origin
    require(np.all(key >= 0) and np.all(key < shape), "Invalid child")
    where = index[tuple(key.T)]
    require(where.min() >= 0, "Child outside material")
    result = np.full((len(parent), 8), -1, np.int32)
    result[where, (fine % 2) @ np.array([4, 2, 1])] = np.arange(len(fine))
    require(result.min() >= 0, "Incomplete child partition")
    return result


def correction(parent, fine, children, coarse_u, fine_u, stiffness):
    """Evaluate ½dᵀKd on each fine brick. d is relative to its Q1 parent field."""
    energy = np.empty(len(fine))
    for octant, offset in enumerate(CORNERS):
        point = (CORNERS + offset) / 2
        basis = np.where(
            CORNERS[None, :, :], point[:, None, :], 1 - point[:, None, :]
        ).prod(2)
        for i in range(0, len(parent), 32768):
            ids = children[i : i + 32768, octant]
            interpolated = basis @ coarse_u[parent[i : i + 32768]]
            d = (fine_u[fine[ids]] - interpolated).reshape(-1, 24)
            energy[ids] = 0.5 * np.einsum("ij,ij->i", d @ stiffness, d)
    require(
        energy.min() > -1e-8 and np.isfinite(energy).all(), "Invalid element energy"
    )
    return energy


def regions(energy, points):
    total = float(energy.sum())
    require(total > 0, "Empty correction")
    fractions = np.histogram(abs(points[:, 0]), bins=EDGES, weights=energy)[0] / total
    require(abs(fractions.sum() - 1) < 1e-10, "Unassigned span")
    boxes = np.floor(points / 6).astype(np.int32)
    origin = boxes.min(0)
    key = np.ravel_multi_index((boxes - origin).T, boxes.max(0) - origin + 1)
    values = np.bincount(key, weights=energy) / total
    largest = np.argsort(values)[-4:][::-1]
    corners = np.column_stack(np.unravel_index(largest, boxes.max(0) - origin + 1))
    return {
        "increment_strain_energy_Nmm": total,
        "fractions": fractions.tolist(),
        "largest_6mm_cubes": [
            {"lower_mm": p.tolist(), "fraction": float(w)}
            for p, w in zip(6 * (corners + origin), values[largest], strict=True)
        ],
    }


def cost(root_cells, root_nodes, mid_nodes, fine_nodes):
    """For q subdivisions, node count = V+(q−1)E+(q−1)²F+(q−1)³C."""
    edges_faces = mid_nodes - root_nodes - root_cells
    numerator = fine_nodes - root_nodes - 27 * root_cells - 3 * edges_faces
    require(
        numerator % 6 == 0 and 0 < numerator // 6 <= edges_faces,
        "Inconsistent Q1 counts",
    )
    faces = numerator // 6
    return root_nodes + 7 * (edges_faces - faces) + 49 * faces + 343 * root_cells


def run(mid, third):
    prior = json.loads((mid / "result.json").read_text())
    data = json.loads((third / "result.json").read_text())
    variant = data.get("variant", "reference")
    surface = nested.checked_surface(variant)
    older = mid / "fields-0.75.npz"
    newer = third / "fields-0.375.npz"
    require(
        sha(mid / "result.json") == data["coarse_results_sha256"]
        and sha(older) == data["coarse_fields_sha256"] == prior["fields_sha256"]
        and sha(newer) == data["fields_sha256"]
        and prior.get("variant", "reference") == variant
        and prior["retained_stl_sha256"] == data["retained_stl_sha256"] == surface
        and prior["refined_grid_mm"] == data["source_grid_mm"] == 0.75
        and data["refined_grid_mm"] == PITCH
        and sha(Path(h.__file__)) == data["sources"]["hexa.py"]
        and sha(h.STUDY) == h.STUDY_SHA,
        "Changed input or interval",
    )
    material = json.loads(h.STUDY.read_text())["material"]
    K = h.brick(PITCH, material["E_MPa"], material["nu"])[0]
    result = {
        "scope": "Element strain energy of the nested 0.75 to 0.375 mm displacement change. Bin by brick centroid. Combine both arms by absolute X.",
        "variant": variant,
        "source_sha256": sha(third / "result.json"),
        "script_sha256": sha(Path(__file__)),
        "abs_X_edges_mm": EDGES,
        "cases": {},
    }
    with np.load(older) as a, np.load(newer) as b:
        ca, cb = a["cells"], b["cells"]
        child = mesh_keys(b["xyz_mm"], cb, PITCH)
        parent = mesh_keys(a["xyz_mm"], ca, 2 * PITCH)
        ids = partition(parent, child)
        points = (child + 0.5) * PITCH
        for name in CASES:
            key = name + "_u_mm"
            distribution = regions(correction(ca, cb, ids, a[key], b[key], K), points)
            reference = data["cases"][name]["increment_strain_energy_Nmm"]
            error = abs(distribution["increment_strain_energy_Nmm"] / reference - 1)
            require(error < 1e-8, "Mismatch with Gauss integration")
            distribution["relative_error_vs_gauss"] = error
            result["cases"][name] = distribution
        # Count the original nodes through exact lattice coordinates, keeping
        # coincident but disconnected octants as separate unknowns.
        original = np.all(a["xyz_mm"] % 1.5 == 0, axis=1)
        root_nodes = int(original.sum())
        roots_fixed = int((original & a["fixed"]).sum())
        root_cells = prior["coarse_cells"]
        nodes = cost(root_cells, root_nodes, prior["nodes"], data["nodes"])
        fixed = cost(0, roots_fixed, prior["fixed_nodes"], data["fixed_nodes"])
        dofs = 3 * (nodes - fixed)
        result["uniform_0.1875_mm_estimate"] = {
            "solved": False,
            "cells": root_cells * 512,
            "nodes": nodes,
            "free_dofs": dofs,
            "nine_free_fp64_vectors_GiB": 9 * dofs * 8 / 2**30,
        }
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("middle", "third", "output"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    report = run(args.middle, args.third)
    with args.output.open("x") as stream:
        stream.write(json.dumps(report, indent=2, allow_nan=False) + "\n")
