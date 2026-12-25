"""Replay the two retained Foundation 14 cases without running OpenFOAM."""
import json
from pathlib import Path
import runpy
import tarfile
import tempfile
import unittest

FAN = Path(__file__).resolve().parents[1] / "twins/993-engine-cooling-fan-system-f0"
CFD = FAN / "results/program-20261003/cfd"
audit = runpy.run_path(str(FAN / "source/audit_completed_cfd.py"))["audit"]


class CompletedFanAuditTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        with tarfile.open(CFD / "native-receipts.tar.gz") as archive:
            archive.extractall(self.root, filter="data")
        self.case = self.root / "control-full-frame-flow"
        self.log = self.case / "log.foamRun"

    def test_both_rejected_cases_replay_exactly(self):
        for name in ("control", "pitch42"):
            with self.subTest(case=name):
                expected = json.loads((CFD / f"{name}-audit.json").read_text())
                self.assertEqual(audit(self.root / f"{name}-full-frame-flow"), expected)

    def test_restart_state_cannot_supply_the_missing_iteration(self):
        # A restart at 1801 writes that initial state plus 199 solved iterations.
        for table in (self.case / "postProcessing").glob("*/*/*.dat"):
            rows = table.read_text().splitlines()
            table.write_text("\n".join(rows[-200:]) + "\n")
        text = self.log.read_text()
        restart = text.index("Time = 1802s")
        for prefix in ("", text[:restart] + "\nEnd\n",
                       text[:restart] + "\nCreate time\nCreate mesh for time = 1801\nStarting time loop\n"):
            with self.subTest(previous_run=bool(prefix)):
                self.log.write_text(prefix + text[restart:])
                with self.assertRaisesRegex(ValueError, "windows"):
                    audit(self.case)

    def test_restart_with_two_complete_windows_uses_only_its_own_residuals(self):
        text = self.log.read_text()
        self.log.write_text(text + text[text.index("Time = 1801s"):])
        self.assertEqual(audit(self.case)["last_iteration"], 2000)

    def test_unfinished_restart_cannot_borrow_a_previous_exit(self):
        text = self.log.read_text()
        for tail in ("Time = 2001s", "Create time", "Starting time loop"):
            with self.subTest(tail=tail):
                self.log.write_text(text + "\n" + tail + "\n")
                with self.assertRaisesRegex(ValueError, "after the last normal completion"):
                    audit(self.case)

    def test_integral_tables_cannot_lag_the_log(self):
        text = self.log.read_text()
        self.log.write_text(text.replace("\nEnd\n", "\nTime = 2001s\nEnd\n"))
        with self.assertRaisesRegex(ValueError, "windows"):
            audit(self.case)

    def test_each_window_requires_all_solves_including_pressure_correctors(self):
        text = self.log.read_text()
        for iteration, field in ((1801, "Ux"), (1801, "p"), (1999, "p")):
            with self.subTest(iteration=iteration, field=field):
                before, header, after = text.partition(f"Time = {iteration}s")
                self.log.write_text(before + header + after.replace(f"Solving for {field},", "Missing solve,", 1))
                with self.assertRaisesRegex(ValueError, "Incomplete residual iteration"):
                    audit(self.case)

    def test_summary_must_describe_the_final_completed_run(self):
        path = self.case / "flow-summary.json"
        summary = json.loads(path.read_text())
        for key, value in (("last_iteration", 1999), ("normal_solver_exit", False),
                           ("initial_residual_acceptance_limits", dict(summary["initial_residual_acceptance_limits"], p=1)),
                           ("numerical_window_checks_passed", 0), ("nonlinear_residual_checks_passed", 0),
                           ("mean_outlet_m3_s", float("nan"))):
            with self.subTest(field=key):
                path.write_text(json.dumps({**summary, key: value}))
                with self.assertRaises(ValueError):
                    audit(self.case)
