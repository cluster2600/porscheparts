"""Compile confined test libraries with native Apple or test-only Linux headers."""

import ctypes as ct
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

TESTS = Path(__file__).resolve().parent
SOURCE = TESTS.parent / "parts/993-eng-carrier-0001/source/picogk-span-20261230"


def library(name, extra=""):
    apple = sys.platform == "darwin"
    with TemporaryDirectory() as folder:
        out = Path(folder) / (name + (".dylib" if apple else ".so"))
        flags = (
            ["-dynamiclib", "-framework", "Accelerate"]
            if apple
            else ["-shared", "-fPIC", "-I", str(TESTS / "fixtures/carrier_native")]
        )
        subprocess.run(
            [
                "clang++" if apple else "c++",
                "-std=c++17",
                "-O3" if apple else "-O2",
                *flags,
                "-I",
                str(SOURCE),
                "-x",
                "c++",
                "-",
                "-o",
                str(out),
            ],
            input=f'#include "{name}.cpp"\n' + extra,
            text=True,
            check=True,
        )
        return ct.CDLL(str(out))
