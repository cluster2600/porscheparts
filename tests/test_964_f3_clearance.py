"""F3 report bindings and independent STEP checks without build123d."""
import hashlib
import importlib.util
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
F3 = ROOT / "twins/964-chassis/cell-f3-20261216"
COUNTS = {"cell": 20, "c4": 20, "drive_c2": 2, "drive_c4": 5, "services": 4, "tools": 4}
FILES = {name: F3 / "cad" / f"{name}.step" for name in COUNTS}
FILES["cell"] = ROOT / "parts/964-central-cell-f3/derived/cell.step"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


class F3ClearanceTests(unittest.TestCase):
    def setUp(self):
        self.static = json.loads((F3 / "clearance.json").read_text())
        self.motion = json.loads((F3 / "motion.json").read_text())

    def test_reports_match_exports_and_remain_provisional(self):
        self.assertEqual(self.static["sha256"], {p.name: sha(p) for p in FILES.values()})
        self.assertEqual(self.motion["static_report_sha256"], sha(F3 / "clearance.json"))
        self.assertEqual(self.motion["proxy_sha256"], sha(F3.parent / "sculpted-cell-f2-20261106/parameters.json"))
        self.assertIs(self.static["controls_passed"], True)
        self.assertEqual(self.motion["translation_norm_limit_mm"], 5)
        for variant, gap in (("c2", 7.527864), ("c4", 8)):
            static, motion = self.static[variant], self.motion[variant]
            self.assertEqual(static["floor_faces_z_mm"], [163, 197])
            self.assertEqual(static["floor_face_area_each_mm2"], 1610 * 1264)
            self.assertEqual(static["drive_cell"]["minimum_mm"], gap)
            self.assertEqual(static["duct_cell"]["minimum_mm"], 4)
            self.assertEqual(static["sweeps_cell"]["pairs"], 60)
            self.assertEqual(motion["static"]["minimum_mm"], gap)
            self.assertTrue(0 < motion["translation_lower_mm"] <= gap - 5)
            self.assertEqual(motion["offset_y_mm"], [-10, 10])
            self.assertEqual(len(motion["intersections_mm3"]), 2)
            self.assertGreater(min(motion["intersections_mm3"]), 0)
        for side in ("L", "R"):
            for axle in ("front", "rear"):
                wheel = self.motion["C2_wheels"][f"{axle}_{side}"]
                self.assertEqual(wheel["pairs"], 20)
                self.assertGreater(wheel["minimum_mm"], 0)
                self.assertEqual(wheel["minimum_mm"], wheel["box_lower_mm"])
        design = json.loads((F3 / "parameters.json").read_text())
        self.assertIsNone(design["donor_registration"])
        self.assertIsNone(design["993_interfaces"])
        self.assertIs(design["manufacturing_release"], False)

    @unittest.skipUnless(importlib.util.find_spec("OCP"), "native OCP runtime required")
    def test_reopened_step_clearances_and_deliberate_clashes(self):
        from OCP.Bnd import Bnd_Box
        from OCP.BRepAlgoAPI import BRepAlgoAPI_Common
        from OCP.BRepBndLib import BRepBndLib
        from OCP.BRepCheck import BRepCheck_Analyzer
        from OCP.BRepExtrema import BRepExtrema_DistShapeShape
        from OCP.BRepGProp import BRepGProp
        from OCP.GProp import GProp_GProps
        from OCP.IFSelect import IFSelect_RetDone
        from OCP.STEPControl import STEPControl_Reader
        from OCP.TopAbs import TopAbs_SOLID
        from OCP.TopExp import TopExp_Explorer
        from OCP.TopLoc import TopLoc_Location
        from OCP.gp import gp_Trsf, gp_Vec

        def common(a, b):
            op = BRepAlgoAPI_Common(a, b)
            self.assertTrue(op.IsDone() and not op.Shape().IsNull())
            props = GProp_GProps()
            BRepGProp.VolumeProperties_s(op.Shape(), props)
            return props.Mass()

        parts = {}
        for name, path in FILES.items():
            reader = STEPControl_Reader()
            self.assertEqual(reader.ReadFile(str(path)), IFSelect_RetDone, name)
            self.assertGreater(reader.TransferRoots(), 0, name)
            solids = TopExp_Explorer(reader.OneShape(), TopAbs_SOLID)
            parts[name] = []
            while solids.More():
                solid, box = solids.Current(), Bnd_Box()
                self.assertTrue(BRepCheck_Analyzer(solid).IsValid(), name)
                BRepBndLib.AddOptimal_s(solid, box, False, False)
                parts[name].append((solid, box))
                solids.Next()
            self.assertEqual(len(parts[name]), COUNTS[name], name)

        for variant, cell, moving_z, fixed_z in (("c2", "cell", 520, 464), ("c4", "c4", 408, 735)):
            drive = "drive_" + variant
            for group, key in ((drive, "drive_cell"), ("services", "duct_cell")):
                gaps = []
                for a, box_a in parts[group]:
                    for b, box_b in parts[cell]:
                        gap = BRepExtrema_DistShapeShape(a, b)
                        self.assertTrue(gap.IsDone() and gap.Value() > 1e-6)
                        gaps.append(gap.Value())
                        if not box_a.IsOut(box_b):
                            self.assertLessEqual(abs(common(a, b)), 1e-5)
                report = self.static[variant][key]
                self.assertEqual(len(gaps), report["pairs"])
                self.assertAlmostEqual(min(gaps), report["minimum_mm"], delta=1e-6)

            # Unique top elevations identify Tower/Cover and Guide/Front independent of STEP order.
            moving, = [s for s, box in parts[drive] if abs(box.Get()[5] - moving_z) < 1e-6]
            fixed, = [s for s, box in parts[cell] if abs(box.Get()[5] - fixed_z) < 1e-6]
            for dy, volume in zip((-10, 10), self.motion[variant]["intersections_mm3"]):
                shift = gp_Trsf()
                shift.SetTranslation(gp_Vec(0, dy, 0))
                overlap = common(moving.Moved(TopLoc_Location(shift)), fixed)
                self.assertAlmostEqual(overlap, volume, delta=1e-3)
