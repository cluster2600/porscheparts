"""Safety boundaries for the empty 993 dashboard intake and private packet gate."""

from __future__ import annotations

import copy
import contextlib
import hashlib
import io
import json
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts import check_993_dashboard_intake as intake


class DashboardIntakeTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        source = intake.ROOT
        for relative in (intake.ASSEMBLY, intake.INTAKE / "packet-template.json", intake.INTAKE / "packet.schema.json"):
            destination = self.root / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source / relative, destination)
        self.template_path = self.root / intake.INTAKE / "packet-template.json"

    def _template(self) -> dict:
        return json.loads(self.template_path.read_text(encoding="utf-8"))

    def _write_template(self, data: dict) -> None:
        self.template_path.write_text(json.dumps(data), encoding="utf-8")

    def test_empty_public_template_is_closed(self) -> None:
        self.assertEqual(intake.check_template(self.root), [])
        packet = self._template()
        schema = json.loads((self.template_path.parent / "packet.schema.json").read_text(encoding="utf-8"))
        self.assertEqual(packet["schema_version"], schema["properties"]["schema_version"]["const"])
        self._write_template(dict(packet, schema_version="1.0.0"))
        self.assertTrue(any("schema_version" in e for e in intake.check_template(self.root)))
        packet["interface_evidence"][0]["observations"] = {"AB-H01": []}
        self._write_template(packet)
        self.assertTrue(any("must remain empty" in error for error in intake.check_template(self.root)))

    def test_non_object_public_template_and_schema_fail_closed(self) -> None:
        schema_path = self.root / intake.INTAKE / "packet.schema.json"
        original_schema = schema_path.read_text(encoding="utf-8")
        for value in (None, [], "text"):
            with self.subTest(value=value):
                self.template_path.write_text(json.dumps(value), encoding="utf-8")
                self.assertTrue(any("packet-template.json: expected object" in error
                                    for error in intake.check_template(self.root)))
        self.template_path.write_text((intake.ROOT / intake.INTAKE / "packet-template.json").read_text(encoding="utf-8"), encoding="utf-8")
        for value in (None, [], "text"):
            with self.subTest(schema=value):
                schema_path.write_text(json.dumps(value), encoding="utf-8")
                self.assertTrue(any("packet.schema.json: expected object" in error
                                    for error in intake.check_template(self.root)))
        schema_path.write_text(original_schema, encoding="utf-8")

    def test_non_object_private_packet_exits_nonzero(self) -> None:
        packet_path = self.root / "private-packet.json"
        for value in (None, [], "text"):
            with self.subTest(value=value):
                packet_path.write_text(json.dumps(value), encoding="utf-8")
                self.assertTrue(any("expected packet object" in error
                                    for error in intake.check_packet(packet_path, intake.ROOT)))
                output = io.StringIO()
                with contextlib.redirect_stdout(output):
                    result = intake.main(["--packet", str(packet_path)])
                self.assertNotEqual(result, 0)
                self.assertIn("expected packet object", output.getvalue())

    def test_non_object_measurement_record_is_refused(self) -> None:
        for value in (None, [], "text"):
            with self.subTest(value=value):
                packet = self._submission()
                raw = json.dumps(value).encode("utf-8")
                record_path = self.root / "measurement.json"
                record_path.write_bytes(raw)
                packet["measurement_records"].append({
                    "record_id": "MEAS-TEST-0001", "specimen_id": packet["specimen_id"],
                    "capture_state": "fitted", "relative_path": "measurement.json",
                    "sha256": hashlib.sha256(raw).hexdigest(), "bytes": len(raw),
                    "dimension_ids": [], "interface_measurand_ids": [], "calibration_asset_ids": [],
                })
                packet_path = self.root / "private-packet.json"
                packet_path.write_text(json.dumps(packet), encoding="utf-8")
                problems = intake.check_packet(packet_path, intake.ROOT)
                self.assertTrue(any("measurement_records[0]: expected measurement record object" in error
                                    for error in problems), problems)

    def test_template_rejects_prefilled_specimen_and_reading(self) -> None:
        data = self._template()
        data["specimen_id"] = "SPEC-993-DASH-0001"
        data["capture_campaign_id"] = "SESSION-993-DASH-TEST"
        data["interface_evidence"][0]["part_reading_ids"] = ["MEAS-TEST:BP_H01"]
        self._write_template(data)
        problems = intake.check_template(self.root)
        self.assertTrue(any("no specimen, campaign" in problem for problem in problems), problems)
        self.assertTrue(any("must remain empty" in problem for problem in problems), problems)

    def test_template_rejects_missing_interface_and_claim_schema_drift(self) -> None:
        data = self._template()
        data["interface_evidence"].pop()
        self._write_template(data)
        schema_path = self.root / intake.INTAKE / "packet.schema.json"
        schema = json.loads(schema_path.read_text(encoding="utf-8"))
        schema["properties"]["claims"]["properties"]["manufacturing_release"]["const"] = True
        schema_path.write_text(json.dumps(schema), encoding="utf-8")
        problems = intake.check_template(self.root)
        self.assertTrue(any("all 13 assembly interfaces" in problem for problem in problems), problems)
        self.assertTrue(any("claims must be fixed false" in problem for problem in problems), problems)

    def test_safe_file_rejects_traversal_symlink_and_hash_mismatch(self) -> None:
        base = self.root / "private"
        base.mkdir()
        file = base / "capture.bin"
        file.write_bytes(b"synthetic test bytes")
        digest = hashlib.sha256(file.read_bytes()).hexdigest()
        problems: list[str] = []
        self.assertEqual(intake._safe_file(base, "capture.bin", digest, file.stat().st_size, problems, "asset"), file.resolve())
        self.assertEqual(problems, [])
        intake._safe_file(base, "capture.bin", "0" * 64, file.stat().st_size, problems, "asset")
        self.assertTrue(any("does not match file bytes" in problem for problem in problems), problems)
        problems.clear()
        self.assertIsNone(intake._safe_file(base, "../capture.bin", digest, file.stat().st_size, problems, "asset"))
        self.assertTrue(any("path escapes" in problem for problem in problems), problems)
        outside = self.root / "outside.bin"
        outside.write_bytes(b"outside")
        (base / "linked.bin").symlink_to(outside)
        problems.clear()
        self.assertIsNone(intake._safe_file(base, "linked.bin", hashlib.sha256(outside.read_bytes()).hexdigest(), outside.stat().st_size, problems, "asset"))
        self.assertTrue(any("outside packet directory" in problem for problem in problems), problems)

    def _submission(self) -> dict:
        packet = copy.deepcopy(self._template())
        packet["packet_kind"] = "external_submission"
        packet["status"] = "submitted_unreviewed"
        packet["specimen_id"] = "SPEC-993-DASH-0001"
        packet["capture_campaign_id"] = "SESSION-993-DASH-TEST"
        packet["target_scenario"]["model_year_observed"] = 1996
        packet["target_scenario"]["physical_vehicle_confirmed"] = True
        packet["identity_evidence"]["E1_identifiers_visible"] = False
        packet["identity_evidence"]["E1_m_codes_observed"] = ["M564"]
        packet["identity_evidence"]["E2_region_shown"] = True
        packet["identity_evidence"]["E2_passenger_module_present"] = False
        packet["identity_evidence"]["E2_tear_line_present"] = False
        packet["identity_evidence"]["E2_passenger_flap_present"] = False
        packet["identity_evidence"]["E5_personal_data_removed"] = True
        packet["contract"]["sha256"] = "0" * 64
        packet["contract"]["status"] = "frozen_for_intake"
        packet["review"]["verdict"] = "submitted_unreviewed"
        for interface in packet["interface_evidence"]:
            interface["status"] = "submitted_unreviewed"
        return packet

    def _add_asset(self, packet: dict, asset_id: str, path: str, state: str, *, redacted: bool, kind: str | None = None, publication: bool = False) -> None:
        raw = f"synthetic {asset_id}".encode("ascii")
        (self.root / path).write_bytes(raw)
        packet["assets"].append({
            "asset_id": asset_id, "specimen_id": packet["specimen_id"],
            "kind": kind or ("option_label_redacted" if state == "fitted" else "interface_photo"),
            "capture_state": state, "relative_path": path,
            "sha256": hashlib.sha256(raw).hexdigest(), "bytes": len(raw),
            "creator_role": "test_contributor", "licence": "synthetic test only",
            "inspection_permission": True, "publication_permission": publication,
            "rights_proof_asset_id": "A-RIGHTS", "redacted": redacted,
        })

    def test_specimen_id_matches_existing_pet_gate_and_schema(self) -> None:
        self.assertIsNotNone(intake.SPECIMEN.fullmatch("SPEC-993-DASH-0001"))
        self.assertIsNone(intake.SPECIMEN.fullmatch("SPEC-993-DASH-TEST"))
        self.assertIsNone(intake.SPECIMEN.fullmatch("SPEC-993-DASH-00001"))
        schema = json.loads((self.root / intake.INTAKE / "packet.schema.json").read_text())
        patterns = [
            schema["properties"]["specimen_id"]["pattern"],
            schema["$defs"]["asset"]["properties"]["specimen_id"]["pattern"],
            schema["$defs"]["measurement_record"]["properties"]["specimen_id"]["pattern"],
        ]
        self.assertEqual(patterns, [intake.SPECIMEN.pattern] * 3)

    def test_selected_e1_asset_must_be_redacted_even_if_spare_is_redacted(self) -> None:
        packet = self._submission()
        self._add_asset(packet, "A-SELECTED", "selected.jpg", "fitted", redacted=False)
        self._add_asset(packet, "A-SPARE", "spare.jpg", "fitted", redacted=True)
        packet["identity_evidence"]["E1_option_label_asset_id"] = "A-SELECTED"
        path = self.root / "private-packet.json"
        path.write_text(json.dumps(packet), encoding="utf-8")
        problems = intake.check_packet(path, intake.ROOT)
        self.assertTrue(any("selected option label must be redacted" in problem for problem in problems), problems)

    def test_measurement_variant_must_match_dashboard_target(self) -> None:
        packet = self._submission()
        self._add_asset(packet, "A-HOST", "host.bin", "host", redacted=True, kind="host_scan", publication=True)
        self._add_asset(packet, "A-CAL", "cal.bin", "not_applicable", redacted=True, kind="instrument_calibration")
        record = json.loads((intake.ROOT / "catalog/templates/measurement-record.json").read_text())
        record["instruments"][0]["calibration"].update(status="calibrated", checked_on="2026-08-28")
        record["readings"][0]["dimension_id"] = "BP_H01"
        record["evidence"].update(level="A", files=["host.bin"])
        path = self.root / "private-packet.json"
        for variant in ("M564-LHD", "M002-LHD", "M564-RHD", "unknown_pending_verification"):
            with self.subTest(variant=variant):
                record["subject"]["variant"] = variant
                self.assertEqual(intake.validate_measurement(record), [])
                raw = json.dumps(record).encode()
                (self.root / "host.json").write_bytes(raw)
                packet["measurement_records"] = [{
                    "record_id": record["measurement_id"], "specimen_id": packet["specimen_id"],
                    "capture_state": "host", "relative_path": "host.json",
                    "sha256": hashlib.sha256(raw).hexdigest(), "bytes": len(raw),
                    "dimension_ids": [], "interface_measurand_ids": ["BP_H01"], "calibration_asset_ids": ["A-CAL"],
                }]
                path.write_text(json.dumps(packet))
                problems = intake.check_packet(path, intake.ROOT)
                self.assertEqual(any("measurement_records[0]" in error and "subject.variant" in error
                                     for error in problems), variant != "M564-LHD", problems)

    def test_duplicate_json_fields_cannot_hide_conflicting_evidence(self) -> None:
        path = self.root / "private-packet.json"
        for raw in ('{"specimen_id":"SPEC-993-DASH-0022","specimen_id":"SPEC-993-DASH-0001"}',
                    '{"samples":[{"count":1,"count":4}]}'):
            path.write_text(raw)
            self.assertTrue(any("duplicate JSON field" in error for error in intake.check_packet(path)))

    def test_nonfinite_and_overflowing_json_numbers_are_refused(self) -> None:
        path = self.root / "private-packet.json"
        for token in ("NaN", "Infinity", "-Infinity", "1e400", "-1e400", "9" * 400):
            with self.subTest(token=token):
                path.write_text('{"uncertainty": ' + token + '}', encoding="utf-8")
                self.assertTrue(any("non-finite JSON number" in error for error in intake.check_packet(path)))

        path.write_text('{"samples": [-9.979999999999999999]}', encoding="utf-8")
        self.assertTrue(any("precision" in error for error in intake.check_packet(path)))

    def test_switch_opening_and_vehicle_datum_repeats_must_stay_inside_signed_bounds(self) -> None:
        packet = self._submission()
        self._add_asset(packet, "A-HOST", "host.bin", "host", redacted=True, kind="host_scan", publication=True)
        self._add_asset(packet, "A-CAL", "cal.bin", "not_applicable", redacted=True, kind="instrument_calibration")
        record = json.loads((intake.ROOT / "catalog/templates/measurement-record.json").read_text())
        record["subject"]["variant"] = "M564-LHD"
        record["instruments"][0]["calibration"].update(status="calibrated", checked_on="2026-08-28")
        record["evidence"].update(level="A", files=["host.bin"])
        dimensions = ["SW_H02", "VF_H01"]
        reading = record["readings"][0]
        record["readings"] = [dict(reading, dimension_id=key, value=-10, uncertainty=0.02) for key in dimensions]
        row = next(row for row in packet["interface_evidence"] if row["interface_id"] == "IF_SWITCHES_TO_HOST")
        row["host_reading_ids"] = [record["measurement_id"] + ":SW_H02"]
        packet["vehicle_frame_reading_ids"] = [record["measurement_id"] + ":VF_H01"]
        path = self.root / "packet.json"
        for samples, outside in (([-10.02, -10, -9.98], False), ([-10.03, -9.99, -9.98], True),
                                 ([-10.02, -10.01, -9.97], True)):
            with self.subTest(samples=samples):
                for item in record["readings"]:
                    item["samples"] = samples
                self.assertEqual(intake.validate_measurement(record), [])
                raw = json.dumps(record).encode()
                (self.root / "host.json").write_bytes(raw)
                packet["measurement_records"] = [{
                    "record_id": record["measurement_id"], "specimen_id": packet["specimen_id"],
                    "capture_state": "host", "relative_path": "host.json",
                    "sha256": hashlib.sha256(raw).hexdigest(), "bytes": len(raw),
                    "dimension_ids": [], "interface_measurand_ids": dimensions, "calibration_asset_ids": ["A-CAL"],
                }]
                path.write_text(json.dumps(packet))
                problems = [error for error in intake.check_packet(path) if error.startswith("measurement_records[0]")]
                expected = [f"measurement_records[0]: {key} sample outside the stated uncertainty"
                            for key in dimensions] if outside else []
                self.assertEqual(problems, expected)

    def test_trim_and_contract_lengths_require_millimetres(self) -> None:
        path = self.root / "private-packet.json"
        for state, ids in (("removed", ["D01", "D14", "TB_P01"]), ("host", ["BP_H01", "VF_H01"])):
            packet = self._submission()
            self._add_asset(packet, "A-SCAN", "scan.bin", state, redacted=True, kind=f"{state}_scan", publication=True)
            self._add_asset(packet, "A-CAL", "cal.bin", "not_applicable", redacted=True, kind="instrument_calibration")
            record = json.loads((intake.ROOT / "catalog/templates/measurement-record.json").read_text())
            record["subject"]["variant"] = "M564-LHD"
            record["instruments"][0]["calibration"].update(status="calibrated", checked_on="2026-08-28")
            record["evidence"].update(level="A", files=["scan.bin"])
            sample = record["readings"][0]
            for unit, part in (("mm", None), ("kg", None), ("deg", None),
                               ("mm", "993-INT-DASHBOARD-TRIM-0001"), ("mm", "993-ENG-CARRIER-0001")):
                with self.subTest(state=state, unit=unit, part=part):
                    record["subject"]["part_id"] = part
                    record["readings"] = [dict(sample, dimension_id=name, unit=unit) for name in ids]
                    self.assertEqual(intake.validate_measurement(record), [])
                    raw = json.dumps(record).encode()
                    (self.root / "measurement.json").write_bytes(raw)
                    packet["measurement_records"] = [{
                        "record_id": record["measurement_id"], "specimen_id": packet["specimen_id"],
                        "capture_state": state, "relative_path": "measurement.json",
                        "sha256": hashlib.sha256(raw).hexdigest(), "bytes": len(raw),
                        "dimension_ids": [name for name in ids if name in intake.DIMENSIONS],
                        "interface_measurand_ids": [name for name in ids if name not in intake.DIMENSIONS],
                        "calibration_asset_ids": ["A-CAL"],
                    }]
                    path.write_text(json.dumps(packet))
                    problems = intake.check_packet(path)
                    self.assertEqual(any("subject.part_id" in error for error in problems),
                                     state == "removed" and part == "993-ENG-CARRIER-0001")
                    for name in ids:
                        self.assertEqual(any(f"{name} requires mm" in error for error in problems), unit != "mm")

    def test_copying_a_scan_does_not_supply_an_independent_capture_state(self) -> None:
        packet = self._submission()
        for state in ("fitted", "removed", "host"):
            self._add_asset(packet, f"A-{state.upper()}", f"{state}.bin", state, redacted=True,
                            kind=f"{state}_scan", publication=True)
        path = self.root / "private-packet.json"
        path.write_text(json.dumps(packet))
        self.assertFalse(any("same capture bytes" in error for error in intake.check_packet(path, intake.ROOT)))
        fitted, removed, host = packet["assets"]
        for copy_asset in (removed, host):
            shutil.copyfile(self.root / fitted["relative_path"], self.root / copy_asset["relative_path"])
            copy_asset.update(sha256=fitted["sha256"], bytes=fitted["bytes"])
        path.write_text(json.dumps(packet))
        problems = intake.check_packet(path, intake.ROOT)
        self.assertEqual(sum("same capture bytes" in error for error in problems), 2, problems)

    def test_measurement_and_interface_need_capture_evidence_beyond_calibration(self) -> None:
        packet = self._submission()
        self._add_asset(packet, "A-CAL", "cal.bin", "host", redacted=True, kind="instrument_calibration")
        self._add_asset(packet, "A-PHOTO", "photo.jpg", "host", redacted=True, kind="interface_photo", publication=True)
        self._add_asset(packet, "A-SCAN", "scan.bin", "host", redacted=True, kind="host_scan", publication=True)
        row = next(row for row in packet["interface_evidence"] if row["interface_id"] == "IF_BODY_PANEL_TO_SHELL")
        record = json.loads((intake.ROOT / "catalog/templates/measurement-record.json").read_text())
        record["subject"]["variant"] = "M564-LHD"
        record["instruments"][0]["calibration"].update(status="calibrated", checked_on="2026-08-28")
        record["readings"][0]["dimension_id"] = "BP_H01"
        row["host_reading_ids"] = [record["measurement_id"] + ":BP_H01"]
        path = self.root / "private-packet.json"
        for ids in (["A-CAL"], ["A-SCAN"], ["A-CAL", "A-PHOTO"]):
            with self.subTest(ids=ids):
                row["asset_ids"] = ids
                files = [asset["relative_path"] for asset in packet["assets"] if asset["asset_id"] in ids]
                record["evidence"].update(level="A", files=files)
                self.assertEqual(intake.validate_measurement(record), [])
                raw = json.dumps(record).encode()
                (self.root / "host.json").write_bytes(raw)
                packet["measurement_records"] = [{
                    "record_id": record["measurement_id"], "specimen_id": packet["specimen_id"],
                    "capture_state": "host", "relative_path": "host.json",
                    "sha256": hashlib.sha256(raw).hexdigest(), "bytes": len(raw),
                    "dimension_ids": [], "interface_measurand_ids": ["BP_H01"], "calibration_asset_ids": ["A-CAL"],
                }]
                path.write_text(json.dumps(packet))
                problems = intake.check_packet(path)
                missing = ids == ["A-CAL"]
                self.assertEqual("measurement_records[0]: host photo or scan required" in problems, missing)
                self.assertEqual("interface_evidence[IF_BODY_PANEL_TO_SHELL]: interface images/captures missing" in problems, missing)

    def test_identity_label_alone_cannot_show_an_interface(self) -> None:
        packet = self._submission()
        self._add_asset(packet, "A-LABEL", "label.jpg", "removed", redacted=True, kind="trim_label", publication=True)
        row = packet["interface_evidence"][0]
        row["asset_ids"] = ["A-LABEL"]
        path = self.root / "private-packet.json"
        path.write_text(json.dumps(packet))
        self.assertIn(f"interface_evidence[{row['interface_id']}]: interface images/captures missing",
                      intake.check_packet(path))

    def test_an_extra_capture_cannot_contradict_its_kind(self) -> None:
        packet = self._submission()
        path = self.root / "private-packet.json"
        self._add_asset(packet, "A-FITTED", "fitted.bin", "fitted", redacted=True, kind="fitted_scan", publication=True)
        self._add_asset(packet, "A-EXTRA", "extra.bin", "host", redacted=True, kind="fitted_scan", publication=True)
        for kind, state, valid in (("fitted_scan", "host", False), ("reverse_support_scan", "removed", True),
                                   ("trim_label", "host", False), ("interface_photo", "not_applicable", False),
                                   ("interface_photo", "fitted", True)):
            with self.subTest(kind=kind, state=state):
                packet["assets"][-1].update(kind=kind, capture_state=state)
                path.write_text(json.dumps(packet))
                problems = intake.check_packet(path)
                self.assertEqual("assets[A-EXTRA]: image kind contradicts capture state" in problems, not valid)

    def test_host_measurement_cannot_cite_fitted_asset(self) -> None:
        packet = self._submission()
        self._add_asset(packet, "A-FITTED", "fitted.jpg", "fitted", redacted=True)
        record = json.loads((intake.ROOT / "catalog/templates/measurement-record.json").read_text())
        record["measurement_id"] = "MEAS-HOST-0001"
        record["readings"][0]["dimension_id"] = "BP_H01"
        record["evidence"]["files"] = ["fitted.jpg"]
        raw = json.dumps(record).encode("utf-8")
        (self.root / "host-measurement.json").write_bytes(raw)
        packet["measurement_records"].append({
            "record_id": "MEAS-HOST-0001", "specimen_id": packet["specimen_id"],
            "capture_state": "host", "relative_path": "host-measurement.json",
            "sha256": hashlib.sha256(raw).hexdigest(), "bytes": len(raw),
            "dimension_ids": [], "interface_measurand_ids": ["BP_H01"],
            "calibration_asset_ids": [],
        })
        path = self.root / "private-packet.json"
        path.write_text(json.dumps(packet), encoding="utf-8")
        problems = intake.check_packet(path, intake.ROOT)
        self.assertTrue(any("fitted.jpg is not from host capture state" in problem for problem in problems), problems)

    def test_vehicle_frame_requires_all_four_host_datums(self) -> None:
        packet = self._submission()
        self._add_asset(packet, "A-HOSTSCAN", "host.jpg", "host", redacted=True)
        record = json.loads((intake.ROOT / "catalog/templates/measurement-record.json").read_text())
        record["measurement_id"] = "MEAS-HOST-0001"
        record["readings"] = []
        for number in range(1, 5):
            reading = copy.deepcopy(json.loads((intake.ROOT / "catalog/templates/measurement-record.json").read_text())["readings"][0])
            reading["dimension_id"] = f"VF_H{number:02}"
            record["readings"].append(reading)
        record["evidence"]["files"] = ["host.jpg"]
        raw = json.dumps(record).encode("utf-8")
        (self.root / "frame-measurement.json").write_bytes(raw)
        packet["measurement_records"].append({
            "record_id": "MEAS-HOST-0001", "specimen_id": packet["specimen_id"],
            "capture_state": "host", "relative_path": "frame-measurement.json",
            "sha256": hashlib.sha256(raw).hexdigest(), "bytes": len(raw),
            "dimension_ids": [], "interface_measurand_ids": [f"VF_H{number:02}" for number in range(1, 5)],
            "calibration_asset_ids": [],
        })
        packet["vehicle_frame_reading_ids"] = [f"MEAS-HOST-0001:VF_H{number:02}" for number in range(1, 4)]
        path = self.root / "private-packet.json"
        path.write_text(json.dumps(packet), encoding="utf-8")
        problems = intake.check_packet(path, intake.ROOT)
        self.assertTrue(any("vehicle_frame_reading_ids: contract datum coverage differs" in problem and "VF_H04" in problem for problem in problems), problems)
        packet["vehicle_frame_reading_ids"].append("MEAS-HOST-0001:VF_H04")
        path.write_text(json.dumps(packet), encoding="utf-8")
        problems = intake.check_packet(path, intake.ROOT)
        self.assertFalse(any("vehicle_frame_reading_ids: contract datum coverage differs" in problem for problem in problems), problems)

    def test_vehicle_frame_rejects_part_state_reading(self) -> None:
        packet = self._submission()
        self._add_asset(packet, "A-FITTED", "fitted.jpg", "fitted", redacted=True)
        record = json.loads((intake.ROOT / "catalog/templates/measurement-record.json").read_text())
        record["measurement_id"] = "MEAS-FITTED-0001"
        record["readings"][0]["dimension_id"] = "VF_H01"
        record["evidence"]["files"] = ["fitted.jpg"]
        raw = json.dumps(record).encode("utf-8")
        (self.root / "fitted-measurement.json").write_bytes(raw)
        packet["measurement_records"].append({
            "record_id": "MEAS-FITTED-0001", "specimen_id": packet["specimen_id"],
            "capture_state": "fitted", "relative_path": "fitted-measurement.json",
            "sha256": hashlib.sha256(raw).hexdigest(), "bytes": len(raw),
            "dimension_ids": [], "interface_measurand_ids": ["VF_H01"],
            "calibration_asset_ids": [],
        })
        packet["vehicle_frame_reading_ids"] = ["MEAS-FITTED-0001:VF_H01"]
        path = self.root / "private-packet.json"
        path.write_text(json.dumps(packet), encoding="utf-8")
        problems = intake.check_packet(path, intake.ROOT)
        self.assertTrue(any("vehicle_frame_reading_ids: missing or wrong-state host reading" in problem for problem in problems), problems)

    def test_pet_preflight_refuses_hidden_tear_line_and_missing_region(self) -> None:
        packet = self._submission()
        packet["identity_evidence"]["E2_tear_line_present"] = True
        packet["identity_evidence"]["E2_region_shown"] = False
        path = self.root / "private-packet.json"
        path.write_text(json.dumps(packet), encoding="utf-8")
        problems = intake.check_packet(path, intake.ROOT)
        self.assertTrue(any("PET E1–E5 preflight refused: E2: tear_line" in problem for problem in problems), problems)
        self.assertTrue(any("PET E1–E5 preflight refused: E2: photographs do not show" in problem for problem in problems), problems)

    def test_pet_preflight_requires_two_fitted_removed_marks_and_rights(self) -> None:
        packet = self._submission()
        packet["identity_evidence"]["E5_personal_data_removed"] = False
        path = self.root / "private-packet.json"
        path.write_text(json.dumps(packet), encoding="utf-8")
        problems = intake.check_packet(path, intake.ROOT)
        self.assertTrue(any("E4_linking_marks: at least two" in problem for problem in problems), problems)
        self.assertTrue(any("PET E1–E5 preflight refused: E4: fewer than two marks" in problem for problem in problems), problems)
        self.assertTrue(any("PET E1–E5 preflight refused: E5:" in problem for problem in problems), problems)

    def test_linking_marks_need_distinct_ids_and_both_capture_states(self) -> None:
        packet = self._submission()
        self._add_asset(packet, "A-FITTED1", "fitted-one.jpg", "fitted", redacted=True)
        self._add_asset(packet, "A-REMOVED1", "removed-one.jpg", "removed", redacted=True)
        self._add_asset(packet, "A-FITTED2", "fitted-two.jpg", "fitted", redacted=True)
        packet["identity_evidence"]["E4_linking_marks"] = [
            {"mark_id": "MARK-ONE", "fitted_asset_id": "A-FITTED1", "removed_asset_id": "A-REMOVED1"},
            {"mark_id": "MARK-ONE", "fitted_asset_id": "A-FITTED2", "removed_asset_id": "A-FITTED2"},
        ]
        path = self.root / "private-packet.json"
        path.write_text(json.dumps(packet), encoding="utf-8")
        problems = intake.check_packet(path, intake.ROOT)
        self.assertTrue(any("mark_id: invalid or duplicate" in problem for problem in problems), problems)
        self.assertTrue(any("removed_asset_id: must reference a removed capture" in problem for problem in problems), problems)
        self.assertTrue(any("PET E1–E5 preflight refused: E4: fewer than two marks" in problem for problem in problems), problems)

    def test_linking_marks_require_photos_even_when_capture_state_matches(self) -> None:
        packet = self._submission()
        self._add_asset(packet, "A-FITTED", "fit.bin", "fitted", redacted=True, kind="instrument_calibration")
        self._add_asset(packet, "A-REMOVED", "removed.bin", "removed", redacted=True, kind="removed_scan")
        packet["identity_evidence"]["E4_linking_marks"] = [
            {"mark_id": mark, "fitted_asset_id": "A-FITTED", "removed_asset_id": "A-REMOVED"}
            for mark in ("MARK-ONE", "MARK-TWO")
        ]
        path = self.root / "private-packet.json"
        path.write_text(json.dumps(packet))
        problems = intake.check_packet(path)
        for state in ("fitted", "removed"):
            self.assertTrue(any(f"{state}_asset_id: expected photographic evidence" in e for e in problems))

    def test_contract_datum_mapping_is_reversible_and_complete(self) -> None:
        contract = json.loads((intake.ROOT / intake.CONTRACT).read_text())
        all_datums = [datum["id"] for interface in contract["interfaces"] for side in ("part_datums", "host_datums") for datum in interface[side]]
        self.assertEqual(len(all_datums), 56)
        self.assertEqual(len(set(all_datums)), 56)
        for datum_id in all_datums:
            mapped = intake.contract_datum_to_measurand(datum_id)
            self.assertEqual(intake.measurand_to_contract_datum(mapped), datum_id)
        for interface in contract["interfaces"]:
            row = {
                "part_reading_ids": [f"MEAS-PART-0001:{intake.contract_datum_to_measurand(d['id'])}" for d in interface["part_datums"] if d["unit"] == "mm"],
                "host_reading_ids": [f"MEAS-HOST-0001:{intake.contract_datum_to_measurand(d['id'])}" for d in interface["host_datums"] if d["unit"] == "mm"],
            }
            problems: list[str] = []
            intake._check_contract_coverage(row, interface, problems, interface["interface_id"])
            self.assertEqual(problems, [])
            for datum in interface["host_datums"]:
                if datum["unit"] == "1":
                    wrong = dict(row, host_reading_ids=[*row["host_reading_ids"], "MEAS-HOST-0001:" + datum["id"].replace("-", "_")])
                    errors: list[str] = []
                    intake._check_contract_coverage(wrong, interface, errors, interface["interface_id"])
                    self.assertTrue(any("coverage differs" in error for error in errors))
            if row["host_reading_ids"]:
                row["host_reading_ids"].pop()
                intake._check_contract_coverage(row, interface, problems, interface["interface_id"])
                self.assertTrue(any("coverage differs" in problem for problem in problems), problems)

    def test_observations_bind_repeated_photos_and_counts_to_the_right_interface(self) -> None:
        packet = self._submission()
        views = {}
        for state in ("fitted", "removed", "host"):
            views[state] = [f"A-{state.upper()}{i}" for i in range(3)]
            for name in views[state]:
                self._add_asset(packet, name, name + ".jpg", state, redacted=True, kind="interface_photo", publication=True)
        for idx, key, kind in ((0, "E1_option_label_asset_id", "option_label_redacted"),
                               (3, "E2_passenger_reverse_asset_id", "passenger_reverse")):
            packet["assets"][idx]["kind"] = kind
            packet["identity_evidence"][key] = packet["assets"][idx]["asset_id"]
        observations = {
            "TB-P06": [{"asset_id": views["removed"][1], "count": 4} for _ in range(3)],
            "TB-H04": [{"asset_id": name, "count": 4} for name in views["host"]],
            "GB-H04": views["removed"], "CP-H01": views["fitted"][1:] + [views["host"][0]],
            "SW-H01": views["fitted"][1:] + [views["host"][0]], "KS-H03": views["host"],
            "AB-H01": views["fitted"], "AB-H02": views["removed"], "AB-H03": views["fitted"][1:] + ["A-HUB"],
        }
        self._add_asset(packet, "A-HUB", "hub.jpg", "fitted", redacted=True, kind="interface_photo", publication=True)
        contract = json.loads((intake.ROOT / intake.CONTRACT).read_text())
        rows = {row["interface_id"]: row for row in packet["interface_evidence"]}
        for interface in contract["interfaces"]:
            row = rows[interface["interface_id"]]
            row["observations"] = {d["id"]: observations[d["id"]] for d in interface["part_datums"] + interface["host_datums"]
                                   if d["unit"] == "1"}
            row["asset_ids"] = [asset["asset_id"] for asset in packet["assets"]]
        path = self.root / "private-packet.json"

        def problems():
            path.write_text(json.dumps(packet))
            return [error for error in intake.check_packet(path) if "observations" in error]

        self.assertEqual(problems(), [])
        counts = observations["TB-P06"]
        for value in (False, -1, 1.5, 3):
            counts[0]["count"] = value
            self.assertTrue(problems(), value)
        for sample in counts:
            sample["count"] = 3
        self.assertTrue(problems())
        for sample in counts:
            sample["count"] = 4
        airbag = rows["IF_AIRBAG_CONFIGURATION"]
        for invalid in ([], views["removed"], ["A-HUB"] * 3, [1, 2, 3], views["fitted"][1:] + ["A-HUB"]):
            airbag["observations"]["AB-H01"] = invalid
            self.assertTrue(problems(), invalid)
        airbag["observations"]["AB-H01"] = views["fitted"]
        packet["assets"][1]["redacted"] = False
        self.assertTrue(problems())
        packet["assets"][1]["redacted"] = True
        airbag["asset_ids"].remove("A-HUB")
        self.assertTrue(problems())
        airbag["asset_ids"].append("A-HUB")
        del airbag["observations"]["AB-H03"]
        self.assertTrue(problems())

    def test_submission_rejects_variant_conflict_and_release_claim(self) -> None:
        packet = self._submission()
        packet["identity_evidence"]["E1_m_codes_observed"] = ["M564", "M562"]
        packet["identity_evidence"]["E2_passenger_module_present"] = True
        packet["claims"]["occupant_safety"] = True
        path = self.root / "private-packet.json"
        path.write_text(json.dumps(packet), encoding="utf-8")
        problems = intake.check_packet(path, self.root)
        self.assertTrue(any("M562 passenger airbag is out of scope" in problem for problem in problems), problems)
        self.assertTrue(any("PET E1–E5 preflight refused: E1: M562" in problem for problem in problems), problems)
        self.assertTrue(any("passenger restraint configuration" in problem for problem in problems), problems)
        self.assertTrue(any("all claims must remain false" in problem for problem in problems), problems)
        self.assertTrue(any("not independently frozen" in problem or "cannot read JSON" in problem for problem in problems), problems)

    def test_m564_mixed_with_rs_codes_does_not_pass_non_rs_target(self) -> None:
        for rs_code in ("M002", "M003"):
            with self.subTest(rs_code=rs_code):
                packet = self._submission()
                packet["identity_evidence"]["E1_m_codes_observed"] = ["M564", rs_code]
                path = self.root / "private-packet.json"
                path.write_text(json.dumps(packet), encoding="utf-8")
                problems = intake.check_packet(path, intake.ROOT)
                self.assertTrue(any("Carrera RS M002/M003 is outside the non-RS target" in problem for problem in problems), problems)

    def test_observed_trim_number_preserves_pet_held_reason(self) -> None:
        packet = self._submission()
        identity = packet["identity_evidence"]
        identity["E3_trim_part_number_observed"] = "993 552 055 00"
        assets = (
            ("A-OPTION", "option.jpg", "fitted", "option_label_redacted"),
            ("A-REVERSE", "reverse.jpg", "removed", "passenger_reverse"),
            ("A-TRIM", "trim.jpg", "removed", "trim_label"),
            ("A-RIGHTS", "rights.txt", "not_applicable", "rights_grant"),
            ("A-CONTINUITY", "continuity.json", "not_applicable", "continuity_manifest"),
            ("A-FITMARK1", "fitted-mark-one.jpg", "fitted", "interface_photo"),
            ("A-REMMARK1", "removed-mark-one.jpg", "removed", "interface_photo"),
            ("A-FITMARK2", "fitted-mark-two.jpg", "fitted", "interface_photo"),
            ("A-REMMARK2", "removed-mark-two.jpg", "removed", "interface_photo"),
        )
        for asset_id, path, state, kind in assets:
            self._add_asset(packet, asset_id, path, state, redacted=True, kind=kind, publication=True)
        for asset in packet["assets"]:
            asset["rights_proof_asset_id"] = None if asset["asset_id"] == "A-RIGHTS" else "A-RIGHTS"
        identity["E1_option_label_asset_id"] = "A-OPTION"
        identity["E2_passenger_reverse_asset_id"] = "A-REVERSE"
        identity["E3_trim_label_asset_id"] = "A-TRIM"
        identity["E4_continuity_manifest_asset_id"] = "A-CONTINUITY"
        identity["E5_rights_manifest_asset_id"] = "A-RIGHTS"
        identity["E4_linking_marks"] = [
            {"mark_id": "MARK-ONE", "fitted_asset_id": "A-FITMARK1", "removed_asset_id": "A-REMMARK1"},
            {"mark_id": "MARK-TWO", "fitted_asset_id": "A-FITMARK2", "removed_asset_id": "A-REMMARK2"},
        ]
        continuity = {
            "specimen_id": packet["specimen_id"], "capture_campaign_id": packet["capture_campaign_id"],
            "asset_ids": [asset["asset_id"] for asset in packet["assets"]],
            "measurement_record_ids": [], "linking_marks": identity["E4_linking_marks"],
        }
        raw = json.dumps(continuity).encode("utf-8")
        (self.root / "continuity.json").write_bytes(raw)
        manifest = next(asset for asset in packet["assets"] if asset["asset_id"] == "A-CONTINUITY")
        manifest["bytes"] = len(raw)
        manifest["sha256"] = hashlib.sha256(raw).hexdigest()
        path = self.root / "private-packet.json"
        path.write_text(json.dumps(packet), encoding="utf-8")
        held: list[str] = []
        intake.check_packet(path, intake.ROOT, hold_reasons=held)
        self.assertTrue(any("E3: trim label is not confirmed against the matrix" in reason for reason in held), held)

    def test_cli_prints_pet_hold_reasons(self) -> None:
        output = io.StringIO()

        def held_packet(_path: Path, root: Path = intake.ROOT, hold_reasons: list[str] | None = None) -> list[str]:
            self.assertIsNotNone(hold_reasons)
            hold_reasons.append("E3: trim label is not confirmed against the matrix; open a contradiction")
            return []

        with patch.object(intake, "check_template", return_value=[]), patch.object(intake, "check_packet", side_effect=held_packet), contextlib.redirect_stdout(output):
            result = intake.main(["--packet", str(self.root / "synthetic-packet.json")])
        self.assertEqual(result, 0)
        self.assertIn("HOLD PET E1–E5: E3: trim label is not confirmed", output.getvalue())
        self.assertIn("held for independent review", output.getvalue())

    def test_submission_rejects_mixed_specimen_and_unverified_rights(self) -> None:
        packet = self._submission()
        packet["assets"].append({
            "asset_id": "A-TEST", "specimen_id": "SPEC-993-DASH-0002", "kind": "option_label_redacted",
            "capture_state": "fitted", "relative_path": "../escape.bin", "sha256": "0" * 64,
            "bytes": 12, "creator_role": "contributor", "licence": "private inspection only",
            "inspection_permission": False, "publication_permission": False,
            "rights_proof_asset_id": None, "redacted": False,
        })
        packet["identity_evidence"]["E1_option_label_asset_id"] = "A-TEST"
        path = self.root / "private-packet.json"
        path.write_text(json.dumps(packet), encoding="utf-8")
        problems = intake.check_packet(path, self.root)
        self.assertTrue(any("different specimen" in problem for problem in problems), problems)
        self.assertTrue(any("path escapes" in problem for problem in problems), problems)
        self.assertTrue(any("explicit permissions required" in problem for problem in problems), problems)
        self.assertTrue(any("option label must be redacted" in problem for problem in problems), problems)

    def test_submission_rejects_continuity_manifest_from_another_campaign(self) -> None:
        packet = self._submission()
        continuity = {
            "specimen_id": packet["specimen_id"],
            "capture_campaign_id": "SESSION-993-DASH-OTHER",
            "asset_ids": ["A-CONTINUITY"],
            "measurement_record_ids": [],
        }
        raw = json.dumps(continuity).encode("utf-8")
        (self.root / "continuity.json").write_bytes(raw)
        packet["assets"].append({
            "asset_id": "A-CONTINUITY", "specimen_id": packet["specimen_id"],
            "kind": "continuity_manifest", "capture_state": "not_applicable",
            "relative_path": "continuity.json", "sha256": hashlib.sha256(raw).hexdigest(),
            "bytes": len(raw), "creator_role": "contributor", "licence": "private inspection only",
            "inspection_permission": True, "publication_permission": False,
            "rights_proof_asset_id": "A-RIGHTS", "redacted": True,
        })
        packet["identity_evidence"]["E4_continuity_manifest_asset_id"] = "A-CONTINUITY"
        path = self.root / "private-packet.json"
        path.write_text(json.dumps(packet), encoding="utf-8")
        problems = intake.check_packet(path, self.root)
        self.assertTrue(any("capture campaign mismatch" in problem for problem in problems), problems)


if __name__ == "__main__":
    unittest.main()
