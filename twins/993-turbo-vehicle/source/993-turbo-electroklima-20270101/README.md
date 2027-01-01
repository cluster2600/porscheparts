# 993 Turbo · ElectroKlima GTS and 240 A

**Keep the existing heater and after-run cooling. Test the VA15 fan layout first.** It meets the central outdoor airflow estimate with little margin. Winter operation depends on measured alternator output, compressor control and how much air reaches the glass. Neither installation nor visibility is verified.

Interactive comparison (`index.html`) · Vehicle with variants (`Vehicle.usdz`) · Inspection view (`Frunk.usdz`) · [Belt report](drive.md) · [Windscreen model](../993-turbo-winter-20270101/defrost.md)

Front luggage bay. Blue inlet and cassette, grey fan, orange coil, bronze flash tank, teal blower and yellow lamp corridor (`Placement.png`)

## Design changes

Open Vehicle.usda (`Vehicle.usda`) beside Base.usdc or use the packaged vehicle. Select **/Turbo → frunkHVAC → GTS240** and **view → Inspection**. Factory restores the original geometry. GTS, Split and the two E_Duo variants remain earlier comparisons. The original replay stays intact. The 240 A selection links the prior alternator housing to the load study and the two alignment planes under /Turbo/Drive240. Enable guide display to see the references. The original engine A/C group is inactive only in GTS240. No changes to the DME, vehicle wiring, alternator control, refrigerant routing or heater controls are implied.

