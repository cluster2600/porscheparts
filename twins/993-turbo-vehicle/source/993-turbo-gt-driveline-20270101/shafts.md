# GT Sleeper half-shafts and CV joints

**Keep both axle assemblies provisional.** The front needs steering articulation and substantial effective travel. The rear carries the larger drive torque. None of the sources establishes all three of fit, usable travel at angle and fatigue capacity for the target Turbo.

## Hardware to evaluate

- **Front.** Use a custom pair with fixed steering outers and long-travel inners. [The Driveshaft Shop](https://driveshaftshop.com/axle-measurement/) documents custom axle measurement at ride height. No Turbo capacity or fit commitment was found. The local Porsche PET, p. 234 gives M339, shaft 993 349 038 03 from MY96, joint 964 349 030 00 and twelve M8 × 50 screws across the pair.
- **Rear.** Evaluate [KCPerformance KCP-0297, manual G64 option](https://shop.kcperformance.eu/products/upgraded-driveshaft-set-porsche-993-pdk-conversion-amp-oem-fitment-optional) with serviceable performance joints at both ends. Confirm exact G64.51 Turbo rear interfaces, revision and duty with the maker. The listing supplies no torque envelope or front axle coverage. PET p. 276 gives MY97-on Turbo alternatives 993 332 024 12 and 13, joint 993 332 030 00 and twelve M10 × 50 screws. The earlier Turbo shaft ends in 10. VIN and fitted parts must resolve the alternatives.

## Simulated requirements

With first gear 42/11 and final drives 31/9 (PET pp. 174 and 193), per-side torque equals crank torque × both ratios × axle share × wheel share. These are independent, lossless stress cases. The 61% example uses half of 1 + 0.22 from the rear differential designation on PET p. 188. Actual torque bias, grip, transient amplification, duration and coupling transfer remain unknown.

| Crank N·m | One front at 40% forward, equal | One rear at 5% forward, equal | Heavy rear at 0% forward, 61/39 |
|---:|---:|---:|---:|
| 712 | 1,873 | 4,448 | 5,712 |
| 890 | 2,341 | 5,560 | 7,140 |

The [prior suspension model](../993-turbo-damper-20261229/README.md) uses provisional mounting geometry. Across three station alternatives and ±80 mm wheel travel, peak front inner and outer angles are 12.93° and 27.11°, rear 11.26° and 11.76°. Maximum within-station span changes are 36.69 and 8.59 mm. Extrema can occur at different poses. For nominal stations under the illustrative centred damper stroke including endpoints, span changes fall to 28.11 and 5.36 mm.

### One plunging inner and one fixed outer

[Archived GKN Motorsport catalogue, p. 9](https://www.gknautomotive.com/globalassets/downloads/specialist-services---download-archive/motorsport-catalogue/motorsport-catalogue---english.pdf#page=9) supplies the following comparisons. The indexed manufacturer PDF was readable but a direct recheck returned HTTP 404. See also the [catalogue reproduction](https://es.scribd.com/document/525059991/motorsport-catalogue-english). These parts are dimensional references independent of the KC assembly. Availability, angular envelopes and strength remain open.

| Inner comparison | Total plunge | Extended sweep result |
|---|---:|---|
| Front MS3K038 | 16 mm | Insufficient even with the illustrative centred damper stroke. |
| Front MS3K002 | 40 mm | Centred at rest, 51 of 4,941 nominal poses per side exceed stroke. With the high station, optimal offset leaves just 1.65 mm each end. Catalogue D of 10 mm requires interface review against the M8 hardware. |
| Rear MS3N020 | 16 mm | High station at midpoint leaves only 0.019 mm compression allowance, negligible against uncertainty. |
| Rear MS3N014 | 28 mm | Same case leaves 6.019 mm. Check extra housing width, 40 versus 32 mm, and the 28-tooth shaft interface. |

[GKN Automotive's family data](https://www.gknautomotive.com/en/aftermarket/portfolio/constant-velocity-joints/) give a separate comparison. A 50 mm plunging DO inner (26° version) front or VL inner (22°) rear with a fixed AC outer (47°) stays inside the individual angle and travel bounds. A 22° outer would be exceeded in 261 nominal extended front poses per side. These maxima cannot be assigned to Motorsport part numbers or combined into a torque rating.

For span change d, stroke S and initial extension x from midpoint, require −S/2 ≤ x + d ≤ S/2. Intersect all permissible x intervals per station. Half the remaining width is the best equal reserve at both ends. Negative reserve means no feasible offset. Each station has its own reference length. Offsets are mathematical sensitivities only.

Before release, measure both flange and hub patterns, spline roots, working spans and end reserves through actual stops and steering. Include powertrain motion, fastener and boot clearance, joint temperature and plunge loss under torque. Require supplier torque versus angle, stroke, speed and life, then test assembled shafts including hubs and fasteners under the measured duty. No coincident full-lock peak load or permanent engine torque limit is inferred.

## Replay

Run `../../.venv-check/bin/python -B shafts.py` here. The [script](shafts.py) hashes the PDF and prior CSVs, checks PET text and left/right symmetry and writes 72 comparisons (`shafts.csv`) and a summary (`shafts.json`). It uses 10,044 saved grid rows and mirrors 124 left endpoints for the nominal centred comparison only. Low and high centred rows use interior grid points. Blank or null fields remain unknown.
