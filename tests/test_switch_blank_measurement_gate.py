"""The switch blank master builds from a physical measurement session, never from declared values.

Decision 0013 records the declared opening and blank sizes of pilot 1 as
documented specifications. These tests keep the measured-input gate of
`switch_blank.py`, and of the twin fit check, closed while only declared data
exist for the part.
"""
import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PART_ID = "993-INT-SWITCH-BLANK-0001"
REGISTER = ROOT / "catalog" / "measurements"


def load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


switch_blank = load_module("switch_blank", ROOT / "parts" / "993-int-switch-blank-0001" / "source" / "switch_blank.py")
check_fit = load_module("check_fit", ROOT / "twins" / "993-cabin-dashboard-switch-0001" / "source" / "check_fit.py")


def declared_records() -> list[Path]:
    found = []
    for path in sorted(REGISTER.glob("*.json")):
        record = json.loads(path.read_text(encoding="utf-8"))
        if (record.get("subject") or {}).get("part_id") == PART_ID and \
                record.get("record_kind") == "documented_specification":
            found.append(path)
    return found


class SwitchBlankMeasurementGateTests(unittest.TestCase):
    def test_declared_records_exist_and_carry_no_readings(self) -> None:
        paths = declared_records()
        self.assertGreaterEqual(len(paths), 1, "the desk test of decision 0013 must stay in the register")
        for path in paths:
            record = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(record["readings"], [], path.name)
            self.assertEqual(record["instruments"], [], path.name)

    def test_master_refuses_every_declared_record(self) -> None:
        for path in declared_records():
            with self.assertRaises(SystemExit) as raised:
                switch_blank.load_dimensions(path)
            self.assertIn("documented_specification", str(raised.exception.code))

    def test_twin_fit_check_refuses_every_declared_record(self) -> None:
        for path in declared_records():
            with self.assertRaises(SystemExit) as raised:
                check_fit.load_readings(path)
            self.assertIn("documented_specification", str(raised.exception.code))

    def test_declared_record_with_injected_readings_is_still_refused(self) -> None:
        # Synthetic test fixture, not part data: a declared record that someone
        # filled with readings must not become a geometry input.
        record = json.loads(declared_records()[0].read_text(encoding="utf-8"))
        record["readings"] = [
            {"dimension_id": key, "unit": "mm", "value": float(i), "uncertainty": 0.1}
            for i, key in enumerate(switch_blank.NEEDED, start=1)
        ]
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "declared.json"
            path.write_text(json.dumps(record), encoding="utf-8")
            with self.assertRaises(SystemExit) as raised:
                switch_blank.load_dimensions(path)
            self.assertIn("declared values do not define this geometry", str(raised.exception.code))
            record["readings"] = [
                {"dimension_id": key, "unit": "mm", "value": float(i), "uncertainty": 0.1}
                for i, key in enumerate(check_fit.REQUIRED, start=1)
            ]
            path.write_text(json.dumps(record), encoding="utf-8")
            with self.assertRaises(SystemExit) as raised:
                check_fit.load_readings(path)
            self.assertIn("declared values do not feed a fit check", str(raised.exception.code))

    def test_concept_cannot_publish_catalogue_accuracy(self) -> None:
        script = [sys.executable, switch_blank.__file__]
        help_text = subprocess.check_output(script + ["--help"], text=True)
        self.assertIn("60%", help_text)
        self.assertIn("concept", help_text)
        attempt = subprocess.run(script + ["--update-record"], capture_output=True, text=True)
        self.assertEqual(attempt.returncode, 2)
        self.assertIn("--update-record", attempt.stderr)

    def test_synthetic_pilot_capture_supplies_the_master_but_not_the_host(self) -> None:
        fixture = ROOT / "tests" / "fixtures" / "dt01-switch-fit" / "corner-pass-measurements.json"
        record = json.loads(fixture.read_text(encoding="utf-8"))
        record["readings"] = []  # Reuse the synthetic instruments, never the fit readings.
        expected = {"D01": 44, "D02": 28, "D03": 2, "D04": 3, "D05": 10, "D06": 1, "D07": 24}
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "synthetic.json"
            path.write_text(json.dumps(record), encoding="utf-8")
            for key, value in expected.items():
                gauge = key == "D04"
                samples = f"{value},{value},{value}" if gauge else f"{value - 0.01},{value},{value + 0.01}"
                result = subprocess.run(
                    [sys.executable, str(ROOT / "scripts" / "capture_caliper.py"), "--record", str(path),
                     "--dimension", key, "--description", switch_blank.NEEDED[key],
                     "--instrument", "SYN-RG" if gauge else "SYN-CAL",
                     "--method", "gauge" if gauge else "direct", "--values", samples],
                    capture_output=True, text=True,
                )
                self.assertEqual(result.returncode, 0, result.stderr)
            values, _ = switch_blank.load_dimensions(path)
            self.assertEqual(values, expected)
            for reading in json.loads(path.read_text(encoding="utf-8"))["readings"]:
                self.assertEqual(len(reading["samples"]), 3)
                self.assertEqual(reading["capture_mode"], "manual_entry")
            with self.assertRaisesRegex(SystemExit, r"(?s)missing measurements:.*D08.*D10.*H01.*H05"):
                check_fit.load_readings(path)

            captured = path.read_text(encoding="utf-8")
            # The outer tab edges may land exactly on the face edges.
            touching = json.loads(captured)
            for item in touching["readings"]:
                value = {"D01": 43.01, "D06": 0.99, "D07": 42.02}.get(item["dimension_id"])
                if value is not None:
                    item.update(value=value, samples=[value] * 3)
            path.write_text(json.dumps(touching), encoding="utf-8")
            self.assertEqual(switch_blank.load_dimensions(path)[0]["D07"], 42.02)

            for key, change, reason in [
                ("D01", {"instrument_id": "absent"}, "no instrument"),
                ("D01", {"samples": [44]}, "three samples"),
                ("D01", {"method": "scan"}, "direct"),
                ("D01", {"value": float("nan")}, "finite"),
                ("D04", {"instrument_id": "SYN-CAL"}, "instrument type"),
                ("D04", {"value": -1, "samples": [-1] * 3}, "radius"),
                ("D04", {"value": 14, "samples": [14] * 3}, "radius"),
                ("D04", {"samples": [-1, 5, 5], "uncertainty": 4}, "radius"),
                ("D05", {"uncertainty": 10}, "positive"),
                ("D06", {"value": -1, "samples": [-1] * 3}, "positive"),
                ("D06", {"samples": [-1, 1, 3]}, "positive"),
                ("D06", {"samples": [0, 1, 2]}, "positive"),
                ("D06", {"samples": [0.98, 1, 1.02]}, "outside"),
                ("D07", {"value": 0, "samples": [0] * 3}, "positive"),
                ("D07", {"value": 0.5, "samples": [0.5] * 3}, "overlap"),
                ("D07", {"value": 44, "samples": [44] * 3}, "exceeds D01"),
            ]:
                with self.subTest(key=key, change=change):
                    record = json.loads(captured)
                    reading = next(item for item in record["readings"] if item["dimension_id"] == key)
                    reading.update(change)
                    path.write_text(json.dumps(record), encoding="utf-8")
                    with self.assertRaisesRegex(SystemExit, reason):
                        switch_blank.load_dimensions(path)

            for field, first in (("record_kind", '"documented_specification"'), ("value", "-1")):
                with self.subTest(duplicate=field):
                    key = f'"{field}":'
                    path.write_text(captured.replace(key, f"{key} {first}, {key}", 1), encoding="utf-8")
                    with self.assertRaisesRegex(SystemExit, "duplicate JSON field"):
                        switch_blank.load_dimensions(path)

            # A repeat just below the endpoint must not round back into the interval.
            path.write_text(captured.replace("43.99", "43.989999999999999999", 1), encoding="utf-8")
            with self.assertRaisesRegex(SystemExit, "precision"):
                switch_blank.load_dimensions(path)

            for index in (0, 1):
                with self.subTest(instrument=index):
                    record = json.loads(captured)
                    record["instruments"][index]["resolution_mm"] = None
                    path.write_text(json.dumps(record), encoding="utf-8")
                    with self.assertRaisesRegex(SystemExit, "resolution"):
                        switch_blank.load_dimensions(path)

            record = json.loads(captured)
            record["instruments"][0]["type"] = "micrometer"
            record["instruments"][1]["type"] = "gauge_pin"
            path.write_text(json.dumps(record), encoding="utf-8")
            self.assertEqual(switch_blank.load_dimensions(path)[0], expected)

            radius = next(item for item in record["readings"] if item["dimension_id"] == "D04")
            radius.update(value=0, samples=[0, 0, 0])
            path.write_text(json.dumps(record), encoding="utf-8")
            self.assertEqual(switch_blank.load_dimensions(path)[0]["D04"], 0)

            record["instruments"][0]["type"] = "camera"
            path.write_text(json.dumps(record), encoding="utf-8")
            with self.assertRaisesRegex(SystemExit, "instrument type"):
                switch_blank.load_dimensions(path)

            record = json.loads(captured)
            record["subject"]["part_id"] = "993-INT-DOOR-PULL-0001"
            path.write_text(json.dumps(record), encoding="utf-8")
            with self.assertRaisesRegex(SystemExit, "subject.part_id"):
                switch_blank.load_dimensions(path)

    def test_default_input_is_not_shadowed_by_a_declared_record(self) -> None:
        default = switch_blank.DEFAULT_MEASUREMENTS
        # A case-insensitive file system (macOS) must not resolve the default
        # input to a declared record either.
        for path in declared_records():
            self.assertNotEqual(path.name.lower(), default.name.lower())
        if not default.exists():
            with self.assertRaises(SystemExit) as raised:
                switch_blank.load_dimensions(default)
            self.assertIn("no measurement record", str(raised.exception.code))
        else:
            record = json.loads(default.read_text(encoding="utf-8"))
            self.assertEqual(record.get("record_kind", "physical_measurement"), "physical_measurement")


if __name__ == "__main__":
    unittest.main()
