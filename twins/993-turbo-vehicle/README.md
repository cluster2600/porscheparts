# 911 Turbo (993) vehicle study

The archive covers the Swiss 1PF316 reference with the M64/60 and G64.51, the 4.0 L GT Sleeper, its alternative drivetrain and the experimental flat-fan configuration. Start with the [four vehicle configurations](source/993-turbo-gt-integration-20270101/README.md) and the [component register](source/993-turbo-gt-integration-20270101/coverage.csv). The three GT builds track 50 studies each. These records distinguish documented specifications, reconstructed surfaces and estimated placements.

**Keep the flat-fan assembly unpowered.** The [support check](source/993-turbo-gt-integration-20270101/flat_fan.md) found interference with moving pistons at all 241 poses. The [quarter-window bridge](source/993-turbo-gt-integration-20270101/rear_intake.md) routes two 66 mm bores toward the fan while retaining the cleaner branch. The [deck openings](source/993-turbo-gt-integration-20270101/grille_cut.md) feed separate guides for the fan and two intercoolers.

The [road-speed study](source/993-turbo-gt-integration-20270101/cooling.md) holds total fan flow at a hypothetical 450 L/s. The [31 speed points](source/993-turbo-gt-integration-20270101/cooling_road.csv) include three pressure scenarios each. The [results](source/993-turbo-gt-integration-20270101/cooling_results.json) leave actual pressure coefficients, delivered airflow, head and oil temperatures and cooling margin unknown. Coupled moving-car CFD and a calibrated PhysicsNeMo model remain future work. The [earlier induction study](source/993-turbo-intake-20261230/intake.md) measured projected overlap on a different cooler layout.

## Source map

| Study | Entry points |
| --- | --- |
| Initial CPU and GPU checks | [Offline job](source/993-turbo-20261225/README.md), [CUDA kernel](source/993-turbo-20261226/gpu993/pull.cu), [local CPU comparison](source/993-turbo-20261226/gpu993/local_check.cpp) |
| Body, photographs and road replay | [Reconstruction](source/993-turbo-20261226/body/README.md), [photo credits](source/993-turbo-20261226/body/observations.json), [road cases](source/993-turbo-20261226/body/road/README.md) |
| Chassis and drivetrain | [964 comparison](source/993-turbo-20261227/README.md), [chassis study](source/993-turbo-chassis-20261227/README.md), [AWD](source/993-turbo-awd-20261227/README.md) |
| Reference checks and travel | [Estimates](source/993-turbo-estimates-20261229/README.md), [travel sweep](source/993-turbo-travel-20261229/README.md), [damper review](source/993-turbo-damper-20261229/README.md) |
| Engine and controls | [Engine](source/993-turbo-engine-20261229/README.md), [calibration](source/993-turbo-calibration-20261229/README.md), [parts](source/993-turbo-details-20261229/README.md), [connections](source/993-turbo-connections-20261229/README.md) |
| Complete assembly | [Original vehicle](source/993-turbo-vehicle-20261230/README.md), [studio revision](source/993-turbo-realism-20261230/README.md), [vehicle builder](source/993-turbo-intake-20261230/vehicle.py), [viewer template](source/993-turbo-intake-20261230/vehicle.in) |
| Optional induction study | [Quarter glass](source/993-turbo-intake-20261230/quarter.py), [bridge](source/993-turbo-intake-20261230/intake.py), [engine bay](source/993-turbo-intake-20261230/bay.py) |

## Later stages

| Study | Entry points |
| --- | --- |
| Engine support | [Six interface checks](source/993-turbo-mounts-20261230/README.md), [receiver studies](source/993-turbo-receivers-20261230/README.md) |
| Electric heating and cooling | [Frunk study](source/993-turbo-hvac-20261230/README.md), [ElectroKlima and alternator](source/993-turbo-electroklima-20270101/README.md), [winter defrost](source/993-turbo-winter-20270101/README.md) |
| GT progression | [First comparison](source/993-turbo-gt-sleeper-20270101/README.md), [clearance](source/993-turbo-gt-clearance-20270101/README.md), [driveline](source/993-turbo-gt-driveline-20270101/README.md) |
| Integration history | [Before quarter windows](source/993-turbo-gt-integration-20270101-before-quarters/README.md), [before cooling changes](source/993-turbo-gt-integration-20270101-before-cooling/README.md), [current assembly](source/993-turbo-gt-integration-20270101/assemble.py) |
| Current checks | [Assembly interfaces](source/993-turbo-gt-integration-20270101/rear_check.py), [pressure and gear calculations](source/993-turbo-gt-integration-20270101/cooling_check.py), [browser tests](source/993-turbo-gt-integration-20270101/browser_check.py) |

## Working with the archive

The 30 stages expand to 942 files, including shared sources. The latest stage using a given revision holds that copy. [copies.json](copies.json) lists the earlier destinations grouped by source stage. Markdown links point to the stored copies. Filenames shown as inline text refer to local inputs, outputs or historical reports. Descriptions of successful runs in the stage notes refer to the original private studies.

Use a clean checkout and Python 3.12. From the repository root, run

```sh
python3 tests/test_993_turbo_vehicle_sources.py -v
python3 twins/993-turbo-vehicle/expand.py
```

This recreates the original source layout under the ignored `work/` directory. It refuses to overwrite any existing stage. It runs no vehicle build, external job or download. Run the stage-specific instructions in the expanded directories only. Keep private inputs and all generated files outside the tracked tree.

- Source includes the viewer templates, scripts, small authored configurations, reference registers, numerical inputs and wiring annotations. The standalone archive does not include scans, photographs, manuals, OCR extracts, catalogue dumps, model exports, populated vehicle viewers, host logs, machine images or binary solver output.
- The 964 comparison reads `TWIN_964_SCAN` for the original OBJ file and `TWIN_964_REVIEW` for the corresponding review directory. The local catalogue reader uses `~/projects/porschefanatics.com/data`. Other stage notes identify required manual editions and private inputs. Existing hash checks remain active. A source checkout alone cannot reproduce the full assembly.
- For the historical GPU check, [build_dispatch.py](build_dispatch.py) recreates the input-bearing launcher from the original `gpu.py`, `pull.ptx` and `inputs.bin`. Supply the expanded `gpu993` folder as its argument. It verifies the runner's pinned digest and refuses to replace an existing launcher. The Windows and Docker scripts record the original procedure and require a separately authorised environment.
- The [assembly checks](source/993-turbo-intake-20261230/check_package.py) compare the local USDZ and vehicle stages with earlier inputs. The [browser tests](source/993-turbo-intake-20261230/vehicle_browser.py) need the generated HTML. They are separate from the source-only repository checks.

## Reproduction limits

The source tests exercise expansion, privacy rules, pressure balance and reverse flow using only the published text. The 93 pressure checks reproduce the model assumptions. They do not verify the pressure field on a moving car.

For full private replay, follow each stage README. Where requested, set `TWIN_993_PET` to the local `pet-993-en.pdf` and `TWIN_993_DOCUMENTS` to the local manual directory. Other stages require private reference files, scans, previous stage outputs and matching hash manifests. Preserve the original filenames and digest checks. The flat-fan installation reads its private inputs from `work/993-revision-20261221/v3-support/` under the checkout. Restore `next/993-P02.usdc`, `next/final/BOM.csv` and `fixture/survey.csv` there or link that folder to the local study. The bridge comparison also requires the pinned pre-cooling USDZ. Neither asset is bundled. New documentation names local outputs in inline code. The offline viewer is generated locally from source templates.
