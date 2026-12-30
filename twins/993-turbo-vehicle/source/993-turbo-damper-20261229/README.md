# 993 Turbo · Rear carrier, suspension travel and CV plunge

Private Mac study · Swiss 1PF316 · MY97 AWD with 18-inch wheels · 29 December 2026

Open the updated twin (`index.html`) · 3D replay (`993-Travel.usdz`) · USD stage (`993-Travel.usdc`) · Checkpoints (`checkpoints.csv`) · All corner records (`corners.csv`) · Motion data (`motion.json`)

**The revised lower eye removes the previous shaft-to-damper intersection in the model. Overall clearance still fails.** The straight approximation of rear arm 3 intersects the spring envelope, and the front rim and rear arch remain flagged. The installation geometry, stop engagement and usable CV stroke on a specific car remain unknown. All motion is quasi-static. No setting here is a fit or safety approval.

The viewer opens on the rear axle. The gold pin connects the lower eye to the toe arm. Red links indicate the worst spring and damper overlaps. Drag to rotate. **Droop** and **Bump** choose the last common grid positions inside an illustrative centred Bilstein B8 stroke at the current rack setting. **Play travel** and the 20-second USD replay deliberately retain the entire ±80 mm stress test, including conflicts. Negative stroke margin means the comparison stroke is exceeded. A positive number does not establish safe travel.

Rear carrier and live checks (`Preview.png`)

## Results

| Quantity | Front | Rear |
|---|---:|---:|
| Extended wheel sweep, mm | −80 to +80 | −80 to +80 |
| Required damper stroke across all poses, mm | 160.8 | 143.6 |
| B8 catalogue stroke for comparison, mm | 103 | 109 |
| Estimated straight travel with stroke centred, mm | −57.9 to +54.0 | −62.8 to +59.3 |
| Common wheel interval across the steering sweep, mm | −56.9 to +43.2 | −62.8 to +59.3 |
| Camber, full sweep | −4.09° to +7.87° | −1.58° to −0.89° |
| Straight toe per wheel, full sweep | −1.09° to +0.04° | −0.44° to +0.71° |
| Peak inner / outer CV, full sweep | 11.44° / 26.64° | 10.12° / 10.65° |
| Peak inner / outer CV, centred stroke case | 8.27° / 26.08° | 8.32° / 8.97° |
| CV centre span change from neutral, full sweep, mm | −22.63 to +13.68 | −7.36 to +0.71 |
| Required total span change, full sweep, mm | 36.31 | 8.07 |
| Required total span change, centred stroke case, mm | 28.11 | 5.36 |
| Closest nominal tyre lip gap, full / centred case, mm | −8.8 / +0.8 | −9.4 / −8.8 |

The front model is unchanged. Zero travel uses the [earlier static targets](../993-turbo-estimates-20261229/README.md). Wheel-centre travel increases in bump. Positive toe is inward. At steering lock the CSV gives heading and toe change from zero travel at the same rack setting. An empty toe cell at lock is intentional. The rack runs from −60 to +60 mm in 2 mm steps using the [prior steering assumptions](../993-turbo-travel-20261229/README.md). These are estimated limits. The rear is independent of steering. There are 4,941 front and 81 rear solved poses plus their mirrors. The fixed centre coupling span stays at 1,413.2 mm by construction.

## Mount correction

