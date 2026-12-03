# Engineering review pathway — 993-ENG-CARRIER-0001

Issue [#756](https://github.com/cluster2600/porscheparts/issues/756). The
carrier is `safety_critical` and its catalogue status is `concept`. This page
audits it against the six requirements of [SAFETY.md](../../../docs/SAFETY.md)
section 5, which must all be evidenced, in order, before a signed review of a
bounded revision can be sought. None can be inferred from another. Under
[QUALITY_GATES.md](../../../docs/QUALITY_GATES.md), `engineering_reviewed` needs
calculations and a signed review, and `released` a complete dossier for the
risk class. Nothing on this page raises the status.

## Requirement audit

| # | Requirement | State | What unblocks it |
|---|---|---|---|
| 1 | Identity established by a level-A source | Documented, for the review to confirm | Confirm the 53/54 relationship |
| 2 | Measurement of a physical specimen | Not met: nothing measured or scanned | A contributed measurement or scan |
| 3 | Real, non-synthetic load case | Not met: screening loads only | Measured or manufacturer-documented loads |
| 4 | Qualified material card for the chosen process | Not met: no grade, no card | Grade selection on measured section and loads; a supplier card |
| 5 | Tests for the target class | Not started: no protocol | Static, fatigue, NDT and dimensional protocols |
| 6 | Signed engineering review of a bounded revision | Not possible yet | Requirements 1 to 5 |

## 1. Identity

The official Porsche PET (KAT 517 USA, hosted by Porsche, reviewed on
2026-10-02) places 993 115 021 53 in group 109-00, "Engine suspension Turbo",
position 17. An official document is level A under
[SOURCE_POLICY.md](../../../docs/SOURCE_POLICY.md), and
[decision 0021](../../../docs/decisions/0021-engine-carrier-turbo-variant-and-v5-verdict.md)
records the Turbo variant as the target. A dealer lists suffix 54 as replacing
53; geometric equivalence between them is not established and must not be
assumed.

## 2. Physical specimen

No specimen has been measured or scanned
([measurement-blocker.json](measurement-blocker.json)). The maintainer and the
owner measure nothing themselves; the interfaces wait for a contribution under
[decision 0019](../../../docs/decisions/0019-accept-contributed-measurements.md).
Two routes are open:

- contact: D01 to D09 of the [measurement plan](measurement-plan.md), with the
  short [request](measurement-request.md) for D01, D03 and D07;
- scan: [decision 0024](../../../docs/decisions/0024-engine-carrier-interfaces-from-a-scan.md)
  lets an admitted scan establish D01 to D07, the axes, the mating faces and the
  blade, checked by three caliper readings against the
  [thresholds committed before any scan](../scan-checks/thresholds.json).

The review needs each dimension with its value, uncertainty, method and
instrument, and the admission record of the contribution.

## 3. Load case

[load-case-derivation.json](load-case-derivation.json) holds screening loads:
public data plus declared assumptions. They are not the real, non-synthetic load
case requirement 3 asks for. Open:

- the Turbo engine mass: 195 kg weighed for a complete GT2 Race unit without
  gearbox, against a circulating 268 kg with no source or scope
  ([load-cases.md](load-cases.md) section 1);
- the share of that weight carried by this carrier rather than by the gearbox
  mounts (bounded 30 to 70 %), and the centre of gravity;
- the drive reaction in first gear and its lever arm; the 540 N·m crank torque
  about the crank axis is not that reaction;
- the tightening torques of the four central M10 bolts and of the M8 mounting
  bolts, and the stiffness and preload of the two rubber mountings;
- every dynamic factor, which is declared, not measured.

## 4. Material card

[material-process-screening.json](material-process-screening.json) has
machined steel leading, and LPBF aluminium and LPBF Ti-6Al-4V not favoured. It
is a screening outcome, not a decision: the catalogue keeps the preferred
process "undecided". [material-options.md](material-options.md) recommends
42CrMo4 quenched and tempered, or 17-4PH for corrosion. The original material,
heat treatment and joint construction are unknown. The review needs a selected
grade, a supplier material card with yield, tensile strength and elongation, the
heat treatment, and batch traceability.

## 5. Tests

No protocol exists. The review needs:

- a static proof-load test with measured displacement at the interfaces;
- a fatigue test with stated amplitude, mean, R-ratio and cycle count, on the
  manufactured condition;
- an NDT plan for crack detection;
- a dimensional inspection against the admitted interfaces;
- the test facility and its qualification.

## 6. Signed review

The review covers one bounded revision: loads, material, process, geometry,
test results and usage limits, signed by a qualified engineering reviewer. Agent
or model output cannot supply it. The headings the dossier must fill are in
[review-dossier-template.md](review-dossier-template.md).

## Open items

| Item | Issue | State |
|---|---|---|
| Interfaces of a specimen | #482, #753 | No contribution received |
| Turbo engine mass, carried share, drive reaction | #751 | Open |
| Acceptance criteria basis, first-frequency criterion | #752 | Declared; the frequency criterion is open |
| Steel grade and material card | #754 | Open |
| Analysis on measured interfaces | #755 | Planned, not run ([fea-framework.json](fea-framework.json)) |
| Test protocol | #756 | Not started |
| Additive-manufacturing admissibility | #758 | [Decision 0025](../../../docs/decisions/0025-engine-carrier-additive-manufacturing-admissibility.md) proposed, not accepted |

The catalogue status stays `concept`. Nothing is manufactured, fitted or
released.
