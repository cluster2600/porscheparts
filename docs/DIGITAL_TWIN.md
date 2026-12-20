# Porsche 993 digital twin

## Purpose

The twin serves first to inventory, represent and assemble what is known. The
active phase plans no printing. When the evidence allows it, the twin may later
eliminate fitting errors and study mechanical or thermal behaviour. It does not
claim to be a certified copy of every 993.

A component enters the active graph only if its size, mass, material and
application are sourced. A logical assembly asserts that parts go together; a
positioned assembly additionally requires their reference frames and 3D
transforms.

Every workstream under `twins/`, its kind, status, achieved fidelity and open
issues is listed in [twins/README.md](../twins/README.md), generated from the
cross-reference [twins/index.json](../twins/index.json) and checked by
`make check`.

The model is built zone by zone: dashboard, door, seat, engine bay, running gear
and body. Accuracy is declared per component and per interface, because a single
zone can combine visual trim at `F0` and measured fasteners at `F2`.

```mermaid
flowchart LR
    subgraph acc["Accuracy, per component and per interface"]
        F0["F0<br/>visual trim"] --> F1["F1_envelope<br/>interface proxies"] --> F2["F2_interface<br/>measured fasteners, mounting face,<br/>centring, tolerances, transforms"]
    end
    subgraph tst["What tested in the twin means"]
        GR["geometry_ready<br/>required geometry and<br/>uncertainties exist"] --> DC["digitally_checked<br/>declared rules executed,<br/>report versioned"] --> PC["physically_correlated<br/>real fit compared with predictions<br/>future level"]:::open
    end
    W["Wheels and hubs zone<br/>F1_envelope proxies<br/>twin status concept"]:::open --> F1
    classDef stop fill:#fde2e1,stroke:#c0392b,color:#1a1a1a;
    classDef ok fill:#e3f1e6,stroke:#2e7d32,color:#1a1a1a;
    classDef open fill:#fff4d6,stroke:#b7791f,color:#1a1a1a;
```

## Complete dashboard display — F0 concept

[`twins/993-dashboard-f0/`](../twins/993-dashboard-f0/README.md) now contains a
PicoGK scene of the complete visible dashboard, with twelve separate display
layers and front and three-quarter renders. Every scene position and size is an
artistic assumption in a display frame. The scene is outside the active
measured-component graph: its surfaces have no vehicle transforms, attachment
contracts, or physical correlation. The separate assembly inventory keeps its
component geometry and transforms unset until lawful same-specimen capture and
independent interface checks are available.

## First geometric slice — dashboard, pending

The MVP assembles:

1. the candidate switch blank;
2. the opening and the thickness of the panel that receives it;
3. the free volume behind the panel;
4. the minimum insertion, overlap, clip-in and setback margins;
5. the corner compatibility of the insertion body with the opening (H04).

The script `twins/993-cabin-dashboard-switch-0001/source/check_fit.py` reads a
physical measurement record and checks it against
[the interface contract](../twins/993-cabin-dashboard-switch-0001/interface-contract.json).
It refuses to compute if a reading is missing, duplicated, not in millimetres,
not finite, nonphysical, taken by an unsupported method, or if the record fails
`scripts/validate_measurements.py`. It produces a JSON report with the nominal
margin and the worst-case guaranteed margin, uncertainties included.

The corner rule treats the opening and the body section as rounded rectangles
and reports the smallest all-round gap with the body centred. It needs a
part-side reading, D10, the body corner radius, added by
[the measurement plan addendum](../twins/993-cabin-dashboard-switch-0001/measurement-plan-addendum.md)
because the frozen plan has none. A passed report covers static geometry only:
clip insertion and retention force are not evaluated, and
`physical_fit_status` stays `not_established`. Synthetic fixtures in
`tests/fixtures/dt01-switch-fit/` reproduce a passing and a corner-interference
report; they are not part data.

```bash
python3 twins/993-cabin-dashboard-switch-0001/source/check_fit.py \
  --measurements catalog/measurements/meas-993-dashboard-switch-zone-0001.json \
  --out twins/993-cabin-dashboard-switch-0001/derived/fit-report.json
```

### Vehicle registration study (#508)

The owner selected the passive dashboard switch blank and its local opening
on a 1995 993 Carrera 2 coupé, left-hand drive, non-RS, M564 **for evidence
search only**. Whether that pairing exists on this variant remains unknown.
The [M564-LHD catalogue review](../parts/993-int-dashboard-trim-0001/evidence/pet-identity.json)
leaves the trim unidentified. The centre-console catalogue entry cannot
locate a dashboard blank. The [DT-01 intake](../twins/993-cabin-dashboard-switch-0001/README.md)
still needs an identified opening and independent evidence for each component.

