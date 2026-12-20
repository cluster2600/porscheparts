import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from scripts import twin_coverage


def _run(*argv: str) -> str:
    output = io.StringIO()
    with contextlib.redirect_stdout(output):
        status = twin_coverage.main(list(argv))
    assert status == 0
    return output.getvalue()


def _documented_parts_kg(variant: str = "Carrera") -> float:
    """Sum the counted part entries of one variant straight from catalog/reference."""
    total = 0.0
    glass = 0.0
    complete_doors = False
    for path in sorted((twin_coverage.ROOT / "catalog" / "reference").glob("*.json")):
        for entry in json.loads(path.read_text(encoding="utf-8")).get("entries", []):
            if entry.get("mass_kg") is None or entry.get("quantity_per_car") is None:
                continue
            if entry.get("generation") not in {"993", "generic"}:
                continue
            if variant in entry["variants"] or "unspecified" in entry["variants"]:
                mass = entry["mass_kg"] * entry["quantity_per_car"]
                if entry["entry_id"] == "993-DOOR-GLASS":
                    glass = mass
                else:
                    total += mass
                    complete_doors |= entry["entry_id"] == "993-DOOR-COMPLETE"
    return total if complete_doors else total + glass


def _manual_value(value_id: str) -> dict:
    record = json.loads(twin_coverage.MANUAL_RECORD.read_text(encoding="utf-8"))
    return next(value for value in record["declared_values"] if value["value_id"] == value_id)


