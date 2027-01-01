# 993 Turbo engine carrier in one PicoGK build

**1 January 2027 · 993 115 021 53 · Unmachined concept**

A single PicoGK calculation produces the central web, four raised bolt landings,
two tapered arms, return flanges and end stock. A nominal build and export
took **4.20 s at 0.50 mm** and **23.97 s at 0.25 mm** on the study Mac.
These timings exclude compilation, surface checks, slicing and mechanics.
A [second build from the Mac launcher](carrier-span-20261230/repeat.json)
took **24.76 s** for the same 0.25 mm step. The original and repaired STLs
each matched their respective references byte for byte. The two OpenVDB
files differ only within the 36-byte file identifier. Everything before
byte 21 and from byte 57 onwards matches, counting from zero.

![PicoGK stock viewed from the open side, with four raised landings and two solid ends](carrier-span-20261230/studio.png)

[Rebuild the study](../../parts/993-eng-carrier-0001/source/picogk-span-20261230/README.md) ·
[Read the design inputs](../../parts/993-eng-carrier-0001/source/web-geometry-20261223/README.md) ·
[Inspect the numerical results](carrier-span-20261230/flat.json)

| Question | Finding | Decision |
|---|---|---|
| Can the entire blank be generated at once? | One closed shell and zero detected self-intersections at both nominal pitches. The fine build and repair both repeated byte for byte. | Keep the implicit source as the design master for this study. |
| Which surface best preserves the design? | Twelve local edge collapses remove all 24 triangles below the quality screen. The two-way surface distance is bounded by 0.001565 mm. | Retain the local correction for slicing. |
| Which orientation should we investigate? | At 75° tilt, changing roll from 180° to 177° reduces the largest new area by 64% but also shrinks the initial section. | Keep both poses for support design. The 72° trial saves height but has a larger peak. |
| Has stiffness stabilized? | The combined energy increment falls from 11.80% to 3.03% after three coupled end refinements. Gravity still gives 3.36%. | **No.** A separate arm refinement also changes the field by 2.50% under combined load. |

## What the mechanic is looking at

The centre faces the engine bracket. The four round features on the back mark
where material is reserved for the joint. Both ends are left solid. The
upper opening has two flats and its profile is unknown. A circular through-hole
would silently decide that interface. There are **no drilled bores, seats or
body bolt holes** on this stock.

The [PET assembly](../../parts/993-eng-carrier-0001/source/pet-redo/requirements.json)
gives the load path. The engine acts through bracket **993 115 103 52**, four M10
fasteners, the carrier and two mountings **993 375 049 05**. Four M8 fasteners
connect the mountings to the body. X follows the long axis away from the arm
with two small holes, Y points towards the mounts and Z runs from the central
face towards the end axes. The small holes are omitted. The sign of Z on the
car remains open.

![Section through both ends and cross sections of the centre and arm](carrier-span-20261230/sections.png)

## How the geometry is built

```mermaid
flowchart TD
    A["PET assembly and study inputs"] --> B["Check source hashes and 256 endpoint combinations"]
    B --> C["PicoGK 2.3 · one implicit solid"]
    C --> V["OpenVDB field"]
    C --> D["5 mm end blend · nominal STL"]
    D --> E["CGAL · topology, crossings and exact signed volume"]
    C --> G["Original 6 mm study · remesh and H8 controls"]
    E --> H["12 local edge collapses · selected"]
    H --> I["Replay each triangle and check four clamp envelopes"]
    I --> J["360 rotations · true projected dimensions"]
    J --> K["Shapely · contour and layer overlap checks"]
    I --> M["Preserve six patches and adjust the H8 boundary"]
    M --> L["Check all incident cells and integrate each brick"]
    G --> N
    L --> N["Compare work across solids and energy within each series"]
    K --> R["Five full roll trials and a slab projection check"]
    R --> U["Probe vertical gaps at 40°, 45° and 50°"]
    U --> W["Locate island starts and check nearby tilts"]
    W --> P["Study report and offline viewer"]
    N --> S["Locate energy changes and check 27 point integration"]
    S --> AB["Refine taper and arm bands separately from the ends"]
    AB --> P
    S --> AC["Rank both energy changes and refine selected regions together"]
    AC --> P
    S --> T["Subdivide cells near the clamps to 0.375 mm"]
    T --> Y["Couple both ends to the complete carrier"]
    Y --> Z["Refine clamp rims and compare nested fields"]
    Z --> P
```

