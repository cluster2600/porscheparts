# 993 interface measurements and review rules, version 1

All nine interfaces are **blocked**. The [blank worksheet](interface-intake-v1.csv)
lists each input required by the three F1 twins. No exact installation has
been identified. [ADR 0019](../decisions/0019-accept-contributed-measurements.md)
allows outside contributions. This request authorises no purchase, paid work,
installation or testing.

## Prepare a private submission

1. Copy the rows for one issue. Identify the model year, actual variant,
   side, equipment, part references and revisions, modifications and wear.
   Assign anonymous IDs to the part and host and state whether they came
   from the same installation. Keep separate copies for different specimens,
   configurations and candidate revisions. Never infer the host from CAD.
2. Follow the [capture protocol](../CAPTURE_PROTOCOL.md). Reference each
   subject's own origin, axes, contact planes and marked features. Supply
   the measured transform to the host frame and its uncertainty. Record
   method, instrument, resolution, calibration, conditions, at least three
   readings per critical dimension and uncertainty with its basis.
3. In `part_ref` and `host_ref`, cite separate
   [measurement records](../../catalog/templates/measurement-record.json)
   by `measurement_id` and `dimension_id`. Keep `required_measurement`
   unchanged and map it to short [dimension IDs](../../catalog/schemas/measurement.schema.json)
   in those records, for example `MEAS-PART-001/D01` and `MEAS-HOST-001/H01`.
   A row may need several readings. Check each capture with
   `python3 scripts/validate_measurements.py "$RECORD"`.
   For maps, spectra, time series and units outside the record format,
   reference a private report by SHA-256 with station, axes, units,
   timing, bandwidth, repeats, uncertainty and instrument records.
4. In `source_ref`, identify the source record with explicit licence and
   the exact applicable document or report revision. In `limit_ref`, cite
   the independently approved tolerance or limit, units, operating range
   and source location. Explain any inapplicable field. Preserve gaps,
   contradictions and failed observations. Keep raw files, correspondence
   and all identifying information out of Git.
5. An independent reader checks the evidence, pairing and applicability.
   Use `review_ref` for the dated review record. Keep the public form blank.
   A complete worksheet alone cannot promote a twin.

## Door opener

[#527](https://github.com/cluster2600/porscheparts/issues/527) ·
[Lever twin and acceptance rules](../../catalog/twins/twin-993-door-opener-lever-alsi10mg-f0.json)

Identify the opening lever, door, lock and trim together. The
[left and right PET references](993_DOOR_OPENER_LEVER_ALSI10MG_F0.md)
identify a function. The separate door pull in the pilot plan supplies no
lever measurements. Trace the pull through the lever and linkage to the
latch, including reactions at the stop, bush, pivot and mountings.

| Interface | Independent comparison required |
|---|---|
| Mounts, pivot and fasteners | Register the lever bore and faces to the host pivot line and seating plane. Bound pin fit, end float, stack, preload, wear and bearing contact. |
| Linkage, stop and lock | In the measured pull direction, the latest possible latch release must precede the earliest stop by the approved margin. Check return, force and load limits separately. |
| Hand, trim and egress | Bound the full sweep against the trim and hand envelope including play, hot and cold states and movement between samples. A clear sweep cannot establish egress performance. |

Before fitting any motion model, reserve an independent travel observation
and freeze the stroke, force and clearance comparisons and permitted errors.
Missing coverage of any part of the sweep blocks the comparison.

## Headlamp spring hook

[#528](https://github.com/cluster2600/porscheparts/issues/528) ·
[Hook twin and acceptance rules](../../catalog/twins/twin-993-headlamp-spring-hook-alsi10mg-f0.json)

Identify lamp, bulb, side, spring, retainer and actual fastening arrangement.
Reference the bulb seating plane, optical axis and fixed housing features.
Trace the spring reaction through the hook contact, attachment and housing.

| Interface | Independent comparison required |
|---|---|
| Socket and bond | Compare stub and socket sections and fastening features. Check gap, overlap and reaction limits over temperature and cycles. The assumed bond cannot stand in for an unidentified attachment. |
| Hook and spring | Compare installed preload, contact location, travel and minimum remaining capture against limits through the full stroke and return, including wear and deflection. |
| Heat and vibration | Require bounded motion at the contacts under the recorded temperature and vibration envelope. Check bulb shift and beam aim separately. Mesh integrity establishes neither. |

## Oval exhaust tip

[#530](https://github.com/cluster2600/porscheparts/issues/530) ·
[IN625 twin and acceptance rules](../../catalog/twins/twin-993-oval-exhaust-tip-in625-f0.json)

Identify the exhaust, outlet side, supports, clamp, bumper and valance.
Register the pipe axis and seating plane to fixed body datums. Trace loads
from the tip through the actual fastening into the supported exhaust, and
heat from the gas and wall to the joint and nearby bodywork.

| Interface | Independent comparison required |
|---|---|
| Inlet and clamp | Compare mating sections, overlap, stop, clamp load and seal at the extremes of relative motion and growth. |
| Flow | Require the matched operating map, pressure stations and correlated loss and thermal results. The steady synthetic screen supplies no service limits. |
| Bumper, heat and vibration | Bound the minimum signed gap around the entire cutout over the joint range of support motion, thermal growth and vibration. Check local bumper temperature, duration and acoustic limits separately. |

The [IN625](../../parts/993-exh-oval-tip-in625-f0-0001/evidence/engineering-screen.json)
and [titanium](../../parts/993-exh-oval-tip-ti-f1-0001/evidence/engineering-screen-ti64.json)
screens share the published 120 × 85 mm commercial outlet envelope. Both
assume a 66 mm outer inlet, 56.6 mm flow inlet and 120 mm length. Neither
inlet figure establishes the mating diameter. Keep growth, temperatures,
attachment evidence and decisions separate for each route.

## Record one verdict per interface

Freeze the limits and applicable states before comparison. Bound each
result over tolerances, measurement and registration uncertainty and the
full operating envelope. Do not average away adverse cases. Cite the twin
interface ID, revision, limiting state, bounds, margin and review record.
Missing, conflicting or inapplicable evidence leaves the interface blocked.
Retain a demonstrated breach as a failure. A favourable comparison needs
the whole range inside the approved limits and every applicable twin rule
checked. Physical correlation, fatigue, engineering review, manufacture and
road use remain separate decisions.
