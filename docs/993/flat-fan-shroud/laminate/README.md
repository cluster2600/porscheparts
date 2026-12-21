# 993 flat fan | Stationary shroud laminate study

Keep a locally thickened all-carbon shell as the comparison article. Test a
carbon/aramid hybrid on coupons around the six runner wells and the drive
tunnel. The hybrid saves **26 g on both split and tuned layouts** and 18 g on the
low round layout. Its case depends on impact, abrasion and residual strength tests. No rotor material,
containment design or manufacturing release follows from this study.

![Split shroud with carbon field, thickened inlet and local aramid trial](zones.png)

## Material budget

The [PicoGK shrouds](../README.md) supply the footprint. The existing 4 mm
offset stays unchanged as a packaging reference. These are estimated masses
for alternate laminates on those surfaces, including the lower plate. An
eventual mould should hold the aerodynamic surface and the joint datums
fixed. A thickness change requires fresh clearance and air-passage checks.

| Geometry at 1 mm sampling | Estimated area m² | C8 only kg | C12 only kg | Zoned carbon kg | Zoned hybrid kg |
|---|---:|---:|---:|---:|---:|
| Tall | 0.757 | 1.937 | 2.906 | 2.148 | 2.126 |
| Low round | 0.657 | 1.681 | 2.522 | 1.860 | 1.843 |
| Low oval | 0.655 | 1.678 | 2.517 | 1.857 | 1.839 |
| Split | 0.700 | 1.793 | 2.690 | 2.035 | 2.009 |
| Tuned | 0.693 | 1.773 | 2.659 | 2.015 | 1.989 |

The estimate sums half the closed shell's boundary area, including half of
returns and cut edges, times each zone's cured mass per area. Centre-surface
geometry, actual ply coverage, laps, stepped ends, resin pockets, seam
bonds, isolators, inserts, seals, paint and hardware remain unresolved.
Comparing 1.5 and 1 mm sampling changes the estimates by at most 0.51%.
That is sampling sensitivity. It does not bound the larger modelling errors.
The 3.4 g difference between low round and low oval is immaterial to selection.
Check the 8 mm webs in the oval deck against the 12 mm round alternative
under clamping, vibration and temperatures from the engine. Accounting
for the wider drive tunnel and relocated sleeves adds 166 g to the
split hybrid versus low round. The tuned layout retains the split sleeves,
tunnel, inlet and reinforcement zones shown above. Increasing outlet
half-width from 74 mm to 78 mm at the middle pair and 84 mm at the four
ends removes about 20 g from the hybrid estimate. Inspect the annular sleeve
feet and the narrow outlet webs together for seal movement and ply bridging.

## Proposed coupon schedules

Each bracket runs from an outer face to the midplane. Mirror it to form
the symmetric stack. C denotes carbon/epoxy UD, A denotes aramid/epoxy UD
(Kevlar family for a possible coupon). Use 0.20 mm per cured ply as a
scenario. Zero degrees follows the coupon long edge. On a shell, fibre
steering, seams and local axes still require a drape study.

| Stack | Half-stack in degrees | Total mm | Cured kg/m² | Minimum directional D, N mm |
|---|---|---:|---:|---:|
| C8 | [C+45, C−45, C0, C90]s | 1.6 | 2.560 | 8,156 |
| C12 | [C+45, C−45, C0, C90, C−45, C+45]s | 2.4 | 3.840 | 39,090 |
| C8A4 | [C+45, C−45, C0, C90, A−45, A+45]s | 2.4 | 3.664 | 38,541 |

The inlet stays C12 for both zoned cases. At both the wells
and the tunnel, use C12 for the carbon case and C8A4 for the hybrid. All
other areas remain C8. Use these masks for material budgeting only.

* Inlet spans the top 36 mm outside radius 140 mm.
* Wells cover radii up to 44 mm above Z 6 mm. Split and tuned centres are X ±215
  and Y −118, 0 and 118 mm. Include the annular feet out to radius 34 mm.
  The original three layouts have centres X ±292 and Y −120, 0 and 120 mm.
* Tunnel covers radius 54 mm about Y above Z 6 mm. For split and tuned, start at
  Y below −87 mm and include the flare at |X| ≤ 97 mm, Y below −149 mm
  and 6 < Z ≤ 86 mm. For the earlier layouts, start at Y below −62 mm.
  The carrier must take shaft loads separately.

## What the calculation checks

The [UD material cards](../../../../twins/964-chassis/fea/laminate.py)
are generic elastic scenarios, in MPa and g/cm³, with densities 1.60 and
1.38. This study uses those same cards for both stiffness and mass. No
actual prepreg, cure, service temperature or allowables have been selected.

The [lamination solver](../../../../scripts/laminate_failure.py) forms A, B
and D. The script screens 24 base half-stack orders and 20 placements of
an extra ±45° pair for each reinforcement material, preserving the selected
base order and the outer carbon ply. For each stack it maximises the minimum
effective bending rigidity sampled every degree. It evaluates
1/(vᵀD⁻¹v), with v = (cos²θ, sin²θ, sinθ cosθ), allowing transverse
curvature and twist. Ties favour the first enumerated stack. Moving the
aramid plies to the centre limits the predicted penalty in minimum bending
rigidity to 1.4% versus C12. This metric cannot predict interface shear,
impact performance or hot/wet strength.

A simply supported strip check uses 5pL⁴/(384 Dmin) and an assumed uniform
2,203 Pa differential from the [300 mm nominal model](../../flat-fan-study/results.json).
This is a sensitivity load. The shroud wall pressure distribution and
actual unsupported spans remain unknown. At a hypothetical 120 mm span,
the linear displacement/thickness ratios are 0.456, 0.063 and 0.064
respectively. Doubling span multiplies these ratios by 16, putting all
three at or above unity. Linear predictions there cannot qualify the design.
Prioritise the spacing and shape of supports before removing plies.

## Evidence required before selection

1. Confirm the tooling side, assembly split, pressure and vibration load
   paths to case supports, attachment faces, fastener and isolation scheme.
   Check the case seals, drive motion and runner clearances against metrology.
2. Compare paired carbon and hybrid coupons with the same cure, then repeat
   after heat, moisture and oil exposure. Measure cured gauge, fibre content,
   voids, stiffness, residual strength after impact and interlaminar failure.
3. Check formed well and tunnel specimens for bridging, wrinkles and ply-end
   defects. Inspect isolated insert coupons after clamp, pull-through and
   vibration cycles. Include wet electrical isolation against metal fittings.
4. Apply the measured mounting stiffness, wall pressure map and thermal field
   to the curved shell. Check buckling, modes and fatigue and correlate against
   a restrained instrumented shroud before a reviewed rotating test.

## Replay

Python 3.12 and NumPy 2.2.6 suffice for the calculation. The optional
zone render uses VTK 9.7.1. Run from the repository root with the private
mesh directory as the argument.

```sh
D=docs/993/flat-fan-shroud/laminate
O=../work/993-shroud-20261221
python3 "$D/screen.py" "$O" > "$O/laminate-replay.json"
python3 "$D/map_zones.py" "$O"
```

[Results](results.json) include the ten mesh hashes and stiffness cards.
The script checks [input receipts](../checks.json), triangle areas, oriented
volumes, symmetry, balance, a separate quasi-isotropic membrane calculation,
mass ordering and two-resolution agreement. Use standard Python with
assertions enabled. No first-ply reserve factor was calculated in the absence
of relevant strength data.
