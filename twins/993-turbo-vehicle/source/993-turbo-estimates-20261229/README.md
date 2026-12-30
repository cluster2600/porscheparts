# 993 Turbo · Estimated mounting coordinates and shaft spans

Private Swiss 1PF316 study · 29 December 2026 · nominal millimetres

Open the twin (`index.html`) · Mount coordinates (`estimated-mounts.csv`) · Shaft endpoints (`estimated-shafts.csv`) · 3D DXF (`Estimated-993.dxf`) · USDZ (`Estimated-993.usdz`) · GLB (`Estimated-993.glb`) · Calculations (`estimates.json`)

The **Estimates** tab places 13 pairs and five drive spans in the same illustrative vehicle frame. Select a pair or shaft, rotate the model and hide the wheels to see obscured features. Amber markers denote body references, turquoise lines show estimated spans and white shows the selection. Marker sizes are graphical. The separate CAD files contain just this layer at the same origin. The DXF has one point per named reference and one line per shaft, in millimetres.

Estimate layer with the transmission support selected (`study/Estimates.png`)

**Scope.** These are hypotheses for packaging studies. None is a surveyed Turbo pickup, articulation axis, manufacturing dimension or safe clearance. The donor is an owner-identified 964 Carrera 2 widebody. The 993 workshop body drawing covers the Carrera family and has no confirmed Turbo-to-axle transform. The driving replay still uses the previous gear and tyre model. No motion, stiffness or strength calculation uses these estimates.

## Coordinates

The origin is on the ground below the nominal front axle. X increases forward, Y to vehicle left and Z upward. Rear axle X is −2,272. Left and right are mirrored with identical X and Z. Fractional numbers in the files preserve the calculation. Rounded values below are appropriate for review. A reference hole need not coincide with a strut axis or the centre of a rubber mount.

| ID | Body reference | X | Y left / right | Z | How height was estimated |
|---|---|---:|---:|---:|---|
| P3 | Front side member | 189 | ±335 | 227 | Above P18 by N |
| P4 | Front strut reference | 31 | ±434.5 | 682 | P3 plus 455 from side view |
| P5 | Outer crossmember | −169 | ±385 | 226 | Assumed front bolt height plus donor seat depth |
| P6 | Inner crossmember | −195 | ±102 | 173 | Mi E body surface relative to D head |
| P12 | Transmission support | −1,730 | ±139 | 168 | C–D candidate pair and H seat proxy |
| P13 | Subframe, front | −1,979 | ±467.5 | 199 | Below P22 by T |
| P14 | Subframe, rear | −2,569 | ±486.5 | 417 | Above P13 by S |
| P15 | Rear strut reference | −2,328 | ±446.7 | 549 | P13 plus 350 from side view |
| P16 | Engine support | −3,038 | ±374 | 475 | Assumed level with P22 |
| P17 | Rear bumper attachment | −3,052 | ±504 | 398 | P19 plus 265 from side view |
| P18 | Front jack reference | −461 | ±665 | 129 | Mi F–G height difference applied to P19 |
| P19 | Rear jack reference | −1,706 | ±618 | 133 | Below P22 by P |
| P22 | Inner engine support | −3,068 | ±320 | 475 | Above P12 by R |

The six-hole transmission bracket remains incomplete. Only its P12 pair is placed. The build retains empty fields for axes, installed points, actual alignment and vehicle registration in reference evidence (`evidence.json`). That file must be byte-identical to the earlier reference (`../993-turbo-sources-20261229/evidence.json`). [Previous research and source links](../993-turbo-sources-20261229/README.md) explain the scan scope, PET revisions and alignment data.

### Locating the drawing

The source mesh (`../993-turbo-20261227/Comparison.usdc`) has 2,400,031 vertices in a provisional tyre-based frame. The working scale is inherited. The earlier [wheelbase check](../993-turbo-20261227/README.md) found about 2,278 mm. The donor's support, load and ride height are unknown. The build uses local differences and never assigns its absolute heights to the Turbo.

