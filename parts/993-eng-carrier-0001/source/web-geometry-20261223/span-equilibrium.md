# Turbo carrier support reactions at the corrected span

25 December 2026 · [#797](https://github.com/cluster2600/porscheparts/issues/797)
· 993 115 021 53 · concept only

At **748 mm**, the assumed 2,000 N gravity case gives **1,000 N upwards at
each end**. The combined case gives **863.636 N** and **3,136.364 N**.
Reversing its torque exchanges those reactions. These are hand calculations
for the declared loads on an ideal support line.

## What the calculation represents

The [PET study](../pet-redo/README.md) identifies the engine bracket, four
central fasteners, carrier, two end mountings and body attachments. Replace
the bracket action with a resultant at the midpoint of a line between two
point supports. Both supports transmit forces only. This idealisation
omits offset, compliance, preload and load sharing with the gearbox.
It uses no blade, bolt pattern, bend or photo dimensions.

The [corrected inputs](study-inputs.json) use the
[body reference P16](../../../../catalog/measurements/MEAS-MANUAL-993-BODY-DRAWING-20261104.json)
as a span assumption. The 740–760 mm interval is a study range. The
body drawing's ±1 mm cannot establish carrier tolerances.
The [original load cases](../bionic-20261011/study-v5.json) supply only
scenario magnitudes. The change of frame maps (x, y, z) to (x, z, −y)
for forces and moments. Gravity now acts along −Y in the plane of the pad.
Z is normal to the pad. Its orientation on the car is unresolved, so check
both signs of the longitudinal force and crank torque.

## Hand calculation

Call the supports A at X = −L/2 and B at X = +L/2. Forces are in N, lengths
in mm and couples in N mm. The six cases have zero moments about X and Y.
Taking moments about A gives `L·By + (L/2)·Fy + Mz = 0`. Force balance
gives `Ay = −Fy − By`. The other reactions satisfy `Az = Bz = −Fz/2`
and `Ax + Bx = −Fx`. Statics alone cannot split the axial reaction.

Each span column gives **Ay, By** in N. The signs refer to forces on the
carrier. A negative reaction would need restraint in this idealisation.
No capacity to provide that restraint has been established.

| Case | Fy | Fz | Mz | Ax + Bx | Az = Bz | 740 mm | 748 mm | 760 mm |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| gravity | -2000 | 0 | 0 | 0 | 0 | 1000, 1000 | 1000, 1000 | 1000, 1000 |
| shock | -4000 | 0 | 0 | 0 | 0 | 2000, 2000 | 2000, 2000 | 2000, 2000 |
| longitudinal | 0 | -2000 | 0 | 0 | 1000 | 0, 0 | 0, 0 | 0, 0 |
| longitudinal reversed | 0 | 2000 | 0 | 0 | -1000 | 0, 0 | 0, 0 | 0, 0 |
| lateral | 0 | 0 | 0 | -2000 | 0 | 0, 0 | 0, 0 | 0, 0 |
| stock_torque_reference | 0 | 0 | -540000 | 0 | 0 | -729.730, 729.730 | -721.925, 721.925 | -710.526, 710.526 |
| stock_torque_reference reversed | 0 | 0 | 540000 | 0 | 0 | 729.730, -729.730 | 721.925, -721.925 | 710.526, -710.526 |
| combined | -4000 | 0 | -850000 | 0 | 0 | 851.351, 3148.649 | 863.636, 3136.364 | 881.579, 3118.421 |
| combined reversed | -4000 | 0 | 850000 | 0 | 0 | 3148.649, 851.351 | 3136.364, 863.636 | 3118.421, 881.579 |

For example, at L = 748, the combined case gives
`By = 2000 + 850000/748`. The torque contribution decreases with span.
Under gravity alone the reactions stay constant, while the midspan bending
moment magnitude `1000·L/2` increases from 370,000 through 374,000 to
380,000 N mm. These formulas apply throughout the study interval.

The [independent check](../../../../tests/test_993_carrier_span_equilibrium.py)
reads the table and balances forces and moments about the midpoint for all
27 combinations. Run `python3 -m unittest tests.test_993_carrier_span_equilibrium`.

[ADR 0021](../../../../docs/decisions/0021-engine-carrier-turbo-variant-and-v5-verdict.md)
still applies. V5 failed its screen. [#482](https://github.com/cluster2600/porscheparts/issues/482)
still needs D01–D09 and reviewed loads. This calculation establishes no
individual fastener loads, fit, strength, fatigue life or manufacturing approval.
