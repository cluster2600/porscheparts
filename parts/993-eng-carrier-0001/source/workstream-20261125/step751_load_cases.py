#!/usr/bin/env python3
"""Issue #751: screening load cases for the 993 Turbo engine carrier.

Builds load cases from registered public data and declared assumptions. Every
number carries a tag: FACT_official (a registered official document),
FACT_community (a registered community weighing with a declared method),
UNVERIFIED (a circulating figure with no registered source), ASSUMPTION (a
screening value declared here, with no source) or DERIVED (computed here).

These are screening loads. They are not the "real, non-synthetic load case"
SAFETY.md section 5 requires: the dynamic factors and the share carried by
this carrier are declared, not measured.

Usage, from the repository root:
    python3 parts/993-eng-carrier-0001/source/workstream-20261125/step751_load_cases.py
    python3 parts/993-eng-carrier-0001/source/workstream-20261125/step751_load_cases.py --check
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
SCRIPT = Path(__file__).resolve().relative_to(ROOT).as_posix()
DEFAULT_OUT = ROOT / "parts/993-eng-carrier-0001/evidence/load-case-derivation.json"

G = 9.81  # m/s², standard gravity rounded

# ---------------------------------------------------------------------------
# Engine mass: the Turbo figures the repository holds (load-cases.md section 1)
# ---------------------------------------------------------------------------
# Lower bound: the weighed complete 993 GT2 Race twin-turbo unit, ready to run,
# without gearbox. A community weighing with a declared method; the nearest
# weighed unit to the Turbo engine, not a road Turbo engine.
ENGINE_MASS_MIN_KG = 195.0
ENGINE_MASS_MIN_TAG = (
    "FACT_community (weighed complete 993 GT2 Race twin-turbo unit, ready to run, "
    "without gearbox; parts/993-eng-carrier-0001/evidence/load-cases.md section 1). "
    "Nearest weighed unit to the Turbo engine; not a road Turbo engine"
)
# Upper bound: the circulating Turbo figure, scope unknown, no registered source.
ENGINE_MASS_MAX_KG = 268.0
ENGINE_MASS_MAX_TAG = (
    "UNVERIFIED (circulating 993 Turbo engine figure with no registered source and "
    "no stated scope; load-cases.md section 1). Used only as an upper bound"
)
ENGINE_MASS_NOMINAL_TAG = (
    "ASSUMPTION (midpoint of the unresolved 195-268 kg range; not an estimate of the "
    "Turbo engine mass)"
)

# Figures found but not used: they describe the normally aspirated engine.
ENGINE_MASS_NOT_USED = [
    {
        "value_kg": 232.0,
        "what": "911 Carrera (993) engine weight, manual transmission, 'dry, ready for fitting'",
        "source": "catalog/manual/page-checked/993-workshop-manual-group0-engine-weight.json",
        "why_not_used": (
            "Normally aspirated Carrera engine. The workshop manual has no Turbo (M64/60) "
            "volume, and the carrier is the Turbo part (decision 0021)"
        ),
    },
    {
        "value_kg": 221.0,
        "what": "993 RS Varioram engine with a lighter flywheel, as extracted in a DDK forum dataset",
        "source": "https://www.ddk-online.com/phpBB2/viewtopic.php?p=326009#p326009",
        "why_not_used": (
            "Normally aspirated RS engine; taken from an extracted dataset record, the "
            "original post was not re-read for this file"
        ),
    },
]

# ---------------------------------------------------------------------------
# Registered facts
# ---------------------------------------------------------------------------
ENGINE_TORQUE_NM = 540.0
ENGINE_TORQUE_TAG = (
    "FACT_official (standard 993 Turbo maximum torque; catalog source "
    "SRC-PORSCHE-UK-993-TURBO-BROCHURE-1995, page-checked)"
)

END_JOINT_TORQUE_NM = 85.0
END_JOINT_THREAD_MM = 12.0
END_JOINT_TAG = (
    "FACT_official (workshop manual group 10 tightening-torque table, 'Engine carrier to "
    "engine mount', M12, 85 Nm; Carrera and Carrera 4 tables, retained for this part by "
    "decision 0021)"
)
END_JOINT_COUNT = 2
END_JOINT_COUNT_TAG = (
    "FACT_official (PET group 109-00: the two end bosses receive the engine-mount studs; "
    "parts/993-eng-carrier-0001/source/pet-redo/requirements.json)"
)

VENDOR_MASS_KG = 1.96
VENDOR_ENVELOPE_MM = [600.0, 50.0, 50.0]
VENDOR_TAG = (
    "Vendor claim (FVD product listing). The catalogue record reads these as the part "
    "rounded to the centimetre rather than a parcel, which supersedes the parcel reading "
    "of load-cases.md section 0. Claimed, not measured"
)

# ---------------------------------------------------------------------------
# Declared assumptions, each with bounds
# ---------------------------------------------------------------------------
NO_SOURCE = "declared screening value; no source registered"

MASS_FRACTION = (0.30, 0.50, 0.70)
MASS_FRACTION_TAG = (
    "ASSUMPTION (share of the engine weight carried by this carrier rather than by the "
    "gearbox mounts; unknown, bounded 30-70 %; " + NO_SOURCE + ")"
)

TORQUE_FRACTION = (0.0, 0.5, 1.0)
TORQUE_FRACTION_TAG = (
    "ASSUMPTION (share of the crank-axis reaction carried by this carrier; unknown, "
    "bounded 0-100 %; applying the whole engine torque to this carrier is itself an "
    "assumption, catalogue known_limits)"
)

FACTORS = {
    "vertical_bad_road": (1.5, 2.0, 2.5, "vertical acceleration on a bad road, in g"),
    "longitudinal_braking": (0.7, 0.85, 1.0, "longitudinal deceleration under heavy braking, in g"),
    "lateral_cornering": (0.5, 0.65, 0.8, "lateral acceleration in hard cornering, in g"),
    "bump_pothole_shock": (2.0, 3.0, 4.0, "short-duration vertical shock, in g"),
}
AXES = {
    "vertical_bad_road": ("Z", "F_z = m_engine × mass_fraction × g × f"),
    "longitudinal_braking": ("X", "F_x = m_engine × mass_fraction × g × f"),
    "lateral_cornering": ("Y", "F_y = m_engine × mass_fraction × g × f"),
    "bump_pothole_shock": ("Z", "F_z = m_engine × mass_fraction × g × f"),
}

FATIGUE_CYCLES = 1_000_000
FATIGUE_CYCLES_TAG = (
    "ASSUMPTION (declared design-life cycle count for the screening; not an infinite-life "
    "claim, and no load spectrum supports it)"
)

NUT_FACTOR = 0.2
NUT_FACTOR_TAG = (
    "ASSUMPTION (torque coefficient K = 0.2, a common dry-steel value; the real K depends "
    "on lubrication, coating and thread condition)"
)
WASHER_OD_MM = 24.0
WASHER_ID_MM = 13.0
WASHER_TAG = "ASSUMPTION (bearing annulus under the nut; not measured)"


def tagged(value, tag):
    return {"value": value, "tag": tag}


def build() -> dict:
    m_min, m_max = ENGINE_MASS_MIN_KG, ENGINE_MASS_MAX_KG
    m_nom = (m_min + m_max) / 2
    f_min, f_nom, f_max = MASS_FRACTION

    static_min = m_min * f_min * G
    static_nom = m_nom * f_nom * G
    static_max = m_max * f_max * G

    load_cases = []
    for name, (lo, nom, hi, meaning) in FACTORS.items():
        axis, equation = AXES[name]
        load_cases.append({
            "name": name,
            "axis": axis,
            "factor": tagged(nom, f"ASSUMPTION ({meaning}; {NO_SOURCE})"),
            "factor_range": [lo, hi],
            "load_n_min": round(static_min * lo, 2),
            "load_n_nominal": round(static_nom * nom, 2),
            "load_n_max": round(static_max * hi, 2),
            "equation": equation,
            "bounds_rule": "min uses the lowest mass, share and factor; max uses the highest of each",
            "tag": "DERIVED",
        })

    t_lo, t_nom, t_hi = TORQUE_FRACTION
    load_cases.append({
        "name": "crank_axis_torque_reaction",
        "axis": "crank axis (longitudinal)",
        "torque_nm_min": round(ENGINE_TORQUE_NM * t_lo, 2),
        "torque_nm_nominal": round(ENGINE_TORQUE_NM * t_nom, 2),
        "torque_nm_max": round(ENGINE_TORQUE_NM * t_hi, 2),
        "factor": tagged(t_nom, TORQUE_FRACTION_TAG),
        "factor_range": [t_lo, t_hi],
        "equation": "M = M_engine × torque_fraction",
        "not_covered": (
            "The drive reaction in first gear is not derived. With a longitudinal engine and "
            "a transaxle, the mounts also react the driveline torque about the transverse "
            "axis (engine torque times the gear and final-drive ratios, shared between the "
            "engine and gearbox mounts by their spacing). load-cases.md section 1 already "
            "lists 'the engine reaction torque in first gear, and its lever arm' as unknown; "
            "the ratios, the all-wheel-drive split and the mount spacing are not registered"
        ),
        "tag": "DERIVED",
    })
    load_cases.append({
        "name": "fatigue_cyclic",
        "cycles": FATIGUE_CYCLES,
        "cycles_tag": FATIGUE_CYCLES_TAG,
        "load_case_ref": "vertical_bad_road",
        "tag": "ASSUMPTION",
    })

    clamp_n = END_JOINT_TORQUE_NM / (NUT_FACTOR * END_JOINT_THREAD_MM / 1000.0)
    washer_area = math.pi / 4 * (WASHER_OD_MM ** 2 - WASHER_ID_MM ** 2)
    end_joint_preload = {
        "joints": tagged(END_JOINT_COUNT, END_JOINT_COUNT_TAG),
        "torque_nm": tagged(END_JOINT_TORQUE_NM, END_JOINT_TAG),
        "thread_mm": tagged(END_JOINT_THREAD_MM, END_JOINT_TAG),
        "nut_factor": tagged(NUT_FACTOR, NUT_FACTOR_TAG),
        "clamp_load_per_joint_n": round(clamp_n, 1),
        "washer_od_mm": tagged(WASHER_OD_MM, WASHER_TAG),
        "washer_id_mm": tagged(WASHER_ID_MM, WASHER_TAG),
        "bearing_pressure_mpa": round(clamp_n / washer_area, 1),
        "equation": "F_clamp = T / (K × d); p = F_clamp / (π/4 × (D_o² - D_i²))",
        "tag": "DERIVED",
        "other_joints": (
            "The four central M10 × 20 bolts to the engine bracket and the four M8 × 40 "
            "bolts of the two mountings to the body (PET group 109-00) have no registered "
            "torque; no preload is derived for them"
        ),
    }

    vertical = load_cases[0]
    factor_back = vertical["load_n_nominal"] / static_nom
    factor_check = {
        "what": (
            "Arithmetic self-check: the nominal vertical load divided by the nominal static "
            "load returns the declared factor. It is not a force equilibrium, which needs "
            "support reactions and so a geometry"
        ),
        "computed_factor": round(factor_back, 4),
        "declared_factor": FACTORS["vertical_bad_road"][1],
        "agrees": abs(factor_back - FACTORS["vertical_bad_road"][1]) < 1e-3,
    }

    lo_share, hi_share = f_nom * 0.8, f_nom * 1.2
    v_nom = FACTORS["vertical_bad_road"][1]
    at_lo = m_nom * lo_share * G * v_nom
    at_hi = m_nom * hi_share * G * v_nom
    nominal = m_nom * f_nom * G * v_nom
    sensitivity = {
        "parameter": "carrier mass fraction, vertical_bad_road at nominal mass and factor",
        "nominal_share": f_nom,
        "share_minus_20_percent": round(lo_share, 3),
        "share_plus_20_percent": round(hi_share, 3),
        "load_nominal_n": round(nominal, 2),
        "load_at_minus_20_percent_n": round(at_lo, 2),
        "load_at_plus_20_percent_n": round(at_hi, 2),
        "change_percent": [round((at_lo / nominal - 1) * 100, 1), round((at_hi / nominal - 1) * 100, 1)],
        "note": (
            "The load is linear in the share, so ±20 % on the share moves it by ±20 %. "
            "The figure of ±80 % in the first version of this file divided a dynamic load "
            "span by a static load and was wrong"
        ),
        "tag": "DERIVED",
    }

    return {
        "schema": "993-eng-carrier-load-case-derivation/1",
        "generated_by": SCRIPT,
        "issue": "https://github.com/cluster2600/porscheparts/issues/751",
        "part_id": "993-ENG-CARRIER-0001",
        "part_name": "Turbo engine carrier (Motortraeger)",
        "part_number": "993 115 021 53",
        "safety_class": "safety_critical",
        "catalogue_status": "concept",
        "what_this_is": (
            "Screening loads from registered public data and declared assumptions. Not the "
            "real, non-synthetic load case SAFETY.md section 5 requires, and not a basis for "
            "manufacture or fitting"
        ),
        "units": {"force": "N", "torque": "N·m", "mass": "kg", "acceleration": "m/s²", "pressure": "MPa"},
        "gravity_m_s2": G,
        "engine_mass": {
            "min_kg": tagged(m_min, ENGINE_MASS_MIN_TAG),
            "max_kg": tagged(m_max, ENGINE_MASS_MAX_TAG),
            "nominal_kg": tagged(round(m_nom, 1), ENGINE_MASS_NOMINAL_TAG),
            "contradiction": (
                "195 kg weighed against 268 kg circulating: a 73 kg gap, the order of a "
                "gearbox, not settled (load-cases.md section 1, catalogue known_limits)"
            ),
            "not_used": ENGINE_MASS_NOT_USED,
        },
        "carrier_mass_fraction": {
            "min": f_min, "nominal": f_nom, "max": f_max, "tag": MASS_FRACTION_TAG,
        },
        "static_carrier_load_n": {
            "min": round(static_min, 2), "nominal": round(static_nom, 2), "max": round(static_max, 2),
            "equation": "F = m_engine × mass_fraction × g",
            "tag": "DERIVED",
        },
        "engine_torque": tagged(ENGINE_TORQUE_NM, ENGINE_TORQUE_TAG),
        "load_path": (
            "PET group 109-00, qualitative: engine, bracket 993 115 103 52, four central "
            "M10 × 20 bolts, carrier, two end interfaces, two engine mountings 993 375 049 05, "
            "four M8 × 40 bolts, body shell (source/pet-redo/requirements.json). No "
            "coordinate of any interface is known"
        ),
        "load_cases": load_cases,
        "end_joint_preload": end_joint_preload,
        "factor_check": factor_check,
        "sensitivity": sensitivity,
        "vendor_claims": {
            "mass_kg": VENDOR_MASS_KG,
            "envelope_mm": VENDOR_ENVELOPE_MM,
            "tag": VENDOR_TAG,
            "used_here": False,
        },
        "open_items": [
            "Turbo engine mass: 195 kg weighed (GT2 Race) against 268 kg circulating, scope unknown",
            "Share of the engine weight carried by this carrier rather than by the gearbox mounts",
            "Centre of gravity relative to the mounts",
            "Drive reaction in first gear and its lever arm (gear and final-drive ratios, AWD split, mount spacing)",
            "Tightening torques of the four central M10 bolts and of the M8 mounting bolts",
            "Mounting stiffness and preload of the two rubber engine mountings",
            "Every dynamic factor: declared, not measured",
        ],
        "limits": (
            "No load here is measured. No finite-element analysis was run to produce this "
            "file. Nothing here establishes fit, strength, fatigue life or safety"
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
