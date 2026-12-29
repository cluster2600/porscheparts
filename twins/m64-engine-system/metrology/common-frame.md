# M64/60 common frame and attachment measurements

**All five engine interfaces remain blocked.** The [blank request](interface-request.csv)
covers the [993 Turbo programme](../program.json) for 1995–98 and the three
adjoining studies below. No donor, measured vehicle transform, load case
or acceptance limits have been admitted. No zone may advance beyond F1.

## One installation per submission

Under [ADR 0019](../../../docs/decisions/0019-accept-contributed-measurements.md)
an outside contributor may supply existing lawful evidence. The project buys,
measures and commissions nothing. This request authorises no operation or test.

1. Copy the worksheet privately. Bind one anonymous host and each part to
   the actual model year, M64/60 configuration, bank, station, markings,
   revisions, modifications and wear. Identify shared specimens explicitly.
   Keep separate sheets for different builds, loose donors and operating states.
2. `required_fields` lists space-separated keys from the linked records.
   Expand each row by key and site. In `part_ref` and `host_ref` cite independent
   [measurement records](../../../catalog/templates/measurement-record.json)
   by `measurement_id` and `dimension_id`. Preserve each source key and map it
   to short [dimension IDs](../../../catalog/schemas/measurement.schema.json)
   at each site, for example `MEAS-PART-001/D01` and `MEAS-HOST-001/H01`.
   Follow the [capture protocol](../../../docs/CAPTURE_PROTOCOL.md)
   for datums, instrument, calibration, resolution, repeats, temperature and
   uncertainty. For maps and time series cite a hashed report with units,
   axes, station, time or crank reference, bandwidth and uncertainty.
3. Record the licensed source and revision in `source_ref`, the approved
   tolerance or operating limit and its applicability in `limit_ref`, and
   independent inspection results in `review_ref`. Retain failed observations
   and explain gaps per key. Keep raw data and vehicle identifiers outside Git.
   Publish only hashes and sanitised reports. The sheet confers no status.
4. For every joint identify both parts and the stack in order. Record each
   mating face and normal, hole centre and directed axis, bore or thread,
   engagement, fit class, location tolerance, preload and contact state.
   Distinguish measured scatter from allowable variation.

## Engine frame and five verdicts · [#526](https://github.com/cluster2600/porscheparts/issues/526)

Fit the crank axis from separated coaxial sections and the flywheel plane
from distributed face points. Report the fit residuals, runout and intersection.
The [twin](../../../catalog/twins/twin-993-m64-engine-system-0001.json)
provisionally takes X toward the flywheel, Y to engine right and Z up.
Measure a separate clocking reference on the case to resolve rotation about X.
The [research scene](../../omniverse-engine-assembly/assembly-engine-v1.json)
places left markers at positive Y and uses a different origin. Do not copy
those poses or infer a transform by reflecting one axis. Check the signs
and handedness against independently observed vehicle datums. Record disagreements before composing any transforms.

