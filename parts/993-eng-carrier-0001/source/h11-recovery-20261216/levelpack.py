"""Rank viable edges by utility after the mixed operator has assigned faces."""

import ctypes as ct
import subprocess
from pathlib import Path

import numpy as np
from h12probe import SOURCES, require
from h12select import controls, ptr


def build(path, eigen):
    src = Path(__file__).with_suffix(".cpp")
    lib = path / "select.dylib"
    subprocess.run(
        [
            "clang++",
            "-O3",
            "-std=c++20",
            "-ffp-contract=off",
            "-dynamiclib",
            f"-I{eigen}",
            f"-I{SOURCES}",
            str(src),
            "-o",
            str(lib),
        ],
        check=True,
    )
    native = ct.CDLL(str(lib))
    i, p, d = ct.c_int, ct.c_void_p, ct.c_double
    native.pack.argtypes = [i, i, p, p, p, p, d, d, i, i, p, p]
    native.levelpack.argtypes = [i, i, p, p, p, p, d, d, d, i, i, p, p]
    native.materialize.argtypes = [i, i, i] + [p] * 12
    native.materialize.restype = None
    return native


def solve(native, weights, starts, parents, skip, gravity, price, node, focus, rounds):
    require(
        weights.dtype == np.float64
        and weights.ndim == 2
        and weights.shape[1] == 3
        and starts.dtype == np.int64
        and parents.dtype == np.int32
        and skip.dtype == np.uint8,
        "Invalid native ABI",
    )
    chosen = np.zeros_like(skip)
    trace = np.zeros((rounds + 4, 6))
    rc = native.levelpack(
        len(skip),
        len(weights),
        *ptr(starts, parents, weights, skip),
        gravity,
        price,
        node,
        focus,
        rounds,
        *ptr(chosen, trace),
    )
    rows = trace[trace[:, 0] != 0]
    require(rc == 0 and len(rows) > 0, "Native packing failed")
    print("Evolution", rows.tolist(), flush=True)
    return np.flatnonzero(chosen), rows


def test(native):
    controls(native)
    p = np.array([0, 1, 2, 0, 3, 4, 1, 5, 6], np.int32)
    o = np.array([0, 3, 6, 9], np.int64)
    w = np.repeat(np.array([4, 4, 1, 2, 2, 2, 2], float)[:, None], 3, axis=1) / 30
    sel, _ = solve(native, w, o, p, np.zeros(3, np.uint8), 0.9, 0.01, 0, 3, 2)
    require(sel.tolist() == [1, 2], "Local exchange control")
    sel, _ = solve(native, w, o, p, np.array([0, 1, 0], np.uint8), 0.9, 0.01, 0, 3, 2)
    require(sel.tolist() == [0], "Rejected-star control")
