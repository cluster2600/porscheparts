# Does a divider compensate for a flexible lid connection?

**The largest percentage gain still leaves a shortfall.** In the synthetic
C2 lower cell with free axial movement at the sill grips, a continuous
divider increases the response by 37.26% when the lid edges are soft.
That combination remains 4.38% below the uniform cell without a divider.
Softening the divider edges as well cuts the gain to 5.69%.

## Matched pairs

These are reaction torque × 1,369 mm / 0.001 rad, converted to N·m².
Each row compares models with the same lid, ported rear wall and fixture.
The last column uses its own row's undivided response as denominator.

| Lid edge modulus | Divider edge modulus when fitted | No divider | With divider | Gain at 30 mm pitch |
|---:|---:|---:|---:|---:|
| 100% | 100% | 1,160,086 | 1,327,694 | 14.45% |
| 100% | 1% | 1,160,086 | 1,186,483 | 2.28% |
| 1% | 100% | 808,159 | 1,109,264 | 37.26% |
| 1% | 1% | 808,159 | 854,116 | 5.69% |

Axial restraint can hide the effect. At **38 mm** pitch, the following
changes use the uniform divided cell under each restraint as reference.

| Edge modulus reduced to 1% | Free sill grips in X | Sill grips locked in X |
|---|---:|---:|
| Lid only | −16.73% | −1.85% |
| Divider only | −10.45% | −0.026% |
| Both | −35.86% | −2.06% |

The [isolated tunnel](../seams/README.md) has different loading and
restraints. In this fixture, both webs share nodes with the floor,
the bulkheads can distort, and only the sill end contours receive the
transverse displacement. Free cases pin one front grip in X. Locked cases
fix X at all sill grips. The surrounding structure carries part of the load.

## Construction and evidence

[solve.py](solve.py) reuses the [lower cell mesh](../lower_cell/cell.py)
and checks every original deck against the [uniform references](../lower_cell/result.json).
All changes are confined to material sets. Across the full length of
each selected horizontal sheet, two 30.5 mm bands at 133 ≤ |Y| ≤ 163.5 mm
receive 1% of the assumed isotropic modulus at fixed ν = 0.30. This reduces
membrane and bending stiffness together. The bands retain shared nodes at
webs and end walls. The stiff control reproduces the 38 mm free reference
after repartition. Shell thickness stays 3 mm.

The [12 new solves](result.json) cover the repartition control, nine
divided perturbations and two undivided comparisons. Across four perturbed
free cases, changing pitch from 38 to 30 mm changed response by at most
0.57%. Band resolution increased from one to two S8R elements across.
No refinement claim applies to the locked perturbations or local stresses.
The largest relative residual for work, torque or force was 2.586 × 10⁻⁷,
using a 784 mm arm for force closure.

The modulus ratios are hypothetical. No measured connection stiffness,
release, adhesive law, fastener or failure model enters the calculation.
The [floating clearance panel](../lap/README.md) cannot inherit these
results. No whole-vehicle rigidity, fit, strength or approval follows.

## Replay from the repository root

Use the [pinned local CPU image](../finite/README.md#reproduction) with a
fresh raw directory. Each job runs offline. The final test only requires
Python and the committed study files.

```sh
F=twins/964-chassis/cell-f3-20261216/mechanics/coupled
R=work/964-f3-replay/coupled
mkdir -p "$(dirname "$R")"
python3 -I -B "$F/solve.py" "$R" > "$R.json"
python3 -I -B "$F/solve.py" "$R" --replay | cmp - "$R.json"
python3 -I -B -m unittest discover -s tests -p 'test_964_f3_coupled.py'
```
