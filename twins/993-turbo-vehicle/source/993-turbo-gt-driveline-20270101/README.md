# 993 Turbo GT Sleeper · Driveline revision 03

Open the interactive twin (`index.html`) · GT Sleeper USDZ (`GTSleeper.usdz`) · Standard and GT variants (`Twins.usdz`) · Part decisions (`upgrades.csv`) · [Previous lightweight study](../993-turbo-gt-clearance-20270101/README.md)

**Keep both 712 and 890 N·m as simulation demands. The complete AWD drivetrain is unqualified at both.** The European 993 Turbo reference uses the M64.60 and G64.51. The 4.0 L GT retains the six-speed, factory-style passive AWD, matching 31/9 final drives, four seats and stock exterior. The standard car (`Standard.usdz`) is unchanged, byte for byte. Donor identity, actual peak duration, event frequency, speed and temperature history remain unknown.

Drivetrain with separate front and rear paths (`AWD.png`)

## What to change and what to keep

| Component | Engineering choice | Evidence needed |
|---|---|---|
| [Clutch and flywheel](clutch.md) | Reject the 790 N·m sprung kit for 890 N·m. Trial SACHS Racing 999764.999944G, a 1,300+ N·m catalogue listing for the original flywheel. This changes the lightweight single-mass and sprung-hub concept. | Confirm rigid disc and flywheel revision. Resolve two case intersections. Verify damper, hot wear, release, shock and idle behaviour. |
| [G64.51](gearbox.md) | Retain original gearing first. Evaluate the CMS Turbo billet side cover and ring gear support. Screen Guard gears 1–4 separately. | Check .52 versus .54 cover, shaft and synchro compatibility, tooth stresses and contact under load, oil temperature and bearing life. |
| [Viscous unit and centre shaft](coupling.md) | Characterise 964 339 021 01 with the drive shaft and torque tube. No rated direct upgrade established. Reconditioning can restore condition. | Require a measured hot slip map, heat rejection, stiffness, oscillation, balance and spline endurance. If these fail, develop a matched assembly. |
| [Differentials](gearbox.md) | Keep Z64.20 front initially. Compare OS Giken Type-B rear with the GKN 22/40 original. Drexler front is conditional on a traction need. | Prove each ring and pinion separately. Assess rear bias, steering and coupling heat with both axles installed. |
| [Driveshafts and CV joints](shafts.md) | Evaluate custom front shafts with 50 mm class plunging inners and fixed high-angle outers. Check KCPerformance KCP-0297 manual G64 rear fit. | Verify flange and hub interfaces, dynamic plunge reserves, torque at angle, boots, fasteners and hot fatigue. |

Use **Clutch** to inspect the case at the flywheel. The left shell and rib groups touch the reference primary mass at every one of the 241 sampled crank positions. Both groups also touch on the standard model at frame zero. This is an unresolved model conflict. Obtain real sections before judging physical fit. No unknown dimensions were changed to hide the contacts.

## First gear load cases

