# 993 Turbo · engineering reference twin

**25 December 2026 · private Mac copy**
Open the offline replay (`993-Turbo.html`) · Read the two-page study (`results.pdf`) · View the animated OpenUSD model (`vehicle.usda`) · Inspect the GPU receipt (`receipt.txt`)

The reference is a Swiss 993 Turbo Coupé, type approval 1PF316, on 18-inch summer wheels with the stock M64/60 and G64.51. The model joins the engine torque curve, six gears, equivalent wheel rotation and road loads. It can answer straight-line acceleration questions under specified assumptions. No individual car has been identified or instrumented.

## Using the model

- **Drive replay** follows case 3280. Play or scrub the 445 samples, switch chart channels, drag to orbit, and use Plan, Side or M64/60. Gear zero denotes an open clutch. Engine speed and torque are unknown during shifts.
- **Compare cases** queries all 6,561 GPU results. Change one input at a time or combine settings. The replay always follows the nominal case. All drives start at 4,500 rpm in first gear, so starting speed varies slightly with rolling circumference.
- **20 systems** shows [source evidence and gaps](systems.json). The [vehicle profile](../job/profile.json) keeps unmeasured interfaces and poses null. See the [source review](../sources.md), 25 catalogue candidates (`../reference/part-candidates.csv`) and interface review (`../reference/interface-review.csv`). The three twin records explicitly tagged for the Turbo lack 13 interfaces.
- **Engine parts** searches the 57-entry register (`../job/twins/m64-engine-system/bom/m64-bom-v1.json`) and the 12-zone layout (`../job/twins/omniverse-engine-assembly/assembly-engine-v1.json`). All 62 item paths were checked against M64-layout.usda (`../reference/M64-layout.usda`). They cover 56 entries. Cylinder barrels share a crankcase marker. Forty entries lack interface evidence. The engine has its own coordinate system. No measured transform places it in the car.
- **OpenUSD** uses millimetres, Z up, X forward and 120 time codes per second. Choose `/Drive/Car/Follow` for the tracking camera. Inspect `/Drive/Systems` for source records and `simulation:channels` links to the ten `drive:` attributes on `/Drive/Car`. The body box shows published DIN spans, unchanged under load. The four wheel gauges illustrate rotation with a common 1.94 m circumference. Their display centres do not establish hub positions.
- **Compare local CSV** draws a recorded speed trace in orange. Use exactly `time_s,speed_kmh` followed by two numeric columns, time increasing from zero, 2–30,000 samples, 0–280 km/h, at most 7,200 seconds and 1 MB. Align zero to the same rolling start and load state. Only the overlapping time appears. The browser processes data locally. This overlay does not adjust the model.

## What the run shows

The nominal drive covers **1,505.01 m in 29.21 s**, from 39.83 to 255 km/h. Linear interpolation of drive.csv (`drive.csv`) gives **11.08 s from 100 to 200 km/h**. Neither a standing start nor maximum speed was calculated. The 22.996–41.361 s range spans all eight three-level inputs in inputs.json (`inputs.json`). Cases have no probability weights. Varying only efficiency from 80% to 90% changes the time from 32.26 to 26.76 s, the largest single-input change tested.

The full grid (`scenarios.csv`) also gives six independent pulls per case from 4,500 to 5,750 rpm. The nominal gear traces (`trace.csv`) restart time and distance for each gear. Compare short intervals inside these pulls to the separate acceleration graph from Porsche WKD 993 030 96, PDF p. 136. The graph includes shifts and was held out of parameter selection. Its legibility and different shift points limit the comparison.

| Gear | Interval (km/h) | Model (s) | Graph reading (s) |
| --- | --- | --- | --- |
| 3 | 105–122 | 1.196 | 1.5 ± 0.4 |
| 4 | 145–158 | 1.310 | 1.4 ± 0.4 |
| 5 | 188–197 | 1.361 | 1.5 ± 0.4 |
| 6 | 235–255 | 6.593 | 6.6 ± 0.8 |

All four fall within estimated line-reading allowances. These allowances describe how precisely the graph can be read. They provide no error bound for a real vehicle.

### Inputs and physics