| Interface | Path to verify and reason for `missing_data` |
|---|---|
| `IF_HEAD_BASE_LEFT` | Trace the head clamp through the joint and cylinder into the case. M64-ACQ-0001 lacks measured spacing, head height and gasket thickness. [PET 101-05, position 11](https://a.storyblok.com/f/332100/f97ce31af4/kat017-e-911-98-katalog.pdf#page=35) lists 24 retaining studs for the engine (993 101 170 51 or 53). Verify the installed reference. Exclude the exhaust studs in 103-00, position 6. Neither count locates a clamp. The 935 head remains a proxy. |
| `IF_CYL_BASE_SEAL` | Resolve cylinder seating on the case shoulder and sealing at the groove separately. The nominal 102 × 2 ring leaves land coverage, squeeze and skirt clearance unknown. |
| `IF_TURBO_EXHAUST_RIGHT` | Trace right K16 reactions through its supports and collector to the right head and engine. Bank position, real flange and fastener pattern are missing. |
| `IF_TURBO_EXHAUST_LEFT` | Independently trace the left K16, collector and supports to the left head and engine. No left bank datum or flange pattern can be inferred by reflection. |
| `IF_FAN_SHROUD_CLEARANCE` | Trace drive reactions through shaft and bearings to the case. Locate the shroud separately. Rotor sweep and allowable radial gap remain unknown. Exclude disputed fan figures under [CTR-0007](../../../catalog/registers/contradictions.json). |

## Cross-zone checks

**[Engine mounts](../../993-engine-mount-system-f0/interface-contract.json) · [#466](https://github.com/cluster2600/porscheparts/issues/466).**
Trace engine → bracket 993 115 103 52 → carrier 993 115 021 53 → each
993 375 049 05 → body. The six joint rows include an unknown engine-side
count. PET site counts require confirmation. For each side require preload,
installed height and directional stiffness and damping versus displacement,
frequency, load and temperature. Source engine mass, centre of gravity,
torque reactions and other supports before distributing loads. Keep
`--shape-study` mandatory. After independent interface review, require mesh
and contact convergence of reactions and displacements, then separate
held-out mount curves and assembly motion for physical validation.

**[Intercooler bracket](../../../catalog/twins/twin-993-intercooler-bracket-ti-f0.json) · [#481](https://github.com/cluster2600/porscheparts/issues/481).**
Select the Turbo 993 110 110 50 for this request. Keep the -52 and GT2
separate. The [F1 screen](../../../parts/993-eng-intercooler-bracket-ti-f1-0001/evidence/engineering-screen.json)
supersedes F0's two rails. Trace cooler inertia and hose reactions through
the observed pad, arm, eyes and isolation stack to their actual hosts.
Which site carries each load is unresolved. Check IF-1 and IF-2 against
`IF_END_MOUNTS` and the offset IF-3 pad against `IF_INTERCOOLER_LOAD`.
Apply `IF_THERMAL_AND_GALVANIC` at all three. [PET 107-45](../../../catalog/sources/src-porsche-austria-993-107-45-pet.json)
identifies parts. Confirm screw and nut positions 6–7 and rubber, sleeve
and washer positions 9–11 against the installed stack before assigning any.

**[Piston gallery](../../../catalog/twins/twin-993-m64-60-piston-gallery-f0.json) · [#529](https://github.com/cluster2600/porscheparts/issues/529).**
Trace combustion and inertia through crown, bosses, pin, rod and crank,
side thrust through skirt to bore, and sealing forces through lands and
rings. Register the pin axis, cylinder axis toward the chamber and deck
to the same cylinder and crank zero. Source pressure histories and thermal
states with valve phase. Trace oil supply through the case jet to capture
and return, including upstream pressure reference and downstream conditions.
For each position record the case revision, bore depth to the first
shoulder, installed jet reference and size class. [Bulletin 1/97, page 2](https://raw.githubusercontent.com/pubstack/pubstack.github.io/master/static/993/Technical%20Bulletin%20-%20Mechanical%20-%20Piston%20Spray%20Jets.pdf#page=2)
lists six long jets on the M64/60 from model year 1996. The standard
993 101 018 51 and oversize 993 101 018 60 share a catalogue length
of 33.5 mm ([PET 101-05, position 15, pages 35–36](https://a.storyblok.com/f/332100/f97ce31af4/kat017-e-911-98-katalog.pdf#page=35)).
Keep earlier years, replacement cases and short jets separate. The two
short-jet lengths remain disputed under [CTR-0018](../../../catalog/registers/contradictions.json).
These entries supply no nozzle axis, flow curve or supply pressure.

A donor cannot establish the CP1 concept's gallery performance. Mesh repair
and process qualification remain separate from clearance and load evidence.

## Independent comparison

Record directed rigid transforms `T(target ← source)` in mm with a declared
rotation convention and uncertainty including common errors. Compare direct
vehicle-to-engine observations to both mount paths in the same preload state.
For each bank compare the direct engine-to-K16 survey with the chain through
the cylinder, head and manifold. Withhold control features from registration.
Report translation and angular closure residuals against limits frozen before
comparison. Reversing a fitted transform supplies no independent check.

Check held-out surfaces and swept envelopes for cross-zone interference
through the recorded thermal, motion and mount travel ranges. Evaluate
intended contacts separately. Require positive clearance margin after
tolerances and uncertainty wherever separation is required. Reject missing
bounds, disconnected paths and failed loops. Require independent review per
interface and professional review with an approved validation plan before
any functional conclusion. No fit, manufacture or installation is authorised.
