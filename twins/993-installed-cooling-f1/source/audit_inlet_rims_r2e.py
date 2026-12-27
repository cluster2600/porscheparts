"""Locate rejected R2e cells sharing an inlet rim edge (#452). Read-only."""
import argparse
import hashlib
import json
import math
import re
import runpy
from pathlib import Path

STUDY = Path(__file__).resolve().parents[1]
RESULTS = STUDY / "results/cfd/r2e-admission-20261220"
RECEIPTS = {
    1: "6512978be9b07b9adc533a329b4c8856427b11f86cd4d80b84031a425025f5cf",
    2: "5efb90e1dc6d854b8384ec90681a3dc66af3e3aa7a1d80b98c3c607932c40e86",
    3: "f1386f2fec491f64e57d3ed4978d99b6f6e113029539867bc45d9899fa3ee098",
}


def edges(face):
    return {tuple(sorted(pair)) for pair in zip(face, face[1:] + face[:1])}


def classify(faces, points_mm, patches, owner, neighbour, failed, geometry):
    def patch_edges(name):
        return {edge for index in patches[name] for edge in edges(faces[index])}

    # Connectivity decides contact. Radius only distinguishes the two loops.
    rim = patch_edges("inlet") & patch_edges("walls")
    inner = geometry["alternator_radius_mm"]
    outer = geometry["fan_radius_mm"] + geometry["tip_gap_mm"]
    max_error = 0.0
    labels = {}
    for edge in rim:
        for point in edge:
            x, y, z = points_mm[point]
            radius = math.hypot(x, z - geometry["fan_centre_z_mm"])
            name = "inner" if radius < (inner + outer) / 2 else "outer"
            offset = radius - (inner if name == "inner" else outer)
            max_error = max(max_error, math.hypot(offset, y - geometry["fan_rear_y_mm"]))
            if labels.setdefault(edge, name) != name:
                raise ValueError("Rim edge crosses between loops")
    if set(labels.values()) != {"inner", "outer"}:
        raise ValueError("Expected both inlet rims")

    hits = {"inner": set(), "outer": set()}
    for addressing in (owner, neighbour):
        for index, cell in enumerate(addressing):
            if cell in failed:
                for edge in edges(faces[index]) & rim:
                    hits[labels[edge]].add(cell)
    return {"inner": sorted(hits["inner"]), "outer": sorted(hits["outer"]),
            "off_rim_count": len(failed - hits["inner"] - hits["outer"]),
            "max_rim_error_mm": max_error}


def checked_inputs(mesh, trial, extra_files):
    raw = (RESULTS / f"mesh-{trial}.json").read_bytes()
    if hashlib.sha256(raw).hexdigest() != RECEIPTS[trial]:
        raise ValueError("Changed R2e mesh receipt")
    receipt = json.loads(raw)
    for name in ("boundary", "owner", "neighbour", "faces", "points", "sets/concaveCells", *extra_files):
        if hashlib.sha256((mesh / name).read_bytes()).hexdigest() != receipt["mesh_sha256"][name]:
            raise ValueError(f"Trial {trial} digest mismatch for {name}")

    r2e = runpy.run_path(str(STUDY / "source/audit_mesh_admission_r2e.py"))
    card = (STUDY / "study-r2e.json").read_bytes()
    if hashlib.sha256(card).hexdigest() != r2e["CARD_SHA256"]:
        raise ValueError("Changed R2e study card")
    return r2e["R2"].load_base(), receipt, json.loads(card)["geometry"]


def audit(mesh, trial):
    face_sets = ("sets/concaveFaces", "sets/warpedFaces")
    reader, receipt, geometry = checked_inputs(mesh, trial, face_sets)
    patches = {}
    pattern = r"\b(inlet|walls)\s*\{[^}]*?nFaces\s+(\d+);\s*startFace\s+(\d+);"
    for name, count, start in re.findall(pattern, (mesh / "boundary").read_text()):
        patches[name] = range(int(start), int(start) + int(count))
    failed = set(reader.read_label_list(mesh / "sets/concaveCells"))
    if len(failed) != receipt["extended"]["concave_cells"]:
        raise ValueError("Unexpected concave cell count")
    owner = reader.read_label_list(mesh / "owner")
    neighbour = reader.read_label_list(mesh / "neighbour")
    result = classify(reader.read_faces(mesh / "faces"), reader.read_vectors(mesh / "points") * 1000,
                      patches, owner, neighbour, failed, geometry)
    result["concave_cells_with_face_in_set"] = {}
    for name in face_sets:
        indices = reader.read_label_list(mesh / name)
        adjacent = {side[i] for side in (owner, neighbour) for i in indices if i < len(side)}
        result["concave_cells_with_face_in_set"][name] = len(failed & adjacent)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path, help="Retained directory containing mesh-1, mesh-2 and mesh-3")
    args = parser.parse_args()
    print(json.dumps({i: audit(args.root / f"mesh-{i}/after/constant/polyMesh", i) for i in RECEIPTS}, indent=2))