- **Published data.** Porsche handbook pp. 124–125 and PET tooth pairs supply 540 Nm at 4,500 rpm, 300 kW at 5,750 rpm and gearing including 31/9 final drive. The full-load torque points on p. 134 are approximate. The nominal curve replaces the two rated points with 540 and 498.22 Nm. The other curves retain the graph readings or use a straight segment between the ratings. All curves interpolate linearly from 3,000 to 6,250 rpm.
- **Derived inputs.** The 1,670 kg case adds half the payload to 1,500 kg DIN, using pp. 126, 131 and 133. The slope of the gearing chart on p. 139 suggests 1.94 m effective rolling circumference. A 1.92–1.96 m bracket tests sensitivity. No tyre growth or slip model is available.
- **Assumptions.** Level road, still air at 1.225 kg/m³, gravity 9.80665 m/s², 85% driveline efficiency, 0.66 m² drag area, rolling coefficient 0.014, 6% added equivalent inertia and 0.90 grip coefficient. Five 250 ms interruptions start at 6,250 rpm. The cutoff at 255 km/h keeps sixth gear inside the torque data.
- With speed `v` in m/s, engine speed `n` in rpm, overall ratio `q` and effective circumference `C`, the model uses `v = n C / (60 q)`. Drive force is `min(2π η q T(n) / C, μ m g)` while engaged and zero during shifts. Acceleration is `(Fdrive − ρ CdA v² / 2 − Crr m g) / (m (1 + rotational_fraction))`. The simple force limit does not resolve front/rear split, boost transients or clutch slip.

## Computation and independent checks

The RTX 4080 executed [the CUDA kernel](pull.cu) in Docker under WSL 2. Each of three passes used 45,927 threads with work, one drive and six pulls for each input set. Midpoint integration used 2, 8 and 32 subdivisions per 25 rpm bin and 10 times that many steps per shift. CUDA events measured 6.38, 22.50 and 86.14 ms for the kernels alone. The Mac checked the returned 3,880,184 bytes against the GPU payload's SHA-256.

[Independent verification](verify.py) integrates in speed with 16-point Gauss quadrature split at torque knots and grip limits, plus a closed-form coast solution. On the finest grid the maximum differences were 2.53 µs and 0.198 mm across all 45,927 experiments. This establishes numerical agreement for the model. Physical accuracy remains undetermined. See verified.json (`verified.json`) and usd-check.json (`usd-check.json`). The stage checks all recorded states, four wheel markers and 50 midpoints during shifts.

To check the archive, run the following from `gpu993` after extraction. Regeneration overwrites derived files, so use a working copy. This Mac has the required uv packages, usdchecker and macOS fonts for the PDF.

```sh
shasum -a 256 -c SHA256SUMS
python3 -IBS cases.py
uv run --offline --no-project --with numpy python -B verify.py
uv run --offline --no-project --with usd-core python -B make_usd.py
usdchecker vehicle.usda
python3 -IBS build_replay.py
uv run --offline --no-project --with reportlab python -B sheet.py
```

The original PTX (`pull.ptx`), packed inputs (`inputs.bin`), returned binary (`returned.bin`), [driver](gpu.py) and dispatch (`dispatch.py`) preserve the calculation. The one-time [Windows runner](remote.py) documents the original run. Its temporary runtime archive was removed. No workstation access is needed to replay or check the results.

## Separation and remaining work

The offline job used a read-only container with temporary memory storage, no external network and no project mount. After the return hash matched, the job container was confirmed absent and the temporary runtime image removed. Docker image IDs and tags matched their pre-run inventory. The Mac transfer folder was cleared, the remote session disconnected and the task VPN stopped. Routine system and security records remain under normal retention.

To calibrate an individual car, establish one anonymised build, confirm installed revisions, measure corner weights and survey the shell, hubs, suspension and engine mounts in one calibrated frame with independent checkpoints. Measure rolling circumference, coast-down resistance, drivetrain losses and synchronized speed, engine speed, gear, boost and torque. Reserve independent runs for validation. Suspension, braking, steering, cooling, turbo dynamics, structural response and aerodynamics require their own measured inputs and validation. The current model supports no installed fit, manufacturing or safety decision.
