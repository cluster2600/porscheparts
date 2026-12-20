#!/usr/bin/env python3
"""Validate public-source registry records without external dependencies."""

from __future__ import annotations

import json
import re
import sys
from datetime import date, datetime
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
REGISTRY = ROOT / "catalog" / "sources"
SOURCE_ID_PATTERN = re.compile(r"^SRC-[A-Z0-9][A-Z0-9._-]{2,63}$")

SOURCE_TYPES = {"official", "manufacturer", "measured", "community", "marketplace", "dataset", "academic", "estimated"}
CONTENT_TYPES = {"technical_data", "parts_catalogue", "manual", "drawing", "photograph", "scan", "cad", "mesh", "measurement", "simulation", "material_data"}
ACCESS_STATUSES = {"available", "access_blocked", "robots_excluded", "paywalled", "purchase_required", "unavailable", "not_checked"}
# local_copy_read: document read from a local copy, no public URL (workshop manual).
# photograph_supplied_by_project_owner: evidence supplied by the project owner.
ACCESS_METHODS = {"direct_download", "browser_page_read", "manual_reference", "not_accessed",
                  "local_copy_read", "photograph_supplied_by_project_owner"}
# Access methods that do not go through the web: no public URL exists.
OFFLINE_METHODS = {"local_copy_read", "photograph_supplied_by_project_owner", "not_accessed"}
# Covered generations. The repository started with the 993, then extended to the 964 and earlier 911s.
GENERATIONS = {"993", "964", "911", "911_pre_964", "generic_automotive", "other_porsche"}
# declared_with_tolerance: the document publishes a tolerance, stronger than declared.
# not_applicable: the source carries no dimension (process, corrosion mapping).
DIMENSIONAL_ACCURACY = {"measured", "declared", "declared_with_tolerance", "visual_only",
                        "unknown", "not_applicable"}
REDISTRIBUTION = {"allowed", "attribution_required", "noncommercial_only", "prohibited", "unknown"}
EVIDENCE_LEVELS = {"A", "B", "C", "D", "E", "unrated"}

REQUIRED_KEYS = {"schema_version", "source_id", "title", "url", "publisher", "source_type", "content_types", "coverage", "access", "rights", "quality", "notes"}


