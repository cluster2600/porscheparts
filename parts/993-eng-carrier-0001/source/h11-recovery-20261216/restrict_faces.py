"""Check extra face exclusions on high-weight parents reached by an edge."""

import argparse
import json
import math
from pathlib import Path

import numpy as np
from h12probe import PROTECTED, SOURCES, checked, require, sha, source_info
from lattice_bound import refine


def run(args):
    w = args.work
    mark = w / f"jumps-h{args.level}-1"
    info, pin, assembly, _ = source_info(mark, args.level)
    folder = w / f"geo{args.level}"
    mesh = info["mesh"]
    body = json.loads(checked(folder / "assembly.json", assembly).read_text())
    path = args.screen / "result.json"
    source = sha(path)
    record = json.loads(checked(path, source).read_text())
    require(
        body["contract"] == mesh
        and record["status"] == "edge_parents_face_screen_only"
        and record["level"] == args.level
        and record["protected_sha256"] == PROTECTED
        and record["marking_sha256"] == pin,
        "Wrong screen",
    )
    with np.load(checked(args.screen / "sample.npz", record["sample_sha256"])) as z:
        seeds, status, neighbor = z["seeds"], z["status"], z["neighbor"]
    require(
        seeds.shape == (record["tested"],)
        and seeds.dtype == np.int32
        and seeds.min() >= 0
        and seeds.max() < info["cells"]
        and neighbor.shape == status.shape == (len(seeds), 4)
        and neighbor.dtype == np.int32
        and status.dtype == np.int8
        and np.isin(status, [-5, -4, -3, -2, -1, 1, 2]).all(),
        "Bad sample",
    )
    row = info["vectors"]["gravity"]
    v = np.load(
        checked(mark / "gravity-indicator.npy", row["npy_sha256"]), mmap_mode="r"
    )
    gravity = v[seeds] / row["total"]
    todo = np.flatnonzero((status > 0).any(1) & (gravity >= args.cutoff))
    require(len(todo) > 0, "No eligible faces")
    print("Inspecting", len(todo), "parents", flush=True)
    st = status[todo]
    refine(folder, mesh, seeds[todo], st, 4096, neighbor[todo])
    status[todo] = st
    excluded = (status < 0).all(1)
    with (args.output / "sample.npz").open("xb") as stream:
        np.savez(stream, seeds=seeds, status=status, neighbor=neighbor)
    record.update(
        {
            "screen_sha256": source,
            "sample_sha256": sha(args.output / "sample.npz"),
            "lattice_cutoff": args.cutoff,
            "lattice_tested": len(todo),
            "additional_without_face": int(excluded.sum()) - record["without_face"],
            "without_face": int(excluded.sum()),
            "gravity_without_face": math.fsum(gravity[excluded]),
        }
    )
    for name in ("restrict_faces.py", "lattice_bound.py", "lattice.py"):
        record["sources"][name] = sha(SOURCES / name)
    with (args.output / "result.json").open("x") as stream:
        json.dump(record, stream, indent=2, allow_nan=False)
        stream.write("\n")
    print(record["without_face"], record["gravity_without_face"])


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("work", "screen", "output"):
        p.add_argument(name, type=Path)
    p.add_argument("--level", type=int, required=True)
    p.add_argument("--cutoff", type=float, required=True)
    args = p.parse_args()
    require(0 <= args.cutoff <= 1, "Bad threshold")
    args.output.mkdir(mode=0o700)
    run(args)
