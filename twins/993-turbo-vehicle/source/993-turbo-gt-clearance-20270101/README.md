# 993 Turbo · GT Sleeper revision 02

Open the offline 3D comparison (`index.html`) · Standard Turbo (`Standard.usdz`) · GT Sleeper (`GTSleeper.usdz`) · Switchable USD package (`Twins.usdz`)

**The updated 4.0 L model clears the selected motion and intake checks. Complete AWD capacity at 712 N·m remains unverified.** The standard Turbo (`Standard.usdz`) is identical to the [first version](../993-turbo-gt-sleeper-20270101/README.md). This private study uses the [PorscheFanatics brief](https://porschefanatics.com/projects/993-turbo-gt-sleeper/) and keeps its closed exterior and four seats.

## Inspect the changes

Select **GT Sleeper** in the offline viewer (`index.html`). Choose **Section** and press **Play cycle** to inspect cylinder 1. Switch to Standard at the same crank angle to compare the original solid display geometry. The GT uses 103 × 80 mm, 127 mm rod centres and a trial 1.8 mm reduction in pin-to-crown distance. Production dimensions remain open.

Cylinder one with the trial head, bore and port sections (`Section.png`)

**Routing** shows the revised intake service groups. Select one to see its nearest model gap or intended joint. **AWD** shows the retained driveline. Below the vehicle, change gear, assumed front torque share and transient factor to see the loads on each shaft. The power slider in the separate design study uses an illustrative 6,500 rpm point.

| Question | Result | Limits |
|---|---|---|
| [Moving engine geometry](internal.md) | The earlier GT had crossings in 22 of the original 40 pairs and 52 of 74 additional pairs. The revised GT has 0 of 114 at 241 sampled crank positions. | Approximate case, seals and combustion chambers. Hot gaps and tolerances unknown. |
| [Intake routing](powertrain.md) | Of the 20 original flags, 17 groups now separate and 3 meet only at planned face joints. The opposite throttle wire also terminates at its drive. | Pressure references, clamps, sealing and lid underside need measurements. |
| Throttle movement (`blades.csv`) | Six blades at 91 angles each, with 0.19 mm minimum indicated blade assembly to barrel gap. | Separate geometric test. No actuator, control or flow calibration. |
| [AWD](awd.md) | At 712 N·m in first gear, lossless demand reaches 2,719 N·m at the gearbox output and 9,364 N·m across the axles. | No verified load envelope for the fitted clutch, G64.51, coupling, finals, CV joints, shafts or mounts. |
| [Source evidence](evidence.md) | Porsche PET, technical booklet, workshop procedures, handbook, scan files and reconstruction reviewed. | No measured 993 Turbo internals or inner lid. The 964 C2 underside lacks the Turbo front drive and coverage at induction height. |

**First engineering decision.** Keep 712 N·m as a load case. The [FVD sprung single-mass option](https://www.fvd.net/de/shop/sportkupplungskit-965-993-996-997-turbo-gt2-fuer-ems-790-nm-fvd11610311~p270173) has a 790 N·m listing. A hypothetical 25% transient takes the input to 890 N·m. Obtain the actual gearbox and axle part revisions, gear-dependent input limits, coupling torque versus slip and temperature, and articulated CV ratings. The original 540 N·m engine peak supplies a comparison, with no GT torque limit inferred. Verify the full load path before any powered test.

The new demand data (`awd.json`) live under **/Turbo/Powertrain** in the GT variant. The capacity flag is false. The actual rating stays null in the report. The fixed housing screen (`housing-contacts.csv`) and service-route comparison (`secondary.csv`) retain all frame-zero group contacts for review. Some surfaces mate by design and some are unresolved proxies. A zero count on the moving pairs gives no vehicle-wide clearance guarantee.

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

The [design register](brief.md) contains 73 entries including constraints, precedents, body process and tests. The coverage table (`coverage.csv`) identifies what each of the 50 hardware and development entries contributes to the GT. Each link identifies an inspection area. Proximity to a linked object gives no evidence of fit.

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

- Internal surfaces (`sweep.csv`) — the closest sampled GT piston-to-exhaust-valve distance is 1.06 mm. The simulation uses estimated cam motion, cold parts and 3° angle steps. A finer survey and a hot full-cycle check are required. Additional pairs (`internal.csv`) cover adjacent fins, rings, ribs and valve passages.
- Induction package (`powertrain-combined-checks.csv`) — all 36 proposed induction meshes were checked against 734 other meshes at frame zero. The distributor-to-matrix model distance is 8.25 mm. The inner lid and its seals remain unsurveyed. The revised lines include open purge, vacuum and pressure-reference reservations.
- [Torque, brakes and energy](performance.md) — reaching 650 hp at 6,500 rpm would require 712 N·m, 32% above the original engine torque peak. Prove the clutch, gearbox, coupling, differential, shafts and mounts across the load spectrum. Keep the factory gearing as the reference. A useful intermediate aim is 1,400 kg. At 650 hp this yields 464.3 hp/t with a 100 kg reduction. The 213.2 kg target remains separate. Savings behind the rear axle count towards the total once.
- [Machine learning](learning.md) — an offline regression model ranks charge cooler measurements using 8,100 simulated conditions. On 30 unseen designs it missed 30 of 535 high temperature rises. Measure core conductance, air mass flow and inlet preheating with the lid closed. Retain independent hardware protection. This model has no ECU or vehicle control connection.

New service routing and joint inspection (`Routing.png`)

## Using the files

Open **Twins.usdz** in a USD application that supports variants. On **/Turbo**, change **design** between **Standard** and **GTSleeper**. Standard is the default. If the application does not expose variants, open the two individual packages. To edit locally, keep **Twins.usdc** beside **Basis.usdc** and work in a new layer. The root uses metres, Z up, front axle origin, X forward and Y left. The 0–600 review timeline at 30 fps carries 601 inherited suspension samples and 241 engine samples. The offline viewer samples 121 poses. Wheel movement and crank motion share a review timeline independent of real road speed.

The programme is under **/Turbo/Programme**. Each GT record includes the requirement, source, status and verification step. Hardware records also include **study:representation**. The 64 **study:inspect** relationships resolve in each variant. The other nine entries are precedents or release requirements. The validation report (`verification.log`) checks all three archives with OpenUSD, both variant changes, all 2,404 wheel poses, 170,980 outer-body vertices, topology and the six rod and piston paths. The browser checks (`ui.log`) exercise both designs offline in Chromium and WebKit. These tests establish file integrity and selected geometric invariants. No Omniverse or Isaac Sim runtime, force-driven road test, crash model, calibrated thermal model or physical fit approval is included.

With private inputs configured, run `sh reproduce.sh` in the expanded working directory to rebuild from the prior local vehicle, reference documents, source scripts and cached Python/browser environments. It regenerates model packages, reports, screenshots, the offline viewer and checksums. Preserve manual edits separately. Use `shasum -a 256 -c SHA256SUMS` to check the snapshot. The models, populated HTML and local source data stay in local storage.

## Inputs for this source archive

The reported checks describe the original study. Run scripts only in the expanded local work directory. The archive omits proprietary documents, geometry, generated data, installed browsers and model packages. Hash checks still require the original input revisions.

Set `TWIN_993_PET` to the local `pet-993-en.pdf` file and `TWIN_993_DOCUMENTS` to the directory containing `P993-Manuel de Bord.pdf`. Use absolute paths and retain the original filenames for digest lookups. The browser checks use Playwright's locally installed Chromium and WebKit.

The driveline checks also use `sachs-performance-en.pdf` from the documents directory and the earlier estimates stage's `review/workshop-II.pdf`. The internal geometry checks use `review/booklet.pdf` from the same stage. Set `TWIN_935_HEAD_SCAN` and `TWIN_917_CASE_SCAN` to the two original OBJ files for digest comparisons against the earlier systems source register. Neither comparison supplies an M64/60 registration.

The coverage check uses `TWIN_964_SCAN` for the original OBJ and `TWIN_964_REVIEW` for the directory containing `verts_vehicle.npy` and `faces.npy`. The source archive version records only the nominated scan. It skips the prior inventory of other private meshes.