class TwinCoverageTests(unittest.TestCase):
    def test_carrera_engine_mass_is_read_from_the_manual_record(self) -> None:
        for transmission, value_id in (("manual", "MNL-TECH-0020"), ("tiptronic", "MNL-TECH-0021")):
            mass, citation = twin_coverage.engine_mass("Carrera", transmission)
            self.assertEqual(mass, _manual_value(value_id)["numeric_values"][0])
            self.assertIn(value_id, citation)
            self.assertIn("p. 15 engine weight", citation)

    def test_unsourced_turbo_engine_mass_is_not_counted(self) -> None:
        mass, reason = twin_coverage.engine_mass("Turbo", "manual")
        self.assertEqual(mass, 0.0)
        self.assertIn("no registered source", reason)

    def test_default_curb_weight_and_total_follow_the_data(self) -> None:
        kerb = _manual_value(twin_coverage.CARRERA_CURB_WEIGHT)["numeric_values"][0]
        self.assertEqual(twin_coverage.manual_mass_kg(twin_coverage.CARRERA_CURB_WEIGHT), kerb)
        documented = _documented_parts_kg() + _manual_value("MNL-TECH-0020")["numeric_values"][0]
        expected = f"Coverage: {documented:.1f} kg of {kerb:.0f} kg, i.e. {documented / kerb * 100:.1f} %"
        self.assertIn(expected, _run())

    def test_output_states_the_checked_engine_scope_and_the_weighing(self) -> None:
        output = " ".join(_run().split())
        self.assertIn(f'"{_manual_value("MNL-TECH-0020")["description"]}"', output)
        self.assertIn('Scope: "Engine weight (dry, ready for fitting)"', output)
        self.assertIn(str(twin_coverage.ENGINE_SCOPE_RECORD.relative_to(twin_coverage.ROOT)), output)
        self.assertIn("Gearbox excluded", output)
        self.assertIn('Open: which ancillaries "ready for fitting" includes', output)
        self.assertIn("186.9 kg", output)
        self.assertIn(f"registered community weighing ({twin_coverage.COMMUNITY_WEIGHING_SOURCE})", output)
        self.assertIn(twin_coverage.COMMUNITY_WEIGHING_RECORD, output)
        source = twin_coverage.ROOT / "catalog" / "sources" / "src-pelican-timmins-993-engine-weights.json"
        self.assertEqual(json.loads(source.read_text(encoding="utf-8"))["source_id"], twin_coverage.COMMUNITY_WEIGHING_SOURCE)
        gap = _manual_value("MNL-TECH-0020")["numeric_values"][0] - twin_coverage.COMMUNITY_WEIGHING_KG
        self.assertIn(f"{gap:.1f} kg", output)
        self.assertTrue((twin_coverage.ROOT / twin_coverage.COMMUNITY_WEIGHING_RECORD).is_file())

    def test_page_checked_scope_record_matches_the_measurement_record(self) -> None:
        record = json.loads(twin_coverage.ENGINE_SCOPE_RECORD.read_text(encoding="utf-8"))
        self.assertEqual(record["source_id"], twin_coverage.MANUAL_SOURCE)
        self.assertEqual(record["heading"], "Engine weight (dry, ready for fitting)")
        self.assertEqual(len(record["copies_read"]), 2)
        for copy in record["copies_read"]:
            self.assertRegex(copy["sha256"], r"^[0-9a-f]{64}$")
            self.assertEqual(copy["pdf_page"], 15)
        rows = {row["measurement_value_id"]: row for row in record["records"]}
        self.assertEqual(set(rows), {"MNL-TECH-0020", "MNL-TECH-0021"})
        for value_id, row in rows.items():
            self.assertEqual(row["status"], "page_checked")
            self.assertEqual(row["value"], _manual_value(value_id)["numeric_values"][0])
            self.assertEqual(row["value_text"], _manual_value(value_id)["value_text"])

    def test_scope_is_reported_unchecked_when_the_page_check_disagrees(self) -> None:
        record = json.loads(twin_coverage.ENGINE_SCOPE_RECORD.read_text(encoding="utf-8"))
        for row in record["records"]:
            if row["measurement_value_id"] == "MNL-TECH-0020":
                row["value"] = 231
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "engine-weight.json"
            path.write_text(json.dumps(record), encoding="utf-8")
            with mock.patch.object(twin_coverage, "ENGINE_SCOPE_RECORD", path):
                manual = " ".join(_run().split())
                tiptronic = " ".join(_run("--transmission", "tiptronic", "--kerb-weight", "1400").split())
        self.assertIn("Scope unchecked", manual)
        self.assertNotIn("dry, ready for fitting", manual)
        self.assertIn('Scope: "Engine weight (dry, ready for fitting)"', tiptronic)

    def test_unknown_or_unreviewed_manual_value_fails_closed(self) -> None:
        with self.assertRaises(ValueError):
            twin_coverage.manual_mass_kg("MNL-TECH-9999")
        with self.assertRaises(ValueError):
            twin_coverage.manual_mass_kg("MNL-TECH-0026")  # wheelbase in mm, not a mass
        self.assertEqual(_manual_value("MNL-OCR-1268")["extraction_status"], "ocr_unreviewed")
        with self.assertRaisesRegex(ValueError, "not admissible"):
            twin_coverage.manual_mass_kg("MNL-OCR-1268")  # a kg value from raw OCR

    def test_engine_is_not_counted_when_its_manual_value_is_not_admissible(self) -> None:
        record = json.loads(twin_coverage.MANUAL_RECORD.read_text(encoding="utf-8"))
        for value in record["declared_values"]:
            if value["value_id"] == "MNL-TECH-0020":
                value["extraction_status"] = "ocr_unreviewed"
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "MEAS-MANUAL-993-ALL.json"
            path.write_text(json.dumps(record), encoding="utf-8")
            with mock.patch.object(twin_coverage, "MANUAL_RECORD", path):
                mass, reason = twin_coverage.engine_mass("Carrera", "manual")
                output = _run()
        self.assertEqual(mass, 0.0)
        self.assertIn("not counted", reason)
        self.assertIn("not admissible", reason)
        self.assertNotIn("Scope:", output)
        self.assertIn(f"Coverage: {_documented_parts_kg():.1f} kg", output)

    def test_turbo_and_tiptronic_require_a_curb_weight(self) -> None:
        for argv in (["--variant", "Turbo"], ["--transmission", "tiptronic"]):
            with self.subTest(argv=argv), contextlib.redirect_stderr(io.StringIO()) as error:
                with self.assertRaises(SystemExit) as raised:
                    twin_coverage.main(argv)
                self.assertEqual(raised.exception.code, 2)
                self.assertIn("pass --kerb-weight", error.getvalue())

    def test_turbo_with_an_explicit_curb_weight_counts_no_engine(self) -> None:
        output = _run("--variant", "Turbo", "--kerb-weight", "1000")
        self.assertIn("Engine: not counted, no registered source gives the Turbo engine mass", output)
        self.assertIn(f"Coverage: {_documented_parts_kg('Turbo'):.1f} kg of 1000 kg", output)
        self.assertNotIn("Scope", output)

    def test_turbo_only_parts_are_not_counted_for_the_carrera(self) -> None:
        carrera = _run()
        turbo = _run("--variant", "Turbo", "--kerb-weight", "1000")
        for name in ("Turbocompresseur K16 gauche complet", "Berceau moteur, Turbo"):
            self.assertIn(f"  {name}", carrera.split("Excluded, other variants")[1])
            self.assertNotIn(f"\n{name}", carrera)
            self.assertIn(f"\n{name}", turbo)

    def test_door_glass_is_counted_once_for_the_requested_variant(self):
        door = {"entry_id": "993-DOOR-COMPLETE", "name": "Doors", "generation": "993",
                "quantity_per_car": 2, "mass_kg": 32, "variants": ["Turbo"]}
        glass = dict(door, entry_id="993-DOOR-GLASS", name="Windows", mass_kg=2.5, variants=["unspecified"])
        for entries in ([door, glass], [glass, door], [glass], [door]):
            with self.subTest(entries=entries), mock.patch.object(twin_coverage, "load_entries", return_value=entries):
                output = _run("--variant", "Turbo", "--kerb-weight", "1500")
                self.assertIn("Coverage: 64.0 kg" if door in entries else "Coverage: 5.0 kg", output)
                self.assertEqual("Already included in complete doors" in output, len(entries) == 2)
                if glass in entries:
                    self.assertIn("\nWindows ", _run())

        with mock.patch.object(twin_coverage, "load_entries", return_value=[door, dict(glass, quantity_per_car=1)]):
            with self.assertRaisesRegex(ValueError, "quantity"):
                _run("--variant", "Turbo", "--kerb-weight", "1500")

    def test_duplicate_references_cannot_double_count_mass_across_files(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory)
            entry = {"entry_id": "TEST", "name": "Fixture", "generation": "993", "variants": ["Carrera"],
                     "quantity_per_car": 1, "mass_kg": 1}
            for filename in ("one.json", "two.json"):
                (folder / filename).write_text(json.dumps({"entries": [entry]}))
            with mock.patch.object(twin_coverage, "REFERENCE", folder), self.assertRaisesRegex(ValueError, "TEST"):
                _run()

    def test_invalid_mass_cannot_support_coverage(self) -> None:
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            _run("--kerb-weight", "nan")
        for mass in (True, -1, 10**400, float("nan"), float("inf")):
            with self.subTest(mass=mass), mock.patch.object(twin_coverage, "manual_value", return_value={"numeric_values": [mass]}):
                self.assertEqual(twin_coverage.engine_mass("Carrera", "manual")[0], 0)
            entry = {"entry_id": "TEST", "name": "Fixture", "generation": "993", "variants": ["Carrera"],
                     "quantity_per_car": 1, "mass_kg": mass}
            with self.subTest(mass=mass), mock.patch.object(twin_coverage, "load_entries", return_value=[entry]):
                with self.assertRaisesRegex(ValueError, "TEST"):
                    _run()

    def test_counted_entry_without_variants_fails_closed(self) -> None:
        with self.assertRaisesRegex(ValueError, "carries no variants"):
            twin_coverage.applies_to({"entry_id": "X"}, "Carrera")
        self.assertTrue(twin_coverage.applies_to({"variants": ["unspecified"]}, "Turbo"))
        self.assertFalse(twin_coverage.applies_to({"variants": ["Turbo"]}, "Carrera"))


if __name__ == "__main__":
    unittest.main()
