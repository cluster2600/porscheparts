import copy
import importlib.util
import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/validate_am_pipeline.py"
POLICY = ROOT / "catalog/manufacturing/am-validation-policy.json"


def load_module():
    spec = importlib.util.spec_from_file_location("validate_am_pipeline", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class AmValidationPipelineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.module = load_module()
        cls.policy = json.loads(POLICY.read_text(encoding="utf-8"))

    def test_every_lpbf_or_dmls_candidate_is_tracked(self) -> None:
        self.assertEqual(self.module.validate(self.policy), [])
        self.assertEqual(set(self.policy["tracked_part_ids"]), set(self.module.am_parts()))

    def test_new_untracked_candidate_fails_closed(self) -> None:
        policy = copy.deepcopy(self.policy)
        policy["tracked_part_ids"].pop()
        self.assertTrue(any("untracked_am_parts" in item for item in self.module.validate(policy)))

    def test_default_cannot_supply_part_specific_statuses(self) -> None:
        for status in ("passed", "completed_screening", "blocked_missing_input", "not_applicable"):
            with self.subTest(status=status):
                policy = copy.deepcopy(self.policy)
                policy["part_overrides"] = {}
                policy["default_stage_statuses"] = dict.fromkeys(policy["default_stage_statuses"], status)
                self.assertTrue(any("not_started" in error for error in self.module.validate(policy)))

    def test_process_card_cannot_be_removed_or_made_optional(self) -> None:
        for remove in (True, False):
            with self.subTest(remove=remove):
                policy = copy.deepcopy(self.policy)
                stage = policy["stage_definitions"][3]
                if remove:
                    policy["stage_definitions"].remove(stage)
                    del policy["default_stage_statuses"][stage["stage_id"]]
                    for part in policy["part_overrides"].values():
                        part["stages"].pop(stage["stage_id"], None)
                else:
                    stage["required_for_release"] = False
                self.assertTrue(any("mandatory" in error for error in self.module.validate(policy)))

    def test_blocked_process_card_needs_a_reason(self) -> None:
        policy = copy.deepcopy(self.policy)
        hook = policy["part_overrides"]["993-ELEC-HEADLAMP-SPRING-HOOK-F0-0001"]
        for reason in (None, 0, False, [], "  "):
            with self.subTest(reason=reason):
                hook["stages"]["04_material_machine_process_card"]["blocker"] = reason
                self.assertTrue(any("needs blocker" in error for error in self.module.validate(policy)))

    def test_release_cannot_skip_required_stages(self) -> None:
        policy = copy.deepcopy(self.policy)
        piston = policy["part_overrides"]["993-ENG-PISTON-CP1-GALLERY-F0-0001"]
        piston["stages"]["11_engineering_release"]["status"] = "passed"
        self.assertTrue(
            any("engineering release precedes required stages" in item for item in self.module.validate(policy))
        )

    def test_waiver_needs_evidence_and_does_not_count_as_a_pass(self) -> None:
        policy = copy.deepcopy(self.policy)
        stages = policy["part_overrides"]["993-ELEC-HEADLAMP-SPRING-HOOK-F0-0001"]["stages"]
        card = stages["04_material_machine_process_card"]
        card.update(status="not_applicable", evidence=[])
        self.assertTrue(any("waiver" in error for error in self.module.validate(policy)))
        for stage in policy["stage_definitions"]:
            stages[stage["stage_id"]] = {"status": "passed", "evidence": ["docs/AM_VALIDATION_PIPELINE.md"]}
        stages["04_material_machine_process_card"]["status"] = "not_applicable"
        self.assertTrue(any("engineering release precedes" in error for error in self.module.validate(policy)))

    def test_completed_stage_needs_existing_evidence(self) -> None:
        policy = copy.deepcopy(self.policy)
        piston = policy["part_overrides"]["993-ENG-PISTON-CP1-GALLERY-F0-0001"]
        piston["stages"]["08_omniverse_simready_asset"]["evidence"] = ["missing.usd"]
        self.assertTrue(any("missing evidence" in item for item in self.module.validate(policy)))


if __name__ == "__main__":
    unittest.main()