The [generator](../../parts/993-eng-carrier-0001/source/picogk-span-20261230/Program.cs)
evaluates signed inside/outside values for the entire design. Smooth transitions
move the web towards the two end axes. Rounded corners and blended unions join
the flanges, landings and solid ends. Only the zero surface is used for geometry.
The field is not calibrated for distance measurements. No old STL, hand-placed
patches, text-to-CAD inference or intermediate STEP conversion enter the build.

The earlier [560 mm study](https://github.com/cluster2600/porscheparts/pull/786)
is closed. Its span, rectangular bolt pattern and vertical load convention are
obsolete for this study. Its methods informed the implementation. Its mechanical
results do not transfer.

### Inputs and coverage

The 748 mm span is an assumption based on two body references. The two groups
of photo estimates are used under [decision 0026](../decisions/0026-engine-carrier-photo-estimates-in-concept-studies.md).
All eight input ranges are independent here.

| Input in mm | Nominal | Range |
|---|---:|---:|
| End axis spacing | 748 | 740–760 |
| Upper pair spacing | 139.5 | 137.5–142.5 |
| Lower pair spacing | 136 | 133–139 |
| Row separation | 58.5 | 56.5–60.5 |
| Group elevation | 3 | 1–5 |
| Group shift in X | 0 | 0–8 |
| End offset in Z | 19 | 16–22 |
| Bend onset from midspan | 130 | 116–145 |

The new stock dimensions are **design choices**. The web tapers from 6 to 4 mm,
the overall width from 112 to 62 mm and the return depth from 22 to 10 mm near
the ends. Each landing has a 12 mm design radius and extends to Z = −9 mm.
Each solid end has a 19 mm radius and a 72 mm length along Y. The open section
leaves both arms accessible. No lattice or sealed internal compartment is present.

The [domain check](carrier-span-20261230/domain.json) tests 256 combinations.
Each clearance is a minimum of affine expressions, so the smallest value over
the box occurs at a corner. Including the 2 mm landing blend allowance, the
smallest margins are 0.75 mm to the taper and 2.75 mm to the lip. These
figures describe the stock footprint. They do not specify machining clearance.
The lower row is wider at 64 corners, so the generator allows either row to be wider.

## Corrected end faces

The initial blend between the arm and each cylindrical end was 6 mm wide.
The arm wall lies only 5 mm from the nominal end plane at |Y| = 36 mm.
Where the cylinder is flat and the wall distance is 5 mm, the smooth union
adds (6 − 5)² / (4 × 6) = 1/24 mm. The STL confirms a **41.668 µm bulge** at
X = ±369 mm and Z = 16.5 mm, inside the clamping squares. This is a defect
in the generated design. Triangle repair alone would preserve it.

The selected generator now limits the join to **5 mm**. The
[plane check](carrier-span-20261230/faces.json) covers both signs of Y
at both ends. Each check uses a 128-sided polygon enclosing the full
15 mm radius fixture disk. All 23,018 intersecting triangles per face
have their three vertices on the datum. Their outward projections cover
the polygon without overlaps. All four residuals are zero on this STL.
Only the two positive-Y patches are fixed in the mechanical study.

| Selected nominal surface | Triangles | Signed volume in cm³ |
|---|---:|---:|
| PicoGK at 0.50 mm | 1,665,140 | 570.539 |
| PicoGK at 0.25 mm | 6,678,972 | 570.806 |
| Repaired at 0.25 mm | 6,678,948 | 570.806 |

The [stock record](carrier-span-20261230/flat.json) includes the input hashes,
section locations, layer audit and the twelve isolated edge collapses. These
remove all 24 faces below q = 0.1. Continuous two-way distance between the
new fine and repaired meshes is at most 0.001565 mm. The unmodified field
and the two nominal STLs remain separate. The generator and local repair
repeated both fine STL byte streams on the study Mac.

### Comparing five rolls at 75° tilt

Each row uses the **same repaired STL** and 60 µm layers. The first section
lies inside the first layer. Its area cannot establish contact with a plate.
New area is the part of a section outside the previous section.

| Roll | Layers | Height in mm | First area in mm² | Maximum new area in mm² | New islands |
|---|---:|---:|---:|---:|---:|
| [180°](carrier-span-20261230/flat.json) | 12,676 | 760.51 | 146.01 | 142.25 | 0 |
| [179°](carrier-span-20261230/r179.json) | 12,681 | 760.82 | 10.14 | 84.30 | 0 |
| [177°](carrier-span-20261230/r177.json) | 12,691 | 761.43 | 3.95 | 51.59 | 0 |
| [174°](carrier-span-20261230/r174.json) | 12,706 | 762.33 | 2.49 | 36.49 | 1 |
| [170°](carrier-span-20261230/r170.json) | 12,726 | 763.52 | 1.77 | 27.82 | 1 |

![Contour overlap at the end of the 180 degree build](carrier-span-20261230/footprint.png)

The peak at layer 12,043 straddles the tangent of the 19 mm radius end.
At build Y = 0 the front advances 1.955 mm in a 0.060 mm step. The
[independent triangle projection](carrier-span-20261230/footprint.json)
over the same slab reproduces the added area within 0.000001 mm². Changing
the sample phase and spacing changes the peak. That sensitivity study covers
only a 0.36 mm window. Moving to 177° spreads the rise across more layers,
yet the sum of new areas grows from 22,184 to 22,522 mm². The largest
single step alone cannot select a support strategy. Retain 180° as the
reference and 177° as a second candidate.

### Where a vertical support path would land

![Vertical paths to the lowest build plane and intersections with the part](carrier-span-20261230/support.png)

The [ray calculation](carrier-span-20261230/support.json) follows each selected
downward face to the next surface below or to the lowest plane of the part.
An intercepted path would touch the stock again if extended straight down.
The packed gap volume adds projected area times free length. This number
describes empty space. A support design still needs contact points, member
sizes and a removal path. No plate offset is assumed.

| Roll / tilt / yaw | Height in mm | Layers | New islands | Peak new area in mm² | Packed gap at 45° in cm³ | At 50° in cm³ |
|---|---:|---:|---:|---:|---:|---:|
| [−135 / 0 / 45](carrier-span-20261230/diagonal.json) | 106.02 | 1,767 | 4 | 157.95 | 30.6 | 2,351.6 |
| [−135 / 46 / 45](carrier-span-20261230/d46.json) | 605.08 | 10,085 | 1 | 9.13 | 891.7 | 1,233.8 |
| [−135 / 49 / 45](carrier-span-20261230/d49.json) | 630.18 | 10,504 | 1 | 8.96 | 894.0 | 1,181.3 |
| [180 / 60 / 0](carrier-span-20261230/i60.json) | 685.79 | 11,430 | 1 | 172.91 | 1,116.1 | 1,193.4 |
| [180 / 71 / 0](carrier-span-20261230/i71.json) | 745.25 | 12,421 | 1 | 222.36 | 1,017.5 | 1,098.6 |
| [180 / 72 / 0](carrier-span-20261230/i72.json) | 749.39 | 12,490 | 0 | 293.42 | 1,001.0 | 1,082.9 |
| 180 / 75 / 0 | 760.51 | 12,676 | 0 | 142.25 | 964.6 | 1,049.0 |
| 177 / 75 / 0 | 761.43 | 12,691 | 0 | 51.59 | 963.8 | 1,049.0 |

**Why the flat position looks so attractive.** The 45° screen excludes faces
exactly at the threshold. Including the ties raises the flat result from 30.6
to **1,311.0 cm³** and includes 2,279.5 mm² of sampled projection inside the
six fixture envelopes. A 148.79 mm² island first appears at layer 210 on the
central lip. Three much smaller islands start on the negative-X arm. The
linked records give a point inside each sampled section in both coordinate
systems. These points locate the islands for inspection.

**What changes near the upper end.** In the 46° trial a 1.57 mm² region first
appears at layer 8,969 near X = 358.55 mm. It lacks a path back to the first
section through layer 9,022. A similar region starts at layer 9,410 at 49°.
With the inverted roll, the island lasts two layers at 71° and disappears
in the 72° trial. This observation depends on the 60 µm layer sampling.
The 72° pose saves 11.12 mm of height but more than doubles the peak new
area compared with 75°.

**Decision.** Keep 75° tilt as the reference for further support work.
At 180° roll the longest sampled direct path is 728.2 mm. At 177° it is
729.0 mm. The respective projected areas intercepted by the part are
123.4 and 126.4 mm² at 45°. Neither trial hit a fixture envelope at any
tested angle. The 0.125 mm grid can miss small features. The four
0.25 mm offsets partition the same samples and provide a sensitivity check.
The cone angles are study parameters. No machine-specific threshold has
been selected.

### What changed in the mechanical calculation

The study uses the same four load patches and two clamps as the original trial
below. Gravity is 2 kN along −Y. The combined load adds a −850 N m couple
about Z to 4 kN along −Y. Both use E = 70 GPa and ν = 0.33 as a numerical
scenario. The attachment pattern and the material remain assumptions.

![RMS surface distances and two distinct mechanical comparisons](carrier-span-20261230/fit.png)

| Mesh on the corrected stock | Cells | Gravity work in N mm | Combined work in N mm | Combined peak displacement in mm |
|---|---:|---:|---:|---:|
| [Regular 0.75 mm](carrier-span-20261230/flat-regular.json) | 1,352,920 | 991.78 | 5,511.23 | 3.632 |
| [Adjusted 1.50 mm](carrier-span-20261230/fitted-nested.json) | 169,510 | 934.39 | 5,246.34 | — |
| Same adjusted boundary, subdivided to 0.75 mm | 1,356,080 | 949.45 | 5,320.42 | 3.456 |
| [Independently adjusted 0.75 mm](carrier-span-20261230/fitted-direct.json) | 1,352,920 | 946.01 | 5,296.89 | 3.434 |

The [mesh adjustment](../../parts/993-eng-carrier-0001/source/picogk-span-20261230/fitted.py)
moves surface nodes towards the closest triangle, smooths the motion at interior
nodes and freezes the six patches. At 0.75 mm the same cell occupancy, positions
of all 4,598 fixture nodes and nodal forces are preserved. The RMS distance at
371,436 face centres falls from 0.169 to 0.048 mm. The maximum sampled residual
is 0.273 mm at face centres and 0.400 mm at nodes. These are one-way samples.
The adjusted boundary approximates the STL. It does not interpolate it exactly.

To rule out foldovers, extend nodal motion by zero to the surrounding box.
The symmetric part of the deformation Jacobian is multi-affine on each brick,
so each interior value is a convex combination of its eight corner values.
The smallest corner eigenvalue exceeded 0.240 on both grids, including the
exterior cells. Along any line segment the displacement of the mapped endpoints
projected on that line is therefore positive. This gives a one-to-one map
of the original grid, subject to floating-point evaluation. The 3 mm grid
has split nodes and was excluded from this deformation.

Each physical brick uses its own gradients and 2 × 2 × 2 Gauss weights.
The 1.50 mm model includes 252 ambiguous cell centres. The independent
0.75 mm model has none. Nested refinement uses the same trilinear map and
computes each parent stiffness as `Pᵀ K P` from its children. This keeps the
energy comparison on one integration rule. Warped stiffness integration is
approximate. The maximum force restriction error is below 4 × 10⁻¹⁵ N.
Both fine solutions pass checks on reactions, moments, strain energy and
free residuals within 10⁻⁷ relative tolerance.

At the same nominal 0.75 mm pitch, changing boundary sampling reduces work
by **0.36% under gravity and 0.44% under combined loading**. The
nested energy increments are **12.60% and 11.80%**. The latter measure
the field correction within one solid. Two consecutive
increments under 1% for both loads are still required. Do not infer a
strength gain from these displacements.

### What still moves when the grid is refined

![Distribution of the correction from refining one fixed H8 geometry](carrier-span-20261230/localisation.png)

The two end regions (|X| ≥ 342 mm by cell centre) contribute **68.82%**
of the squared correction under gravity and **63.89%** under combined load.
Only 4,439 of 1,356,080 cells account for half of the latter when ranked by
contribution. The peaks lie near the boundaries of the fixed patches. These
are changes in displacement gradients under the assumed fixture. They do
not locate a failure on a carrier.

The [integration check](carrier-span-20261230/localisation.json) uses 27
points per element on the same saved fields. The relative increments shift
from 12.5966% to 12.5976% and from 11.8000% to 11.8009%. Both changes are
under 0.001 percentage point. This tests integration of the existing fields.
A solution with a different integration rule would require another solve.

We [subdivided and solved three local regions](carrier-span-20261230/clamp.json)
at a **nominal 0.375 mm pitch**. Each region includes cells whose centres lie
within the stated distance of a fixed node. We retained the full-model
displacement on the cut and kept both clamps fixed. Each original brick
contributes eight children. The three regions overlap and have the same
resolution.

| Distance | Parent cells | Children | Share of prior squared correction, combined | Local squared correction, gravity in N mm | Local squared correction, combined in N mm |
|---|---:|---:|---:|---:|---:|
| 2 mm | 7,408 | 59,264 | 40.26% | 3.723 | 17.010 |
| 3 mm | 11,363 | 90,904 | 44.43% | 3.910 | 17.866 |
| 5 mm | 23,224 | 185,792 | 47.36% | 4.055 | 18.527 |

The last two columns measure the decrease in twice the strain energy from
relaxing the inherited solution inside the cut, using one child integration
rule. New nodes supported entirely by held nodes also stay fixed. This can
restrict additional edges. The model outside each cut cannot respond, so
these values cannot substitute for a full-carrier convergence increment.
The following calculations release that cut.

### Allowing the whole carrier to move

![Actual right end mesh and energy increments for the four refinements](carrier-span-20261230/refinement.png)

**Further refinement of the support rims still changes the solution.** The combined peak
displacement changes by only 0.00377 mm in the last step. The change in the
displacement gradients still amounts to a **3.03% energy increment**. The
gravity case gives **3.36%**. Neither meets the two-step 1% criterion.

| Where the mesh changes | Smallest nominal pitch in mm | H8 cells | Free displacement components | Work under gravity in N mm | Combined work in N mm | Gravity increment | Combined increment |
|---|---:|---:|---:|---:|---:|---:|---:|
| [Whole carrier](carrier-span-20261230/fitted-nested.json) | 0.75 | 1,356,080 | 4,625,889 | 949.45 | 5,320.42 | 12.60% | 11.80% |
| [Both mounts](carrier-span-20261230/coupled.json) | 0.375 | 1,518,648 | 5,090,838 | 953.67 | 5,339.68 | 6.65% | 6.01% |
| [First rim band](carrier-span-20261230/rim.json) | 0.1875 | 1,620,120 | 5,355,540 | 955.79 | 5,349.33 | 4.70% | 4.25% |
| [Second rim band](carrier-span-20261230/edge.json) | 0.09375 | 1,826,424 | 5,893,104 | 956.86 | 5,354.25 | 3.36% | 3.03% |

The [first coupled calculation](../../parts/993-eng-carrier-0001/source/picogk-span-20261230/coupled.py)
uses exactly the 23,224 parent cells of the last local trial. Shared corners
can now move. A new midpoint follows its two endpoints only where an adjoining
coarse brick contains the whole edge. Face centres use four corner values.
This avoids locking interior nodes just because each of their supporting
corners also belongs to an unrefined brick. The combined squared correction
is 19.258 N mm, compared with 18.527 N mm in the earlier restricted trial.

The [two finer calculations](../../parts/993-eng-carrier-0001/source/picogk-span-20261230/rim.py)
select cells by centre distance to the perimeter nodes of the fixed
patches. The first band is 1.50 mm wide and the second 0.75 mm. We subdivide
the actual perimeter so the edge of a refinement region cannot become a new
clamp. All six patches remain in place. The drawing shows the right-hand
531 mm² patch at Y = 36 mm. Both clamps are modelling assumptions.

At each step we solve the previous space again using stiffness projected
from the current child integration points. The two fields therefore use
one quadrature rule within each comparison. In the last model, 101,062 nodes
depend on neighbouring corners. We apply the transpose of the same constraint
map to internal forces and check the six force and moment components, work,
strain energy and the free residual. All relative checks are below 10⁻⁷.
Independent integration of the correction agrees with the difference in
work to within 10⁻⁷ of the finer work.

Under combined load the work increases by just 0.092% in the last step.
The energy ratio uses the **square root** of the change relative to the
finer work. This explains why a small work change can coexist with a
3.03% field correction. The centre and arms still have 0.75 mm elements.
Refining only a shrinking band cannot establish convergence elsewhere.
### How much do the arms and the centre matter?

![Plan views of three independent H8 refinements with energy increments for both loads](carrier-span-20261230/regions.png)

Each row starts at **the same fitted 0.75 mm model**. Orange shows where
at least one layer of the model contains refined cells. We solve the entire
carrier under the two original loads in each case. The percentages compare
each refined field to its own parent on a common quadrature rule. They
cannot be added together or read as consecutive convergence steps.

**Tapers and arms.** The [first trial away from the clamps](carrier-span-20261230/arms.json)
uses the 6 mm bins in the earlier energy map. We split two complete sections
on each side where the absolute X coordinate of the cell centre is in
[174, 210) or [234, 252) mm. These bands contain 10.29% of the earlier
squared correction under gravity and 11.66% under combined load. All
2,034 clamp nodes and all applied loads stay in place. Subdividing 110,560
parents gives 2,130,000 H8 elements and 7,130,109 free displacement components.
The combined peak shifts from 3.45565 to 3.45829 mm. The energy increment
is **2.45% under gravity and 2.50% under combined load**. Refining the
ends alone misses a measurable change in the arms.

**Multiple regions together.** The [adaptive trial](carrier-span-20261230/adaptive.json)
ranks the 0.75 mm cells by the squared change in the displacement field's
energy norm from the preceding 1.50 mm solution. We take the shortest
list accounting for 85% of that correction for each load. We combine both
lists with the original 5 mm end regions, then leave out all 2,800 cells
touching loaded nodes to keep the applied forces unchanged. The selected
cells contain 87.88% and 86.54% of the previous squared corrections.
These fractions describe where the mesh changed. They give no bound on
the remaining error.

| Centre | Tapers | Arms | Ends | Total parents split | Final H8 elements | Free displacement components |
|---:|---:|---:|---:|---:|---:|---:|
| 3,726 | 41,976 | 44,871 | 51,889 | 142,462 | 2,353,314 | 7,222,377 |

The largest **combined displacement rises from 3.45564 to 3.47947 mm**.
Work increases by 0.565%, giving a **7.50% energy increment**. Under
gravity the corresponding increment is **8.09%**. The difference from the
ends-only row is measurable even though the six loading and support
patches stay the same. The model has 476,997 dependent nodes. All force,
moment, energy and free residual checks remain below 10⁻⁷.

The 7.50% result and the earlier 3.03% rim result have different parents.
The next comparison should keep the broader refinement and refine again
with a transition layer around each selected region. A pair of increments
below 1% on both loads remains outstanding. These results cannot establish
a strength advantage or justify removing material.

## Original 6 mm study and comparison data

The remaining tables describe the superseded end blend. They preserve the
comparisons that informed the surface repair, orientation and mesh method.
Use the 5 mm results above for the current nominal design.

We generated four full surfaces. Cases 62 and 255 test the short span with
reversed row widths and the long span with maximum positive shift. The range
proof covers layout and equilibrium. Slicing and stiffness are separate samples.

| Model | Pitch in mm | Retained triangles | Signed volume in cm³ | Repeated-corner faces removed |
|---|---:|---:|---:|---:|
| Nominal | 0.50 | 1,666,572 | 571.224 | 0 |
| Nominal | 0.25 | 6,682,164 | 571.490 | 0 |
| Case 62 | 0.50 | 1,661,004 | 568.066 | 16 |
| Case 255 | 0.50 | 1,690,700 | 575.961 | 16 |

The nominal STL volume changes by 0.047% relative to the finer result. The
PicoGK volume estimate is stored separately. Each retained mesh has one
genus-zero shell. The independent section probes found all four landings and
both ends. Their largest centroid offset from the design axes was under
0.05 mm across the four builds. Rounded edges contribute to this difference.
Mass remains density times volume. There is no mass cap or assigned material.

### Original surface repairs

CGAL checks edge pairing, connected vertex fans, winding and triangle crossings.
The audit converts each binary32 coordinate exactly to an integer on a
2⁻⁵² mm grid and rejects any value it cannot represent. A 256-bit determinant
sum gives the signed volume. Increasing arithmetic precision preserved the
original coordinates near zero. No tolerance welding was needed.

For triangle area A and edge lengths a, b, c we screen
`q = 4√3 A / (a² + b² + c²)`. A value of 1 is equilateral.
The q < 0.1 count is a mesh diagnostic.

| Fine-surface operation | q < 0.1 | Minimum angle | Largest sampled change |
|---|---:|---:|---:|
| Direct PicoGK | 24 | 0.080° | Reference |
| CGAL isotropic, 0.305 mm, three passes | 16 | 0.080° | 0.07320 mm |
| Same plus eight short-edge collapses | 0 | 4.165° | 0.07320 mm |
| **Only twelve local collapses below 0.007 mm** | **0** | **4.165°** | **0.000774 mm** |

VTK samples every vertex and face centroid against triangles in the opposite
mesh, in both directions. The coarse 0.6 mm isotropic trial had a sampled peak
of 0.13161 mm. All sampled maxima are lower bounds on worst-case distance.
The global fine remesh improves the fraction of small angles more than the
local version. The local result still has 42 triangles below 10°.

For the selected repair, a second algorithm reconstructs the midpoint map
from the input, compares every oriented triangle with multiplicity and verifies
that each collapsed face maps to an edge still covered by the target. The
same barycentric weights pair points on each surviving triangle. The greatest
vertex motion therefore bounds continuous distance both ways. Its exact
square is 829921 / 68719476736 mm². **The bound applies to the repair alone**.
It says nothing about the deviation from an original carrier.

### Original orientation screen

The [orientation sweep](carrier-span-20261230/surfaces.json) evaluates 90
directions with four in-plane rotations. It uses every STL vertex and a
strict 45° cone around the downward direction. Projected facet areas can
overlap. Near 45° the ranking is sensitive to the cut-off. For example,
the best nominal area score jumps from 1,999 to 60,661 mm² if the cone
widens to 50°. It also creates four new islands on the fine surface.

We compared the published envelopes of the
[Eplus3D EP-M650](https://www.eplus3d.com/products/ep-m650-metal-3d-printer/)
and [BLT-S600](https://www.xa-blt.com/en/product/blt-s600/?category=8).
For screening we deducted 20 mm vertically from each stated height, leaving
650 × 650 × 780 and 650 × 650 × 830 mm respectively. Eplus3D includes the
plate in its height. The common deduction is a scenario assumption.

| Fine nominal STL | Height in mm | Layers at 60 µm | New islands | Fits both study boxes |
|---|---:|---:|---:|---|
| Long axis vertical | 786.00 | 13,100 | 0 | No |
| −135° roll, flat, 45° yaw | 106.02 | 1,767 | 4 | Yes |
| −45° roll, −60° tilt, 45° yaw | 707.63 | 11,794 | 4 | Yes |
| 0° roll, +75° tilt | 760.51 | 12,676 | 4 | Yes |
| **180° roll, +75° tilt** | **760.51** | **12,676** | **0** | **Yes** |

On the locally repaired STL the last rotation requires **231.60 × 112.00 ×
760.51 mm**. All 12,676 sections close without branches. Every component
links back to the first section through positive-area overlap. Volume from
the sections differs by 0.000234% from the signed mesh volume. This rotation
also gives zero new islands on both extreme builds. The longer one leaves
only 7.90 mm of spare height in the smaller study box.

Sections are sampled inside the layers. The first sample is above the plate.
Layer two adds up to 108.50 mm² outside the previous contour. Neither overlap
nor the box check accounts for actual plate contact, required supports, heat
flow or recoater clearance. No machine job was produced.

### Original mechanical check

[Reactions](carrier-span-20261230/reactions.json) cover nine signed cases
and two force origins. Gravity acts along −Y. The combined case applies
−4 kN in Y and −850 N m about Z at the bolt centroid. Using the same local
couple at the support midpoint would be a different loading. Applying it
at the centroid requires an extra **+76 N m about X** at nominal geometry,
ranging from 64 to 88 N m. Two point forces on the support line cannot supply it.

The [H8 trial](carrier-span-20261230/h8.json) assumes fully fixed patches at
Y = 36 mm on the solid ends. The patches can carry moments. The load is spread
over four groups of complete squares on the Z = 0 face. A linear elastic
scenario uses E = 70 GPa and ν = 0.33. The clamps and material are illustrative.
The model has no stud contact, preload or joint compliance.

![Gravity and combined work under fixed-boundary refinement and a separate rescan](carrier-span-20261230/response.png)

| Boundary sampled at | H8 pitch | Cells | Gravity work in N mm | Combined work in N mm | Combined peak displacement in mm |
|---|---:|---:|---:|---:|---:|
| 3 mm | 3.00 | 20,986 | 1,123.31 | 6,154.35 | 4.084 |
| 3 mm | 1.50 | 167,888 | 1,176.31 | 6,428.54 | 4.303 |
| 3 mm | 0.75 | 1,343,104 | 1,201.28 | 6,558.00 | 4.405 |
| 1.5 mm | 1.50 | 169,792 | 894.46 | 5,115.92 | 3.241 |
| 1.5 mm | 0.75 | 1,358,336 | 915.12 | 5,223.58 | 3.326 |
| 0.75 mm, direct | 0.75 | 1,354,432 | 981.88 | 5,466.82 | 3.596 |

The first two boundaries come from the nominal 0.50 mm surface. Each branch holds the
occupied parent cells fixed and subdivides each brick into eight. The same
tractions integrate over every child face. Force, moment, strain energy,
free residual and Galerkin checks pass at 10⁻⁷ relative tolerance. The
largest nested model has 4,632,729 free displacement components.

For work W = F · u, the relative energy increment is
`√((Wfine − Wcoarse) / Wfine)` on nested spaces with identical load and
boundary conditions. Direct integration of the displacement correction checks
this identity. The last increments are **14.42% and 14.05%** for gravity and
combined on the [3 mm boundary](carrier-span-20261230/cycle.json), and
**15.03% and 14.36%** on the [1.5 mm boundary](carrier-span-20261230/rescan.json).
Both exceed the project's 1% screen. Small linear solver residuals establish
algebraic accuracy only.

The [repair comparison](carrier-span-20261230/occupancy.json) found zero
changed cell decisions at 3, 1.5 and 0.75 mm on the fine STL. At 1.5 mm, 252
ambiguous centres remain. Including or excluding them gives combined work of
5,150.84 or 5,155.71 N mm. These are sensitivity cases.

The [direct 0.75 mm scan](carrier-span-20261230/direct.json) uses the repaired
0.25 mm STL. No cell centres were ambiguous. The solve retains 4,618,629 free
displacement components. In the multigrid preconditioner, 37,538 parent bricks
are partially occupied. Only occupied children contribute stiffness. Both cases
pass independent equilibrium and energy checks within 10⁻⁷ relative tolerance.

At a common element size of 0.75 mm, changing the boundary sampling from 3 to
1.5 mm lowers gravity and combined work by 23.82% and 20.35%. The direct scan
then raises them by **7.29% and 4.66%** relative to the 1.5 mm boundary.
The second comparison changes the STL resolution as well as the occupancy grid.
These are changes in response across different solids. The sign reversal gives
no basis for extrapolating a converged answer.

The current results cannot rank an internal lattice, a mass saving or a strength gain.

The concept remains subject to [decision 0025](../decisions/0025-engine-carrier-additive-manufacturing-admissibility.md)
and [issue #482](https://github.com/cluster2600/porscheparts/issues/482).
D01–D09 remain open. The catalogue geometry and release status are unchanged.
