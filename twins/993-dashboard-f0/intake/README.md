# External intake for one Porsche 993 dashboard specimen

This is the third-party evidence package for [issue #568](https://github.com/cluster2600/porscheparts/issues/568). Its target scenario is a **candidate M564, left-hand-drive, non-RS vehicle**. No vehicle, dashboard, scan or measurement has been admitted. The [public template](packet-template.json) deliberately has a null specimen ID, no files and no readings. It cannot establish a part number, fit, occupant safety or manufacturing readiness.

The [project charter](../../../docs/PROJECT_CHARTER.md) does not assign buying, dismantling, measuring, printing or fitting to the repository owner. [ADR 0019](../../../docs/decisions/0019-accept-contributed-measurements.md) permits voluntary outside contributions under the capture protocol, privacy, rights and independent-review conditions. An explicit licence must be recorded in a `catalog/sources/` source record **before contributed measurements or images are used**; the packet's rights metadata alone does not satisfy that admission step. The [PET identity audit](../../../docs/reports/993-dashboard-variant-audit-20261106.md) leaves the non-RS M564 trim and knee-strip numbers unresolved. The historical [D01–D14 measurement plan](../../../parts/993-int-dashboard-trim-0001/evidence/measurement-plan.md) supplies measurands and capture ideas, but its older part-number assumptions do not resolve the identity gate.

## Package boundary

Create one opaque four-digit ID of the form `SPEC-993-DASH-NNNN` for **one physical vehicle and its removed parts**, plus one `SESSION-993-DASH-XXXX` capture campaign ID. Repeat the specimen ID in every off-repository asset and measurement manifest. Do not use a VIN, registration, owner name, address or other personal identifier as either ID. Keep raw photos, scans, calibration records and rights letters in a private `work/993-dashboard-intake/<specimen-id>/` quarantine; `work/` is ignored by Git. A public contribution may contain only redacted metadata and links to independently reviewed hashes. Do not commit raw captures or proprietary PET/workshop pages.

| Gate | Required outside evidence | Decision if absent or contradictory |
| --- | --- | --- |
| E1: variant | Redacted vehicle option label, model year, driving position and transcription of **every** M-code; confirm no VIN or personal identifier is visible. | Hold the specimen if M564 is absent; reject M562 or Carrera RS M002/M003 even when M564 is also listed, and handle those variants separately. |
| E2: restraint boundary | Passenger-side reverse inspection showing the region above the glovebox and absence of a module, moulded tear line and deployment flap; independent reviewer separate from the capture operator. | Stop the no-passenger-airbag candidate if the region is not shown or any feature is present or unclear. |
| E3: trim identity | Photograph of the actual removed trim label, or its label area if absent; record an unreadable or absent part number as unknown. | Never infer the M564 number from `993 552 055 00` or an RS row alone. |
| E4: continuity | A JSON file manifest tying every capture and reading to the same opaque specimen and campaign IDs, plus at least two distinct marks photographed both fitted and removed. | Do not combine unrelated vehicles or parts; a reviewer must confirm the marks really match. |
| E5: rights and privacy | Written publication licence, file-by-file creator and inspection/publication permission, byte count and SHA-256, and confirmation that personal data was removed. | Keep files private and refuse publication or geometry reuse until rights are verified. |

Capture the dashboard **fitted**, then **removed**, including its reverse and original attachments. Capture the body/vehicle host after removal, independently of the part and of the F0 CAD. Use calibrated scale references, instrument identity, at least three readings per D01–D14 measurand in each applicable state, units, uncertainty and repeatability. Record fitted-versus-removed deformation rather than treating one scan as the installation shape. Measure host datums, fastener centres and axes, mating faces, clearances and the original knee-strip anchors against the [independent interface contracts](../interface-contracts.json). The contracts and their reviewer decisions must be frozen before any reading is used to position CAD.

Use the existing [measurement record format](../../../catalog/templates/measurement-record.json), [capture protocol](../../../docs/CAPTURE_PROTOCOL.md) and [scan registry](../../../catalog/scans/README.md) for their own fields. Their schemas do not currently carry a same-specimen ID or per-file rights proof; the external packet manifest supplies those cross-file bindings. A `MEAS` or `SCAN` record must not acquire ad hoc fields that its validator rejects.

Copy `packet-template.json` as `work/993-dashboard-intake/<specimen-id>/packet.json`, then fill only observed evidence. Every asset path is relative to that packet directory and has a byte count and SHA-256. The E4 JSON file has `specimen_id`, `capture_campaign_id`, `asset_ids`, `measurement_record_ids` and `linking_marks`; its arrays repeat the packet IDs exactly, including the E4 asset itself. Each `linking_marks` entry has a distinct opaque `mark_id`, a `fitted_asset_id` and a `removed_asset_id` for photographs of the **same** feature. A reading reference uses `MEAS-ID:DIMENSION_ID`, where the dimension ID is a `readings[].dimension_id` in that exact record. Contract datum `TB-P01` maps reversibly to MEAS dimension ID `TB_P01`; each of the 13 interfaces must reference every part and host **length** through a reading from its correct capture state. Use millimetres for D01–D14 and all 51 length datums, including the four vehicle references. The four vehicle-frame datums `VF-H01`–`VF-H04` belong in `vehicle_frame_reading_ids` and require host-only `MEAS` readings. A host reading's evidence files must be host captures, and the selected E1 option-label asset itself must be redacted. The [packet schema](packet.schema.json) describes structure; `python3 scripts/check_993_dashboard_intake.py --packet work/993-dashboard-intake/<specimen-id>/packet.json` also checks file bytes, same-specimen binding and declared reading references. With no argument, the command checks that the tracked public template remains empty and blocked. The command calls the [PET E1–E5 preflight](../../../scripts/check_993_dashboard_pet_identity.py), which can only refuse or hold. Its held reasons, including a contradiction from an observed trim number, are printed by the CLI. Physical continuity, rights and interface review remain independent.

Use the contract's target row ID `M564-LHD` in `subject.variant` on every fitted, removed and host measurement record. The checker rejects an unknown variant or a different row even when the packet header says M564. Photographs and scans from different capture states must have distinct file contents. Renaming a copy cannot establish an independent host or removed view.

Include an `interface_photo` or scan in each interface's `asset_ids` and
in each measurement record's `evidence.files`. Use the record's capture
state for all its evidence files. Identity views and calibration documents
can accompany the capture. A reviewer still has to verify what it shows.

### Counts and photographic observations

Packet version 2.0.0 requires the separate field below. For a version 1 draft,
retain the original and start from the new template. Carry over verified
lengths in mm. Revisit the source captures for counts and photographs.
Changing the version alone cannot supply this evidence.

Use each interface row's `observations` object for the nine contract datums
with unit `1`. Keep their hyphenated IDs out of numeric MEAS records. Use
`{}` for an interface with none. Each cited asset must belong to the same
row's `asset_ids`, specimen and campaign. Supply at least three observations
per datum, preserving all repeats even when they disagree.

| Datum | Entry in the private packet | Evidence |
| --- | --- | --- |
| TB-P06, TB-H04 | An array of objects with `asset_id` and a nonnegative integer `count` | Removed trim holes and bare host receptacles respectively. Cite a photo or scan for each count. Any disagreement within or between counts blocks the row. |
| AB-H01 | Photo asset IDs | Fitted, including the selected redacted E1 label. Redact every view. |
| AB-H02, GB-H04 | Photo asset IDs | Removed, including the selected E2 passenger reverse inspection |
| AB-H03 | Photo asset IDs | Fitted steering hub and column |
| CP-H01, SW-H01 | Photo asset IDs | Fitted controls and switch bank or the exposed host |
| KS-H03 | Photo asset IDs | Bare host at the knee-strip anchors |

Use distinct photo contents within each photographic datum. Include the
selected E1 or E2 asset once where required and use `interface_photo` assets
for corroborating views. The same evidence can support different datums.
Leave interpretation and resolution of conflicting views to the independent
reviewers. Do not encode a photograph as a number or add free text.

## Admission and publication

First verify asset bytes and SHA-256 values in quarantine, then compare the E1–E5 identity packet with the PET matrix and every measurement with the independent interface contract. Keep missing or conflicting readings null. Independent measurement, interface, rights/privacy and professional engineering reviewers hold separate roles. A metadata checker can at most mark a complete submission **held for review**; it cannot approve the specimen or an occupant-facing composite part. Any public decision record must cite the reviewed contract revision and file hashes while excluding personal data and raw source files.

Until such a packet exists and is independently accepted, the [assembly inventory](../assembly.json) retains `null` component transforms and `missing_data` interfaces. The [F0 images](../README.md) remain schematic.
