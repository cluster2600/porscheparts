# 935 | Bearing boundaries and the assembly path

This private geometry study starts from the [separate components](COMPONENT_REVIEW.md)
and their archived 0.1 mm PicoGK export. The pockets are model hypotheses.
Neither the bearing code nor its seats have been measured on the original car.
One OBJ unit is provisionally one mm. No SKF, FAG or other interchange is assumed.

## Boundary screen

The trial radial load path is wheel → carrier → outer race → rolling
elements → inner race → hub → shaft. Each race also needs axial location.
The baseline journal is Ø53.36 in retained sectors and the housing bore
is Ø69.60. The existing Ø53.8 × Ø69 × 9.65 annulus is only a clearance
solid. Its upper face is 0.37 mm below the nominal hub stop, and the carrier
has no separate lower outer-race stop. The original inner stop diameter
of 59.5 mm exceeds all three listed shaft abutment maxima.

NSK single-row deep groove dimensions in mm, retrieved 16 December 2026.
The links document the envelope and abutments only.

| Reference | d × D × B | Shaft da | Housing Da max | Fillet ra max | Main conflict at Z 14.25 |
|---|---|---|---:|---:|---|
| [6811P6](https://www.nsk.com/engineering/products/bearings/ball-bearings/deep-groove-ball-bearings/single-row-deep-groove-ball-bearings/6811p6-apn.html) | 55 × 72 × 9 | 57–59 | 70 | 0.3 | 2,401.84 mm³ inside the carrier |
| [6810](https://www.nsk.com/engineering/products/bearings/ball-bearings/deep-groove-ball-bearings/single-row-deep-groove-ball-bearings/6810-apn.html) | 50 × 65 × 7 | 52–52.5 | 63 | 0.3 | 1,287.73 mm³ inside the hub |
| [6910](https://www.nsk.com/engineering/products/bearings/ball-bearings/deep-groove-ball-bearings/single-row-deep-groove-ball-bearings/6910-apn.html) | 50 × 72 × 12 | 54–55 | 68 | 0.6 | 2,969.46 mm³ in the hub and 4,439.97 mm³ in the carrier |

All three ideal rectangular ring sections interfere. The reported volumes
ignore corner relief and internal race details. For both 50 mm bores, the
Ø50 journal would expose the four blind holes by 0.51 mm radially, from
25 − 23.25 − 2.26. The 6910 is also 2.35 mm wider than the available span.
The **6811P6 boundary** is the candidate for a packaging experiment. It
leaves a nominal radial ligament of 1.99 mm before any tolerance or fillet
allowance. Bringing nominal seat diameters to 55 and 72 would increase
journal radius by 0.82 mm and housing bore radius by 1.20 mm respectively.

## Variant B, independent of the baseline

Manifold cuts and additions on the checked PicoGK STLs are reversible copies.
The bearing envelope occupies Z 15 to 24. A Ø54.90 journal and Ø72.10
housing leave **0.05 mm inspection clearance per radius**, deliberately
preventing the model from defining either engineering fit. The trial gives
the two inner abutments Ø58, the two outer abutments Ø68. A removable
cover closes the lower end of the housing. Its attachment is unassigned.

- The trial inserts the hub from **below** the carrier before fitting the
  bearing from below. Reducing arm tips from radius 35.6 to 33.4 makes
  them pass the upper housing shoulder with 0.6 mm nominal radial room.
  The two previously relieved sectors are restored at the journal.
- At Z 18, 68.887% of a 0.2 mm wide inspection band was filled at radii
  26.4–26.6 in the original section. The new 27.2–27.4 band is complete.
  The same comparison on the upper inner abutment band at Z 24.5 changes
  from 68.889% to above 99.99%. These are material fractions.
- For a purely illustrative 0.3 mm excluded corner band, the inner and
  outer abutment annuli are 214.13 and 372.25 mm² per face. Actual bearing
  race widths, corner radii, contact pressures and contact areas remain
  unknown. Housing Da max alone does not verify separation from a cage.
- The 720-sided ring envelope, revised journal, carrier, inner retainer
  and outer cover were exported separately and checked on readback. All
  ten core pairs are below 1e-8 mm³. A 0.25 mm step from below finds no
  interference at 391 core positions. The negative control moving the hub
  from above first crosses the carrier at Z offset +26 mm.

The complete study now has 44 solids plus the open drive scan. An additional
195 changed-to-unchanged pairs give at most 2.09 × 10⁻¹³ mm³ common volume.
The 741 unchanged pairs keep their prior result after hash verification.
Thus no pair among 946 exceeds 1e-8 mm³. Against the five new solids CGAL
detected no intersections with the scan and the tested drive vertices were
outside. The full axial assembly sequence inserts the cover between the
bearing and retainer steps. It ran 15,521 FCL queries across 6,041 offsets
including separated starts, with no hit at the sampled positions. This omits
continuous motion between samples, tool access, thread engagement and any
unobserved surfaces inside the open scan.

## Limits

This geometry changes the local load paths, arm sections and retention
scheme. Do not transfer a baseline stress or dynamic result to this variant.
Measure the component markings, assembly order, both fits, axial shoulders
and seal clearances on the same specimen. Define the cover fastening and
verify fastener access, axial stack, thermal expansion, lubrication, load
history and differential ring speed before sizing. Shaft rotational speed
alone cannot establish bearing suitability if both races rotate.

## Reproduction

Use the [component environment](COMPONENT_REVIEW.md). `PRE` contains the
private `corrected`, `checks` and `input` directories. `P` is Python 3.12
and `OUT` a new private path.

```sh
umask 077
S=twins/935-horizontal-fan-cad-twin/source/component_review
"$P" "$S/bearing_fit.py" "$PRE/corrected" "$OUT"
"$P" -m unittest discover -s tests -p 'test_935_bearing_fit.py' -v
```

Keep all STL files and the detailed `bearing-screen.json` private. This
run used assembly manifest SHA-256
`a53b1d153d0af1e69f5da1e8ee40ccf4f4bf28d034c45f1ff778bd40724d5160`.
The bearing receipt SHA-256 is
`3034e23b2ebe59ef852ee0b1e4354fa0615c31b4cd70a74b1125f6fb768cce5c`.
