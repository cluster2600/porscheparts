"""Private inspection pipeline controls with synthetic data only."""
import hashlib
from importlib.util import find_spec
import json
from pathlib import Path
import sys
import tempfile
import unittest

import numpy as np

SOURCE = Path(__file__).resolve().parents[1] / "twins/935-horizontal-fan-cad-twin/source"
sys.path.insert(0, str(SOURCE))
try:
    import bore_order
    import check_rotor_mesh as mesh
    import compare_joint as joint
    import inspection_scene
    if find_spec("scipy"):
        import opposite_end
    import voxel_convergence as voxel
finally:
    sys.path.pop(0)


def tetra():
    v = np.vstack([np.zeros(3), np.eye(3)])
    f = np.array([[0, 2, 1], [0, 1, 3], [0, 3, 2], [1, 2, 3]], np.int64)
    return v, f


class Review(unittest.TestCase):
    def test_surface_integrals(self):
        v, f = tetra()
        volume, polar = voxel.moments(v[f])
        self.assertAlmostEqual(volume, 1/6)
        self.assertAlmostEqual(polar, 1/30)
        np.testing.assert_allclose(voxel.moments(v[f[:, ::-1]]), [-volume, -polar])

    def test_stl_and_hash(self):
        v, f = tetra()
        record = np.zeros((4, 50), np.uint8)
        record[:, 12:48] = v[f].astype("<f4").view(np.uint8).reshape(4, 36)
        data = bytes(80) + (4).to_bytes(4, "little") + record.tobytes()
        np.testing.assert_array_equal(mesh.binary_triangles(data), v[f])
        for bad in [data[:83], data[:-1], data + bytes(1)]:
            with self.assertRaises(ValueError):
                mesh.binary_triangles(bad)
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            path = folder/"rotor.stl"
            path.write_bytes(data)
            digest = hashlib.sha256(data).hexdigest()
            self.assertAlmostEqual(voxel.integrate(path, digest)["geometric_Jz_mm5"], 1/30)
            with self.assertRaises(ValueError):
                voxel.integrate(path, "invalid")
            report = dict(mesh_pass=True, errors={"boundary": 0}, stl_sha256=digest,
                          bodies=1, faces=4, vertices=4)
            (folder/"audit.json").write_text(json.dumps(report))
            a, b = joint.checked_rotor(folder)
            np.testing.assert_array_equal(a[b], v[f])
            path.write_bytes(data + bytes(1))
            with self.assertRaises(ValueError):
                joint.checked_rotor(folder)

    @unittest.skipUnless(find_spec("igl") and find_spec("scipy"), "libigl with CGAL and SciPy")
    def test_mesh_acceptance(self):
        v, f = tetra()
        self.assertTrue(mesh.audit(v[f])["mesh_pass"])
        self.assertFalse(mesh.audit(v[f[:-1]])["mesh_pass"])
        self.assertFalse(mesh.audit(v[f[:, ::-1]])["mesh_pass"])
        crossed = mesh.audit(np.concatenate([v[f], v[f]+.12]))
        self.assertGreater(crossed["errors"]["intersections"], 0)
        self.assertFalse(crossed["mesh_pass"])

    def test_reflection_and_scale_rejected(self):
        for t in (np.diag([1., 1., -1., 1.]), np.diag([2., .5, 1., 1.]),
                  np.eye(3), np.full((4, 4), np.nan)):
            with self.assertRaises(ValueError):
                joint.rigid(t)

    def test_mount_directions_and_spin(self):
        plane = np.tile([14., 0., -26.1], (110, 1))
        v = np.vstack([plane, plane+[0., 0., 26.2]])
        for rear, point in [(True, v[0]), (False, v[-1])]:
            t, n = joint.pose(v, rear)
            self.assertEqual(n, 110)
            self.assertAlmostEqual(np.linalg.det(t), 1)
            self.assertAlmostEqual((t @ np.r_[point, 1])[2], 0)
        np.testing.assert_allclose(joint.spin(v[:1], [90])[0, 0], [0, 14, -26.1], atol=1e-12)
        with self.assertRaises(ValueError):
            joint.pose(v[:20], True)

    @unittest.skipUnless(find_spec("igl"), "libigl")
    def test_signed_depth_and_clock_bound(self):
        v, f = tetra()
        t = np.eye(4)
        t[:3, 3] = -.2
        witness = joint.clock_screen(np.array([[.01, 0., 0.]]), t, v, f)
        self.assertEqual(witness["phases_with_inside_vertex"], 360)
        self.assertGreater(witness["nominal_lower_bound_mm"], .18)
        outside = joint.clock_screen(np.array([[.01, 0., 1.]]), t, v, f)
        self.assertEqual(outside["phases_with_inside_vertex"], 0)
        with self.assertRaises(ValueError):
            joint.offset_screen(v, t, -1, v, f)

    @unittest.skipUnless(find_spec("scipy"), "SciPy")
    def test_distal_axis_and_recess(self):
        a = np.tile(np.linspace(0, 2*np.pi, 181, endpoint=False), 40)
        z = np.repeat(np.linspace(-8, 8, 40), 181)
        r = np.where(abs(a-1.4) < .15, 6.1, 8.45)
        v = np.column_stack((r*np.cos(a), r*np.sin(a), z))
        seed = opposite_end.seed_frame()
        output, _ = opposite_end.study((v-seed[:3, 3]) @ seed[:3, :3])
        self.assertAlmostEqual(output["angle_to_lobed_normal_deg"], 90., places=6)
        self.assertAlmostEqual(output["radius_mm"], 8.45, places=6)
        self.assertLess(output["outside_recess_sector_rms_mm"], 1e-6)
        self.assertGreater(output["all_rms_mm"], .3)
        with self.assertRaises(ValueError):
            opposite_end.cylinder(v[:50])

    def test_order_and_missing_coverage(self):
        theta = np.tile(np.linspace(0, 2*np.pi, 121, endpoint=False), 9)
        z = np.repeat(1+2*np.arange(9), 121)
        points = np.column_stack((11*np.cos(theta), 11*np.sin(theta), z))
        for row in bore_order.crosscheck(points, 0, .5)["splits"]:
            self.assertAlmostEqual(row["amplitude_mm"], .5)
            self.assertLess(row["with_order_22_rms_mm"], 1e-10)
        with self.assertRaises(ValueError):
            bore_order.crosscheck(points[:-121], 0)

    @unittest.skipUnless(find_spec("pxr"), "OpenUSD")
    def test_scene(self):
        v, f = tetra()
        t = np.eye(4)
        t[2, 3] = 123.
        with tempfile.TemporaryDirectory() as tmp:
            inspection_scene.write_scene(Path(tmp)/"review.usdc",
                {"Rotor/SpecimenHypothesis": (v, f, (.1, .3, .5), "synthetic")},
                {"exploded": t, "front_trial": np.diag([1., -1., -1., 1.])})