| Frame (mm) | Missing observations |
|---|---|
| V, body | [VEH-993, VF-H01 to VF-H04](../twins/993-dashboard-f0/interface-contracts.json). Survey both A-pillar faces, windscreen base flange and tunnel centreline. Establish the origin on the tunnel axis at the transverse pillar station, X forward, Y left and Z up. Check orientation against the flange |
| H, empty opening | Locate SW-H02 on the seating plane. Record the horizontal and vertical edge directions, clip seats, panel thickness and rear volume independently of the blank |
| P, blank | Locate the visible face centre and edge directions, contact shoulders and clip axes on the same specimen. Identify how the shoulders and clips transfer load into the panel |

Use column vectors and right-handed frames. For H and P take X toward vehicle
left along the horizontal edge and Y up in the face plane, with Z = X × Y.
For an upright transverse face, left × up points forward in V. The
[blank measurement plan](../parts/993-int-switch-blank-0001/evidence/measurement-plan.md)
labels positive Z toward the cabin. Before assigning a pose, mark left,
up and the cabin side on the same survey and check the cross product
against an independent point on the cabin side. Document the signed axis
mapping separately from the rigid pose. Require an orthonormal rotation
with determinant +1. If signs remain ambiguous, leave the pose unset.
Never infer the missing orientation by mirroring a model.

Before the survey, freeze the tolerable displacement and rotation residuals
and the independent check points, including points off the seating plane.
Compare `T(V←H) T(H←P)` with a separate observation of `T(V←P)`. Report
the residuals and conservative bounds from each measured frame, including
shared datum error. A chain checked against its own inverse gives no evidence.
Rebuild both parts from editable sources and cross-check the limiting gap
and collisions on independent geometry throughout those bounds.

For each part obtain separately sourced material, mass in g and local
centre of gravity in mm, all with bounds. Sum disjoint masses and divide
the sum of mass times the transformed centre by that total. Propagate
mass, centre and pose bounds through the ratio and compare independently
against the assembly. Phase 2 remains blocked. Transforms, margins and
assembly mass properties are unknown. Physical fit needs its own trial.

## First geometric integration — wheels and hubs

The register now holds a second active zone:
`TWIN-993-WHEEL-HUB-INTERFACES-0001`. It references four STEP solids
reproducible from the same build123d master:

- Fuchs 7J × 17 ET55, front;
- Fuchs 9J × 17 ET55, rear;
- Fuchs 8J × 18 ET52, front;
- Fuchs 10J × 18 ET65, rear.

These objects are `F1_envelope` interface proxies: nominal cylinder, nominal
width and centre bore. They make the components visible and assemblable in
FreeCAD, but reproduce neither the spokes, nor the actual rim profile, nor the
bolt seats. The two hubs remain logical reference frames with no geometry. The
twin is therefore at status `concept`, not `digitally_checked`.

![Register of the sourced 993 twin state: 17- and 18-inch Fuchs wheel sets with masses and known interfaces, Carrera brakes not admitted, 3D positioning still unknown](media/diagrams/digital-twin-993-state.svg)

*The sourced state as a register: wheel sets, masses and known interfaces, logically assembled; the brakes are not admitted and the global 3D transforms are unknown. It shows what is recorded, not a positioned or validated assembly.*

Moving to `F2_interface` requires measuring or sourcing the mounting face, the
hub centring, the fastener seat type, the brake envelope, the tolerances and
the transforms in the vehicle frame. Only then can a collision or margin
calculation become numerical evidence.

## Build order

| Slice | Zone | First test |
|---|---|---|
| DT-01 | Dashboard | insertion and clip-in of the switch blank |
| DT-02 | Door | fitting and travel of the door pull |
| DT-03 | Seat rail | symmetry, collision and access to the fasteners |
| DT-04 | Engine bay | carrier interfaces, without structural validation |
| DT-05 | Body-shell frame | tying the zones to the body reference points |

The complete body and the visual scans come afterwards, as context. This
sequence makes it possible to test a first part without waiting months for a
reconstruction of the whole car.

## What "tested in the twin" means

- `geometry_ready`: all required geometry and uncertainties exist;
- `digitally_checked`: all declared rules have been executed and the report is
  versioned;
- `physically_correlated`: a real fit has been compared with the predictions.

Physical correlation remains a future level. For a critical part, a numerical
success will replace neither the engineering review nor the material and fatigue
tests if manufacturing is ever decided.

## Operational observations — 993 Turbo cooling fan, synthetic only

The levels above describe static geometry and fit. The first operational slice,
[`twins/993-turbo-cooling-fan-operational-f0`](../twins/993-turbo-cooling-fan-operational-f0/README.md),
adds a versioned contract for specimen-linked, timestamped observations of one
993 Turbo cooling fan: anonymous specimen, component frame and stations, units,
timebase, calibration, uncertainty, cadence, sample flags, predeclared residual
rules and no-claim states
([schema](../catalog/schemas/operational-twin.schema.json)). A single
deterministic offline replay binds each run to the specimen, timebase,
calibration register, model and parameter hashes and reports predictions,
residuals and uncertainty per frame
([replay](../scripts/replay_operational_twin.py)); live synchronisation is not
implemented. Its observation set is
synthetic, so the slice proves software behaviour only: it stays at
`digitally_checked` at most and claims no physical correlation.
