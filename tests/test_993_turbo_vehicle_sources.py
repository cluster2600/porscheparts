"""Source-only 993 Turbo archive checks. No private data or GPU required."""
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
            self.assertEqual(expand(work), (19, 632))
            for path in work.rglob("*"):
                if path.is_dir():
                    continue
                self.assertLess(path.stat().st_size, 128 * 1024, path)
                self.assertIn(path.suffix, {
                    ".py", ".md", ".csv", ".json", ".in", ".cpp", ".cu",
                    ".js", ".sh", ".cmd", ".patch", ".html", "",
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

    def test_gpu_launcher_rejects_unrecognised_inputs(self):
        build = runpy.run_path(str(ARCHIVE / "build_dispatch.py"))["build"]
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            for name in ("gpu.py", "pull.ptx", "inputs.bin"):
                (folder / name).write_bytes(b"invalid")
            with self.assertRaises(ValueError):
                build(folder)
            self.assertFalse((folder / "dispatch.py").exists())
