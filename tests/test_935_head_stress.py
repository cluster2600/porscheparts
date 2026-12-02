"""Contract tests for the mechanical and fatigue screen of the 935 head and the alloy pick (#703, #704, #705).

They run on the committed rules and record and on synthetic inputs. The meshes, unit cases and
DOLFINx solves stay private; CI has no DOLFINx, so the solver itself is checked only through the
witness results the record carries.
"""

import hashlib
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TWIN = ROOT / "twins" / "935-cylinder-head-cad-twin"
PARAMS = TWIN / "params"
SOURCE = TWIN / "source"
sys.path.insert(0, str(SOURCE))

import head_stress as hs  # noqa: E402  (numpy only at import)

RULES = {
    # SHA-256 of the four rule files committed before any stress (8597675c), after the renumbering
    # of their hypotheses to H21-H26 on 2026-12-02. Any later edit, for whatever reason, fails here.
    "mechanical-load-case.json": "3c8d89010765af48e71ff3902d4f28ad1d3c691eb32411ba0b4876ec942a87b9",
    "head-alloy-properties.json": "197aefd91f71d4fcf3650e6dcde2507bb654cd476c9857e004fc68d57c4ac178",
    "head-stress-convergence-rule.json": "81389edc8dad6dc3a307b014bb16eb3b970cce93031442f64524208bd9e0b648",
    "alloy-compromise-rule.json": "485d6f2ef029baf8675b20a9086ecebb678a6aa1abf5d8752f317b4ec0c94dd7",
}
OURS = ("H21-mechanical-body", "H22-stud-preload", "H23-peak-firing-pressure", "H24-mechanical-holds",
        "H25-elastic-screen", "H26-fatigue-screen")


def load(name):
    return json.loads((PARAMS / name).read_text())


class FrozenRulesTests(unittest.TestCase):
    """The rules were written before the results and must not move to fit them."""

    def test_rule_files_are_unchanged(self):
        for name, digest in RULES.items():
            self.assertEqual(hashlib.sha256((PARAMS / name).read_bytes()).hexdigest(), digest, name)

    def test_rules_say_they_came_first(self):
        self.assertTrue(load("head-stress-convergence-rule.json")["written_before_results"])
        self.assertIn("before any stress", load("alloy-compromise-rule.json")["written_before_results"])

    def test_the_screens_hypotheses_are_registered_once(self):
        items = json.loads((TWIN / "hypotheses.json").read_text())["items"]
        ids = [i["id"] for i in items]
        for hid in OURS:
            self.assertEqual(ids.count(hid), 1, hid)
        # no old number of this screen survives anywhere in its rules
        text = "".join((PARAMS / n).read_text() for n in RULES)
        for old in ("H16-mechanical", "H17-stud", "H18-peak", "H19-mechanical", "H20-elastic", "H21-fatigue"):
            self.assertNotIn(old, text)

    def test_every_hypothesis_named_by_the_rules_exists(self):
        ids = {i["id"] for i in json.loads((TWIN / "hypotheses.json").read_text())["items"]}
        found = set()

        def walk(node):
            if isinstance(node, dict):
                for k, v in node.items():
                    if k == "hypothesis" and isinstance(v, str):
                        found.add(v)
                    walk(v)
            elif isinstance(node, list):
                for v in node:
                    walk(v)
        for name in ("mechanical-load-case.json", "head-alloy-properties.json"):
            walk(load(name))
        self.assertTrue(found)
        self.assertLessEqual(found, ids)


