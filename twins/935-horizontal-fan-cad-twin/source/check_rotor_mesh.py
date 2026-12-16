"""Fail closed on defective binary STL. Compare exact binary32 coordinates, no rounding."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np


def binary_triangles(data):
    if len(data) < 84:
        raise ValueError("missing STL header")
    count = int.from_bytes(data[80:84], "little")
    if not count or len(data) != 84 + 50 * count:
        raise ValueError("invalid STL length")
    layout = np.dtype([("normal", "<f4", 3), ("xyz", "<f4", (3, 3)), ("attribute", "<u2")])
    return np.frombuffer(data, dtype=layout, offset=84)["xyz"].astype(np.float64)


def audit(triangles):
    import igl
    import igl.copyleft.cgal as cgal
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components

    if not np.isfinite(triangles).all():
        raise ValueError("non-finite coordinate")
    v, index = np.unique(triangles.reshape(-1, 3), axis=0, return_inverse=True)
    f = np.ascontiguousarray(index.reshape(-1, 3), dtype=np.int64)
    normal = np.cross(triangles[:, 1] - triangles[:, 0], triangles[:, 2] - triangles[:, 0])
    if np.any(np.linalg.norm(normal, axis=1) == 0):
        raise ValueError("degenerate triangle")
    edges = f[:, [[0, 1], [1, 2], [2, 0]]].reshape(-1, 2)
    e, mapping, counts = np.unique(np.sort(edges, axis=1), axis=0,
                                    return_counts=True, return_inverse=True)
    signed = np.where(edges[:, 1] > edges[:, 0], 1, -1)
    graph = coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(len(v), len(v)))
    pairs = cgal.remesh_self_intersections(v, f, detect_only=True, first_only=False)[2]
    errors = {
        "boundary": int(np.count_nonzero(counts == 1)),
        "multi": int(np.count_nonzero(counts > 2)),
        "unbalanced_edges": int(np.count_nonzero(np.bincount(mapping.ravel(), signed))),
        "nonmanifold_vertices": int((~igl.is_vertex_manifold(f)).sum()),
        "duplicates": len(f) - len(np.unique(np.sort(f, axis=1), axis=0)),
        "intersections": len(pairs),
    }
    bodies = int(connected_components(graph, directed=False, return_labels=False))
    volume = float(np.einsum("ij,ij->", normal, triangles[:, 0]) / 6)
    return dict(vertices=len(v), faces=len(f), errors=errors, bodies=bodies,
                mesh_pass=not any(errors.values()) and bodies == 1 and volume > 0,
                first_pairs=pairs[:10].tolist(), signed_volume_mm3=volume,
                bounds_mm=[v.min(axis=0).tolist(), v.max(axis=0).tolist()])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    args = parser.parse_args()
    export = json.loads((args.folder / "export.json").read_text())
    data = (args.folder / "rotor.stl").read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    if export["stl_sha256"] != digest:
        raise SystemExit("export hash mismatch")
    row = audit(binary_triangles(data))
    row.update(stl_sha256=digest, step_sha256=export["step_sha256"],
               scale_verified=False, manufacturing_authorised=False)
    with (args.folder / "audit.json").open("x") as file:
        json.dump(row, file, indent=2)
        file.write("\n")
    print(json.dumps(row))
    if not row["mesh_pass"]:
        raise SystemExit("mesh rejected")


if __name__ == "__main__":
    main()
