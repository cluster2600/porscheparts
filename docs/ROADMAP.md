# Roadmap

The phases at a glance, with the state each section below records:

```mermaid
flowchart LR
    P0["Phase 0 — Foundation<br/>completed on August 28, 2026<br/>(v0.1.0)"]:::ok
    P1["Phase 1 — Source inventory<br/>4 of 5 items checked;<br/>545 valid source records on 2026-10-15;<br/>direct measurements remain"]:::open
    P2["Phase 2 — Physical inventory<br/>and twin assembly<br/>no printing; 10 items done, 4 open;<br/>physical prototypes suspended"]:::open
    P3["Phase 3 — Titanium<br/>engineering twin<br/>no manufacturing; all items open"]:::open
    P4["Phase 4 — Public catalogue<br/>2 of 4 items done"]:::open
    P0 --> P1 --> P2 --> P3 --> P4
    COV["Cross-cutting: twin coverage<br/>share of curb weight, via make twin<br/>32.2% counted for the Carrera,<br/>gearbox excluded from the engine;<br/>target 100%"]:::open
    OUT["Initially out of scope<br/>selling parts, road homologation,<br/>replacing the load-bearing structure"]:::stop
    classDef stop fill:#fde2e1,stroke:#c0392b,color:#1a1a1a;
    classDef ok fill:#e3f1e6,stroke:#2e7d32,color:#1a1a1a;
    classDef open fill:#fff4d6,stroke:#b7791f,color:#1a1a1a;
```

## Phase 0 — Foundation

Status: **completed on August 28, 2026** (`v0.1.0`).

Goal: make the project open to contributions before adding a part.

- [x] Charter and safety limits
- [x] Free and open toolchain
- [x] Part record schema
- [x] Measurement and titanium manufacturing templates
- [x] Automatic catalogue validation
- [x] GitHub contribution templates

Exit criterion: `make check` passes on a clean repository.

## Phase 1 — Source inventory

Detailed log: [docs/PHASE1_SOURCE_INVENTORY.md](PHASE1_SOURCE_INVENTORY.md).

Additional research: [German-language batch of twenty candidates](research/phase-1-german-research.md).

- [x] Survey official catalogues, legally accessible manuals and measurements
- [x] Survey 3D models with a verifiable licence
- [ ] Classify individual references by variant, year and availability where
  documented. [Per-source classification](../catalog/registers/README.md)
  remains partial.
- [x] Identify missing or hard-to-obtain parts
- [x] Assess each source: provenance, licence, accuracy, reuse

