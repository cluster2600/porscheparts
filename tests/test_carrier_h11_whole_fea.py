"""Small exact controls for the independent PicoGK hexahedral study."""

import ctypes as ct
import importlib.util
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

try:
    import numpy as np
    import scipy.ndimage  # noqa: F401
except ImportError as exc:
    raise unittest.SkipTest("NumPy and SciPy required for voxel tests") from exc

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "parts/993-eng-carrier-0001/source/picogk-whole-20261216"
SPEC = importlib.util.spec_from_file_location("carrier_hexa", SOURCE / "hexa.py")
h = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(h)


def patch_fields():
    # Exact affine extension and shear, with the z=0 face clamped.
    xyz = h.CORNERS.astype(float)
    ke, grad, lam, mu = h.brick(1.0, 107000.0, 0.31)
    fixed = xyz[:, 2] == 0
    forces = np.zeros((2, 8, 3))
    sign = 2 * xyz[~fixed] - 1
    forces[0, ~fixed] = lam * sign
    forces[0, ~fixed, 2] += 2 * mu
    forces[1, ~fixed, 0] = mu
    forces[1, ~fixed, 2] = mu * sign[:, 0]
    exact = np.zeros_like(forces)
    exact[0, ~fixed, 2] = 0.002
    exact[1, ~fixed, 0] = 0.002
    return xyz, ke, grad, lam, mu, fixed, forces * (0.002 / 4), exact


class ElasticControls(unittest.TestCase):
    def test_face_only_connectivity(self):
        for other, shared in [((0, 0, 1), 4), ((0, 1, 1), 0), ((1, 1, 1), 0)]:
            grid = np.zeros((3, 3, 3), bool)
            grid[0, 0, 0] = grid[other] = True
            xyz, c, _, _ = h.connectivity(grid, 0, 1.0)
            self.assertEqual(len(xyz), 16 - shared)
            self.assertEqual(len(set(c[0]) & set(c[1])), shared)
            info = h.topology(grid)
            self.assertEqual(info["components"], 1 if shared else 2)
            self.assertEqual(info["one_cell_thick_count"], 2)

    def test_wrench(self):
        self.assertEqual(h.sha(h.STUDY), h.STUDY_SHA)
        study = json.loads(h.STUDY.read_text())
        points = np.array(
            [[*p, 0.0] for p in study["geometry"]["central_bolt_centres_xy_mm"]]
        )
        for name in h.CASES:
            case = study["load_cases"][name]
            f = h.transfer(points, np.ones(4) * 0.25, case)
            np.testing.assert_allclose(f.sum(0), case["force_N"], atol=1e-8)
            np.testing.assert_allclose(
                np.cross(points, f).sum(0), case["moment_Nmm"], atol=1e-8
            )

    def test_affine_shear_extension_and_tamper(self):
        xyz, ke, grad, lam, mu, fixed, forces, exact = patch_fields()
        eig = np.linalg.eigvalsh(ke)
        self.assertEqual(int((abs(eig) < 1e-8).sum()), 6)
        self.assertGreater(eig[6], 0)
        for u, f, vm in zip(
            exact, forces, (2 * mu * 0.002, np.sqrt(3) * mu * 0.002), strict=True
        ):
            internal = (ke @ u.ravel()).reshape(8, 3)
            np.testing.assert_allclose(internal[~fixed], f[~fixed], atol=1e-12)
            args = xyz, np.arange(8)[None, :], fixed, u, f, grad, lam, mu, 1.0
            result, stress = h.recover(*args)
            np.testing.assert_allclose(stress, vm, atol=1e-10)
            self.assertLess(max(result["relative_error"].values()), 1e-12)
            f[1, 2] += 1.0
            with self.assertRaisesRegex(ValueError, "balance"):
                h.recover(*args)


@unittest.skipUnless(
    sys.platform == "darwin" and shutil.which("clang++"), "Requires macOS Accelerate"
)
class NativeControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        out = tempfile.TemporaryDirectory()
        cls.addClassCleanup(out.cleanup)
        lib = Path(out.name) / "test.dylib"
        subprocess.run(
            [
                "clang++",
                "-std=c++17",
                "-O2",
                "-dynamiclib",
                str(SOURCE / "hexa.cpp"),
                "-framework",
                "Accelerate",
                "-o",
                str(lib),
            ],
            check=True,
        )
        cls.lib = ct.CDLL(str(lib))

    def test_cholesky_two_rhs(self):
        _, ke, _, _, _, fixed, forces, exact = patch_fields()
        u, sizes = h.solve(self.lib, ke, np.arange(8)[None, :], fixed, forces)
        np.testing.assert_allclose(u, exact, atol=1e-13)
        self.assertGreater(sizes[0], 0)

    def test_oriented_stl_and_open_foil(self):
        # Outward cube triangles. The central ray lies on both face diagonals.
        records = np.zeros(12, dtype="(3,)<f4,(3,3)<f4,<u2")
        i = 0
        for d in range(3):
            for s in (0, 1):
                ids = np.flatnonzero(h.CORNERS[:, d] == s)
                for tri in ((0, 1, 3), (0, 3, 2)):
                    a, b, c = h.CORNERS[ids[list(tri)]]
                    if np.cross(b - a, c - a)[d] * (2 * s - 1) < 0:
                        b, c = c, b
                    records["f1"][i] = [a, b, c]
                    i += 1
        axes = [np.array([-0.5, 0.25, 0.5, 0.75, 1.5])] * 3
        solid = h.scan(self.lib, records.view("u1"), axes)
        self.assertEqual(int(solid.sum()), 27)
        self.assertTrue(solid[1:-1, 1:-1, 1:-1].all())
        with self.assertRaisesRegex(ValueError, "oriented"):
            h.scan(self.lib, records[:-2].view("u1"), axes)
