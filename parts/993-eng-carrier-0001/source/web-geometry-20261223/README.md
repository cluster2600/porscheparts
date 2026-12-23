# Corrected study inputs from public evidence — 23 December 2026

> [!CAUTION]
> These are assumptions for concept studies, not measurements. No specimen of
> 993 115 021 53 has been measured or scanned, D01 to D09 stay open, and the part stays
> `safety_critical` and `concept`. Nothing here supports fit, strength or manufacture.

The V5 and V6f studies, and the later candidates that keep V6f's interfaces, share three
wrong inputs: the bar is too narrow, the bolt pattern has no source, and gravity acts in
the wrong direction. This folder sets the inputs for the next study. The old files are
unchanged.

## What changes

| Input | Until now | From now on |
|---|---|---|
| Distance between the end tubes | 560 mm | **748 mm**; cover 740 to 760 |
| Four M10 bolt holes | rectangle, 96 × 46 mm (V5) or 100 × 40 mm (V6f) | **not a rectangle: 139.5 mm apart at the top, 136 mm at the bottom, rows 58.5 mm apart**; estimated from photographs |
| Bar seen from above | flat | **bent: the middle stands 19 mm out of line with the end tubes**; estimated from photographs |
| Upper end of each tube | one round bore, 13.5 mm | **opening with two flats**, size open |
| Gravity | through the thickness of the pad | **in the plane of the pad** |
| Crank torque | about the axis of the end tubes | **about the direction of the four bolts** |

[study-inputs.json](study-inputs.json) holds the values, the load cases in the corrected
directions and the reason for every open item.

## Evidence

- **Width.** The 993 body drawing gives 748 ± 1 mm between the two engine support
  references ([record](../../../../catalog/measurements/MEAS-MANUAL-993-BODY-DRAWING-20261104.json),
  P16). That the end tubes stand equally far apart is an assumption. A carrier for
  1965–89 cars is [sold with a stated 755 mm between its
  bearings](https://www.mhteile.com/porsche-911-motoraufhaengung), which fits.
- **Direction.** Porsche's parts catalogue (PET 109-00) draws the mount's stud pointing
  down into the end tube, with its nut below. The carrier stands on edge and the four
  bolts enter it horizontally. Only the arrangement is read from the drawing, no size.
- **Shape.** The photographs of the FVD listing, linked in the
  [PET study](../pet-redo/README.md), show a folded sheet with a flange along both long
  edges. At each end a tube sits between the sheet and an inner plate, joined by seams
  that look like welds. The bar is bent, and the upper two bolt holes stand further
  apart than the lower two.

## What this means for earlier results

- Each end tube moves 94 mm further out, so the same load bends the bar more.
- In the linear studies the case names were swapped. The old `longitudinal` case is the
  vertical load, the old `gravity` case is the front-to-back load, and the `yaw` case of
  V6f and later is the crank torque. The old `combined` case pairs a front-to-back load
  with a twist about the vertical axis, so it has to be run again.
- Masses, deflections and stresses of the 560 mm studies stay as records of method. They
  do not describe this part.

## Bolt pattern and bend: estimates from photographs

Issue #482 and the PET study say not to scale the PET perspective or vendor photographs
into dimensions. The owner made one exception on 23 December 2026, for these two groups of
values and for concept studies only
([decision 0026](../../../../docs/decisions/0026-engine-carrier-photo-estimates-in-concept-studies.md)).

| Value | Estimate, mm | Margin (2 sigma) | A study starts from | and covers |
|---|---:|---:|---:|---|
| Upper pair of bolt holes, apart | 139.7 | 0.5 | 139.5 | 137.5 to 142.5 |
| Lower pair of bolt holes, apart | 135.8 | 0.9 | 136 | 133 to 139 |
| The two rows, apart | 58.5 | 0.9 | 58.5 | 56.5 to 60.5 |
| Middle of the group above the middle of the end tubes | 3.1 | 1.7 | 3 | 1 to 5 |
| Middle of the group sideways, away from the arm with the two small holes | 4.5 | 3.3 | 0 | 0 to 8 |
| Central pad to the line between the end tubes | 19.0 | 2.3 | 19 | 16 to 22 |
| Arms start to lean, from the centre | 130 | 12 | 130 | 116 to 145 |

- **They are not measurements.** The photographs carry no scale. It comes from the 748 mm
  between the end tubes, itself an assumption, and every value changes with it.
- The end tubes stand on the flat side of the pad. The folded edges point the other way.
- The bolt group seems to sit a little off centre, by about 1 to 8 mm. A study starts from
  a centred group and covers the whole shift.
- Where the lean starts was read from two small holes that only one arm has. The other
  arm is assumed to be the same.
- The first measurement or scan admitted under decision 0019 or 0024 replaces all of them.

Still unknown: which way the open side faces on the car, sheet thickness, depth of the
folded edges, tube sizes and openings, tolerances, material grade and clearances.

## Check

```bash
python3 -m unittest tests.test_993_carrier_study_inputs_20261223
```
