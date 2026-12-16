# 993 Turbo engine carrier | Whole-part generation in PicoGK

**One command builds the full 592 mm carrier from dimensions.** PicoGK generated and exported the Ramp model in **22.20 seconds** at 0.25 mm. The [replay](carrier-picogk-whole-20261216/replay.json) reproduced the retained STL byte for byte. Independent surface checks take additional time. The detailed 0.125 mm Ramp model weighs **1.31107 kg** at the study density. There is no mass limit.

![Ramp engine carrier rendered from the complete fine STL](carrier-picogk-whole-20261216/ramp-studio.png)

**Part 993 115 021 53 · Design study · Dimensions in mm**

The reference identifies the intended 993 Turbo application. The dimensions come from the project's [bounded-web study](../../parts/993-eng-carrier-0001/source/design-20261016/bounded-webs.json). They remain assumptions. This design has its own geometry and mechanical results. The [H-series and repaired meshes](carrier-h11-recovery-20261216.md) describe the earlier surface.

**Start with Ramp for the next iteration.** Its [internal transition](#change-the-internal-geometry-in-picogk) spreads the closure of the hollow arms over more layers while keeping the ten measured passages unchanged. At 0.25 mm it weighs 1.31061 kg. The [mechanical results](#does-the-mechanical-solution-stabilize) show lower deflection and substantial remaining mesh sensitivity.

## Build it

Use the [setup and replay guide](../../parts/993-eng-carrier-0001/source/picogk-whole-20261216/README.md) for prerequisites. Run the following command from the repository root with a new output path.

```bash
bash parts/993-eng-carrier-0001/source/picogk-whole-20261216/generate.sh "$HOME/993-ramp-0250" 0.25 ramp
```

The last argument selects `ramp`, `taper` or `reference`. Open `retained.stl` in millimetres after the command succeeds. Keep `carrier.vdb` for volume work. The command also writes the source hashes, original export, surface audit and dimensional readback. The 0.5 mm preview shows noticeably rounded bore entrances. The 0.25 mm build is useful for design iterations. Use 0.125 mm to check small openings and blends.

```mermaid
flowchart LR
  A["Dimensions and section curves"] --> B["One implicit solid<br/>PicoGK 2.3"]
  B --> V["VDB field"]
  B --> S["Native STL"]
  S --> C["Remove repeated corners<br/>CGAL intersection audit"]
  C -->|Closed, one shell| R["Retained STL"]
  C -->|Failure| X["Stop and diagnose"]
  R --> D["Read back bores<br/>and tool clearances"]
  R --> L["Layer contours"]
  R --> F["Q1 elasticity<br/>two loads"]
  F --> E["Balance and<br/>mesh sensitivity"]
```

For an interactive inspection, [build the offline viewer](../../parts/993-eng-carrier-0001/source/picogk-whole-20261216/README.md#build-the-fine-ramp-surface-and-local-viewer). It provides an orbit view, two projections, an eye close-up and a cutaway. The browser uses a reduced copy. All measurements below use the full retained meshes.

## Read the part

The [Ramp drawing](carrier-picogk-whole-20261216/ramp-drawing.png) and [Ramp sections](carrier-picogk-whole-20261216/ramp-sections.png) use the fine export. The views below show the original [PicoGK reference](carrier-picogk-whole-20261216/carrier-studio.png) at the same pitch.

![Plan and front views with the assumed envelope, bore diameters and eye spacing](carrier-picogk-whole-20261216/carrier-drawing.png)

The two horizontal end eyes are 560 mm apart. Four central bolts use a 100 × 40 mm pattern. The mating pad is 8 mm thick. The pair of 25 mm openings passes through the centre. The two small sleeved passages are on the left arm only. The raised ribs face +Z.

![Cross sections of the central plate, the left sleeve and the hollow right arm cut directly through the fine STL](carrier-picogk-whole-20261216/sections.png)

Section A cuts the bolt pair and both raised ribs. Section B shows the sleeve wall and the triangular opening. Section C crosses the hollow arm. At X = 195.031 and Y = 0.031 the material spans Z = −22 to −20.5 and +20.5 to +22, giving two 1.5 mm skins at that station.

[Program.cs](../../parts/993-eng-carrier-0001/source/picogk-whole-20261216/Program.cs) evaluates the outer arch, tapered core, six rounded triangular openings, four root gussets, ribs, end bosses, sleeves and cutters as one implicit field. It uses no input surface. The smooth eye blend, rib junctions and sleeves are design choices. This is a new reconstruction of the working design, with no claim of pointwise equivalence to the previous CAD.

## What changes when the voxel size halves?

These three runs use the reference transition. The 0.25 mm run needed a further 25.21 seconds for its independent surface audit.

| Pitch and record | Field + export | Repeated-corner faces removed | Retained faces | STL volume (mm³) | STL mass (kg) | Largest sampled radial error (mm) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| [0.500](carrier-picogk-whole-20261216/0500.json) | 4.22 s | 2,872 | 1,694,460 | 289,102.46 | 1.27783 | 0.18306 |
| [0.250](carrier-picogk-whole-20261216/0250.json) | 19.84 s | 8,712 | 6,809,148 | 289,545.54 | 1.27979 | 0.00861 |
| [0.125](carrier-picogk-whole-20261216/0125.json) | 108.52 s | 16,304 | 27,304,652 | 289,649.66 | 1.28025 | 0.00214 |

The last step changes the volume by **0.036%**, or **0.46 g** at 4,420 kg/m³. The mass comes from the exact signed volume of the retained triangles. The native voxel volume on the fine grid gives 1.27954 kg. The two integration methods differ by 0.71 g. The earlier tetrahedral reference weighed 1.29414 kg under the same density assumption. The 13.89 g difference includes changes in geometry and cannot establish a strength advantage.

Every raw mesh contained collapsed triangles. [The surface checker](../../parts/993-eng-carrier-0001/source/picogk-whole-20261216/surface.cpp) excludes only records with repeated corners. It leaves all other vertices and triangles in place. Each independently reread surface has one connected closed shell, genus 22, consistent orientation and zero detected self-intersections. Eight positive-area faces on the fine mesh are smaller than 0.000001 mm². The file is suited to geometric inspection. A structural mesh needs its own quality checks.

### Readback of the fine surface

The [measurement code](../../parts/993-eng-carrier-0001/source/picogk-whole-20261216/measure.py) cuts five planes per passage and casts 128 rays on each, giving 6,400 radial samples. Opposite hits give the diameter. A second method projects entire nearby triangles to find the clear diameter centred on the nominal axis over the full length.

| Feature | Nominal diameter | Section diameter range | Clear axial diameter |
| --- | ---: | ---: | ---: |
| 2 end eyes | 13.500 | 13.49869–13.49992 | 13.49863 |
| 4 central bolts | 11.000 | 10.99829–10.99986 | 10.99826 |
| 2 openings | 25.000 | 24.99928–24.99989 | 24.99924 |
| 2 sleeve bores | 4.000 | 3.99572–3.99925 | 3.99572 |

The bounding box spans 591.99951 × 72.99895 × 52.00000 mm. Eight local pad measurements return 8 mm and four axial eye measurements return 46 mm. All four vertical tool paths have at least 13.29 mm clear radius above Z = 4.5 mm for a nominal 12.5 mm tool. The test excludes the first 0.5 mm above the seat. The bore results quantify digital discretization against the design inputs. They do not specify machining allowances.

## Mechanical screen of this geometry

![Displacement magnitude and von Mises projections from the 1.1 mm grid under both loads](carrier-picogk-whole-20261216/fields.png)

The [independent solver](../../parts/993-eng-carrier-0001/source/picogk-whole-20261216/hexa.py) reads the retained 0.25 mm STL. Oriented rays determine occupied cells. Cells touching only at an edge or vertex cannot transfer load through that contact. The model fixes both end-bore walls and distributes the force and moment over the four central bore walls. The two cases apply −2 kN along Z, then −4 kN along Z with +850 N m about Y. The linear elastic reference uses E = 107 GPa and Poisson ratio 0.31.

Each eight-node brick uses eight integration points. The solver reuses a sparse Cholesky factor for both loads. Stress recovery independently checks work, reactions, moment and the free-node residual. The largest relative error over ten solutions is 4.29 × 10⁻⁹. The [numerical record](carrier-picogk-whole-20261216/elastic.json) and [runtime record](carrier-picogk-whole-20261216/elastic-runtime.json) include the rejected grids and memory budget.

| Brick size (mm) | Bricks | Volume bias vs STL | Gravity max displacement (mm) | Combined max displacement (mm) | Combined work (N mm) |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1.500 | 88,692 | +3.381% | 1.1879 | 3.2771 | 26,515.9 |
| 1.375 | 110,702 | −0.609% | 1.2911 | 3.5855 | 29,339.8 |
| 1.300 | 129,724 | −1.569% | 1.0723 | 3.1613 | 27,284.3 |
| 1.250 | 158,064 | +6.622% | 0.9288 | 2.9446 | 27,198.0 |
| 1.100 | 218,278 | +0.339% | 1.0818 | 3.0400 | 25,014.2 |

The 2 mm grid detached 114 cells in nine islands. At 4/3 mm, tiny opposite coordinate offsets changed 12,700 occupancy decisions. Both grids were rejected before solving.

**The five solutions are in equilibrium. The displacement and energy estimates remain mesh sensitive.** The last step changes peak displacement by +16.48% and +3.24% and work by +17.27% and −8.03% for gravity and combined loading. The finest grid still has 31,234 locally single-cell-thick bricks. A 1.5 mm skin spans only 1.36 cells. The changing grid also changes the material boundary and how the loads enter the part. These comparisons cannot be counted as nested energy increments or used to infer an allowable load.

## Which way should the part grow?

[129 rotations](carrier-picogk-whole-20261216/angles.json) were screened by summing projected downward-facing triangles. Changing the cutoff from 45° to 50° moves the estimate at −45° roll from 983 to 53,185 mm². Overlapping projections count more than once. The result is too sensitive to rank layouts on its own.

The next test sections every 40 µm layer. An island starts when a region has no positive-area overlap with the previous section. A region is linked if at least one chain of overlaps reaches the base. The **new area** is the footprint of the current section outside the previous one. It measures a local geometric change, including small outward slopes. It does not give support volume.

![Horizontal slice area and three changes of section in the retained mesh](carrier-picogk-whole-20261216/slices.png)

In the flat layout, both eyes start as separate islands at layer 151. They join the main body at layer 273. The pad adds 7,944 mm² in layer 451. Closing the hollow arms adds 10,125 mm² in layer 1,063. All 24,967,222 segments assembled into valid closed contours. Integrating the sections recovers the STL volume to within 0.00023%.

| Roll / tilt (degrees) | Layers | New islands | Layers with unlinked material | Largest new area (mm²) | First area (mm²) |
| --- | ---: | ---: | ---: | ---: | ---: |
| [0 / 0](carrier-picogk-whole-20261216/slices.json) | 1,300 | 2 | 122 | 10,124.83 | 11,143.099 |
| [40 / 0](carrier-picogk-whole-20261216/tilt-40-0-report.json) | 1,930 | 59 | 456 | 62.75 | 0.142 |
| [90 / 0](carrier-picogk-whole-20261216/tilt-90-0-report.json) | 1,825 | 5 | 67 | 1,556.50 | 33.515 |
| [45 / 30](carrier-picogk-whole-20261216/tilt-45-30-report.json) | 8,332 | 173 | 585 | 11.88 | 0.048 |
| [55 / 45](carrier-picogk-whole-20261216/tilt-55-45-report.json) | 11,212 | 83 | 458 | 9.28 | 0.064 |
| [90 / 55](carrier-picogk-whole-20261216/tilt-90-55-report.json) | 12,775 | 1 | 10 | 93.52 | 0.267 |
| [90 / 60](carrier-picogk-whole-20261216/tilt-90-60-report.json) | 13,384 | 1 | 9 | 63.63 | 0.475 |
| [90 / 65](carrier-picogk-whole-20261216/tilt-90-65-report.json) | 13,892 | 1 | 7 | 39.53 | 0.562 |
| [90 / 75](carrier-picogk-whole-20261216/tilt-90-75-report.json) | 14,589 | 1 | 4 | 48.67 | 0.194 |
| [0 / 90](carrier-picogk-whole-20261216/tilt-0-90-report.json) | 14,800 | 0 | 0 | 475.95 | 72.646 |

Building from the left eye towards the right along +X was the only tested direction with continuous links to the base. The trade-off is a **592 mm tall build** on a small initial contact. The analysis samples each layer once and checks neither heat flow nor distortion, anchoring or the machine envelope. A thin positive overlap can pass this test.

## Change the internal geometry in PicoGK

The largest +X step occurs at X = 260.021 mm, layer 13,901, where the eye blend closes the hollow arm. Two alternatives bring the upper and lower skins together progressively on both ends. **Taper** limits the core half-height to 0.8 times the remaining distance to 260 mm from the centre. **Ramp** uses 0.95 times the distance to 264 mm and cuts the core through the blended junction up to the inner tangent of the boss. Both retain the original core where it is smaller.

![Three sections through the same right eye. The dashed line marks the original abrupt closure](carrier-picogk-whole-20261216/transitions.png)

| 0.25 mm design | Field + export | Mass (kg) | Mass change (g) | Largest new area (mm²) | New islands |
| --- | ---: | ---: | ---: | ---: | ---: |
| [Reference](carrier-picogk-whole-20261216/0250.json) | 19.84 s | 1.27979 | — | 475.95 | 0 |
| [Ramp](carrier-picogk-whole-20261216/ramp.json) | 22.20 s | 1.31061 | +30.82 | 88.13 | 0 |
| [Taper](carrier-picogk-whole-20261216/taper.json) | 19.43 s | 1.40042 | +120.63 | 88.13 | 0 |

Both changes reduce the largest step by **81.48%**. The new maximum occurs at the ribs near X = −104.979 mm, layer 4,776. Cumulative new area remains about 17,226 mm², spread across more sections. All three designs have 14,800 linked sections. The in-plane axes differ by a rotation, so compare areas and build heights only. All measured bore profiles, seat dimensions, outer extents and tool clearances match at this pitch. Each retained surface passed an independent second read.

### Repeat at twice the surface resolution

The [fine Ramp export](carrier-picogk-whole-20261216/ramp-0125.json) contains 27,342,460 retained triangles after removing 17,600 repeated-corner faces. Its signed volume is 296,622.00 mm³. That gives **1.31107 kg**, up 0.46 g from the 0.25 mm Ramp mesh. The STL passed a second intersection and topology check. Its complete dimensional readback matches the fine reference, including the maximum sampled bore error of 0.00214 mm.

| 40 µm slices along +X | Fine reference | Fine Ramp |
| --- | ---: | ---: |
| [Reference sections](carrier-picogk-whole-20261216/vertical-0125.json) and [Ramp sections](carrier-picogk-whole-20261216/ramp-0125.json) | 14,800 | 14,800 |
| New islands | 0 | 0 |
| Largest new footprint (mm²) | 481.43 | 102.89 |
| Peak at X (mm) | 260.020 | −104.980 |
| Sum of added areas (mm²) | 17,260.42 | 17,260.42 |

**Use 78.63% as the fine-grid reduction of the largest single-layer step.** The 81.48% figure belongs to the coarser comparison. Both comparisons use the same layer thickness. The precise maximum is sensitive to the discretization at a sharp rib termination even when the global mass is stable.

### What the extra material buys

We held the coordinates of the fixed and loaded nodes equal on each matched grid. Normalized load weights agree within 10⁻¹³. With prescribed loads, a reduction in external work indicates a stiffer response in this model.

| Grid (mm) | Ramp gravity work | Ramp combined work | Ramp gravity peak displacement | Ramp combined peak displacement |
| --- | ---: | ---: | ---: | ---: |
| 1.500 | −9.48% | −4.96% | −8.97% | −7.01% |
| 1.375 | −29.68% | −15.76% | −28.34% | −22.12% |
| 1.300 | −14.66% | −7.53% | −13.85% | −10.51% |
| 1.250 | −13.62% | −6.58% | −13.00% | −9.40% |
| 1.100 | −14.37% | −7.41% | −13.65% | −10.53% |

All changes are relative to the reference at the same pitch. [Taper](carrier-picogk-whole-20261216/taper-elastic.json) gives the largest reduction in work at 1.1 mm, 29.70% and 16.30%. [Ramp](carrier-picogk-whole-20261216/ramp-elastic.json) gives the same reduction in the largest layer step with 89.82 g less material than Taper. This makes Ramp a useful candidate for the next iteration. The range across grids prevents treating any of these percentages as a precise gain in stiffness. The comparison does not measure failure strength.

## Does the mechanical solution stabilize?

To isolate the error due to the displacement approximation, each 1.5 mm grid was frozen and each brick split into eight twice. A child inherits the shape of the parent grid. This is why the finest 0.375 mm figures still have a volume bias of +3.38% for the reference and +3.50% for Ramp. Finer subdivisions cannot restore the curved walls lost during the first sampling.

The supports stay on the original faces. The distributed traction is integrated over subfaces and checked by restricting it back to the original nodes. A matrix-free conjugate gradient solver uses symmetric smoothing and a direct coarse solve. The normalized change is the energy norm of the difference between fine and interpolated coarse displacements divided by the fine solution norm. Each row gives gravity first and the combined load second.

| Model and grid | Bricks | Free components | Peak displacement (mm) | Energy change |
| --- | ---: | ---: | ---: | ---: |
| Reference 1.500 | 88,692 | 406,281 | 1.1879 / 3.2771 | baseline |
| [Reference 0.750](carrier-picogk-whole-20261216/nested.json) | 709,536 | 2,681,961 | 1.2470 / 3.4574 | 22.07% / 23.65% |
| [Reference 0.375](carrier-picogk-whole-20261216/third.json) | 5,676,288 | 19,227,027 | 1.2732 / 3.5374 | 14.56% / 15.54% |
| Ramp 1.500 | 90,932 | 413,085 | 1.0814 / 3.0473 | baseline |
| [Ramp 0.750](carrier-picogk-whole-20261216/ramp-nested.json) | 727,456 | 2,736,081 | 1.1350 / 3.2146 | 22.03% / 23.62% |
| [Ramp 0.375](carrier-picogk-whole-20261216/ramp-third.json) | 5,819,648 | 19,658,595 | 1.1584 / 3.2880 | 14.43% / 15.46% |

![Displacement and stress from both loads on Ramp's finest nested grid](carrier-picogk-whole-20261216/ramp-fields.png)

On the last grid Ramp reduces maximum displacement by **9.02% and 7.05%**. It also has a higher combined peak stress in the grid model, 3,745 MPa versus 3,688 MPa. The growing local peaks at idealized boundaries make them unsuitable for a strength comparison. The residuals for both Ramp linear solves fall below 10⁻⁹ in [241 seconds](carrier-picogk-whole-20261216/ramp-third-runtime.json). The [reference run](carrier-picogk-whole-20261216/third-runtime.json) took 202 seconds. **Neither geometry meets two consecutive energy changes below 1% under both loads.**

### Where refinement would help

Reintegrating the change from saved fields shows where the solution still varies. The percentages are shares of the change in strain energy, grouped by the absolute longitudinal coordinate of each brick centre.

| Region | [Reference](carrier-picogk-whole-20261216/regions.json) gravity / combined | [Ramp](carrier-picogk-whole-20261216/ramp-regions.json) gravity / combined |
| --- | ---: | ---: |
| Root transitions, 65–105 mm | 7.02% / 41.97% | 6.91% / 41.79% |
| Eye transitions, 240–268 mm | 55.68% / 24.53% | 51.75% / 22.84% |

The eye blends dominate the gravity correction. The roots near the central pad dominate the combined case. A uniform 0.1875 mm subdivision of Ramp would require an estimated 148.4 million free components and retain the original staircase boundary. A better next comparison is a curved, surface-conforming mesh concentrated at these two junctions, with the same force and moment resultants and resolved thin walls. The earlier tetrahedral convergence series belongs to a different geometry and cannot certify this one.
