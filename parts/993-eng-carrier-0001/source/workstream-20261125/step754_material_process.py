#!/usr/bin/env python3
"""Issue #754: material and process screening for the 993 Turbo engine carrier.

Compares machined steel, LPBF aluminium and LPBF Ti-6Al-4V on stiffness, mass at
equal bending stiffness, a fatigue screen, size, galvanic risk and cost. It
records a screening outcome, not a decision: the catalogue keeps
manufacturing.preferred_process "undecided", and the owner-authorised
Ti-6Al-4V bionic study stays a concept study (catalogue known_limits).

Mass at equal bending stiffness depends on which section dimension is allowed
to grow, so it is given under three laws: width only (I ∝ A, so A ∝ 1/E),
geometrically similar section (I ∝ A², A ∝ E^-1/2) and depth only (I ∝ A³,
A ∝ E^-1/3). The first version of this file used the width law alone and
concluded that aluminium and titanium are heavier than steel at equal stiffness;
that holds only when the section can grow in width alone.

Usage, from the repository root:
    python3 parts/993-eng-carrier-0001/source/workstream-20261125/step754_material_process.py
    python3 parts/993-eng-carrier-0001/source/workstream-20261125/step754_material_process.py --check
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
SCRIPT = Path(__file__).resolve().relative_to(ROOT).as_posix()
DEFAULT_OUT = ROOT / "parts/993-eng-carrier-0001/evidence/material-process-screening.json"

HANDBOOK = "ASSUMPTION (handbook order of magnitude, evidence/material-options.md; not a supplier certificate)"

CANDIDATES = {
    "machined_steel": {
        "material": "Steel, grade not selected (S355-class placeholder; material-options.md recommends 42CrMo4 Q+T or 17-4PH)",
        "process": "Machined from wrought stock",
        "density_kg_m3": 7850, "e_gpa": 210.0, "yield_mpa": 350.0,
        "yield_tag": "ASSUMPTION (S355-class placeholder, as in acceptance-criteria.json)",
        "lpbf_surface_penalty": 0.0,
    },
    "lpbf_aluminium": {
        "material": "AlSi10Mg or similar",
        "process": "LPBF, HIP, machining of functional faces",
        "density_kg_m3": 2700, "e_gpa": 70.0, "yield_mpa": 250.0,
        "yield_tag": "ASSUMPTION (as-built LPBF values vary with machine, powder and heat treatment)",
        "lpbf_surface_penalty": 0.25,
    },
    "lpbf_ti64": {
        "material": "Ti-6Al-4V Grade 5",
        "process": "LPBF, heat treatment, machining of functional faces",
        "density_kg_m3": 4430, "e_gpa": 114.0, "yield_mpa": 900.0,
        "yield_tag": "ASSUMPTION (wrought handbook order of magnitude; no LPBF process qualified)",
        "lpbf_surface_penalty": 0.25,
    },
}
STEEL = CANDIDATES["machined_steel"]

SURFACE_PENALTY_TAG = (
    "ASSUMPTION (as-built LPBF endurance about 25 % below machined or wrought, as "
    "load-cases.md section 6 reports from the literature without a citation)"
)
SF_FATIGUE = 2.0
ENDURANCE_RATIO = 0.5

REFERENCE_MASS_KG = 1.96
REFERENCE_MASS_TAG = "Vendor claim for the original part (FVD listing, catalogue record); claimed, not measured"
KERB_MASS_KG = 1500.0
KERB_MASS_TAG = (
    "FACT_official (993 Turbo kerb weight, Porsche UK brochure 2/95, catalog source "
    "SRC-PORSCHE-993-TURBO-BROCHURE-UK-1995-PUBSTACK; weighing standard not stated)"
)
OEM_PRICE = "1,788 USD excluding shipping (vendor product page, catalogue known_limits)"

LAWS = {
    "width_only": 1.0,
    "similar_section": 0.5,
    "depth_only": 1.0 / 3.0,
}

QUALITATIVE = {
    "machined_steel": {
        "size": "No bed limit; a 600 mm blade is ordinary machining work",
        "galvanic_with_steel_body": "None",
        "cost_vs_oem": "Not quantified; no quote is held (supplier quotes are not committed)",
        "fatigue_basis": (
            "Same rule as acceptance-criteria.json: a screening figure, not an allowable. "
            "Notch sensitivity rises with strength, so a stronger grade needs generous radii "
            "(material-options.md)"
        ),
        "outcome": "leading",
        "reason": (
            "Matches the stiffness of a steel original at any section, keeps wrought material "
            "for a part whose family cracks in fatigue, has no size limit and no galvanic couple "
            "with the steel body. Welding is avoided: the family cracks there and a welded "
            "gusset warps the part (material-options.md)"
        ),
    },
    "lpbf_aluminium": {
        "size": (
            "The claimed 600 mm exceeds 250 × 250 × 325 mm (EOS M290 class, load-cases.md "
            "section 6) and 400 mm (EOS M 400-4); a 600 mm class machine fits it geometrically "
            "(catalogue sources)"
        ),
        "galvanic_with_steel_body": "Galvanic couple with the steel body in a corrosive environment (catalogue known_limits)",
        "cost_vs_oem": "Not quantified; LPBF plus HIP plus machining is expected above the OEM price, without a quote",
        "fatigue_basis": (
            "Not applicable as an allowable: aluminium has no endurance limit "
            "(material-options.md). The figure only applies the steel screening rule with the "
            "LPBF surface penalty, for comparison"
        ),
        "outcome": "not_favoured",
        "reason": (
            "No endurance limit on a part whose observed failure is fatigue cracking, as-built "
            "surfaces where cracks start, a galvanic couple with the steel body and a 600 mm "
            "class build. Mass alone does not decide: at equal bending stiffness it ranges from "
            "about half to about the same as steel, depending on which section dimension may grow"
        ),
    },
    "lpbf_ti64": {
        "size": "As aluminium; the bionic studies on main target a flat build in a 600 mm class envelope (catalogue known_limits)",
        "galvanic_with_steel_body": "Galvanic couple with steel and galling at clamped or threaded contacts (SAFETY.md section 3)",
        "cost_vs_oem": "Not quantified; expected well above the OEM price, without a quote",
        "fatigue_basis": (
            "Steel screening rule with the LPBF surface penalty, for comparison only. No AM "
            "titanium fatigue data is admitted (docs/AGENT_TOOL_GUIDE.md, section 6)"
        ),
        "outcome": "not_favoured",
        "reason": (
            "docs/TITANIUM.md lists a simple bracket that is easy to machine, and a part whose "
            "bending must match a steel part, among the cases where titanium is not relevant. "
            "The mass saving at equal stiffness under the similar-section law is about 0.46 kg "
            "(load-cases.md section 6 gives about 0.45 kg), about 0.03 % of the kerb weight. "
            "The owner-authorised Ti-6Al-4V bionic study remains a concept study that fails the "
            "structural screen or has no converged stress (catalogue known_limits)"
        ),
    },
}


def build() -> dict:
    rows = []
    for key, c in CANDIDATES.items():
        e_ratio = STEEL["e_gpa"] / c["e_gpa"]
        rho_ratio = c["density_kg_m3"] / STEEL["density_kg_m3"]
        mass_ratio = {law: round(rho_ratio * e_ratio ** n, 3) for law, n in LAWS.items()}
        mass_kg = {law: round(REFERENCE_MASS_KG * rho_ratio * e_ratio ** n, 2) for law, n in LAWS.items()}
        fatigue = c["yield_mpa"] * ENDURANCE_RATIO * (1 - c["lpbf_surface_penalty"]) / SF_FATIGUE
        q = QUALITATIVE[key]
        rows.append({
            "key": key,
            "material": c["material"],
            "process": c["process"],
            "density_kg_m3": c["density_kg_m3"],
            "e_gpa": c["e_gpa"],
            "e_tag": HANDBOOK,
            "yield_mpa": c["yield_mpa"],
            "yield_tag": c["yield_tag"],
            "deflection_ratio_same_geometry": round(e_ratio, 2),
            "mass_ratio_equal_bending_stiffness": mass_ratio,
            "mass_kg_equal_bending_stiffness": mass_kg,
            "fatigue_screen_mpa": round(fatigue, 1),
            "lpbf_surface_penalty": c["lpbf_surface_penalty"],
            "fatigue_basis": q["fatigue_basis"],
            "size": q["size"],
            "galvanic_with_steel_body": q["galvanic_with_steel_body"],
            "cost_vs_oem": q["cost_vs_oem"],
            "outcome": q["outcome"],
            "reason": q["reason"],
        })
    ti = next(r for r in rows if r["key"] == "lpbf_ti64")
    ti_saving = round(REFERENCE_MASS_KG - ti["mass_kg_equal_bending_stiffness"]["similar_section"], 2)
    return {
        "schema": "993-eng-carrier-material-process-screening/1",
        "generated_by": SCRIPT,
        "issue": "https://github.com/cluster2600/porscheparts/issues/754",
        "part_id": "993-ENG-CARRIER-0001",
        "part_number": "993 115 021 53",
        "safety_class": "safety_critical",
        "catalogue_status": "concept",
        "outcome": (
            "Screening outcome: machined steel leads; LPBF aluminium and LPBF Ti-6Al-4V are not "
            "favoured. This is not a recorded decision: the catalogue keeps preferred_process "
            "'undecided', no grade is selected, and no candidate has a qualified material card"
        ),
        "candidates": rows,
        "equations": {
            "deflection_ratio_same_geometry": "E_steel / E",
            "mass_ratio_equal_bending_stiffness": "(rho / rho_steel) × (E_steel / E)^n, n = 1 (width only), 1/2 (similar section), 1/3 (depth only)",
            "fatigue_screen": f"yield × {ENDURANCE_RATIO:g} × (1 - LPBF surface penalty) / {SF_FATIGUE:g}",
        },
        "section_laws_note": (
            "Which law applies depends on the envelope and the joint stack: the claimed 50 mm "
            "envelope and the retained fasteners limit how far the depth can grow. Until the "
            "section is measured, the mass at equal stiffness is a range, not a number"
        ),
        "reference_mass_kg": {"value": REFERENCE_MASS_KG, "tag": REFERENCE_MASS_TAG},
        "kerb_mass_kg": {"value": KERB_MASS_KG, "tag": KERB_MASS_TAG},
        "ti64_saving_similar_section": {
            "kg": ti_saving,
            "percent_of_kerb": round(ti_saving / KERB_MASS_KG * 100, 3),
            "tag": "DERIVED",
        },
        "surface_penalty_tag": SURFACE_PENALTY_TAG,
        "oem_price": OEM_PRICE,
        "relation_to_main": [
            "evidence/load-cases.md section 6 (historical comparison): machined steel 'most probable', LPBF unsuited on size, fatigue and cost",
            "evidence/material-options.md: recommends 42CrMo4 quenched and tempered, or 17-4PH for corrosion; S355 only if the calculation shows the part oversized; 'a framework, not a decision'",
            "catalogue record: preferred_process 'undecided'; the owner-authorised Ti-6Al-4V bionic study continues as a concept",
            "docs/decisions/0025-engine-carrier-additive-manufacturing-admissibility.md: proposed conditions for an additive carrier, not accepted",
        ],
        "open_items": [
            "Steel grade not selected; it needs the measured section and loads",
            "Original material, heat treatment and joint construction unknown (photographs show seams resembling weld beads)",
            "No material card for any candidate",
            "No admitted S-N data for any candidate",
        ],
        "limits": (
            "Public data and declared assumptions only. No part measured, no grade selected, no "
            "analysis run to produce this file. It authorises no manufacture"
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
