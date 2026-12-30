# 993 Turbo · 3D reference and drive study

26 December 2026 · Private Mac build · Open the offline viewer (`993-Turbo-3D.html`) · Animated OpenUSD (`993-Turbo.usdc`) · Vehicle GLB (`993-Turbo.glb`) · Exterior only (`exterior.glb`) · 86 CAD sections (`993-sections.dxf`)

**Use for visual review and model development only.** The photographed car is a 1997 museum Turbo. The drive uses a [Swiss 1PF316](../job/profile.json) with M64/60, G64.51 and 18-inch summer wheels. The stock reference profile remains separate from any particular vehicle. The [original GPU results](../gpu993/README.md) and the 25 December archive on the Mac were left intact.

## Using the viewer

- **Drive replay** opens in a WebGL 2 browser. Drag to orbit, select Clay to suppress the projected photos and use Markers to reveal 20 triangulated features and 28 grille shadows. The six-gear pull contains 445 samples. Compare cases explores the original 6,561 scenarios. A local speed CSV can be overlaid.
- **Sections** sweeps the body along the X axis. The 3D DXF polylines (`993-sections.dxf`) and section data (`sections.json`) are simplified at 0.7 mm for viewing. The full intersection points (`sections.csv`) give 63,401 coordinates including loop closures. The 86 stations cover X = −3,250 through 900 mm at 50 mm spacing plus the exact rear axle and midpoint. The −3,200 station has two loops. These are cuts through the photographic model. Sampling density gives no physical tolerance.
- **Photo check** toggles the projected outline and feature markers over a separate front-right view. **Body evidence** traces the service part identities.
- **M64 cycle** links engine rpm to the drive slider. Choose a cylinder or a crank angle across 720°. The illustration uses 100 mm bore, 76.4 mm stroke and firing order 1–6–2–4–3–5 from the handbook, with the [1997 service diagram](https://charm.li/Porsche/1997/911%20Turbo%20AWD%20F6-3600cc%203.6L%20SOHC%20Twin%20Turbo/Repair%20and%20Diagnosis/Maintenance/Tune-up%20and%20Engine%20Performance%20Checks/Firing%20Order/Specifications/) as a cross-check. Rod centres of 127 mm are an [aftermarket scenario](https://pauter.com/parts/rods/porsche/). The [standalone instrument](engine/index.html) gives the equations. The angle is independent of the replay. Pressure, advance, piston-pin offset and actual rod length are unknown.
- **Road tests** compares acceleration splits, fifth-to-sixth shift cases and the energy balance. The [methods and sources](road/README.md), shift results (`road/shifts.csv`), energy ledger (`road/balance.csv`) and [US EPA laboratory data](epa/README.md) are included.

## What changed in the drive study

Against [MotorTrend](https://www.motortrend.com/reviews/1996-porsche-911-turbo) the original model takes 0.65 s longer from 60 to 130 mph, then 0.73 s less from 130 to 140 mph. The aggregate difference of −0.08 s masks these errors. Nine controlled calculations holding all earlier shifts fixed produced 3.813–4.429 s in the upper interval. The test gives 4.8 s. This leaves at least 0.37 s unexplained under those assumptions. Instrumentation, load, shift timing and turbo recovery are unresolved. No parameter was tuned to this result.

The original 1,670 kg nominal case delivers 6.707 MJ at the wheels. Equivalent kinetic energy increases by 4.333 MJ, air drag absorbs 2.029 MJ and rolling resistance absorbs 0.345 MJ. The 49 J residual tests numerical consistency. The [US EPA](https://www.epa.gov/compliance-and-fuel-economy-data/data-cars-used-testing-fuel-economy) city and highway test values repeat across two model years. Those cycles cannot identify the Swiss car's full-load fuel flow.

## What the sources establish

- [PorscheFanatics on the Mac](pf.md) supplied 12,879 rows covering all 993 variants, including 6,013 distinct part references. Twelve exterior entries (`pf.csv`) matched the reviewed Porsche PET rows by number, figure and position. They include shell 993 500 900 00 and spoiler 993 512 511 00. The site transcribes the same catalogue. Panel identity gives no 3D point coordinates. No measured 993 Turbo shell was located there.
- [PDF review](pdf/README.md) covers 230 distinct readable files and 7,480 pages, including non-factory material. It used text search, OCR on 962 pages and selective visual review. OCR may miss details. Verified values (`pdf/verified-data.json`) distinguish the weight conditions for dimensions and ground clearance. The Carrera 4S shares the four headline dimensions. The available workshop volume lacks the required body repair sections. A targeted Drive search yielded no additional shell.
- [Web and Swiss records](web-systems.md) extend the [20-system register](systems.json), including spoiler variants, underbody treatment, all-wheel drive, service settings and a road-test comparison. The engine register (`../job/twins/m64-engine-system/bom/m64-bom-v1.json`) stays in its original frame. Its installed position, mounts and interfaces require measurements.

## Geometry and checks

The coordinate origin is on the ground below the front axle centre. X points forward, Y left, Z up. DXF, body PLY (`body-mm.ply`), mirror PLY (`mirrors-mm.ply`) and OpenUSD use millimetres. GLB uses metres and (X, Z, −Y). The OpenUSD camera is `/Drive/Car/Follow`. Inspect the shell and mirror estimates under `/Drive/Car`, the point guide `PhotoObservations` and the four rotating wheel graphics. The wheel markers use a 305 mm display radius and the original 1.94 m effective rollout. The resulting rotation and translation are illustrative. A conservative triangle-to-cylinder check verifies separation for the static display. The artificial wheel recesses include two grid steps of relief before smoothing. No dynamic clearance or suspension travel follows from this.

[Image observations](observations.json) and [grille picks](grille.csv) come from three left-side views. [Camera fitting](fit.py) uses 2,272 mm wheelbase and 1,411/1,504 mm tracks with assumed 305 mm hub height, 244 mm rim lip radius, 9 mm lip allowance and 91 mm cap offset. Focal length and radial distortion are fitted. The raw silhouette volume (`silhouette-mm.ply`) fails dimensional review at 2,200 mm wide and reaches 117 mm below ground. It is retained for diagnosis only.

[Reconstruction](reconstruct.py) intersects silhouettes at 12 mm spacing and applies interpolated limits to the transverse sections, deck and bonnet. [Panel analysis](panels.py) finds correspondences between [picked edges](traces.json) in two views by projecting points onto both curves. A regularised Gaussian interpolation adjusts only lateral position, using 42 of 63 seam points and 7 original landmarks. The first pass without landmarks displaced the lower B-pillar by about 49 mm. The retained fit reduces that gap to 8.6 mm using that point as an anchor. The 13 other landmarks were kept out of the correction equations. Some were used earlier to design the approximate envelope. The assessment is an internal comparison.

| Image-based gap in mm | Earlier median | Updated median | Earlier maximum | Updated maximum |
|---|---:|---:|---:|---:|
| 20 body landmarks including anchors | 15.79 | 10.61 | 67.72 | 52.50 |
| 13 body landmarks outside correction fit | 12.86 | 17.64 | 67.72 | 52.50 |
| 21 interleaved seam checks, lateral only | 17.53 | 6.00 | 78.61 | 38.93 |

The landmark comparison (`landmark-change.csv`) uses the 25 December baseline (`baseline/surface-check.csv`). Nearest-triangle distances on the 13 non-anchor points show mixed results. RMS falls from 24.65 to 22.33 mm while the median increases. The lower rear door corner remains the largest body mismatch. The largest regressions are the upper tail lamp and lower front door. The seam comparison (`seams.csv`) uses the current arch treatment before and after correction. Points along one seam are correlated. No metric here establishes accuracy on a real car.

The separate mirror estimates intersect three silhouette cones at 4 mm spacing on the left and reflect the result. Their union spans about 1,888 mm tip to tip. A single-view reflected mirror-tip estimate disagrees by 116 mm with the three-view housing. Apparent contour tips move with viewpoint. The mirror shells overlap the door visually. Their interfaces remain unknown. The feature table (`features.csv`) distinguishes reflected front points and triangulated deck shadows. The grille fit reserves seven shadow centres, with gaps (`surface-check.csv`) up to 4.01 mm. Air passages and ducts remain unresolved.

The [fourth camera](right.json) uses a [2009 front-right museum photo](https://commons.wikimedia.org/wiki/File:Stuttgart_2009_-_Porsche_993_Turbo_in_the_Porsche-Museum_-_by-RaBoe_064.jpg). Seven landmarks estimate the camera pose, focal length and distortion with a nominal 28 mm equivalent lens prior. The 17 other feature projections (`right-check.csv`) have median error 3.29 px and maximum 24.78 px at the apparent mirror tip. For 41 manually picked outline positions the nearest projected contour has median error 4.86 px and maximum 22.02 px. Alternative focal priors give feature medians of 3.64 and 3.71 px. This photograph supplies no mesh vertices. Chassis identity, crop and camera calibration are unconfirmed.

The frontal projection (`areas.csv`) is about 1.654 m² for the closed body and 1.820 m² with mirror and wheel graphics. The latter changes by 0.00090 m² between 0.5 and 0.25 mm raster pitch. Shape error is unbounded. The simulation keeps its original **assumed drag area of 0.66 m²**. Do not use the raster area to infer a drag coefficient.

| Dimension in mm | Published | Review mesh | Interpretation |
|---|---:|---:|---|
| Length | 4,245 | 4,215.3 | 29.7 short |
| Width | 1,795 | 1,791.8 | Upper bound imposed |
| Roof Z | 1,285 | 1,259.5 | 25.5 low |
| Front overhang | 923 | 923.0 | Limit imposed |
| Rear overhang | 1,050 | 1,020.3 | 29.7 short |

Changing only the assumed rim radius to 239 and 249 mm and refitting moved the 20 landmarks by medians of 12.84 and 12.96 mm respectively. Maximum shifts were 24.52 and 26.59 mm. This sensitivity test covers one assumption and supplies no tolerance bound.

## What a measured twin still needs

1. Obtain an exact-variant survey with units, scale checks and usage rights. [Wolfe Classics](https://www.wolfeclassics.com/shop/p/1996-porsche-911-turbo-3d-scan) lists a 1996 Turbo scan. Its calibration, roof coverage and permissions need checking. No purchase was made.
2. Record load, ride height, wheel centres and independent check distances on the target car. Measure both sides, roof, mirrors, spoiler, underside, wheel wells, ducts and exhaust. Register rigidly to the axle frame and report deviations on unused sections. Keep holes and inferred surfaces identified.
3. Survey the chassis attachments, engine pose and interior. Verify boundaries and flow openings before CFD. Correlate the vehicle model against measured mass, coastdown and synchronised speed, rpm, boost and gear traces. Do not use this surface for tooling, fitment, loads or airflow predictions.

## Attribution and reproduction

Valder137 photographed the 1997 Porsche 911 Turbo 3.6 at the Porsche Museum on 9 June 2013. The original [side](https://commons.wikimedia.org/wiki/File:Porsche_911_1997_Turbo_3.6_LSide_PorscheM_9June2013_%2815012266682%29.jpg), [front-left](https://commons.wikimedia.org/wiki/File:Porsche_911_1997_Turbo_3.6_LSideFront_PorscheM_9June2013_%2814826107677%29.jpg) and [rear-left](https://commons.wikimedia.org/wiki/File:Porsche_911_1997_Turbo_3.6_LSideRear_PorscheM_9June2013_%2814989643726%29.jpg) photographs are included unchanged under [CC BY 2.0](https://creativecommons.org/licenses/by/2.0/). Adaptations include marked image coordinates, inferred geometry, mirrored regions and projected vertex colours. Preserve this credit with the derivatives. Keep the archive private as the inventory includes local paths and the project includes catalogue data.

The fourth [photograph](https://commons.wikimedia.org/wiki/File:Stuttgart_2009_-_Porsche_993_Turbo_in_the_Porsche-Museum_-_by-RaBoe_064.jpg) is © Ra Boe / Wikipedia, 11 July 2009, under [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/). The file is unchanged. The separate right-view annotations and projection overlay carry the same licence. No contribution to the body geometry comes from this image.

Extract the private archive into a disposable folder and run these commands from `body`. The build uses the Mac's cached Python packages through uv and the installed USD checker. Rebuilding replaces derived files. The DXF writer generates fresh file identifiers and timestamps. [Rebuild steps](rebuild.sh) validate the original drive hashes before and after.

```sh
shasum -a 256 -c SHA256SUMS
sh rebuild.sh
```

The optional [catalogue check](pf.py) requires the local PorscheFanatics checkout. The archived CSVs are sufficient for the replay. To reproduce the sensitivity test with the same Python environment, run the following from this directory.

```python
from fit import obs, calibrate, wheels, triangulate
import numpy as np
def triangulated(radius):
    p,cams,_=calibrate(obs["tie"],wheels(radius=radius))
    return np.array([triangulate(uv,cams,p[-2:])[0] for uv in (obs["tie"]|obs["check"]).values()])
nominal=triangulated(244)
assert nominal.shape==(20,3)
for test in (239,249):
    distances=np.linalg.norm(triangulated(test)-nominal,axis=1)
    print(test,np.median(distances),distances.max())
```
