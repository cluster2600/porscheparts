#!/usr/bin/env python3
"""Issue #755: plan for a finite-element study of the 993 Turbo engine carrier
on measured interfaces. It runs nothing.

The loads and criteria are read from the two evidence files written by
step751_load_cases.py and step752_acceptance_criteria.py, so the plan cannot
drift from them. The file also states what main already holds: many CalculiX
studies on hypothetical geometry with assumed interfaces, none with a
converged stress, and a converged gyroid cell stiffness that is a material-cell
property, not a carrier stress.

No input-deck generator is committed. The first version's generator wrote decks
without nodes or elements; CalculiX 2.21 refused one (see "deck_generator").

Usage, from the repository root:
    python3 parts/993-eng-carrier-0001/source/workstream-20261125/step755_fea_framework.py
    python3 parts/993-eng-carrier-0001/source/workstream-20261125/step755_fea_framework.py --check
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
SCRIPT = Path(__file__).resolve().relative_to(ROOT).as_posix()
EVIDENCE = ROOT / "parts/993-eng-carrier-0001/evidence"
DEFAULT_OUT = EVIDENCE / "fea-framework.json"
LOADS = EVIDENCE / "load-case-derivation.json"
CRITERIA = EVIDENCE / "acceptance-criteria.json"

EXISTING_STUDIES = [
    {
        "study": "V5 and V6f Ti-6Al-4V bionic revisions",
        "where": "parts/993-eng-carrier-0001/source/bionic-20261011/comprehensive-review.md",
        "state": (
            "Both rejected at structural screening. For V5 the combined case on the fine mesh "
            "gave 3.913 mm with fixed eyes and 23.143 mm with assumed 1,000 N/mm eyes: the "
            "assumed mount stiffness moves the answer about six-fold"
        ),
    },
    {
        "study": "C1 and R2 convergence",
        "where": "docs/reports/carrier-convergence-20261022/README.md",
        "state": "Mechanical convergence open; accepted spatial calculations still differ materially",
    },
    {
        "study": "R9 organic study, public projection",
        "where": "parts/993-eng-carrier-0001/media/r9/study-public.json",
        "state": "Peaks rise at K1-K3 from h/2 to h/4 (K2: 670.9 to 1,028.2 MPa); stress_converged false",
    },
    {
        "study": "H7 to H10 native refinements",
        "where": "docs/reports/carrier-h10-native-results-20261107.md",
        "state": (
            "H9 to H10 energy-norm increments 1.70 % (gravity) and 2.01 % (combined) against a "
            "criterion of two successive increments below 1 %; pointwise peaks unresolved and "
            "not admitted as strengths"
        ),
    },
    {
        "study": "Gyroid cell at constant solid fraction",
        "where": "parts/993-eng-carrier-0001/source/design-20261016/constant-fraction-gpu-20261122/README.md",
        "state": (
            "Homogenised cell stiffness converged up to N = 80 under a 2 % condition. A property "
            "of the lattice cell, not a stress in the carrier"
        ),
    },
]


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def build() -> dict:
    loads = load_json(LOADS)
    criteria = load_json(CRITERIA)
    by_name = {lc["name"]: lc for lc in loads["load_cases"]}
    crit = criteria["criteria"]
    static = crit["allowable_static_stress_mpa"]["value"]
    disp = crit["max_displacement_mm"]["value"]
    acceptance = f"stress below {static:g} MPa away from singular points; interface displacement below {disp:g} mm"

    def force_case(name, label):
        lc = by_name[name]
        return {
            "name": f"static_{name}",
            "description": label,
            "loads": [{"type": "force", "axis": lc["axis"], "nominal_n": lc["load_n_nominal"],
                       "range_n": [lc["load_n_min"], lc["load_n_max"]]}],
            "acceptance": acceptance,
        }

    torque = by_name["crank_axis_torque_reaction"]
    cases = [
        force_case("vertical_bad_road", "Vertical, bad road"),
        force_case("longitudinal_braking", "Longitudinal, braking"),
        force_case("lateral_cornering", "Lateral, cornering"),
        force_case("bump_pothole_shock", "Vertical shock"),
        {
            "name": "static_crank_axis_torque",
            "description": "Crank-axis torque reaction (the first-gear drive reaction is not covered; see load-case-derivation.json)",
            "loads": [{"type": "moment", "axis": torque["axis"], "nominal_nm": torque["torque_nm_nominal"],
                       "range_nm": [torque["torque_nm_min"], torque["torque_nm_max"]]}],
            "acceptance": acceptance,
        },
        {
            "name": "combined_envelope",
            "description": (
                "Maxima of the vertical, longitudinal and lateral cases and of the crank-axis "
                "torque applied together. ASSUMPTION: a conservative envelope, not a physical "
                "load combination"
            ),
            "loads": [
                {"type": "force", "axis": "Z", "value_n": by_name["vertical_bad_road"]["load_n_max"]},
                {"type": "force", "axis": "X", "value_n": by_name["longitudinal_braking"]["load_n_max"]},
                {"type": "force", "axis": "Y", "value_n": by_name["lateral_cornering"]["load_n_max"]},
                {"type": "moment", "axis": torque["axis"], "value_nm": torque["torque_nm_max"]},
            ],
            "acceptance": acceptance,
        },
    ]

    preload = loads["end_joint_preload"]
    return {
        "schema": "993-eng-carrier-fea-framework/1",
        "generated_by": SCRIPT,
        "issue": "https://github.com/cluster2600/porscheparts/issues/755",
        "part_id": "993-ENG-CARRIER-0001",
        "part_number": "993 115 021 53",
        "safety_class": "safety_critical",
        "catalogue_status": "concept",
        "status": "proposed_not_run",
        "what_this_is": (
            "A plan for a study on measured interfaces. No analysis was run to produce this "
            "file, and no result in it describes the carrier"
        ),
        "inputs": {
            "load_cases": "parts/993-eng-carrier-0001/evidence/load-case-derivation.json",
            "acceptance_criteria": "parts/993-eng-carrier-0001/evidence/acceptance-criteria.json",
            "material": {
                "name": "steel placeholder, grade not selected",
                "e_mpa": 210000.0,
                "poisson_ratio": 0.3,
                "density_kg_m3": 7850,
                "tag": "ASSUMPTION (handbook values for steel; evidence/material-options.md)",
            },
            "geometry": "none admitted: needs measured interfaces (measurement-blocker.json)",
        },
        "relation_to_main": {
            "summary": (
                "Main holds many CalculiX studies of the carrier, all on hypothetical geometry "
                "with assumed interfaces, supports and loads, and none with a converged stress. "
                "This plan adds no result to them"
            ),
            "studies": EXISTING_STUDIES,
        },
        "analysis_cases": cases,
        "boundary_conditions": {
            "load_path": loads["load_path"],
            "load_introduction": "through the four central M10 attachments of the engine bracket",
            "supports": (
                "the two end interfaces, through the rubber engine mountings; stiffness unknown. "
                "Run as bounding cases (rigid, and stated assumed stiffnesses), since V5 showed a "
                "six-fold change in displacement between them"
            ),
            "end_joint_preload_n": {
                "per_joint": preload["clamp_load_per_joint_n"],
                "joints": preload["joints"]["value"],
                "source": "load-case-derivation.json, end_joint_preload",
            },
            "unknown": [
                "interface coordinates, bores and seating faces (D01-D09)",
                "mounting stiffness and preload",
                "torques of the central M10 and the body-side M8 bolts",
            ],
        },
        "convergence": {
            "status": "to be fixed and committed before the first run",
            "proposed": [
                "at least three refinements, sized from the measured minimum section (the first version's 8, 4 and 2 mm are placeholders)",
                "energy norm: two successive increments below 1 %, the criterion of the H-series studies",
                "stress: below 5 % change between successive refinements at named sites away from sharp re-entrant corners",
            ],
            "rule": (
                "A peak at a sharp re-entrant corner is a singularity, not a stress: it is never "
                "quoted against a criterion (AGENTS.md; docs/AGENT_TOOL_GUIDE.md, section 5)"
            ),
        },
        "solver": {
            "tool": "CalculiX 2.21 ccx and Gmsh, in the repository's cadsim image (docs/AGENT_TOOL_GUIDE.md)",
            "threads": "OMP_NUM_THREADS=1: multithreaded SPOOLES has returned wrong solves",
            "checks_before_results": [
                "reaction forces balance the applied loads",
                "energy consistency across refinements",
                "the mesh and the measured geometry agree within a stated tolerance",
            ],
        },
        "deck_generator": {
            "committed": False,
            "reason": (
                "The first version's step755_fea_generator.py wrote decks with no *NODE or "
                "*ELEMENT cards, loads outside the step, a pressure label applied to node "
                "numbers and two *END STEP cards, and stopped with a KeyError for any torque "
                "case. CalculiX 2.21 in the cadsim image refused a generated deck on 2026-12-03 "
                "('ERROR reading *ELEMENT'). A generator needs the measured geometry to define "
                "its node sets, so none is written yet"
            ),
        },
        "execution": {
            "run": False,
            "blocked_on": [
                "measured interfaces (measurement-blocker.json)",
                "a real load case for a release decision (SAFETY.md section 5); the screening loads suffice for a screening only",
            ],
        },
        "next_steps_when_unblocked": [
            "Commit the convergence criterion and the mount-stiffness bounds",
            "Build the geometry from admitted interfaces; review it against the interface contract",
            "Mesh at three or more refinements and run each case with one solver thread",
            "Check reactions and energy, then compare away-from-singularity stresses and interface displacements with acceptance-criteria.json",
            "Record settings, hashes and numbers; keep solver fields out of Git (AGENTS.md)",
        ],
        "limits": (
            "A plan only. A converged result on measured geometry would still be a screening: "
            "it would not establish strength, fatigue life, fit or safety without tests and a "
            "signed engineering review"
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
