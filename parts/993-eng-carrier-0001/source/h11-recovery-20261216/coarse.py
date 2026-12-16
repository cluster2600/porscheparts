"""Bind the alternate H10 solve to the original geometry and identical force vectors."""

import hashlib
import shutil
import sys
from pathlib import Path

import numpy as np

if not __debug__:
    raise RuntimeError("Run with Python assertions enabled")
geo, fine, target = map(Path, sys.argv[1:])
target.mkdir(mode=0o700)
decoded = target / "decoded"
decoded.mkdir()
for name, pin in [
    ("vertices", "3b953e3b8cb61d11fa0c91c0d310b677b6c4e4598928e183db03c8cdd7d35d8c"),
    ("cells", "1eba4ad07d118d63588f2d793a09972666abc547090279a1a734157f3f6349dc"),
]:
    path = geo / "decoded" / (name + ".npy")
    x = np.load(path, mmap_mode="r", allow_pickle=False)
    assert (
        x.offset == 128
        and x.flags.c_contiguous
        and hashlib.sha256(x).hexdigest() == pin
    )
    (decoded / path.name).symlink_to(path.resolve(strict=True))
for file in ("gravity.rhs", "combined.rhs", "fixed.bin"):
    shutil.copyfile(fine / file, target / file)
