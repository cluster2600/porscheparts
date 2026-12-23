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
| Four M10 bolt holes | rectangle, 96 × 46 mm (V5) or 100 × 40 mm (V6f) | **open**; not a rectangle |
| Bar seen from above | flat | **bowed**, amount open |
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
  that look like welds. The bar is bowed, and the upper two bolt holes stand further
  apart than the lower two.

## What this means for earlier results

- Each end tube moves 94 mm further out, so the same load bends the bar more.
- In the linear studies the case names were swapped. The old `longitudinal` case is the
  vertical load, the old `gravity` case is the front-to-back load, and the `yaw` case of
  V6f and later is the crank torque. The old `combined` case pairs a front-to-back load
  with a twist about the vertical axis, so it has to be run again.
- Masses, deflections and stresses of the 560 mm studies stay as records of method. They
  do not describe this part.

## Why the bolt pattern stays open

The PET study and issue #482 say not to scale the PET perspective or vendor photographs
into dimensions, and to keep unmeasured values null. This folder follows that. The next
study has to treat the pattern as a parameter, or wait for a contributed measurement or
scan (decisions 0019 and 0024).

Also unknown: which way the open side faces, how far the bar is bowed, sheet thickness,
tolerances, material grade and clearances.

## Check

```bash
python3 -m unittest tests.test_993_carrier_study_inputs_20261223
```
