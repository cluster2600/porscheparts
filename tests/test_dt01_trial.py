"""Synthetic comparison arithmetic only. These values are not vehicle evidence."""
import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TWIN = ROOT / "twins/993-cabin-dashboard-switch-0001"
FIXTURES = ROOT / "tests/fixtures/dt01-switch-fit"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


class TrialComparisonTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name)
        self.source = FIXTURES / "corner-pass-measurements.json"
        prediction = FIXTURES / "corner-pass-report.json"
        metrics = json.loads(prediction.read_bytes())["metrics"]
        self.plan = {
            "pair_sha256": "1" * 64, "setup_sha256": "2" * 64,
            "prediction_sha256": digest(prediction), "checker_sha256": digest(TWIN / "source/check_fit.py"),
            "contract_sha256": digest(TWIN / "interface-contract.json"),
            "limits": {name: {"repeats": 2, "tolerance_mm": 0.1} for name in metrics},
        }
        self.values = {k: [[v["nominal_margin_mm"], 0.02] for _ in range(2)] for k, v in metrics.items()}
        self.trial = {"pair_sha256": self.plan["pair_sha256"], "setup_sha256": self.plan["setup_sha256"],
                      "stopped": False, "observations_mm": self.values}
        self.freeze()

    def freeze(self):
        self.frozen = hashlib.sha256(json.dumps(self.plan).encode()).hexdigest()
        self.trial["plan_sha256"] = self.frozen

    def compare(self, code, message=None):
        plan, obs, out = (self.base / name for name in ("plan", "trial", "report"))
        plan.write_text(json.dumps(self.plan), encoding="utf-8")
        obs.write_text(json.dumps(self.trial), encoding="utf-8")
        run = subprocess.run([sys.executable, str(TWIN / "source/compare_trial.py"),
                              "--measurements", str(self.source), "--plan", str(plan),
                              "--plan-sha256", self.frozen, "--observations", str(obs), "--out", str(out)],
                             capture_output=True, text=True)
        self.assertEqual(run.returncode, code, run.stderr)
        if message:
            self.assertIn(message, run.stderr)
            self.assertFalse(out.exists())
            return
        report = json.loads(out.read_bytes())
        self.assertEqual(report["plan_sha256"], digest(plan))
        self.assertEqual(report["observations_sha256"], digest(obs))
        self.assertIsNone(report["reviewer_verdict"])
        self.assertEqual(report["physical_fit_status"], "not_established")
        return report

    def test_inclusive_limit_with_both_residual_signs(self):
        self.values["horizontal_clearance"] = [[0.92, 0.02], [1.08, 0.02]]
        report = self.compare(0)
        self.assertEqual(report["result"], "within_limits")
        self.assertEqual(len(report["metrics"]), 7)
        trials = report["metrics"]["horizontal_clearance"]["repeats"]
        self.assertEqual([r["residual_mm"] for r in trials], [-0.08, 0.08])

    def test_zero_guaranteed_gap_and_outlier_are_both_retained(self):
        self.values["horizontal_clearance"][0] = [1.081, 0.02]
        self.plan["limits"]["rear_clearance"]["tolerance_mm"] = 100
        self.freeze()
        self.values["rear_clearance"][1] = [0.1, 0.1]
        report = self.compare(2)
        self.assertEqual(report["result"], "outside_limits")
        self.assertEqual(len(report["metrics"]), 7)
        self.assertFalse(report["metrics"]["horizontal_clearance"]["repeats"][0]["within_limits"])
        self.assertFalse(report["metrics"]["rear_clearance"]["repeats"][1]["within_limits"])

    def test_stop_before_complete_observations(self):
        self.trial.update(stopped=True, observations_mm={})
        self.assertEqual(self.compare(2)["result"], "stopped")

    def test_stop_keeps_and_validates_partial_observations(self):
        self.trial["stopped"] = True
        for observations, reason in ((None, "observables"), ({"unknown": []}, "observables"),
                                     ({"clip_reach": [[2, -0.2]]}, "positive uncertainty"),
                                     ({"clip_reach": [[2, 0.2]] * 3}, "repeat count")):
            self.trial["observations_mm"] = observations
            self.compare(1, reason)
        self.trial["observations_mm"] = {"clip_reach": [[2, 0.2]]}
        report = self.compare(2)
        self.assertEqual(report["result"], "stopped")
        self.assertEqual(report["metrics"]["clip_reach"]["repeats"][0]["observed_mm"], 2)

    def test_positive_uncertainty_cannot_vanish_at_the_tolerance_limit(self):
        self.values["horizontal_clearance"][0] = [1.1, 1e-30]
        self.assertEqual(self.compare(2)["result"], "outside_limits")

    def test_refuses_refrozen_limits_without_independent_digest(self):
        self.plan["limits"]["clip_reach"]["tolerance_mm"] = 99
        self.compare(1, "independent review digest")

    def test_refuses_wrong_pair_setup_or_trial(self):
        for field in ("pair_sha256", "setup_sha256", "plan_sha256"):
            original = self.trial[field]
            self.trial[field] = "a" * 64
            self.compare(1, "Wrong plan" if field == "plan_sha256" else field)
            self.trial[field] = original

    def test_refuses_changed_inputs_even_with_rebound_plan(self):
        for name in ("contract", "checker", "prediction"):
            key = name + "_sha256"
            original = self.plan[key]
            self.plan[key] = "f" * 64
            self.freeze()
            self.compare(1, "Changed " + name)
            self.plan[key] = original
        self.source = FIXTURES / "corner-interference-measurements.json"
        self.plan["prediction_sha256"] = digest(FIXTURES / "corner-interference-report.json")
        self.freeze()
        self.compare(1, "failed prediction")

    def test_require_every_limit_repeat_and_uncertainty(self):
        for value in (None, 0, True):
            self.plan["limits"]["clip_reach"]["tolerance_mm"] = value
            self.freeze()
            self.compare(1, "invalid repeat count or limit")
        self.plan["limits"]["clip_reach"]["tolerance_mm"] = 0.1
        self.freeze()
        for value in (None, 0, -1, True):
            self.values["clip_reach"][0][1] = value
            self.compare(1, "positive uncertainty")
        self.values["clip_reach"].pop()
        self.compare(1, "repeat count differs")
        del self.values["clip_reach"]
        self.compare(1, "Missing or extra")
        del self.plan["limits"]["clip_reach"]
        self.freeze()
        self.compare(1, "seven limits")
