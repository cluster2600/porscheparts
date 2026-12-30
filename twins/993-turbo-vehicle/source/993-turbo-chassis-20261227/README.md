# 993 Turbo · Chassis references

27 December 2026 · Private Mac build · Open the viewer (`index.html`) · Original drive model (`../993-turbo-20261226/body/993-Turbo-3D.html`) · Underbody comparison (`../993-turbo-20261227/index.html`)

**Keep three references separate.** The 993 Carrera drawing constrains pair spacings. The 964 C2 scan preserves visible exterior surfaces. The Turbo parts catalogue identifies equipment for the G64.51 reference configuration. No common survey ties the three together. The two previous builds remain intact.

## Drawing frame

Editable 2D drawing (`993-drawing.dxf`) · Drawing positions (`drawing-stations.csv`) · Preview (`Plan.png`) · Input hashes and numerical checks (`review.json`)

The local body network (`../../twins/964-chassis/993-body-network-20261104/analysis.json`) contains 40 scalar observations from the [993 workshop preview](https://www.scribd.com/document/739228021/Porsche-993-Body-Dimensions-Small). The earlier review transcribed printed numbers and arrows. The original factory revision and Turbo applicability remain unconfirmed. No pixel distances were scaled.

The CAD horizontal coordinate s increases rearward from drawing zero. Transverse values use ± half the printed span. This assumes symmetric pairs sharing a centreline and a longitudinal position. No left or right assignment follows. The DXF plane has no physical elevation. Short crosses are graphical markers. None of these points locates a functional mounting axis. The six directly chained positions use P1, P3, P5, P13, P14 and P17. The other five use the following construction.

For each opposite-side diagonal, use the bracketed horizontal length H and pair spans A and B. The longitudinal distance is √(H² − ((A+B)/2)²). A direct 3D diagonal would mix in unknown height differences.

| Step | Horizontal diagonal and spans in mm | Resulting s in mm | Propagated interval |
|---|---|---:|---:|
| P13 → P22 | T · 1344 with 935 and 640 | 3042.12 | 3029.51–3054.72 |
| P22 → P12 | R · 1414 with 640 and 278 | 1704.69 | 1688.91–1720.46 |
| P22 → P19 | P · 1654 with 640 and 1236 | 1679.81 | 1663.56–1696.06 |
| P19 → P18 | Subtract 1245 | 434.81 | 416.56–453.06 |
| P18 → P20 | Add 1328 | 1762.81 | 1742.56–1783.06 |

The calculation evaluates 131,072 endpoint combinations of 17 printed limits. Each shared dimension takes the same value throughout each evaluation. These are ranges from the selected chains, with no statistical confidence or vehicle tolerance implied. P3's 215 mm dimension has no printed tolerance. Its interval stays empty.

- **Closure.** P3 → P18 → P19 → P22 gives 3046.54 mm at nominal dimensions. The rear chain gives 3042.12 mm. A horizontal N of 1192.585 mm would close that loop within the printed 1195 ± 3 mm. This is a consistency example. The nominal data remain unchanged.
- **Disputed R.** The reviewed floor record (`../../catalog/measurements/MEAS-MANUAL-993-FLOOR-CONTROL-20261104.json`) identifies P12–P22. The [technical booklet's online transcription](https://www.scribd.com/document/739228027/Technical-993-Technical-Specification-Booklet) repeats P19–P22 for both P and R. Their horizontal lengths differ by 240 mm, well beyond the combined 6 mm printed allowances. The cause is unknown. The red P12 layer uses the reviewed reading only. It gives 248.31 mm between P12 and P13 along the drawing, with a conditional range of 240.54–256.09 mm. Verify the arrow on the original sheet before adopting P12.
- **Rear subframe.** The 590.6 mm longitudinal separation and 935 and 973 mm spans imply a 1122.018 mm horizontal diagonal. The table gives 1122 ± 3 mm. This confirms an internal drawing relation only.
- **Unassigned P23.** With P19 and P20 behind P18 as drawn, P20 to P22 requires at least 1270.97 mm longitudinally. U allows at most 1042 mm in the entire horizontal plane. This excludes substituting P20 for P23 under those assumptions. P23 and the unresolved P7 span remain unset.

## Donor centre strip

Quick Look (`964-exterior.usdz`) · OpenUSD (`964-exterior.usdc`) · Section viewer preview (`Strip.png`) · Grid (`centre-grid.csv`) · All intersections (`centre-hits.csv`)

The pose record (`../../twins/964-chassis/derived/scan-recalage-20260925.json`) and inspection windows (`../../twins/964-chassis/dimensional-correction-20261106/scan-floor-audit.json`) bind the original 964 OBJ and two cached arrays. The owner identified a Carrera 2. The provisional X axis points forward from the tyre-derived front axle, Y left and Z up. Millimetres are the working scale. This origin has no verified relationship to the 993 drawing.

The centre window retains all triangles wholly inside X −1650 to −500, Y −150 to 150 and Z 0 to 900 mm. It contains 157,129 faces in five connected regions. The two lateral inspection patches retain 142,794 faces. Centre indices (`CentreExterior-faces.npy`) and floor indices (`FloorSamples-faces.npy`) map each USD triangle back to its zero-based OBJ face index. The exporter verified every triangle after reading the USD back. No gap was filled or surface thickened.

The 45 cuts from X −1625 to −525 mm sample Y −140 to 140 mm in 5 mm steps. The map colours the number of intersections on each vertical ray. Its X and Y pitches differ. A separate barycentric calculation verified all 2,579 intersections, including face IDs and heights, within 0.000001 mm numerical agreement. Of 2,565 probes, 2,411 hit once, 67 hit several times and 87 missed. Missing or multiple readings have blank single-height fields.

Between X −1400 and −700 mm, 1,641 single readings can be compared with the previously fitted plane through the flanking patches. Their vertical differences have 5th, median and 95th percentiles of −1.95, +0.14 and +7.41 mm. The centre cover can obscure the tunnel. These numbers describe observed relief only. They give no tunnel section, tube clearance, ride height or thickness.

## Turbo-specific catalogue

Part register (`turbo-parts.csv`) · [Reference configuration](../993-turbo-20261226/job/profile.json) · PorscheFanatics snapshot (`../993-turbo-20261226/body/pf-all.csv`)

The local Porsche PET Kat 017 (local source) identifies the Turbo G64.51. PDF pages count from the cover. All 24 plate entries were checked by item and number. Twenty-two match the PorscheFanatics key of part, plate and position. Only two site entries explicitly link the Turbo. The catalogue also lists alternatives, so these entries cannot serve as an installed bill of materials.

- **Driveline.** Plates 303-03 and 305-15, pages 174 and 193, give matching 31:9 rear and front final drives for the G64.51 and the Turbo Z64.20 from model year 1996. The front revisions remain alternatives. The earlier drive model's rear ratio agrees. No torque distribution or viscous coupling curve was inferred.
- **Centre tube.** Plate 301-10, page 155, and the [Porsche Poitiers parts listing](https://www.boutiqueporschepoitiers.fr/pieces/911-classic/993/1994/301-010/) identify 964 421 012 24 and 964 421 012 AX. The listings establish neither length nor flange coordinates. Plate 307-00, page 195, identifies brackets 993 375 023 00 and 993 375 313 01. The separate G50 group was excluded.
- **Suspension.** Pages 244 and 271 give 22 mm front and 21 mm rear Turbo stabilisers. Plate 501-00, page 268, lists 993 331 131 05 for Turbo in both positions 8 and 9 alongside the 06 revision from 1996. The selected fastener size does not locate its axis. No suspension kinematics or stiffness was calculated.

## What would resolve the geometry

The most useful new inputs are an authenticated Turbo repair-control drawing and a same-car survey. Tie the axle and body datums together, distinguish the outer cover from the exposed tunnel, record tube end faces and axes, and survey the transmission bracket and four rear subframe seats. Record variant, load, wheel and tyre setup, ride heights and measurement uncertainty. Until then, the drawing and donor window stay separate from the simulation.

## Reproduction

The viewer works offline. Rebuild in a fresh sibling folder containing [chassis.py](chassis.py) and [viewer.html.in](viewer.html.in). Keep the previous two dated folders in place. The original 964 data and cached arrays must be available on the attached drive. The local PET, Poppler, USD tools and cached Python packages are required.

```sh
umask 077
uv run --offline --no-project --with numpy --with usd-core --with ezdxf python -B chassis.py
usdchecker 964-exterior.usdc
usdzip 964-exterior.usdz 964-exterior.usdc
usdchecker --arkit 964-exterior.usdz
```

Private study only. Redistribution rights for the donor data remain unresolved. No engineering release, fit check, clearance sign-off or CFD admission follows from this work.
