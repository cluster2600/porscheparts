"""Route matrix and conditional go/no-go of the first titanium part (ADR 0014).

The test does not say that any route works. It checks that every cell of the
matrix names its basis, that every cited source and file exists, that the
masses and margins are the arithmetic they claim to be, and that the go/no-go
rule fails closed: an unknown or synthetic temperature never opens a route.
"""
from __future__ import annotations

from datetime import date
import json
from pathlib import Path
import re
import unittest


ROOT = Path(__file__).resolve().parents[1]
MATRIX = ROOT / "catalog/manufacturing/exhaust-tip-route-matrix.json"
PART = ROOT / "catalog/parts/993-exh-oval-tip-ti-f1-0001.json"
SCHEMA = ROOT / "catalog/schemas/part.schema.json"
SOURCES = ROOT / "catalog/sources"
TEMPLATE = ROOT / "catalog/templates/manufacturing-request-titanium.md"
REQUEST = ROOT / "docs/993/993-exh-oval-tip-ti-f1-0001-manufacturing-request.md"
SCREEN_TI64 = ROOT / "parts/993-exh-oval-tip-ti-f1-0001/evidence/engineering-screen-ti64.json"

REQUIRED_CATEGORIES = {"LPBF", "CNC", "sheet_metal", "casting", "aluminium_or_polymer"}
REVIEW_HEADER = "| Reviewer | Role | Date | Decision |"
DRAFT_MARKER = "Status: draft, not reviewed"
SAFE_WORDING = re.compile(r"\bsaf(e|er|est|ely)\b", re.IGNORECASE)


def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def walk(node):
    """Yield every dict nested in node."""
    if isinstance(node, dict):
        yield node
        for value in node.values():
            yield from walk(value)
    elif isinstance(node, list):
        for value in node:
            yield from walk(value)


def decide(rule: dict, t_max_c: float | None, sourced: bool) -> str:
    """Apply the declared bands; anything not sourced is the 'unknown' band."""
    bands = {band["id"]: band for band in rule["bands"]}
    if t_max_c is None or not sourced:
        return bands["unknown"]["decision"]
    for band in rule["bands"]:
        if band["id"] == "unknown":
            continue
        lower = band.get("lower_c", float("-inf"))
        upper = band.get("upper_c", float("inf"))
        if lower < t_max_c <= upper:
            return band["decision"]
    raise AssertionError(f"no band covers {t_max_c}")


def review_rows(text: str) -> list[list[str]]:
    """Cells of the review table, up to the first line that is not a table row."""
    lines = text.split(REVIEW_HEADER, 1)[1].splitlines()[2:]
    rows = []
    for line in lines:
        if not line.startswith("|"):
            break
        rows.append([cell.strip() for cell in line.strip().removeprefix("|").removesuffix("|").split("|")])
    return rows


def review_state_errors(text: str) -> list[str]:
    """A draft keeps an empty review table; leaving draft requires a filled one."""
    statuses = [line.strip() for line in text.splitlines() if line.lstrip().startswith("Status:")]
    if not statuses:
        return ["the request has no status line"]
    if len(statuses) != 1 or not statuses[0].removeprefix("Status:").strip():
        return ["the request needs exactly one nonempty status line"]
    if text.count(REVIEW_HEADER) != 1:
        return ["the request needs exactly one review table"]
    rows = review_rows(text)
    if not rows:
        return ["the review table has no row"]
    filled = [cells for cells in rows if any(cells)]
    if statuses[0] == DRAFT_MARKER:
        errors = []
        if filled:
            errors.append("a draft request keeps its review table empty")
        if "must not be sent" not in text or "PROPOSED, NOT REVIEWED" not in text:
            errors.append("a draft request keeps its do-not-send warning")
        return errors
    if not filled:
        return ["a request that leaves draft status names its reviewers"]
    for cells in filled:
        if len(cells) != 4 or not all(cells):
            return ["a review row names reviewer, role, date and decision"]
        try:
            if date.fromisoformat(cells[2]).isoformat() != cells[2]:
                return ["a review date uses YYYY-MM-DD"]
        except ValueError:
            return ["a review row needs a valid date"]
    return []


class ExhaustTipRouteMatrixTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.matrix = load(MATRIX)
        cls.vocabulary = set(cls.matrix["basis_vocabulary"])
        cls.criteria = [entry["id"] for entry in cls.matrix["criteria"]]

    def test_the_matrix_is_a_proposal_that_authorizes_nothing(self) -> None:
        self.assertEqual(self.matrix["status"], "proposed_not_reviewed")
        self.assertEqual(self.matrix["reviewed_by"], "")
        self.assertIsNone(self.matrix["reviewed_on"])
        self.assertIs(self.matrix["manufacturing_authorized"], False)
        self.assertTrue((ROOT / self.matrix["decision_record"]).is_file())

    def test_the_five_route_families_are_all_compared(self) -> None:
        categories = {route["category"] for route in self.matrix["routes"]}
        self.assertTrue(REQUIRED_CATEGORIES <= categories, categories)

    def test_every_cell_names_a_known_basis(self) -> None:
        for route in self.matrix["routes"]:
            self.assertEqual(sorted(route["cells"]), sorted(self.criteria), route["route_id"])
            for criterion, cell in route["cells"].items():
                with self.subTest(route=route["route_id"], criterion=criterion):
                    basis = cell["basis"]
                    self.assertTrue(basis and set(basis) <= self.vocabulary, basis)
                    self.assertTrue(cell["summary"].strip())
                    if "sourced" in basis:
                        self.assertTrue(cell["source_ids"], "a sourced cell cites a source")
                    if "repo_evidence" in basis:
                        self.assertTrue(cell["refs"], "a repo_evidence cell cites a file")
                    if "arithmetic" in basis:
                        self.assertIn("formula", cell)

    def test_every_cited_source_and_file_exists(self) -> None:
        for node in walk(self.matrix):
            for source_id in node.get("source_ids", []) + (
                [node["source_id"]] if isinstance(node.get("source_id"), str) else []
            ):
                with self.subTest(source_id=source_id):
                    path = SOURCES / f"{source_id.lower()}.json"
                    self.assertTrue(path.is_file(), path)
                    self.assertEqual(load(path)["source_id"], source_id)
            for ref in node.get("refs", []):
                with self.subTest(ref=ref):
                    self.assertTrue((ROOT / ref).is_file(), ref)

    def test_masses_are_volume_times_density(self) -> None:
        volume = self.matrix["inputs"]["cad_volume_mm3"]["value"]
        self.assertAlmostEqual(volume, load(SCREEN_TI64)["results"]["cad_volume_mm3"], places=6)
        for route in self.matrix["routes"]:
            cell = route["cells"]["mass"]
            masses = cell["value_g"] if isinstance(cell["value_g"], list) else [cell["value_g"]]
            densities = (
                cell["density_g_cm3"] if isinstance(cell["density_g_cm3"], list) else [cell["density_g_cm3"]]
            )
            for mass, density in zip(masses, densities):
                with self.subTest(route=route["route_id"], density=density):
                    self.assertAlmostEqual(mass, volume * density / 1000.0, delta=0.006)
        ti64 = next(r for r in self.matrix["routes"] if r["route_id"] == "lpbf_ti64")
        self.assertAlmostEqual(
            ti64["cells"]["mass"]["value_g"], load(SCREEN_TI64)["results"]["screening_mass_g"], delta=0.006
        )

    def test_deltas_and_billet_ratio_follow_from_the_data(self) -> None:
        volume = self.matrix["inputs"]["cad_volume_mm3"]["value"]
        routes = {route["route_id"]: route for route in self.matrix["routes"]}
        baseline = routes["stainless_fabricated"]["cells"]["mass"]
        self.assertEqual(
            baseline["density_g_cm3"], self.matrix["inputs"]["stainless_baseline_density_g_cm3"]["value"]
        )
        light, heavy = sorted(baseline["value_g"])
        compared = set()
        for route_id, route in routes.items():
            cell = route["cells"]["mass"]
            if "delta_vs_stainless_baseline_percent" not in cell:
                continue
            compared.add(route_id)
            given = cell["delta_vs_stainless_baseline_percent"]
            expected = sorted(
                [(cell["value_g"] / heavy - 1.0) * 100.0, (cell["value_g"] / light - 1.0) * 100.0]
            )
            with self.subTest(route=route_id):
                self.assertEqual(given, sorted(given))
                for value, want in zip(given, expected, strict=True):
                    self.assertLessEqual(abs(value - want), 0.05 + 1e-9, (value, want))
        self.assertEqual(compared, set(routes) - {"stainless_fabricated"})
        cnc = routes["cnc_billet"]["cells"]["mass"]
        envelope = self.matrix["inputs"]["envelope_mm"]["value"]
        self.assertEqual(cnc["inputs"]["envelope_mm"], envelope)
        billet = envelope[0] * envelope[1] * envelope[2]
        self.assertAlmostEqual(cnc["billet_volume_mm3"], billet, places=6)
        self.assertLessEqual(abs(cnc["billet_to_part_volume_ratio"] - billet / volume), 0.05 + 1e-9)
        self.assertEqual(cnc["billet_to_part_volume_ratio"], 25.4)

    def test_margins_are_ceiling_minus_the_declared_temperatures(self) -> None:
        surface = self.matrix["inputs"]["declared_tip_surface_c"]
        gas = self.matrix["inputs"]["declared_exhaust_gas_c"]
        self.assertEqual(surface["status"], "synthetic_never_measured")
        self.assertEqual(gas["status"], "synthetic_never_measured")
        ceiling_types = set(self.matrix["ceiling_type_vocabulary"])
        for route in self.matrix["routes"]:
            cell = route["cells"]["temperature_margin"]
            with self.subTest(route=route["route_id"], check="ceiling_type"):
                # Ceilings of different kinds are compared: each one says which kind it is.
                self.assertIn(cell["ceiling_type"], ceiling_types)
                self.assertEqual(cell["ceiling_c"] is None, cell["ceiling_type"] == "not_quantified")
            if cell["ceiling_c"] is None:
                self.assertIn("open", cell["basis"])
                continue
            with self.subTest(route=route["route_id"]):
                self.assertAlmostEqual(
                    cell["margin_vs_declared_surface_c"], cell["ceiling_c"] - surface["value"], places=2
                )
                self.assertAlmostEqual(
                    cell["margin_vs_declared_gas_c"], cell["ceiling_c"] - gas["value"], places=2
                )

    def test_the_go_no_go_rule_fails_closed(self) -> None:
        rule = self.matrix["go_no_go_rule"]
        self.assertEqual(rule["status"], "project_decision_rule_pending_professional_review")
        self.assertEqual(rule["input_status"], "blocked")
        surface = self.matrix["inputs"]["declared_tip_surface_c"]["value"]
        # The repository's own figure is synthetic: it can never open the route.
        self.assertEqual(decide(rule, surface, sourced=False), "no_go")
        self.assertEqual(decide(rule, 300.0, sourced=False), "no_go")
        self.assertEqual(decide(rule, None, sourced=True), "no_go")
        # Sourced values: only the band at or under 350 C is conditional.
        self.assertEqual(decide(rule, 350.0, sourced=True), "conditional_go")
        for value in (350.1, 400.0, 427.0, 550.0, 600.0):
            with self.subTest(t_max_c=value):
                self.assertEqual(decide(rule, value, sourced=True), "no_go")
        self.assertNotIn("go", {band["decision"] for band in rule["bands"]})
        # The request's prerequisites include a toleranced drawing; the rule carries it too.
        self.assertTrue(
            any("drawing with tolerances" in condition for condition in rule["other_conditions_for_conditional_go"])
        )
        self.assertIn("a drawing with tolerances", REQUEST.read_text(encoding="utf-8"))
        self.assertTrue(rule["ceiling_reference"]["source_caveat"].strip())

    def test_no_route_or_document_is_called_safe(self) -> None:
        texts = {MATRIX.name: MATRIX.read_text(encoding="utf-8")}
        for path in (ROOT / self.matrix["decision_record"], REQUEST, TEMPLATE):
            texts[path.name] = path.read_text(encoding="utf-8")
        for name, text in texts.items():
            with self.subTest(file=name):
                self.assertEqual(SAFE_WORDING.findall(text), [])

    def test_the_part_record_carries_its_fatigue_assumptions(self) -> None:
        titanium = load(PART)["titanium"]
        self.assertTrue(titanium["fatigue_assumptions"].strip())
        block = load(SCHEMA)["properties"]["titanium"]
        self.assertIn("fatigue_assumptions", block["properties"])
        self.assertNotIn("fatigue_assumptions", block["required"])
        self.assertEqual(load(PART)["classification"]["safety_class"], "functional")

    def test_the_review_table_follows_the_status_line(self) -> None:
        for path in (TEMPLATE, REQUEST):
            with self.subTest(path=path.name):
                text = path.read_text(encoding="utf-8")
                self.assertIn(REVIEW_HEADER, text)
                for heading in ("## Coupon plan", "## Non-destructive testing", "## Traceability"):
                    self.assertIn(heading, text)
                self.assertEqual(review_state_errors(text), [])
        self.assertIn(DRAFT_MARKER, TEMPLATE.read_text(encoding="utf-8"))
        request = REQUEST.read_text(encoding="utf-8")
        step = load(ROOT / "twins/993-exhaust-tip-ti-f0/evidence/lpbf-f1/"
                         "993-exh-oval-tip-ti-f1-0001-lpbf-geometry-report.json")["master"]["sha256"]
        self.assertIn(step, request)

    def test_the_review_check_accepts_a_real_review_and_rejects_a_filled_draft(self) -> None:
        request = REQUEST.read_text(encoding="utf-8")
        self.assertIn(DRAFT_MARKER, request)
        empty_row = "| | | | |"
        self.assertIn(empty_row, request)
        # Synthetic row for the check only; it names no real reviewer.
        signed = "| A. Reviewer | engineer | 2026-11-01 | accepted with comments |"
        filled_draft = request.replace(empty_row, signed, 1)
        self.assertIn(
            "a draft request keeps its review table empty", review_state_errors(filled_draft)
        )
        reviewed = filled_draft.replace(DRAFT_MARKER, "Status: reviewed, see the review table")
        self.assertEqual(review_state_errors(reviewed), [])
        unsigned = request.replace(DRAFT_MARKER, "Status: reviewed, see the review table")
        self.assertEqual(
            review_state_errors(unsigned), ["a request that leaves draft status names its reviewers"]
        )
        partial = request.replace(empty_row, "| A. Reviewer | | | |", 1).replace(
            DRAFT_MARKER, "Status: reviewed, see the review table"
        )
        self.assertEqual(review_state_errors(partial), ["a review row names reviewer, role, date and decision"])
        self.assertEqual(review_state_errors(request.replace(DRAFT_MARKER, "")), ["the request has no status line"])

    def test_review_requires_an_unambiguous_status_and_four_complete_cells(self) -> None:
        request = REQUEST.read_text(encoding="utf-8")
        reviewed = request.replace(DRAFT_MARKER, "Status: reviewed, see the review table", 1)
        # A quote in the instructions must not turn an unsigned review into a draft.
        self.assertTrue(review_state_errors(reviewed + f'\nFormer wording was "{DRAFT_MARKER}".\n'))
        self.assertTrue(review_state_errors("Status: reviewed\n" + request))
        for row in ("|| Test | engineer | 2026-11-01 | accepted |",
                    "| Test | engineer | 2026-11-01 |", "| Test | engineer | 2026-02-30 | accepted |",
                    "| Test | engineer | 2026-11-01 | accepted | extra |"):
            with self.subTest(row=row):
                self.assertTrue(review_state_errors(reviewed.replace("| | | | |", row, 1)))
        signed = reviewed.replace("| | | | |", "| Test | engineer | 2026-11-01 | revisions required |", 1)
        self.assertEqual(review_state_errors(signed), [])
        for day in ("20261101", "2026-W44-7"):
            with self.subTest(day=day):
                self.assertTrue(review_state_errors(signed.replace("2026-11-01", day)))
        padded = signed.replace("Status: reviewed, see the review table", DRAFT_MARKER + "  ")
        self.assertIn("a draft request keeps its review table empty", review_state_errors(padded))

    def test_the_source_search_admits_nothing_unquoted(self) -> None:
        search = self.matrix["temperature_source_search"]
        self.assertEqual(search["admissible_source_ids"], [])
        self.assertEqual(self.matrix["go_no_go_rule"]["input_status"], "blocked")
        for lead in search["leads"]:
            with self.subTest(lead=lead["lead"]):
                self.assertIn(lead["verdict"], {"admissible", "not_admissible"})
                self.assertTrue(lead["reason"].strip() and lead["url"].startswith("https://"))
        self.assertTrue(all(l["verdict"] == "not_admissible" for l in search["leads"]))

    def test_the_alternative_masses_follow_from_the_screen(self) -> None:
        alt = self.matrix["alternatives_if_tip_blocked"]
        self.assertEqual(alt["status"], "proposed_not_reviewed")
        ring = next(c for c in alt["candidates"] if c["part_id"] == "993-INT-SWITCH-TRIM-RING-F1-0001")
        screen = load(ROOT / "parts/993-int-switch-trim-ring-f1-0001/evidence/geometry-screen.json")
        volume = screen["results"]["analytic_volume_mm3"]
        self.assertAlmostEqual(ring["inputs"]["V_mm3"], volume, places=6)
        self.assertAlmostEqual(ring["value_g_ti64"], volume * ring["inputs"]["rho_ti64_g_cm3"] / 1000, delta=0.006)
        self.assertAlmostEqual(ring["value_g_alsi10mg"], screen["results"]["screening_mass_g"], delta=0.006)
        for candidate in alt["candidates"]:
            record = load(ROOT / "catalog/parts" / f"{candidate['part_id'].lower()}.json")
            self.assertEqual(record["classification"]["safety_class"], "non_critical")

    def test_chemistry_stays_as_built_and_furnace_charts_follow_actual_cycles(self) -> None:
        for path in (TEMPLATE, REQUEST):
            with self.subTest(path=path.name):
                text = path.read_text(encoding="utf-8")
                plan = text.split("## Coupon plan", 1)[1].split("## Inspection", 1)[0]
                chemistry = next(line for line in plan.splitlines() if line.startswith("| chemistry including"))
                self.assertEqual(chemistry.split("|")[5].strip(), "as built")
                self.assertIn("before heat treatment or HIP", " ".join(plan.split()))
                trace = text.split("## Traceability", 1)[1].split("## Acceptance", 1)[0]
                self.assertIn("furnace charts for each cycle performed", " ".join(trace.split()))
                if path == REQUEST:
                    self.assertIn("AC-06", trace)

    def test_the_request_names_one_governing_specification(self) -> None:
        request = REQUEST.read_text(encoding="utf-8")
        self.assertIn("| AC-00 | governing specification |", request)
        for designation in ("ASTM F2924-14(2021)", "ASTM F3302-18", "ASTM F3001-14(2021)"):
            self.assertIn(designation, request)

if __name__ == "__main__":
    unittest.main()
