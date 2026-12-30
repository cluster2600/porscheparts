# 993 Turbo · M64/60 engine and G64.51 drive

Private Mac study · Swiss 1PF316 · standard twin turbo · 18-inch reference · 29 December 2026

Open the interactive engine (`index.html`) · Animated USDZ (`M64.usdz`) · Editable USD stage (`M64.usdc`) · Preview (`Preview.png`) · Model (`model.json`)

Select a cylinder, then **Firing TDC** or **Valve overlap**. Both positions put the same piston at the top, one revolution apart. Drag the crank slider through 720° to compare all six cylinders. Use **Half barrels** to expose the swept path, **Isolate** to follow one rod and **Show ink** to check the fitted curve. The viewer runs offline. The USDZ plays two turns over eight seconds. Interactive playback follows the rpm control at 1/180 speed.

## What the simulation says

| Engine speed | Brake torque | Brake power | Basis |
|---|---:|---:|---|
| 2,500 rpm | 450.0 N·m | 117.8 kW | Porsche torque reference |
| 4,000 rpm | 536.6 N·m | 224.8 kW | Reconstructed full load |
| 4,500 rpm | 540.0 N·m | 254.5 kW | Handbook peak torque |
| 5,750 rpm | 498.2 N·m | 300.0 kW | Handbook peak power |
| 6,720 rpm | — | — | Permissible speed. Mean piston speed is 17.11 m/s |

Full-load table (`full_load.csv`) · [Handbook traces](../993-turbo-intake-20261230/raw.csv) · Crank-angle data (`cycle.csv`) · Drive comparison (`drive_compare.csv`)

The 39.828–255 km/h simulation gives **28.776 s over 1,480.75 m**. The archived GPU case (`../993-turbo-20261226/gpu993/993-Turbo.html`) took **29.212 s over 1,505.01 m**. A Mac CPU replay first matched gear, rpm, speed, time and distance at all 445 archived samples within 1e−8 in the native units. Only the full-load curve changed for the second run. First gear remains grip-limited. The 0.435 s difference measures curve sensitivity. It cannot establish the acceleration of a particular car.

Both runs start in first at 4,500 rpm. The [vehicle profile](../993-turbo-20261226/job/profile.json) supplies the six tooth pairs and 31/9 rear final drive. Case 3280 inputs (`../993-turbo-20261226/gpu993/inputs.json`) include 1,670 kg, 6% effective rotational mass, 1.94 m circumference, 85% efficiency, friction coefficient 0.90, rolling coefficient 0.014, drag area 0.66 m² and air density 1.225 kg/m³. The model coasts for 0.25 s on each shift at 6,250 rpm. It assumes immediate full torque recovery. The endpoint is a simulation cutoff. Kinematic road speed in the viewer assumes no slip.

## Published specifications and calculation

