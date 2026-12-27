"""Corrected study inputs of the 993 Turbo carrier (2026-12-23): the width is the recorded body dimension,
photo estimates are marked and bounded (decision 0026), every other unmeasured value stays null, and the loads
are the old ones turned onto the car."""
from __future__ import annotations

import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INPUTS = json.loads((ROOT / "parts/993-eng-carrier-0001/source/web-geometry-20261223/study-inputs.json")
                    .read_text(encoding="utf-8"))


def load(path: str) -> dict:
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


class CorrectedStudyInputs(unittest.TestCase):
    def test_nothing_is_presented_as_measured_or_released(self):
        self.assertIn("not measurements", INPUTS["status"])
        self.assertEqual(INPUTS["fills_measurement_plan_dimensions"], [])
        self.assertFalse(INPUTS["manufacturing_authorized"])
        record = load("catalog/parts/993-eng-carrier-0001.json")
        self.assertEqual(record["validation"]["status"], INPUTS["catalogue_status"])
        self.assertEqual(record["classification"]["safety_class"], INPUTS["safety_class"])
        for item in INPUTS["open"]:
            self.assertIsNone(item["study_value_mm"], item["id"])
            self.assertTrue(item["why"])

    def test_span_is_the_recorded_body_dimension(self):
        span = INPUTS["span"]
        value = next(v for v in load(span["source"])["declared_values"] if v["value_id"] == span["value_id"])
        self.assertEqual(value["details"]["nominal_mm"], span["study_value_mm"])
        self.assertFalse(value["details"]["functional_geometry_admitted"])
        low, high = span["study_range_mm"]
        self.assertTrue(low < span["study_value_mm"] < high)

    def test_photo_estimates_are_marked_bounded_and_limited_to_the_decision(self):
        photo = INPUTS["photo_estimates"]
        self.assertIn("not measurements", photo["status"])
        decision = (ROOT / photo["decision"]).read_text(encoding="utf-8")
        self.assertIn("**Accepted** by the project owner", decision)
        self.assertIn("`photo_estimates`", decision)
        groups = {name: group for name, group in photo.items() if isinstance(group, dict)}
        self.assertEqual(set(groups), {"bolt_pattern", "bend"}, "the decision admits no other group")
        low, high = (value / INPUTS["span"]["study_value_mm"] for value in INPUTS["span"]["study_range_mm"])
        for group in groups.values():
            for name, value in group["values_mm"].items():
                with self.subTest(value=name):
                    start, end = value["cover"]
                    self.assertGreater(value["margin"], 0)
                    self.assertLessEqual(start, value["estimate"] * low - value["margin"])
                    self.assertGreaterEqual(end, value["estimate"] * high + value["margin"])
                    self.assertTrue(start <= value["study"] <= end)

    def test_previous_values_are_quoted_from_the_old_studies(self):
        previous = {item["id"]: item["previous_mm"] for item in INPUTS["open"]}
        previous["bolt_pattern"] = INPUTS["photo_estimates"]["bolt_pattern"]["previous_mm"]
        for name in ("V5", "V6f", "current_candidate", "R2"):
            with self.subTest(study=name):
                study = load(INPUTS["previous_inputs"][name])
                g, key = study["geometry"], "V5" if name == "V5" else "V6f"
                self.assertEqual(study["axes"], INPUTS["loads"]["previous_axes"])
                self.assertEqual(g["end_centres_x_mm"][1] - g["end_centres_x_mm"][0], INPUTS["span"]["previous_mm"])
                xs, ys = zip(*g["central_bolt_centres_xy_mm"])
                self.assertEqual([max(xs) - min(xs), max(ys) - min(ys)], previous["bolt_pattern"][key])
                self.assertEqual(2 * g["end_bore_radius_mm"], previous["upper_tube_opening"][key])

    def test_loads_are_the_old_ones_turned_onto_the_car(self):
        loads, rows = INPUTS["loads"], INPUTS["loads"]["rotation"]
        a, b, c = rows
        cross = [b[1] * c[2] - b[2] * c[1], b[2] * c[0] - b[0] * c[2], b[0] * c[1] - b[1] * c[0]]
        self.assertEqual(sum(x * y for x, y in zip(a, cross)), 1, "a rotation, not a mirror")
        old = load(INPUTS["previous_inputs"]["V5"])["load_cases"]
        self.assertEqual({case["name"] for case in loads["cases"]}, set(old))
        for case in loads["cases"]:
            for quantity in ("force_N", "moment_Nmm"):
                with self.subTest(case=case["name"], quantity=quantity):
                    before = case["previous_" + quantity]
                    self.assertEqual(before, old[case["name"]][quantity])
                    self.assertEqual(case[quantity], [sum(m * v for m, v in zip(row, before)) for row in rows])
        gravity = next(case for case in loads["cases"] if case["name"] == "gravity")
        self.assertEqual([i for i, v in enumerate(gravity["force_N"]) if v], [1], "gravity acts along the end tubes")


if __name__ == "__main__":
    unittest.main()
