"""Build the companion numerical screen for exact edge fractions on H11."""
import ctypes
from pathlib import Path
import subprocess

import numpy as np

from h12probe import SOURCES


def build(out, eigen):
    src = Path(__file__).with_suffix(".cpp")
    lib = out / "h12rational.dylib"
    subprocess.run(
        [
            "clang++",
            "-std=c++20",
            "-O3",
            "-ffp-contract=off",
            f"-I{eigen}",
            f"-I{SOURCES}",
            "-dynamiclib",
            str(src),
            "-o",
            str(lib),
        ],
        check=True,
    )
    native = ctypes.CDLL(str(lib.resolve()))
    integer = np.ctypeslib.ndpointer(np.int32, flags="C_CONTIGUOUS")
    real = np.ctypeslib.ndpointer(np.float64, flags="C_CONTIGUOUS")
    n = ctypes.c_int
    native.incidence.argtypes = [integer, n, integer, integer]
    native.incidence.restype = None
    native.stars.argtypes = [integer, integer, n, integer, integer, integer, integer, n]
    native.rational.argtypes = [integer, real, real, integer, integer, integer, n, n, integer]
    native.rational.restype = None
    native.test_grid.argtypes = [real, real]
    return native
