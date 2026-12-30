# 993 Turbo | Body references and shaft lengths

29 December 2026 · Swiss 1PF316 road reference · Private Mac build

Interactive twin (`index.html`) · Quick Look (`993-AWD.usdz`) · GLB (`993-AWD.glb`) · USD (`993-AWD.usdc`) · Repair drawing (`993-reference.dxf`) · Mounting references (`mounts.csv`) · Evidence and open values (`evidence.json`)

**Use this model for geometry review.** The 993 workshop measurements, 964 surfaces and Swiss Turbo component layout have separate frames. No survey locates the fitted pivots in the body. The model keeps all installed mount coordinates, axes, clearances and the body-to-vehicle transform empty.

## Free-source update

View the five diagonals (`index.html#mounts`) · Drawing offsets (`mount-offsets.csv`) · Shaft evidence (`index.html#shafts`) · Part and length sources (`sources/shaft-references.csv`) · [Prior build](../993-turbo-verification-20261229/README.md)

**The strongest length measurement is 679.5 mm for GKN 302361, from the wheel stub tip to the inboard shaft tip.** The inboard joint is separate. This is a component reference for the 300 kW Turbo 4. The assembled car’s joint spacing and longitudinal shaft length remain unknown. The 3D files carry the evidence on the CV, tube and transmission carrier objects. Their illustrated positions and dimensions remain schematic.