- Within the eight 18 mm radius windows in [estimates.py](estimates.py), average the vertices up to 2 mm above the local fifth percentile in Z. The two outboard front boss candidates span 766.7 mm against P5's 770 mm. They differ from the two withdrawn cover fixings (`../../twins/964-chassis/front-seating-20261106/README.md`). Their X midpoint implies a drawing zero at −19.4 mm. The measured discrepancy exceeds the drawing tolerance, so this is a weak placement anchor.
- The outer transmission head candidates (`../../twins/964-chassis/fastener-visibility-20261106/README.md`) span 434.7 mm. Assuming the 964 Mi frame sheet (`../../twins/964-chassis/owner-frame-data-20261105/source-coordinates.csv`) H–G offset of 29 mm transfers to the 993 and G corresponds to P19, the 993 P12–P19 result predicts an inner row 4.12 mm forward of H. C–D gives 4.58 mm and E–F 44.51. Both have about 278 mm span. This favors C–D conditionally. Neither row is a measured body hole.
- Apply X = X₀ − s for drawing station s (`mounts.csv`). Give equal weight to the front and C–D origins of −19.38 and −32.15 mm. This gives X₀ = −25.77 mm, with 12.78 mm disagreement before averaging. E–F instead gives X₀ = −5.80 mm, shifting every X forward by 19.96 mm. X ranges bracket all three single anchors plus 7 mm for wheel-centre sensitivity and the listed station limits. P3 has no printed longitudinal tolerance. Half-span tolerances cover only the printed dimension under symmetry.
- Four unprinted stations use linear interpolation along repair plans 5-10 and 5-11 (`review/workshop-III.pdf#page=37`), rendered at 300 dpi with the upper left as origin. Mean pixel x for P3 and P5 is 1,016 and 1,266.5. P4 and P6 at 1,127 and 1,285 give s = −56.4 and 169.4. On the next page P13, P14 and P17 are 380, 799 and 1,126.5. Interpolating P15 at 627.5 and P16 at 1,117 gives s = 2,301.9 and 3,012.0. The booklet drawing (`review/booklet.pdf#page=67`) gives estimates within 6 mm using the same method. These illustrations share artwork. Their relative scale varies. The calculation uses ±10 mm front and ±25 rear as digitisation scenarios only.

### Heights and checks

Workshop 44-3 (`review/workshop-II.pdf#page=262`) gives the Carrera 4S RoW front reference of 144 mm. This is a pose assumption, with 134–164 mm spanning sport and standard comparison settings. 44-12 (`review/workshop-II.pdf#page=272`) locates that reading at the bottom of the outer bolt head. It is distinct from the body seat. The Mi sheet adds 82 mm for D. Its E seat is 29 mm higher than D's bolt head. H's head is 13 mm lower. Add the local C–D minus H surface difference of 0.65 mm and a 36 mm H seat offset for P12. The alternate CH depth assumptions are 72 mm for D and 22 mm for H. H is an outer fastening, so the inner seat height is an extrapolation.

The five factory diagonals (`mount-offsets.csv`) supply unsigned height differences. Signs use the working assumption that both engine supports are high, consistent with the rear side view. N and S use the direction apparent in the front and rear side views. P4, P15 and P17 have rough side-view height allowances of ±30, ±50 and ±50 mm. P16's assumed level has a ±50 mm allowance and P6's transferred height ±20 mm. The Z columns propagate the independent extremes of the direct and projected dimensions, so the ranges can be very broad. They are sensitivity tests. They cannot quantify wrong part identity or variant differences.

Recomputation from the resulting coordinates puts all five direct and horizontal distances inside their printed ±3 mm limits. N has the largest discrepancy at 2.42 mm. These are internal consistency checks because the same dimensions helped place the points.

## Driveshaft estimates

| Span | Main estimate | Sensitivity range | Second calculation |
|---|---:|---:|---:|
| Front CV centre to centre, each side | 468 | 416–524 | 496 |
| Rear CV centre to centre, each side | 512 | 461–568 | 536 |
| Centre drive, coupling plane to coupling plane | 1,413 | 1,275–1,591 | 1,453 using E–F |
| Centre shaft, assumed tip to tip | 1,413 | 1,215–1,651 | Unknown spline geometry |

**Half-shafts.** The front PET plate (`study/pet233.png`) and rear PET plate (`study/pet275.png`) are illustrations. Assuming a uniform scale along each shaft, project the vector between apparent joint centres onto the tip-to-face axis and divide by the drawn end-to-end distance. The ratios are 0.750 front and 0.756 rear. Scale by the 624 and 678 mm replacement references (`sources/shaft-references.csv`) as an explicit endpoint assumption. The parts register retains the exact Porsche suffixes. GKN's separate 679.5 mm one-joint assembly has different ends and is excluded.

