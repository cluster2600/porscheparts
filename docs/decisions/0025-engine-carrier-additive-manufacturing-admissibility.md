# ADR 0025 — Engine carrier: conditions under which an additively manufactured replacement could become admissible

## Status

**Accepted** by the project owner on 2026-12-20 for future review of the
993 Turbo engine carrier ([issue #758](https://github.com/cluster2600/porscheparts/issues/758)).
The owner adopted all eight conditions proposed on 2026-11-25. The carrier
remains a `safety_critical` concept with no approved manufacturing process.
[SAFETY.md](../SAFETY.md), [QUALITY_GATES.md](../QUALITY_GATES.md) and
[TITANIUM.md](../TITANIUM.md) apply unchanged.

The draft was written under the number 0024. That number belongs to the
accepted [decision 0024](0024-engine-carrier-interfaces-from-a-scan.md) on the
carrier's scan route, so this record takes 0025.

## Context

`993-ENG-CARRIER-0001`, the Turbo engine carrier (Motortraeger), 993 Turbo,
1995–1998, part number 993 115 021 53
([decision 0021](0021-engine-carrier-turbo-variant-and-v5-verdict.md)).

- **Safety class:** `safety_critical`: it carries the powertrain into the body
  shell, and its failure could cause loss of control.
- **Catalogue status:** `concept`. Nothing may be manufactured, fitted or
  released.
- **Geometry:** the catalogue master F0 is a hypothetical 580 × 45 × 45 mm
  blade, not the original carrier. The owner-authorised Ti-6Al-4V bionic studies
  remain concepts: V5 and V6f fail the structural screen, R9 (1.03 kg) has
  stress peaks that rise under refinement (K2: 671 to 1,028 MPa from h/2 to
  h/4), and the H-series refinements have not met their energy-norm criterion.
- **Interfaces:** none measured (`accuracy_mm: null`). No specimen has been
  measured or scanned. Since decision 0024 (accepted 2026-11-20) a contributed
  scan with three caliper checks may establish them, against thresholds
  committed on 2026-11-21 before any scan.
- **Material and process:** the historical comparison in
  [load-cases.md](../../parts/993-eng-carrier-0001/evidence/load-cases.md)
  section 6 judged metal LPBF unsuited (a 600 mm part, fatigue at as-built
  surfaces, cost against the 1,788 USD original) and machined steel the most
  probable route. [material-options.md](../../parts/993-eng-carrier-0001/evidence/material-options.md)
  recommends 42CrMo4 quenched and tempered, or 17-4PH. The catalogue keeps the
  preferred process "undecided". The
  [screening of 2026-11-25](../../parts/993-eng-carrier-0001/evidence/material-process-screening.json)
  has machined steel leading.

Issue #758 proposes an aluminium LPBF bionic lattice carrier, meant to be
lighter, cheaper and stronger than the original and to suit engines of 700 hp
and more. A failure above 700 hp is a user report; no traceable threshold for
this part number has been found (`source/pet-redo/requirements.json`). No
script, simulation or render can make such a carrier admissible under the
current rules. This record sets out what would have to exist for the proposal
to be admissible at all.

## Current rules that block the proposal

| Document | Rule | Effect on the proposal |
|---|---|---|
| SAFETY.md, opening | "A calculation never authorises manufacturing." | No analysis, simulation or render can justify building or fitting this carrier. |
| SAFETY.md section 5 | Raising a class needs identity by a level-A source, a measured physical specimen, a real non-synthetic load case, a qualified material card, the tests for the target class and, for `safety_critical`, a signed engineering review of a bounded revision. | Only the identity is documented; the other five are not met. |
| QUALITY_GATES.md | `completed_screening` never counts as `passed`. | A green analysis or CFD run is not evidence of suitability. |
| TITANIUM.md | Titanium is not relevant for a "simple plate, shaft, spacer or bracket that is easy to machine" or a "part whose bending must stay identical to that of a steel part". | Titanium is not a candidate for this part under the current guideline. |
| load-cases.md section 6 | LPBF unsuited: part larger than common beds, fatigue-critical, as-built surfaces, cost above the original. | An aluminium LPBF carrier is disfavoured for the same reasons. |

## Decision

An additively manufactured replacement for 993 115 021 53 must meet all
eight conditions below before it can leave `concept`.

1. **Interfaces of a specimen admitted.** D01 to D09 of the
   [measurement plan](../../parts/993-eng-carrier-0001/evidence/measurement-plan.md),
   the axes and mating faces, established on an identified specimen of
   993 115 021 53 by contributed contact measurement or by a contributed scan
   admitted under decisions 0019 and 0024. Estimated geometry is not admissible
   for a safety-critical part. The project still measures and buys nothing
   itself (decision 0019).
2. **A real load case.** The Turbo engine mass (195 kg weighed against 268 kg
   circulating), the share carried by this carrier rather than the gearbox
   mounts, the centre of gravity, the drive reaction at the target power in
   first gear and its lever arm, and the dynamic factors, from measurement or
   manufacturer documents. Declared assumptions may bound a screening, as in
   [load-case-derivation.json](../../parts/993-eng-carrier-0001/evidence/load-case-derivation.json),
   but they are not the real, non-synthetic load case SAFETY.md asks for.
   "700 hp" needs a torque curve and ratios before it is a load; power alone
   sets no bolt force.
3. **Material and process qualified on the machine used.** An aluminium LPBF
   alloy with a qualified material card for the named machine, powder batch,
   parameters and heat treatment. Generic datasheet values are not admissible.
   Titanium stays excluded unless TITANIUM.md is changed by its own decision.
4. **Build envelope shown.** The claimed 600 mm part must fit the named
   machine's bed with its supports, or the design must be split into joined
   sections with qualified joints, which brings back the failure site
   (cracking at joints) the replacement is meant to remove.
5. **Fatigue tests on the manufactured condition.** The family's observed
   failure is cracking, and aluminium has no endurance limit. Fatigue tests on
   the delivered surface condition, with radii, notches and joint regions
   representative of the design, not only on machined coupons.
6. **Stiffness matched to the original.** At identical geometry an aluminium
   part deflects about three times as much as a steel one (E about 70 against
   210 GPa). The design must show the original's bending stiffness at the
   interfaces, measured or computed on admitted geometry, whatever the mass.
7. **Signed engineering review.** A qualified reviewer signs off one bounded
   revision, covering loads, material, process, geometry, test results and
   usage limits. Agent or model output cannot supply it.
8. **No mass or cost claim without evidence.** "Lighter, cheaper, stronger" need
   a weighed mass, a documented cost basis including HIP and finish machining
   (supplier quotes stay outside the repository), and validated strength. They
   are design goals, not reasons to skip the conditions above.

## Consequences

- The catalogue record may name an aluminium LPBF alloy and machine, but
  only after conditions 1 to 8 are evidenced, and in a new generation of the
  record if its file is still pinned (decision 0021).
- Status changes follow QUALITY_GATES.md and decision 0024 as they stand; this
  record adds conditions and removes none.
- No analysis, topology optimisation, lattice study or render counts towards a
  condition on its own. They remain design exploration.
- Until every condition is met, the carrier stays `concept` and
  `safety_critical`, and nothing may be printed to carry load, fitted or released.

## Current screening

- The carrier stays `concept`; the preferred process stays undecided, with
  machined steel leading the screening.
- Titanium stays outside TITANIUM.md's candidates for this part, and metal LPBF
  stays disfavoured; the owner-authorised bionic studies continue as concepts.
- The [workstream summary](../../parts/993-eng-carrier-0001/evidence/workstream-summary.md)
  records the results of #751 to #756 as of 2026-11-25. References there to
  the proposed decision predate this acceptance.
- No computation, on CPU or GPU, changes any of this: a green solver run
  validates the software chain, never the part.

## What this record does not do

- It does not approve an aluminium LPBF carrier, or any carrier.
- It does not waive the `safety_critical` review.
- It does not permit manufacture from estimated geometry.
- It does not amend SAFETY.md, QUALITY_GATES.md or TITANIUM.md. The additional
  conditions apply to this part only. Changes to those documents need their
  own decisions.

## Links

- [#757](https://github.com/cluster2600/porscheparts/issues/757) carrier
  programme meta-issue;
  [#758](https://github.com/cluster2600/porscheparts/issues/758) owner decision
- Evidence for #751 to #756:
  [workstream summary](../../parts/993-eng-carrier-0001/evidence/workstream-summary.md),
  [engineering review pathway](../../parts/993-eng-carrier-0001/evidence/engineering-review-pathway.md)
- [Decision 0019](0019-accept-contributed-measurements.md),
  [decision 0021](0021-engine-carrier-turbo-variant-and-v5-verdict.md),
  [decision 0024](0024-engine-carrier-interfaces-from-a-scan.md)
- [SAFETY.md](../SAFETY.md), [QUALITY_GATES.md](../QUALITY_GATES.md),
  [TITANIUM.md](../TITANIUM.md)
