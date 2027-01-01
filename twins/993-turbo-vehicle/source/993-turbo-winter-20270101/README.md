# 993 Turbo · Winter HVAC and vented front panel

**The digital duct clashes are resolved in the new body option. The belt conversion and vehicle fit are still open.** Keep the engine heat exchangers and after-run cooling until the actual car establishes adequate electric defrost. The 100 A idle case is an input to these trials.

Interactive results (`index.html`) · Full vehicle (`Vehicle.usdz`) · Cutaway (`Frunk.usdz`) · [Drive](drive.md) · [Cold start](winter.md) · [Heated glass](glass.md)

The trial intake above the bumper and warm-air outlet through the lid (`Vents.png`)

## What changed

Open the vehicle in a USD viewer. The default **/Turbo → frunkHVAC → GTS240Winter** variant uses a higher inlet above the front bumper and a separate upward discharge through the luggage lid. Select **GTS240** for the previous undertray layout or **Factory** to restore the unmodified shell, original A/C and drive. The **Inspection** view hides body panels. Both new openings are in this private virtual option only. No changes to a real car or controller were made.

The [Porsche evidence](frunk-sources.md) points to the factory left-front condenser bay. This trial makes a different design choice to avoid sending a duct through an unidentified underfloor surface. It preserves the right oil cooler and the left light assembly. The tradeoff is two custom exterior apertures, including a moving lid interface. On the real car first survey the factory grille, cowl, retaining frame, lower cover, lamp and Turbo-specific wheel liner. The project has no measured inner 993 bay or validated 964-to-993 registration.

The assembly in the front compartment (`Placement.png`)

### Evidence for the duct change

The previous model (`../993-turbo-electroklima-20270101/donor.csv`) intersects both ducts with the 964 donor at all three heights. The new study rechecks the 2,400,031-vertex donor and the Porsche references, lifts the compressor cassette, moves the flash tank and repositions the 130 mm deep outdoor stack. See the new positions (`layout_mm.csv`) in axle coordinates, millimetres, X forward, Y left and Z up.

| Object | Nominal donor gap | Minimum at 11 sampled heights | Conservative minimum over ±55 mm |
|---|---:|---:|---:|
| Supply | 45.0 mm | 13.0 mm | 10.3 mm |
| Discharge | 87.3 mm | 36.9 mm | 36.9 mm |
| Fan and coil reservation | 64.9 mm | 9.9 mm | 9.9 mm |

- All eight checked volumes, including the two upper transitions, cleared the donor sweep (`donor.csv`). Between samples 11 mm apart, distance can change at most 1 mm for 1 mm of rigid translation. The continuous lower bounds (`offset_bounds.csv`) use half the sum of adjacent gaps minus half the interval. This covers only vertical translation of the supplied surface. It gives no allowance for registration, missing panels, hardware or actual shape differences.
- Wheel checks (`travel.csv`) use 4,941 poses per front wheel. Closest tyre clearance to a duct increased from 36.1 to 95.3 mm. The inlet transition (`join_gaps.csv`) is about 6 mm from a trim line. Body checks (`duct_pairs.csv`) and module checks (`assembly.csv`) include the lamps, a trial wire corridor and scaled 72 and 92 L tank stress shapes. Coil face contact is intentional. The nominal duct side spacings in volumes.csv (`volumes.csv`) are mesh results, not wall specifications.
- The [panel operation](ports.py) trims the whole-car surface and interpolates the original vertex colours and normals. Two boundary loops connect to the duct lips through thin transition surfaces. The projected openings (`ports.csv`) measure 254 and 390 cm². On reloading the packaged USD, the original shell blocked all 2,525 sampled vertical paths and the new shell blocked none. See readback (`port_check.csv`). The inlet (`Supply.stl`) and outlet (`Discharge.stl`) are separate study walls in mm. The transition surfaces exist in USD. No fabricated seals or load-bearing brackets are specified.

Blue inlet, grey fan allowance, orange outdoor coil and coral discharge (`Ducts.png`)

### Fan and recirculation

