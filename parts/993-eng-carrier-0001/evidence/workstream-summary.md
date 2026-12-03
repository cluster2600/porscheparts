# Carrier workstream of 25 November 2026 — 993-ENG-CARRIER-0001

> [!CAUTION]
> `safety_critical`, catalogue status `concept`. Everything here is screening
> work from public data and declared assumptions. Nothing is measured, nothing
> establishes fit, strength, fatigue life or safety, and nothing authorises
> manufacture.

Issues [#751](https://github.com/cluster2600/porscheparts/issues/751) to
[#756](https://github.com/cluster2600/porscheparts/issues/756) under the meta
issue [#757](https://github.com/cluster2600/porscheparts/issues/757), and the
proposed rules change [#758](https://github.com/cluster2600/porscheparts/issues/758).
The work was drafted by an agent on 2026-11-25 and reconciled with main on
2026-12-03 before it was committed. The reconciliation changed several
statements of the draft; they are listed at the end.

## Files

| Issue | Evidence | Generator |
|---|---|---|
| #751 load cases | [load-case-derivation.json](load-case-derivation.json) | [step751_load_cases.py](../source/workstream-20261125/step751_load_cases.py) |
| #752 acceptance criteria | [acceptance-criteria.json](acceptance-criteria.json) | [step752_acceptance_criteria.py](../source/workstream-20261125/step752_acceptance_criteria.py) |
| #753 measurement blocker | [measurement-blocker.json](measurement-blocker.json) | [step753_measurement_blocker.py](../source/workstream-20261125/step753_measurement_blocker.py) |
| #754 material and process | [material-process-screening.json](material-process-screening.json) | [step754_material_process.py](../source/workstream-20261125/step754_material_process.py) |
| #755 analysis plan | [fea-framework.json](fea-framework.json) | [step755_fea_framework.py](../source/workstream-20261125/step755_fea_framework.py) |
| #756 review preparation | [engineering-review-pathway.md](engineering-review-pathway.md), [review-dossier-template.md](review-dossier-template.md) | written by hand |
| #758 rules change | [decision 0025](../../../docs/decisions/0025-engine-carrier-additive-manufacturing-admissibility.md), **proposed** | written by hand |

Each generator writes its JSON deterministically and has a `--check` mode, run by
`tests/test_993_carrier_workstream_20261125.py`:

```bash
for s in step751_load_cases step752_acceptance_criteria step753_measurement_blocker \
         step754_material_process step755_fea_framework; do
  python3 parts/993-eng-carrier-0001/source/workstream-20261125/$s.py --check
done
```

`step755_fea_framework.py` reads the two files of #751 and #752, so run it after
them when those change.

## Screening loads (#751)

Engine mass bounded by the Turbo figures the repository holds: 195 kg weighed for
a complete GT2 Race twin-turbo unit without gearbox, and a circulating 268 kg with
no source or scope ([load-cases.md](load-cases.md) section 1). The share carried
by this carrier is a declared 30–70 %; every dynamic factor is declared.

| Case | Min | Nominal | Max |
|---|---:|---:|---:|
| Vertical, bad road (1.5 / 2.0 / 2.5 g) | 860.8 N | 2,271.0 N | 4,600.9 N |
| Longitudinal, braking (0.7 / 0.85 / 1.0 g) | 401.7 N | 965.2 N | 1,840.4 N |
| Lateral, cornering (0.5 / 0.65 / 0.8 g) | 286.9 N | 738.1 N | 1,472.3 N |
| Vertical shock (2 / 3 / 4 g) | 1,147.8 N | 3,406.5 N | 7,361.4 N |
| Crank-axis torque (0 / 50 / 100 % of 540 N·m) | 0 | 270 N·m | 540 N·m |

The two end joints (M12, 85 Nm) give 35.4 kN of clamp load each with an assumed
K = 0.2. The drive reaction in first gear, which a longitudinal engine with a
transaxle puts into its mounts about the transverse axis, is **not derived**: the
ratios, the all-wheel-drive split and the mount spacing are not registered.

## Screening criteria (#752)

Declared before any analysis, on an S355-class placeholder yield of 350 MPa:
140 MPa static (safety factor 2.5), an 87.5 MPa fatigue screen (half the
yield, safety factor 2.0, no surface, size or notch factor), 1.5 mm at the
interfaces, 10⁶ cycles. The 60 Hz first-frequency criterion is **open**: it lies
inside the 40–340 Hz firing band it was meant to avoid.

## Measurement (#753)

No specimen has been measured or scanned. Two routes exist on main: the contact
[measurement plan](measurement-plan.md) with its [request](measurement-request.md),
and since [decision 0024](../../../docs/decisions/0024-engine-carrier-interfaces-from-a-scan.md)
a contributed scan checked against [thresholds committed before any
scan](../scan-checks/thresholds.json). Public data (PET, the group 10 torque
table, vendor listings) fixes attachment counts, threads and one torque, and no
coordinate.

## Material and process (#754)

Screening outcome, not a decision: machined steel leads; LPBF aluminium and LPBF
Ti-6Al-4V are not favoured, on fatigue (aluminium has no endurance limit; as-built
LPBF surfaces), galvanic couple and galling with the steel body, build size and
cost. Mass does not decide: at equal bending stiffness, aluminium ranges from
0.50 to 1.03 times the steel mass and Ti-6Al-4V from 0.69 to 1.04 times,
depending on which section dimension may grow. The catalogue keeps the preferred
process "undecided", and [material-options.md](material-options.md) recommends
42CrMo4 quenched and tempered, or 17-4PH.

## Analysis plan (#755)

A plan, not run. Main already holds many CalculiX studies on hypothetical
geometry with assumed interfaces, none with a converged stress (the H9 to H10
energy-norm increments were 1.70 % and 2.01 % against a 1 % criterion), and a
converged gyroid cell stiffness, which is a lattice property and not a carrier
stress. The plan loads through the four central M10 attachments, supports on
the two end interfaces through the rubber mountings, bounds the unknown mount
stiffness, and asks for the convergence criterion to be committed before the
first run. No deck generator is committed (see `deck_generator` in
[fea-framework.json](fea-framework.json)).

## Review preparation (#756)

Of the six requirements of [SAFETY.md](../../../docs/SAFETY.md) section 5, the
identity is documented by the official PET and decision 0021; the specimen
measurement, the real load case, the material card, the tests and the signed
review are not met ([pathway](engineering-review-pathway.md)).

## Rules change (#758)

[Decision 0025](../../../docs/decisions/0025-engine-carrier-additive-manufacturing-admissibility.md)
proposes the conditions an additively manufactured carrier would have to meet.
It is **proposed, not accepted**: until the owner records a decision on #758,
SAFETY.md, QUALITY_GATES.md and TITANIUM.md apply unchanged, and nothing in this
workstream relies on it.

## What the reconciliation changed in the draft

The draft of 2026-11-25 was never committed. Before committing it:

- **Engine mass.** The draft had moved to 221–232 kg from forum figures for the
  normally aspirated engine, and called the 268 kg figure contradicted. 232 kg is
  the workshop manual's Carrera figure, "dry, ready for fitting", and the manual
  has no Turbo volume ([page-checked record](../../../catalog/manual/page-checked/993-workshop-manual-group0-engine-weight.json));
  the carrier is the Turbo part. The bound is back to 195–268 kg, as
  load-cases.md and the catalogue hold it, and the analysis plan's loads now come
  from the derivation instead of being typed in separately.
- **Sensitivity.** "±20 % on the share gives ±80 % on the load" divided a dynamic
  span by a static load; it is ±20 %.
- **"Equilibrium check".** Renamed: it is an arithmetic self-check, not a force
  equilibrium.
- **Interfaces.** The draft bolted the carrier to the body with four bolts and
  put the M12 preload there. PET has four central M10 bolts to the engine
  bracket and two end interfaces to the rubber mountings, which bolt to the body
  with four M8 bolts; the 85 Nm M12 joint is at the ends.
- **Material.** "Decision" became "screening outcome"; the S355 selection became a
  placeholder; the claim that aluminium and titanium are heavier than steel at
  equal stiffness held only for width-only growth, and contradicted its own
  0.45 kg titanium saving; the vehicle mass is the brochure's 1,500 kg kerb
  weight, not an assumed 1,400 kg.
- **Criteria.** The fatigue rule is stated as what it is, and the 60 Hz criterion
  is marked open instead of passed.
- **Measurement.** The draft ignored decision 0024 and its committed thresholds,
  marked D03 "partially found" from an early 911 carrier-plate stud, and listed
  suspension, brake, radiator and exhaust figures as carrier findings. Those
  figures, an external crawler's address and the forum-dataset attributions that
  fed nothing are removed.
- **Analysis.** The draft said no analysis existed and that a deck generator was
  ready. Both are corrected: the existing studies are listed, and the generator,
  whose decks CalculiX 2.21 refused, is not committed.
- **Decision number.** The draft's ADR 0024 collided with the accepted decision
  0024 on main; it is decision 0025, status proposed.
