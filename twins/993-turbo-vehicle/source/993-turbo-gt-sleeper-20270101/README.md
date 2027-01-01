# 993 Turbo · Two cars, one body

Open the offline 3D comparison (`index.html`) · Standard Turbo (`Standard.usdz`) · GT Sleeper (`GTSleeper.usdz`) · Switchable USD package (`Twins.usdz`)

The **standard car** represents a European 993 Turbo with the M64/60 flat six, manual gearbox and all-wheel drive. It provides a reference until a particular donor has been measured. The **GT Sleeper** carries the [PorscheFanatics brief](https://porschefanatics.com/projects/993-turbo-gt-sleeper/) in the same vehicle frame. Its power, mass, cooling and durability remain design objectives. Both designs are engineering studies for inspection and comparison.

Silver GT Sleeper in the local 3D viewer (`Exterior.png`)

## Start with three comparisons

1. Open **Exterior** and switch between the two cars. The stock-profile shell, window shapes, spoiler, wheel design, four seats and analog instruments stay. The silver is a shared illustrative finish. Confirm the donor's paint, glass, factory equipment and restraints by VIN and inspection.
2. Choose **Cranktrain** and play the slow cycle. Pause and change cars at the same angle. The GT uses a trial 103 × 80 mm layout, a 40 mm crank throw, 127 mm rod centres and 1.8 mm less pin-to-crown height. These values preserve the original nominal deck position in the display. No specific supplier kit is implied.
3. Open **Induction** and then **Contacts** on the GT. Select one of the 20 inherited groups to identify a conflict. Red covers the entire affected group. The distance calculation uses its surface at frame zero. The **Panels** colours are an inspection aid for approximate material boundaries. The car underneath stays silver.

Five indicative material zones (`Panels.png`)

## What is represented

| Quantity | Standard Turbo | GT Sleeper |
|---|---:|---:|
| Displacement | 3.6 L | 3,999.5 cm³ in the trial |
| Crank power | 300 kW, published as 408 PS | 484.7 kW target |
| Mechanical hp | 402.3 hp | 650 hp target |
| DIN mass | 1,500 kg handbook | 1,286.8 kg target |
| Power per tonne | 268.2 hp/t | 505.1 hp/t target |
| Peak torque | 540 N·m | Unknown |

The Porsche handbook (p. 124) gives the reference ratings. See the mass table (p. 131) for the weight convention. The study interprets the brief’s 650 hp as mechanical horsepower at the crank. The 6,500 rpm point is a comparison assumption. The GT has no measured torque curve.

The [design register](../993-turbo-gt-clearance-20270101/brief.md) contains 73 entries including constraints, precedents, body process and tests. The coverage table (`coverage.csv`) identifies what each of the 50 hardware and development entries contributes to the GT. Each link identifies an inspection area. Proximity to a linked object gives no evidence of fit.

| Representation | Entries | Meaning |
|---|---:|---|
| Kinematics or trial geometry | 9 | Crank, liners, pistons, rods, throttles, plenums, flywheel, clutch and front seats |
| Material or housing studies | 10 | Eight candidate finishes including carbon, titanium, ceramic and Inconel applications, plus ECU and starter housings |
| Body regions | 5 | Face groups on the common shell for roof, quarters, spoiler, bonnet and front wings |
| Packaging and calculations | 4 | Climate envelopes, battery reservation, generation load and charge cooling |
| Retained reference | 4 | AWD, manual gearbox, heater and original wheel design |
| Proposal only | 18 | Includes pump adaptation, turbo matching, gauge converter, mounts, uprights, steering, crash beams, harness alternatives and concealed trim changes |

Material finishes assign no structural properties, layup, thickness or mass. The bonnet alternatives are mutually exclusive. Composite doors require proof of protection and glass operation. Keep the steel door geometry as the reference. The 33 weighing groups (`mass.csv`) count each of the 50 entries once. All measured weights and centres are blank. Copy the CSV before entering donor measurements.

The quarter-window bridge (`../993-turbo-intake-20261230/Vehicle.usdz`) and [vented winter design](../993-turbo-winter-20270101/README.md) remain separate experiments. Neither exterior treatment appears on the two new cars. The GT reserves front space for electric climate control and suppresses the rear A/C assembly and old left lamp route. A guide stands in for a revised lamp run. The original heater stays pending demist evidence. A 240 A rating is a candidate only. The original belt geometry is a guide. The hidden condenser path, alternator output, pulley alignment, battery chemistry and starting margin remain open. Earlier results with cut panels cannot establish closed-body airflow.

## What the simulations tell us

GT cranktrain (`Cranktrain.png`)

- Moving surfaces (`sweep.csv`) — 40 selected pairs per car sampled at 241 angles over 720°. The same 22 pairs touch the simplified case or head geometry on both cars. The longer stroke changes the number of touching samples. For example, crank steel against either shell increases from 210 to 241. No additional pair starts touching in this sample. The smallest sampled crown-to-valve gap is about 1.05 mm standard and 1.06 mm GT. The difference is too small to interpret on these surfaces. Chamber shape, internal reliefs, timing, thermal growth and deflection need new evidence. Discrete triangle distance cannot exclude intervening collisions or containment.
- [Intake package](powertrain.md) — 36 proposed induction meshes compared with 734 other GT meshes at frame zero. The 20 unresolved groups are separate from five intended joins. Rework the distributor, fuel rails and injector placement, vacuum branches, ignition and wiring with measured interfaces. The 8.25 mm matrix separation is a model value. The actual underside of the lid remains unknown.
- [Torque, brakes and energy](../993-turbo-gt-clearance-20270101/performance.md) — reaching 650 hp at 6,500 rpm would require 712 N·m, 32% above the original engine torque peak. Prove the clutch, gearbox, coupling, differential, shafts and mounts across the load spectrum. Keep the factory gearing as the reference. A useful intermediate aim is 1,400 kg. At 650 hp this yields 464.3 hp/t with a 100 kg reduction. The 213.2 kg target remains separate. Savings behind the rear axle count towards the total once.
- [Machine learning](../993-turbo-gt-clearance-20270101/learning.md) — an offline regression model ranks charge cooler measurements using 8,100 simulated conditions. On 30 unseen designs it missed 30 of 535 high temperature rises. Measure core conductance, air mass flow and inlet preheating with the lid closed. Retain independent hardware protection. This model has no ECU or vehicle control connection.

Intake packaging conflicts (`Contacts.png`)

## Using the files

Open **Twins.usdz** in a USD application that supports variants. On **/Turbo**, change **design** between **Standard** and **GTSleeper**. Standard is the default. If the application does not expose variants, open the two individual packages. To edit locally, keep **Twins.usdc** beside **Basis.usdc** and work in a new layer. The root uses metres, Z up, front axle origin, X forward and Y left. The 0–600 review timeline at 30 fps carries 601 inherited suspension samples and 241 engine samples. The offline viewer samples 121 poses. Wheel movement and crank motion share a review timeline independent of real road speed.

The programme is under **/Turbo/Programme**. Each GT record includes the requirement, source, status and verification step. Hardware records also include **study:representation**. The 64 **study:inspect** relationships resolve in each variant. The other nine entries are precedents or release requirements. The validation report (`verification.log`) checks all three archives with OpenUSD, both variant changes, all 2,404 wheel poses, 170,980 outer-body vertices, topology and the six rod and piston paths. The browser checks (`ui.log`) exercise both designs offline in Chromium and WebKit. These tests establish file integrity and selected geometric invariants. No Omniverse or Isaac Sim runtime, force-driven road test, crash model, calibrated thermal model or physical fit approval is included.

Run `sh reproduce.sh` in the expanded working directory to rebuild from the prior local vehicle, reference documents, source scripts and cached Python/browser environments. It regenerates model packages, reports, screenshots, the offline viewer and checksums. Preserve manual edits separately. Use `shasum -a 256 -c SHA256SUMS` to check the snapshot. The models, populated HTML and local source data stay in local storage.

## Inputs for this source archive

The reported checks describe the original study. Run scripts only in the expanded local work directory. The archive omits proprietary documents, geometry, generated data, installed browsers and model packages. Hash checks still require the original input revisions.

Set `TWIN_993_PET` to the local `pet-993-en.pdf` file and `TWIN_993_DOCUMENTS` to the directory containing `P993-Manuel de Bord.pdf`. Use absolute paths and retain the original filenames for digest lookups. The browser checks use Playwright's locally installed Chromium and WebKit.