class RuleFunctionTests(unittest.TestCase):
    """The functions that carry out the frozen rules, on synthetic numbers."""

    def test_convergence_classes(self):
        # an h^2 peak: increments fall by four
        self.assertEqual(hs.status_of([100.0, 112.0, 115.0])["status"], "converged")
        # a peak still rising as fast as a weak singularity (the impeller root rose 0.295 in log-log)
        diverging = hs.status_of([88.5, 100.2, 110.1])
        self.assertEqual(diverging["status"], "diverging")
        self.assertAlmostEqual(diverging["log_log_slope"], 0.136, places=3)
        # increments that do not fall enough, or a last increment above 5 % of the peak
        self.assertEqual(hs.status_of([100.0, 110.0, 116.0])["status"], "not_converged")
        self.assertEqual(hs.status_of([100.0, 80.0, 72.0])["status"], "not_converged")
        self.assertFalse(hs.status_of([100.0, 80.0, 72.0])["rising"])

    def test_tables_are_never_extrapolated(self):
        pts = {"20": 165.94, "125": 154.98, "250": 132.95}
        self.assertAlmostEqual(hs.table(pts, 20.0), 165.94)
        self.assertAlmostEqual(hs.table(pts, 187.5), 0.5 * (154.98 + 132.95))
        self.assertIsNone(hs.table(pts, 250.5))
        self.assertIsNone(hs.table(pts, 19.0))
        self.assertIsNone(hs.table({}, 100.0))

    def test_data_quality_is_the_worse_bracketing_point(self):
        prop = {"quality": {"20": "Q1", "125": "Q2", "250": "Q2"}}
        self.assertEqual(hs.quality_at(prop, 20.0), "Q1")
        self.assertEqual(hs.quality_at(prop, 60.0), "Q2")
        self.assertEqual(hs.quality_at({"quality": "Q1"}, 300.0), "Q1")

    def test_loads_follow_the_load_case(self):
        lc = load("mechanical-load-case.json")
        L = hs.loads_of(lc)
        self.assertAlmostEqual(L["preload_kN"], 16.5)
        self.assertAlmostEqual(L["hot_kN"], 16.5)                     # hot force factor 0
        self.assertAlmostEqual(L["firing_stud_kN"], 16.5)             # gas share 0
        self.assertAlmostEqual(L["gas_force_per_stud_kN"] * 4, 12.0 * 3.141592653589793 / 4 * 92.8029 ** 2 / 1000, places=6)
        swept = hs.loads_of(lc, {"gas_load_share": 0.3, "hot_force_factor": 0.5})
        self.assertAlmostEqual(swept["firing_stud_kN"], 16.5 * 1.5 + 0.3 * L["gas_force_per_stud_kN"])

    def test_lame_guide_pressure_against_a_hand_calculation(self):
        comps = {"valves": {"v": {"role": "inlet", "r_stem": 4.0, "r_guide": 7.0}}}
        cand = {"modulus_GPa": {"value": 70.0}}
        p = hs.lame_guide_pressure(comps, cand, 0.33)["inlet"]["pressure_MPa_per_0p01mm"]
        a, b, nu = 4.0, 7.0, 0.33
        expected = 0.005 / (b * ((1 + nu) / 70000.0 + ((b * b + a * a) / (b * b - a * a) - nu) / 110300.0))
        self.assertAlmostEqual(p, round(expected, 2))

    def test_witness_acceptance_reads_the_rule(self):
        import tempfile

        def run(hoop):
            return {"mesh_size_mm": 1.0, "rows": [
                {"dofs": 10, "hoop_at_bore_MPa": {"expected": 125.0, "mean": hoop}, "radial_displacement_at_bore_mm": {"expected": 0.02, "mean": 0.02},
                 "relative_residual": 1e-12},
                {"axial_MPa": {"expected": -70.0, "min": -70.0, "max": -70.0}, "relative_residual": 1e-13},
                {"dofs": 5, "largest_von_mises_MPa": 1e-9, "scale_E_alpha_dT_MPa": 84.0, "relative_residual": 1e-14}]}
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "witness-h1-n1.json").write_text(json.dumps(run(125.1)))
            (Path(d) / "witness-h1-n4.json").write_text(json.dumps(run(125.1)))
            self.assertTrue(hs.witness_acceptance(d, PARAMS)["passed"])
            (Path(d) / "witness-h1-n4.json").write_text(json.dumps(run(125.1 * (1 + 1e-5))))
            out = hs.witness_acceptance(d, PARAMS)
            self.assertFalse(out["checks"]["same_on_1_and_4_processes"]["passed"])
            self.assertFalse(out["passed"])
            (Path(d) / "witness-h1-n4.json").unlink()
            self.assertFalse(hs.witness_acceptance(d, PARAMS)["passed"])     # one process count is not enough

    def test_rank_applies_the_lexicographic_rule(self):
        rule = load("alloy-compromise-rule.json")

        def cand(cid, machines=(), density=2.7):
            return {"id": cid, "machines_listing_it": list(machines), "density_g_per_cm3": {"value": density}}

        def entry(cold, hot, quality="Q1", peak=360.0, goodman=None, status="computed"):
            return {"cold": [{"margin": m, "bound": None} for m in cold],
                    "hot": [{"status": "converged" if h is not False else "diverging", "computable": h not in (None, False),
                             "margin": None if h in (None, False) else h, "bound": None, "yield_quality": quality} for h in hot],
                    "fatigue": [{"status": status, "goodman_factor": goodman} for _ in hot], "peak_field_C": peak}
        props = [cand("weak-cold"), cand("a-low"), cand("a-high"), cand("a-tied", machines=["Eplus3D EP-M300"]), cand("b-two"), cand("b-one")]
        result = {"candidates": {
            "weak-cold": entry([0.9, 2.0, 2.0], [3.0, 3.0, 3.0]),
            "a-low": entry([2.0, 2.0, 2.0], [0.5, 0.6, 0.7]),
            "a-high": entry([2.0, 2.0, 2.0], [0.9, 1.2, 1.3]),
            "a-tied": entry([2.0, 2.0, 2.0], [0.85, 1.0, 1.0]),
            "b-two": entry([2.0, 2.0, 2.0], [None, 0.4, 0.3]),
            "b-one": entry([2.0, 2.0, 2.0], [None, None, 5.0])}}
        out = hs.rank(props, result, rule)
        self.assertEqual(out["excluded"], ["weak-cold"])
        self.assertEqual(out["tier_A"][:2], ["a-tied", "a-high"])          # 0.85 and 0.9 tie; printability breaks it
        self.assertEqual(out["tier_A"][-1], "a-low")
        self.assertEqual(out["tier_B"], ["b-two", "b-one"])                # more computable locations first
        self.assertEqual(out["pick"], "a-tied")
        self.assertIn("does not survive", out["verdict"])
        # a singular corner leaves the margin but does not move a candidate to tier B
        result["candidates"]["a-high"] = entry([2.0, 2.0, 2.0], [False, 1.2, 1.3])
        out = hs.rank(props, result, rule)
        self.assertEqual(out["pick"], "a-high")
        self.assertIn("1.20", out["verdict"])
        # a cold case with no quoted location gives no margin; step 1 excludes on a margin below 1.0 only
        for cid in result["candidates"]:
            result["candidates"][cid]["cold"] = [{"margin": None, "bound": None}] * 3
        out = hs.rank(props, result, rule)
        self.assertEqual(out["excluded"], [])
        self.assertTrue(all(r["step1"].startswith("kept") for r in out["rows"]))


