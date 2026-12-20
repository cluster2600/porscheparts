import json
import unittest
from copy import deepcopy

from scripts.validate_reference import ROOT, known_source_ids, validate_file


class ReferenceValidationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.path = ROOT / "catalog" / "reference" / "993-declared-part-data.json"
        cls.payload = json.loads(cls.path.read_text(encoding="utf-8"))
        cls.sources = known_source_ids()

    def test_shipped_data_is_valid(self) -> None:
        self.assertEqual(validate_file(self.payload, self.sources), [])

    def test_every_entry_names_a_registered_source(self) -> None:
        for entry in self.payload["entries"]:
            self.assertIn(entry["source_id"], self.sources, entry["entry_id"])

    def test_unregistered_source_is_rejected(self) -> None:
        payload = deepcopy(self.payload)
        payload["entries"][0]["source_id"] = "SRC-DOES-NOT-EXIST"

        errors = validate_file(payload, self.sources)

        self.assertTrue(any("is not a registered source" in error for error in errors))

    def test_entry_without_any_fact_is_rejected(self) -> None:
        payload = deepcopy(self.payload)
        entry = payload["entries"][0]
        entry.pop("mass_kg", None)
        entry.pop("dimensions_mm", None)
        entry.pop("material", None)

        errors = validate_file(payload, self.sources)

        self.assertTrue(any("neither mass, dimensions nor material" in error for error in errors))

    def test_counted_entry_must_name_its_variants(self) -> None:
        payload = deepcopy(self.payload)
        payload["entries"][0].pop("variants")
        self.assertTrue(any("variants: required" in error for error in validate_file(payload, self.sources)))
        payload["entries"][0]["variants"] = ["Turbo", "unspecified"]
        self.assertTrue(any("cannot be combined" in error for error in validate_file(payload, self.sources)))
        payload["entries"][0]["variants"] = ["Turbo-ish"]
        self.assertTrue(any("expected distinct values" in error for error in validate_file(payload, self.sources)))

    def test_turbo_only_entries_are_tagged_turbo(self) -> None:
        for entry in self.payload["entries"]:
            if "TURBO" in entry["entry_id"] and "variants" in entry:
                self.assertEqual(entry["variants"], ["Turbo"], entry["entry_id"])

    def test_invalid_mass_is_rejected(self) -> None:
        payload = deepcopy(self.payload)
        for mass in (-1, True, float("nan"), float("inf"), 10**400):
            with self.subTest(mass=mass):
                payload["entries"][0]["mass_kg"] = mass
                errors = validate_file(payload, self.sources)
                self.assertTrue(any("mass_kg" in error for error in errors))

    def test_additional_declared_dimensions_require_positive_values(self) -> None:
        payload = deepcopy(self.payload)
        entry = next(
            item
            for item in payload["entries"]
            if item["entry_id"] == "993-INTERCOOLER-PRESSURE-HOSE-KIT-FVD"
        )
        entry["additional_declared_dimensions"]["connection_length_mm"] = -1

        errors = validate_file(payload, self.sources)

        self.assertTrue(
            any("connection_length_mm" in error and "positive" in error for error in errors)
        )

    def test_non_physical_diameter_pair_must_be_quarantined(self) -> None:
        payload = deepcopy(self.payload)
        entry = next(
            item
            for item in payload["entries"]
            if item["entry_id"] == "993-INTERCOOLER-TA-TECHNIX-CORE-MODULE"
        )
        entry["additional_declared_dimensions"]["status"] = "accepted"

        errors = validate_file(payload, self.sources)

        self.assertTrue(
            any("must be quarantined" in error for error in errors)
        )

    def test_parts_that_delete_safety_carry_a_caveat(self) -> None:
        """Doors, roof, seat, steering wheel and ventilation must warn the reader."""
        flagged = {"993-DOOR-COMPLETE", "993-ROOF-SKIN", "993-VENTILATION-SET", "993-SEAT", "993-STEERING-WHEEL"}
        for entry in self.payload["entries"]:
            if entry["entry_id"] in flagged:
                self.assertIn("caveat", entry, entry["entry_id"])


if __name__ == "__main__":
    unittest.main()


class SkeletonValidationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.path = ROOT / "catalog" / "reference" / "993-assembly-skeleton.json"
        cls.payload = json.loads(cls.path.read_text(encoding="utf-8"))

    def test_skeleton_is_valid(self) -> None:
        self.assertEqual(validate_file(self.payload, set()), [])

    def test_counts_add_up(self) -> None:
        total = sum(system["reference_count"] for system in self.payload["systems"])
        self.assertEqual(self.payload["reference_count"], total)

    def test_skeleton_refuses_catalogue_detail(self) -> None:
        """The aggregate must not become a copy of someone else's catalogue."""
        payload = deepcopy(self.payload)
        payload["systems"][0]["illustrations"][0]["oemReference"] = "993 115 021 53"

        errors = validate_file(payload, set())

        self.assertTrue(any("must not carry catalogue detail" in error for error in errors))
