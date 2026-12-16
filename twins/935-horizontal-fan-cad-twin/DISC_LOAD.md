# 935 flexible disc | Clearance and elastic sensitivity

16 December 2026 · Private [component study](COMPONENT_REVIEW.md) · Hypothesis only

## What transmits torque?

The proposed path is hub → studs A/C → sleeves → disc → sleeves → studs
B/D → carrier. The observed shaft does not establish these attachments.
The PicoGK solids have open clearances, unknown fastening preload and no
verified sleeve bond. Without friction, preload or bonding the centred
model cannot develop a restoring torque before contact. It supplies no
measured stiffness or torque capacity.

The midpoint cuts of all four sleeves, studs and disc bores show minimum
radial clearances of 0.2688–0.2689 mm at the disc and 0.3189–0.3191 mm at
the studs. The mean stud radius is 27.47995 mm. With circular parts and
equal sharing by the opposed pairs, the relative rotation from the centred
position to simultaneous engagement is `4 asin(gap / (2 radius))`. This
gives 1.126° for a sleeve locked to its stud (nominal gap 0.27 mm) or
2.460° for freely floating sleeves (0.27 + 0.32 mm). The model excludes
motion at the stud bases. These are one-sided geometric scenarios.

In a separate rigid rotation test sampled every 0.5° starting at zero,
the hub and carrier first cross at ±40°. The straps first cross at +43°
and −42.5°. Only these two pairs are tested. The angles are collision
witnesses and give no allowable twist.

## Bonded limit

For sensitivity only, close all clearances by rigidly attaching each hole
boundary to its respective shaft. Impose the infinitesimal tangential
displacement field of a rotation about Z on A/C and hold B/D fixed.
The free inner window and outer disc perimeter are traction free.
A prismatic extrusion of the 9.5 mm midsection differs in volume from the
audited STL by +0.024%. Simplify its planar contours by 0.01 mm and mesh
them with Gmsh. Solve isotropic plane stress with constant-strain triangles
and sparse direct elimination. This reduces a relatively thick part to 2D
and omits axial confinement, friction, centrifugal loading, damping,
viscoelasticity, reinforcement and finite strains.

The reference material is hypothetical, E = 10 MPa and ν = 0.49. The
reaction moment per radian converts from N mm to N m. A uniaxial patch
has a known force and energy and an infinitesimal rigid rotation costs
zero strain energy. The tests exercise both properties.

| Maximum edge target, mm | Triangles | Torsional stiffness, N m/rad |
|---:|---:|---:|
| 0.8 | 8,168 | 50.0014 |
| 0.4 | 30,521 | 49.9554 |
| 0.2 | 96,466 | 49.9423 |

The final change is 0.0262%. Relative torque imbalance, resultant-force
imbalance and free residual are each below 2e−12. The finite-element
results are numerically repeatable within the model assumptions.

| Trial torque, N m | Equivalent tangential force per pin, N | Twist at E = 5 MPa | 10 MPa | 20 MPa |
|---:|---:|---:|---:|---:|
| 5 | 90.98 | 11.47° | 5.74° | 2.87° |
| 10 | 181.95 | 22.94° | 11.47° | 5.74° |
| 20 | 363.90 | 45.89° | 22.94° | 11.47° |

Force is T/(2r) for a pure opposed couple. Twist is the formal linear
extrapolation T/K. At 10 N m and 10 MPa, the area-weighted RMS norm of
the in-plane infinitesimal strain tensor reaches 13.59%, outside a
credible small-strain interpretation. At 20 N m and 5 MPa the calculated
angle would already cross the two rigid jaws. Exclude these extrapolations
from load ratings and design limits. Bonded K is only a sensitivity input
for infinitesimal vibrations. The clearance model requires separate
contact dynamics. Measure torque versus relative angle with backlash,
hysteresis, temperature and preload before selecting a physical model.

## Replay

Use `A` for the corrected assembly directory and `P` for the Python
executable from the component study. Gmsh 4.15.2 and trimesh 5.1.0 are
also required. Use a new private output folder.

```sh
umask 077
"$P" -m unittest discover -s tests -p 'test_935_disc_load.py' -v
"$P" twins/935-horizontal-fan-cad-twin/source/component_review/disc_load.py "$A" "$OUT/disc"
```

The private result.json SHA-256 is
`5a4e389da1dcfeae5964f23604530a3b4f2540fc26d8ddbffbfb1e24a109f30e`.
Its field.npz stores the fine mesh, displacements per radian and the
element strain tensor norm per radian. The receipt includes the field hash.
