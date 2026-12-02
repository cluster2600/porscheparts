#!/usr/bin/env python3
"""Evidence dossier of the 935 head twin for an independent reviewer (#709).

    review_dossier.py [--root DIR] [--out FILE]

Reads the committed records of the twin and writes params/review-dossier.json:
one row per claim, with

- the claim as the README states it (its phase-ledger rows and sentences
  quoted verbatim) and as the records state it (their own `claims` fields);
- every record file and rule file with its SHA-256, and, for each rule, what
  the records say about when it was committed;
- the records' own verdict and status words, quoted, never re-worded;
- the SHA-256 pins the records hold of other committed files, beside the
  current hash of those files;
- the hypothesis ids the records cite, each checked against hypotheses.json;
- the open blockers the records name;
- `reviewer_verdict: null`, with the allowed values listed and none chosen.

It judges nothing. Every quoted value is read from the record it cites, and
the script stops without writing if a cited file, key or sentence is missing:
a stale row fails instead of carrying a plausible value. Standard library
only; no network, no git.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

TWIN = Path(__file__).resolve().parents[1]
ROOT = TWIN.parents[1]
TWIN_REL = "twins/935-cylinder-head-cad-twin/"
SCHEMA = "935-cad-twin-review-dossier/1"
VERDICTS = ["passed", "failed", "blocked", "unknown"]
CITED_IN_KEPT = 6
FIXED_SOLID_RULE = "params/build-sim-fixed-solid-rule.json"


class DossierError(Exception):
    pass


def t(rel: str) -> str:
    """A path of the twin directory, written relative to the repository root."""
    return TWIN_REL + rel


# ---------------------------------------------------------------------------
# The rows. Each entry names where a value is; none holds a value itself.
#
# A reference "path#selector" reads a JSON value: keys separated by dots,
# [n] for a list index, [*] for every list item, * for every dict value,
# [key=value] for the one list item whose key has that value, ["k.e.y"] for a
# key that holds a dot. README quotes are matched verbatim, line breaks aside.
# ---------------------------------------------------------------------------

PREPARED = t("params/prepared-work.json")
STRESS = t("params/head-stress-screen.json")
STRESS_RULES = [
    {
        "file": t("params/mechanical-load-case.json"),
        "states": [t("params/mechanical-load-case.json#rule")],
        "commitment": [STRESS + "#rules_written_before_results"],
    },
    {
        "file": t("params/head-alloy-properties.json"),
        "states": [t("params/head-alloy-properties.json#rule")],
        "commitment": [STRESS + "#rules_written_before_results"],
    },
    {
        "file": t("params/head-stress-convergence-rule.json"),
        "states": [t("params/head-stress-convergence-rule.json#status")],
        "commitment": [
            t("params/head-stress-convergence-rule.json#written_before_results"),
            STRESS + "#rules_written_before_results",
        ],
    },
]

ROWS = [
    {
        "id": "scan-explained-by-the-cad-body",
        "issue": None,
        "named_in_issue_709": None,
        "ledger": ["v2 body", "Body check by a second tool", "Visual check of the v2 body"],
        "readme": [],
        "records": [
            t("params/v2-loft-s025-summary.json"),
            t("params/scorecard-v2-loft-s025.json"),
            t("params/cloudcompare-v2-body.json"),
            t("params/v2-body-visual-check.json"),
        ],
        "claims": [
            t("params/scorecard-v2-loft-s025.json#limits"),
            t("params/cloudcompare-v2-body.json#claims"),
            t("params/v2-body-visual-check.json#claims"),
        ],
        "says": [
            t("params/scorecard-v2-loft-s025.json#support_threshold_mm"),
            t("params/scorecard-v2-loft-s025.json#scan_to_twin.area_share_within_mm"),
            t("params/scorecard-v2-loft-s025.json#scan_to_twin.p95"),
            t("params/scorecard-v2-loft-s025.json#twin_area_observed_supported_share"),
            t("params/scorecard-v2-loft-s025.json#oracle_check.passed"),
            t("params/cloudcompare-v2-body.json#cloudcompare"),
            t("params/v2-body-visual-check.json#strict_gate_passed"),
            t("params/v2-body-visual-check.json#strict_gate_reason"),
        ],
        "rules": [],
        "blockers": [],
    },
    {
        "id": "specimen-identity",
        "issue": "#692",
        "named_in_issue_709": None,
        "ledger": [],
        "readme": [
            "**Assumed, not confirmed.** On 2026-11-22 the owner decided that the twin works on declared assumptions, to be reviewed by Wolfe Classics.",
            'No published figure describes this specimen; each figure compared so far is marked "same family" or "other head" in the identity record, which also keeps the 3.0–3.5 litre program open and lists eleven questions for the reviewer.',
        ],
        "records": [t("params/specimen-identity.json"), "docs/research/935-identity-scale-20261122.md"],
        "claims": [t("params/specimen-identity.json#claims")],
        "says": [
            t("params/specimen-identity.json#rule"),
            t("params/specimen-identity.json#assumed_identity.statement"),
            t("params/specimen-identity.json#assumed_identity.status"),
            t("params/specimen-identity.json#assumed_identity.uses_not_allowed"),
            t("params/specimen-identity.json#same_head_figures"),
            t("params/specimen-identity.json#candidates[*].verdict"),
        ],
        "rules": [],
        "blockers": [("each", t("params/specimen-identity.json#unresolved"))],
        "questions": t("params/specimen-identity.json#questions_for_reviewer"),
    },
    {
        "id": "scale",
        "issue": "#693",
        "named_in_issue_709": "scale",
        "ledger": ["993 manual cross-check"],
        "readme": [
            "The unit holds within the primary check's ±6%; the guide bore reads half a millimetre large and stays unexplained. This is a check against published values, not a measurement: the twin is not rescaled and #693 stays open.",
        ],
        "records": [
            t("params/scale-check.json"),
            t("params/published-993-comparison.json"),
            "docs/research/935-identity-scale-20261122.md",
        ],
        "claims": [t("params/scale-check.json#claims")],
        "says": [
            t("params/scale-check.json#owner_instruction"),
            t("params/scale-check.json#twin_rescaled"),
            t("params/scale-check.json#checks[*].result"),
            t("params/scale-check.json#verdict"),
            t("params/published-993-comparison.json#verdict"),
        ],
        "rules": [],
        "blockers": [("each", t("params/scale-check.json#what_would_settle_it"))],
    },
    {
        "id": "interfaces",
        "issue": "#694",
        "named_in_issue_709": "interfaces",
        "ledger": [],
        "readme": [
            "**Nothing is measured.** Every value, uncertainty and source is null.",
            "It reports pass, fail or not checkable for each quantity. Today all 170 are not checkable.",
        ],
        "records": [t("params/interface-contract-check.json")],
        "claims": [t("params/interface-contract.json#claims"), t("params/interface-contract-check.json#claims")],
        "says": [
            t("params/interface-contract.json#status"),
            t("params/interface-contract-check.json#independence"),
            t("params/interface-contract-check.json#scale"),
            t("params/interface-contract-check.json#summary.interfaces"),
            t("params/interface-contract-check.json#summary.quantities"),
            t("params/interface-contract-check.json#summary.pass"),
            t("params/interface-contract-check.json#summary.fail"),
            t("params/interface-contract-check.json#summary.not_checkable"),
            t("params/interface-contract-check.json#summary.not_checkable_reasons"),
        ],
        "rules": [
            {
                "file": t("params/interface-contract.json"),
                "states": [
                    t("params/interface-contract.json#rules.threshold"),
                    t("params/interface-contract.json#rules.verdict"),
                ],
                "commitment": [],
            }
        ],
        "blockers": [
            ("each", t("params/interface-contract.json#preconditions")),
            ("each", t("params/interface-contract.json#blocker_codes")),
        ],
    },
    {
        "id": "whole-body-brep",
        "issue": "#695",
        "named_in_issue_709": None,
        "ledger": ["Whole-body B-rep (#695)", "T2 B-rep v0"],
        "readme": [],
        "records": [t("params/brep-body.json")],
        "claims": [t("params/brep-body.json#limits")],
        "says": [
            t("params/brep-body.json#verdict.attempt"),
            t("params/brep-body.json#verdict.accepted"),
            t("params/brep-body.json#verdict.failed_items"),
            t("params/brep-body.json#verdict.not_executed_items"),
            t("params/brep-acceptance.json#outcome"),
        ],
        "rules": [
            {
                "file": t("params/brep-acceptance.json"),
                "states": [t("params/brep-acceptance.json#outcome")],
                "commitment": [
                    t("params/brep-acceptance.json#declared_before_any_result"),
                    t("params/brep-body.json#acceptance"),
                ],
                "commit": t("params/brep-body.json#acceptance.commit"),
            }
        ],
        "blockers": [
            ("each", t("params/brep-body.json#verdict.failed_items")),
            ("each", t("params/brep-body.json#verdict.not_executed_items")),
        ],
    },
    {
        "id": "machined-features",
        "issue": "#696",
        "named_in_issue_709": None,
        "ledger": ["Feature fit", "Feature check", "Feature re-fit (#696)"],
        "readme": [],
        "records": [
            t("params/feature-rois.json"),
            t("params/feature-fits.json"),
            t("params/feature-check.json"),
            t("params/feature-refits.json"),
            t("params/feature-check-refit.json"),
            t("params/feature-confirmation.json"),
        ],
        "claims": [t("params/feature-confirmation.json#claims")],
        "says": [
            t("params/feature-confirmation.json#acceptance"),
            t("params/feature-confirmation.json#features"),
            t("params/feature-confirmation.json#confirmed"),
            t("params/feature-confirmation.json#confirmed_by_first_check"),
            t("params/feature-confirmation.json#confirmed_by_declared_refit"),
        ],
        "rules": [
            {
                "file": t("params/feature-refit-declaration.json"),
                "states": [t("params/feature-refit-declaration.json#reasons_if_not_confirmed")],
                "commitment": [
                    t("params/feature-refit-declaration.json#declared_before_check"),
                    t("params/feature-check.json#acceptance.fixed_before_first_run"),
                ],
            }
        ],
        "blockers": [("each", t("params/feature-confirmation.json#need_a_contributed_measurement"))],
    },
    {
        "id": "hidden-geometry",
        "issue": "#697",
        "named_in_issue_709": "hidden geometry",
        "ledger": [],
        "readme": [
            "H01, H04, H07 and H08 were searched for and nothing describes this head",
            "No evidence was admitted, so the 18.1% stands.",
            "Where the scanner saw nothing it reproduces the winding-number closure, not the part; 18% of its area is such closure.",
        ],
        "records": [t("params/inferred-share.json"), "docs/research/935-valves-ports-20261122.md"],
        "claims": [t("params/inferred-share.json#claims")],
        "says": [
            t("params/inferred-share.json#inferred_share_of_body_area"),
            t("params/inferred-share.json#by_region.*.what"),
            t("params/inferred-share.json#by_region.*.share_of_body_area"),
        ],
        "register_entries_with_key_prefix": "searched_on_",
        "rules": [
            {
                "file": t("hypotheses.json"),
                "states": [t("hypotheses.json#rule"), t("hypotheses.json#owner_decision")],
                "commitment": [],
            }
        ],
        "blockers": [("register_retire_with", "searched_on_")],
    },
    {
        "id": "valves-seats-guides",
        "issue": "#698",
        "named_in_issue_709": None,
        "ledger": ["Valves, seats, guides; declared port domain"],
        "readme": [],
        "records": [
            t("params/valve-seat-guide-case.json"),
            t("params/valve-seat-guide.json"),
            "docs/research/935-valves-ports-20261122.md",
        ],
        "claims": [t("params/valve-seat-guide.json#claims")],
        "says": [
            t("params/valve-seat-guide-case.json#rule"),
            t("params/valve-seat-guide.json#checks.bodies_consistent"),
            t("params/valve-seat-guide.json#checks.contact_bands_inside_fitted_windows"),
        ],
        "rules": [],
        "blockers": [("one", t("params/valve-train-parameters.json#blockers.698"))],
    },
    {
        "id": "valve-train",
        "issue": "#699",
        "named_in_issue_709": "valve train",
        "ledger": ["Fatigue, valve-train dynamics, drawing"],
        "readme": [
            "The [parameter set](params/valve-train-parameters.json) of this head has every entry null, each with its blocker: #698 and a contributed measurement under decision 0019.",
        ],
        "records": [
            t("params/dynamics-witness-rotating-cam.json"),
            t("params/dynamics-witness-attempt-2.json"),
            t("params/dynamics-witness.json"),
            t("params/valve-train-parameters.json"),
            {"file": PREPARED, "cite_within": "parts[id=valve-train]"},
        ],
        "claims": [t("params/dynamics-witness.json#scope"), t("params/valve-train-parameters.json#scope")],
        "says": [
            t("params/dynamics-witness-rotating-cam.json#passed"),
            t("params/dynamics-witness.json#passed"),
            PREPARED + "#parts[id=valve-train].state",
            PREPARED + "#parts[id=valve-train].runnable_today",
        ],
        "rules": [
            {
                "file": t("params/dynamics-witness-acceptance.json"),
                "states": [t("params/dynamics-witness-acceptance.json#scope")],
                "commitment": [
                    t("params/dynamics-witness-acceptance.json#written"),
                    t("params/dynamics-witness-attempt-2.json#written"),
                ],
            }
        ],
        "blockers": [
            ("each", t("params/valve-train-parameters.json#blockers")),
            ("each", PREPARED + "#parts[id=valve-train].missing"),
        ],
    },
    {
        "id": "port-flow",
        "issue": "#700",
        "named_in_issue_709": None,
        "ledger": ["Port CFD", "Valves, seats, guides; declared port domain"],
        "readme": ["**The port CFD stops at gate 2.**"],
        "records": [
            t("params/port-fit.json"),
            t("params/port-cfd-audit.json"),
            t("params/port-domain.json"),
            t("params/port-cfd.json"),
            {"file": PREPARED, "cite_within": "parts[id=port-flow]"},
        ],
        "claims": [t("params/port-domain.json#claims"), t("params/port-cfd.json#claims")],
        "says": [
            t("params/port-cfd.json#rule"),
            t("params/port-cfd-audit.json#verdict"),
            t("params/port-cfd.json#audits.*.verdict"),
            t("params/port-cfd.json#stopped_at"),
            PREPARED + "#parts[id=port-flow].state",
            PREPARED + "#parts[id=port-flow].runnable_today",
        ],
        "rules": [],
        "blockers": [("each", PREPARED + "#parts[id=port-flow].missing")],
    },
    {
        "id": "heat-paths",
        "issue": "#701",
        "named_in_issue_709": None,
        "ledger": ["Heat paths in the assembly"],
        "readme": [
            "its peak does not converge on the thin alloy edge at the inlet valve rim.",
        ],
        "records": [t("params/assembly-heat-paths-case.json"), t("params/assembly-heat-paths.json")],
        "claims": [t("params/assembly-heat-paths.json#claims")],
        "says": [
            t("params/assembly-heat-paths-case.json#rule"),
            t("params/assembly-heat-paths-case.json#joints.status"),
            t("params/assembly-heat-paths.json#ranking_variant"),
            t("params/assembly-heat-paths.json#ranking_by_peak_alloy_temperature[*].id"),
            t("params/assembly-heat-paths.json#ranking_by_peak_alloy_temperature[*].peak_C.alloy"),
            t("params/assembly-heat-paths.json#mesh_comparison.finer_surface.difference_from_base_C"),
            t("params/assembly-heat-paths.json#mesh_comparison.finer_surface.peak_moved_mm"),
        ],
        "rules": [],
        "blockers": [],
    },
    {
        "id": "thermal-correlation",
        "issue": "#702",
        "named_in_issue_709": "thermal correlation",
        "ledger": ["Correlation with a published operating point"],
        "readme": [
            "The thermal case is a declared hypothesis set. Its only correlation is with an aircraft engine's predicted operating point, through H20, and it is partial: military power falls within the tolerance, take-off 36.5 °C below.",
        ],
        "records": [t("params/thermal-correlation.json"), "docs/research/935-thermal-operating-point-20261122.md"],
        "claims": [t("params/thermal-correlation.json#claims")],
        "says": [
            t("params/thermal-correlation.json#verdict"),
            t("params/thermal-correlation.json#label"),
            t("params/thermal-correlation.json#reproduction_gate.passed"),
            t("params/thermal-correlation.json#comparisons[*].row"),
            t("params/thermal-correlation.json#comparisons[*].role"),
            t("params/thermal-correlation.json#comparisons[*].residual_C"),
            t("params/thermal-correlation.json#comparisons[*].within_tolerance"),
            t("params/thermal-correlation.json#hypotheses_after"),
            t("params/thermal-correlation-contract.json#never_label"),
        ],
        "rules": [
            {
                "file": t("params/thermal-correlation-contract.json"),
                "states": [t("params/thermal-correlation-contract.json#verdict")],
                "commitment": [
                    t("params/thermal-correlation-contract.json#rule"),
                    t("params/thermal-correlation.json#contract"),
                ],
                "commit": t("params/thermal-correlation.json#contract.committed_before_any_solve_in"),
            }
        ],
        "blockers": [],
    },
    {
        "id": "stress",
        "issue": "#703",
        "named_in_issue_709": "stress",
        "ledger": ["Stress, fatigue screen, alloy pick (#703 to #705)"],
        "readme": [
            "**This is a linear elastic screen under declared hypotheses, not a qualification.**",
            "Of the 24 readings (3 cold, 3 hot for each of 7 candidates), 2 are converged, 10 not converged and 12 diverging. **No hot reading converged.**",
        ],
        "records": [STRESS],
        "claims": [STRESS + "#claims"],
        "says": [
            STRESS + "#status_count",
            STRESS + "#cases.*[*].status",
            STRESS + "#zones_match_the_meshed_spheres",
            STRESS + "#support",
            STRESS + "#guide_press_fit.interference",
        ],
        "rules": STRESS_RULES,
        "blockers": [
            ("one", PREPARED + "#parts[id=fatigue].missing[retires=H24]"),
            ("one", STRESS + "#guide_press_fit.blocker"),
        ],
    },
    {
        "id": "fatigue",
        "issue": "#704",
        "named_in_issue_709": "fatigue",
        "ledger": ["Stress, fatigue screen, alloy pick (#703 to #705)", "Fatigue, valve-train dynamics, drawing"],
        "readme": ["**Fatigue (#704) is computable for the two AlSi10Mg conditions only.**"],
        "records": [STRESS, {"file": PREPARED, "cite_within": "parts[id=fatigue]"}],
        "claims": [STRESS + "#claims"],
        "says": [
            STRESS + "#candidates.*.fatigue[*].status",
            STRESS + "#candidates.*.fatigue[*].goodman_factor",
            STRESS + "#candidates.*.fatigue[*].bound",
            STRESS + "#candidates.*.fatigue[*].why_not_computed",
            PREPARED + "#parts[id=fatigue].state",
            PREPARED + "#parts[id=fatigue].runnable_today",
        ],
        "rules": STRESS_RULES,
        "blockers": [("each", PREPARED + "#parts[id=fatigue].missing")],
    },
    {
        "id": "alloy-pick",
        "issue": "#705",
        "named_in_issue_709": None,
        "ledger": [
            "Alloy candidates and machine survey",
            "Alloy ranking, bare head",
            "Alloy ranking, assembly",
            "Strength beside temperature",
            "Stress, fatigue screen, alloy pick (#703 to #705)",
        ],
        "readme": [
            "the owner accepted the larger Eplus3D EP-M300. Nothing is selected.",
            "**The pick is `alsi10mg-stress-relieved`, and it does not survive the screened temperature:**",
        ],
        "records": [
            t("params/alloy-candidates.json"),
            t("params/lpbf-machine-survey.json"),
            t("params/thermal-literature-bounds.json"),
            t("params/alloy-thermal.json"),
            t("params/assembly-case.json"),
            t("params/assembly-thermal.json"),
            t("params/alloy-strength.json"),
            t("params/alloy-tradeoff.json"),
            STRESS,
        ],
        "claims": [
            t("params/lpbf-machine-survey.json#claims"),
            t("params/assembly-thermal.json#claims"),
            t("params/alloy-tradeoff.json#claims"),
        ],
        "says": [
            t("params/head-alloy-properties.json#accepted_machine"),
            STRESS + "#ranking.tier_A",
            STRESS + "#ranking.tier_B",
            STRESS + "#ranking.excluded",
            STRESS + "#ranking.pick",
            STRESS + "#ranking.verdict",
            STRESS + "#ranking.what_the_pick_is",
        ],
        "rules": [
            {
                "file": t("params/alloy-compromise-rule.json"),
                "states": [
                    t("params/alloy-compromise-rule.json#rule"),
                    t("params/alloy-compromise-rule.json#what_the_pick_is"),
                ],
                "commitment": [
                    t("params/alloy-compromise-rule.json#written_before_results"),
                    STRESS + "#rules_written_before_results",
                ],
            }
        ],
        "blockers": [
            ("readme", "no process card of that machine (parameters, heat treatment, coupon data) has been opened, so #705 stays open on the card and on the owner's decision."),
        ],
    },
    {
        "id": "build",
        "issue": "#706",
        "named_in_issue_709": "build",
        "ledger": [
            "AM screen",
            "Print body",
            "Print-body orientations",
            "Print-body layer screen",
            "Build simulation witness",
            "Build screen",
            "Support layout",
            "Melt-pool check",
        ],
        "readme": ["**On one fixed solid the worst corner stays put, and its value still rises**"],
        "records": [
            t("params/print-body.json"),
            t("params/print-body-layer-screen.json"),
            t("params/am-build-witness.json"),
            ("glob", t("params/build-sim*.json")),
            t("params/support-design.json"),
            t("params/support-build-processor-witness.json"),
            t("params/support-build-processor.json"),
            t("params/melt-pool-check.json"),
        ],
        "claims": [
            t("params/print-body.json#claims"),
            t("params/build-sim.json#claims"),
            t("params/build-sim-dolfinx.json#claims"),
            t("params/support-build-processor.json#scope"),
        ],
        "says": [
            t("params/print-body-layer-screen.json#report.verdict"),
            t("params/build-sim.json#witnesses_passed"),
            t("params/build-sim-dolfinx.json#comparison_with_calculix.passed"),
            ("harvest", t("params/build-sim*.json"), "verdict"),
            t("params/melt-pool-check.json#passed"),
        ],
        "rules": [
            {
                "file": t("params/build-sim-dolfinx-acceptance.json"),
                "states": [],
                "commitment": [t("params/build-sim-dolfinx-acceptance.json#written")],
            },
            {
                "file": t("params/build-sim-convergence-rule.json"),
                "states": [
                    t("params/build-sim-convergence-rule.json#rule"),
                    t("params/build-sim-convergence-rule.json#what_a_settled_row_means"),
                ],
                "commitment": [t("params/build-sim-convergence-rule.json#written")],
            },
            {
                "file": t(FIXED_SOLID_RULE),
                "optional": True,
                "states": [
                    t(FIXED_SOLID_RULE + "#rule"),
                    t(FIXED_SOLID_RULE + "#what_a_settled_row_means"),
                ],
                "commitment": [t(FIXED_SOLID_RULE + "#written")],
            },
            {
                "file": t("params/support-build-processor-plan.json"),
                "states": [t("params/support-build-processor-plan.json#parameters.status")],
                "commitment": [t("params/support-build-processor-plan.json#written")],
            },
        ],
        "blockers": [
            ("fixed_solid", None),
            ("false_gates", t("params/build-sim.json#gates")),
            ("false_gates", t("params/support-design.json#gates")),
            ("false_gates", t("params/support-build-processor.json#gates")),
            ("false_gates", t("params/print-body-layer-screen.json#report.gates")),
        ],
    },
    {
        "id": "simready-asset",
        "issue": "#707",
        "named_in_issue_709": None,
        "ledger": ["T4 USD", "USD and 3MF from CAD", "SimReady tools", "Asset package", "SimReady profiles and RTX (#707)"],
        "readme": ["A validator pass, OpenUSD or NVIDIA, shows a well-formed stage only."],
        "records": [
            t("params/simready-asset.json"),
            t("params/simready-validate-asset-usda.json"),
            t("params/simready-validate-asset-usdz.json"),
            t("params/simready-conformance-gpu.json"),
        ],
        "claims": [
            t("params/simready-asset.json#claims"),
            t("params/simready-validate-asset-usda.json#claims"),
            t("params/simready-conformance-gpu.json#claims"),
        ],
        "says": [
            t("params/simready-validate-asset-usda.json#status"),
            t("params/simready-validate-asset-usdz.json#status"),
            t("params/simready-conformance-gpu.json#profile_conformance.summary"),
            t("params/simready-conformance-gpu.json#inherited_warnings.cleared"),
        ],
        "rules": [],
        "blockers": [],
    },
    {
        "id": "reference-sheet",
        "issue": "#708",
        "named_in_issue_709": None,
        "ledger": ["Fatigue, valve-train dynamics, drawing"],
        "readme": [],
        "records": [
            t("params/drawing-witness.json"),
            t("params/reference-sheet.json"),
            {"file": PREPARED, "cite_within": "parts[id=drawing]"},
        ],
        "claims": [t("params/drawing-witness.json#scope"), t("params/reference-sheet.json#claims")],
        "says": [
            t("params/drawing-witness.json#passed"),
            t("params/drawing-witness.json#not_checked"),
            t("params/reference-sheet.json#passed"),
            PREPARED + "#parts[id=drawing].state",
            PREPARED + "#parts[id=drawing].runnable_today",
        ],
        "rules": [],
        "blockers": [("each", PREPARED + "#parts[id=drawing].missing")],
    },
]

WHAT_THIS_IS = (
    "The evidence dossier of the 935 head twin for an independent reviewer (#709): one row per claim with its "
    "receipts, hashes, remaining hypotheses and open blockers, each read from the committed record it cites. "
    "It holds no verdict: every reviewer_verdict is null until the reviewer fills it."
)
NOT_A_RELEASE = (
    "Acceptance as a functional twin is not a manufacturing or engine-use release. Engine use and metal "
    "manufacture stay prohibited unless a documented professional review and an approved validation plan say "
    "otherwise (AGENTS.md, docs/SAFETY.md)."
)
HOW_TO_REVIEW = (
    "For each row the reviewer sets reviewer_verdict to one of verdict_values and writes reviewer_note, naming "
    "the hypotheses that remain. Model output never inspects itself: the rows list what the records say; they "
    "are not evidence that the records are right."
)


# ---------------------------------------------------------------------------
# Reading
# ---------------------------------------------------------------------------


class Reader:
    def __init__(self, root: Path):
        self.root = root
        self._bytes: dict[str, bytes] = {}
        self._json: dict[str, object] = {}

    def exists(self, rel: str) -> bool:
        return (self.root / rel).is_file()

    def data(self, rel: str) -> bytes:
        if rel not in self._bytes:
            path = self.root / rel
            if not path.is_file():
                raise DossierError(f"missing file: {rel}")
            self._bytes[rel] = path.read_bytes()
        return self._bytes[rel]

    def sha256(self, rel: str) -> str:
        return hashlib.sha256(self.data(rel)).hexdigest()

    def text(self, rel: str) -> str:
        return self.data(rel).decode("utf-8")

    def json(self, rel: str):
        if rel not in self._json:
            try:
                self._json[rel] = json.loads(self.data(rel))
            except json.JSONDecodeError as exc:
                raise DossierError(f"{rel}: not JSON ({exc})") from None
        return self._json[rel]

    def glob(self, pattern: str) -> list[str]:
        found = sorted(p.relative_to(self.root).as_posix() for p in self.root.glob(pattern) if p.is_file())
        if not found:
            raise DossierError(f"no file matches {pattern}")
        return found


TOKEN = re.compile(r'\["((?:[^"\\]|\\.)*)"\]|\[([^\]]*)\]|([^.\[\]]+)|(\.)')
SIMPLE_KEY = re.compile(r"[A-Za-z0-9_:\- ]+")


def parse_selector(selector: str) -> list[tuple[str, object]]:
    tokens, pos = [], 0
    while pos < len(selector):
        m = TOKEN.match(selector, pos)
        if m is None:
            raise DossierError(f"bad selector {selector!r} at {pos}")
        quoted, bracket, name, _dot = m.groups()
        if quoted is not None:
            tokens.append(("key", json.loads(f'"{quoted}"')))
        elif bracket is not None:
            if bracket == "*":
                tokens.append(("each", None))
            elif bracket.isdigit():
                tokens.append(("index", int(bracket)))
            elif "=" in bracket:
                tokens.append(("where", tuple(bracket.split("=", 1))))
            else:
                raise DossierError(f"bad selector {selector!r}: [{bracket}]")
        elif name is not None:
            tokens.append(("all", None) if name == "*" else ("key", name))
        pos = m.end()
    return tokens


def apply(value, tokens, where: str):
    if not tokens:
        return value
    (kind, arg), rest = tokens[0], tokens[1:]
    if kind == "key":
        if not isinstance(value, dict) or arg not in value:
            raise DossierError(f"{where}: no key {arg!r}")
        return apply(value[arg], rest, where)
    if kind == "all":
        if not isinstance(value, dict):
            raise DossierError(f"{where}: * needs an object")
        return {k: apply(v, rest, where) for k, v in value.items()}
    if not isinstance(value, list):
        raise DossierError(f"{where}: [] needs a list")
    if kind == "index":
        if arg >= len(value):
            raise DossierError(f"{where}: index {arg} beyond {len(value)} items")
        return apply(value[arg], rest, where)
    if kind == "each":
        return [apply(v, rest, where) for v in value]
    key, wanted = arg
    hits = [v for v in value if isinstance(v, dict) and str(v.get(key)) == wanted]
    if len(hits) != 1:
        raise DossierError(f"{where}: {len(hits)} items with {key}={wanted}, expected one")
    return apply(hits[0], rest, where)


def quote(reader: Reader, ref: str) -> dict:
    path, _, selector = ref.partition("#")
    if not selector:
        raise DossierError(f"reference without a selector: {ref}")
    return {"source": ref, "value": apply(reader.json(path), parse_selector(selector), ref)}


def key_selector(prefix: str, key: str) -> str:
    if SIMPLE_KEY.fullmatch(key) and key != "*":
        return f"{prefix}.{key}" if prefix else key
    return f"{prefix}[{json.dumps(key)}]"


def walk(value, selector=""):
    """Yield (selector, key or None, value) for every node, keys in file order."""
    yield selector, None, value
    if isinstance(value, dict):
        for k, v in value.items():
            sub = key_selector(selector, k)
            yield sub, k, v
            for item in walk(v, sub):
                if item[0] != sub:
                    yield item
    elif isinstance(value, list):
        for i, v in enumerate(value):
            yield from walk(v, f"{selector}[{i}]")


def harvest(reader: Reader, pattern: str, key: str) -> list[dict]:
    out = []
    for path in reader.glob(pattern):
        for selector, k, v in walk(reader.json(path)):
            if k == key:
                out.append({"source": f"{path}#{selector}", "value": v})
    return out


# ---------------------------------------------------------------------------
# README
# ---------------------------------------------------------------------------


def readme_status_line(text: str) -> str:
    lines, started = [], False
    for line in text.split("\n"):
        if line.startswith(">"):
            started = True
            lines.append(line[1:].strip())
        elif started:
            break
    if not lines:
        raise DossierError("README has no status block")
    return " ".join(lines)


def readme_ledger(text: str) -> dict[str, dict]:
    start = text.find("\n## Phase ledger")
    if start < 0:
        raise DossierError("README has no phase ledger")
    end = text.find("\n## ", start + 1)
    table = [line for line in text[start:end].split("\n") if line.startswith("|")]
    header = [c.strip() for c in table[0].strip().strip("|").split(" | ")]
    rows = {}
    for line in table[2:]:
        cells = [c.strip() for c in line.strip().strip("|").split(" | ")]
        if len(cells) != len(header):
            raise DossierError(f"ledger row with {len(cells)} cells: {line[:60]}")
        row = dict(zip(header, cells))
        rows[row["Phase"]] = row
    return rows


def readme_quote(text: str, sentence: str) -> dict:
    pattern = r"\s+".join(re.escape(word) for word in sentence.split())
    hits = list(re.finditer(pattern, text))
    if len(hits) != 1:
        raise DossierError(f"README holds {len(hits)} copies of: {sentence[:70]}")
    heading = ""
    for line in text[: hits[0].start()].split("\n"):
        if line.startswith("#"):
            heading = line.lstrip("#").strip()
    return {"section": heading, "text": sentence}


# ---------------------------------------------------------------------------
# Hypotheses, pins, blockers
# ---------------------------------------------------------------------------

HYP_ONE = re.compile(r"(?<![A-Za-z0-9])H(\d{2})(?![0-9])((?:-[a-z][a-z0-9]*)*)")
HYP_RANGE = re.compile(r"(?<![A-Za-z0-9])H(\d{2}) to H(\d{2})(?![0-9])")


def mentions(text: str):
    """Yield (number, as_written) for every hypothesis id a text names, ranges expanded."""
    for m in HYP_RANGE.finditer(text):
        lo, hi = int(m.group(1)), int(m.group(2))
        for n in range(lo + 1, hi):
            yield n, m.group(0)
    for m in HYP_ONE.finditer(text):
        yield int(m.group(1)), m.group(0)


def text_nodes(reader: Reader, path: str, within: str | None = None):
    """(source, text) for every key and string of a JSON record (or of its part `within`), or every line of a text record."""
    if path.endswith(".json"):
        doc = reader.json(path)
        if within:
            doc = apply(doc, parse_selector(within), f"{path}#{within}")
        for selector, key, value in walk(doc, within or ""):
            if key is not None:
                yield f"{path}#{selector} (key)", key
            if isinstance(value, str):
                yield f"{path}#{selector}", value
    else:
        for number, line in enumerate(reader.text(path).split("\n"), 1):
            yield f"{path}#L{number}", line


class Register:
    def __init__(self, reader: Reader, rel: str):
        self.rel = rel
        doc = reader.json(rel)
        self.items = {item["id"]: item for item in doc["items"]}
        self.by_number = {}
        for hid in self.items:
            number = int(hid[1:3])
            if number in self.by_number:
                raise DossierError(f"two register entries numbered H{number:02d}")
            self.by_number[number] = hid

    def cited(self, reader: Reader, files: list[str], within: dict[str, str]):
        """Citations of register ids in the files, and back-references of the register to the files."""
        cites, strays = {}, []
        for path in files:
            if path == self.rel:
                continue
            for source, text in text_nodes(reader, path, within.get(path)):
                for number, written in mentions(text):
                    hid = self.by_number.get(number)
                    named = "-" in written and " to " not in written
                    if hid is None or (named and written != hid):
                        strays.append({"source": source, "as": written})
                        continue
                    cites.setdefault(hid, []).append({"source": source, "as": written})
        twin_forms = {}
        for path in files:
            if path.startswith(TWIN_REL) and path != self.rel:
                twin_forms[path] = (path, path[len(TWIN_REL):])
        for hid, item in self.items.items():
            for selector, _key, value in walk(item):
                if not isinstance(value, str):
                    continue
                for path, forms in twin_forms.items():
                    if any(form in value for form in forms):
                        cites.setdefault(hid, []).append(
                            {"source": f"{self.rel}#items[id={hid}].{selector}", "as": f"names {path}"}
                        )
        return cites, strays

    def entry(self, hid: str, cites: list[dict]) -> dict:
        unique = []
        for c in cites:
            if c not in unique:
                unique.append(c)
        item = self.items[hid]
        return {
            "id": hid,
            "register_status": item["status"],
            "retire_with": item["retire_with"],
            "citations": len(unique),
            "cited_in": unique[:CITED_IN_KEPT],
        }


HEX64 = re.compile(r"[0-9a-f]{64}")


def resolve(reader: Reader, record: str, name: str) -> str | None:
    if not isinstance(name, str) or "/" not in name and not name.endswith((".json", ".md", ".py")):
        return None
    base = record.rsplit("/", 1)[0]
    for candidate in (name, TWIN_REL + name, f"{base}/{name}"):
        candidate = candidate.lstrip("/")
        if ".." in candidate.split("/") or candidate.startswith("work/"):
            continue
        if reader.exists(candidate):
            return candidate
    return None


def pins(reader: Reader, record: str) -> list[dict]:
    """SHA-256 values a JSON record holds of other committed files, beside their current hash."""
    out = []
    if not record.endswith(".json"):
        return out
    for selector, _key, node in walk(reader.json(record)):
        if not isinstance(node, dict):
            continue
        for k, v in node.items():
            if not (isinstance(v, str) and HEX64.fullmatch(v)):
                continue
            target = resolve(reader, record, k)
            if target is None and k == "sha256":
                target = next((resolve(reader, record, node[s]) for s in ("file", "record", "path", "params")
                               if isinstance(node.get(s), str) and resolve(reader, record, node[s])), None)
            if target is None and k.endswith("_sha256"):
                stem = k[: -len("_sha256")]
                target = next((resolve(reader, record, node[s]) for s in (stem, stem + "_file", stem + "_record", stem + "_path")
                               if isinstance(node.get(s), str) and resolve(reader, record, node[s])), None)
            if target is None:
                continue
            current = reader.sha256(target)
            out.append({
                "in": f"{record}#{key_selector(selector, k)}",
                "file": target,
                "recorded_sha256": v,
                "current_sha256": current,
                "matches": v == current,
            })
    return out


def blockers(reader: Reader, register: Register, spec, readme: str) -> list[dict]:
    out = []
    for kind, ref in spec:
        if kind == "one":
            q = quote(reader, ref)
            out.append({"source": q["source"], "named": q["value"]})
        elif kind == "each":
            q = quote(reader, ref)
            items = q["value"].items() if isinstance(q["value"], dict) else enumerate(q["value"])
            for k, v in items:
                sub = key_selector(ref, k) if isinstance(k, str) else f"{ref}[{k}]"
                out.append({"source": sub, "named": v})
        elif kind == "false_gates":
            q = quote(reader, ref)
            for gate, value in q["value"].items():
                if value is False:
                    out.append({"source": key_selector(ref, gate), "named": gate, "value": False})
        elif kind == "register_retire_with":
            for hid, item in register.items.items():
                if any(k.startswith(ref) for k in item):
                    out.append({"source": f"{register.rel}#items[id={hid}].retire_with", "named": item["retire_with"]})
        elif kind == "readme":
            found = readme_quote(readme, ref)
            out.append({"source": f"{TWIN_REL}README.md, section: {found['section']}", "named": ref})
        elif kind == "fixed_solid":
            rule = t(FIXED_SOLID_RULE)
            if not reader.exists(rule):
                out.append({
                    "source": f"{rule} is absent from this tree",
                    "named": "#706 fixed-solid series pending",
                })
            else:
                # each row of the rule must be held by a build record (not a rule) with a verdict that is not null
                recorded = {}
                for path in reader.glob(t("params/build-sim*.json")):
                    if path.endswith(("-rule.json", "-acceptance.json")):
                        continue
                    for selector, key, value in walk(reader.json(path)):
                        if key is not None and isinstance(value, dict) and "verdict" in value:
                            recorded.setdefault(key, (f"{path}#{selector}", value))
                for row in reader.json(rule).get("rows", {}):
                    if row not in recorded:
                        out.append({
                            "source": key_selector(f"{rule}#rows", row),
                            "named": f"#706 fixed-solid row {row}: no build record holds its verdict yet",
                        })
                        continue
                    source, value = recorded[row]
                    if value["verdict"] is None:
                        missing = value.get("missing") or []
                        flat = " ".join(readme.split())
                        # "rerun" only where the README says that level failed; otherwise the level is pending
                        words = [f"{level} rerun pending" if f"{level} failed" in flat else f"{level} pending"
                                 for level in missing]
                        out.append({
                            "source": source,
                            "named": "; ".join(words) or f"#706 fixed-solid row {row}: verdict null",
                            "record_value": {"verdict": None, "missing": missing},
                        })
        else:
            raise DossierError(f"unknown blocker kind {kind}")
    return out


# ---------------------------------------------------------------------------
# Rows
# ---------------------------------------------------------------------------

COMMIT_IN_TEXT = re.compile(r"\bcommit ([0-9a-f]{7,40})\b")


def rule_entry(reader: Reader, spec: dict) -> dict | None:
    if spec.get("optional") and not reader.exists(spec["file"]):
        return None
    commitment = [quote(reader, ref) for ref in spec["commitment"]]
    commit = None
    if spec.get("commit"):
        commit = quote(reader, spec["commit"])["value"]
    else:
        for q in commitment:
            m = COMMIT_IN_TEXT.search(json.dumps(q["value"], ensure_ascii=False))
            if m:
                commit = m.group(1)
                break
    entry = {
        "file": spec["file"],
        "sha256": reader.sha256(spec["file"]),
        "states": [quote(reader, ref) for ref in spec["states"]],
        "committed_before_the_result": commitment or None,
        "commit_named_by_the_records": commit,
    }
    if not commitment:
        entry["why_null"] = "the records do not say when this file was committed"
    if commit is None:
        entry["why_no_commit"] = "the records name no commit for this file"
    return entry


def build_row(reader: Reader, register: Register, readme: str, ledger: dict, spec: dict) -> dict:
    records, within = [], {}
    for item in spec["records"]:
        if isinstance(item, tuple):
            rule_files = {r["file"] for r in spec["rules"]}
            records.extend(p for p in reader.glob(item[1]) if p not in rule_files and p not in records)
        elif isinstance(item, dict):
            records.append(item["file"])
            within[item["file"]] = item["cite_within"]
        elif item not in records:
            records.append(item)
    rules = [r for r in (rule_entry(reader, s) for s in spec["rules"]) if r is not None]
    says = []
    for item in spec["says"]:
        if isinstance(item, tuple):
            says.extend(harvest(reader, item[1], item[2]))
        else:
            says.append(quote(reader, item))
    prefix = spec.get("register_entries_with_key_prefix")
    if prefix:
        for hid, entry in register.items.items():
            for key in entry:
                if key.startswith(prefix):
                    says.append({"source": f"{register.rel}#items[id={hid}].status", "value": entry["status"]})
                    says.append({"source": f"{register.rel}#items[id={hid}].{key}.what", "value": entry[key]["what"]})
    missing = [phase for phase in spec["ledger"] if phase not in ledger]
    if missing:
        raise DossierError(f"{spec['id']}: no ledger row {missing}")
    files = records + [r["file"] for r in rules]
    cites, strays = register.cited(reader, files, within)
    if prefix:
        for hid, entry in register.items.items():
            if any(key.startswith(prefix) for key in entry):
                cites.setdefault(hid, []).append({"source": f"{register.rel}#items[id={hid}]", "as": f"has {prefix}*"})
    row = {
        "id": spec["id"],
        "issue": spec["issue"],
        "named_in_issue_709": spec["named_in_issue_709"],
        "claim": {
            "readme_ledger": [
                {"phase": phase, "check": ledger[phase]["Check"], "state": ledger[phase]["State"]}
                for phase in spec["ledger"]
            ],
            "readme_text": [readme_quote(readme, sentence) for sentence in spec["readme"]],
            "records": [quote(reader, ref) for ref in spec["claims"]],
        },
        "records": [
            {"file": path, "sha256": reader.sha256(path), **({"hypotheses_read_within": within[path]} if path in within else {})}
            for path in records
        ],
        "rules": rules,
        "record_says": says,
        "pins_held_by_the_records": [p for path in files for p in pins(reader, path)],
        "hypotheses": [register.entry(hid, cites[hid]) for hid in sorted(cites)],
        "hypothesis_names_not_in_register": strays,
        "open_blockers": blockers(reader, register, spec["blockers"], readme),
    }
    if not rules:
        row["rules_note"] = "the records of this row name no rule file fixed before the result"
    if spec.get("questions"):
        row["questions_for_the_reviewer"] = quote(reader, spec["questions"])
    row["reviewer_verdict"] = None
    row["reviewer_verdict_allowed"] = list(VERDICTS)
    row["reviewer_note"] = None
    return row


def build(root: Path = ROOT) -> dict:
    reader = Reader(root)
    readme_rel, register_rel = t("README.md"), t("hypotheses.json")
    readme = reader.text(readme_rel)
    ledger = readme_ledger(readme)
    register = Register(reader, register_rel)
    ids = [row["id"] for row in ROWS]
    if len(ids) != len(set(ids)):
        raise DossierError("two rows share an id")
    rows = [build_row(reader, register, readme, ledger, spec) for spec in ROWS]
    quoted = {phase for spec in ROWS for phase in spec["ledger"]}
    return {
        "schema": SCHEMA,
        "issue": "#709",
        "tracking_issue": "#710",
        "what_this_is": WHAT_THIS_IS,
        "not_a_release": NOT_A_RELEASE,
        "how_to_review": HOW_TO_REVIEW,
        "generator": t("source/review_dossier.py"),
        "paths": "every path is relative to the repository root; '#' introduces a selector inside a JSON record, or a line (L) of a text record",
        "verdict_values": list(VERDICTS),
        "reviewer_named_by_the_records": quote(reader, t("params/specimen-identity.json#assumed_identity.reviewer")),
        "readme": {
            "file": readme_rel,
            "sha256": reader.sha256(readme_rel),
            "status_line": readme_status_line(readme),
            "prohibition": readme_quote(
                readme,
                "Engine use, metal manufacture and any interface claim remain prohibited without the evidence named in the repository rules.",
            ),
        },
        "register": {"file": register_rel, "sha256": reader.sha256(register_rel), "ids": list(register.items)},
        "rows": rows,
        "ledger_phases_outside_the_rows": [
            {"phase": phase, "state": row["State"]} for phase, row in ledger.items() if phase not in quoted
        ],
    }


def render(dossier: dict) -> str:
    return json.dumps(dossier, indent=1, ensure_ascii=False) + "\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--root", type=Path, default=ROOT, help="repository root (default: this script's repository)")
    ap.add_argument("--out", type=Path, default=None, help="default: <twin>/params/review-dossier.json")
    args = ap.parse_args(argv)
    out = args.out or args.root / TWIN_REL / "params" / "review-dossier.json"
    try:
        dossier = build(args.root)
    except DossierError as exc:
        print(f"dossier refused, nothing written: {exc}", file=sys.stderr)
        return 2
    out.write_text(render(dossier), encoding="utf-8")
    rows = dossier["rows"]
    print(f"{len(rows)} rows, {sum(len(r['records']) for r in rows)} record entries, "
          f"{sum(len(r['open_blockers']) for r in rows)} blockers, no verdict -> {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
