# Measurement campaign — phase 2

## State

The three polymer pilots are prepared, but no physical measurement session is
recorded in `catalog/measurements/` yet. The register now contains a separate
record of documentary specifications from the Porsche manual, which does not
replace an instrumented campaign. The repository has no access to a 993, to a
removed part or to an instrument: this document is therefore a handover dossier
for an outside contributor, and since
[decision 0019](decisions/0019-accept-contributed-measurements.md) it is an open
request for one: contributions are accepted with an explicit licence grant,
without personal data or vehicle identifiers, and after independent review. It contains no invented dimension. The method —
instruments, accuracy, datums, lighting, scan thresholds and declared values —
is consolidated in [CAPTURE_PROTOCOL.md](CAPTURE_PROTOCOL.md).

## Work order

| Priority | Part | Minimal method | Expected deliverable |
|---:|---|---|---|
| 1 | `993-INT-SWITCH-BLANK-0001` | Caliper and radius gauge | Seven dimensions D01–D07, three repeats, photo of the reference marks, JSON record |
| 2 | `993-INT-SEAT-RAIL-COVER-0001` | Caliper, depth gauge | Dimensions D01–D05 on both sides, check of the symmetry assumption, JSON record |
| 3 | `993-INT-DOOR-PULL-0001` | Caliper and scaled photogrammetry | Five interface dimensions, photos with a scale bar, manifest and JSON record |
| 4 | `993-INT-DASHBOARD-TRIM-0001` | Reading of the option code, then scaled photogrammetry and caliper | Evidence that no passenger airbag is fitted, fourteen dimensions in place **and** removed, three weighings, mesh and manifest |
| 5 | `993-ENG-CARRIER-0001`, Turbo 993 115 021 53 | 3D scan with a certified scale bar, then caliper | Scan of both blade faces and of every attachment hole, scanner model and settings, D03, D05 and D07 by caliper with three repeats each, manifest and JSON record |

The detailed plans are in the `parts/<part_id>/evidence/` directory. Priority 1
is the best first trial. The part is non-critical. Its generator
`parts/993-int-switch-blank-0001/source/switch_blank.py` assumes a clip height
of 60% of the face height and exports a concept only.

Priority 5 is a structural part. Under
[decision 0024](decisions/0024-engine-carrier-interfaces-from-a-scan.md) its
interfaces may come from the scan, but only if the three caliper readings agree
with it within the
[thresholds committed on 2026-11-21](../parts/993-eng-carrier-0001/scan-checks/thresholds.json),
before any scan was taken. Nothing gathered
for it is a repair instruction or releases the part.

Priority 4 is of a different nature from the first three: it is a 1.4 m
freeform surface, and above all the only one whose measurement starts with an
**entry gate that can stop everything**. The dashboard trim can be measured only
on a vehicle without a passenger airbag; on an M562 car it carries the
deployment flap, and is therefore an occupant-restraint part. The plan has the
contributor read the option label before taking out an instrument.

## Contributor prerequisites

- Identify the vehicle's variant, model year and equipment without recording a
  chassis number, a licence plate or any personal data.
- Photograph the part and its surroundings before removal, then identify the
  surfaces and axes with the same reference marks as in the measurement record.
- Declare the model, resolution, interface and calibration state of each
  instrument.
- Use at least three readings per critical dimension. A value typed in by hand
  stays `manual_entry`; it must never be presented as an instrumented stream.
- Keep raw images and point clouds out of the repository when they contain a
  vehicle identifier or data whose rights are not established. Submit only
  authorised, anonymised evidence.

## Session procedure

1. Copy `catalog/templates/measurement-record.json` to
   `catalog/measurements/MEAS-<PART>-<DATE>.json` and fill in the subject before
   any reading.
2. Check the zero and the instrument on a gauge block, a pin gauge or a known
   reference; record the actual status, not an assumed one.
3. Define the origin, the axes and the reference planes. The reference marks
   must stay identifiable in the photos and in the CAD.
4. Measure the interfaces before the decorative surfaces. Repeat each dimension
   without trying to make the values converge artificially.
5. Photograph the fasteners, clearances, bearing surfaces and contradictions.
   For the door pull, place a certified scale bar in every shot.
6. Enter the raw readings, compute the value from their samples, then record
   the uncertainty and its basis (`repeatability`, `instrument_resolution` or
   `combined`).
7. Run `make check`. If a measurement does not pass the validator, correct the
   transcription or the method; do not adjust the value to make the check pass.

```mermaid
flowchart TD
    G{"Priority 4 only:<br/>passenger airbag fitted (M562)?"}
    G -- yes --> GX["Dashboard trim cannot be measured:<br/>occupant-restraint part"]:::stop
    G -- no --> S1
    S1["1 · Copy the measurement template,<br/>fill in the subject"] --> S2["2 · Check zero on a gauge block<br/>or known reference"]
    S2 --> S3["3 · Define origin, axes<br/>and reference planes"]
    S3 --> S4["4 · Interfaces before decorative<br/>surfaces; repeat each dimension"]
    S4 --> S5["5 · Photograph fasteners, clearances,<br/>bearing surfaces, contradictions"]
    S5 --> S6["6 · Raw readings → value from samples<br/>→ uncertainty and its basis"]
    S6 --> S7{"7 · make check"}
    S7 -- fails --> FIX["Correct the transcription or method,<br/>never the value"]:::open
    FIX --> S6
    S7 -- passes --> R["Record stays concept until the<br/>session is complete and reviewed"]:::open
    classDef stop fill:#fde2e1,stroke:#c0392b,color:#1a1a1a;
    classDef ok fill:#e3f1e6,stroke:#2e7d32,color:#1a1a1a;
    classDef open fill:#fff4d6,stroke:#b7791f,color:#1a1a1a;
```

## Decision gate

A part record stays `concept` until the session is complete and reviewed.
Moving to `dimensionally_reviewed` requires the critical dimensions, the
evidence files, the variant and a CAD review. Fitting a prototype is a separate
step: the clearances, photos and deviations will then have to be recorded before
any `prototype_fitted` status.

The three pilots are trim parts, but the door pull takes repeated manual loads.
No material, setting or geometry may be called safe or durable on the sole basis
of a good static fit.

## Optional CT brief

CT is not needed for the switch blank. It may be considered for the door pull if
the hidden interfaces are not accessible after removal, or for a polymer part
with internal channels. The records `SRC-HACHTEL-BASIC-CT-SCAN`,
`SRC-BMB-GERMANY-CT-RE` and `SRC-VISION-METRIC-CT-DIGITIZATION` are service
leads, not existing 993 measurements.

Any request must require:

- variant and part number;
- covered volume, resolution/voxel size and stated uncertainty;
- reference marks, scale, orientation and handling of hidden surfaces;
- raw volume or delivered format, segmentation, mesh and optional STEP;
- comparison between at least three interface dimensions and the manual
  measurement;
- rights to use and redistribute the delivered files;
- a prohibition on concluding the accuracy of a safety part from the scan alone.

A CT order or a part purchase requires separate approval by the maintainer. No
external spending or acquisition is presumed by this repository.
