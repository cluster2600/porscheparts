# 911 Turbo (993) vehicle study

This source archive follows the Swiss 1PF316 reference car, the M64/60 engine and the G64.51 transmission. It includes the baseline vehicle and an optional quarter-window intake concept. The assembly combines documented specifications, reconstructed surfaces and estimated placements. No physical fit, wiring continuity, pressure drop or performance improvement has been established.

Start with the [vehicle and engine notes](source/993-turbo-intake-20261230/README.md) and [intake evidence](source/993-turbo-intake-20261230/intake.md). The current intake projects over 12.04% of the displayed intercooler openings. This flags a cooling question. It gives no estimate of airflow loss. The default road replay still uses the reference powertrain.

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

## Working with the archive

The 19 dated stages share identical source files. The latest stage using a given revision holds that copy. [copies.json](copies.json) lists the earlier destinations grouped by source stage. Markdown links point to the stored copies. Filenames shown as inline text refer to local inputs, outputs or historical reports. Descriptions of successful runs in the stage notes refer to the original private studies.

Use a clean checkout and Python 3.12. From the repository root, run

```sh
python3 twins/993-turbo-vehicle/expand.py
```

This recreates the original source layout under the ignored `work/` directory. It refuses to overwrite any existing stage. It runs no vehicle build, external job or download. Run the stage-specific instructions in the expanded directories only. Keep private inputs and all generated files outside the tracked tree.

- Source includes the viewer templates, scripts, small authored configurations, reference registers, numerical inputs and wiring annotations. The standalone archive does not include scans, photographs, manuals, OCR extracts, catalogue dumps, model exports, populated vehicle viewers, host logs, machine images or binary solver output.
- The 964 comparison reads `TWIN_964_SCAN` for the original OBJ file and `TWIN_964_REVIEW` for the corresponding review directory. The local catalogue reader uses `~/projects/porschefanatics.com/data`. Other stage notes identify required manual editions and private inputs. Existing hash checks remain active. A source checkout alone cannot reproduce the full assembly.
- For the historical GPU check, [build_dispatch.py](build_dispatch.py) recreates the input-bearing launcher from the original `gpu.py`, `pull.ptx` and `inputs.bin`. Supply the expanded `gpu993` folder as its argument. It verifies the runner's pinned digest and refuses to replace an existing launcher. The Windows and Docker scripts record the original procedure and require a separately authorised environment.
- The [assembly checks](source/993-turbo-intake-20261230/check_package.py) compare the local USDZ and vehicle stages with earlier inputs. The [browser tests](source/993-turbo-intake-20261230/vehicle_browser.py) need the generated HTML. They are separate from the source-only repository checks.