estimates.json (`estimates.json`) preserves the four picks per image in order from wheel stub tip to outer centre, inner centre and flange face. Reproduce the crops with pdftoppm at scale-to 1460, x 132, y 190, width 740, height 450, PET pages 233 and 275. Move each joint ±12 pixels along the axis and each outer endpoint ±6 pixels, then change the total length ±20 mm. These choices stress the assumed proportions and unknown plunge. An exploded diagram may be distorted beyond those variations. Neither catalogue listing specifies installed length.

**What comes from the 964 mesh.** On each side, fit a cylinder to the exposed rod between transverse magnitudes 305–375 and 485–530 mm. Radii are 15.47 and 15.44 mm. On the separate 270–300 mm strip, the median absolute radial errors are 0.41 and 0.32 mm and the 95th percentiles 1.23 and 0.92 mm. This tests the visible sections, not the hidden joint centres. Project circle fits to the inboard housing region and tyre onto the rod in X–Z. Treat both rotation axes as transverse. The inferred spans in the donor pose are 522 and 545 mm. The donor's vertical drops of roughly 125 and 109 mm are consistent with droop but its support state is unknown.

Use the mean inferred inner station of 144.5 mm and mean longitudinal step of 40.2 mm for the rear Turbo estimate. Use the PET span to solve for the outer station. At the front assume no longitudinal step, put the wheel stub tip 10 mm outside the nominal wheel mounting plane and subtract the drawn tip-to-centre allowance. Both half-shafts are level at the previous model's unloaded hub display heights. These are illustrative endpoint locations, with no bump, steering or torque load.

For a second calculation, use the scanned annulus at |Y| 685–730 and radial distance 110–140 mm around each tyre centre. Its median transverse station minus the estimated outer pivot gives a mean 45.1 mm inset. Assume this annulus represents the inboard disc face. A shield could bias that assumption. Subtract this inset, the 993 disc height and the donor inner station from the wheel mounting half-span. Include the rear longitudinal step. The alternative gives **496 front and 536 rear**. The 28 and 24 mm discrepancies show model sensitivity and were not averaged away.

**Longitudinal drive.** This has the weakest support. The 964 donor provides a gearbox-region surface only. At each side, take the 98th percentile of X within −1,650 to −1,530 mm, |Y| 34–50 and Z 297–330. The mean edge at X −1,588.3 lies 148.5 mm ahead of C–D. Transfer that offset from P12 and assume the front coupling plane lies at P5. Subtracting 148.5 from the 1,561.7 mm support spacing gives 1,413.2 mm. The display uses opposite end heights at the front wheel axis and 10 mm above the rear axis, choosing one possible hypoid direction for illustration. PET 301-10 (`review/plate154.png`) breaks the central tube drawing, precluding length scaling.

Vary the support stations within their drawing limits, use both carrier rows and allow ±60 mm per interface for the housing and front support assumptions. For physical tip-to-tip length, assume the net effect of spline engagement and recesses is zero centrally and test ±60 mm more. This is a coarse packaging placeholder. None of the assumed interface positions is present as an identified AWD flange on the donor. The earlier 964 catalogue figure of 1,401 mm was excluded.

## Files and verification

[Estimated layer source](estimates.py) · Structured result (`estimates.json`) · [Prior evidence and source archive](../993-turbo-sources-20261229/README.md) · Reference-only drawing (`993-reference.dxf`) · Checksums (`SHA256SUMS`)

The build checks the donor USD input, the Mi/CH transcription, both local PET editions and previous reference hash. It recovers the original replay, verifies the exported geometry, requires all five diagonal checks to pass and writes the estimates separately. Rebuild in a new private sibling with the five Python files, viewer template, sources and review folders, preserving the earlier sibling folders and Mac inputs.

```sh
umask 077
uv run --offline --no-project --with ezdxf --with numpy --with scipy --with trimesh --with usd-core python -B assemble.py
for m in 993-AWD Drive-axes Estimated-993
do
  usdchecker "$m.usdc" && usdchecker --arkit "$m.usdz"
done
```

To replace these estimates, the most useful measurements are a common body-to-wheel datum on a stock Turbo, the uncovered P5 and P12 seats, the two actual AWD coupling planes and the inner and outer CV centres at recorded ride height. Keep the exact shaft revisions and measure spline insertion separately.
