"""Tests for the ROW profile of the 993 reference envelope (issue #465).

The ROW profile is read from the Row column of the page-checked dimension sheet
(catalog/manual/page-checked/993-workshop-manual-group0-dimensions.json). These
tests check that the generator reproduces the checked-in files, that no ROW
value is a USA value, and that the validator refuses a tampered profile. They
check consistency with the record, never dimensional accuracy.
"""

from __future__ import annotations

import copy
import json
import unittest

from scripts import generate_twin_envelope as generator
from scripts import validate_twin as validator


def _load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def _measurements() -> dict:
    rows = _load(validator.MEASUREMENTS)["declared_values"]
    return {row["value_id"]: row for row in rows}


class TwinEnvelopeRowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.manifest = _load(validator.MANIFEST)
        cls.page_checked = _load(validator.PAGE_CHECKED)
        cls.cells = validator.page_checked_rows(cls.page_checked)
        cls.measurements = _measurements()

    def errors(self, payload) -> list[str]:
        return validator.validate(payload, self.measurements, self.page_checked)

    def test_generator_reproduces_the_checked_in_files(self) -> None:
        outputs = generator.build()
        self.assertEqual(
            set(outputs),
            {generator.DEFAULT_SCAD, generator.DEFAULT_ROW_SCAD, generator.DEFAULT_MANIFEST},
        )
        for path, content in outputs.items():
            with self.subTest(path=path.name):
                self.assertEqual(path.read_text(encoding="utf-8"), content)

    def test_row_profile_matches_the_row_column_of_the_page_checked_record(self) -> None:
        profile = self.manifest["variant_profiles"]["ROW"]
        self.assertEqual(profile["status"], "built")
        self.assertEqual(profile["page_reference"], generator.ROW_PAGE_REFERENCE)
        for name, record_id in generator.ROW_PARAMETERS.items():
            with self.subTest(parameter=name):
                cell = self.cells[record_id]
                parameter = profile["parameters"][name]
                self.assertEqual(cell["column"], "Row")
                self.assertEqual(cell["chassis"], "standard")
                self.assertEqual(cell["status"], "page_checked")
                self.assertEqual(parameter["value_mm"], cell["value"])
                self.assertEqual(parameter["value_text"], cell["value_text"])
                self.assertEqual(parameter.get("source_measurement_id"), cell.get("measurement_value_id"))
        self.assertEqual(
            {name: profile["parameters"][name]["value_mm"] for name in generator.ROW_PARAMETERS},
            {
                "length_mm": 4245.0,
                "width_mm": 1735.0,
                "height_mm": 1300.0,
                "wheelbase_mm": 2272.0,
                "front_track_mm": 1405.0,
                "rear_track_mm": 1444.0,
                "ground_clearance_mm": 110.0,
            },
        )

    def test_row_length_height_and_clearance_are_not_the_usa_values(self) -> None:
        usa = self.manifest["parameters"]
        row = self.manifest["variant_profiles"]["ROW"]["parameters"]
        self.assertEqual(
            (usa["length_mm"]["value_mm"], usa["height_mm"]["value_mm"], usa["ground_clearance_mm"]["value_mm"]),
            (4260.0, 1315.0, 120.0),
        )
        for name in ("length_mm", "height_mm", "ground_clearance_mm"):
            with self.subTest(parameter=name):
                self.assertNotEqual(row[name]["value_mm"], usa[name]["value_mm"])

    def test_sport_chassis_values_are_informational_only(self) -> None:
        profile = self.manifest["variant_profiles"]["ROW"]
        sport = profile["sport_chassis_informational"]
        self.assertEqual(sport["height_mm"]["value_mm"], 1285.0)
        self.assertEqual(sport["ground_clearance_mm"]["value_mm"], 90.0)
        used = {parameter["value_mm"] for parameter in profile["parameters"].values()}
        self.assertNotIn(1285.0, used)
        self.assertNotIn(90.0, used)

    def test_the_checked_in_manifest_validates(self) -> None:
        self.assertEqual(self.errors(self.manifest), [])

    def test_a_tampered_row_value_is_refused(self) -> None:
        payload = copy.deepcopy(self.manifest)
        payload["variant_profiles"]["ROW"]["parameters"]["length_mm"]["value_mm"] = 4260.0
        self.assertTrue(any("length_mm.value_mm" in error for error in self.errors(payload)))

    def test_a_row_parameter_citing_a_usa_cell_is_refused(self) -> None:
        payload = copy.deepcopy(self.manifest)
        cell = self.cells["usa_height"]
        payload["variant_profiles"]["ROW"]["parameters"]["height_mm"].update(
            {
                "page_checked_id": "usa_height",
                "value_mm": float(cell["value"]),
                "value_text": cell["value_text"],
                "source_measurement_id": cell["measurement_value_id"],
            }
        )
        self.assertTrue(any("USA-column cell" in error for error in self.errors(payload)))

    def test_a_row_parameter_citing_a_sport_chassis_cell_is_refused(self) -> None:
        payload = copy.deepcopy(self.manifest)
        cell = self.cells["row_height_sport_chassis"]
        payload["variant_profiles"]["ROW"]["parameters"]["height_mm"].update(
            {
                "page_checked_id": "row_height_sport_chassis",
                "value_mm": float(cell["value"]),
                "value_text": cell["value_text"],
                "source_measurement_id": cell["measurement_value_id"],
            }
        )
        self.assertTrue(any("sport-chassis cell" in error for error in self.errors(payload)))

    def test_a_page_checked_cell_that_disagrees_with_the_register_is_refused(self) -> None:
        record = copy.deepcopy(self.page_checked)
        cell = next(row for row in record["records"] if row["id"] == "row_width")
        cell["measurement_value_id"] = "MNL-TECH-0022"
        errors = validator.validate(self.manifest, self.measurements, record)
        self.assertTrue(any("disagrees with the page-checked cell" in error for error in errors))

    def test_the_generator_refuses_a_row_profile_built_from_a_usa_cell(self) -> None:
        record = copy.deepcopy(self.page_checked)
        cell = next(row for row in record["records"] if row["id"] == "row_length")
        cell["column"] = "USA"
        with self.assertRaisesRegex(ValueError, "not a Row-column cell"):
            generator.collect_row(record)

    def test_the_cage_keeps_its_reference_only_limits(self) -> None:
        self.assertIsNone(self.manifest["geometry"]["accuracy_mm"])
        self.assertEqual(self.manifest["geometry"]["derived_files"], [])
        self.assertIs(self.manifest["validation"]["fitment_claim"], False)
        self.assertIs(self.manifest["validation"]["engineering_use"], False)
        self.assertEqual(self.manifest["variant"], "USA")


if __name__ == "__main__":
    unittest.main()
