#!/usr/bin/env python3
"""Load case, second version, for the 993 Turbo carrier concept study.

Every load gets a direction on the car and either a source or a declared assumption.
These are screening loads from public data. They are not the measured, non-synthetic
load case SAFETY.md section 5 requires, and no load here is measured.

Frame (study-inputs.json): X along the bar, Y up along the end tubes, Z front to back.
A negative FY pushes the bracket down. Loads act on the carrier at the engine bracket.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
V1 = "parts/993-eng-carrier-0001/evidence/load-case-derivation.json"
G = 9.81

# Every source with a URL is a record of catalog/sources, cited by its id and under the same URL.
SOURCES = {
    "v1": {"path": V1, "what": "first load derivation: engine mass bounds, 540 N.m, end joint torque"},
    "gm_list": {"source_id": "SRC-JISHULINK-MOUNT-BRACKET-28-LOAD-CASES",
                "url": "https://www.jishulink.com/post/531469", "kind": "secondary copy",
                "what": "28 mount load cases attributed to General Motors, as listed by a SAIC-GM-Wuling engineer: rough road 4.5 g down and 2.5 g up; 4 g and 6 g down; 4 g up; 3 g lateral; 3.0 g fore-aft; 8 km/h impact at 11 g",
                "limits": "the GM document itself (named GMW14116 by the same author) is not public and was not seen; written for transverse front-drive powertrains; the list does not say which cases are typical and which extreme"},
    "gm_torque": {"source_id": "SRC-SOHU-MOUNT-28-LOAD-CASE-CALCULATION",
                  "url": "https://www.sohu.com/a/371858620_120542427", "kind": "secondary copy",
                  "what": "wide-open-throttle mount torque as maximum engine torque x gear ratio x final drive x 1.4 for a manual gearbox, and x 2.2 for a full-throttle clutch engagement",
                  "limits": "same author, no derivation, original not seen"},
    "ratios": {"source_id": "SRC-GBOXWEB-993-GEARBOX-SPECS",
               "url": "http://www.gboxweb.com/993specs.html", "kind": "vendor",
               "what": "G64/51 ratios to two decimals: first 3.82, ring and pinion 3.44",
               "limits": "not a Porsche document; no reverse ratio"},
    "tyres": {"source_id": "SRC-PORSCHE-993-WHEEL-CERTIFICATE-62-20",
              "url": "https://static.nhtsa.gov/odi/tsbs/2021/MC-10199869-0001.pdf", "kind": "official",
              "what": "Porsche manufacturer's certificate for the 911 (993): Turbo rear tyres 285/30 ZR18",
              "limits": "sizes only: no rolling radius and no axle load"},
    "kerb": {"source_id": "SRC-PORSCHE-NEWSROOM-OFF-AIR-993-TURBO",
             "url": "https://newsroom.porsche.com/pdf/c6c37f88-5c8f-488e-8d9f-037df221dc82", "kind": "official",
             "what": "Porsche Newsroom on the 1995 911 Turbo (993): permanent all-wheel drive, kerb weight 1,500 kg",
             "limits": "kerb condition not defined; no axle loads"},
    "awd": {"source_id": "SRC-PORSCHE-964-993-ALL-WHEEL-DRIVE-HISTORY",
            "url": "https://newsroom.porsche.com/de/historie/porsche-allradantrieb-meilensteine-lohner-porsche-cisitalia-rennwagen-carrera-4-visco-kupplung-porsche-traction-management-ptm-911-turbo-15045.html",
            "edition_read": "English edition of the same article, read on 2026-12-30: https://newsroom.porsche.com/en/history/porsche-all-wheel-drive-milestones-lohner-porsche-cisitalia-racing-car-carrera-4-viscous-coupling-porsche-traction-management-ptm-911-turbo-15046.html",
            "kind": "official",
            "what": "993 all-wheel drive: rear axle driven directly, a passive viscous coupling passes some of the drive to the front",
            "limits": "no percentage for the 993; second-hand figures range from 5 to 50 % to the front"},
}


def spread(low, nominal, high, tag, **more):
    return dict({"min": low, "nominal": nominal, "max": high, "tag": tag}, **more)


def build() -> dict:
    v1 = json.loads((ROOT / V1).read_text(encoding="utf-8"))
    mass = v1["engine_mass"]
    m = spread(mass["min_kg"]["value"], mass["nominal_kg"]["value"], mass["max_kg"]["value"],
               "v1 bounds, unchanged: 195 kg weighed (community) against 268 kg unverified")
    share = spread(0.3, 0.7, 1.0,
                   "ASSUMPTION (share of the engine weight on this carrier, gearbox contribution included; "
                   "v1 used 0.3 / 0.5 / 0.7; raised because the carrier sits at the pulley end of the engine "
                   "and the gearbox mount at the nose of the gearbox, so the engine's centre of gravity lies "
                   "nearer the carrier; no centre of gravity or mount station is registered)")
    static = {k: round(m[k] * share[k] * G, 1) for k in ("min", "nominal", "max")}

    met = v1["engine_torque"]["value"]
    first, final = 3.82, 3.44
    axle_at_met = met * first * final
    rear_share = spread(0.5, 0.7, 0.95, "ASSUMPTION (share of the drive torque at the rear axle; Porsche "
                        "gives no figure for the 993, second-hand figures put 5 to 50 % at the front)")
    spacing = spread(1200.0, 1350.0, 1500.0, "ASSUMPTION (distance along the car between the carrier and "
                     "the gearbox mount, mm; the gearbox mount station is not in the registered body drawing)")
    radius = round((18 * 25.4 + 2 * 0.30 * 285) / 2, 1)
    grip = spread(1.0, 1.1, 1.2, "ASSUMPTION (tyre grip coefficient)")
    car = spread(1500.0, 1600.0, 1700.0, "1,500 kg kerb weight is official; driver, fuel and load are an ASSUMPTION")
    rear_load = spread(0.60, 0.70, 0.80, "ASSUMPTION (share of the car's weight on the rear axle while "
                       "accelerating; no axle load is registered)")
    traction = {k: grip[k] * rear_load[k] * car[k] * G * radius / 1000.0 for k in ("min", "nominal", "max")}
    launch = {"min": traction["min"] / spacing["max"] * 1000.0,
              "nominal": traction["nominal"] / spacing["nominal"] * 1000.0,
              "max": traction["max"] / spacing["min"] * 1000.0}
    wot_factor, clutch_factor = 1.4, 2.2
    clutch_axle = {k: clutch_factor * axle_at_met * rear_share[k] for k in ("min", "nominal", "max")}
    clutch = {"min": clutch_axle["min"] / spacing["max"] * 1000.0,
              "nominal": clutch_axle["nominal"] / spacing["nominal"] * 1000.0,
              "max": clutch_axle["max"] / spacing["min"] * 1000.0}

    gearbox = spread(66.0, 85.0, 105.0, "ASSUMPTION for the G64/51, whose mass is not registered: 66 kg "
                     "(G50/21) and 105 kg (Tiptronic) are the registered Carrera figures")
    fore_aft_share = spread(0.1, 0.3, 0.5, "ASSUMPTION (share of the fore-aft inertia of engine and gearbox "
                            "taken by this carrier; stiffness decides it and none is registered)")
    unit = {k: (m[k] + gearbox[k]) * G for k in ("min", "nominal", "max")}

    def r1(x):
        return round(x, 1)

    def scaled(factor):
        return {k: r1(factor * static[k]) for k in ("min", "nominal", "max")}

    def fore_aft(g_level):
        return {k: r1(g_level * unit[k] * fore_aft_share[k]) for k in ("min", "nominal", "max")}

    cases = [
        {"name": "static_1g", "tier": "reference", "FY_N": {k: -v for k, v in static.items()},
         "basis": "engine mass x share x g", "sources": ["v1"]},
        {"name": "rough_road_down", "tier": "service", "g": 4.5, "FY_N": {k: -v for k, v in scaled(4.5).items()},
         "basis": "4.5 g down on the static load", "sources": ["gm_list"],
         "tag": "ASSUMPTION adopted from a published list for other cars; replaces v1's 2.0 g and 3.0 g"},
        {"name": "rough_road_up", "tier": "service", "g": 2.5, "FY_N": scaled(2.5),
         "basis": "2.5 g up on the static load", "sources": ["gm_list"], "tag": "ASSUMPTION, as above"},
        {"name": "launch_first_gear", "tier": "service",
         "FY_N": {k: r1(-static[k] - launch[k]) for k in ("min", "nominal", "max")},
         "MZ_Nmm": {"min": 0.0, "nominal": met * 1000.0, "max": met * 1000.0},
         "basis": "1 g, plus the rear axle torque the tyres can hold divided by the distance between the "
                  "carrier and the gearbox mount, plus the engine torque about the crank direction",
         "sources": ["v1", "tyres", "kerb", "awd"], "run_both_signs_of": ["MZ"]},
        {"name": "cornering_1g", "tier": "service",
         "FY_N": {k: -v for k, v in static.items()}, "FX_N": scaled(1.0),
         "basis": "1 g sideways with 1 g down", "tag": "ASSUMPTION (declared; v1 used 0.65 g)",
         "sources": ["v1"], "run_both_signs_of": ["FX"]},
        {"name": "braking_1g", "tier": "service",
         "FY_N": {k: -v for k, v in static.items()}, "FZ_N": fore_aft(1.0),
         "basis": "1 g front to back on engine and gearbox, the carrier's share, with 1 g down",
         "tag": "ASSUMPTION (declared; v1 used 0.85 g on the engine share)", "sources": ["v1"],
         "run_both_signs_of": ["FZ"]},
        {"name": "shock_6g_down", "tier": "abuse", "g": 6.0, "FY_N": {k: -v for k, v in scaled(6.0).items()},
         "basis": "6 g down on the static load", "sources": ["gm_list"]},
        {"name": "shock_4g_up", "tier": "abuse", "g": 4.0, "FY_N": scaled(4.0),
         "basis": "4 g up on the static load", "sources": ["gm_list"]},
        {"name": "clutch_engagement_first_gear", "tier": "abuse",
         "FY_N": {k: r1(-static[k] - clutch[k]) for k in ("min", "nominal", "max")},
         "MZ_Nmm": {"min": 0.0, "nominal": met * 1000.0, "max": clutch_factor * met * 1000.0},
         "basis": "1 g, plus 2.2 x engine torque x first gear x final drive x rear share, divided by the "
                  "distance between the supports", "sources": ["v1", "ratios", "gm_torque", "awd"],
         "tag": "upper screening bound: the tyres cannot hold this torque, only wheel inertia can; the "
                "clutch capacity would bound it and is not registered", "run_both_signs_of": ["MZ"]},
        {"name": "kerb_3g_sideways", "tier": "abuse",
         "FY_N": {k: -v for k, v in static.items()}, "FX_N": scaled(3.0),
         "basis": "3 g sideways with 1 g down", "sources": ["gm_list"], "run_both_signs_of": ["FX"]},
        {"name": "fore_aft_3g", "tier": "abuse",
         "FY_N": {k: -v for k, v in static.items()}, "FZ_N": fore_aft(3.0),
         "basis": "3 g front to back, the carrier's share, with 1 g down", "sources": ["gm_list"],
         "run_both_signs_of": ["FZ"]},
        {"name": "impact_11g", "tier": "retention", "FZ_N": fore_aft(11.0),
         "basis": "8 km/h impact at 11 g front to back, the carrier's share", "sources": ["gm_list"],
         "tag": "reported for information: retention is a question for the whole mounting, not for a "
                "linear stress screen", "run_both_signs_of": ["FZ"]},
    ]
    return {
        "schema": "993-eng-carrier-load-case/2",
        "generated_by": "parts/993-eng-carrier-0001/source/steel-concept-20261230/loads_v2.py",
        "date": "2026-12-30",
        "part_id": "993-ENG-CARRIER-0001", "part_number": "993 115 021 53",
        "safety_class": "safety_critical", "catalogue_status": "concept",
        "what_this_is": "Screening loads for concept studies, from public data and declared assumptions. "
                        "No load is measured. Not the load case SAFETY.md section 5 requires for a release",
        "supersedes_for_concept_studies": V1,
        "frame": {"X": "along the bar", "Y": "up, along the end tubes", "Z": "front to back; its sign on the car is not established",
                  "applied_at": "the engine bracket, on the carrier"},
        "gravity_m_s2": G,
        "inputs": {
            "engine_mass_kg": m, "carrier_share": share, "static_load_N": dict(static, tag="DERIVED"),
            "engine_torque_Nm": {"value": met, "tag": v1["engine_torque"]["tag"]},
            "first_gear": {"value": first, "source": "ratios", "tag": "vendor list, two decimals"},
            "final_drive": {"value": final, "source": "ratios", "tag": "vendor list, two decimals"},
            "axle_torque_at_engine_maximum_Nm": {"value": round(axle_at_met, 1), "tag": "DERIVED"},
            "wide_open_throttle_factor": {"value": wot_factor, "source": "gm_torque",
                                          "note": "540 x 3.82 x 3.44 x 1.4 is more than the tyres can hold, so the service case is bounded by grip instead"},
            "clutch_engagement_factor": {"value": clutch_factor, "source": "gm_torque"},
            "rear_share_of_drive": rear_share, "support_spacing_mm": spacing,
            "rear_tyre": {"size": "285/30 ZR18", "source": "tyres", "nominal_radius_mm": radius,
                          "tag": "DERIVED from the size designation; unloaded, not a rolling radius"},
            "grip": grip, "car_mass_kg": car, "rear_axle_share_when_accelerating": rear_load,
            "traction_limited_rear_axle_torque_Nm": {k: round(v, 1) for k, v in traction.items()},
            "launch_reaction_on_carrier_N": {k: r1(v) for k, v in launch.items()},
            "clutch_engagement_reaction_on_carrier_N": {k: r1(v) for k, v in clutch.items()},
            "gearbox_mass_kg": gearbox, "fore_aft_share": fore_aft_share,
        },
        "drive_reaction": {
            "statics": "Engine, gearbox and differential are one unit. The drive shafts take the axle torque out of it about the transverse axis, so the unit needs an equal couple from its supports: a vertical force T / d at the carrier and the opposite at the gearbox mount, d being the distance between them along the car.",
            "direction": "Driving forwards the housing turns against the wheels: the gearbox nose rises and the engine end is pushed down, so the reaction adds to the weight on the carrier. In reverse or on the overrun it lifts. The reverse ratio is not registered; the first-gear value bounds it.",
            "crank_torque": "The engine's torque about the crank is internal to the unit once the clutch is closed. It reaches the supports in full only while the rotating parts are accelerated out of gear, and in part through the shaft to the front axle. It is applied here in full, in both directions, as a bound.",
            "not_established": [
                "whether the tube of the front-axle drive ties the gearbox rigidly to the front differential; if it does, the couple is shared with the front differential mounts and the carrier sees less",
                "the centre of gravity of engine and gearbox and the stations of the supports",
                "the gearbox mount arrangement of the Turbo and its stiffness",
                "the clutch torque capacity"
            ]
        },
        "cases": cases,
        "bound_rule": "min pairs the lowest inputs with the longest support spacing, max the highest with the shortest",
        "tiers": {
            "service": "compared with the screening limits of evidence/acceptance-criteria.json",
            "abuse": "compared with the yield placeholder: no permanent set. The published practice found asks only for stress below tensile strength in extreme cases",
            "retention": "reported, not judged",
            "tag": "ASSUMPTION (the published list does not say which cases are typical and which extreme; only its two rough-road rows are named)"
        },
        "fatigue": {
            "status": "open",
            "note": "No load spectrum exists. v1 declared 1,000,000 cycles of its 2 g case. A weld-class check needs a stress range, so the study reports the stress per kN at the welds and leaves the spectrum to the reviewer"
        },
        "changes_from_v1": [
            "directions as corrected on 23 December 2026: vertical loads in the plane of the pad",
            "the first-gear drive reaction is added",
            "vertical factors follow a published list instead of unsourced 2.0 g and 3.0 g",
            "the carrier's share of the engine weight is raised from 0.3-0.7 to 0.3-1.0",
            "service and abuse are separated"
        ],
        "sources": SOURCES,
        "open_items": [
            "Turbo engine mass and its scope", "gearbox mass of the G64/51", "centre of gravity and support stations",
            "official gear ratios and reverse ratio", "front-axle share of the drive", "rear axle load",
            "mount stiffness in each direction", "clutch capacity", "tightening torques of the M10 and M8 bolts",
            "a measured load spectrum"
        ],
        "limits": "No load here is measured. Nothing here establishes fit, strength, fatigue life or safety."
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path(__file__).with_name("loads-v2.json"))
    parser.add_argument("--check", action="store_true", help="fail if the committed file differs")
    args = parser.parse_args()
    text = json.dumps(build(), indent=2, ensure_ascii=False) + "\n"
    if args.check:
        if args.output.read_text(encoding="utf-8") != text:
            raise SystemExit("loads-v2.json is out of date")
        print("loads-v2.json matches its generator")
        return
    args.output.write_text(text, encoding="utf-8")
    data = json.loads(text)
    for case in data["cases"]:
        parts = [f"{key}: {case[key]['min']:.0f} / {case[key]['nominal']:.0f} / {case[key]['max']:.0f}"
                 for key in ("FY_N", "FX_N", "FZ_N", "MZ_Nmm") if key in case]
        print(f"{case['tier']:9s} {case['name']:30s} " + "; ".join(parts))


if __name__ == "__main__":
    main()
