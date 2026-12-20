# Decisions on unfinished work in the archived 917 dossiers

On 2026-12-20 the owner confirmed all dispositions proposed on 2026-11-06 for
[#426](https://github.com/cluster2600/porscheparts/issues/426). The
[detailed ledger](reports/917-archive-pending-ledger-20261106.md) maps the
15 obligations in four dossiers to these decisions. The [917 product line
remains retired](ARCHIVE.md). All archived records and failed runs are preserved.

Scan work continues under [#461](https://github.com/cluster2600/porscheparts/issues/461)
and [#462](https://github.com/cluster2600/porscheparts/issues/462). Reusable
stack work continues under [#404](https://github.com/cluster2600/porscheparts/issues/404)
and [#406](https://github.com/cluster2600/porscheparts/issues/406).
Carrying work forward grants no approval to run it.

| # | Archived dossier | Pending item, as the dossier states it | Repository evidence checked 2026-12-20 | Owner disposition |
|---|---|---|---|---|
| 1 | [F18 boundary human review](../archive/917/docs/917_BOUNDARY_HUMAN_REVIEW_F18.md) | 944 boundary components with `human_review_state: pending` (19 `candidate`, 925 `unclassified`, zero interfaces confirmed) | The [inventory](../twins/reference-917-engine/boundary-review-execution-evidence-f18.json) still lists all 944 reviews as pending | **Carried into #461**, scan segmentation, datums and the F8 missing-interface list. The review is the first step of that issue. |
| 2 | F18 | After review, a second physical measurement or a variant-specific primary source for each potentially functional shape, then a separate interface-contract proposal | No measurement, no contract | **Carried into #461** (measurement, external-blocked) |
| 3 | [F27 physical metrology campaign](../archive/917/docs/917_PHYSICAL_METROLOGY_CAMPAIGN_F27.md) | Frozen protocol, chain of custody, three scale checks, orientation and variant adjudication | The [campaign template](../twins/reference-917-engine/physical-metrology-campaign-f27.template.json) remains `blank_template_not_executed` | **Carried into #461** for contributed measurements and **#462** for the scan's licence and provenance |
| 4 | F27, "Suite après F27" | A separate adapter to bind the signed report and admit CAD inputs individually | No accepted campaign | **Abandoned for the 917 line.** |
| 5 | [F42b GPU component factory](../archive/917/docs/917_COMPONENT_FACTORY_F42B_GPU.md) | Qualify the runtime image initially recorded as pending | The [contract](../twins/reference-917-engine/component-factory-f42b-gpu.json) and [qualification receipt](../twins/reference-917-engine/evidence/f42b-gpu-runtime-qualification.json) record `qualified_public_linux_amd64_digest` | **Complete for the runtime only.** |
| 6 | F42b | Rerun after Job D, enrich the connecting rod and five other families, recover outputs and verify the run | Job D recorded a profile-loading failure. The diagnostic retry left findings requiring a rerun. The contract still lists the full run as pending. | **Abandoned for the 917 line.** Preserve the Job D findings. |
| 7 | [Modular compute stack](../archive/917/docs/917_MODULAR_COMPUTE_STACK.md), migration steps 1–6 | Split the five images and implement the shared locks and execution controls | The [PhysicsNeMo lock](../containers/physicsnemo-cae-cu12.lock.json) and [CAE recipe](../containers/cae-reference-f31.Dockerfile) cover part of the stack | **Carried into #404 / #406** for current workloads |
| 8 | Modular compute stack, migration step 7 | Reproduce the SimReady artefacts and compare cost, start-up time and transfer size with the monolithic run | No completed 917 comparison recorded | **Abandoned for the 917 line.** Current workloads remain under #404. |

## What would change a disposition

If the owner revives the 917 product, track items 4, 6 and 8 in new issues
that cite this ledger. The adapter also needs an accepted item 3 campaign.
All physical, manufacturing and engine-start gates remain closed.
