# 993 Turbo · Electric climate study

Interactive comparison (`index.html`) · Whole-car USDZ (`Vehicle.usdz`) · Cutaway USDZ (`Frunk.usdz`) · Editable layer (`Vehicle.usda`) · [Power and cabin calculations](performance.md)

**Develop the 12 V ElectroKlima architecture first. Keep the existing heating, cooling and demist functions in the car.** The heat pump has the lowest estimated electrical demand, the largest packaging margins of the revised candidates and the only central case to reach both cabin targets with 175 A available. That result relies on assumptions that are more favourable than the published vent readings. No conversion here is ready to order or install.

Front axle viewed from ahead. Teal blower, blue compressor and battery reservation, orange outside coil, bronze flash tank, gold lighting guide and white fuel proxy (`Placement.png`)

These are space reservations in the whole-car model. The small display bevels in this illustration do not enter the calculations. A coloured box does not reproduce the product casing. No mounting holes, fittings, electrical connections or structural load paths were inferred.

## View the changes

The USD layer (`Vehicle.usda`) and its adjacent base (`Base.usdc`) work together. The USDZ (`Vehicle.usdz`) packages both. The cutaway (`Frunk.usdz`) opens directly to the preferred study with the outer shell, liner and trim hidden. For an OpenUSD viewer, select the **Turbo** prim and the FrunkCamera. Set **view** to Inspection to look under the body. The **frunkHVAC** choices are as follows.

| Variant | Contents |
|---|---|
| GTS | Preferred study. Blower at the scuttle, cassette to the right of centre, front-left outside coil and separate flash tank. |
| Split | Siroco BOREAL, separate compressor, Cierzo 360, battery and converter. |
| E_Duo and E_Duo_V | Rejected horizontal and upright placements retained for comparison. Do not use these positions. |
| Factory | Restores the incoming twin and original lamp corridor. Other existing restomod and rear-structure work remains as supplied. |

