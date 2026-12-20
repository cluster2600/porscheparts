# Reference body intake for M1 and M2

**Blocked before protocol approval, 20 December 2026.** The [source review](alternative-measurement-sources-20261104/README.md)
found no replacement body or licensed dataset. [#440](https://github.com/cluster2600/porscheparts/issues/440)
closed on that finding.
The original scan is of an owner-reported 964 Carrera 2. Its year and gearbox
are unknown and the body is inaccessible. TetraVision's published scan preview
supplies neither licensed contact data nor a torsion record. The [forum list](../../catalog/sources/src-rennlist-911-torsional-rigidity-list.json)
has no primary test report, body configuration or protocol. The [S6 replay](monocoque/s6-replay-20261028/README.md)
reproduces a calculation only. The [programme](../../docs/MONOCOQUE_964_993_PROGRAMME.md#9-phases-and-exit-criteria)
therefore has no measured 964 stiffness for M3.

## One record per body and configuration

For a licensed dataset or a [voluntary contribution](../../docs/decisions/0019-accept-contributed-measurements.md),
record the anonymous specimen or dataset ID, source revision, generation,
body style, model year, C2/C4 or exact 993 variant, gearbox, repairs and
modifications. Identify the state of the roof, windscreen frame, glazing,
doors, closures, reinforcements and installed mechanical assemblies. Keep
separate records for a bare shell and an assembled car.

Bind each file to that record by SHA-256. Record inspection, reuse and
publication rights in the source register. Keep native data and identifying
information private under the [capture protocol](../../docs/CAPTURE_PROTOCOL.md).
No physical work is authorised here.

## M1 interface decisions ([#548](https://github.com/cluster2600/porscheparts/issues/548))

The [36-row sheet](alternative-measurement-sources-20261104/donor-interfaces.csv)
covers both sides of 18 manual identities. The [19 spans](interface-exploitation-20261030/contract.json)
include two year groups for P14. The pages carry a Carrera 4 heading.
All rows below remain **blocked** for the scanned C2.

| Interface | Evidence still required for its load path |
|---|---|
| Front suspension | Identify P3–P6 contacts from the axle and strut supports into the front structure. The [964 and 993 P3 ranges](cell-f3-20261216/interfaces.json) are 58.5 mm apart and endpoint equivalence is unknown. |
| Rear suspension | Establish P13 tube mounts and P14 strut references in the rear structure. Keep through-MY1990 and from-MY1991 P14 definitions separate. |
| Gearbox | Locate P12 transmission carrier seats independently of the Mi H bolt heads. |
| Engine | Identify the P15 and P21 mount contacts and their connections to the rear structure. |
| Seats | Establish rail attachments and reinforcement at the floor crossmembers. |
| Restraints | Identify each belt anchorage and its actual load transfer into the body. |
| Glazing | Identify aperture contact faces and attachment to the surrounding frame. The [window gauge identifiers](alternative-measurement-sources-20261104/README.md) supply no coordinates. |
| Doors | Identify hinge axes and striker attachments on the actual pillars, with the closure state documented. |

For each side record the feature, XYZ, axis, mating face, fastener pattern,
offsets, units, uncertainty and engineering tolerance separately. A pair
tolerance cannot supply point uncertainty. Keep nominal and observed
contacts separate. Bind the common frame and rigid
transform to the source and destination revisions. Record fit points separately
from independent off-plane checks, the predeclared limits and residuals.
The [December reflection check](cell-f3-20261216/interfaces.md) shows why
matching pair distances cannot establish orientation. Keep failed comparisons
and require an independent engineering verdict per interface before F2.

## M2 torsion record ([#549](https://github.com/cluster2600/porscheparts/issues/549))

The independent reviewer needs the following entries **before seeing results**.
For an existing test, retain the original dated protocol and record which rules
were set in advance. Missing definitions or a change of specimen block comparison.

| Entry | Required evidence | Current value |
|---|---|---|
| Protocol | Body record above, protocol revision, date, SHA-256, reviewer and approval scope | `null` |
| Fixture | Support and load-point IDs linked to the body frame, contact states, allowed motions, fixture compliance record and uncertainty | `null` |
| Observables | Applied torque axis, sign, reference and units. Both rotation stations, reference frame, relative twist definition and units | `null` |
| Instruments | Channel IDs, calibration references and validity, resolution, synchronisation and zero or drift checks | `null` |
| Analysis | Torque interval, stiffness estimator, treatment of fixture motion, repeatability and uncertainty method, held-out cases for M3 | `null` |
| Exclusions | Repeat count, limits for drift, slip and inconsistent repeats, missing-channel rule, stop authority and disposition of rejected runs | `null` |

On receipt, a reviewer independent of the provider must reproduce the result
from the hashed torque and rotation histories. Trace whether the reported
twist includes rig motion so that fixture compliance is accounted for once.
Retain failed repeats and report the spread, stiffness in N·m/degree, its
uncertainty and the applicable configuration together. No measured response,
fixture correction or independent verdict is on file. Stiffness and uncertainty
remain `null`. No result transfers automatically between C2, C4 and 993.
