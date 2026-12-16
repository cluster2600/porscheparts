"""Read-only F3 packaging gauge and preflight against independent source records."""
import argparse
import hashlib
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
BASE = "twins/964-chassis/"
FIA = "catalog/measurements/MEAS-FIA-964-INTERIOR-20261105.json"


def read(path, digest):
    data = (ROOT / path).read_bytes()
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError(f"Review changed interface evidence before use: {path}")
    return json.loads(data)


def front_width_mm():
    """FIA B-295 interior scalar, with no surveyed position or trim allowance."""
    doc = read(FIA, "3cfe34be18cdec4cd39f3a15df36470a850df52015777193cb63b859bb05cca6")
    row, = (r for r in doc["declared_values"] if r["value_id"] == "MNL-FIA295-C")
    return row["numeric_values"][0]


def head_checks(mi, correction, pattern):
    """Recompute the six distances from projections and mounted head heights."""
    dx = {(r["from"], r["to"]): r["printed_value"] for r in mi["longitudinal_projections"]}
    heads = {r["point_id"]: r for r in mi["points"]}
    length = dx["B", "F"] + dx["F", "G"] + dx["G", "H"]
    height = {p: heads[p]["height_above_printed_datum_line"] for p in "BH"}
    dz = height["H"]["bolt_head"] - height["B"]["bolt_head"]
    b = correction["combined_equal_opposed_span"]
    h = heads["H"]["combined_equal_left_right_width"]
    same = math.hypot(length, (b - h) / 2, dz)
    cross = math.hypot(length, (b + h) / 2, dz)
    expected = {("B_plus", "B_minus"): b, ("H_plus", "H_minus"): h,
                ("B_plus", "H_plus"): same, ("B_minus", "H_minus"): same,
                ("B_plus", "H_minus"): cross, ("B_minus", "H_plus"): cross}
    rows = pattern["pair_distances"]
    pairs = {(r["a"], r["b"]): r["distance"] for r in rows}
    if len(rows) != 6 or pairs.keys() != expected.keys() or any(
            not math.isclose(pairs[k], v, rel_tol=0, abs_tol=1e-8) for k, v in expected.items()):
        raise ValueError("Mi bolt-head pattern mismatch")
    # The two stations define a plane. A reflection through it preserves every
    # B/H distance and every distance from a single check point to the quartet.
    offsets = {}
    for candidate in pattern["candidate_holdout_geometry_only"]:
        x, _, z = candidate["source_plus_placeholder"]
        rise = z - height["B"]["bolt_head"]
        run = x + dx["B", "F"]
        distance = abs(length * rise - dz * run) / math.hypot(length, dz)
        offsets[candidate["source_point"]] = round(2 * distance, 6)
    return {"projected_X_mm": length, "B_width_mm": b, "H_width_mm": h,
            "same_side_mm": round(same, 6), "diagonal_mm": round(cross, 6),
            "reflection_displacement_mm": offsets, "observed_holdouts": []}


def audit():
    manual = read(BASE + "interface-exploitation-20261030/contract.json",
                  "f08fcea365a4030246f104a2d3d3b2476df2786dc717bc6554abc2348e4c4f5a")
    ledger = read(BASE + "dimensional-correction-20261106/correspondence/ledger.json",
                  "41ffa4ec25f337c303824b17fcd171bf6d8b39656006a29e2927880af18e1ffa")
    rear = read(BASE + "rear-bracket-depth-20261107/review.json",
                "510bcca7292dc92216d47a031680221340b1ab0b5700f7d92b5177b5f6d0e5c6")
    sources = {r["path"]: r["sha256"] for r in ledger["source_registers"]}

    def source(name):
        return read(BASE + name, sources[BASE + name])

    mi = source("owner-frame-data-20261105/source-data.json")["mi"]
    folder = "body-contact-alternatives-20261106/"
    bh = head_checks(mi, source(folder + "mi-b-width-correction.json"), source(folder + "nominal-bh.json"))
    points = manual["points"]
    p3, = points["P3"]["span_options"]
    floor = read("catalog/measurements/MEAS-MANUAL-993-FLOOR-CONTROL-20261104.json",
                 "15421620c8e6cf6d76bd91f37efd4cb264cbe01b4bb819c666e2446f449b1628")
    row, = (r for r in floor["declared_values"] if r["value_id"] == "MNL-993FC-B-DIRECT")
    centre, limit = row["numeric_values"]
    bounds_964 = [p3["span_mm"] + sign * p3["pair_tolerance_mm"] for sign in (-1, 1)]
    bounds_993 = [centre - limit, centre + limit]
    gate = ledger["registration_gate"]
    centres = sum(r["qualified_scan_contact_centre"] is not None for r in ledger["contact_rows"])
    if (any(manual["release_flags"].values()) or centres or rear["admission"]["qualified_new_contacts"]
            or gate["source_to_scan_transform"] is not None):
        raise ValueError("Reassess new physical evidence outside this provisional study")
    width = front_width_mm()
    return {
        "scope": "964 Carrera 2 provisional packaging only",
        "donor": manual["donor"],
        "gauge": {"value_id": "MNL-FIA295-C", "width_mm": width,
                  "placement": "assumed F3 station, no trim or seat datum",
                  "endpoints_mm": [[1200, sign * width / 2, 610] for sign in (-1, 1)],
                  "vehicle_width_delta_mm": None},
        "manual_identities": len(points),
        "manual_spans": sum(len(p["span_options"]) for p in points.values()),
        "validated_xyz": sum(p["xyz_mm"] is not None for p in points.values()),
        "front_side_member_span_ranges_mm": {
            "964:P3": bounds_964, "993:P3": bounds_993,
            "gap_between_printed_ranges": bounds_993[0] - bounds_964[1],
            "same_physical_endpoints_verified": False,
        },
        "Mi_bolt_heads_source_only": bh,
        "qualified_metric_contacts": centres,
        "scan_scale_calibrated": ledger["original_scan"]["scan_scale_calibrated"],
        "registration_status": gate["status"],
        "source_to_scan_transform": gate["source_to_scan_transform"],
        "functional_geometry_admitted": False,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--require-registration", action="store_true")
    args = parser.parse_args()
    result = audit()
    print(json.dumps(result, indent=2, allow_nan=False))
    if args.require_registration and result["source_to_scan_transform"] is None:
        parser.exit(1, "No qualified source-to-scan registration. Packaging study only.\n")
