#!/usr/bin/env python3
"""Generate the first 3D reference envelope of the Porsche 993 twin.

The output is intentionally a wireframe datum, not a guessed body surface. All
vehicle dimensions are read from the documented-specification record so that a
change in the source data is visible and reproducible.

The root profile is the USA column of the manual's dimension sheet (PDF p.19),
read from the measurement register. The ROW profile is the Row column of the
same sheet, read from its page-checked record: the register keeps one value per
printed row and drops the column, so it cannot supply the Row length, height or
clearance. No ROW value is taken from the USA profile, and the sport-chassis
rows are carried as information only.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
MEASUREMENTS = ROOT / "catalog" / "measurements" / "MEAS-MANUAL-993-ALL.json"
DEFAULT_SCAD = ROOT / "twins" / "993-reference-envelope" / "source" / "reference_envelope.scad"
DEFAULT_MANIFEST = ROOT / "twins" / "993-reference-envelope" / "reference-envelope.json"
DEFAULT_ROW_SCAD = ROOT / "twins" / "993-reference-envelope" / "source" / "reference_envelope_row.scad"
PAGE_CHECKED = ROOT / "catalog" / "manual" / "page-checked" / "993-workshop-manual-group0-dimensions.json"
ROW_PAGE_REFERENCE = "Workshop manual PDF p.19, printed page 0-6 (1996), Row column"

PARAMETERS = {
    "length_mm": ("overall length", "MNL-TECH-0022"),
    "width_mm": ("overall width", "MNL-TECH-0023"),
    "height_mm": ("overall height", "MNL-TECH-0024"),
    "wheelbase_mm": ("design wheelbase", "MNL-TECH-0026"),
    "front_track_mm": ("front track", "MNL-TECH-0027"),
    "rear_track_mm": ("rear track", "MNL-TECH-0028"),
    "ground_clearance_mm": ("ground clearance", "MNL-TECH-0029"),
}

# Envelope parameter -> page-checked record id in the Row column, standard chassis.
ROW_PARAMETERS = {
    "length_mm": "row_length",
    "width_mm": "row_width",
    "height_mm": "row_height",
    "wheelbase_mm": "row_wheelbase",
    "front_track_mm": "row_front_track",
    "rear_track_mm": "row_rear_track",
    "ground_clearance_mm": "row_ground_clearance",
}
# Sport-chassis rows of the Row column: information only, never envelope parameters.
ROW_SPORT_CHASSIS = {
    "height_mm": "row_height_sport_chassis",
    "ground_clearance_mm": "row_ground_clearance_sport_chassis",
}


def load_values(path: Path) -> dict[str, dict[str, Any]]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    return {row["value_id"]: row for row in payload["declared_values"]}


def first_number(row: dict[str, Any], value_id: str) -> float:
    values = row.get("numeric_values")
    if not isinstance(values, list) or not values:
        raise ValueError(f"{value_id} has no numeric value")
    value = values[0]
    if not isinstance(value, (int, float)) or isinstance(value, bool) or value <= 0:
        raise ValueError(f"{value_id} has no positive numeric value")
    if "mm" not in str(row.get("unit", "")):
        raise ValueError(f"{value_id} is not declared in millimetres")
    return float(value)


def collect(values: dict[str, dict[str, Any]]) -> tuple[dict[str, float], dict[str, dict[str, Any]]]:
    dimensions: dict[str, float] = {}
    evidence: dict[str, dict[str, Any]] = {}
    for name, (description, value_id) in PARAMETERS.items():
        row = values.get(value_id)
        if row is None:
            raise ValueError(f"missing source measurement {value_id} ({description})")
        dimensions[name] = first_number(row, value_id)
        evidence[name] = {
            "value_id": value_id,
            "pdf_page": row["pdf_page"],
            "value_text": row["value_text"],
            "extraction_status": row["extraction_status"],
        }
    check_proportions(dimensions)
    return dimensions, evidence


def check_proportions(dimensions: dict[str, float]) -> None:
    if dimensions["wheelbase_mm"] >= dimensions["length_mm"]:
        raise ValueError("wheelbase must be shorter than overall length")
    if dimensions["ground_clearance_mm"] >= dimensions["height_mm"]:
        raise ValueError("ground clearance must be shorter than overall height")


def load_page_checked(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def page_checked_row(record: dict[str, Any], record_id: str, chassis: str) -> dict[str, Any]:
    rows = [row for row in record.get("records", []) if row.get("id") == record_id]
    if len(rows) != 1:
        raise ValueError(f"page-checked record {record_id} missing or duplicated")
    row = rows[0]
    if row.get("status") != "page_checked":
        raise ValueError(f"{record_id} is not page_checked")
    if row.get("column") != "Row":
        raise ValueError(f"{record_id} is not a Row-column cell")
    if row.get("chassis") != chassis:
        raise ValueError(f"{record_id} is not a {chassis}-chassis cell")
    if not str(row.get("unit", "")).startswith("mm"):
        raise ValueError(f"{record_id} is not declared in millimetres")
    value = row.get("value")
    if not isinstance(value, (int, float)) or isinstance(value, bool) or value <= 0:
        raise ValueError(f"{record_id} has no positive numeric value")
    return row


def row_entry(row: dict[str, Any]) -> dict[str, Any]:
    entry: dict[str, Any] = {
        "value_mm": float(row["value"]),
        "value_text": row["value_text"],
        "page_checked_id": row["id"],
        "column": row["column"],
    }
    if row.get("measurement_value_id"):
        entry["source_measurement_id"] = row["measurement_value_id"]
    return entry


def collect_row(record: dict[str, Any]) -> tuple[dict[str, float], dict[str, Any]]:
    """Build the ROW profile from the Row column of the page-checked record only."""
    if record.get("source_id") != "SRC-PORSCHE-WORKSHOP-MANUAL-993":
        raise ValueError("page-checked record has an unexpected source")
    copies = record.get("copies_read", [])
    pages = {copy.get("pdf_page") for copy in copies if isinstance(copy, dict)}
    if pages != {19}:
        raise ValueError("page-checked record must cite PDF p.19 in every copy read")
    dimensions: dict[str, float] = {}
    parameters: dict[str, Any] = {}
    for name, record_id in ROW_PARAMETERS.items():
        row = page_checked_row(record, record_id, "standard")
        dimensions[name] = float(row["value"])
        parameters[name] = row_entry(row)
    check_proportions(dimensions)
    sport = {name: row_entry(page_checked_row(record, record_id, "sport")) for name, record_id in ROW_SPORT_CHASSIS.items()}
    return dimensions, {"parameters": parameters, "sport_chassis": sport}


def scad(
    dimensions: dict[str, float],
    comments: dict[str, str],
    header: list[str] | None = None,
) -> str:
    def value(name: str) -> str:
        return f"{dimensions[name]:.3f}".rstrip("0").rstrip(".")

    lines = [
        "// Generated by scripts/generate_twin_envelope.py; edit the generator or source data.",
        "// This is a reference envelope and datum cage, not a reconstructed Porsche body.",
        "// Coordinate system: X front-to-rear, Y left/right about centreline, Z upward from ground.",
        "// Axle positions are centred in the length only for visualisation; their overhangs are not sourced.",
        *(header or []),
        "",
    ]
    for name in PARAMETERS:
        lines.append(f"{name} = {value(name)}; // {comments[name]}")
    lines.extend(
        [
            "display_beam_mm = 2; // visualisation thickness, not a vehicle dimension",
            "front_axle_x = (length_mm - wheelbase_mm) / 2; // visualisation assumption",
            "rear_axle_x = front_axle_x + wheelbase_mm; // visualisation assumption",
            "",
            "module beam_x(x, y, z, length) {",
            "    translate([x, y, z]) cube([length, display_beam_mm, display_beam_mm]);",
            "}",
            "module beam_y(x, y, z, length) {",
            "    translate([x, y, z]) cube([display_beam_mm, length, display_beam_mm]);",
            "}",
            "module beam_z(x, y, z, length) {",
            "    translate([x, y, z]) cube([display_beam_mm, display_beam_mm, length]);",
            "}",
            "",
            "module envelope_cage() {",
            "    color([0.20, 0.55, 0.95, 0.35]) {",
            "        for (z = [0, height_mm]) for (y = [-width_mm / 2, width_mm / 2])",
            "            beam_x(0, y, z, length_mm);",
            "        for (z = [0, height_mm]) for (x = [0, length_mm])",
            "            beam_y(x, -width_mm / 2, z, width_mm);",
            "        for (x = [0, length_mm]) for (y = [-width_mm / 2, width_mm / 2])",
            "            beam_z(x, y, 0, height_mm);",
            "    }",
            "}",
            "",
            "module datum_cage() {",
            "    // The clearance line is a reference plane, not the underside of a body surface.",
            "    color([1.00, 0.70, 0.10, 0.75])",
            "        beam_y(0, -width_mm / 2, ground_clearance_mm, width_mm);",
            "    color([0.90, 0.15, 0.15, 0.85]) {",
            "        beam_y(front_axle_x, -front_track_mm / 2, 0, front_track_mm);",
            "        beam_y(rear_axle_x, -rear_track_mm / 2, 0, rear_track_mm);",
            "    }",
            "}",
            "",
            "envelope_cage();",
            "datum_cage();",
            "",
        ]
    )
    return "\n".join(lines)


def usa_comments(evidence: dict[str, dict[str, Any]]) -> dict[str, str]:
    return {name: f"{evidence[name]['value_id']}, PDF p.{evidence[name]['pdf_page']}" for name in PARAMETERS}


def row_comments(row_profile: dict[str, Any]) -> dict[str, str]:
    comments = {}
    for name in PARAMETERS:
        entry = row_profile["parameters"][name]
        cited = f"{entry['page_checked_id']}"
        if "source_measurement_id" in entry:
            cited += f" ({entry['source_measurement_id']})"
        comments[name] = f"{cited}, Row column, PDF p.19"
    return comments


ROW_SCAD_HEADER = [
    f"// ROW profile: {ROW_PAGE_REFERENCE}, from {PAGE_CHECKED.relative_to(ROOT)}.",
    "// The sheet does not define which markets or model years the Row column covers.",
    "// Sport-chassis height and clearance are not used here.",
]


def manifest(
    dimensions: dict[str, float],
    evidence: dict[str, dict[str, Any]],
    scad_path: Path,
    row_profile: dict[str, Any],
    row_scad_path: Path,
    page_checked_path: Path = PAGE_CHECKED,
) -> dict[str, Any]:
    return {
        "$comment": "Jumeau 3D initial : enveloppe et reperes, pas carrosserie reconstruite.",
        "schema_version": "1.0.0",
        "twin_id": "TWIN-993-REFERENCE-ENVELOPE-001",
        "status": "reference_envelope",
        "variant": "USA",
        "units": "mm",
        "coordinate_system": {
            "origin": "projection du point avant de l'enveloppe au sol, sur l'axe median",
            "x": "avant vers arriere",
            "y": "gauche/droite autour de l'axe median",
            "z": "vertical depuis le sol",
        },
        "source": {
            "source_id": "SRC-PORSCHE-WORKSHOP-MANUAL-993",
            "measurement_record": "catalog/measurements/MEAS-MANUAL-993-ALL.json",
            "geometry_source": "documented_specification",
        },
        "parameters": {
            name: {
                "value_mm": dimensions[name],
                "source_measurement_id": evidence[name]["value_id"],
                "pdf_page": evidence[name]["pdf_page"],
                "value_text": evidence[name]["value_text"],
                "extraction_status": evidence[name]["extraction_status"],
            }
            for name in PARAMETERS
        },
        "variant_profiles": {
            "USA": {"status": "built", "parameters": "see parameters"},
            "ROW": {
                "status": "built",
                "page_reference": ROW_PAGE_REFERENCE,
                "page_checked_record": str(page_checked_path.relative_to(ROOT)),
                "master_file": str(row_scad_path.relative_to(ROOT)),
                "scope": "The Row column as printed; the sheet does not say which markets or model years it covers.",
                "parameters": row_profile["parameters"],
                "sport_chassis_informational": {
                    "use": "Printed in the Row column under 'Sport chassis'; not an envelope parameter.",
                    **row_profile["sport_chassis"],
                },
            },
        },
        "geometry": {
            "master_format": "OpenSCAD",
            "master_file": str(scad_path.relative_to(ROOT)),
            "accuracy_mm": None,
            "derived_files": [],
        },
        "assumptions": [
            "La cage est une enveloppe de reference et ne represente pas les surfaces de carrosserie.",
            "Les positions des essieux sont centrees dans la longueur uniquement pour visualiser l'empattement.",
            "Aucun rayon, pneu, porte-a-faux, interface ou volume interieur n'est deduit.",
        ],
        "validation": {
            "status": "reference_only",
            "vehicle_tested": False,
            "fitment_claim": False,
            "engineering_use": False,
        },
    }


def build(
    measurements: Path = MEASUREMENTS,
    page_checked: Path = PAGE_CHECKED,
    scad_path: Path = DEFAULT_SCAD,
    row_scad_path: Path = DEFAULT_ROW_SCAD,
    manifest_path: Path = DEFAULT_MANIFEST,
) -> dict[Path, str]:
    """Return the three generated files keyed by path, without writing them."""
    dimensions, evidence = collect(load_values(measurements))
    row_dimensions, row_profile = collect_row(load_page_checked(page_checked))
    payload = manifest(dimensions, evidence, scad_path, row_profile, row_scad_path, page_checked)
    return {
        scad_path: scad(dimensions, usa_comments(evidence)),
        row_scad_path: scad(row_dimensions, row_comments(row_profile), ROW_SCAD_HEADER),
        manifest_path: json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
    }


def main(arguments: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--measurements", type=Path, default=MEASUREMENTS)
    parser.add_argument("--scad", type=Path, default=DEFAULT_SCAD)
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--page-checked", type=Path, default=PAGE_CHECKED)
    parser.add_argument("--row-scad", type=Path, default=DEFAULT_ROW_SCAD)
    args = parser.parse_args(arguments)

    outputs = build(args.measurements, args.page_checked, args.scad, args.row_scad, args.manifest)
    for path, content in outputs.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        print(f"wrote {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