class RecordTests(unittest.TestCase):
    """params/head-stress-screen.json, written by head_stress.py record: its verdicts recomputed from its own numbers."""

    @classmethod
    def setUpClass(cls):
        cls.rec = load("head-stress-screen.json")
        cls.props = {c["id"]: c for c in load("head-alloy-properties.json")["candidates"]}

    def test_claims_name_the_review_and_qualify_nothing(self):
        claims = self.rec["claims"]
        self.assertIn("Wolfe Classics", claims)
        self.assertIn("qualifies no alloy", claims)
        self.assertIn("physical validation", claims)
        self.assertIn("what_the_pick_is", self.rec["ranking"])

    def test_solver_admitted_by_its_witnesses(self):
        self.assertTrue(self.rec["witness"]["passed"])
        self.assertTrue(self.rec["witness_gamg"]["passed"])
        for name in ("hoop_at_bore_mean", "same_on_1_and_4_processes", "against_mumps_on_1_processes"):
            self.assertTrue(self.rec["witness_gamg"]["checks"][name]["passed"], name)
        cross = self.rec["head_crosscheck"]
        self.assertTrue(cross["passed"])
        self.assertLessEqual(cross["largest_difference_over_peak"], cross["limit"])
        self.assertEqual(len(cross["cases"]), 9)
        # the reason for an iterative solver is the direct solver's own estimate, above the host's 12 GB cap
        self.assertGreater(self.rec["direct_estimates_L0"]["np1"]["estimated_MB_in_core_all_processes"], 12000)
        self.assertGreater(self.rec["direct_estimates_L0"]["np4"]["estimated_MB_in_core_all_processes"], 12000)
        self.assertIn("stopped after", self.rec["why_not_direct"])

    def test_support_findings_are_read_as_signs(self):
        check = self.rec["support"]["cold_load_check"]
        self.assertAlmostEqual(check["recovered_share"], check["integrated_kN"] / check["applied_normal_load_kN"], places=2)
        self.assertLess(check["applied_normal_load_kN"], 0.0)
        # the bilateral support pulls on the head in every hot case: the no-separation premise of H24 fails there
        for cid in self.props:
            for case in ("hot_assembled", "hot_firing"):
                self.assertGreater(self.rec["support"][cid][case]["share_of_area_in_tension"], 0.25, (cid, case))
        self.assertLess(self.rec["support"]["cold_assembly"]["share_of_area_in_tension"], 0.05)

    def test_three_levels_on_the_same_zones(self):
        levels = self.rec["levels"]
        self.assertEqual([lv["name"] for lv in levels], ["L0", "L1", "L2"])
        dofs = [lv["dofs"] for lv in levels]
        self.assertEqual(dofs, sorted(dofs))
        self.assertEqual(levels[0]["zones"]["spheres"], 0)
        self.assertEqual(levels[1]["zones"]["sizes_mm"], [1.75])
        self.assertEqual(levels[2]["zones"]["sizes_mm"], [0.875, 1.75])
        self.assertEqual(self.rec["zones_match_the_meshed_spheres"], {"L1": True, "L2": True})
        for lv in levels:
            self.assertLessEqual(lv["largest_relative_residual"], 1e-9, lv["name"])
            self.assertLessEqual(lv["memory"]["cgroup_peak_MB"], 12 * 1024, lv["name"])
            self.assertEqual(len(lv["unit_npz_sha256"]), 64)
        # every studied location appears in every case of every level, three peaks each
        locations = self.rec["zones"]["studied_locations"]
        seen = {tuple(r["location_mm"]) for rows in self.rec["cases"].values() for r in rows}
        self.assertEqual(len(seen), locations)

    def test_statuses_follow_the_rule(self):
        count = {}
        for key, rows in self.rec["cases"].items():
            for r in rows:
                again = hs.status_of(r["peak_MPa"])
                self.assertEqual(again["status"], r["status"], (key, r["location_mm"]))
                self.assertEqual(r["quoted"], r["status"] != "diverging")
                count[r["status"]] = count.get(r["status"], 0) + 1
        self.assertEqual(count, self.rec["status_count"])

    def test_no_stress_is_quoted_at_a_singular_corner(self):
        for cid, cand in self.rec["candidates"].items():
            rows = self.rec["cases"][f"hot_firing:{cid}"]
            for row, hot, fat in zip(rows, cand["hot"], cand["fatigue"]):
                self.assertEqual(row["location_mm"], hot["location_mm"])
                if row["status"] == "diverging":
                    self.assertIsNone(hot["von_mises_MPa"], cid)
                    self.assertIsNone(hot["margin"], cid)
                    self.assertIsNone(fat["goodman_factor"], cid)
                    self.assertIn("singular corner", fat["why_not_computed"])
            for row, cold in zip(self.rec["cases"]["cold_assembly"], cand["cold"]):
                if row["status"] == "diverging":
                    self.assertIsNone(cold["von_mises_MPa"])
                    self.assertIsNone(cold["margin"])

    def test_margins_and_fatigue_use_published_points_only(self):
        for cid, cand in self.rec["candidates"].items():
            prop = self.props[cid]
            y_pts, u_pts = prop["yield_MPa"]["points"], prop["tensile_MPa"]["points"]
            f_pts = prop["fatigue_amplitude_MPa"]["points"]
            for hot in cand["hot"]:
                y = hs.table(y_pts, hot["temperature_C"])
                if hot["margin"] is not None:
                    self.assertIsNotNone(y)
                    self.assertAlmostEqual(hot["margin"], y / hot["von_mises_MPa"], delta=2e-3 * hot["margin"] + 1e-3)
                if y is None:
                    self.assertFalse(hot["computable"], cid)
            for fat in cand["fatigue"]:
                t = fat["temperature_C"]
                if fat["status"] == "computed":
                    self.assertIsNotNone(hs.table(f_pts, t), cid)
                    row = [r for r in self.rec["cases"][f"hot_firing:{cid}"] if r["location_mm"] == fat["location_mm"]][0]
                    # a peak still rising gives a factor that can only fall with refinement
                    self.assertEqual(fat["bound"], "at most" if (row["status"] == "not_converged" and row["rising"]) else None)
                    self.assertIsNotNone(hs.table(u_pts, t), cid)
                    n = 1.0 / (fat["amplitude_MPa"] / fat["fatigue_amplitude_at_T_MPa"] + max(fat["mean_MPa"], 0.0) / fat["tensile_at_T_MPa"])
                    self.assertAlmostEqual(fat["goodman_factor"], n, delta=5e-3 * n + 1e-3)
                elif fat["status"] == "upper_bound":
                    # hotter than the hottest published fatigue point: that point bounds the strength, nothing is extrapolated
                    hottest = max(float(k) for k in f_pts)
                    self.assertGreater(t, hottest)
                    self.assertEqual(fat["fatigue_amplitude_at_T_MPa"], round(float(f_pts[f"{hottest:g}"]), 1))
                else:
                    self.assertIsNone(fat["goodman_factor"])
                    self.assertTrue(fat["why_not_computed"])

    def test_ranking_is_the_rule_applied_to_the_record(self):
        rule = load("alloy-compromise-rule.json")
        props = load("head-alloy-properties.json")["candidates"]
        again = hs.rank(props, {"candidates": self.rec["candidates"]}, rule)
        for key in ("order", "excluded", "tier_A", "tier_B", "pick", "verdict"):
            self.assertEqual(again[key], self.rec["ranking"][key], key)

    def test_readme_quotes_the_record(self):
        readme = (TWIN / "README.md").read_text()
        ranking = self.rec["ranking"]
        self.assertIn("(params/head-stress-screen.json)", readme)
        self.assertIn("](media/head-stress.png)", readme)
        if ranking["pick"]:
            self.assertIn(f"`{ranking['pick']}`", readme)
        self.assertIn("Wolfe Classics", readme)
        for lv in self.rec["levels"]:
            self.assertIn(f"{lv['dofs']:,}", readme)
        for status, n in self.rec["status_count"].items():
            self.assertIn(status.replace("_", " "), readme)


if __name__ == "__main__":
    unittest.main()
