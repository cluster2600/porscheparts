"""Replay the v2406 concave-cell check on the three pinned R2e meshes (#452)."""
import argparse
import json
from pathlib import Path
import runpy

import numpy as np

RIMS = runpy.run_path(str(Path(__file__).with_name("audit_inlet_rims_r2e.py")))
PLANAR_COS = 1e-6  # OpenCFD v2406 primitiveMesh::planarCosAngle_


def geometry(points, faces):
    """Outward from owner. Fan triangles weight the polygon centre by unsigned area."""
    centres = np.empty((len(faces), 3))
    normals = np.empty_like(centres)
    widths = np.array(list(map(len, faces)))
    for width in np.unique(widths):
        indices = np.flatnonzero(widths == width)
        for start in range(0, len(indices), 32000):
            ids = indices[start:start + 32000]
            a = points[[faces[i] for i in ids]]
            b = np.roll(a, -1, axis=1)
            mean = a.mean(axis=1, keepdims=True)
            cross = np.cross(b - a, mean - a)
            normals[ids] = cross.sum(axis=1)
            if width == 3:
                centres[ids] = mean[:, 0]
            else:
                area = np.linalg.norm(cross, axis=2, keepdims=True)
                centres[ids] = ((a + b + mean) * area).sum(axis=1) / (3 * area.sum(axis=1))
    norms = np.linalg.norm(normals, axis=1)
    if not (norms > 0).all() or not np.isfinite(centres).all():
        raise ValueError("Invalid face geometry")
    return centres, normals / norms[:, None]


def violations(points, faces, owner, neighbour):
    """Compare every pair in both directions, including the neighbour side of internal faces."""
    centres, normals = geometry(points, faces)
    cells = np.concatenate((owner, neighbour))
    face_ids = np.concatenate((np.arange(len(owner)), np.arange(len(neighbour))))
    ordered = face_ids[np.argsort(cells, kind="stable")]
    counts = np.bincount(cells)
    starts = counts.cumsum() - counts
    pairs = []
    total = 0
    for count in np.unique(counts):
        group = np.flatnonzero(counts == count)
        i, j = np.where(~np.eye(count, dtype=bool))
        # Bound memory for the 285,236-cell mesh.
        for start in range(0, len(group), 5000):
            ids = group[start:start + 5000]
            labels = ordered[starts[ids, None] + np.arange(count)]
            outward = normals[labels] * np.where(owner[labels] == ids[:, None], 1, -1)[:, :, None]
            delta = centres[labels[:, j]] - centres[labels[:, i]]
            projection = (delta * outward[:, i]).sum(axis=2)
            distance = np.linalg.norm(delta, axis=2)
            if not (distance > 0).all():
                raise ValueError("Coincident or invalid face centres")
            dot = projection / distance
            total += dot.size
            for row, k in zip(*np.where(dot > -PLANAR_COS)):
                pairs.append((int(ids[row]), int(labels[row, i[k]]), int(labels[row, j[k]]),
                              float(dot[row, k]), float(projection[row, k]) * 1000))
    return total, sorted(pairs)


def groups(pairs, native):
    failed = {cell for cell, *_ in pairs}
    if failed != native:
        raise ValueError("Replayed failures disagree with native concaveCells")
    # Diagnostic split only. Both groups fail the same native check.
    beyond = {cell for cell, _, _, dot, _ in pairs if dot > PLANAR_COS}
    return failed - beyond, beyond


def audit(mesh, trial):
    reader, receipt, _ = RIMS["checked_inputs"](mesh, trial, ("cellLevel",))
    owner = np.array(reader.read_label_list(mesh / "owner"))
    neighbour = np.array(reader.read_label_list(mesh / "neighbour"))
    count = receipt["extended"]["cells"]
    if max(owner.max(), neighbour.max()) + 1 != count:
        raise ValueError("Unexpected cell count")
    total, pairs = violations(reader.read_vectors(mesh / "points"), reader.read_faces(mesh / "faces"),
                              owner, neighbour)
    native = set(reader.read_label_list(mesh / "sets/concaveCells"))
    near, beyond = groups(pairs, native)
    coarse = set()
    if trial == 2:
        level = np.array(reader.read_label_list(mesh / "cellLevel"))
        if np.bincount(level).tolist() != receipt["cells_per_level"]:
            raise ValueError("Unexpected refinement levels")
        left = owner[:len(neighbour)]
        coarse = set(left[level[left] < level[neighbour]]) | set(neighbour[level[left] > level[neighbour]])
    elif f"{count}{{0}}" not in (mesh / "cellLevel").read_text().splitlines():
        raise ValueError("Expected a uniform level-zero mesh")
    result = dict(cells=count, comparisons=total, violations=len(pairs), near_planar=len(near),
                  beyond_band=len(beyond), coarse_transition_near=len(near & coarse),
                  coarse_transition_beyond=len(beyond & coarse))
    if trial == 3:
        result["directed_pairs"] = [[c, i, j, round(dot, 9), round(mm, 6)] for c, i, j, dot, mm in pairs]
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path, help="Retained directory containing mesh-1, mesh-2 and mesh-3")
    args = parser.parse_args()
    print(json.dumps({i: audit(args.root / f"mesh-{i}/after/constant/polyMesh", i)
                      for i in RIMS["RECEIPTS"]}, indent=2))