The [incoming assembly](../993-turbo-receivers-20261230/README.md) is unchanged. The two revised options replace only a displayed lamp and washer guide. Their new guide has the same endpoints. Their air-space cubes are marked as guides. The assembly keeps the main fan, exhaust heat path, original rear blower and heat controls. The [993 climate control description](https://www.bergvillfx.no/categories/964993-ventilasjon-detaljer) includes after-run cooling. No deletion is assumed. Read the *scenario* properties under **FrunkStudy** for modelled heat, cool, current and power limits. The one-hour cabin response is independent of the original 600-frame road animation.

## Decision evidence

| Trial | Closest nominal vehicle or guide gap | Front tyre minimum | Total current for heat / cooling | Decision |
|---|---:|---:|---:|---|
| ElectroKlima GTS | 12.3 mm at the blower to outer skin | 47.7 mm | 135 / 135 A | Preferred for development |
| BOREAL with separate components | 8.8 mm at the blower to outer skin | 41.6 mm | 200 / 162 A | Higher heat demand and smaller margins |
| BOREAL with E-DUO | Intersects in both orientations | See wheel table | 200 / 259 A | Rejected positions |

The figures use a 14 V bus, 35 A of non-HVAC loads and 90% converter efficiency in the two 48 V systems. The GTS calculation includes 80 A peak plus 20 A assumed auxiliaries. These are conditional whole-car loads. The Porsche handbook, PDF page 124 (P993-Manuel de Bord.pdf · PDF p. 124) lists 115 A for the 408 PS Turbo. The [supplier's prerequisites](https://classic-retrofit.com/forum/index.php?/topic/2547-03-prerequisites/) specify at least 175 A for the earlier 911. No upgraded alternator is installed in the twin. Without charging reserve the model allows at most 60 A for the compressor at 115 A and 45 A at 100 A. No wire or protection sizing is implied.

**Cabin loads** are 1.98 kW at −5 °C outdoors with a 20 °C target, and 2.24 kW at 35 °C with a 24 °C target. At 175 A continuously available, the optimistic heat pump case reaches target in roughly 27 and 41 min. At 100 A it reaches only 13.6 and 33.3 °C after an hour. The assumed 300 m³/h needs 34.7 °C and 6.4 °C supply air at target. Classic Retrofit reports 25 and 9 °C vent temperatures under incompletely specified conditions. Treat the positive case as a requirement for testing. [Electrical sweep and thermal limits](performance.md) · One-hour runs (`performance_transient.csv`).

## Geometry and uncertainty

The scan audit (`audit.json`) rehashed the original 964 Carrera 2 OBJ in the private archive, its two replay arrays and the comparison stage (`../993-turbo-20261227/Comparison.usdc`). All 2,400,031 vertices and 4,684,929 triangle indices matched the replay. Of 80,127 vertical rays on the 5 mm grid, 62,399 hit the 964 mesh. Plane checks covered 1,687 first returns. The highest recorded underside return and the photo-derived 993 upper skin only bound a hypothetical volume. Unobserved columns stay unknown. The [original audit](../993-turbo-mounts-20261230/scan_notes.md) reports 55.1 mm scatter among ground estimates. Manual P3 spans (`../993-turbo-20261227/manual-spans.csv`) differ by 60 mm. The shared front axle convention uses X forwards, Y left, Z up, nominal mm. A calibrated registration and the actual 993 inner bay remain unavailable. All verified placement and gap fields are blank or null.

- **Initial screen.** The conventional left-wing trial meets body and wiring. A search of 1,690 inboard positions per separate exchanger improved the nominal minima to 15.8 mm overall on GTS and 1.8 mm on the split layout. Initial placements (`layout.csv`) · Grid search (`placement_search.csv`) · Initial tank check (`first_stress.csv`). A physical tank survey can change these rankings.
- **E-DUO.** Within X 290–830 mm and absolute Y up to 410 mm ahead of the nominal fuel volume, the horizontal unit lacked at least 98 mm of height among 357 sampled positions. The vertical layout lacked at least 117 mm among 2,655. These are rounded grid footprints using known returns only, even ignoring holes. No horizontal position had complete ray coverage. Rotation by 90° in plan exceeded the specified front search length. Moving the unit back over other equipment is outside this result. Search bounds (`height_search.csv`) · Collisions (`vehicle_pairs.csv`) · Inter-module checks (`module_pairs.csv`).
- **Tank sensitivity.** The incoming closed fuel mesh encloses just 40.3 L. Uniform scaling at its existing centre to the handbook's 72 and 92 L alternatives on PDF p.127 is a stress test only. Neither shape reproduces a tank. The initial GTS tray and coil contacted both. The revised layout (`revision.csv`) moves the tray and coil forward, lifts the blower and uses a higher lamp guide. The revised GTS keeps 27.3 mm to the 72 L proxy and 11.8 mm to the 92 L proxy. The offset BOREAL has only 4.5 mm to the first and intersects the second in this pose. It also needs access around the right fuse area. A 15 mm inward lid allowance would consume either blower's nominal skin gap.
- **Moving parts.** For each of 4,941 steering and suspension poses per front wheel, an oriented solid tyre cylinder bounds the design tyre. Refine candidates using FCL whenever the box bound could improve the minimum. No revised module touched a sampled tyre. GTS closest approach was on the left at +46 mm travel and −60 mm rack. The original suspension travel limits remain estimates. Wheel results (`wheel_detail.csv`) · Module pairs (`revision_pairs.csv`).
- **Lighting guide.** Both outside coils conflict with the original lamp wire. The replacement guide changes nominal length from 1,636 to 1,900 mm. Capsule radius 6.5 mm. Changed segments (`route_pairs.csv`) clear the front mesh set. The entire guide has at least 26.9 mm tyre separation in the subdivided box screen (`route_travel.csv`). Actual harness slack, branch points, clips, sealing and bend radii are unverified. No circuit or connector assignment changed.
- **Spare and access.** The handbook, PDF p.129 (P993-Manuel de Bord.pdf) lists a 5½ J × 16 spare rim. A flat 406.4 × 139.7 mm solid cylindrical reservation was tried on a 5 mm grid ahead of the tank. Of 2,241 tested centres, 1,951 had vertical room in the empty proxy bay if holes were ignored. None did with either revised package. This does not test tilted stowage or nesting equipment inside the rim. No spare has been deleted. Spare sweep (`spare.csv`). The washer reservoir, brake hydraulics, fuse cover opening arcs, tools and service removal paths lack measured envelopes.

## Airflow is still open

At 1.12 kW input and assumed COP 2.4, the outside coil must reject up to 3.81 kW in the peak cooling case. An ideal 15 K external air rise requires about 758 m³/h, or 2.92 m/s through a 320 × 225 mm opening. The corresponding heating estimate is 1.57 kW absorbed, before frost and fan losses. External heat balance (`external_air.csv`).

The duct screen (`air_space.csv`) tries 25 and 50 mm deep rectangular volumes both ahead of and behind each coil, at full face and inset 25 mm from every edge. An initial wire revision hit the 25 mm nose volume. Moving two bends farther forward cleared the short opening. For the inset GTS trial, gaps are 15.5 mm to the guide forward and 9.4 mm to the 92 L stress shape aft. The latter has 356 of 390 donor hits. The 50 mm forward extension still crosses the headlamp surround and wiring. The 50 mm rear extension meets the larger tank hypothesis. These are local spaces only. A sealed frunk cannot reject condenser heat. No connected path to ambient, fan curve, pressure loss, water drainage, hot-air recirculation or oil-cooler response was verified. The nearest GTS box is 102 mm from the oil cooler.

## Sources and next measurements

The [ElectroKlima product](https://www.classicretrofit.com/products/electroklima-gts-12v-electric-hvac-system-uk) targets 1973–89 cars. Its [cassette](https://classic-retrofit.com/forum/index.php?/topic/2551-chapter-2-compressor-installation-rs-gts/), [condenser](https://classic-retrofit.com/forum/index.php?/topic/2549-05-condenser-installation-front/), [blower](https://classic-retrofit.com/forum/index.php?/topic/2550-06-blower-installation/) and [plumbing](https://classic-retrofit.com/forum/index.php?/topic/2552-08-hardlines-and-plumbing/) establish functions only for this comparison. In X × Y × Z order the cassette 220 × 460 × 220, blower 210 × 420 × 170 and flash tank 85 × 85 × 180 mm are assumed budgets. The 95 × 370 × 275 mm coil uses an [earlier fan assembly](https://forums.pelicanparts.com/porsche-911-technical-forum/921754-classic-retrofit-lightweight-electric-air-conditioning-21.html) and [bare core](https://www.classicretrofit.com/collections/electric-air-conditioning/products/condenser-bare) as analogues. The supplier specifies an [ODS-AGM28L](https://www.odysseybattery.com/products/ods-agm28l-battery-pc925/) on its cassette. Confirm the starting margin against the 75 Ah original listed in PET 902-05 (pet-993-en.pdf · PDF p. 612).

Local manufacturer drawings are BOREAL (`boreal.pdf`), E-DUO (`catalogue-2025-e-duo-condenseur-compresseur.pdf`), split compressor (`elec-compressor.pdf`) and Cierzo 360 (`cierzo-360.pdf`). The B housing uses the drawing's 275 mm depth and excludes accessory outlets. The horizontal and vertical E-DUO reservations include the fitting projections and exclude protruding mounting studs. It is intended for exterior use. The split compressor, battery and converter boxes are assumptions. [Supplier references](performance.md) include part numbers and electrical figures.

Before a purchase, obtain a registered 993 Turbo frunk and closed-lid survey with the tank, left hydraulics, right fuse cover, lamp buckets, battery, spare and stock air box installed. Get production envelopes and maps from the suppliers. Establish the cassette fasteners, structural load paths, condenser mounts and isolated inlet and discharge paths. Measure hot charging at idle and speed, fan flow, defogging and after-run cooling before retiring any original equipment.

## Reproduction

Run `sh reproduce.sh` in this private directory with the private archive mounted and the existing project and cached uv environments. The initial scan and handbook hashes are checked before use. OpenUSD readback (`verification.log`) checks every option and the original front wheel transforms. Browser checks (`ui.log`) cover the offline dashboard in Chromium and WebKit. USD validation uses the cached 26.11 runtime because the older project wheel lacks shader resources. No NVIDIA runtime, wind tunnel, climate chamber or instrumented vehicle was used. The raw scan, manual, supplier drawings, derived maps and stages stay private.

## Private inputs for reproduction

Use an expanded working directory with the Python environment active and browser binaries installed for Playwright. Keep all private inputs outside the source tree. Set `TWIN_993_DOCUMENTS` to a directory containing `P993-Manuel de Bord.pdf`. Place `boreal.pdf`, `catalogue-2025-e-duo-condenseur-compresseur.pdf`, `cierzo-360.pdf` and `elec-compressor.pdf` in the expanded stage. Supply the preceding vehicle, damper, intake, engine installation and scan studies with their local data and manifests.