- The Porsche handbook, WKD 993 030 96 (local source) gives the Turbo specifications on PDF page 124, driveline on 125 and graph on 134. The 100 mm bore, 76.4 mm stroke and compression ratio of eight give 3,600.265 cm³ total swept volume and an equivalent 85.721 cm³ clearance per cylinder. The calculation uses the ratio, independently of the illustrated crown shape.
- [Porsche Klassik on the 993 Turbo](https://newsroom.porsche.com/en_AU/2020/history/porsche-klassik-magazine-911-turbo-technology-22533.html) supplies 450 N·m at 2,500 rpm and identifies two equal KKK K16s. Its rounded 6,800 rpm account does not replace the handbook's permissible 6,720 rpm. [Porsche's technical history](https://newsroom.porsche.com/en/products/porsche-911-innovations-production-anniversary-13743.html) corroborates the 300 kW and 540 N·m ratings.
- The [plot extractor](../993-turbo-intake-20261230/trace_curve.py) uses local grid coordinates to compensate for skew. It measures the centres of thick strokes at 42 speeds. The lines merge near 3,750 rpm. At 5,750 rpm the drawn 481.9 N·m implies about 290.2 kW, while the power trace reads 297.8 kW and the rated value is 300 kW. The table keeps those observations separate. The printed precision of a digitised point is no guarantee of its accuracy.
- [Engine calculations](../993-turbo-intake-20261230/engine.py) correct the torque trace by −6.6 N·m at 2,500 rpm and +4.2 N·m at 4,500 rpm. Corrections taper linearly to zero at 2,000 and 3,500 rpm. Above peak torque the fit uses power readings at 5,000, 5,250 and 5,500 rpm converted to torque, then the rated 300 kW. Piecewise Hermite interpolation sets zero torque slope at 4,500 and zero power slope at 5,750. Above that point it interpolates the power readings to 6,250 rpm. Torque and power obey P[kW] = 2πnT/60,000 everywhere. The viewer linearly interpolates the 25 rpm table. The drive solver evaluates the continuous curve. Outputs outside 1,100–6,250 rpm remain unavailable.
- Brake mean effective pressure is 4πT divided by total displacement in SI units. Mean brake work per cylinder per cycle is 4πT/6. Neither quantity identifies instantaneous cylinder pressure or combustion torque.

## Crankshaft, rods and timing

The local origin is at the midpoint of the six crankpin stations. X points toward the flywheel, Y to vehicle left and Z up. Positive crank rotation is clockwise from the pulley. Firing TDC for cylinder 1 is 0°. Subsequent firing TDCs are 120° apart in the sequence **1–6–2–4–3–5**. The [service illustration](https://charm.li/images/IMP61Q313/euro425/440367190/) and workshop manual (local source) pages 132 and 170 support the numbering and bank pairing. The [rear-view discussion](https://forums.pelicanparts.com/porsche-911-technical-forum/804449-confused-about-cylinder-numbering-staggering.html) and [993 timing procedure discussion](https://rennlist.com/forums/993-forum/609220-cam-timing.html) inform the estimated axial order and direction.

The [Turbo service timing table](https://workshop-manuals.com/porsche/911_turbo_awd/f6-3600cc_3.6l_sohc_twin_turbo/engine_cooling_and_exhaust/engine/camshaft_lifters_and_push_rods/camshaft_engine/component_information/specifications/camshaft_timing/) gives valve events at 1 mm lift with zero test lash. Relative to each firing TDC, exhaust spans 124–365° and intake spans 348–603°. The 17° overlap straddles exchange TDC. Intervals include their opening and exclude their closing boundary. The stroke labels describe the four geometric strokes. The threshold windows describe the valves separately. Peak lift, installed cam revision and the full lift law remain unknown.

The wrist radius is r cos θ + √(L² − r² sin² θ) with r = 38.2 mm and L = 127 mm. Derivatives in the cycle CSV are positive inward and expressed per radian. Multiply by angular speed or its square for velocity or acceleration at constant rpm. Every rod end follows the corresponding crankpin or wrist axis.

| Geometry used for display | Evidence and qualification |
|---|---|
| 118 mm pitch, 59 mm stagger, stations 4–1–5–2–6–3 | [AT Power 964/993 assembly drawing](https://www.bat-motorsport.de/media/pdf/99/c8/02/102-102-00287uWbwZfBsQ65xS.pdf), sheet 2. Intake spacing is a family proxy for the cylinder layout. |
| Rod centres 127 mm, bores 58.01 and 23.01 mm | [Pauter 993-230-580-1270F](https://pauter.com/shop/rods/porsche/porsche-993-993-turbo-rods/). Replacement dimensions. Zero pin offset is an assumption. |
| 23 × 54 mm pin, 31.8 mm compression height, 9.5 mm dome and 63.3 mm total length | [MAHLE 5043690, entry 51, PDF p. 1334](https://www.mahle-aftermarket.com/media/homepage/facelift/media-center/product-catalogs/mahle_piston_cylinders_assemblies_2025.pdf#page=1334) and local datum review (`../../docs/research/m64-dimensions-deep-20261024/README.md`). The display counts the dome in the total length and assumes zero deck clearance for the compression-height datum. |
| 107 mm register, 115 mm collar, 77.27 mm shoulder datum and 114.5 mm length | Same replacement cylinder. Fins, cut surfaces, ring section, crown contour, webs, shell thickness and axial ends are illustrative. |
| Main journals 59.98 mm, small end journal 30.99 mm, crankpins 54.98 mm | Values within family normal ranges from the Carrera/RS booklet (`../993-turbo-estimates-20261229/review/booklet.pdf`), PDF p. 27. Web width 9.4 mm follows [Porsche 993 Carrera service information](https://data.club911.net/divers/964tech/964doc.pdf#page=57). No individual shaft measured. |

## Charge air and validation limits

The handbook on PDF page 48 describes about 0.7 bar gauge at full throttle near 4,000 rpm in fourth or fifth. Porsche also reports 0.8 bar in its design history. The [1995 press material](https://www.no-speedlimit.it/Porsche_Werkfoto_1995_DE_993_Turbo.html) describes separate compressor and cooler paths converging before the throttle. These references cannot define a boost-control map.

At the handbook point, assuming 1.013 bar ambient, 40 °C manifold air, equal flow split, and ideal air with R = 287.05 J/(kg·K), the per-compressor estimate is density × swept volume × rpm × volumetric efficiency / 240. Assumed efficiencies of 80%, 90% and 100% give **91.5, 102.9 and 114.3 g/s per turbo**. This sensitivity calculation does not drive the brake torque fit.

The engine evidence register (`../../twins/m64-engine-system/README.md`) and 57-line parts list (`../../twins/m64-engine-system/bom/m64-bom-v1.json`) retain their existing status. No vehicle scan locates the internal rotating parts in a measured engine frame. Installed transform, both turbo interfaces, head and cylinder datums and fan clearance remain unresolved. This study supports motion and load comparisons only. It cannot establish fit, collision clearance, balance, thermal behaviour or component strength.

For the next calibration, the highest-value data would be synchronised rpm, crank torque, manifold absolute pressure, ambient pressure, air mass and post-cooler temperature from the same stock M64/60. For installed geometry the first requirement is a common crank-axis, flywheel-plane and mount survey.

## Reproduce

Use a private sibling directory alongside these vehicle (`../993-turbo-20261226/body/993-Turbo-3D.html`) and suspension (`../993-turbo-damper-20261229/index.html`) snapshots. Copy the scripts, viewer.in and README.md. The Mac has Python, NumPy, SciPy, Pillow, trimesh, usd-core, Playwright, pdftoppm, usdzip and usdchecker. The extractor verifies the local handbook hash. Build files are written in the working directory.

```sh
umask 077
python -B trace_curve.py > raw.csv
python -B build.py
python -B verify.py
usdchecker M64.usdz
python -B browser_check.py
```

Calculation checks (`verification.txt`) · Offline browser checks (`browser_checks.txt`) · SHA-256 manifest (`SHA256SUMS`). The browser script uses the installed Mac browser builds. All earlier releases are preserved.
