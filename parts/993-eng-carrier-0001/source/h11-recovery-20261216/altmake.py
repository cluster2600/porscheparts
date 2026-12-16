"""Materialize a child-parent ordered mixed proposal. No assembly permission."""

import argparse
import ctypes as ct
import json
import subprocess
from pathlib import Path

import numpy as np
from h12probe import SOURCES, checked, inputs, require, sha
from h12select import ptr


def make(work, folder, level, eigen):
    geometry = work / f"geo{level}"
    marking = work / f"jumps-h{level}-1"
    e = json.loads((folder / "draft.json").read_text())
    require(
        e["level"] == level
        and e["source_assembly_sha256"] == sha(geometry / "assembly.json"),
        "Wrong source level",
    )
    frames, cells, _, _, weights, pin = inputs(geometry, marking, level)
    del weights
    require(pin == e["marking_sha256"], "Wrong marking")
    with np.load(checked(folder / "draft.npz", e["draft_sha256"])) as inp:
        plan = {key: inp[key] for key in inp.files}
    lib = folder / "altmake.dylib"
    subprocess.run(
        [
            "clang++",
            "-std=c++20",
            "-O3",
            "-ffp-contract=off",
            "-dynamiclib",
            f"-I{eigen}",
            f"-I{SOURCES}",
            str(SOURCES / "altmake.cpp"),
            "-o",
            str(lib),
        ],
        check=True,
    )
    fn = ct.CDLL(str(lib.resolve())).make_faces
    fn.argtypes = [ct.c_int, ct.c_int] + [ct.c_void_p] * 8
    f = plan["faces"]
    p = plan.pop("face_parents")
    pts = [plan.pop("face_points"), plan.pop("face_serialized")]
    req = len(f)
    require(
        f.shape == (req, 3)
        and p.shape == (2 * req,)
        and p.min() >= 0
        and p.max() < len(cells)
        and p.dtype == f.dtype == np.int64
        and all(x.shape == (req, 3) and x.dtype == np.float64 for x in pts),
        "Malformed face proposal",
    )
    new = np.empty((2 * req, 3, 4), dtype=np.int64)
    require(
        fn(
            req,
            len(frames[0]) + len(plan["edges"]),
            *ptr(cells, *frames, p, f, *pts, new),
        )
        == 0,
        "Child failure",
    )
    plan["points"] = np.vstack((plan["points"], pts[0]))
    plan["serialized_points"] = np.vstack((plan["serialized_points"], pts[1]))
    old = plan["parents"]
    plan["parents"] = np.r_[old, p]
    plan["appended_parents"] = np.r_[old, np.repeat(p, 2)]
    pairs = plan["children"]
    plan["children"] = np.vstack(
        (pairs[::2], new[:, 0], pairs[1::2], new[:, 1:].reshape(-1, 4))
    )
    with (folder / "plan.npz").open("xb") as h:
        np.savez(h, **plan)
    print("Mixed plan", len(plan["edges"]), len(f), sha(folder / "plan.npz"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--level", type=int, required=True)
    parser.add_argument(
        "--eigen", type=Path, default=Path("/opt/homebrew/include/eigen3")
    )
    make(**vars(parser.parse_args()))
