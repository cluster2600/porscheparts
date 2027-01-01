"""Source-only 993 Turbo archive checks. No private data or GPU required."""
import csv
import json
from pathlib import Path
import runpy
import tempfile
import unittest

ARCHIVE = Path(__file__).resolve().parents[1] / "twins/993-turbo-vehicle"


class TurboSourceTests(unittest.TestCase):
    def test_stage_layout_and_privacy(self):
        expand = runpy.run_path(str(ARCHIVE / "expand.py"))["expand"]
        with tempfile.TemporaryDirectory() as temp:
            work = Path(temp)
            self.assertEqual(expand(work), (30, 942))
            for path in work.rglob("*"):
                if path.is_dir():
                    continue
                self.assertLess(path.stat().st_size, 128 * 1024, path)
                self.assertIn(path.suffix, {
                    ".py", ".md", ".csv", ".json", ".in", ".cpp", ".cu",
                    ".js", ".sh", ".cs", ".csproj", ".cmd", ".patch", ".html", "",
                }, path)
                if path.suffix == ".html":
                    self.assertIn(path.name, {
                        "index.html", "inspection.html", "frame.html",
                        "viewer.template.html", "replay.template.html",
                    })
                data = path.read_text(encoding="utf-8")
                self.assertNotIn("\0", data, path)
                self.assertNotRegex(data, r"[A-Za-z0-9+/]{128,}|/Users/|/Volumes/|%PDF-", path)
                if path.suffix == ".py":
                    compile(data, str(path), "exec")
            latest = work / "993-turbo-intake-20261230"
            earlier = work / "993-turbo-realism-20261230"
            self.assertEqual((earlier / "engine.py").read_bytes(), (latest / "engine.py").read_bytes())
            self.assertNotEqual((earlier / "vehicle.py").read_bytes(), (latest / "vehicle.py").read_bytes())
            with self.assertRaises(FileExistsError):
                expand(work)

    def test_gt_bridge_road_pressure_cases(self):
        folder = ARCHIVE / "source/993-turbo-gt-integration-20270101"
        study = json.loads((folder / "cooling_results.json").read_text())
        self.assertIsNone(study["measured_surface_Cp"])
        self.assertIsNone(study["delivered_flow_kg_s"])
        self.assertIsNone(study["verified_cooling_margin_kW"])
        with (folder / "cooling_road.csv").open() as f:
            rows = list(csv.DictReader(f))
        self.assertEqual([int(r["kmh"]) for r in rows], list(range(0, 301, 10)))
        rho = study["density_kg_m3"]
        for row in rows:
            q = 0.5 * rho * (int(row["kmh"]) / 3.6) ** 2
            self.assertAlmostEqual(float(row["q_Pa"]), q, delta=1e-6)
            for name, cp in (("adverse", -0.2), ("equal", 0), ("favourable", 0.2)):
                flow = float(row[name + "_L_s"])
                suction = float(row[name + "_suction_Pa"])
                velocity = 1000 * flow / study["two_cooling_bores_mm2"]
                # The speed study assumes a loss coefficient of four at the windows.
                self.assertAlmostEqual(2 * rho * velocity * abs(velocity), suction + cp * q, delta=1e-4)
                fraction = 1 - flow / study["fan_trial_L_s"]
                self.assertAlmostEqual(study["deck_only_unit_K_Pa"] * fraction ** 2, suction, delta=1e-4)
        self.assertGreater(float(rows[13]["adverse_L_s"]), 0)
        self.assertLess(float(rows[14]["adverse_L_s"]), 0)

    def test_gpu_launcher_rejects_unrecognised_inputs(self):
        build = runpy.run_path(str(ARCHIVE / "build_dispatch.py"))["build"]
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            for name in ("gpu.py", "pull.ptx", "inputs.bin"):
                (folder / name).write_bytes(b"invalid")
            with self.assertRaises(ValueError):
                build(folder)
            self.assertFalse((folder / "dispatch.py").exists())


if __name__ == "__main__":
    unittest.main()
