# 993 Turbo · 3D exterior and drive replay

25 December 2026 · Private Mac build · Open the 3D replay (`993-Turbo-3D.html`) · Animated OpenUSD (`993-Turbo.usdc`) · Exterior GLB (`993-Turbo.glb`) · Mesh in mm (`body-mm.ply`)

**Use for visual review only.** The car in the photographs is a 1997 museum Turbo. The simulation describes a [stock Swiss 1PF316](../../993-turbo-20261226/job/profile.json) with M64/60, G64.51 and 18-inch summer wheels. Identification of a specific target car, measured surface accuracy and telemetry correlation remain open.

Open the HTML offline in a WebGL 2 browser. Drag the model or use Side and Plan. Switch to Clay to see the surface without colour and Markers to inspect the reconstructed points. Body evidence links the panel references to Porsche's catalogue. Play scrubs through the original 445 samples. Compare cases explores all 6,561 scenarios. The [RTX 4080 results](../../993-turbo-20261226/gpu993/README.md) are unchanged. The simulation still assumes drag area. The new body has no effect on those calculations.

## What the sources establish

- [PorscheFanatics on the Mac](../../993-turbo-20261226/body/pf.md) supplied 12,879 rows covering all 993 variants, including 6,013 distinct part references. Twelve exterior entries (`pf.csv`) matched the reviewed Porsche PET rows by number, figure and position. They include shell 993 500 900 00 and spoiler 993 512 511 00. The site transcribes the same catalogue. Panel identity gives no 3D point coordinates. No measured 993 Turbo shell was located there.
- [PDF review](../../993-turbo-20261226/body/pdf/README.md) covers 230 distinct readable files and 7,480 pages, including non-factory material. It used text search, OCR on 962 pages and selective visual review. OCR may miss details. Verified values (`pdf/verified-data.json`) distinguish the weight conditions for dimensions and ground clearance. The Carrera 4S shares the four headline dimensions. The available workshop volume lacks the required body repair sections. A targeted Drive search yielded no additional shell.
- [Web and Swiss records](../../993-turbo-20261226/body/web-systems.md) extend the [20-system register](systems.json), including spoiler variants, underbody treatment, all-wheel drive, service settings and a road-test comparison. The engine register (`../job/twins/m64-engine-system/bom/m64-bom-v1.json`) stays in its original frame. Its installed position, mounts and interfaces require measurements.

## Geometry and checks

The origin is on the ground below the front axle centre. X points forward, Y left and Z up. PLY and OpenUSD use millimetres. GLB uses metres and (X, Z, −Y). In OpenUSD use the camera `/Drive/Car/Follow`, the surface `/Drive/Car/PhotoEstimate` and the guide `/Drive/Car/PhotoObservations`. Wheels in the replay and OpenUSD are schematic. GLB contains the exterior alone.

[Image observations](../../993-turbo-20261226/body/observations.json) and [grille picks](../../993-turbo-20261226/body/grille.csv) come from three left-side views. [Camera fitting](../../993-turbo-20261226/body/fit.py) uses the 2,272 mm wheelbase and 1,411/1,504 mm tracks, with assumed 305 mm hub height, 244 mm rim lip radius, 9 mm lip allowance and 91 mm cap offset. The joint fit estimates focal length and radial distortion. Triangulation gives 20 body landmarks (`landmarks.csv`). Other features (`features.csv`) include 13 symmetry-based estimates and 28 deck shadow centres. These shadows cannot establish the open area of the grille.

[Reconstruction](reconstruct.py) intersects silhouette cones on a 12 mm grid. The raw silhouette volume (`silhouette-mm.ply`) failed the size check at 2,200 mm wide and extends 117 mm below ground. Retain it for diagnosis only. The review mesh uses interpolated transverse, bonnet and deck constraints, a mirrored right side, approximate wheel arches and an arbitrary bottom closure. The 339,396 triangles describe the interpolation density. Slate areas and seams reflect missing or ambiguous photo coverage.

