"""Contract tests for the thermal correlation of the 935 head twin (#702).

They read the committed contract and record only; the private mesh and the
solver never reach CI. The verdict is worked out again from the record's
numbers and the contract's rule.
"""

import hashlib
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TWIN = ROOT / "twins" / "935-cylinder-head-cad-twin"
PARAMS = TWIN / "params"
sys.path.insert(0, str(TWIN / "source"))

import thermal_correlation as tc  # noqa: E402

CONTRACT = json.loads((PARAMS / "thermal-correlation-contract.json").read_text())
RECORD = json.loads((PARAMS / "thermal-correlation.json").read_text())


class ContractTests(unittest.TestCase):
    def test_one_calibration_row_and_two_held_out_rows_from_one_published_table(self):
        roles = [r["role"] for r in CONTRACT["operating_points"]]
        self.assertEqual(sorted(roles), ["calibration", "holdout A", "holdout B"])
        for row in CONTRACT["operating_points"]:
            self.assertIn(row["source"], CONTRACT["sources"])
            t = row["published_temperature"]
            self.assertAlmostEqual(t["value_C"], tc.f_to_c(t["value_F"]), places=2)
            self.assertIn("rear-spark-plug-gasket", t["what"])
            self.assertIn(row["id"], CONTRACT["inputs_set_to_the_operating_point"]["air.sink_temperature_C"])
            air_f = row["condition"]["cooling_air_temperature_F"]
            self.assertAlmostEqual(CONTRACT["inputs_set_to_the_operating_point"]["air.sink_temperature_C"][row["id"]],
                                   tc.f_to_c(air_f), places=2)
        for source in CONTRACT["sources"].values():
            self.assertTrue(source["url"].startswith("https://ntrs.nasa.gov/"))
            self.assertEqual(len(source["sha256"]), 64)
            self.assertIn("PUBLIC_USE_PERMITTED", source["terms"])

    def test_one_adjusted_input_inside_a_declared_range_and_a_fixed_transfer(self):
        adj = CONTRACT["adjusted_input"]
        low, high = adj["declared_range"]
        self.assertLess(low, 1.0)
        self.assertGreater(high, 1.0)
        register = {i["id"] for i in json.loads((TWIN / "hypotheses.json").read_text())["items"]}
        for h in adj["hypotheses"] + [CONTRACT["location"]["hypothesis"]]:
            self.assertIn(h, register)
        cal = next(r for r in CONTRACT["operating_points"] if r["role"] == "calibration")
        for row in CONTRACT["operating_points"]:
            if row["role"] != "calibration":
                self.assertAlmostEqual(tc.transfer_factor(CONTRACT, row, cal), 1.14, places=3)
        self.assertGreater(CONTRACT["tolerance"]["holdout_C"], 0.0)
        for word in ("validated", "measured"):
            self.assertIn(word, CONTRACT["never_label"])

    def test_the_operating_point_transfer_is_a_registered_hypothesis_not_a_measurement(self):
        items = {i["id"]: i for i in json.loads((TWIN / "hypotheses.json").read_text())["items"]}
        h20 = items["H20-operating-point-transfer"]
        self.assertNotIn("measured", h20["status"])
        self.assertIn("R-1830", h20["how"])
        self.assertIn("thermal-correlation-contract.json", h20["how"])

    def test_the_fit_starts_at_the_published_loading_and_follows_the_secant(self):
        self.assertEqual(tc.secant_next([], 226.67, 0.05, 1.5), 1.0)
        self.assertEqual(tc.secant_next([(1.0, 300.0)], 226.67, 0.05, 1.5), 0.6)
        f = tc.secant_next([(1.0, 300.0), (0.6, 260.0)], 220.0, 0.05, 1.5)
        self.assertAlmostEqual(f, 0.2)
        self.assertEqual(tc.secant_next([(1.0, 300.0), (0.6, 260.0)], 0.0, 0.05, 1.5), 0.05)   # clipped to the range
        self.assertIsNone(tc.secant_next([(1.0, 300.0), (1.0, 300.0)], 226.67, 0.05, 1.5))     # undefined: the fit stops

    def test_verdict_follows_the_contract(self):
        tol = CONTRACT["tolerance"]["holdout_C"]
        self.assertEqual(tc.verdict(CONTRACT, True, 0.0, tol), "correlated")
        self.assertEqual(tc.verdict(CONTRACT, True, -tol, tol + 0.1), "partly_correlated")
        self.assertEqual(tc.verdict(CONTRACT, True, tol + 0.1, 0.0), "failed")
        self.assertEqual(tc.verdict(CONTRACT, False, 0.0, 0.0), "failed")


