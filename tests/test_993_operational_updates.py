"""State transitions on the synthetic 993 Turbo fan replay."""

import json
import tempfile
import unittest
from collections import Counter
from pathlib import Path
from unittest.mock import patch

from scripts import replay_operational_twin as replay
from scripts import replay_operational_updates as updates


class UpdateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.receipt = updates.replay_updates()
        cls.events = cls.receipt["events"]

    def test_only_complete_consistent_frames_can_advance(self):
        self.assertEqual(len(self.events), 171)
        self.assertEqual(Counter(e["action"] for e in self.events),
                         {"advance": 82, "hold": 43, "rollback": 1, "quarantine": 45})
        for i, reason in [(20, "T_OUT:missing"), (31, "T_IN:stale"),
                          (75, "DP_FAN:source_outlier"), (90, "N_FAN:sensor_fault"),
                          (97, "T_OUT:stale")]:
            event = self.events[i]
            self.assertIn(reason, event["reasons"])
            self.assertEqual(event["action"], "hold")
            self.assertEqual(event["state_frame"], self.events[i - 1]["state_frame"])

    def test_discrepancy_freezes_the_model_and_keeps_the_last_checkpoint(self):
        self.assertEqual(self.events[125]["action"], "rollback")
        self.assertIn("N_FAN:discrepant", self.events[125]["reasons"])
        self.assertTrue(all(e["state_frame"] == 110 for e in self.events[125:]))
        self.assertFalse(self.receipt["parameter_updates"])
        self.assertEqual(self.receipt["physical_correlation"], "blocked")

    def test_rollback_revokes_provisional_frames_without_erasing_them(self):
        frames = replay.contract.load_json(replay.repo_path(
            replay.contract.load_json(replay.DEFAULT_RUN)["report"]))["frames"]
        frames[60]["outputs"]["N_FAN"]["verdict"] = "discrepant"
        events = list(updates._transitions(frames))
        self.assertEqual(events[59]["state_frame"], 59)
        self.assertEqual(events[60]["action"], "rollback")
        self.assertEqual(events[60]["state_frame"], 40)
        self.assertEqual(events[-1]["state_frame"], 40)

    def test_unreviewed_run_or_stale_result_cannot_update(self):
        with patch.object(replay.contract, "load_json", return_value={"specimen_id": "other"}):
            with self.assertRaisesRegex(replay.ReplayRejected, "RUN_MISMATCH"):
                updates.replay_updates()
        with patch.object(replay, "render", return_value="stale"):
            with self.assertRaisesRegex(replay.ReplayRejected, "REPLAY_MISMATCH"):
                updates.replay_updates()

    def test_receipt_is_reproducible_and_never_overwritten(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "receipt.json"
            updates.write_receipt(path)
            with self.assertRaises(FileExistsError):
                updates.write_receipt(path)
            self.assertEqual(json.loads(path.read_text()), self.receipt)
