"""Two-tetrahedron displacement control against independent dense assembly."""

import subprocess
import sys
from pathlib import Path

import numpy as np

w = Path(sys.argv[1]).resolve()
dest = w / "control"
dest.mkdir()
g = dest / "decoded"
g.mkdir()
v = np.array(
    [
        [0.0, 0.0, 0.0],
        [1.0, 0.0, 0.0],
        [0.0, 1.0, 0.0],
        [0.2, 0.1, 1.0],
        [1.0, 1.1, 0.8],
    ]
)
t = np.array([[0, 1, 2, 3], [1, 2, 3, 4]])
if np.linalg.det(v[t[1, 1:]] - v[t[1, 0]]) < 0:
    t[1, [0, 1]] = t[1, [1, 0]]
np.save(g / "vertices.npy", v)
np.save(g / "cells.npy", t)
np.arange(3, dtype="i4").tofile(dest / "fixed.bin")
K = np.zeros((15, 15))
mu = 107000.0 / 2 / 1.31
lam = 0.31 * 107000 / 1.31 / 0.38
for row in t:
    a = np.column_stack([np.ones(4), v[row]])
    B = np.zeros((3, 3, 15))
    for i, node in enumerate(row):
        for j in range(3):
            B[j, :, 3 * node + j] = np.linalg.inv(a)[1:, i]
    B = 0.5 * (B + B.transpose(1, 0, 2))
    tr = np.trace(B, axis1=0, axis2=1)
    K += (
        np.linalg.det(a)
        / 6
        * (lam * np.outer(tr, tr) + 2 * mu * np.einsum("ijk,ijl->kl", B, B))
    )
for i, name in enumerate(["gravity", "combined"]):
    f = np.arange(1, 7) + i
    (dest / (name + ".rhs")).write_text(
        "".join(f"{3 + k // 3} {k % 3} {z}\n" for k, z in enumerate(f))
    )
subprocess.run([w / "elastic", "5", "2", dest, "metis", dest / "run"], check=True)
for i, name in enumerate(["gravity", "combined"]):
    f = np.arange(1, 7) + i
    u = np.fromfile(dest / "run" / ("u" + name + ".bin"))
    assert np.array_equal(u[:9], np.zeros(9))
    print("error", np.linalg.norm(K[9:, 9:] @ u[9:] - f))
    np.testing.assert_allclose(
        np.linalg.solve(K[9:, 9:], f), u[9:], rtol=1e-11, atol=1e-16
    )