On 2026-12-20 the owner accepted the documentary coverage for
[issue #2](https://github.com/cluster2600/porscheparts/issues/2). All ten
[assembly families](../catalog/registers/993-source-classification.json)
have an official or manufacturer source rated A or B by type and evidence
level. The [contradiction register](../catalog/registers/contradictions.json)
flags unresolved discrepancies.

Exit criterion: twenty documented candidates, without importing unauthorised
content. On 2026-12-20 the catalogue had 645 valid source records. The
[ten-candidate review](research/993-public-asset-candidates-20261220.md)
counts original publications once. Direct measurements remain outstanding.

## Phase 2 — Physical inventory and twin assembly

Architecture: [docs/DIGITAL_TWIN.md](DIGITAL_TWIN.md).

Active mode: **no printing**. The twin is fed by components whose size,
material, mass and application are all sourced. Mounting relationships are
recorded separately from spatial transforms.

- [x] Define fidelity levels `F0` to `F4`
- [x] Create the registry, schema and validations for sub-twins
- [x] Create the physical component and assembly registries
- [x] Admit the first size + material + mass batch: 17-inch Fuchs wheels
- [x] Logically assemble the documented front and rear pairs
- [x] Add the 18-inch Fuchs wheels and their 5x130 pattern and 71.58 mm wheel bore
- [x] Complete the 17-inch Fuchs wheel interface from the KBA type approvals
- [x] Document the block on Michelin PS2 N3 tyres for lack of consistent manufacturer material and mass
- [x] Qualify the Carrera Brembo/ATE discs and document their block for lack of net mass and full grade
- [x] Research community CAD/3D work and qualify the windscreen templates, the seat ring and a full scan
- [ ] Extend the inventory by subassembly family
- [ ] Complete the interfaces needed for spatial positioning
- [ ] Generate STEP/FreeCAD assemblies once the transforms are known
- [ ] Compute mass and centre of gravity of positioned assemblies

Exit criterion: a first multi-component subassembly positioned in the vehicle
reference frame, with sourced mass, material, interfaces, uncertainties and
relationships for each component.

### Physical prototypes — suspended

> **One exception, 2026-09-25:** a fit-test kit for the switch blank is published
> as the repository's first printable file — see
> [decision 0009](decisions/0009-first-fit-test-print-switch-blank.md) and
> [`parts/993-int-switch-blank-0001/print/`](../parts/993-int-switch-blank-0001/print/README.md).
> The F1 switch trim ring followed as a printable part
> ([decision 0010](decisions/0010-print-the-trim-ring-f1-in-polymer.md)).
> The F0 connecting rod and the K16 wheel pair are published as engraved display
> mock-ups only
> ([decision 0011](decisions/0011-printable-display-mockups-of-prohibited-parts.md)).
> Every other part stays unprinted.

The owner confirmed the three pilots on 2026-12-20 under
[decision 0016, option (c)](decisions/0016-organic-pilot-swap-and-switch-kit-bracket.md).
All three records remain at `concept`. The door pull carries a repeated hand
load and requires documented functional testing before publication.

| Category | Part | Record | Safety class |
|---|---|---|---|
| Simple geometry, caliper | Switch blank cover | [`993-INT-SWITCH-BLANK-0001`](../catalog/parts/993-int-switch-blank-0001.json) | `non_critical` |
| Organic, photogrammetry | Door pull handle | [`993-INT-DOOR-PULL-0001`](../catalog/parts/993-int-door-pull-0001.json) | `functional` |
| Symmetric or missing | Seat rail cover | [`993-INT-SEAT-RAIL-COVER-0001`](../catalog/parts/993-int-seat-rail-cover-0001.json) | `non_critical` |

- [x] Select one pilot for each of the three acquisition methods
- [x] Write a measurement plan per part
- [x] Write the measurement-driven master geometry (part 1)
- [x] Resume only after an explicit decision to leave digital-only mode: [decision 0019](decisions/0019-accept-contributed-measurements.md) (2026-11-06) accepts contributed measurements; nothing is bought or measured in-house

Since decision 0019 the existing plans are the public request to outside
contributors; no manufacturing file is generated until contributed data is
admitted.

Execution plan and handover dossier:
[docs/MEASUREMENT_CAMPAIGN.md](MEASUREMENT_CAMPAIGN.md).

Preparation specifications from the manual and from Porsche Fanatics are mapped
in [docs/993/993_MANUAL_DATA_MAP.md](993/993_MANUAL_DATA_MAP.md).
The exhaustive page-by-page register is in
[`catalog/manual/993-workshop-manual-measurements.json`](../catalog/manual/993-workshop-manual-measurements.json).

Exit criterion: three prototypes fitted, photographed and measured.
**Conditional on a contributor who has the parts**: see the operating constraint
in [docs/PROJECT_CHARTER.md](PROJECT_CHARTER.md).

### Body track opened in parallel

`993-BODY-FRONT-LID-0001`, composite front lid. Chosen as the first body pilot
because it combines four advantages: a **bolted-on** panel, with no structural
function or anti-intrusion beam; a **single, gently curved surface**, hence the
simplest mold on the car; an **original steel panel**, hence a real gain, with a
benchmark already set by Porsche Motorsport at 8 kg in aluminium; and an
**inexpensive used donor panel** to take the mold from, unlike rare mechanical
parts.

Original masses established by a German comparison table
(`SRC-FEDERLEICHTE-ELFER-993-WEIGHTS`), which finally makes it possible to put
numbers on the programme instead of estimating it:

| Part | Original | Carbon | Gain |
|---|---:|---:|---:|
| Front lid | 14.0 kg | 4.1 kg | **9.9 kg** |
| Front fenders, pair | 14.4 kg | 4.4 kg | 10.0 kg |
| Rear spoiler | 12.5 kg | 4.8 kg | 7.7 kg |
| Rear bumper | 5.05 kg | 3.1 kg | 2.0 kg |
| Mirrors, pair | 1.8 kg | 0.25 kg | 1.6 kg |
| Rear light panel | 1.26 kg | 0.26 kg | 1.0 kg |
| **Total** | **49.0 kg** | **16.9 kg** | **32.1 kg** |

Thirty-two kilos without touching a single structural part or removing a single
safety element — against 0.45 kg for the titanium engine carrier.

Two lines of that table are deliberately left out. The **doors**, 32.0 kg against
5.9 kg, show the largest gain in the table, but the lightweight version is a
race door: the gain comes from removing the anti-intrusion beams, the window
regulator and the glazing, not from the material. The **roof**, 22.0 kg against
2.5 kg, is a welded structural panel. Neither is an equivalent replacement.

The historical plans require physical access to the vehicle and the parts.
`parts/993-int-switch-blank-0001/source/switch_blank.py` requires seven measured
dimensions. Its concept assumes a clip height of 60% of the face height and
leaves catalogue accuracy unknown.

## Phase 3 — Titanium engineering twin, no manufacturing

Candidate under study: **oval exhaust tip `993-EXH-OVAL-TIP-TI-F1-0001`**,
retained by [decision 0007](decisions/0007-first-titanium-exhaust-tip.md)
and kept by [decision 0014](decisions/0014-exhaust-tip-route-matrix-conditional-titanium.md)
behind a conditional go/no-go that is closed today. The record is `functional`,
not `non_critical`; the owner accepted it as the first titanium candidate on
2026-11-09 (0014, issue #5). Sourcing the deciding temperature remains open.

The engine carrier `993-ENG-CARRIER-0001` (993 115 021 53) is no longer the
Phase 3 candidate. It stays a safety-critical study: at identical geometry it
would be roughly twice as flexible in titanium as in steel, and
[`TITANIUM.md`](TITANIUM.md) uses it as the example of a part with nothing to
gain from being printed. Its load cases stay in
`parts/993-eng-carrier-0001/evidence/load-cases.md`.

- [x] Choose a part where Ti-6Al-4V brings a real benefit (decision 0014, accepted 2026-11-09)
- [x] Compare LPBF, CNC, sheet metal and casting ([route matrix](../catalog/manufacturing/exhaust-tip-route-matrix.json))
- [ ] Define loads, interfaces, environment and service life
- [ ] Perform FEA and a manufacturability review with a supplier
- [ ] Integrate geometry, loads and results at the `F3_engineering` level
- [ ] Correlate at least one calculation case with a physical test
- [ ] Build the virtual titanium component with documented material and process
- [ ] Numerically compare the steel, aluminium and Ti-6Al-4V variants

Exit criterion: a digital material, mass, stiffness, fatigue and
manufacturability report available. All manufacturing remains outside the active
phase. The conditional report is
[993_EXHAUST_TIP_PHASE3_REPORT.md](993/993_EXHAUST_TIP_PHASE3_REPORT.md):
mass and the geometric manufacturability screen are established; material,
stiffness and fatigue stop at named blockers.

## Cross-cutting goal — digital twin coverage

Twin progress is measured as the share of curb weight described by documented,
sourced parts, via `make twin`.

| Milestone | Coverage | State |
|---|---:|---|
| First survey | 30.5% | reached on August 28, 2026, 417.5 kg of 1,370 kg, with a 186.9 kg engine from an unregistered community weighing |
| Engine mass from the workshop manual | 34.7% | October 15, 2026, 476.0 kg of 1,370 kg; engine scope open and Turbo-only parts included, see below |
| Coverage per variant | 32.5% | November 5, 2026, 445.7 kg of 1,370 kg for the manual-transmission Carrera; Turbo and RS parts excluded, see below |
| Door glass counted once | 32.2% | December 20, 2026, 440.66 kg of 1,370 kg for the manual-transmission Carrera |
| Complete body and trim | ~45% | in progress |
| Detailed powertrain | ~60% | overall engine known, parts to be detailed |
| Running gear and brakes | ~75% | not started |
| Remainder | 100% | not started |

How to read the current 32.2%

- **The engine figure is dry, ready for fitting, and excludes the gearbox; its
  list of ancillaries is open.** The workshop manual's p. 15 technical-data
  sheet heads its two values "Engine weight (dry, ready for fitting)": 232 kg
  under "Manual transmission" and 224 kg under "Tiptronic". The structured
  transcription keeps the values but drops that heading. On November 20, 2026
  the sheet was read on the page image in two copies, the local scan behind the
  register and volume I in the public community archive, and the
  [page-checked record](../catalog/manual/page-checked/993-workshop-manual-group0-engine-weight.json)
  now carries the heading. Neither copy is a purchased one; on November 21,
  2026 the owner accepted the archive copy as the authorised copy, which closed
  #434 with the gap below left open. The 993 technical
  specification booklet (`SRC-PORSCHE-993-SPEC-BOOKLET-PUBSTACK`, printed
  p. 18) gives the same figures, "Engine Weight (Tiptronic) kg/lbs 232 (224)",
  and lists "Transmission Weight with Oil" separately (66 kg for the G50/21,
  105 kg for the Tiptronic, pp. 22-23), so 232 kg is not engine plus gearbox.
  Which ancillaries "ready for fitting" includes is not listed. The registered
  community weighing (`SRC-PELICAN-TIMMINS-993-ENGINE-WEIGHTS`) reports a 1995
  Carrera conversion configuration of unknown fluid state, not a stock
  complete-engine specification. Its scope and conversion to 186.9 kg are
  recorded in the [source addendum](research/993-engine-mass-scope-20261107.md).
  **Open:** the approximately 45.1 kg gap remains unallocated
  ([2026-11-20 note](research/993-engine-mass-scope-20261120.md)). Closing it
  needs a Porsche list of what "ready for fitting" contains or an itemised
  weighing contributed under
  [decision 0019](decisions/0019-accept-contributed-measurements.md). The
  historical
  [engine-carrier load cases](../parts/993-eng-carrier-0001/evidence/load-cases.md)
  are not promoted by this source recovery.
  With the weighing, the coverage would read 28.9%.
- **Each counted part names its variants.** Entries in
  `catalog/reference/993-declared-part-data.json` that carry a mass and a
  quantity per car now carry `variants`, and `make twin` counts an entry only
  for a variant it names, or for every variant when its source names none
  (`unspecified`). For the Carrera this excludes 15.3 kg of Turbo parts (the K16
  turbochargers, 11.36 kg; the Turbo engine carrier, 1.96 kg; the charge-air
  duct, hoses, sensor and turbo heat shield, 1.99 kg) and the 15.0 kg pair of
  RS door panels. These exclusions took the estimate from 34.7% to 32.5%.
- **Complete doors already include the glass.** Of the 19 `unspecified` entries
  applicable to both variants, 18 contribute separately. The [source
  record](../catalog/reference/993-declared-part-data.json) describes
  `993-DOOR-COMPLETE` as including glazing and mechanism. Counting the two
  32 kg doors also covers both 2.5 kg windows (`993-DOOR-GLASS`). Removing
  the duplicate 5 kg leaves 208.66 kg of parts plus the 232 kg engine.
  Inclusion of mirrors and trim strips in the doors remains unconfirmed.
- **The Turbo has no engine mass.** No registered source gives the M64/60
  engine mass: the manual has no Turbo volume, and the Porsche UK Turbo
  brochure of February 1995 (`SRC-PORSCHE-993-TURBO-BROCHURE-UK-1995-PUBSTACK`,
  registered November 20, 2026) gives no engine weight. That brochure does give
  the Turbo's kerb weight, 1,500 kg, without its weighing standard, the same
  figure as the third-party `VEHICLE-KERB-TURBO` in the reference data.
  `scripts/twin_coverage.py` still stops for Tiptronic and Turbo runs unless
  `--kerb-weight` is given, since no measurement record holds either curb
  weight. With 1,500 kg the Turbo run counts 229.0 kg, i.e. 15.3%, and no
  engine.

### Assembly skeleton — done

The factory parts catalogue provided the framework: ten systems, 239 illustrations,
12,864 located references (`catalog/reference/993-assembly-skeleton.json`).

| System | References | Illustrations |
|---|---:|---:|
| 8xx Body and trim | 4,553 | 85 |
| 1xx Engine | 2,398 | 34 |
| 9xx Electrical and equipment | 1,499 | 29 |
| 3xx Transmission | 1,368 | 34 |
| 6xx Brakes and hydraulics | 820 | 13 |
| 4xx Steering and front axle | 624 | 14 |
| 2xx Fuel and exhaust | 611 | 11 |
| 7xx Controls and clutch | 494 | 8 |
| 5xx Rear axle and drivetrain | 326 | 7 |
| 0xx Consumables | 171 | 4 |

Two coverages coexist, and they do not say the same thing: **0.18% of
references** carry a documented mass, but those few parts, with the manual's
engine figure, account for **32.2% of the Carrera's curb weight**, with the caveats above.
The twin fills up by mass before it fills up by count.

### Position — started with a reference envelope

A mass without a position gives no centre of gravity, no distribution and no
inertia. A first 3D envelope and datum cage, based on seven dimensions from the
Porsche manual, is available in
[`twins/993-reference-envelope/`](../twins/993-reference-envelope/). It serves as a visual datum for the US profile, but does
not reconstruct the body and does not yet position the parts.

The next step is to replace this cage with a licensed body-shell geometry or
with a scaled survey, then tie the anchor points and subassemblies to
verifiable measurements.

## Phase 4 — Public catalogue

- [x] Publish only the parts that have cleared their quality gates ([public catalogue](catalogue/README.md), `make catalogue-pages`)
- [x] Generate catalogue pages from the JSON records
- [ ] Add views, dimensioned drawings and manufacturing instructions
- [ ] Track versions, tested vehicles and field feedback

## Composite monocoque: study only

Opened by the owner on 2026-10-08, **as a study and digital twin only**
([programme](MONOCOQUE_964_993_PROGRAMME.md),
[architecture](MONOCOQUE_964_993_ARCHITECTURE.md)).

- In scope: interface contract, measurement plans, calculation (CalculiX
  chain), design studies such as the PicoGK closed-ring concept in
  `twins/964-chassis/monocoque/picogk-rings/`, and display mock-ups under
  [decision 0011](decisions/0011-printable-display-mockups-of-prohibited-parts.md).
- Out of scope, unchanged: **manufacturing, having manufactured, or releasing
  any load-bearing structure** (`SAFETY.md`). The monocoque stays
  `prohibited_pending_engineering`. The body shell carries the chassis number,
  occupant protection and crash absorption; a monocoque is designed as such and
  cannot be translated from a sheet-steel body shell; its validation requires
  physical crash tests that no study here replaces.

  Such a monocoque **exists commercially** for the 964 and 993
  (`SRC-ZESAD-CARBON-MONOCOQUE-964-993`), from €129,990 to €219,990, but its
  product page publishes no mass, no torsional stiffness, no crash test and no
  homologation. A safety structure with no published structural data is exactly
  what `docs/QUALITY_GATES.md` prohibits entering in the catalogue; the study
  track exists to produce such data, not to bypass that gate.

  Body panels remain a legitimate goal in their own right: see
  `SRC-GUNTHER-WERKS-CARBON-993`, where the most advanced 993 restomod on the
  market clothes the car in carbon while keeping and reinforcing the steel body
  shell.

## Initially out of scope

- Selling parts
- Road homologation
- Hosting protected manuals or scans
- Publishing unqualified critical parts
- Buying or operating an LPBF machine
- AI surrogate model before a coherent FEA/CFD corpus exists
