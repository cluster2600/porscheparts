# Torsion of one ideal closed tunnel section

The finite element calculation gives **0.42–0.48% more torsional rigidity**
than the thin-wall formula for this assumed box. The difference is small
compared with the effect of removing the closed load path in the
[section study](../result.json). Whether the lid actually transfers shear
remains an open question.

| Method | Tunnel alone, GJ (N·m²) |
| --- | ---: |
| Bredt, wall midline | 1,750,267 |
| Finite elements, stress potential (lower) | 1,757,661 |
| Finite elements, warping (upper) | 1,758,749 |

## Model and boundary conditions

At the assumed station x = 1,200 mm, take a straight rectangular tube with
330 × 267 mm outside dimensions, sharp corners and a perfectly continuous
3 mm wall. Use the [reference shear modulus](../../../material-reference-20261106/README.md)
of 23,133.28 MPa as a uniform isotropic surrogate. Subtract the two closed-path
terms in the section study to isolate the tunnel contribution for comparison.

Specify end rotations of 0 and βL over any length L with axial warping free
at both ends. Assume a constant twist rate β and traction-free inner and
outer walls. Normalise by β to solve the cross-section alone, away from end
effects. The model excludes cut-outs, joints, actual ply properties, sill
interaction and any vehicle fixture. It says nothing about peak stresses
at sharp corners, strength, whole-car stiffness or suitability for manufacture.

## Numerical checks

[section.py](section.py) uses one 0.5 mm grid, six intervals through each wall,
16,548 nodes and 28,368 linear triangles. The two formulations share the
same mesh and stiffness assembly. With coordinates (y, z) and r = (−z, y),

- Minimise ∫|∇w + r|² over continuous warping fields w for the upper estimate
  of J. Fixing one nodal value removes the arbitrary constant.
- Solve −Δψ = 2 with ψ = 0 on the outer boundary and an unknown constant c
  on the inner boundary. For the lower estimate use
  4(∫ψ + c × hole area) − ∫|∇ψ|², integrating over material. The hole adds
  twice its area to the load for c.
  This follows the [Prandtl formulation](https://mathworld.wolfram.com/PrandtlStressFunction.html)
  and the [hole boundary condition](https://www.engineeringmechanics.cz/pdf/22_1_003.pdf).

Three edge midpoints per element integrate quadratic terms. The difference
between the estimates equals the integral of squared shear-field mismatch.
The observed gap relative to the lower value is 0.062%. This measures
discretisation in floating-point arithmetic for this ideal section only.
The solver checks residuals, net shear, torque against work and the gap
identity to a relative tolerance of 10⁻⁸.

As a control, the 24 mm solid square brackets the
[rectangular series, equations 9–10](https://www.ijee.ie/articles/Vol28-1/20_ijee2530ns.pdf#page=3)
evaluated with 1,000 odd terms (J ≈ 46,640.08 mm⁴).
[Tests](../../../../../tests/test_964_f3_section.py) also compare the hollow
section against analytical trial fields using distance from the outer wall
for ψ and a multiple of yz for w.

## Replay

Run from the repository root with NumPy and SciPy. Three local runs under
the versions in [result.json](result.json) produced identical output.

```sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
(ulimit -t 30; python3 -I -B twins/964-chassis/cell-f3-20261216/mechanics/fea/section.py)
python3 -I -B -m unittest discover -s tests -p 'test_964_f3_section.py' -v
```