| Dimension in mm | Published | Review mesh | Interpretation |
|---|---:|---:|---|
| Length | 4,245 | 4,215.3 | 29.7 short |
| Width | 1,795 | 1,794.8 | Width limit imposed |
| Roof Z | 1,285 | 1,259.5 | 25.5 low |
| Front overhang | 923 | 923.0 | Limit imposed |
| Rear overhang | 1,050 | 1,020.3 | 29.7 short |

Quality record (`quality.json`) separates the raw volume from `review_mesh`. Five points excluded from camera fitting were triangulated from the side and rear views. Their front-view errors range from 2.58 to 19.09 pixels. Nearest triangle distances (`surface-check.csv`) across 20 body landmarks have a median of 15.79 mm and a maximum of 67.72 mm at the lower rear corner of the door. The mirror tip is separately flagged as omitted. Seven held-out deck shadow centres lie within 4.01 mm of the model. All these checks reuse the same photographs. **Physical accuracy remains unknown.**

Changing only the assumed rim radius to 239 and 249 mm and refitting moved the 20 landmarks by medians of 12.84 and 12.96 mm respectively. Maximum shifts were 24.52 and 26.59 mm. This sensitivity test covers one assumption and supplies no tolerance bound.

## What a measured twin still needs

1. Obtain an exact-variant survey with units, scale checks and usage rights. [Wolfe Classics](https://www.wolfeclassics.com/shop/p/1996-porsche-911-turbo-3d-scan) lists a 1996 Turbo scan. Its calibration, roof coverage and permissions need checking. No purchase was made.
2. Record load, ride height, wheel centres and independent check distances on the target car. Measure both sides, roof, mirrors, spoiler, underside, wheel wells, ducts and exhaust. Register rigidly to the axle frame and report deviations on unused sections. Keep holes and inferred surfaces identified.
3. Survey the chassis attachments, engine pose and interior. Verify boundaries and flow openings before CFD. Correlate the vehicle model against measured mass, coastdown and synchronised speed, rpm, boost and gear traces. Do not use this surface for tooling, fitment, loads or airflow predictions.

## Attribution and reproduction

Valder137 photographed the 1997 Porsche 911 Turbo 3.6 at the Porsche Museum on 9 June 2013. The original [side](https://commons.wikimedia.org/wiki/File:Porsche_911_1997_Turbo_3.6_LSide_PorscheM_9June2013_%2815012266682%29.jpg), [front-left](https://commons.wikimedia.org/wiki/File:Porsche_911_1997_Turbo_3.6_LSideFront_PorscheM_9June2013_%2814826107677%29.jpg) and [rear-left](https://commons.wikimedia.org/wiki/File:Porsche_911_1997_Turbo_3.6_LSideRear_PorscheM_9June2013_%2814989643726%29.jpg) photographs are included unchanged under [CC BY 2.0](https://creativecommons.org/licenses/by/2.0/). Adaptations include marked image coordinates, inferred geometry, mirrored regions and projected vertex colours. Preserve this credit with the derivatives. Keep the archive private as the inventory includes local paths and the project includes catalogue data.

Extract the full archive and work from its `body` folder in a disposable copy. Verify before rebuilding. The commands below use the cached packages on this Mac and the installed USD checker.

```sh
shasum -a 256 -c SHA256SUMS
(cd ../gpu993 && shasum -a 256 -c SHA256SUMS)
export OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
uv run --offline --no-project --with numpy --with scipy --with pillow --with trimesh --with usd-core --with scikit-image python -B reconstruct.py
uv run --offline --no-project --with numpy --with scipy --with pillow --with trimesh --with usd-core --with scikit-image python -B assemble.py
usdchecker 993-Turbo.usdc
uv run --offline --no-project --with numpy --with scipy --with pillow --with trimesh --with usd-core --with scikit-image python -B check.py
```

The optional [catalogue check](../../993-turbo-20261226/body/pf.py) requires the local PorscheFanatics checkout. The archived CSVs are sufficient for the replay. To reproduce the sensitivity test with the same Python environment, run the following from this directory.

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
