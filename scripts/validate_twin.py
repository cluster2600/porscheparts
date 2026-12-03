#!/usr/bin/env python3
"""Validate the checked-in digital-twin reference envelope.

The root parameters are the USA profile and must cite the measurement register.
The ROW profile must cite the page-checked record of the dimension sheet: every
ROW parameter is a page_checked, standard-chassis cell of its Row column, and
no ROW value may come from a USA-column cell.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "twins" / "993-reference-envelope" / "reference-envelope.json"
MEASUREMENTS = ROOT / "catalog" / "measurements" / "MEAS-MANUAL-993-ALL.json"
PAGE_CHECKED = ROOT / "catalog" / "manual" / "page-checked" / "993-workshop-manual-group0-dimensions.json"
SOURCE_ID_PATTERN = re.compile(r"^SRC-[A-Z0-9][A-Z0-9._-]{2,63}$")
EXPECTED_PARAMETERS = {
    "length_mm",
    "width_mm",
    "height_mm",
    "wheelbase_mm",
    "front_track_mm",
    "rear_track_mm",
    "ground_clearance_mm",
}


def page_checked_rows(record: Any) -> dict[str, dict[str, Any]]:
    if not isinstance(record, dict):
        return {}
    rows: dict[str, dict[str, Any]] = {}
    groups = [record.get("records", [])]
    angles = record.get("angles_not_converted")
    if isinstance(angles, dict):
        groups.append(angles.get("records", []))
    for group in groups:
        for row in group if isinstance(group, list) else []:
            if isinstance(row, dict) and isinstance(row.get("id"), str):
                rows[row["id"]] = row
    return rows


def validate_page_checked(
    record: Any, rows: dict[str, dict[str, Any]], measurements: dict[str, dict[str, Any]]
) -> list[str]:
    """Check the page-checked record and its links to the measurement register."""
    if not isinstance(record, dict):
        return ["page-checked record: expected an object"]
    errors: list[str] = []
    if record.get("source_id") != "SRC-PORSCHE-WORKSHOP-MANUAL-993":
        errors.append("page-checked record: unexpected source_id")
    copies = record.get("copies_read")
    if not isinstance(copies, list) or not copies:
        errors.append("page-checked record: copies_read is empty")
    else:
        for copy in copies:
            if not isinstance(copy, dict) or copy.get("pdf_page") != 19:
                errors.append("page-checked record: every copy read must cite PDF p.19")
            elif not re.fullmatch(r"[0-9a-f]{64}", str(copy.get("sha256", ""))):
                errors.append(f"page-checked record: copy {copy.get('id')} has no SHA-256")
    seen: set[str] = set()
    for group in (record.get("records", []), (record.get("angles_not_converted") or {}).get("records", [])):
        for row in group if isinstance(group, list) else []:
            row_id = row.get("id") if isinstance(row, dict) else None
            if not isinstance(row_id, str) or row_id in seen:
                errors.append(f"page-checked record: missing or duplicate id {row_id!r}")
                continue
            seen.add(row_id)
            if row.get("column") not in {"Row", "USA"}:
                errors.append(f"page-checked {row_id}: column must be Row or USA")
            if row.get("chassis") not in {"standard", "sport"}:
                errors.append(f"page-checked {row_id}: chassis must be standard or sport")
            value_id = row.get("measurement_value_id")
            if value_id is not None:
                measured = measurements.get(value_id)
                if measured is None:
                    errors.append(f"page-checked {row_id}: {value_id} not found in measurement registry")
                elif measured.get("pdf_page") != 19 or measured.get("value_text") != row.get("value_text"):
                    errors.append(f"page-checked {row_id}: {value_id} disagrees with the page-checked cell")
    return errors


def validate_row_profile(profile: Any, rows: dict[str, dict[str, Any]]) -> list[str]:
    """Every ROW parameter must equal a page_checked, standard-chassis Row-column cell."""
    if not isinstance(profile, dict):
        return ["variant_profiles.ROW: expected an object"]
    errors: list[str] = []
    if profile.get("status") != "built":
        errors.append("variant_profiles.ROW.status: expected built")
    if profile.get("page_checked_record") != str(PAGE_CHECKED.relative_to(ROOT)):
        errors.append("variant_profiles.ROW.page_checked_record: unexpected path")
    master_file = profile.get("master_file")
    if not isinstance(master_file, str) or not (ROOT / master_file).is_file():
        errors.append("variant_profiles.ROW.master_file: referenced source file does not exist")
    parameters = profile.get("parameters")
    if not isinstance(parameters, dict) or set(parameters) != EXPECTED_PARAMETERS:
        return errors + ["variant_profiles.ROW.parameters: expected the seven envelope dimensions"]
    cited: set[str] = set()
    for name, parameter in parameters.items():
        label = f"variant_profiles.ROW.parameters.{name}"
        if not isinstance(parameter, dict):
            errors.append(f"{label}: expected an object")
            continue
        row = rows.get(parameter.get("page_checked_id"))
        if row is None or parameter.get("page_checked_id") in cited:
            errors.append(f"{label}.page_checked_id: missing, duplicate or not in the page-checked record")
            continue
        cited.add(parameter["page_checked_id"])
        if row.get("column") != "Row":
            errors.append(f"{label}: cites a {row.get('column')}-column cell; ROW values come from the Row column only")
        if row.get("chassis") != "standard":
            errors.append(f"{label}: cites a sport-chassis cell; sport-chassis values are not envelope parameters")
        if row.get("status") != "page_checked" or not str(row.get("unit", "")).startswith("mm"):
            errors.append(f"{label}: cited cell is not a page_checked millimetre value")
        value = parameter.get("value_mm")
        if not isinstance(value, (int, float)) or isinstance(value, bool) or value != row.get("value"):
            errors.append(f"{label}.value_mm: differs from the page-checked cell")
        if parameter.get("value_text") != row.get("value_text"):
            errors.append(f"{label}.value_text: differs from the page-checked cell")
        if parameter.get("source_measurement_id") != row.get("measurement_value_id"):
            errors.append(f"{label}.source_measurement_id: differs from the page-checked cell")
    sport = profile.get("sport_chassis_informational")
    if not isinstance(sport, dict):
        errors.append("variant_profiles.ROW.sport_chassis_informational: expected an object")
    else:
        for name, entry in sport.items():
            if name == "use":
                continue
            row = rows.get(entry.get("page_checked_id")) if isinstance(entry, dict) else None
            if (
                row is None
                or row.get("column") != "Row"
                or row.get("chassis") != "sport"
                or entry.get("value_mm") != row.get("value")
                or entry.get("value_text") != row.get("value_text")
            ):
                errors.append(f"variant_profiles.ROW.sport_chassis_informational.{name}: not a matching Row sport-chassis cell")
    return errors


def validate(
    payload: Any,
    measurements: dict[str, dict[str, Any]],
    page_checked: Any = None,
) -> list[str]:
    if not isinstance(payload, dict):
        return ["root: expected an object"]
    errors: list[str] = []
    required = (
        "schema_version",
        "twin_id",
        "status",
        "variant",
        "units",
        "coordinate_system",
        "source",
        "parameters",
        "geometry",
        "assumptions",
        "validation",
    )
    for field in required:
        if field not in payload:
            errors.append(f"root: missing {field}")
    if payload.get("schema_version") != "1.0.0":
        errors.append("schema_version: expected 1.0.0")
    if not isinstance(payload.get("twin_id"), str) or not payload["twin_id"].startswith("TWIN-"):
        errors.append("twin_id: expected a TWIN- identifier")
    if payload.get("status") != "reference_envelope":
        errors.append("status: expected reference_envelope")
    if payload.get("variant") != "USA":
        errors.append("variant: expected USA for the current sourced profile")
    if payload.get("units") != "mm":
        errors.append("units: expected mm")

    source = payload.get("source")
    source_id = None
    if not isinstance(source, dict):
        errors.append("source: expected an object")
    else:
        source_id = source.get("source_id")
        if not isinstance(source_id, str) or not SOURCE_ID_PATTERN.fullmatch(source_id):
            errors.append("source.source_id: expected a SRC- identifier")
        if source.get("measurement_record") != "catalog/measurements/MEAS-MANUAL-993-ALL.json":
            errors.append("source.measurement_record: unexpected registry path")

    parameters = payload.get("parameters")
    if not isinstance(parameters, dict) or set(parameters) != EXPECTED_PARAMETERS:
        errors.append("parameters: expected the seven sourced envelope dimensions")
    else:
        seen_sources: set[str] = set()
        for name, parameter in parameters.items():
            label = f"parameters.{name}"
            if not isinstance(parameter, dict):
                errors.append(f"{label}: expected an object")
                continue
            value = parameter.get("value_mm")
            if not isinstance(value, (int, float)) or isinstance(value, bool) or value <= 0:
                errors.append(f"{label}.value_mm: expected a positive number")
            source_measurement_id = parameter.get("source_measurement_id")
            if not isinstance(source_measurement_id, str) or source_measurement_id in seen_sources:
                errors.append(f"{label}.source_measurement_id: missing or duplicate")
            else:
                seen_sources.add(source_measurement_id)
                row = measurements.get(source_measurement_id)
                if row is None:
                    errors.append(f"{label}.source_measurement_id: not found in measurement registry")
                elif row.get("source_id") != source_id:
                    errors.append(f"{label}.source_measurement_id: source mismatch")

    profiles = payload.get("variant_profiles")
    if not isinstance(profiles, dict) or set(profiles) != {"USA", "ROW"}:
        errors.append("variant_profiles: expected the USA and ROW profiles")
    else:
        rows = page_checked_rows(page_checked)
        errors.extend(validate_page_checked(page_checked, rows, measurements))
        errors.extend(validate_row_profile(profiles["ROW"], rows))

    geometry = payload.get("geometry")
    if not isinstance(geometry, dict):
        errors.append("geometry: expected an object")
    else:
        master_file = geometry.get("master_file")
        if not isinstance(master_file, str) or not (ROOT / master_file).is_file():
            errors.append("geometry.master_file: referenced source file does not exist")
        if geometry.get("accuracy_mm") is not None:
            errors.append("geometry.accuracy_mm: reference envelope must not claim measured accuracy")
        if geometry.get("derived_files") != []:
            errors.append("geometry.derived_files: no derived mesh is checked in yet")

    validation = payload.get("validation")
    if (
        not isinstance(validation, dict)
        or validation.get("status") != "reference_only"
        or validation.get("vehicle_tested") is not False
        or validation.get("fitment_claim") is not False
    ):
        errors.append("validation: reference-only limits are required")
    return errors


def main() -> int:
    try:
        payload = json.loads(MANIFEST.read_text(encoding="utf-8"))
        measurement_payload = json.loads(MEASUREMENTS.read_text(encoding="utf-8"))
        page_checked = json.loads(PAGE_CHECKED.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"FAIL twin: {exc}")
        return 1
    rows = measurement_payload.get("declared_values", [])
    measurements = {row.get("value_id"): row for row in rows if isinstance(row, dict)}
    errors = validate(payload, measurements, page_checked)
    if errors:
        print("FAIL twins/993-reference-envelope/reference-envelope.json")
        for error in errors:
            print(f"  - {error}")
        return 1
    print("OK   twins/993-reference-envelope/reference-envelope.json (reference envelope: USA and ROW profiles, 7 sourced dimensions each)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