The workshop exploded view (`../993-turbo-estimates-20261229/review/workshop-II.pdf#page=233`), removal and installation sequence (`../993-turbo-estimates-20261229/review/workshop-II.pdf#page=248`) and [Turbo service bulletin, Figure 11](https://static.nhtsa.gov/odi/tsbs/2016/MC-10198558-9999.pdf#page=9) place the lower eye in the wheel-carrier clevis with the outer stud of arm 2 passing through it. An [independent assembly account](https://rennlist.com/forums/993-forum/653082-removing-rear-suspension-7.html) corroborates this arrangement. The eye now follows the upright rigidly and the toe-arm ball lies on the same pin axis. The previous twin (`../993-turbo-travel-20261229/index.html`) had separate, unrelated offsets.

| Location at neutral | X forward | Absolute Y | Z up | Basis |
|---|---:|---:|---:|---|
| Rear hub | −2,272 | 752 | 316.3 | Prior wheel reference |
| Upper proxy | −2,327.6 | 446.7 | 549.1 | P15 body datum |
| Previous lower eye | −2,267 | 596 | 232 | Schematic |
| Revised lower eye | −2,327.2 | 582.0 | 183.1 | Carrier estimate |
| Revised toe-arm ball | −2,361.4 | 592.3 | 186.9 | Estimated stud projection |

Coordinates are in mm with vehicle left positive Y. Decimal places allow replay. They do not represent measurement accuracy.

- **Body.** Repair plan 5-11 (`../993-turbo-estimates-20261229/review/workshop-III.pdf#page=38`) gives 893.4 ±1.5 mm between the rear reference holes. A repeat pick using the P13–P14 spacing of 590.6 mm puts P15 about 353 mm aft of P13, within 4 mm of the existing interpolation. The reference does not establish a loaded damper pivot or its installed height. The previous upper proxy is retained.
- **Lower eye.** Porsche PET 501-00 lists the 1995-onward carriers 993 331 155 01 and 156 01. The [left carrier gallery](https://autobahnparts.com/part/porsche-911-993-oem-rear-left-spindle-wheel-carrier-hub-99333115501) supplies two views of a Carrera-family part. [Calibration code](carrier_photo.py) includes numeric picks and image hashes. A shared pinhole camera fit uses the [5 × 130 mm stud pattern](https://www.fuchsfelge.com/fileadmin/user_upload/Service/Download/Gutachten_Typgen_Verwendungsb/Typengenehmigung37027.pdf#page=20). Tip and clevis reprojection RMS are 1.10 and 1.69 px. The inferred eye centre lies 204.9 mm inboard of the bare flange and 140.8 mm radially from the hub axis. The gallery does not document a measured Turbo assembly.
- **Drawing cross-check.** An exploratory two-view estimate using the stud pattern on workshop p. 233 and the brake disc on p. 248 disagreed by tens of pixels between the two illustrations. The illustrations support the attachment arrangement only. The carrier estimate uses the two photographs.
- **Orientation.** The model assumes an 8 mm disc mounting thickness, one unchanged stud pattern between views, a forward and inward stud, and a pin perpendicular to the damper at neutral. It solves for −5.93° clocking and places the ball 12.5 mm beyond one half of the inferred 47 mm ear separation. The sensitivity table (`rear-damper.csv`) varies camera focal length, orientation and thickness independently. Physical clocking and ball offset remain uncertain.
- **Linkage.** The 42-22 tightening reference (`../993-turbo-estimates-20261229/review/workshop-II.pdf#page=249`) is taken as the neutral pose, with the arm 2 ball and inboard joint at equal height. This is an assumption. Six remaining bracket shifts are fitted to the [generic rear curve](https://forums.pelicanparts.com/7310702-post152.html) using the previous regularisation. Peak fitted discrepancy is 2.44 arcminutes. The curve comparison (`linkage-comparison.csv`) retains the original schematic baseline. The revised rear damper-to-wheel travel ratio from 25.4 to 76.2 mm droop is 0.857. A [993 owner's check](https://rennlist.com/forums/993-forum/1456830-993-wheel-rates-2.html) gives 0.86 on a different setup. This comparison was withheld from the fit.
- **Mac scan.** The external raw-scan volume was unmounted. [The input check](audit.py) reopened the Mac scan copy (`../993-turbo-20261227/Comparison.usdc`), hash-checked it and re-fitted both exposed 964 shafts from the 2,400,031 donor vertices. Held-out 95th-percentile radial residuals were 1.23 and 0.92 mm. The mean inner station of 144.5 mm and X step of 40.2 mm reproduce the inherited shaft assumptions. The 964 strut reference span (`../993-turbo-20261227/manual-spans.csv`) is 601.5 or 616.6 mm depending on year. Its attachment coordinates were excluded. Input record (`audit.json`) keeps unknown Turbo measurements null.

## Stops and joint limits

**What Porsche confirms.** TI 7/16 (`../993-turbo-estimates-20261229/review/TI7-16.pdf#page=1`) covers MY96–98 Turbo. It identifies the replacement front struts 993 343 041/042 39, rear 993 333 051 39 and rear additional spring 964 333 105 82. PET 502-02 lists stop plate 993 333 503 00. The manual (`../993-turbo-estimates-20261229/review/workshop-II.pdf#page=252`) distinguishes the helper and stop plate. None of these gives stop engagement, compressed bump rubber height or installed rebound stroke. The 25 mm settling motion and the shaft touching the subframe with a strut removed do not define operating limits.

**Separate stroke comparison.** Bilstein lists 421–524 mm for the [front left](https://cart.bilsteinus.com/strut-35-195276.html) and [front right](https://cart.bilsteinus.com/strut-35-195283.html) B8 struts, and 375–484 mm for [rear B8 24-325417](https://cart.bilsteinus.com/shock-24-325417.html). The rear catalogue cross-references the RoW .12 and .35 numbers in TI 7/16. These are alternative dampers. The [manufacturer's measurement points](https://academy.bilsteinus.com/knowledge/how-do-i-measure-collapsed-and-extended-length) differ from the model's body and upright references. Only length changes are compared. Stroke is split equally about neutral with no reserve. Wheel limits by rack position (`stroke-comparison.csv`) solve the nonlinear damper motion for each side. 124 boundary poses (`stroke-endpoints.csv`) supplement the interior 2 mm grid. These endpoints belong to this hypothetical comparison.

**CV plunge.** The local PET (local source) pp. 234 and 276 identify front joint 964 349 030 00 and shaft 993 349 038 03, rear joint 993 332 030 00 and MY97 shaft alternatives 993 332 024 12 / 13. GKN application p. 387 (`../993-turbo-estimates-20261229/sources/gkn.pdf#page=387`) mentions 302303, but its OE lookup p. 711 (`../993-turbo-estimates-20261229/sources/gkn.pdf#page=711`) lists older 911 references. The replacement lengths (`../993-turbo-estimates-20261229/sources/shaft-references.csv`) also include earlier suffixes. Total axle length cannot establish plunge.

[GKN's generic VL design](https://www.gknautomotive.com/en/aftermarket/portfolio/constant-velocity-joints/) is rated at 50 mm plunge and 22° articulation. The Porsche joints have no confirmed match to that specification. If one joint supplied 50 mm total stroke, the full-sweep span demands alone would require a neutral position 22.63–36.32 mm from compression in front and 7.36–49.29 mm in back. This follows from −minimum span change through total stroke minus maximum span change. This example ignores reserve, joint sharing and angle-dependent limits. No pass is assigned. The actual minimum and maximum working spans and neutral positions must be tied to the exact shaft variants.

## Remaining conflicts

Negative gaps mean overlap of proxy shapes. They are unsuitable as physical interference depths. The [previous envelope definitions](../993-turbo-travel-20261229/README.md) apply except for the revised rear lower seat and new link checks.

| Check | Result over the ±80 mm study |
|---|---|
| Rear shaft to damper | At rest, −26.6 mm became +19.8 mm. Worst case, −29.3 mm became +15.0 mm. Across the selected carrier variations the lowest gap is +5.4 mm. |
| Rear drive to spring assembly | The [993 PSS10 instructions](https://doczz.net/doc/5710721/porsche-993-pss10) give 195–210 mm from mounting screw centre to seat top. For that independent height comparison, minima at 195, 202.5 and 210 mm are −3.9, +1.9 and +7.9 mm. The earlier 37% seat rule gives −22.0 mm with the new eye. Camera and clocking alternatives can also reverse the result. |
| Rear links | The straight arm 3 capsule enters the solid coil and perch envelope at every sampled height. Its minimum signed separation is −65.2 mm. Arm 3 or 5 also intersects the simplified lower damper barrel, with minimum −29.0 mm. The shared toe-arm stud is excluded from the barrel check. Resolve actual link profiles, pivots and coil geometry before interpreting this physically. |
| Tyres and wheels | Nominal rear lip overlap reaches 9.4 mm. The front rim barrel still overlaps its lower seat by about 1 mm. Lip positions are inferred from a photograph. |

The seat study and the B8 stroke filter describe independent comparisons. They do not describe one certified assembly. The replay shows the midpoint seat and schematic links. It has no dynamic tyre or bush compliance, body roll, stop forces, powertrain movement or CV boot surfaces.

## Reproduction and checks

Use a new private sibling folder for rebuilding so this snapshot remains intact. Keep the existing Mac source packages alongside it. Run [audit.py](audit.py), [sweep.py](sweep.py), [verify.py](verify.py) and [motion_usd.py](motion_usd.py) in that order with Python, NumPy, SciPy, usd-core, trimesh and ezdxf. The local tools include pdftotext, usdzip and usdchecker. The [viewer template](viewer.in) and [carrier calculation](carrier_photo.py) are required. No source photograph is bundled.

Verification log (`verification.txt`) covers link closure, symmetry, signed alignment, CV angle recomputation, all 124 boundary poses and denser local checks. Reopened USD assets were checked for hub pose, shaft endpoints, the new pin and comparison margin at keyframes and every 37 frames. Chromium and WebKit ran the viewer offline. The manifest (`SHA256SUMS`) covers this revision. The previous twin remains intact.