At 14 V, 80 A and an assumed cooling COP of 2.4, the outdoor coil rejects 3.808 kW. A 15 K air temperature rise requires 758 m³/h. Intersecting the [SPAL VA15 blowing curve](https://www.buhr-gmbh.de/sites/default/files/products/VA15-AP70-LL-39A-S.pdf) with the revised loss estimate gives **792 m³/h at 199 Pa** and about 11.9 A fan draw. The [VA11 comparison](https://www.obpltd.com/wp-content/uploads/2024/06/VA11-AP7-_C-57A-BRUSHED.pdf) gives 602 m³/h. The exact GTS fan, coil, controls and installed curves are unknown.

The VA15 range is 651–1,013 m³/h. The [loss model](operate.py) uses measured digital sections, a Darcy factor of 0.025, inlet and outlet loss coefficients of 0.35–1.6 and 0.6–2.0, and assumed coil resistance of 25–110 Pa at the target. It includes transition projections and exit velocity head. The central case allows only **4.4% recirculation** before the fresh-air estimate falls below target. With 5% returning (`return_air.csv`) the fresh flow is about 753 m³/h. Verify the pressure distribution, sealing, water and debris drainage, lid motion, hot-air return and ice blockage before adopting this layout. No CFD or installed pressure test was performed.

### Cold start at −12 °C

[Winter detail and heat thresholds](winter.md) · Electric-only supply thresholds (`winter_electric.csv`) · [Direct glass heating](glass.md) · Electrical loads (`loads.csv`)

The driver-area proxy starts at −12 °C with 440 g/m² of exterior ice on 0.9 m² and a damp inner face. Times require complete melt and stable interior drying. Current is capped at 100 A with no battery or reserve in these examples.

| Trial | 35 A other loads | 60 A other loads |
|---|---:|---:|
| Previous heat pump setting | Over 60 min | Over 60 min |
| Focused electric, 90 m³/h outside air, 80% to glass | 16.8 min | Over 60 min |
| Assumed 39 A heated glass, no compressor | 19.7 min | Over 60 min |
| Retained engine heat, compressor when current allows | 12.6 min | 14.1 min |

The handbook calls for outside air and maximum blower. The focused test reduces total flow and depends on delivering about 34 °C at the vent. A 25 °C cap pushes it to 27.9 minutes. With frost interruptions and reduced COP it misses an hour. The electric-only 150 m³/h sensitivity requires **127 or 152 A** to reach a 20-minute comparison under frost stress and a 25 °C cap. These are required currents before any reserve. A 240 A nameplate gives no assurance of this current at idle.

The assisted case assumes a one-minute delay and a five-minute ramp to **3 kW delivered** by the retained engine system. Under heavy loads the simulation switches off the electric compressor and outdoor fan. It needs at least 2.50 kW with that ramp or 2.80 kW after a two-minute delay and ten-minute ramp. Actual cold-start heat availability, air mixing, blower currents and charged voltage must be measured. No full-screen visibility, side glass or compliance claim follows.

### Belt alignment

The [drive analysis](drive.md) rechecks the Porsche publications, Clewett kit, Classic Retrofit bearing spacer, two fan scans and 964 underside. The existing V-belt display planes are 18 mm apart and align by construction. The donor has **zero upper-pulley faces** in the comparison window. The two uncalibrated fan scans are candidate 935 parts. Neither gives the installed 993 Turbo hub offset. The conversion therefore remains unverified. The [four-reading check](drive.py) accounts for rib inset and face tilt, with synthetic controls. Survey the installed crank and fan pulley, tensioner and spacer stack, then verify tracking and hot output. Enable guides in the viewer for the reference planes.

### Verification and use

Run `sh reproduce.sh` here locally with the local scans, documents and preceding private studies available. The scripts use cached tools. The USD verification (`verification.log`) checks archive contents, all variants and the four 601-sample wheel histories. Browser tests (`ui.log`) exercise the offline dashboard. The simulation comprises 480 electrical and cabin cases, 432 coupled windscreen cases, 81 baseline cases, 50 cold-start trials and 40 heated-glass trials, plus threshold calculations. These are numerical and geometry checks. Isaac Sim, physical belt tracking, cold-soak and road tests were not run.

## Private inputs for reproduction

Use an expanded working directory with the Python environment active and browser binaries installed for Playwright. Keep all private inputs outside the source tree. Set `TWIN_993_DOCUMENTS` to a directory containing `P993-Manuel de Bord.pdf`, `pet-993-en.pdf` and `clewett-964-993-serpentine.pdf`. Place `FanCurve.pdf` and `VA15.pdf` in the expanded stage. Set `TWIN_HVAC_REFERENCE` to the untouched private HVAC study with its original `SHA256SUMS` and files. Supply the matching `audit.json`, `Base.usdc` and `Vehicle.usda` in the expanded HVAC stage. The scripts check the original manifest and compare the working assembly inputs with it.

The winter stage additionally needs `drive-Porsche.pdf`, `drive-WOSP.pdf` and `drive-charging.pdf` in its working directory. Set `TWIN_935_SCANS` to a private directory containing both original fan OBJ files named by the repository scan inventory. Their identity and scale remain unverified.
