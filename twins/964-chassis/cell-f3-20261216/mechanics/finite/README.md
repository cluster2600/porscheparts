# F3 finite tunnel under prescribed twist

**Resolve the bulkhead and lid connections before selecting a divider.**
With the C2 opening, adding a full-length partition increases the calculated
torsional response by **52.4%** with free axial warping and **2.2%** with
axial motion blocked at both ends. The partition adds 28.8% to the ideal
shell area in this comparison. A real bulkhead would also allow transverse
distortion. These two end conditions do not bound a real assembly.

## Results from 35 local CalculiX runs

The table reports reaction torque times length divided by relative rotation,
in N·m². This equivalent rigidity depends on the length and supports.
For each row, both support conditions use the same mesh.

| Ideal tunnel | Maximum grid interval (mm) | Free axial warping | Axially locked |
|---|---:|---:|---:|
| Continuous lid, control only | 24 | 1,750,512 | 1,752,639 |
| Lid with local opening | 18 | 376,255 | 893,394 |
| Lid with local opening and partition | 18 | 573,294 | 913,025 |
| U without lid | 24 | 176.7 | 598,210 |
| U without lid, with partition | 24 | 329,597 | 653,376 |

In the open U, restraining longitudinal displacement induces axial
stresses that resist twist. The large change in that control illustrates
how an assumed end fixture can dominate the answer. A lid in this study
transfers shear perfectly wherever it touches a web. The removable F3 lid
has no demonstrated shear connection. The uninterrupted control would
intersect the shifter tower.

**Why the prismatic estimate differs.** Extending a section through the
opening indefinitely leaves two separate lips along the whole length.
Here the hole runs only 240 mm of 1,369 mm. The closed regions before and
after it divert shear and restrict local warping even when the remote ends
are free to warp. A uniform lipped-section GJ cannot be assigned to this
finite length. Even for a uniform closed tube, shells with shared midsurface
corners approximate the 3D corner material in a continuum section.

## Geometry, material and boundary conditions

[solve.py](solve.py) verifies the digest of the F3 aperture input extracted
from the provisional USD. All lengths are millimetres. Between X = 449
and 1,818, the outer box spans Y = ±165 and Z = 197 to 464. The assumed
3 mm shell midsurfaces are at Y = ±163.5 and Z = 198.5 and 462.5. All
webs extend to the same upper midsurface, even with the lid removed. The
rectangular hole spans X = 860 to 1,100 and Y = ±133. This idealisation omits
the CAD corner rounds. A separate alternative adds a horizontal shell
at Z = 295.5 along the full length, sharing nodes with both webs.

The partition top is 17 mm below the nominal C2 rod and 43 mm below
the tower. It intersects both the C4 tube reservation and the existing
mandrel. It is absent from the baseline model. The
[sequential gauges](../lower/README.md) and [installation gaps](../lap/README.md)
test packaging. The rigidly connected idealisation below cannot be applied
to a panel with free edges. The assumed 327 mm midsurface span includes
the ideal wall connections, while the CAD panel fits between web envelopes.

S8R shells share nodes at ideal junctions. Linear isotropic elasticity
uses G = 23,133.280839 MPa, assumed Poisson ratio 0.30 and E = 2G(1+ν).
Both end contours retain their transverse shape. At the front set
Uy = Uz = 0. At the rear set Uy = −θ(z − 330.5) and Uz = θy, with
θ = 0.001 rad. For free warping, pin Ux only at the front lower
negative-Y corner to eliminate rigid axial translation. For locked
warping set Ux = 0 on both end contours. No nodal rotations are imposed.

The solver reports nodal forces in N. Sum yFz − (z − 330.5)Fy over the
rear end for T in N·mm. Report T × 1,369 / θ × 10⁻⁶ in N·m². This
represents a tunnel coupon. No floor or sill interaction, deformable
bulkhead, joint compliance, laminate properties, local strength, fatigue,
impact, donor registration or whole-vehicle stiffness is established.

## Mesh and numerical controls

- [result.json](result.json) retains three pitches per case and restraint
  (55, 35, 24 mm), with an extra 18 mm mesh for both opening cases.
  Split at every hole edge and partition line, using at least two
  elements per interval. The 24 to 18 mm changes are −0.65% and −0.29%
  for the free opening and partition cases, and −0.12% and −0.11% for
  their locked counterparts. These are successive global changes.
  There is no convergence claim for singular corner stresses.
- For the closed box with free axial warping, the 24 mm grid is 0.014%
  above the thin-wall value 4GA²t/p = 1,750,267 N·m², using midsurface
  area A and perimeter p in consistent units. The unit check allows 1%.
  The free open U must fall below 0.1% of that reference.
- Every run checks shell area, end displacement, finite nodal coverage,
  and three relative residuals. The residuals are |Tθ/(2U) − 1| using
  integrated strain energy U, the absolute unbalanced X torque divided
  by |T|, and the norm of the net end reaction multiplied by 163.5 mm
  and divided by |T|. The largest was 2.76 × 10⁻⁷ against a 10⁻⁵ limit.
- A reversed half-amplitude rotation on the free 35 mm opening must
  yield minus half the torque and one quarter of the energy to 10⁻⁵
  relative tolerance. Input deck and output DAT digests are recorded.
  A separate repeat of this mesh at full amplitude reproduced its DAT.

## Reproduction

Use Python 3 with the standard library and the retained local ARM64
CalculiX 2.21 Docker image identified in the result. The script accepts
a local copy of the aperture inputs or the sibling aperture directory
and requires the recorded digest. Each job runs offline on one CPU,
with a 3 GiB memory limit, a read-only root, a 90 s timeout and one
writable job directory. Image pulling is disabled. Each full run needs
a fresh raw directory outside the committed source tree.

From this directory, set RAW to an unused path in local scratch storage.

```sh
python3 -I -B solve.py "${RAW:?set a new scratch directory}" > "${RAW}.json"
python3 -I -B solve.py "$RAW" --replay | cmp - "${RAW}.json"
```

Replay checks the generated decks against the retained files and recomputes
the metrics from their DAT records without launching containers. To compare
a new solve with the study, check numerical values and digests separately.
The raw directories are local scratch data. The
[offline tests](../../../../../tests/test_964_f3_finite.py) regenerate
every deck and check dimensions, work and sensitivity without a solver.