The handbook pp. 124–125 gives the stock 540 N·m engine peak and ratios. The Porsche PET p. 174 gives gear tooth counts. The two GT cases increase engine torque by 31.9% and 64.8%. For lossless forward drive multiply crank torque by 42/11, divide the output between front and rear, then multiply each branch by 31/9. [Porsche describes passive transfer](https://newsroom.porsche.com/en/history/porsche-all-wheel-drive-milestones-lohner-porsche-cisitalia-racing-car-carrera-4-viscous-coupling-porsche-traction-management-ptm-911-turbo-15046.html). The chosen front fractions are sensitivities. Neither 40% front nor a lateral split is a measured maximum.

| Load station or heat | 712 N·m | 890 N·m peak | Assumption |
|---|---:|---:|---|
| Gearbox output | 2,719 N·m | 3,398 N·m | Original first |
| Gearbox output | 2,492 N·m | 3,115 N·m | Trial 42/12 first |
| Coupling and centre shaft | 1,087 N·m | 1,359 N·m | Original first, 40% front |
| Coupling slip heat | 11.39 kW | 14.23 kW | Same split, 100 rpm slip |
| Front ring gear | 3,746 N·m | 4,682 N·m | 40% front |
| One front shaft | 1,873 N·m | 2,341 N·m | 40% front, equal sides |
| Rear ring gear | 9,364 N·m | 11,705 N·m | 0% front |
| One rear shaft | 5,712 N·m | 7,140 N·m | 0% front, 61/39 lateral |
| One rear shaft | 7,023 N·m | 8,779 N·m | 0% front, 75/25 sensitivity |

These rows span different events. Do not sum the maxima. 61/39 is an illustrative calculation from the original LSD designation. The replacement's bias needs measurement. Wheel hop, grip, reverse loading, shock, engine inertia and losses are outside these stress cases. A taller first reduces output by 8.33% and increases ideal fixed-speed launch heat by 19.0%. It cannot lower the clutch input torque at fixed engine demand.

## Reruns

- 96 GT cases (`awd_comparison.csv`) cover two gear sets, six gears, two demands and four front shares. The viewer selects rear bias independently. 24 gear rows (`gears.csv`) provide tooth counts and a separate arithmetic cross-check. The legacy grid (`awd_loads.csv`) keeps the 540 and 712 N·m bases and three multipliers for comparison. The 890 request is applied once.
- Speed trace (`../993-turbo-awd-20261227/shaft-speeds.csv`) has 445 samples with 400 engaged and 27.962 s of same-gear intervals. 12 envelope runs (`awd_duty.csv`) clamp the two GT torque ceilings to 650 mechanical hp, 484.7 kW. This limits 890 N·m from engine power to about 5,201 rpm. A torsional shock is a separate load case.
- Pulse replay (`awd_pulse.csv`) adds one assumed 890 N·m request at each gear entry, clipped by power and gear duration. For 40% front and +1% front rollout the calculated coupling heat rises from 44.65 kJ at 712 alone to 45.16 kJ with 0.25 s pulses and 46.57 kJ with 1 s pulses. The latter total 5.53 s above 712. A sustained 890 ceiling gives 52.71 kJ. These simulations use the same reference speeds and exclude shifts.
- 486 imposed coupling cases (`coupling.csv`), 12 clutch engagements (`awd_clutch.csv`) and four ratio comparisons (`awd_launch_ratio.csv`) quantify the independent thermal requirements. No measured temperature or durability follows from calculated work.
- Joint travel (`shafts.csv`) replays 10,044 corner poses plus the nominal stroke endpoint study. The 40 mm front example centred at rest overruns in 51 of 4,941 nominal extended poses per side. The 50 mm family merits fit testing. Maximum operating torque at those angles is unknown.
- The 40 cranktrain pairs (`sweep.csv`) and 74 additional pairs (`internal.csv`) have zero sampled GT contacts. The separate flywheel sweep (`flywheel_case.csv`) has two affected pairs. Intake (`powertrain-combined.json`), blades (`induction-sweep.json`) and five face joins (`seats.csv`) retain their prior results. Other flags remain in the housing (`housing-contacts.csv`), service (`secondary.csv`) and clutch (`clutch_fit.csv`) comparisons. These checks do not certify the vehicle.

## Verification and next measurements

Identify the donor and installed part revisions. Measure the case and bellhousing datums and the shaft spans through the real stops. Obtain per-gear torque limits, the actual peak time history, transfer curves and torque-versus-angle life data. Validate the candidate assemblies on an instrumented rig with measured hot duty and teardown before setting a vehicle operating limit. Do not use these results for a build release or torque calibration.

The GT USD stores nine component records, inspection links and 16 six-gear scenarios under `/Turbo/GT/Driveline`. It preserves the existing engine and suspension replay. The selected parts are engineering candidates represented by reference geometry and metadata. No supplier CAD, material strength, measured viscous law or calibrated dynamic drivetrain was supplied. OpenUSD checks (`verification.log`) cover 30 validators, the design round trip, archives, six piston strokes, 2,404 wheel poses per composition and the embedded torque values. Viewer checks (`ui.log`) use offline Chromium and WebKit. No Isaac Sim or hardware run was made.

Run `sh reproduce.sh` in the expanded working directory with the existing local Python environment, source studies, PDFs, Poppler and cached UV runtimes. The previous revision provides the verified incoming USD, original model and unchanged geometry checks. Supplier claims and the gear comparison inputs (`gears.csv`) are frozen for review. Checksums (`SHA256SUMS`) cover this directory. Keep private inputs and generated models local.

## Inputs for this source archive

The reported checks describe the original study. Run scripts only in the expanded local work directory. The archive omits proprietary documents, geometry, generated data, installed browsers and model packages. Hash checks still require the original input revisions.

Set `TWIN_993_PET` to the local `pet-993-en.pdf` file and `TWIN_993_DOCUMENTS` to the directory containing `P993-Manuel de Bord.pdf`. Use absolute paths and retain the original filenames for digest lookups. The browser checks use Playwright's locally installed Chromium and WebKit.

The driveline checks also use `sachs-performance-en.pdf` from the documents directory and the earlier estimates stage's `review/workshop-II.pdf`. The internal geometry checks use `review/booklet.pdf` from the same stage. Set `TWIN_935_HEAD_SCAN` and `TWIN_917_CASE_SCAN` to the two original OBJ files for digest comparisons against the earlier systems source register. Neither comparison supplies an M64/60 registration.
