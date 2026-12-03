# Engineering review dossier — template — 993-ENG-CARRIER-0001

A blank to be filled for one bounded revision of the carrier, when every
requirement of [SAFETY.md](../../../docs/SAFETY.md) section 5 is evidenced
([pathway](engineering-review-pathway.md)). Prefilled values are the current
screening inputs, marked as such; a reviewer may replace any of them. No
calculation, simulation or render substitutes for any section.

- **Part:** Turbo engine carrier (Motortraeger), 993 Turbo, 1995–1998, 993 115 021 53
- **Safety class:** `safety_critical`
- **Catalogue status:** `concept`
- **Bounded revision:** to be stated (geometry file, SHA-256, drawing revision)

---

## 1. Identity

| Field | Value | Source |
|---|---|---|
| Part number | 993 115 021 53 | Official PET, group 109-00, position 17 |
| Application | 993 Turbo, 1995–1998 | Official PET; [decision 0021](../../../docs/decisions/0021-engine-carrier-turbo-variant-and-v5-verdict.md) |
| Supersession | Suffix 54 listed as replacing 53; equivalence not established | Catalogue record, decision 0021 |
| Specimen identity | Anonymous specimen ID of the measured part | Admission record (decision 0019) |

Identity established by a level-A source? ☐ Yes ☐ No — explain:

---

## 2. Measured interfaces

By contact under the [measurement plan](measurement-plan.md), or by an admitted
scan under [decision 0024](../../../docs/decisions/0024-engine-carrier-interfaces-from-a-scan.md)
with its checks C1–C4 against the [committed thresholds](../scan-checks/thresholds.json).

| ID | Description | Value (mm) | Uncertainty (mm) | Method and instrument | Repeats or scan check |
|---|---|---:|---:|---|---|
| D01 | Centre distance, body-side attachments, left to right | | | | |
| D02 | Centre distance, body-side attachments, front to rear | | | | |
| D03 | Diameter, body-side attachment holes | | | | |
| D04 | Centre distance, engine-mount attachments | | | | |
| D05 | Diameter, engine-mount attachment holes | | | | |
| D06 | Height, seating plane to engine-mount plane | | | | |
| D07 | Material thickness at the attachments | | | | |
| D08 | Flatness of the seating plane | | | gauge | |
| D09 | Cross-section of the blade | | | | |

All interfaces admitted? ☐ Yes ☐ No — list what is missing:

Scan checks, if a scan was used: C1 ☐ pass ☐ fail ☐ not observable · C2 ☐ ☐ ☐ · C3 ☐ ☐ ☐ · C4 ☐ ☐ ☐ ☐ not run

---

## 3. Loads

Current screening values from [load-case-derivation.json](load-case-derivation.json):
public data and declared assumptions, **not** a real load case.

| Case | Nominal | Range | Basis |
|---|---:|---:|---|
| Vertical, bad road (Z) | 2,271.0 N | 860.8–4,600.9 N | Screening |
| Longitudinal, braking (X) | 965.2 N | 401.7–1,840.4 N | Screening |
| Lateral, cornering (Y) | 738.1 N | 286.9–1,472.3 N | Screening |
| Vertical shock (Z) | 3,406.5 N | 1,147.8–7,361.4 N | Screening |
| Crank-axis torque reaction | 270 N·m | 0–540 N·m | Screening |
| Drive reaction in first gear | not derived | | Open |
| End-joint preload, M12 at 85 Nm, per joint | 35,416.7 N | | K = 0.2 assumed |

Engine mass: 195 kg weighed (GT2 Race, without gearbox) against 268 kg
circulating, unresolved. Share carried by this carrier: unknown, bounded
30–70 %.

Loads used for the review, with their source: ________________________

Real, non-synthetic load case? ☐ Yes ☐ No — explain:

---

## 4. Material and process

| Field | Value | Source |
|---|---|---|
| Process | | Screening: machined steel leads ([screening](material-process-screening.json)); not a decision |
| Grade | | [material-options.md](material-options.md) recommends 42CrMo4 Q+T or 17-4PH |
| Yield, tensile, elongation | | Supplier material card |
| Heat treatment | | |
| Batch traceability | | |
| Process qualified by the manufacturer? | ☐ Yes ☐ No | |

Qualified material card attached? ☐ Yes ☐ No — explain:

---

## 5. Analysis

Planned in [fea-framework.json](fea-framework.json); not run.

| Case | Refinement | Stress away from singular points (MPa) | Interface displacement (mm) | Energy-norm increment |
|---|---|---:|---:|---:|
| | | | | |

- Convergence criterion committed before the first run? ☐ Yes ☐ No (commit: ______)
- Analysis on admitted interfaces? ☐ Yes ☐ No — if no, the results are not admissible here.
- Solver, version, threads, mesh and result hashes: ________________________

---

## 6. Criteria against results

Screening criteria from [acceptance-criteria.json](acceptance-criteria.json),
declared before any analysis. The reviewer confirms or replaces each one.

| Criterion | Screening value | Value used | Result | Pass / fail |
|---|---:|---:|---:|---|
| Static stress (yield / 2.5, S355-class placeholder) | 140.0 MPa | | | |
| Fatigue screen ((yield × 0.5) / 2.0) | 87.5 MPa | | | |
| Interface displacement | 1.5 mm | | | |
| First natural frequency (criterion open: inside the firing band) | 60 Hz | | | |
| Design life | 1,000,000 cycles | | | |

---

## 7. Tests

| Test | Protocol | Facility | Result | Pass / fail |
|---|---|---|---|---|
| Static proof load | | | | |
| Fatigue | | | | |
| NDT | | | | |
| Dimensional inspection against the admitted interfaces | | | | |

---

## 8. Review decision

- **Reviewer qualification:** ________________________
- **Date:** ________________________
- **Bounded revision reviewed:** ________________________
- **Decision:** ☐ Approved ☐ Rejected ☐ Conditional
- **Conditions and usage limits:** ________________________
- **Signature:** ________________________

The reviewer's identity and signed document are kept as the project decides;
personal data is not committed to this public repository.

---

## Checklist

- [ ] Identity by a level-A source
- [ ] Interfaces of an identified specimen admitted (contact or scan)
- [ ] Real, non-synthetic load case
- [ ] Qualified material card for the chosen process
- [ ] Analysis on admitted interfaces, convergence criterion committed first
- [ ] Tests for the target class
- [ ] Signed engineering review of this bounded revision
- [ ] Catalogue record updated by the project, in a new generation if its file is pinned