class RecordTests(unittest.TestCase):
    def test_the_record_was_solved_under_the_committed_contract(self):
        text = (PARAMS / "thermal-correlation-contract.json").read_bytes()
        self.assertEqual(RECORD["contract"]["sha256"], hashlib.sha256(text).hexdigest())
        self.assertEqual(RECORD["mesh"]["prepared_npz_sha256"], CONTRACT["model"]["mesh"]["prepared_npz_sha256"])

    def test_the_renumbering_is_the_only_change_since_the_contract_was_committed_before_any_solve(self):
        # 988cbb0c is the contract as committed in 1cbf061a, before any solve, when its hypothesis was numbered H16.
        before = "988cbb0cd7aa458f4b5909e4fc92d8746d98a66488e21635ff389fef2587f4f0"
        text = (PARAMS / "thermal-correlation-contract.json").read_bytes()
        self.assertEqual(hashlib.sha256(text.replace(b"H20", b"H16")).hexdigest(), before)
        self.assertEqual(RECORD["contract"]["sha256_as_committed_before_any_solve"], before)
        self.assertEqual(tc.contract_digests(PARAMS), {"current": RECORD["contract"]["sha256"], "before_renumbering": before})
        self.assertNotIn(b"H16", text)

    def test_every_solve_after_the_gate_ran_one_at_a_time(self):
        self.assertTrue(RECORD["execution"]["one_job_at_a_time"])
        self.assertEqual(RECORD["execution"]["threads_per_solve"], 1)
        for row in RECORD["execution"]["side_by_side_repeat"]:
            self.assertLess(abs(row["compared_C_side_by_side"] - row["compared_C_one_at_a_time"]), 0.05)

    def test_each_published_value_names_its_source_and_was_re_read(self):
        pub = RECORD["published_values"]
        for quote in pub["quotes"]:
            source = pub["sources"][quote["source"]]
            self.assertTrue(source["url"].startswith("https://"))
            self.assertTrue(quote["quote"] and quote["where"] and quote["used_for"])
        self.assertEqual(pub["accessed"], "2026-11-22")
        rows = {r["id"]: r for r in CONTRACT["operating_points"]}
        table = {q["used_for"]: q["quote"].split(" | ") for q in pub["quotes"] if q["where"].startswith("Table I, p.")}
        for row in rows.values():
            cells = table["the calibration row" if row["role"] == "calibration" else row["role"]]
            self.assertEqual(int(cells[1]), row["condition"]["engine_speed_rpm"])
            self.assertEqual(float(cells[2]), row["condition"]["manifold_pressure_in_Hg_abs"])
            self.assertEqual(int(cells[3]), row["condition"]["brake_horsepower_nominal"])
            self.assertEqual(int(cells[6]), row["manufacturer_limit_F"])
            self.assertEqual(int(cells[9]), row["published_temperature"]["value_F"])

    def test_the_reference_was_reproduced_before_the_correlation(self):
        gate = RECORD["reproduction_gate"]
        tol = CONTRACT["reproduction_gate"]["tolerance"]
        must = CONTRACT["reproduction_gate"]["must_reproduce"]
        self.assertTrue(gate["passed"])
        self.assertLessEqual(abs(gate["peak_alloy_C"] - must["peak_alloy_C"]), tol["peak_alloy_C"])
        self.assertLessEqual(abs(gate["heat_into_the_assembly_W"] / must["heat_into_the_assembly_W"] - 1.0), tol["heat_relative"])

    def test_the_fit_and_the_residuals_are_what_the_contract_asks(self):
        fit = RECORD["fit"]
        steps = fit["steps"]
        self.assertEqual(steps[0]["gas_side_factor"], 1.0)
        self.assertLessEqual(len(steps), 8)
        low, high = CONTRACT["adjusted_input"]["declared_range"]
        if fit["converged"]:
            self.assertTrue(low <= fit["gas_side_factor"] <= high)
            self.assertLessEqual(abs(steps[-1]["compared_C"] - fit["target_C"]), 1.0)
        rows = {r["id"]: r for r in CONTRACT["operating_points"]}
        for c in RECORD["comparisons"]:
            self.assertAlmostEqual(c["residual_C"], c["model_C"] - c["published_C"], places=1)
            self.assertEqual(c["published_C"], rows[c["row"]]["published_temperature"]["value_C"])
            self.assertEqual(c["compared_C"], max(p["alloy_C"] for p in c["plug_seat"].values()))
            self.assertAlmostEqual(c["air"]["sink_temperature_C"],
                                   CONTRACT["inputs_set_to_the_operating_point"]["air.sink_temperature_C"][c["row"]], places=2)
            self.assertLess(c["energy_imbalance_relative"], 1e-3)
            if c["role"] != "calibration":
                self.assertAlmostEqual(c["gas_side_factor"], fit["gas_side_factor"] * 1.14, delta=2e-3 * fit["gas_side_factor"])
                self.assertEqual(c["within_tolerance"], abs(c["residual_C"]) <= CONTRACT["tolerance"]["holdout_C"])

    def test_the_verdict_and_the_label_follow_from_the_numbers(self):
        res = {c["role"]: c["residual_C"] for c in RECORD["comparisons"]}
        expected = tc.verdict(CONTRACT, RECORD["fit"]["converged"], res.get("holdout A"), res.get("holdout B"))
        self.assertEqual(RECORD["verdict"], expected)
        label = RECORD["label"].lower()
        for word in ("validated", "measured"):
            self.assertNotIn(word, label)
        if expected == "correlated":
            self.assertEqual(RECORD["label"], CONTRACT["label_if_it_passes"])
            self.assertTrue(RECORD["hypotheses_after"]["H12"].startswith("narrowed"))
        else:
            self.assertNotEqual(RECORD["label"], CONTRACT["label_if_it_passes"])
            self.assertEqual(RECORD["hypotheses_after"]["H12"], "kept")
        self.assertEqual(RECORD["hypotheses_after"]["H11"], "kept")

    def test_the_alloy_consequence_states_its_verdict_and_spans_the_candidates(self):
        a = RECORD["alloy_consequence"]
        self.assertEqual(a["verdict"], RECORD["verdict"])
        if RECORD["fit"]["converged"]:
            ks = {(r["row"], r["alloy_conductivity_W_per_mK"]) for r in a["rows"]}
            for row in {r["row"] for r in a["rows"]}:
                self.assertEqual({k for rr, k in ks if rr == row}, {95.0, 150.0, 191.0})
            for row in {r["row"] for r in a["rows"]}:
                peaks = sorted((r["alloy_conductivity_W_per_mK"], r["peak_C"]["alloy"]) for r in a["rows"] if r["row"] == row)
                self.assertEqual([p for _, p in peaks], sorted([p for _, p in peaks], reverse=True))   # better conductor, cooler
        else:
            self.assertEqual(a["rows"], [])
        self.assertIn("not a validation", RECORD["claims"])

    def test_readme_reports_the_verdict(self):
        readme = " ".join((TWIN / "README.md").read_text().split())
        self.assertIn("params/thermal-correlation.json", readme)
        self.assertIn("params/thermal-correlation-contract.json", readme)
        words = {"correlated": "correlated to a published operating point under declared hypotheses",
                 "partly_correlated": "partly correlated", "failed": "failed"}
        self.assertIn(words[RECORD["verdict"]], readme)


if __name__ == "__main__":
    unittest.main()
