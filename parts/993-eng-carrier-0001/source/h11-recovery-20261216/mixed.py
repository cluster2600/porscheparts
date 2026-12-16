"""Check the full parent map for conforming edge and triangular-face splits."""

import hashlib
import numpy as np
from verify_plan import require


def check_map(coarse_cells, fine_cells, plan_dict, source_vertex_count):
    """Verify each child by its missing edge or face vertex, independent of pivot."""
    p = plan_dict
    n, base = len(coarse_cells), source_vertex_count
    edges, faces = p["edges"], p["faces"]
    offsets, parents, extra = p["offsets"], p["parents"], p["appended_parents"]
    for a in (edges, faces, offsets, parents, extra, p["children"]):
        require(a.dtype.kind == "i", "Noninteger connectivity")
    require(
        edges.shape == (len(edges), 2)
        and faces.shape == (len(faces), 3)
        and offsets.shape == (len(edges) + 1,)
        and offsets[0] == 0
        and (np.diff(offsets) >= 3).all(),
        "Star sizes",
    )
    k = int(offsets[-1])
    size = k + 2 * len(faces)
    require(
        parents.shape == (size,)
        and size > 0
        and parents.min() >= 0
        and parents.max() < n
        and len(np.unique(parents)) == size,
        "Split parent reuse",
    )
    require(
        extra.shape == (k + 4 * len(faces),)
        and np.array_equal(extra[:k], parents[:k])
        and np.array_equal(extra[k:], np.repeat(parents[k:], 2)),
        "Appended parent map",
    )
    require(
        coarse_cells.shape == (n, 4)
        and fine_cells.shape == (n + len(extra), 4)
        and p["children"].shape == (size + len(extra), 4)
        and len(p["points"]) == len(p["serialized_points"]) == len(edges) + len(faces),
        "Mesh dimensions",
    )
    unchanged = np.ones(n, bool)
    unchanged[parents] = False
    step = 65536
    for i in range(0, n, step):
        block = slice(i, min(i + step, n))
        mask = unchanged[block]
        require(
            np.array_equal(coarse_cells[block][mask], fine_cells[block][mask]),
            "Unplanned edit outside split parents",
        )
    for i in range(0, len(extra), step):
        require(
            np.array_equal(
                fine_cells[n + i : n + i + step],
                p["children"][size + i : size + i + step],
            ),
            "Appended child order",
        )
    for start, end, stars, arity in ((0, k, edges, 2), (k, size, faces, 3)):
        if start == end:
            continue
        for i in range(start, end, step):
            j = min(i + step, end)
            ids = parents[i:j]
            source = np.sort(coarse_cells[ids], axis=1)
            require(
                np.all(np.diff(source, axis=1) > 0)
                and source.min() >= 0
                and source.max() < base,
                "Malformed source",
            )
            first = fine_cells[ids]
            require(np.array_equal(first, p["children"][i:j]), "First child order")
            if arity == 2:
                star = np.searchsorted(offsets, np.arange(i, j), side="right") - 1
                vertex = base + star
                blocks = (first, fine_cells[n + i : n + j])
            else:
                star = (np.arange(i, j) - k) // 2
                vertex = base + len(edges) + star
                pair = fine_cells[n + k + 2 * (i - k) : n + k + 2 * (j - k)].reshape(
                    -1, 2, 4
                )
                blocks = (first, pair[:, 0], pair[:, 1])
            missing = []
            for child in blocks:
                sorted_child = np.sort(child, axis=1)
                require(
                    np.array_equal(sorted_child[:, 3], vertex)
                    and np.all(np.diff(sorted_child, axis=1) > 0),
                    "Wrong split node",
                )
                match = (source[:, :, None] == sorted_child[:, None, :3]).any(axis=2)
                require((match.sum(axis=1) == 3).all(), "Child outside parent")
                missing.append(source[~match])
            expected = np.sort(stars[star], axis=1)
            require(
                (np.diff(expected, axis=1) > 0).all()
                and np.array_equal(np.sort(np.column_stack(missing), axis=1), expected),
                "Incomplete partition of edge or face",
            )
    return dict(
        source_cells=n,
        fine_cells=len(fine_cells),
        edge_stars=len(edges),
        face_stars=len(faces),
        split_parents=size,
        appended_cells=len(extra),
        unchanged_cells=n - size,
        appended_parents_sha256=hashlib.sha256(extra).hexdigest(),
    )
