"""Rebuild internal carrier patches, preserving the original exterior and two loads."""

import argparse
import hashlib
import json
from pathlib import Path
import runpy
import shutil
import subprocess

import numpy as np
from assemble import decimal, positions
from cavity_boundary import boundary
from condition_bound import cross, diff, dot, integer_points
from full_compare import CASES, loads, require, save, sha
from verify_plan import checked, quality

# PicoGK 2.3, deepest occupied samples of the H14 cavities at 1/128 mm.
PICKS = np.array(
    [[-35.5078125, 6.3515625, 15.3203125], [34.390625, -4.9609375, 29.9375]]
)
BASE = {
    11: "53921bd69d71fbf5326b1a0b723e68dd811a8e1ff455c969acc2e24d71ed4924",
    14: "e8c309b4ec734639e11f233a9bb8accfb57eaee64651fae8433d8289301cd089",
}
PROTECTED = "d3124abd523110e4f8246df47291a45d3be5e56ca9125dbd04536490f29b98c3"


def det(p):
    a, b, c, d = p
    return dot(diff(b, a), cross(diff(c, a), diff(d, a)))


def insert(x, c, points):
    """Prove positive containment by integer signed volumes before substitution."""
    c = c.copy()
    selected = []
    for idx, p in enumerate(points):
        candidates = []
        for j, t in enumerate(c):
            q = integer_points(np.vstack([x[t], p]))
            d = det(q[:4])
            require(d > 0, "Orientation")
            parts = [det(q[:h] + [q[4]] + q[h + 1 : 4]) for h in range(4)]
            if min(parts) > 0:
                require(sum(parts) == d, "Unexpected child volume")
                candidates.append((j, min(parts) / d))
        require(len(candidates) == 1, "Point not strictly inside a unique cell")
        j, low = candidates[0]
        children = np.tile(c[j], (4, 1))
        np.fill_diagonal(children, len(x))
        selected.append({"patch_index": j, "minimum_weight": low})
        x = np.vstack([x, p])
        c[j] = children[0]
        c = np.vstack([c, children[1:]])
    return x, c, selected


def local(vertices, t, patch, protected, locked):
    old, ids, xyz, points, cells = (
        patch[k] for k in ("old", "ids", "xyz", "points", "cells")
    )
    n = len(vertices)
    require(
        old.ndim == 1
        and old.min() >= 0
        and old.max() < len(t)
        and len(np.unique(old)) == len(old)
        and ids.shape == (6,)
        and len(np.unique(ids)) == 6
        and ids.min() >= 0
        and ids.max() < n
        and xyz.shape == (6, 3)
        and points.shape == (2, 3)
        and np.isfinite(xyz).all()
        and np.isfinite(points).all()
        and cells.ndim == 2
        and cells.shape[1] == 4
        and cells.min() >= 0
        and cells.max() == n + 1
        and len(cells) >= len(old)
        and all(arr.dtype == np.int64 for arr in (old, ids, cells))
        and not np.isin(old, protected).any()
        and not np.isin(ids, locked).any(),
        "Invalid patch or changed support",
    )
    touched = np.zeros(n, bool)
    touched[ids] = True
    for i in range(0, len(t), 500000):
        b = np.flatnonzero(touched[t[i : i + 500000]].any(1)) + i
        require(np.isin(b, old).all(), "Incomplete star")
    before = boundary(t[old].tolist())
    require(set(ids).isdisjoint({k for f in before for k in f}), "Moved interface")
    nodes, inv = np.unique(cells.ravel(), return_inverse=True)
    require(
        np.array_equal(nodes, np.r_[np.unique(t[old]), n, n + 1]),
        "Replacement vertex set",
    )
    pts = vertices[nodes[:-2]].copy()
    pts[np.searchsorted(nodes, ids)] = xyz
    v, c, record = insert(np.vstack([pts, points]), inv.reshape(cells.shape), PICKS)
    after = np.r_[nodes, n + 2, n + 3][c]
    require(boundary(after.tolist()) == before, "Cavity boundary changed")
    original = vertices[np.unique(t[old])]
    lattice = integer_points(np.vstack([v, original]))
    left = [
        det([lattice[k] for k in row])
        for row in np.searchsorted(nodes, t[old]) + len(v)
    ]
    right = [det([lattice[k] for k in row]) for row in c]
    require(
        min(left) > 0 and min(right) > 0 and sum(left) == sum(right),
        "Inexact patch volume",
    )
    stats = quality(v, np.empty((0, 3)), c)
    return after, dict(
        old_cells=len(old),
        replacement_cells=len(c),
        boundary_triangles=len(before),
        moved_interior=len(ids),
        added_interior=4,
        pico=record,
        exact_volume_equal=True,
        positive_orientation=True,
        quality=stats,
    )


def audit(d, src, dest, checker, metadata, vertices, t, key, pre):
    original = d / "geometry-h10-selection-004"
    proof = src["frames"][key]
    ref = checked(original / (pre + "source.mesh64"), proof["boundary_sha256"])
    archive = dest / (pre + "volume.npz")
    np.savez(archive, vertices=vertices, tetrahedra=t)
    path = dest / (key + "-exact-volume.json")
    subprocess.run([checker, archive, *positions(archive), "0", ref, path], check=True)
    info = json.loads(path.read_text())
    require(
        info["exact_positive_cells"] == len(t)
        and info["cell_components"] == 1
        and info["unused_vertices"] == 0
        and info["oriented_boundary_faces"] == 5764688
        and info["maximum_interval_volume_upper_mm3"] <= 0.5,
        "Geometry audit",
    )
    metadata["frames"][key] = dict(
        archive_sha256=sha(archive), boundary_sha256=sha(ref), audit=info
    )
    print(key, info, flush=True)


