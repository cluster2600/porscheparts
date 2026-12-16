# 935 rotor rear pass registration trial

**Rejected on 2026-12-16.** Keep the original coordinates and
[`H-BACK-REGISTRATION`](hypotheses.json) open. The private rotor OBJ has
624,492 vertices and 1,240,465 triangles in a merged mesh. It provides no
reliable acquisition pass labels. A rear-facing surface, a low Z coordinate or
a feature name cannot establish which pass acquired a vertex. The two groups
of eight protrusions may be distinct fasteners. The scan does not establish
one-to-one through connections or the function of either crescent pad.

## Method

[`back_pass.py`](source/back_pass.py) checks the pinned SHA-256 before parsing
the OBJ without a cache. It uses [the existing fan frame](params/frame.json)
for fixed selection windows and reporting. That convention was derived from
the entire scan. The split below tests a new transform within that convention,
without providing an independent acquisition.

Eight sectors start at −15° and span 45° each. Even sectors supply the fit.
Odd sectors supply the primary check. Membership is fixed before moving any
points. Each annulus excludes the central ±11° of a sector, reserved for the
candidate head or tail. Both sides get their own robust plane fit and drum
radius with linear draft along that plane’s normal. The trial assumes parallel
annuli, coaxial drums and paired angular locations. A soft-L1 scale of 0.1 mm
controls the fits. The scale is a numerical setting. Independent axial
translation is unknown, so the rear annulus centre retains its depth along
the front normal. The median paired rotation supplies clocking.

The JSON stores a rigid 4×4 matrix and its inverse for column vectors in fan
coordinates. The code uses copies of selected points and the saved pad
outlines only. It never writes geometry. Every length below uses the owner's
declared millimetre scale, pending calibration.

## Primary check

All four held-out RMS errors must decrease for the candidate to remain under
consideration. Differences below 1e-9 mm count as ties. The comparison uses
the same rear points and reference before and after. For the bore control,
a separate algebraic circle fitted to front sectors at Z −9 to −3 mm predicts
the lower bore at Z −20 to −15 mm. Neither slice enters the registration fit.

| Error | Held-out support | Before, mm | Candidate, mm |
| --- | ---: | ---: | ---: |
| Rear annulus height relative to the parallel plane | 2,430 vertices | 0.3465 | 0.1297 |
| Rear drum radius relative to the front axis, allowing rear draft | 5,624 vertices | 0.4747 | 0.3329 |
| In-plane separation of head and tail vertex means | 4 pairs | 3.9386 | 0.5106 |
| Lower bore radius relative to the upper circle | 352 vertices | 0.4965 | 0.5094 |

The bore worsens. Coverage is uneven, with 23 to 146 lower bore vertices per
held-out sector. The result does not identify which pass owns the bore.
Excluding the bore after seeing the result would remove the independent
continuity check. The drum also shows a small increase in absolute error at
the 95th percentile, from 0.8943 to 0.8984 mm.

The rejected trial tilts by 0.523°, clocks by −4.763° and moves the rear
annulus centre by (+0.314, +0.210) mm in XY. Omitting one fitting sector at a
time gives 0.493–0.571° of tilt and −4.816° to −4.694° of clocking. This
describes sensitivity to the selected sectors. It excludes scanner, scale,
pass assignment and correspondence uncertainty.

The mean points of the [two pad outlines](params/features.json) would move
1.622 and 2.337 mm. Individual outline vertices would move 0.928–3.428 and
1.870–3.781 mm respectively. Omitting one sector changes a candidate vertex
by up to 0.071 and 0.084 mm. The outlines use the existing estimated face
heights. These shifts confer no measured position or mating dimensions.

## Reduced alternatives

An exploratory comparison enabled each nonempty combination of tilt,
centering and clocking. With centering disabled, rotations pivot on the rear
annulus centre. Each trial also ran with odd and even sectors exchanged.
These tests reuse the data. None of the seven combinations improved every
criterion on both splits. Tilt alone increased bore RMS to 0.4992 mm.
Tilt with clocking and no centering barely improved it to 0.4959 mm, then
worsened it from 0.3318 to 0.3439 mm on the exchanged split. A pass-specific
correction needs separately traceable acquisitions or shared measured
datums, including the axial relationship.

## Local replay

Set `OBJ` to the private original rotor and `OUT` to a private output folder.
The run used Python 3.12.13, NumPy 2.5.5, SciPy 1.18.1 and Matplotlib 3.11.2.
A successful command writes the diagnostic even when the candidate is rejected.

```sh
python twins/935-horizontal-fan-cad-twin/source/back_pass.py "$OBJ" "$OUT"
python -m unittest discover -s tests -p 'test_935_back_pass.py'
```

Keep `back_pass.json` and `back_pass.png` private. The report records input and
script hashes, original and reduced transforms, sector results and sensitivity.
The synthetic tests require no specimen data.
