"""Synthetic metadata exercises the fan campaign checks without acquiring data."""
import copy
import unittest

from scripts import check_993_fan_campaign as campaign
from scripts import validate_operational_twin as contract


class FanCampaignTests(unittest.TestCase):
    def setUp(self):
        self.bundle = contract.load_bundle()
        specimen = self.bundle["slice_contract"]["specimen"]
        specimen.update(identity_class="anonymous_physical_specimen", specimen_id="SPEC-TEST-1")
        register = self.bundle["calibration_register"]
        register["data_class"] = self.bundle["parameter_set"]["data_class"] = "measured"
        for instrument in register["instruments"]:
            instrument.update(certificate_status="private_certificate_hashed", certificate_sha256="a" * 64)
        obs = self.bundle["observation_set"]
        obs["specimen_id"] = specimen["specimen_id"]
        obs["provenance"].update(data_class="measured", generator=None, label="Metadata test",
                                 raw_data={"storage": "private_evidence_release", "note": "test only"})
        obs["provenance"]["source_rights"].update(publication="private", contributor_consent_ref="TEST-1")
        for channel in obs["channels"]:
            channel["samples_ref"] = {"count": len(channel.pop("samples")), "sha256": ""}
        self.sessions = []
        self.plan = {}
        for i, role in enumerate(("calibration", "validation", "update_review"), 1):
            bundle = copy.deepcopy(self.bundle)
            session = bundle["observation_set"]
            session["observation_set_id"] = f"OBS-TEST-{i}"
            session["timebase"]["epoch_utc"] = f"2026-08-0{i}T00:00:00Z"
            for channel in session["channels"]:
                channel["samples_ref"]["sha256"] = contract.canonical_sha256([i, channel["channel_id"]])
            self.plan[role] = [session["observation_set_id"]]
            self.sessions.append(bundle)
        self.freeze()

    def freeze(self):
        for bundle in self.sessions:
            obs = bundle["observation_set"]
            obs["model_binding"]["parameter_set_sha256"] = contract.canonical_sha256(bundle["parameter_set"])
            obs["calibration_register"]["sha256"] = contract.canonical_sha256(bundle["calibration_register"])
        for kind in ("slice_contract", "calibration_register"):
            self.plan[kind + "_sha256"] = contract.canonical_sha256(self.sessions[0][kind])
        self.digest = contract.canonical_sha256(self.plan)
        self.log = {b["observation_set"]["observation_set_id"]: contract.canonical_sha256(b["observation_set"])
                    for b in self.sessions}

    def check(self):
        return campaign.check(self.plan, self.digest, self.log, self.sessions)

    def test_swapped_session_ids_do_not_change_group_membership(self):
        a, b = [s["observation_set"] for s in self.sessions[:2]]
        key = "observation_set_id"
        a[key], b[key] = b[key], a[key]
        with self.assertRaisesRegex(ValueError, "acquisition log"):
            self.check()

    def test_disjoint_sessions_in_any_order(self):
        self.sessions.reverse()
        self.assertEqual(self.check(), 3)

    def test_steady_windows_cannot_share_an_endpoint_within_one_session(self):
        windows = self.sessions[1]["observation_set"]["operating_case"]["steady_windows_s"]
        windows[1][0] = windows[0][1]
        self.freeze()
        with self.assertRaisesRegex(ValueError, "invalid observation"):
            self.check()

    def test_validation_session_cannot_change_a_parameter_unit(self):
        parameters = self.sessions[1]["parameter_set"]["parameters"]
        next(p for p in parameters if p["name"] == "dp_ref")["unit"] = "kPa"
        self.freeze()
        with self.assertRaisesRegex(ValueError, "invalid observation"):
            self.check()

    def test_zero_reference_pressure_invalidates_even_matching_sessions(self):
        for session in self.sessions:
            parameters = session["parameter_set"]["parameters"]
            next(p for p in parameters if p["name"] == "dp_ref")["value"] = 0
        self.freeze()
        with self.assertRaisesRegex(ValueError, "invalid observation"):
            self.check()

    def test_cannot_reassign_or_reuse_a_session(self):
        self.plan["validation"], self.plan["calibration"] = self.plan["calibration"], self.plan["validation"]
        with self.assertRaisesRegex(ValueError, "digest"):
            self.check()
        self.plan["validation"] = self.plan["calibration"]
        self.freeze()
        with self.assertRaisesRegex(ValueError, "duplicate"):
            self.check()

    def test_missing_or_repeated_observations(self):
        last = self.sessions.pop()
        with self.assertRaisesRegex(ValueError, "missing"):
            self.check()
        self.sessions.extend([last, last])
        with self.assertRaisesRegex(ValueError, "unexpected"):
            self.check()

    def test_newline_cannot_make_a_second_session_id(self):
        alias = self.plan["calibration"][0] + "\n"
        self.plan["validation"] = [alias]
        self.sessions[1]["observation_set"]["observation_set_id"] = alias
        self.freeze()
        with self.assertRaisesRegex(ValueError, "planned session"):
            self.check()

    def test_relabelled_channel_rejected(self):
        refs = [s["observation_set"]["channels"][0]["samples_ref"] for s in self.sessions]
        for suffix in ("", "\n"):
            with self.subTest(suffix=suffix):
                refs[2]["sha256"] = refs[0]["sha256"] + suffix
                self.freeze()
                with self.assertRaisesRegex(ValueError, "reused"):
                    self.check()

    def test_sessions_share_an_endpoint(self):
        self.sessions[1]["observation_set"]["timebase"]["epoch_utc"] = "2026-08-01T00:02:50Z"
        self.freeze()
        with self.assertRaisesRegex(ValueError, "overlap"):
            self.check()

    def test_synthetic_identity_cannot_be_relabelled_as_measurement(self):
        self.sessions[0]["slice_contract"]["specimen"]["identity_class"] = "synthetic_placeholder"
        self.freeze()
        with self.assertRaisesRegex(ValueError, "specimen"):
            self.check()

    def test_newline_cannot_hide_the_placeholder_specimen(self):
        placeholder = contract.load_json(contract.BUNDLE["slice_contract"])["specimen"]["specimen_id"]
        for bundle in self.sessions:
            bundle["slice_contract"]["specimen"]["specimen_id"] = placeholder + "\n"
            bundle["observation_set"]["specimen_id"] = placeholder + "\n"
        self.freeze()
        with self.assertRaisesRegex(ValueError, "specimen"):
            self.check()

    def test_certificate_must_cover_the_last_sample(self):
        for bundle in self.sessions:
            bundle["calibration_register"]["instruments"][0]["valid_until_utc"] = "2026-08-03T00:02:49Z"
        self.freeze()
        with self.assertRaisesRegex(ValueError, "certificate"):
            self.check()

    def test_changed_specimen_or_instrument_rejected(self):
        for kind in ("slice_contract", "calibration_register"):
            with self.subTest(kind=kind):
                self.sessions[1][kind]["schema_version"] = "1.0.1"
                with self.assertRaisesRegex(ValueError, "frozen " + kind):
                    self.check()
                self.sessions[1][kind]["schema_version"] = "1.0.0"

    def test_missing_consent_rejected_by_the_observation_contract(self):
        self.sessions[0]["observation_set"]["provenance"]["source_rights"]["contributor_consent_ref"] = None
        with self.assertRaisesRegex(ValueError, "invalid observation"):
            self.check()
