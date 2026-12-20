"""Exercise the final-image OVRTX check without running a container."""
from contextlib import ExitStack
import importlib.util
from pathlib import Path
import tempfile
import unittest
from unittest import mock

spec = importlib.util.spec_from_file_location(
    "worker_smoke", Path(__file__).resolve().parents[1] / "deploy/vast/station/worker_smoke.py"
)
smoke = importlib.util.module_from_spec(spec)
spec.loader.exec_module(smoke)


class StationWorkerSmokeTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.bin = Path(temporary.name)
        self.caches = [self.bin / "cache", self.bin / "mdl/omniverse_exts"]
        for path in [*self.caches, self.bin / "library"]:
            path.mkdir(parents=True)
        mocks = ExitStack()
        self.addCleanup(mocks.close)
        self.uid = mocks.enter_context(mock.patch.object(smoke.os, "geteuid", return_value=10002))
        self.owner = mocks.enter_context(mock.patch.object(Path, "owner", return_value="root"))
        self.writable = mocks.enter_context(mock.patch.object(smoke.os, "access", return_value=False))

    def test_success_removes_both_probes(self):
        smoke.check_worker(self.bin)
        for path in self.caches:
            self.assertEqual(list(path.iterdir()), [])

    def test_no_root_shortcut(self):
        self.uid.return_value = 0
        with self.assertRaisesRegex(PermissionError, "10002"):
            smoke.check_worker(self.bin)

    def test_missing_cache_is_not_repaired(self):
        for path in self.caches:
            with self.subTest(path=path):
                path.rmdir()
                with self.assertRaises(FileNotFoundError):
                    smoke.check_worker(self.bin)
                self.assertFalse(path.exists())
                path.mkdir()

    def test_write_denied_fails(self):
        with mock.patch.object(smoke.tempfile, "NamedTemporaryFile", side_effect=PermissionError):
            with self.assertRaises(PermissionError):
                smoke.check_worker(self.bin)

    def test_parent_directories_must_remain_protected(self):
        for name in ("mdl", "library"):
            with self.subTest(name=name):
                self.writable.side_effect = lambda path, mode: path.name == name
                with self.assertRaisesRegex(PermissionError, name):
                    smoke.check_worker(self.bin)
        self.writable.side_effect = None
        self.owner.return_value = "station-worker"
        with self.assertRaises(PermissionError):
            smoke.check_worker(self.bin)
