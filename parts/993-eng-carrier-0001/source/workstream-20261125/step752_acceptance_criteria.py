#!/usr/bin/env python3
"""Issue #752: screening acceptance criteria for the 993 Turbo engine carrier.

Written before any analysis of new geometry, so that the criterion cannot adapt
to the result (load-cases.md section 5). Every value is a declared assumption or
derived from one. No standard was consulted for this file: where a value says
"typical", that is the author's declaration, not a cited range.

The criteria serve a screening. A reviewer may replace any of them; none is a
design allowable, and passing them would release nothing (SAFETY.md).

Usage, from the repository root:
    python3 parts/993-eng-carrier-0001/source/workstream-20261125/step752_acceptance_criteria.py
    python3 parts/993-eng-carrier-0001/source/workstream-20261125/step752_acceptance_criteria.py --check
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
SCRIPT = Path(__file__).resolve().relative_to(ROOT).as_posix()
DEFAULT_OUT = ROOT / "parts/993-eng-carrier-0001/evidence/acceptance-criteria.json"

NO_SOURCE = "declared screening value; no source registered"

# Placeholder material: the grade is not selected. 350 MPa is an S355-class
# yield, lower than the quenched and tempered or precipitation-hardened grades
# that evidence/material-options.md recommends, so it is the conservative side
# for a static allowable.
YIELD_MPA = 350.0
YIELD_TAG = (
    "ASSUMPTION (placeholder yield, S355-class; the grade is not selected and "
    "evidence/material-options.md recommends 42CrMo4 quenched and tempered or 17-4PH)"
)
E_GPA = 210.0
E_TAG = "Handbook value for steels (evidence/material-options.md)"

SF_STATIC = 2.5
SF_STATIC_TAG = f"ASSUMPTION (static safety factor on yield; {NO_SOURCE})"
SF_FATIGUE = 2.0
SF_FATIGUE_TAG = f"ASSUMPTION (fatigue safety factor; {NO_SOURCE})"
ENDURANCE_RATIO = 0.5
ENDURANCE_RATIO_TAG = (
    "ASSUMPTION (the usual rough rule puts the endurance limit of unnotched, polished "
    "steel specimens near half the tensile strength; it is applied here to the lower "
    "yield placeholder, and without surface, size or notch factors, so the result is a "
    "screening figure, not a fatigue allowable)"
)

MAX_DISPLACEMENT_MM = 1.5
MAX_DISPLACEMENT_TAG = f"ASSUMPTION (displacement at the interfaces under the screening loads; {NO_SOURCE})"
TYPICAL_CLEARANCE_MM = 2.0
TYPICAL_CLEARANCE_TAG = f"ASSUMPTION (interface clearance used for the range check; {NO_SOURCE})"

MIN_FREQUENCY_HZ = 60.0
MIN_FREQUENCY_TAG = f"ASSUMPTION (first natural frequency of the carrier; {NO_SOURCE})"
IDLE_RPM = 800
REDLINE_RPM = 6800
RPM_TAG = f"ASSUMPTION (idle and maximum engine speeds for the firing-frequency check; {NO_SOURCE})"

FATIGUE_CYCLES = 1_000_000
FATIGUE_CYCLES_TAG = (
    "ASSUMPTION (declared design-life cycle count; not an infinite-life claim, and no load "
    "spectrum supports it)"
)


def range_check(name, value, low, high, tag):
    return {
        "check": name,
        "value": value,
        "declared_range": [low, high],
        "range_tag": tag,
        "within_declared_range": low <= value <= high,
    }


def frequency_check():
    # Flat-six four-stroke: three firings per crank revolution.
    idle_hz = IDLE_RPM * 3 / 60
    max_hz = REDLINE_RPM * 3 / 60
    inside_band = idle_hz <= MIN_FREQUENCY_HZ <= max_hz
    return {
        "check": "natural_frequency_against_firing",
        "min_frequency_hz": MIN_FREQUENCY_HZ,
        "firing_band_hz": [round(idle_hz, 1), round(max_hz, 1)],
        "rpm_tag": RPM_TAG,
        "equation": "f_firing = rpm × 3 / 60 (flat-six, four-stroke)",
        "outcome": "open" if inside_band else "clear_of_band",
        "note": (
            "60 Hz lies inside the assumed 40-340 Hz firing band. A first mode at 60 Hz is "
            "excited somewhere in the speed range, so this criterion alone does not keep the "
            "carrier clear of resonance. The criterion needs a basis (mount modes, damping, "
            "or a measured excitation spectrum) before it can be used"
        ),
    }


def build() -> dict:
    allowable_static = YIELD_MPA / SF_STATIC
    allowable_fatigue = YIELD_MPA * ENDURANCE_RATIO / SF_FATIGUE
    checks = [
        range_check("static_safety_factor", SF_STATIC, 2.0, 3.0,
                    f"ASSUMPTION (range declared with the factor; {NO_SOURCE})"),
        range_check("fatigue_safety_factor", SF_FATIGUE, 1.5, 3.0,
                    f"ASSUMPTION (range declared with the factor; {NO_SOURCE})"),
        {
            "check": "displacement_below_clearance",
            "value_mm": MAX_DISPLACEMENT_MM,
            "clearance_mm": tagged(TYPICAL_CLEARANCE_MM, TYPICAL_CLEARANCE_TAG),
            "below_clearance": MAX_DISPLACEMENT_MM < TYPICAL_CLEARANCE_MM,
        },
        range_check("fatigue_cycles", FATIGUE_CYCLES, 1e5, 1e7,
                    f"ASSUMPTION (range declared with the count; {NO_SOURCE})"),
        frequency_check(),
    ]
    open_checks = [c["check"] for c in checks if c.get("outcome") == "open"]
    return {
        "schema": "993-eng-carrier-acceptance-criteria/1",
        "generated_by": SCRIPT,
        "issue": "https://github.com/cluster2600/porscheparts/issues/752",
        "part_id": "993-ENG-CARRIER-0001",
        "part_name": "Turbo engine carrier (Motortraeger)",
        "part_number": "993 115 021 53",
        "safety_class": "safety_critical",
        "catalogue_status": "concept",
        "what_this_is": (
            "Screening criteria declared before any new analysis. Declared assumptions, not "
            "cited standards and not design allowables; a reviewer may replace them"
        ),
        "criteria": {
            "allowable_static_stress_mpa": {
                "value": round(allowable_static, 1),
                "equation": f"yield / SF_static = {YIELD_MPA:g} / {SF_STATIC:g}",
                "yield_mpa": tagged(YIELD_MPA, YIELD_TAG),
                "safety_factor": tagged(SF_STATIC, SF_STATIC_TAG),
                "tag": "DERIVED",
            },
            "fatigue_screen_stress_mpa": {
                "value": round(allowable_fatigue, 1),
                "equation": f"(yield × {ENDURANCE_RATIO:g}) / SF_fatigue = ({YIELD_MPA:g} × {ENDURANCE_RATIO:g}) / {SF_FATIGUE:g}",
                "endurance_ratio": tagged(ENDURANCE_RATIO, ENDURANCE_RATIO_TAG),
                "safety_factor": tagged(SF_FATIGUE, SF_FATIGUE_TAG),
                "tag": "DERIVED",
                "limit": "No S-N curve is admitted for any candidate (docs/AGENT_TOOL_GUIDE.md, section 6)",
            },
            "max_displacement_mm": tagged(MAX_DISPLACEMENT_MM, MAX_DISPLACEMENT_TAG),
            "min_natural_frequency_hz": tagged(MIN_FREQUENCY_HZ, MIN_FREQUENCY_TAG),
            "fatigue_cycles": tagged(FATIGUE_CYCLES, FATIGUE_CYCLES_TAG),
        },
        "material_placeholder": {
            "yield_mpa": tagged(YIELD_MPA, YIELD_TAG),
            "e_gpa": tagged(E_GPA, E_TAG),
        },
        "checks": checks,
        "open_checks": open_checks,
        "checks_note": (
            "The range checks compare each declared value with a range declared at the same "
            "time. They show internal consistency, not agreement with a standard"
        ),
        "rationale": (
            "Conservative factors because the Turbo engine mass is contradictory (195 kg "
            "weighed against 268 kg circulating), the share carried by this carrier is "
            "unknown (bounded 30-70 %), and the failure mode observed on the 964 family is "
            "fatigue cracking (catalogue known_limits)"
        ),
        "limits": (
            "No physical part measured, no grade selected, and no analysis run to produce this "
            "file. Meeting these criteria in a calculation would not establish fit, strength, "
            "fatigue life or safety"
        ),
    }


def tagged(value, tag):
    return {"value": value, "tag": tag}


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
