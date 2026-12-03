#!/usr/bin/env python3
"""Issue #753: what blocks the measurement of the 993 Turbo engine carrier, and
what public data can and cannot stand in for it.

The blocker is unchanged since the measurement plan: no specimen of
993 115 021 53 has been measured or scanned. What changed on main is the route:
decision 0024 (accepted 2026-11-20) lets a contributed scan with three caliper
checks establish the interfaces, and the scan-check thresholds were committed on
2026-11-21 before any scan exists. This file records both, and lists the public
data that gives counts and threads but no coordinate.

Usage, from the repository root:
    python3 parts/993-eng-carrier-0001/source/workstream-20261125/step753_measurement_blocker.py
    python3 parts/993-eng-carrier-0001/source/workstream-20261125/step753_measurement_blocker.py --check
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
SCRIPT = Path(__file__).resolve().relative_to(ROOT).as_posix()
DEFAULT_OUT = ROOT / "parts/993-eng-carrier-0001/evidence/measurement-blocker.json"

PLAN = "parts/993-eng-carrier-0001/evidence/measurement-plan.md"
THRESHOLDS = "parts/993-eng-carrier-0001/scan-checks/thresholds.json"

# D01-D09 as the measurement plan defines them (the plan is in French; the
# descriptions here are translations, the IDs are the plan's).
DIMENSIONS = [
    ("D01", "Centre distance of the body-side attachments, left to right", "C4 when a scale bar sets the scale; otherwise the contact scale"),
    ("D02", "Centre distance of the body-side attachments, front to rear", None),
    ("D03", "Diameter of the body-side attachment holes", "C1"),
    ("D04", "Centre distance of the engine-mount attachments", None),
    ("D05", "Diameter of the engine-mount attachment holes", "C2"),
    ("D06", "Height from the seating plane to the engine-mount plane", None),
    ("D07", "Material thickness at the attachments", "C3"),
    ("D08", "Flatness of the seating plane", None),
    ("D09", "Cross-section of the blade", None),
]

PUBLIC_DATA = [
    {
        "source": "Porsche PET, group 109-00, positions 17-22 (official; source/pet-redo/requirements.json)",
        "gives": (
            "Load path and attachment counts: four M10 × 20 bolts join the carrier to the "
            "engine bracket 993 115 103 52; the two end bosses receive the engine-mount studs; "
            "four M8 × 40 bolts hold the two mountings 993 375 049 05 on the body"
        ),
        "does_not_give": "Any hole centre, bore diameter, datum, section thickness or tolerance",
        "supports_dimensions": [],
    },
    {
        "source": "Workshop manual group 10 tightening-torque table (official; catalogue record, decision 0021)",
        "gives": "Carrier to engine mount: M12, 85 Nm",
        "does_not_give": "The clearance-hole size (a thread does not fix it) or any position",
        "supports_dimensions": [],
    },
    {
        "source": "FVD product listing and its four gallery photographs (vendor; catalogue record)",
        "gives": (
            "Claimed 600 × 50 × 50 mm and 1.96 kg; photographs show a bowed blade, two round "
            "central openings, four central mounting holes, raised edges and end bosses with "
            "seams resembling weld beads"
        ),
        "does_not_give": "A calibrated dimension: the photographs have no scale and were not used to scale anything",
        "supports_dimensions": [],
    },
    {
        "source": "DDK forum record on early 911 engine carrier plate studs, M10 × 40 (extracted dataset record; original post not re-read)",
        "url": "https://www.ddk-online.com/phpBB2/viewtopic.php?p=660604#p660604",
        "gives": "A stud size on an early 911 engine carrier plate, as the extracted record describes it",
        "does_not_give": "Anything about 993 115 021 53: by that description, a different part on a different car",
        "supports_dimensions": [],
    },
]


def scan_route(ident: str) -> str:
    if ident == "D08":
        return ("not named in decision 0024 step 1, which names the mating faces but no "
                "flatness; stays on the contact rule (gauge)")
    if ident == "D09":
        return "the blade profile and thickness, as decision 0024 step 1 names them, from an admitted scan"
    return "may be established by an admitted scan (decision 0024 step 1)"


def build() -> dict:
    dims = []
    for ident, description, check in DIMENSIONS:
        row = {
            "id": ident,
            "description": description,
            "status": "not_measured",
            "contact_route": "measurement plan, three repeats",
            "scan_route": scan_route(ident),
            "blocks_interface_check": True,
            "blocks_analysis_on_real_interfaces": True,
        }
        if check:
            row["scan_check"] = check
        dims.append(row)
    return {
        "schema": "993-eng-carrier-measurement-blocker/1",
        "generated_by": SCRIPT,
        "issue": "https://github.com/cluster2600/porscheparts/issues/753",
        "part_id": "993-ENG-CARRIER-0001",
        "part_name": "Turbo engine carrier (Motortraeger)",
        "part_number": "993 115 021 53",
        "safety_class": "safety_critical",
        "catalogue_status": "concept",
        "blocker": (
            "No specimen of 993 115 021 53 has been measured or scanned. The maintainer and "
            "the owner measure and scan nothing themselves, and nobody is paid or commissioned "
            "to (decision 0019; decision 0024, 'Unchanged'). The interfaces wait for a "
            "contribution"
        ),
        "routes_on_main": {
            "contact": {
                "plan": PLAN,
                "request": "parts/993-eng-carrier-0001/evidence/measurement-request.md",
                "asks_for": "D01, D03 and D07 with a photograph",
            },
            "scan": {
                "decision": "docs/decisions/0024-engine-carrier-interfaces-from-a-scan.md (accepted 2026-11-20)",
                "thresholds": THRESHOLDS,
                "thresholds_committed": "2026-11-21, before any scan or reply existed",
                "needs": (
                    "a contributed scan of an identified specimen, admitted under decision "
                    "0019, with a certified scale bar (or a contact D01) and three caliper "
                    "checks D03, D05 and D07; any failed or unobservable check sends D01-D07 "
                    "back to the contact rule"
                ),
            },
            "received": (
                "No contributed reading or scan of this part is recorded in the repository "
                "(no carrier record under catalog/measurements/); issue #482 stays open"
            ),
        },
        "dimensions": dims,
        "dimension_wording": (
            "Translated from the measurement plan, which predates the PET reading. PET group "
            "109-00 shows no direct carrier-to-body joint: the carrier reaches the body through "
            "its two end interfaces and the two rubber mountings. How the plan's 'body-side "
            "attachments' map onto those interfaces is for the first measurement record to state"
        ),
        "public_data": PUBLIC_DATA,
        "public_data_verdict": (
            "Public data fixes the attachment counts, threads and the 85 Nm end-joint torque. "
            "It fixes no coordinate, diameter, datum, thickness or tolerance; nothing here may "
            "fill D01-D09"
        ),
        "impact": {
            "interface_check": "blocked: no measured datums, hole patterns or bores",
            "analysis_on_real_interfaces": (
                "blocked: supports and load introduction need the measured interfaces. "
                "Studies on hypothetical geometry with assumed interfaces exist on main and "
                "stay screenings"
            ),
            "load_cases_and_criteria": "can be declared without dimensions, as screening values",
            "catalogue_status": "concept; dimensionally_reviewed needs admitted measurements and a CAD review",
        },
        "not_used": (
            "Automated findings collected outside this repository on 2026-11-25 and tagged with "
            "this part number (suspension, brake, radiator, exhaust and manifold dimensions) "
            "describe other parts. None is a carrier dimension and none is recorded here"
        ),
        "limits": (
            "This file measures nothing. Public data gives context only; no value in it is a "
            "measurement of the carrier"
        ),
    }


def render() -> str:
    return json.dumps(build(), indent=2, ensure_ascii=False) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT, help="output JSON (default: the carrier evidence file)")
    ap.add_argument("--check", action="store_true", help="compare with the output file instead of writing it")
    args = ap.parse_args()
    text = render()
    if args.check:
        same = args.out.exists() and args.out.read_text(encoding="utf-8") == text
        print(f"{'unchanged' if same else 'DIFFERS'}: {args.out}")
        return 0 if same else 1
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(text, encoding="utf-8")
    print(f"wrote {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
