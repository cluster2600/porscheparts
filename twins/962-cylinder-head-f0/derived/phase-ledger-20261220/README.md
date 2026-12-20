# 962 head phase ledger for owner review, 20 December 2026

[Issue #540](https://github.com/cluster2600/porscheparts/issues/540) covers the
19 phases in the [workflow contract](../../workflow-contract.json).
[Issue #578](https://github.com/cluster2600/porscheparts/issues/578) reserves the
independent review for the owner. **Review is pending.** The
[summary](summary.json) records each phase's state, input coverage, issue
references, evidence and next action.

The [12 November ledger](../phase-ledger-20261112/README.md) remains intact.
Of its 46 recipe files, only [TOOLCHAIN.md](../../../../docs/TOOLCHAIN.md)
changed. The fresh plan binds all 46 at
`fc1453a686656111251544828275c86c369a5ee6`. All 15 phase-attempt references
and 30 software-witness references matched their previous SHA-256 values
across 34 distinct files. No phase changed state.

| State | Phases |
|---|---|
| Prepared (1) | `provenance` |
| Failed (3) | `volume`, `coolant_cfd`, `omni_conversion` |
| Blocked (15) | `reconstruction`, `picogk`, `surface`, `cht`, `material_strength`, `lpbf_melt_pool`, `lpbf_build`, `lpbf_release`, `omni_preflight`, `omni_assignment`, `omni_conformance`, `field_exchange`, `omni_render`, `physicsnemo`, `delivery` |
| Running, executed, accepted or not applicable | None |

The three failures retain the previous rejections for metal mesh quality,
coolant convergence and USD triangle parity. The 95 mm bore metal study and
102 mm bore coolant study have no common conformal interface for `cht`.
The [controller check](https://github.com/cluster2600/porscheparts/issues/447)
still needs proof of the 60-second deadline and process-group cleanup without
EPERM. Donor interfaces, the material recipe and process inputs remain unknown.

## Verification

The [planner](../../source/workflow_plan.py) generated a new private plan.
The local CPython 3.12.13 runtime passed all six material comparison tests.
Only `provenance` has concrete commands and a new software runtime receipt.
Its scope is a conditional comparison of the four retained study geometries.
No study, solver, endpoint check or rental ran. Physical qualification and
manufacturing authorization remain false.

From the repository root at the bound revision, set `PLAN` to the private
`plan.json`. Both commands returned exit code 0.

```sh
python3 twins/962-cylinder-head-f0/source/workflow_plan.py --check-plan "$PLAN"
python3 twins/962-cylinder-head-f0/source/workflow_plan.py --check-plan "$PLAN" --require-ready provenance
```

The owner can compare the plan and receipt hashes with [summary.json](summary.json),
check the issue links and evidence boundaries above, and record a signed note
beside the summary with the date, reviewed digest, findings and verdict.
Preserve this ledger if a binding changes and generate a fresh one under the
[workflow](../../WORKFLOW.md).

SHA-256 of `summary.json` for review

`2964b319866b912dd5137621fae6a284ffd3f192390676a7d3c59ab9f629601d`