No free, calibrated underside scan for a stock 993 Turbo surfaced in the sources checked. [Wolfe Classics](https://www.wolfeclassics.com/shop/p/1996-porsche-911-turbo-3d-scan) describes an exterior scan. [3D Scan Garage](https://www.3dscangarage.com/vehicles/porsche/911) names the 993 Turbo in its generation list but the available scan covered a 991 panel. [CarGeometry](https://cargeometry.org/porsche/109-porsche-911-carrera-coupe-993-19941998-body-dimensions.html) identifies a Carrera. The [Celette fixture listing](https://www.richtsatz-express.de/index.php/versteckte-kategorieliste/category/1639-porsche) adds 564.307 for the 993 to the 964 set. The [fixture illustrations](https://celettejig.com/en/home/11-porsche-911-964-993-from-1989-to-1998-composite-jigs-mzx-generation.html) lack calibrated coordinates. No paid assets or inferred pixel dimensions were used.

### Viewer controls

- Choose **Rear** and hide both wheels to see the revised lower wishbone, three adjustment links and the drop link under the spring seat. **AWD path** includes the compliant front support and transmission carrier. The casing is cut away to show the viscous element.
- **Gear axes** compares the two final drives at the same scale. The separate 3D file (`Drive-axes.usdz`) contains axis markers and nominal seal envelopes. The local frames are spaced for inspection.
- **964 front** and **964 carrier** show two new crops of the full saved donor mesh. Drag to orbit, scroll to zoom or use arrow keys and +/− on the canvas. The 993 overlay is disabled on these views. Marks follow the projected observations, even if hidden on the far side.
- **Mounting points** shows a scaled plan and a separate column for reference pairs without a longitudinal station. The [original AWD documentation](../993-turbo-awd-20261227/README.md) still describes the wheel model, photo reconstruction and 445-sample drive replay. The shaft speeds (`shaft-speeds.csv`) are byte-identical to that build.

## 1 · Which dimensions transfer?

The [repair sheets, pp. 35–38](https://raw.githubusercontent.com/pubstack/pubstack.github.io/master/static/993/Porsche_993_Workshop_Repair_Manual_III.pdf#page=35) are in the local workshop file (`review/workshop-III.pdf#page=35`). Its Volume V introduction on PDF p.27 identifies Carrera, Carrera 4 and Targa. The sheets establish **993 body reference dimensions**. Their application to the stock Turbo still needs confirmation. No distance was taken by scaling an illustration.

| Reference | Centre span in mm | Status |
|---|---:|---|
| P3 · front side member | 670 ±0.5 | The comparable 964 drawing gives 610 ±1. Do not register on this pair. |
| P4 / P15 · strut references | 869 ±2 / 893.4 ±1.5 | Selected holes, with unknown strut axes. |
| P5 / P6 · front crossmember | 770 ±2 / 204 ±2 | Outer M12 × 1.5, inner M10. Workshop 5-11, 40-1 and PET 401-00 agree. The booklet p.113 (`review/booklet.pdf#page=68`) mislabels the outer position M10. |
| P12 · transmission | 278 ±1 | M10. PET 307-00 shows six body attachments. One pair does not define the entire bracket. |
| P13 / P14 · rear subframe | 935 ±1.5 / 973 ±1.5 | M12 × 1.5. Longitudinal separation 590.6 ±1. |
| P16 / P22 · engine supports | 748 ±1 / 640 ±1 | Distinct reference holes. No installed mount-height or preload information. |

**Resolved drawing conflicts.** Repair page 5-9 assigns R to P12–P22, with 1,447 ±3 mm direct and 1,414 ±3 mm horizontal. P connects P19–P22. The duplicated endpoint in the booklet p.111 (`review/booklet.pdf#page=66`) is superseded here. The rear bumper absorber span P17 also reads 1,008 ±1 mm in both magnified drawings. The old transcription was 1,006 mm. The revised DXF preserves the drawing origin, updates P17 and labels R separately. Its crosses are point markers. Prior builds remain intact.

**Independent calculation.** Assume symmetric hole pairs, with common height and longitudinal station within each pair. Subtract the two opposite-side longitudinal runs to P22. Using the horizontal R and T dimensions gives √(1414² − 459²) − √(1344² − 787.5²) = **248.31 mm** from P12 rearwards to P13. The [prior limits calculation](../993-turbo-chassis-20261227/README.md) gives 240.54–256.09 mm using shared dimension bounds. The P12 station is 1,704.69 mm behind drawing zero. Drawing zero has no measured tie to the front axle.

For P13–P14, √(590.6² + 954²) = **1,122.018 mm** in plan, within the printed 1,122 ±3 mm. Combining that nominal calculation with 1,143 ±3 mm direct suggests an unsigned height difference of about 218 mm. This conditional value has no assigned sign or absolute elevation. No tolerance claim follows from the small closure residual.

### Locating the transmission support relative to the body

Using workshop 5-9, the rear jack reference P19 and the transmission pair P12 both have diagonals to the opposite inner engine reference P22. The difference of their longitudinal runs puts **P12 24.88 mm aft of P19**, conditional on symmetric pairs. The calculation is √(1654² − 938²) − √(1414² − 459²) in mm. Taking the 32 endpoint combinations for P and R (±3 each), and P19, P12 and P22 spans (±1 each), gives **17.37 to 32.37 mm**. P22 has the same width in both terms. This interval is narrower than the separation of the donor’s two candidate rows. It can help distinguish them only after P19 and the longitudinal direction are established on a matching shell.

Five drawing comparisons (`review/mounts.png`) cover the identified endpoints N, P, R, S and T. Choose a pair in the viewer or isolate its PLAN layer in the DXF. The DXF uses the drawing stations and half-spans. The independent workshop horizontals and direct measurements are separate columns in mount-offsets.csv (`mount-offsets.csv`). For N the assembled drawing gives 1,192.59 mm versus the printed 1,195 ±3 mm. All five close within the printed limits. U remains excluded because P23 has no unambiguous identity.

Each offset gives |Δz| = √(D² − H²) from the printed direct D and horizontal H. The interval combines opposite tolerance endpoints with a physical minimum of zero when the intervals overlap. This gives independent ranges for each diagonal. For S the printed horizontal gives 218.09 mm in height magnitude, slightly different from the value using the reconstructed plan above. Neither gives a signed elevation. Drawing s increases rearwards, transverse positions are ± half-span under symmetry, and drawing zero remains independent of the vehicle frame. Station bounds come from the prior chain calculation (`../993-turbo-chassis-20261227/drawing-stations.csv`). P3 has no printed longitudinal tolerance.

**Body interfaces.** [PET 801-20](https://files.porsche.com/f/332100/f97ce31af4/kat017-e-911-98-katalog.pdf#page=353) lists a common floor and Turbo-specific gussets 993 502 177 01 and 178 01. [801-25](https://files.porsche.com/f/332100/f97ce31af4/kat017-e-911-98-katalog.pdf#page=356) identifies left and right engine mountings 993 501 045 00 and 046 00, plus rear body crossmember 993 501 075 00 or 01. Workshop p.152 (`review/workshop-III.pdf#page=152`) identifies welded connections to the side member. These are separate from the rubber engine mounts and removable axle frame. Shared part listings alone cannot confirm Turbo hole locations.

## 2 · What the Mac scan can show

The source is the full 964 Carrera 2 underside preserved in USD (`../993-turbo-20261227/Comparison.usdc`), 2,400,031 vertices and 4,684,929 triangles. The source record (`../../twins/964-chassis/derived/scan-recalage-20260925.json`) records provisional millimetres and an axle estimate based on the tyres. The external OBJ archive was unavailable. No calibrated same-car 993 Turbo scan was found. The photo body has an artificial lower surface.

The front and carrier views retain **58,831** and **198,368** original triangles respectively. The build checks the coordinates and face incidence against the saved mesh before browser quantisation. The front indices (`ScanFront-faces.npy`) and carrier indices (`ScanGear-faces.npy`) are zero-based. The scan is private and excluded from the exported Turbo models.

- Front view (`review/chromiumScanFront.png`) shows original faces 574508 and 537229. The seating review (`../../twins/964-chassis/front-seating-20261106/README.md`) favours fixings retained by a cover. These two surfaces cannot identify P5 or P6.
- Carrier view (`review/chromiumScanGear.png`) shows outer head witnesses 1601878 and 1618446. The recomputed four-round adjacent sets contain 125 and 127 faces and 78 and 77 vertices, matching the earlier review (`../../twins/964-chassis/fastener-visibility-20261106/README.md`). Neither point is a bolt centre.

**Four inner features.** Two distinct rows have nearly the same lateral spacing. In nominal scan units C–D measures **277.9 mm**, E–F **278.0 mm**, and their average longitudinal positions differ by **39.9 mm**. Both spans resemble P12. Choosing either on that basis could shift the inferred reference by almost 40 mm.

These are distances between means of raised surface samples. Four visual windows use X −1736 or −1697, Y −132 or +144, radius 18 mm. Within each, retain vertices up to 2 mm above its fifth percentile in Z. No circle, axis, fastener shape, transformation or nominal span was fitted. Sensitivity check (`carrier-sensitivity.csv`) repeats at 1, 2 and 3 mm with all vertices and two disjoint random halves. Across all runs the spans range from 276.75 to 278.94 mm and row separations from 38.60 to 41.09 mm. These ranges indicate sensitivity to sampling only. They are neither scanner accuracy nor a second physical observation.

## 3 · Suspension and camber

**Front camber reference is −20′ ±10′ (−0.333° ±0.167°), with a maximum 10′ left-to-right difference.** The [signed workshop table on p.263](https://raw.githubusercontent.com/pubstack/pubstack.github.io/master/static/993/Porsche_993_Workshop_Repair_Manual_II.pdf#page=263) gives this value across the three non-RS columns. Page 265 (`review/workshop-II.pdf#page=265`) includes Turbo in the alignment card instructions and points back to the tables for missing values. The signed table has no separately headed Turbo column. The [1997 Turbo transcription](https://charm.li/Porsche/1997/911%20Turbo%20AWD%20F6-3600cc%203.6L%20SOHC%20Twin%20Turbo/Repair%20and%20Diagnosis/Steering%20and%20Suspension/Alignment/Specifications/Front%20End%20Alignment/Turbo%20Model/) gives the magnitude and tolerance, leaving the sign unclear. [J&L’s 993 Turbo listing](http://www.jltechno.com/en/alignment_specs.php?ModelID=615631&ModelName=911%C2%A0TURBO%C2%A0%28993%29&brand=PORSCHE) gives −0.5° to −0.2° on both front wheels, consistent with the rounded endpoints. Its nominal column is blank. Only the camber bounds were used. This corroborates the negative sign. The illustration was already at −20′, so the evidence changed and the wheel angle stayed in place.

The camber comparison assumes straight wheels at DIN kerb with full tank, spare and tools. The height table (`review/workshop-II.pdf#page=262`) places 174/157 mm in US brackets. No Swiss Turbo ride height is inferred. The lower face of the outer front crossmember bolt and the rear subframe mating surface are separate measurement datums, as shown on p.272 (`review/workshop-II.pdf#page=272`).

- [Workshop p.205](https://raw.githubusercontent.com/pubstack/pubstack.github.io/master/static/993/Porsche_993_Workshop_Repair_Manual_II.pdf#page=205) lists Turbo bars of 22/21 mm outside the US, versus 22/19 mm for the US. The model uses the Swiss configuration. The front link runs from bar to wheel carrier. The front strut upper camber screw is M12 × 1.5 and the lower fastener M14 × 1.5 per pp.207–208 and PET pp.231–232. No bolt-centre separation was inferred.
- Rear diagram, 44-13 (`review/workshop-II.pdf#page=273`) shows lower arms 1 and 5 meeting the same outer joint. Arms 2, 3 and 4 represent the toe, camber and kinematic toe adjustments. The model now shows five paths.
- [Porsche TI 7/16, 1996–98 Turbo](https://static.nhtsa.gov/odi/tsbs/2016/MC-10198558-9999.pdf#page=9), Fig. 11, confirms the revised service assembly. Link 993 333 073 04 connects the bar to the joint bearing below the lower spring seat. The 21° in Fig. 9 is an initial joint orientation. Final position can change for tension-free connection. The original spring seat setting and the 3, 5.5 or 8 mm intermediate piece are vehicle-dependent. No fitted variant was assumed.

## 4 · Drivetrain

### Lengths by component

| Part and source | Catalogue length | Limit on use |
|---|---:|---|
| [Lauber 880538](https://parts.kz/auto/brands/LAUBER/?article=880538) front exchange axle | 624 mm | Cross-reference 993 349 038 02. No length established for .03. |
| [Lauber 880537](https://parts.kz/auto/brands/LAUBER/?article=880537) rear exchange axle | 678 mm | Cross-reference 993 332 024 10 through MY96. No transfer to .12 or .13. |
| [General Ricambi PO3020](https://www.generalricambi.it/wp-content/uploads/2017/01/DRIVESHAFTS2016_Web.pdf#page=298) rear L/R | 678 mm | 993 3.6 Turbo 300 kW manual, from March 1995. No endpoint or plunge convention in the application row. |
| [GKN Löbro 302361](https://citroens-club.ru/applications/core/interface/file/attachment.php?id=10160#page=387) rear L/R | 679.5 mm | Wheel-side joint with shaft. GKN's length convention (`sources/gkn.pdf#page=2`), application (`sources/gkn.pdf#page=387`), part index (`sources/gkn.pdf#page=648`) and type 25 (`sources/gkn.pdf#page=778`) agree. No direct mapping to a particular Porsche suffix. |

The GKN 2009 application table (`sources/gkn.pdf#page=387`) specifies the 300 kW manual Turbo 4 from March 1995 to September 1997. Its front joint 302372 has 26 external teeth, 25 internal spline gaps and 48 ABS teeth. The listed inboard rear kit 302303 has other Porsche numbers in the OE index (`sources/gkn.pdf#page=711`). A matching Turbo bolt circle has not been established. [PET 401-10](https://files.porsche.com/f/332100/f97ce31af4/kat017-e-911-98-katalog.pdf#page=234) marks front .03 from MY96 and [501-05](https://files.porsche.com/f/332100/f97ce31af4/kat017-e-911-98-katalog.pdf#page=276) changes rear shafts and joints at MY97. The Swiss approval is a vehicle type, with no identified fitted shaft revisions.

[Porsche exchange catalogue 301-00](https://files.porsche.com/f/332100/5122b2d5a0/kat097-e-atk-12-katalog.pdf#page=214) assigns **1,401 mm** to item 1, the earlier .21 core. Item 2 uses .24 and exchange AX with no length. Compare the local table (`sources/porsche-atk.pdf#page=214`) and earlier edition (`sources/atk.pdf#page=86`), which ends item 1 in 1994. [Porsche training §3903](https://www.scribd.com/document/901012944/1995-Carrera-4) describes a 2.5 mm tube wall, gearbox clamp and sliding front connection for the Carrera 4. [PET 301-10](https://files.porsche.com/f/332100/f97ce31af4/kat017-e-911-98-katalog.pdf#page=155) groups its tube with G64.51/52. The wall thickness is retained as a shared-part reference only. No length follows from it.

The web transcriptions (`sources/shaft-references.csv`) preserve the four supplier records. The Lauber and Ricambi rows were reviewed in publicly indexed catalogue results. Their linked pages may be inaccessible directly. The build checks the transcription hash, Porsche cross-references and local GKN and ATK tables. No supplier length sets a wheel, joint centre or flange position. No purchase was made.

### Existing drive references

Gear axes GLB (`Drive-axes.glb`) · Gear axes USD (`Drive-axes.usdc`) · 107-entry register (`parts.csv`)

| Item | Confirmed component reference | Still unknown |
|---|---|---|
| [Rear G64.51](https://charm.li/images/IMP61Q313/euro425/892283409/) | 10 mm hypoid axis separation, 31/9 final, reverse 40/14, all six forward ratios checked | Sign and gearbox pose |
| [Front Z64.20](https://charm.li/images/IMP61Q313/euro425/836517298/) | Intersecting axes, 31/9, [Turbo application](https://charm.li/images/IMP61Q313/euro425/832512670/) | Fitted revision and spatial pose |
| [Transfer casing](https://charm.li/images/IMP61Q313/euro425/880398659/) | Internal viscous coupling. PET 302-05 pin 900 012 144 00, nominal Ø12 × 14, [projection 5.0–5.5 mm](https://charm.li/images/IMP61Q313/euro425/841731170/) | Pin positions and face coordinates |
| [Central tube](https://charm.li/Porsche/1997/911%20Turbo%20AWD%20F6-3600cc%203.6L%20SOHC%20Twin%20Turbo/Repair%20and%20Diagnosis/Transmission%20and%20Drivetrain/Drive%2FPropeller%20Shafts%2C%20Bearings%20and%20Joints/Drive%2FPropeller%20Shaft/Service%20and%20Repair/) | PET 301-10 gives four M12 × 1.5 × 35 at gearbox and four M10 × 25 at [front drive](https://charm.li/Porsche/1997/911%20Turbo%20AWD%20F6-3600cc%203.6L%20SOHC%20Twin%20Turbo/Repair%20and%20Diagnosis/Transmission%20and%20Drivetrain/Differential%20Assembly/Service%20and%20Repair/). Front rubber support connects to crossmember and tube. | Tube length, OD, flange patterns and tunnel clearance |
| [Front CV centring](https://charm.li/Porsche/1997/911%20Turbo%20AWD%20F6-3600cc%203.6L%20SOHC%20Twin%20Turbo/Repair%20and%20Diagnosis/Transmission%20and%20Drivetrain/Drive%20Axles%2C%20Bearings%20and%20Joints/Axle%20Shaft%20Assembly/Application%20and%20ID/) | Cap and corresponding flange recess. PET 401-10 and 501-05 list twelve M8 × 50 screws per front axle and twelve M10 × 50 per rear axle. Rear shaft revisions change at MY97. | Installed CV-centre lengths, working angles and plunge |

The gear study represents axis separation with centre lines. The rear example places the pinion on one side for display. Housing, marker widths, axial seal stations and relative arrangement of the two units are illustrative. The seals are dimensioned ID × OD × width in mm. Front input 25 × 65 × 10 and both outputs 40 × 60 × 9 come from PET p.193. Rear outputs 48 × 68 × 10 come from p.160. No torque split was inferred.

All 107 entries match page, item and part number in the English and German [Porsche Classic 993 PET](https://files.porsche.com/f/332100/f97ce31af4/kat017-e-911-98-katalog.pdf) copies on the Mac. 99 match number, plate and position in the PorscheFanatics snapshot (`../993-turbo-20261226/body/pf-all.csv`). Four of those have explicit Turbo tags. Editions share sources, and the register includes alternatives. The standard engine support chain on PET pp.115–116 runs through bracket 993 115 103 52, carrier 993 115 021 53 and two 993 375 049 05 mounts. It leaves the measured mating planes open.

## Reproduction and limits

The viewer works offline. To rebuild, place the four Python files, viewer.html.in and the review and sources folders in a fresh private sibling under work. Retain the dated inputs, local PorscheFanatics checkout, English and German PET and original 964 evidence records. The build checks hashes, geometry, part references, link topology and angle recovery. It reads both GLBs and USDs back and compares the USDZ payloads. The browser rounds vertex coordinates to 0.125 mm for display. The digital file checks do not establish precision on a physical car.

```sh
umask 077
uv run --offline --no-project --with ezdxf --with numpy --with scipy --with trimesh --with usd-core python -B assemble.py
for model in 993-AWD Drive-axes
do
  usdchecker "$model.usdc" && usdchecker --arkit "$model.usdz"
done
```

The remaining evidence is one calibrated survey of a stock 993 Turbo under recorded loading. Tie the hub axes, strut bores, crossmember, subframe and gearbox body holes, exposed tube end faces and engine mount seats to common body datums. Record the exact revisions and reserve independent points to test the fit. Until then the illustrative layout cannot support clearance, bump-steer, fatigue, manufacturing or vehicle setup decisions.
