# 993 Turbo engine carrier in one PicoGK build

**30 December 2026 · 993 115 021 53 · Unmachined concept**

A single PicoGK calculation produces the central web, four raised bolt landings,
two tapered arms, return flanges and end stock. A nominal build and export
took **4.28 s at 0.50 mm** and **25.97 s at 0.25 mm** on the study Mac.
These timings exclude compilation, surface checks, slicing and mechanics.

![PicoGK stock viewed from the open side, with four raised landings and two solid ends](carrier-span-20261230/studio.png)

[Rebuild the study](../../parts/993-eng-carrier-0001/source/picogk-span-20261230/README.md) ·
[Read the design inputs](../../parts/993-eng-carrier-0001/source/web-geometry-20261223/README.md) ·
[Inspect the numerical results](carrier-span-20261230/surfaces.json)

| Question | Finding | Decision |
|---|---|---|
| Can the entire blank be generated at once? | One closed shell and zero detected self-intersections at both nominal pitches. The STL bytes repeated at both pitches. | Keep the implicit source as the design master for this study. |
| Which surface best preserves the design? | Twelve local edge collapses remove all 24 triangles below the quality screen. The two-way surface distance is bounded by 0.003476 mm. | Retain the local correction for slicing. |
| Which orientation should we investigate? | Raising the long axis by 75° with 180° roll gives 12,676 connected layers at 60 µm on the repaired stock. | Carry this orientation into support and distortion studies. |
| Has stiffness stabilized? | At the same 0.75 mm element size, combined work falls 20.35% between the first two boundaries and rises 4.66% on the direct scan. | **No.** Resolve the boundary before comparing strength or removing material. |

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
    C --> D["Binary STL · nominal and two extreme cases"]
    D --> E["CGAL · topology, crossings and exact signed volume"]
    E --> G["Global isotropic remesh · comparison"]
    E --> H["12 local edge collapses · selected"]
    H --> I["Independent triangle replay and VTK distance samples"]
    I --> J["360 rotations · true projected dimensions"]
    J --> K["Shapely · contour and layer overlap checks"]
    E --> L["Two nested H8 series and one direct scan"]
    H --> M["Compare cell occupancy after repair"]
    M --> L
    L --> N["Compare work across solids and energy within each series"]
    K --> P["Study report and offline viewer"]
    N --> P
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

## Why the local repair wins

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

## Preparing for an additive build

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

## Mechanical check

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

**Next calculation.** Resolve the web, lips and end blends with a surface-conforming volume mesh,
keep the load patches and total wrench fixed, then repeat the energy comparison.
The current results cannot rank an internal lattice, a mass saving or a strength gain.

The concept remains subject to [decision 0025](../decisions/0025-engine-carrier-additive-manufacturing-admissibility.md)
and [issue #482](https://github.com/cluster2600/porscheparts/issues/482).
D01–D09 remain open. The catalogue geometry and release status are unchanged.