def _text(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _strings(value: Any) -> bool:
    return isinstance(value, list) and all(isinstance(item, str) for item in value)


def _url(value: Any) -> bool:
    if not isinstance(value, str):
        return False
    try:
        parsed = urlparse(value)
        return parsed.scheme in {"http", "https"} and bool(parsed.hostname) and parsed.port != 0
    except ValueError:
        return False


def _date(value: Any) -> bool:
    if value is None:
        return True
    if not isinstance(value, str):
        return False
    try:
        date.fromisoformat(value)
    except ValueError:
        return False
    return True


RIGHTS_KEYS = {"license", "redistribution", "attribution", "archive_capture", "primary_read"}
ARCHIVE_CAPTURE_KEYS = {"status", "capture_url", "capture_timestamp", "read_on", "license_as_read", "author"}
WAYBACK_CAPTURE = re.compile(r"^https://web\.archive\.org/web/([0-9]{14})/(\S+)$")


def _archive_capture_errors(rights: dict[str, Any]) -> list[str]:
    """Owner decision 2026-11-05: a Wayback capture of the original page is provenance evidence.

    An archive-qualified licence needs its capture. A later primary read may
    supersede the licence while preserving that historical provenance.
    """
    errors: list[str] = []
    unknown = rights.keys() - RIGHTS_KEYS
    if unknown:
        errors.append(f"rights: unknown fields: {', '.join(sorted(unknown))}")
    primary = rights.get("primary_read")
    if "primary_read" in rights:
        if not isinstance(primary, dict):
            errors.append("rights.primary_read: expected an object")
        else:
            if primary.keys() != {"url", "read_on", "license"}:
                errors.append("rights.primary_read: expected exactly license, read_on, url")
            if not _url(primary.get("url")):
                errors.append("rights.primary_read.url: expected an http(s) URL")
            if not _text(primary.get("read_on")) or not _date(primary.get("read_on")):
                errors.append("rights.primary_read.read_on: expected YYYY-MM-DD")
            if not _text(primary.get("license")) or primary.get("license") != rights.get("license"):
                errors.append("rights.primary_read.license: must match rights.license")
    capture = rights.get("archive_capture")
    claims = isinstance(rights.get("license"), str) and rights["license"].startswith("archive-verified-")
    if capture is None:
        if claims:
            errors.append("rights.archive_capture: required when the licence is archive-verified")
        return errors
    if not isinstance(capture, dict):
        return errors + ["rights.archive_capture: expected an object"]
    if not claims and not isinstance(primary, dict):
        errors.append("rights.license: an archive capture requires an 'archive-verified-' licence")
    if capture.keys() != ARCHIVE_CAPTURE_KEYS:
        errors.append(f"rights.archive_capture: expected exactly {sorted(ARCHIVE_CAPTURE_KEYS)}")
    if capture.get("status") != "archive_verified":
        errors.append("rights.archive_capture.status: expected archive_verified")
    url = capture.get("capture_url")
    match = WAYBACK_CAPTURE.fullmatch(url) if isinstance(url, str) else None
    if not match or not _url(match.group(2)):
        errors.append("rights.archive_capture.capture_url: expected https://web.archive.org/web/<14 digits>/<url>")
    elif match.group(1) != capture.get("capture_timestamp"):
        errors.append("rights.archive_capture.capture_timestamp: must match the capture URL")
    else:
        try:
            captured = datetime.strptime(match.group(1), "%Y%m%d%H%M%S").date()
        except ValueError:
            errors.append("rights.archive_capture.capture_timestamp: invalid capture date or time")
        else:
            for field, entry in (("archive_capture", capture), ("primary_read", primary)):
                read_on = entry.get("read_on") if isinstance(entry, dict) else None
                if read_on and _date(read_on) and date.fromisoformat(read_on) < captured:
                    errors.append(f"rights.{field}.read_on: cannot predate the archived publication")
    if not _text(capture.get("read_on")) or not _date(capture.get("read_on")):
        errors.append("rights.archive_capture.read_on: expected YYYY-MM-DD")
    for field in ("license_as_read", "author"):
        if not _text(capture.get(field)):
            errors.append(f"rights.archive_capture.{field}: expected a non-empty string")
    return errors


def validate_source(record: Any) -> list[str]:
    if not isinstance(record, dict):
        return ["root: expected an object"]
    errors: list[str] = []
    missing = REQUIRED_KEYS - record.keys()
    extra = record.keys() - REQUIRED_KEYS
    if missing:
        errors.append(f"root: missing fields: {', '.join(sorted(missing))}")
    if extra:
        errors.append(f"root: unknown fields: {', '.join(sorted(extra))}")

    if record.get("schema_version") != "1.0.0":
        errors.append("schema_version: expected 1.0.0")
    if not isinstance(record.get("source_id"), str) or not SOURCE_ID_PATTERN.fullmatch(record["source_id"]):
        errors.append("source_id: expected SRC- followed by an uppercase stable identifier")
    for field in ("title", "publisher"):
        if not _text(record.get(field)):
            errors.append(f"{field}: expected a non-empty string")
    # An offline source has no public URL: url null is allowed there, and only there.
    offline = isinstance(record.get("access"), dict) and record["access"].get("method") in OFFLINE_METHODS
    if record.get("url") is None:
        if not offline:
            errors.append(f"url: null is only allowed when access.method is one of {sorted(OFFLINE_METHODS)}")
    elif not _url(record.get("url")):
        errors.append("url: expected an http(s) URL")
    if record.get("source_type") not in SOURCE_TYPES:
        errors.append(f"source_type: expected one of {sorted(SOURCE_TYPES)}")
    content_types = record.get("content_types")
    if not isinstance(content_types, list) or not content_types:
        errors.append("content_types: expected at least one value")
    elif any(value not in CONTENT_TYPES for value in content_types):
        errors.append(f"content_types: expected values from {sorted(CONTENT_TYPES)}")

    coverage = record.get("coverage")
    if not isinstance(coverage, dict):
        errors.append("coverage: expected an object")
    else:
        if coverage.get("generation") not in GENERATIONS:
            errors.append(f"coverage.generation: expected one of {sorted(GENERATIONS)}")
        for field in ("variants", "parts"):
            if not _strings(coverage.get(field)):
                errors.append(f"coverage.{field}: expected a string array")
        if "part_numbers" in coverage and not _strings(coverage["part_numbers"]):
            errors.append("coverage.part_numbers: expected a string array when present")

    access = record.get("access")
    if not isinstance(access, dict):
        errors.append("access: expected an object")
    else:
        status = access.get("status")
        method = access.get("method")
        accessed_on = access.get("accessed_on")
        if status not in ACCESS_STATUSES:
            errors.append(f"access.status: expected one of {sorted(ACCESS_STATUSES)}")
        if method not in ACCESS_METHODS:
            errors.append(f"access.method: expected one of {sorted(ACCESS_METHODS)}")
        if not _date(accessed_on):
            errors.append("access.accessed_on: expected null or YYYY-MM-DD")
        if status == "not_checked" and method != "not_accessed":
            errors.append("access.method: not_checked requires not_accessed")
        if status == "available" and method == "not_accessed":
            errors.append("access.method: available requires an observed access method")
        if method != "not_accessed" and accessed_on is None:
            errors.append("access.accessed_on: required when the source was accessed")

    rights = record.get("rights")
    if not isinstance(rights, dict):
        errors.append("rights: expected an object")
    else:
        if not _text(rights.get("license")):
            errors.append("rights.license: expected a non-empty string")
        if rights.get("redistribution") not in REDISTRIBUTION:
            errors.append(f"rights.redistribution: expected one of {sorted(REDISTRIBUTION)}")
        if rights.get("redistribution") == "attribution_required" and not _text(rights.get("attribution")):
            errors.append("rights.attribution: required when attribution is required")
        errors.extend(_archive_capture_errors(rights))

    quality = record.get("quality")
    if not isinstance(quality, dict):
        errors.append("quality: expected an object")
    else:
        if quality.get("evidence_level") not in EVIDENCE_LEVELS:
            errors.append("quality.evidence_level: expected A-E or unrated")
        if quality.get("dimensional_accuracy") not in DIMENSIONAL_ACCURACY:
            errors.append(f"quality.dimensional_accuracy: expected one of {sorted(DIMENSIONAL_ACCURACY)}")
        if not _strings(quality.get("verified_against")):
            errors.append("quality.verified_against: expected a string array")
        elif any(ref.strip().upper() == record.get("source_id") for ref in quality["verified_against"]):
            errors.append("quality.verified_against: a source cannot verify itself")

    return errors


def load_and_validate(path: Path) -> list[str]:
    try:
        return validate_source(json.loads(path.read_text(encoding="utf-8")))
    except json.JSONDecodeError as exc:
        return [f"invalid JSON at line {exc.lineno}, column {exc.colno}: {exc.msg}"]


def main(arguments: list[str] | None = None) -> int:
    args = sys.argv[1:] if arguments is None else arguments
    paths = [Path(value).resolve() for value in args] if args else sorted(REGISTRY.glob("*.json"))
    if not paths:
        print("sources: no source records yet (allowed during Phase 0)")
        return 0

    failures = 0
    for path in paths:
        errors = load_and_validate(path)
        label = path.relative_to(ROOT) if path.is_relative_to(ROOT) else path
        if errors:
            failures += 1
            print(f"FAIL {label}")
            for error in errors:
                print(f"  - {error}")
        else:
            print(f"OK   {label}")
    if failures:
        print(f"sources: {failures} invalid record(s)")
        return 1
    print(f"sources: {len(paths)} valid record(s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