def write_deck(d, src, dest, base, meta, vertices, fine, replace):
    raw = dest / "mesh.inp"
    prior = base["contract"]["vertex_count"]

    def node(f, i):
        tokens = list(map(decimal, vertices[i]))
        require(
            all(len(a) <= 20 and float(a) == b for a, b in zip(tokens, vertices[i])),
            "Coordinate altered",
        )
        f.write((str(i + 1) + "," + ",".join(tokens) + "\n").encode("ascii"))

    with (
        checked(src / "mesh.inp", base["deck"]["mesh_sha256"]).open("rb") as old,
        raw.open("xb") as f,
    ):
        f.write(next(old))
        for i in range(prior):
            line = next(old)
            if i in replace:
                node(f, i)
            else:
                f.write(line)
        for i in range(prior, len(vertices)):
            node(f, i)
        header = next(old)
        require(header.strip() == b"*ELEMENT,TYPE=C3D4,ELSET=BODY", "Wrong deck")
        f.write(header)
        for j in range(0, len(fine), 65536):
            f.writelines(
                ("%d,%d,%d,%d,%d\n" % (i, *row)).encode("ascii")
                for i, row in enumerate((fine[j : j + 65536] + 1).tolist(), j + 1)
            )
    contract = dict(
        serialized_vertex_bytes_sha256=hashlib.sha256(vertices).hexdigest(),
        vertex_count=len(vertices),
        element_count=len(fine),
        connectivity_i8_bytes_sha256=hashlib.sha256(fine).hexdigest(),
        source_volume_sha256_provenance_only=meta["frames"]["original"][
            "archive_sha256"
        ],
    )
    deck = dict(
        mesh_sha256=sha(raw),
        mesh_bytes=raw.stat().st_size,
        ordered_connectivity_readback_sha256=contract["connectivity_i8_bytes_sha256"],
    )
    save(dest / "derived-input-contract.json", contract)
    save(dest / "deck-report.json", deck)
    decoder = checked(
        d / "packet019-build/assessment-gravity/decode_mesh.py",
        "89186fe2a64a00015d6cedb91c7b32cace7506978568312ae6d285de5183f74a",
    )
    print("Reading back the complete deck", flush=True)
    runpy.run_path(str(decoder))["decode"](raw, dest / "decoded", contract, deck)
    for file in (
        "gravity.inp",
        "combined.inp",
        "gravity.rhs",
        "combined.rhs",
        "fixed.bin",
    ):
        shutil.copyfile(src / file, dest / file)
        require(sha(src / file) == sha(dest / file), "Load copy")
    for case in CASES:
        loads(d, dest, case, len(vertices))
    meta.update(
        status="both_frames_and_complete_deck_verified",
        deck=deck,
        contract=contract,
        decoder_sha256=sha(decoder),
        free_dofs=3 * (len(vertices) - 14064),
        load_decks_sha256=base["load_decks_sha256"],
        mass_limit=None,
        convergence_claimed=False,
    )
    save(dest / "assembly.json", meta)


def run(a):
    src = a.work / ("geo1" if a.level == 11 else "geo14")
    base = json.loads(checked(src / "assembly.json", BASE[a.level]).read_text())
    checker = checked(a.work / "check", base["checker_sha256"])
    require(
        sha(checker)
        == "c63bf5d9229af4bb06c815d5f9ae6e965e3915de57a4ef17131d242d82a2949d",
        "Checker",
    )
    protected = np.load(checked(a.work / "protected.npy", PROTECTED))
    locked = np.concatenate(
        [
            np.r_[f, i]
            for f, i, _ in (
                loads(a.data, src, case, base["contract"]["vertex_count"])
                for case in CASES
            )
        ]
    )
    with np.load(a.patch) as z:
        patch = {k: z[k] for k in z.files}
    a.dest.mkdir(mode=0o700)
    meta = dict(
        parent_level=a.level,
        parent_assembly_sha256=BASE[a.level],
        patch_sha256=sha(a.patch),
        builder_sha256=sha(Path(__file__)),
        checker_sha256=sha(checker),
        protected_sha256=PROTECTED,
        frames={},
        scope="Repaired baseline. Local reconfiguration breaks nesting with its source.",
    )
    replacement = None
    for key, pre in (("original", ""), ("serialized", "serialized-")):
        with np.load(
            checked(src / (pre + "volume.npz"), base["frames"][key]["archive_sha256"])
        ) as z:
            v, t = z["vertices"], z["tetrahedra"]
        require(
            hashlib.sha256(t).hexdigest()
            == base["contract"]["connectivity_i8_bytes_sha256"],
            "Input connectivity",
        )
        new, checks = local(v, t, patch, protected, locked)
        if pre:
            require(np.array_equal(new, replacement), "Frame mismatch")
        else:
            replacement = new
        print(key, checks, flush=True)
        meta[key + "_patch"] = checks
        v[patch["ids"]] = patch["xyz"]
        vertices = np.vstack([v, patch["points"], PICKS])
        t[patch["old"]] = new[: len(patch["old"])]
        fine = np.vstack([t, new[len(patch["old"]) :]])
        del t, v
        audit(a.data, base, a.dest, checker, meta, vertices, fine, key, pre)
    write_deck(a.data, src, a.dest, base, meta, vertices, fine, set(patch["ids"]))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("data", "work", "patch", "dest"):
        p.add_argument(name, type=Path)
    p.add_argument("--level", type=int, choices=(11, 14), required=True)
    run(p.parse_args())
