# F3 tunnel closure and heat diffusion

**Design decision.** Keep a separate load path around the shifter aperture under
review. A removable cover has no demonstrated shear transfer. Counting it as a
continuous structural wall would give a large and unverified stiffness credit.

## Two ideal section cases

The [interface audit](../interfaces.json) leaves the vehicle frame unregistered.
This calculation uses the [F3 packaging dimensions](../parameters.json) as
rectangular envelopes at the assumed X = 1,200 mm station. The two sills are
155 × 215 mm each from Z = 163 mm. The 330 × 267 mm tunnel starts at Z = 197 mm.
All three ideal boxes have a separate bottom wall. Each wall is an assumed
3 mm for this calculation, independent of the CAD envelope thickness. The
screen rejects dimensions below 20 wall thicknesses as a modelling precaution.

| Tunnel idealisation | Closed-path GJ (MN m²) | Axial EI about Y (MN m²) |
|---|---:|---:|
| Fully connected lid | 2.542 | 4.896 |
| Lid omitted, webs and base retained | 0.792 | 3.019 |

[screen.py](screen.py) uses the [elastic reference](../../material-reference-20261106/README.md)
as a uniform membrane surrogate. For a common twist rate, each closed path
contributes 4 G A² t / p, with midline area A, perimeter p and thickness t.
The open tunnel receives zero **closed-path** credit. Its own strip torsion
and warping are outside the model. For uniform bending curvature, axial strips
share a neutral axis and contribute E times their second moments including
parallel-axis offsets. EI here describes beam action from longitudinal strain.
The wall laminate bending matrix remains unknown.

These are terms per section. No vehicle stiffness in N m/degree follows.
Neither case resolves the actual opening, joints, restraint, sill transitions,
surrounding floor, roof or load introduction. No local stress or strength
margin is calculated. The next comparison needs a measured attachment layout,
a model of cover and bypass shear transfer, and a correlated reference test.

## Thermal check before process modelling

A one-dimensional inert slab starts at zero with both faces held at one from
time zero. Temperature is the fraction of that step. At the same diffusivity
times elapsed time of 1.8 mm² the 3 mm mid-plane reaches 82.32%, compared
with 22.77% for a hypothetical 6 mm overlap. This shows why a thicker region
merits a separate temperature measurement.

The forward Euler grid uses 0.0375 mm spacing and diffusivity × time step /
spacing² = 0.4. For full thickness H, define Fo = diffusivity × time / H².
At the centre the exact Fourier series is
`1 − (4/π) Σ (−1)^k exp(−(2k+1)² π² Fo) / (2k+1)`.
The [six samples](result.json) agree with its first 16 terms within 0.0002
of the unit step. Doubling thickness requires four times the elapsed time to
reach the same centre fraction in this idealisation.

No resin, physical diffusivity, temperatures or cycle were selected. A process
simulation still needs tool contact, bag-side boundary conditions, heat of
reaction, calibrated kinetics and independent instrumented panel results.
Neither a manufacturing instruction nor a release decision follows.

## Replay

From the repository root, using Python 3 and its standard library only.

```sh
python3 twins/964-chassis/cell-f3-20261216/mechanics/screen.py
python3 -m unittest discover -s tests -p test_964_f3_mechanics.py
```

The [tests](../../../../tests/test_964_f3_mechanics.py) independently subtract
the hollow volume in section, check torsional compliance from strain energy,
check thermal similarity and require the retained numerical result to replay.

## Woven net on the left sill shoulder

[drape.py](drape.py) reads the [C2 STEP](../../../../parts/964-central-cell-f3/derived/cell.step)
and takes the convex 54 mm radius at the rear upper end of `Sill_L` as a
provisional contact surface. The [kinematic draping tool](../../../../scripts/kinematic_draping.py)
passed its 24 existing controls. Starting at the face centre, it placed two
36 × 36 mm square nets with a 3 mm chord step. Both runs placed all 169 crossings
and 144 cells. Every crossing was checked against the bounded STEP face.

| Warp from +Y | Maximum absolute shear | Maximum distance from ideal unrolled grid |
|---|---:|---:|
| 0° | Below 0.000001° | 0.00232 mm |
| 30° | 0.00829° | 0.00391 mm |

A cylinder unrolls without shear. The [small residuals](drape.json) measure
discrete chord error on a developable patch. At 0° the analytical arc excess
over six chords independently reproduces the grid error. This woven-net check
is separate from the unidirectional material reference. It does not cover
adjacent faces, corners or the complete mould. No fabric, locking angle,
friction or force model is available to predict wrinkles or bridging.

Replay the CAD calculation with build123d 0.11.1 and NumPy 2.0.2. Routine
standard-library tests check the retained file hashes and analytical control.

```sh
python3 twins/964-chassis/cell-f3-20261216/mechanics/drape.py
```

## Local female mould segment and release

[tool_patch.py](tool_patch.py) cuts a provisional tool block against that
same upper fillet in the C2 STEP. The projected footprint covers X = 1,727
to 1,775 mm and Y = 678 to 741 mm. The flat back sits at Z = 780 mm. The
reopened STEP solid has a concave R54 cavity with 3,799.066 mm² of common
face area and zero computed common volume with the sill. The
[STEP checker](../check_step.py) detects the 756 mm³ interference introduced
by moving the segment 0.25 mm downwards as a negative control.

The single straight withdrawal translates the tool by (0, 200, 24) mm.
Across this entire X interval the sill contact face is the upper cylindrical
graph Z(X). It continues at the same height across Y to the outer edge. At
fraction f of the pull the tool underside therefore sits 24 f mm above that
graph at each X where their footprints still overlap. The footprints
separate once 200 f exceeds 109 mm.

The [release check](tool_patch.json) extrudes the complete end profile along
+Y and extends the back in +Z. This volume contains every tool position on
the path. Only the sill touches that conservative envelope. The nearest of
the other 19 C2 study solids is the left roof member at 15.577 mm. At the
end the tool clears all 20 solids by at least 92.031 mm. These are geometric
checks on unregistered packaging solids. They omit adjacent tools, cure
shrinkage, thermal expansion, bagging, release forces and handling. No
complete mould or production geometry follows.

Replay with the same CAD environment and a fresh STEP output path.

```sh
python3 twins/964-chassis/cell-f3-20261216/mechanics/tool_patch.py work/sill-tool.step
```