[ElectroKlima GTS](https://www.classicretrofit.com/products/electroklima-gts-12v-electric-hvac-system-uk) is sold for a 1973–89 G-body 911. Treat this 993 package as a custom installation. The [240 A supplier](https://www.classicretrofit.com/products/porsche-964-993-240a-high-output-alternator) quotes over 100 A at idle and recommends a tensioned serpentine belt. The original V-belt pairs align to within 0.001 mm by construction on separate planes 18 mm apart, with 229 mm shaft centres. The conversion study (`drive.json`) deliberately leaves physical offsets, tensioner, ratio and hot-idle output unknown. A common drive could slow the alternator at idle. The speed cases (`drive-rpm.csv`) use no automatic idle increase.

## Idle and winter results

480 power cases (`loads.csv`) · 432 one-hour windscreen cases (`coupled_defrost.csv`) · 20-minute current thresholds (`idle_targets.csv`) · Fan and load results (`operation.json`)

The figures below assume a 14 V bus, no battery support or charging reserve, 24 A of auxiliaries including the VA15, and up to [80 A for the compressor](https://classic-retrofit.com/forum/index.php?/topic/2551-chapter-2-compressor-installation-rs-gts/). Full demand is **139 A or 164 A**. At 100 A this leaves shortfalls of 39 or 64 A before limiting the pump. The simulated limit is continuous. Actual minimum compressor speed, cycling and hot output at 800 rpm remain unknown. The 175 A row is an available-current comparison without assigning a speed.

| Output / other loads | Pump limit | Available heat | −5 °C clear | −12 °C clear |
|---|---:|---:|---:|---:|
| 100 / 35 A | 41 A | 1.38 kW | 17.4 min | Ice after 1 h |
| 100 / 60 A | 16 A | 0.54 kW | Ice after 1 h | Ice after 1 h |
| 175 / 35 A | 80 A | 2.69 kW | 8.0 min | 15.5 min |

These are central estimates with COP 2.4, a 10 K outdoor air temperature drop, 45% of 300 m³/h directed at a representative 0.9 m² patch and initial ice of 440 g/m². Clearing requires exterior melt and stable interior drying. At −12 °C the two idle cases retain 344 and 440 g/m² at one hour. At −5 °C with 10 A held back, normal idle takes 25.4 minutes and loaded idle still misses an hour. See the [glass and humidity balance](../993-turbo-winter-20270101/defrost.md) for the separate 20 A auxiliary baseline and time-step checks.

**Air distribution is a useful test variable.** At −5 °C with 65% to glass, the two idle times become 13.3 and 57.7 minutes. At −12 °C with that split the normal idle case takes 56.9 minutes and fails with COP 1.8 and three minutes of heat interruption every twenty minutes. No heat from the retained factory system is credited.

For an illustrative 20-minute goal at the 45% split, the first passing whole-amp outputs are 96 / 121 A at −5 °C and 129 / 154 A at −12 °C with normal / heavy loads. Add any charging reserve. A 5 K outdoor air drop limits the pump to 67.4 A and misses the −12 °C target. The frost stress case also misses that target at full power. This is a design comparison, with no claim of road visibility or regulatory performance.

## Outdoor air circuit

Isolated blue inlet on the left, grey fan reservation, orange coil and downward coral outlet on the right (`Ducts.png`)

The centre-grille inlet (`Supply.stl`) feeds the front of the fan, ahead of a left-side outside coil. The outlet (`Discharge.stl`) turns down ahead of the tank. Both use rounded interpolated sections, with minimum projected areas (`sections.csv`) of 249 and 215 cm². STL units are mm, with X forward, Y left and Z up. These are hollow packaging studies. The meshed side separation (`volumes.csv`) varies and reaches about 1.1 mm. No wall gauge, flange, mounting, sealing, debris or drainage design is released.

The combined 370 × 275 × 130 mm reservation (`layout_mm.csv`) allows 96.4 mm of fan depth, 30 mm for the coil and 3.6 mm between them. The VA15 ears run across the car. Its 269.2 mm height leaves only 2.9 mm at either edge. These are packaging assumptions. The [earlier bare core](https://www.classicretrofit.com/collections/electric-air-conditioning/products/condenser-bare) is 18 mm thick. Actual GTS headers, fan, connectors and mounts need a drawing or measurement.

The duct lips stop 14 mm behind the skin and 6 mm above the underbody along the projection axes. **The shell remains closed.** The calculations below assume openings with sealed transitions and no recirculation. With the present closed skin, no through-flow has been demonstrated.

| Fan comparison | Low / central / high loss, m³/h | Central static pressure | Fan current from curve | Total HVAC auxiliaries assumed |
|---|---:|---:|---:|---:|
| [SPAL VA11](https://www.obpltd.com/wp-content/uploads/2024/06/VA11-AP7-_C-57A-BRUSHED.pdf) | 788 / 598 / 481 | 115 Pa | 8.8 A | 20 A |
| [SPAL VA15-AP70/LL-39S blowing](https://www.buhr-gmbh.de/sites/default/files/products/VA15-AP70-LL-39A-S.pdf) | 1,014 / 789 / 646 | 200 Pa | 11.9 A | 24 A |

At 1.12 kW compressor input and COP 2.4, rejecting 3.808 kW with a 15 K rise requires 758 m³/h. The central system needs 185 Pa there and the VA15 curve gives 206 Pa. With adequate electrical output the VA15 result is 2.38 kW cooling after cabin delivery limits against a 2.24 kW design load at 35 °C. The VA11 gives 2.12 kW. At the 100 A normal idle test the VA15 case falls to 1.38 kW. The fan curves come from comparison units at their published test conditions, with no inferred 14 V correction or assertion of GTS compatibility.

The [calculation](operate.py) intersects each curve with a quadratic pressure loss. It integrates friction over the projected sections at Darcy factor 0.025 and includes outlet velocity head. Inlet and outlet loss coefficients are 0.35 / 0.6, 0.9 / 1.2 and 1.6 / 2.0 based on respective minimum areas. Assumed coil losses are 25, 60 and 110 Pa at target flow. Coefficients and temperature differences are sensitivities. No CFD, ram air, frost blockage or actual pressure measurements are included.

## Fit checks and remaining work

- Body and ducts (`duct_pairs.csv`) and module checks (`assembly.csv`) show only the two intended coil contacts. The nearest other inlet gap is 7.9 mm to the lip. The outlet has 6.0 mm to the skin and 11.7 mm to the scaled 92 L tank. The smallest module-to-module gap is 12 mm. The 72 and 92 L proxies scale a 40.3 L schematic tank. They do not resolve actual tank shape or access.
- Wheel sweeps (`travel.csv`) cover 4,941 steering and travel poses per front wheel. Minimum separation is 36.1 mm to the discharge at +80 mm travel and −60 mm rack on the left. The 13 mm diameter lamp corridor runs 1,831 mm between the previous endpoints. Its tightest module gap is 11.6 mm. The cylinder-to-capsule tyre check refines the conservative box bound (`lamp_travel.csv`). Verify wire slack and bend radii.
- Both air paths cross the 964 donor surface (`donor.csv`) at nominal and ±55 mm vertical shifts. The donor is unregistered to a measured 993 frunk. Survey the centre opening, undertray, tank, condenser brackets and light harness on the actual car before cutting. The [original study](../993-turbo-hvac-20261230/README.md) records scan limitations and spare-wheel risks.
- Measure crank, fan and alternator pulley faces, tensioner travel and fan ratio. Record hot-idle current and voltage with accessories switched on. Then bench-test pressure, installed flow and oil-cooler interaction. Cold-soak the actual glass and check cleared area and re-fogging before relying on electric heat.

Run `sh reproduce.sh` in this private folder locally. It uses the original local inputs, cached Python environments and offline browsers. Verification (`verification.log`) covers package integrity, all variants, four 601-sample wheel histories and OpenUSD validation. UI checks (`ui.log`) cover all comparison settings. Blender renders the USD export. No Isaac Sim or physical vehicle test was run.

## Private inputs for reproduction

Use an expanded working directory with the Python environment active and browser binaries installed for Playwright. Keep all private inputs outside the source tree. Set `TWIN_993_DOCUMENTS` to a directory containing `P993-Manuel de Bord.pdf`, `pet-993-en.pdf` and `clewett-964-993-serpentine.pdf`. Place `FanCurve.pdf` and `VA15.pdf` in the expanded stage. Set `TWIN_HVAC_REFERENCE` to the untouched private HVAC study with its original `SHA256SUMS` and files. Supply the matching `audit.json`, `Base.usdc` and `Vehicle.usda` in the expanded HVAC stage. The scripts check the original manifest and compare the working assembly inputs with it.
