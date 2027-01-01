# 993 Turbo · GT Sleeper 04

Road-speed slider (`index.html#cooling`) · [Moving-car sensitivity](cooling.md) · Rear quarter windows (`index.html#windows`) · Carbon bridge (`index.html#bridge`) · [Intake checks](rear_intake.md)

Open the interactive inspection (`index.html`) locally. Select **Parts** to isolate an assembly or individual mesh, **Engine** for installed geometry and **Fan fit** on the flat-fan build to inspect the failed mounting arrangement. Drag to orbit, scroll to zoom or use the arrow keys, plus, minus and Home. The browser reads embedded data and runs offline.

**The flat-fan support ties intersect moving pistons. Keep this study unpowered.** [Fan results](flat_fan.md) · Integrated engine view (`FlatEngine.png`) · Fit view (`FanFit.png`) · [Mounting survey](fixture_targets.csv)

| OpenUSD selection | Model |
|---|---|
| Standard (`Standard.usdz`) | Unchanged standard Turbo reference, the default USD selection. |
| GTSleeper (`GTSleeper.usdz`) | 103 × 80 mm engine, single-mass flywheel, sprung clutch, upright fan, hollow aluminium wheel study and steel doors. |
| GTAlternative (`GTAlternative.usdz`) | Dual-mass flywheel, rigid disc, magnesium wheel trial, alternate panels and HVAC. |
| GTFlatFan (`GTFlatFan.usdz`) | Primary GT with recessed rear quarter intakes, a revised bridge with two 66 mm fan passages and a separate cleaner branch, 49 rear grille openings, three cooling guides, 300 mm horizontal fan, split charge cooling and offset alternator. The web viewer starts here. |

Twins.usdz (`Twins.usdz`) contains all four configurations. Select the **design** variant on **/Turbo**. The stages use metres and Z up. A 600-frame interval at 30 fps combines a slowed engine cycle, a reference chassis sweep and separate instrument stimuli. The motion is prescribed. The Cooling slider runs an independent steady pressure comparison from 0 to 300 km/h. There is no coupled road-time solution, collision response or Isaac Sim vehicle controller. These remain private Mac study files.

## Design coverage

The [PorscheFanatics brief](https://porschefanatics.com/projects/993-turbo-gt-sleeper/) is represented by a 73-entry register (`brief.json`). All 50 hardware and development items have a material hypothesis, geometry link, joining interfaces, behavior and open questions in the [current register](coverage.csv). There are 49 active items per GT build because the two wheel constructions are mutually exclusive. Both share the donor silhouette. The flat-fan glazing change is grouped under Quarters. It departs from the original glass constraint. The 150 rows cover three interpretations of the same 50 items. Each row may describe an assembly or an audit of an existing system. Geometry ranges from measured-source reconstructions to placement envelopes. It does not establish that every fastener or mating surface has been reproduced.

| Study | Scope and evidence |
|---|---|
| [Engine](engine.md) | 13 items. Case, rotating assembly, valvetrain, oil pump, induction, turbo pair, exhaust, cooling and charge path. 2,370 demand points (`engine_sim.csv`). |
| [Driveline and chassis](drive.md) | 14 items. Gear pairs, AWD, mounts, brakes, suspension, wheels. 96 load cases (`awd_comparison.csv`) from [GT03](../993-turbo-gt-driveline-20270101/README.md). |
| [Body and cabin](shell.md) | 13 items. Separate skins, beams, lamp supports, seats, trim and audio geometry. Seat folding (`shell_fold.csv`). |
| [Electrical and climate](electrical.md) | 10 items. ECU, needles, power distribution, wiring audit, HVAC, battery, starter, steering and charging. 90 electrical cases (`electrical_budget.csv`). |
| [Flat-fan changes](flat_fan.md) | [Offset alternator](flat_alternator.md), [two side coolers](flat_charge.md), speed sweep (`flat_speeds.csv`), interferences (`flat_interfaces.csv`). |

## Release limits

* **Fit.** Static checks (`contacts.csv`) report touching triangle surfaces, including functional joins and coarse reference solids. A clear surface test cannot exclude containment. The upright GT clears its 40 selected cranktrain pairs and 74 additional internal pairs in the sampled sweep. Separate checks retain exhaust-to-floor and six suspension-to-body conflicts. The alternative flywheel touches two case groups. The left seat reaches the steering rim in the fold trial. No physical assembly was verified.
* **Performance.** 650 hp, 1,286.8 kg and 712 N·m are targets. The 890 N·m case is a peak demand. The 790 N·m primary clutch listing falls short. The higher-rated alternative does not qualify the assembled AWD system. All 1,290 high-load engine points fall outside the archived compressor map. Shaft speed is blank. The synthetic learning model ranks inputs only.
* **Mass and power.** Use the [mass ledger](mass.md) for partial estimates. The total remains unknown. The electrical model can show a deficit even after shedding compressor load. Harness rows (`circuit_review.csv`) and branch routes (`branches.csv`) leave terminals, protection and verified lengths open.
* **Evidence.** Source scans, PDFs and the original drive study stay local. [Earlier registration and PDF evidence](../993-turbo-gt-clearance-20270101/evidence.md) and [prior load assessment](../993-turbo-gt-driveline-20270101/README.md) retain their original scope.

## Replay

Run `sh reproduce.sh` in this directory with the existing project environment, offline package cache and local evidence tree. Keep the before-cooling archive (`../993-turbo-gt-integration-20270101-before-cooling/GTFlatFan.usdz`) alongside this folder for the digest-checked comparison. [Assembly](assemble.py) creates the GT alternatives and reference composition. USD checks (`verification.log`) compare the standalone and switchable archives, 30 OpenUSD validators, 2,404 wheel poses and six piston strokes per selection. Browser tests (`ui.log`) exercise the embedded inspector in Chromium and WebKit. Checksums (`SHA256SUMS`) cover the files here except the checksum file itself. Recheck with `shasum -a 256 -c SHA256SUMS`. No new workstation job, publication or purchase is part of this replay.
