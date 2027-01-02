# 962 head phase ledger — independent check, 2 January 2027

This record checks the [20 December 2026 ledger](../phase-ledger-20261220/README.md)
for [issue #540](https://github.com/cluster2600/porscheparts/issues/540) against
the repository at `c2b4c204ecebfdbf816fabac7907036b8d77e7fd`. It is an agent
check by an agent that did not prepare that ledger. It is **not** the owner's
signed review reserved under [issue #578](https://github.com/cluster2600/porscheparts/issues/578):
`independent_review` stays `null`, and no phase state changes.

## What was checked

| Check | Result |
|---|---|
| Contract hash vs base ledger (`workflow-contract.json`) | match (`1d80c6fa…7974d`) |
| Recipe source hashes (base ledger `source_hashes`) | 46/46 match current files |
| Recipe files changed between the bound commit `fc1453a6…` and the checked commit | none of the 46 (977 files changed in total; under `twins/962-cylinder-head-f0/` only the base ledger itself) |
| Phase-attempt and software-witness evidence references | 45/45 match current files |
| Summary SHA-256 stated in the base README | matches (`2964b319…601d`) |
| Phase IDs, order and dependencies vs the contract | all 19, in contract order |
| Bound + unbound inputs per phase vs contract `required_inputs` | equal for every phase, disjoint |
| Every phase has a reason and a next permitted action | yes |
| Blocker issues referenced by the ledger | #445–#451, #540, #541–#547, #561, #578 still open; #560 closed, as the base ledger records |
| Fresh plan materialized with `workflow_plan.py --output` into a private directory | byte-identical to the base ledger's recorded materialization (`6f089dc2…e37b658`) |
| `--check-plan` on the fresh plan | exit 0; all 19 phases `blocked` (templates, as designed) |
| `--require-ready provenance` on the fresh plan | exit 1 — a fresh template is not prepared work |

Phase states are unchanged: 1 prepared (`provenance`), 3 failed
(`volume`, `coolant_cfd`, `omni_conversion`), 15 blocked, none running,
executed, accepted or not applicable. `manufacturing_authorized` and
`physical_qualification_granted` remain false.

## One limit, stated plainly

The single prepared phase depends on private artifacts that are not in this
repository: the bound plan (recorded SHA-256 `50352975…80801c`) and the
provenance runtime receipt (recorded SHA-256 `e1833e98…ab08`). Neither file
was present in this checkout, so their contents could not be re-verified;
only the hashes recorded in the base [summary](summary.json) could be
compared. Fresh templates failing `--require-ready provenance` is the
expected behaviour of the [planner](../../source/workflow_plan.py), not a
contradiction of the base ledger — but the prepared claim itself rests on
those private files. The owner review under #578 can confirm them from the
private location, or the binding can be regenerated in a fresh private
directory before any execution.

## Reproduce

From the repository root at the checked commit, with `PLAN` set to a fresh
private directory outside Git:

```sh
python3 twins/962-cylinder-head-f0/source/workflow_plan.py --output "$PLAN"
python3 twins/962-cylinder-head-f0/source/workflow_plan.py --check-plan "$PLAN/plan.json"
shasum -a 256 "$PLAN/plan.json"
```

`--check-plan` verifies workflow accounting only. It does not establish that
any physical assumption, solver result or engineering verdict is correct.

SHA-256 of `summary.json` for review

`a544532b082d9e128068c7358ea7ba5f0f0f4fde0e4c7262f02e534f36d472d4`
