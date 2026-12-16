# 935 fan | Isolated blade in rotation

16 December 2026 · Reduced-order sensitivity on the [component study](COMPONENT_REVIEW.md)

The present wheel is a reconstructed hypothesis, including the blade faces
and root. It does not qualify for stress acceptance or speed limits.
This calculation asks how centrifugal tension changes a cantilever estimate
under a fixed-root assumption. It does not compute a wheel mode.

## Section check

A 360-sided cylinder with a 92 mm nominal outer radius cuts the audited
wheel into nine isolated blades of 18,462.35–18,462.45 mm³ each.
Select the blade reaching furthest in positive X. Unwrap its vertices in
radius, polar angle and Z around the blade's mean angle. Intersect each
oriented triangle with constant radius in this coordinate system by linear
edge interpolation. Integrate the closed contours in circumferential arc
length and Z to obtain area, centroid and the full central second moment
matrix. The integrated blade volume checks this approximation.

| Radial cells | Volume, mm³ | Error vs cut solid | AlSi10Mg first mode at rest, Hz |
|---:|---:|---:|---:|
| 8 | 18,454.42 | −0.04295% | 3,831.9 |
| 16 | 18,459.98 | −0.01284% | 3,838.9 |
| 32 | 18,461.44 | −0.00494% | 3,840.6 |

## Spin scenarios

The radial Euler–Bernoulli model has two coupled transverse directions.
Cubic Hermite interpolation uses the section inertia matrix at each cell
midpoint. Consistent mass and geometric stiffness integrate with four Gauss
points per cell. The outboard tension is the integral of density times area
times radius times angular speed squared. Subtract the tangential centrifugal
softening term. Fix displacement and slope at radius 92 mm and leave the
tip at 135.246 mm free. Calculations use SI units and the three
[unqualified material cards](../fan-alloy-comparison-f0/materials.json).
The 12-cell constant section control recovers both first bending frequencies
of a uniform cantilever within 0.001% and its analytical radial load.

| Shaft rpm | 1× / 9×, Hz | AlSi10Mg, Hz | WE43, Hz | Ti-6Al-4V, Hz |
|---:|---:|---:|---:|---:|
| 0 | 0 / 0 | 3,840.6 | 3,682.1 | 3,750.4 |
| 3,000 | 50 / 450 | 3,841.9 | 3,683.5 | 3,751.8 |
| 6,000 | 100 / 900 | 3,846.0 | 3,687.8 | 3,756.0 |
| 9,000 | 150 / 1,350 | 3,852.8 | 3,694.9 | 3,762.9 |
| 12,000 | 200 / 1,800 | 3,862.3 | 3,704.8 | 3,772.6 |

The last two grids differ by at most 0.045% in first frequency. The
maximum relative eigenpair residual is 3.37e−6. At 12,000 rpm the
integrated radial loads per blade are 8.84, 6.06 and 14.57 kN respectively.
Dividing these by the first cell's area gives nominal averages of 19.77,
13.55 and 32.58 MPa. They exclude the actual root transition, local
concentration, bending and fatigue. The loads scale with rpm squared.

The first surrogate frequency lies above 1× and 9× throughout the sample.
These are reference orders only. The 43 mm span is shorter than the chord.
The radial approximation neglects shell action, cross-sectional warping,
transverse shear, rotary inertia, centroid sweep, gyroscopic coupling and
the compliance of the root, wheel and bearings. Discretization convergence
does not resolve these biases. A prestressed shell or solid wheel model
and measured modal response are needed before identifying resonances.

## Replay

Use the environment in the component study, corrected assembly directory
`A`, Python executable `P` and a new private output folder.

```sh
umask 077
"$P" -m unittest discover -s tests -p 'test_935_blade_spin.py' -v
"$P" twins/935-horizontal-fan-cad-twin/source/component_review/blade_spin.py \
  "$A" twins/fan-alloy-comparison-f0/materials.json "$OUT/blade"
```

Private result.json SHA-256
`bed0f92a7dd38a832b34b6cada3763041ad277e3f0912731016008a142b0201c`.
