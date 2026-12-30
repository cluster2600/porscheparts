# 993 Turbo underbody comparison

Private Mac study · 27 December 2026 · Interactive sections (`index.html`) · Mac Quick Look (`993-964-Comparison.usdz`) · OpenUSD (`Comparison.usdc`) · Original twin (`../993-turbo-20261226/body/993-Turbo-3D.html`)

**Keep the Turbo underside provisional.** At 138 locations the visible 964 surface is 66.5–103.2 mm above the artificial bottom of the 993 photo model in their current frames. The median is 83.0 mm. Applying this offset to the Turbo would import an unknown combination of donor shape, tyre position, ride height, pitch, roll and photographic assumptions. The drive model and both source meshes remain unchanged.

## Inspect the geometry

Select **Floor** to enlarge the two amber strips. Select either axle to return to the full section. Click the scan or use the slider to move the cutting plane. The table under the plot gives the heights for each probe. In OpenUSD, hide either mesh under `/Comparison` to inspect the other. `Donor964_OpenScan/FloorCandidates` identifies the two patches by face index.

| Evidence | Scope |
|---|---|
| 964 scan pose (`../../twins/964-chassis/derived/scan-recalage-20260925.json`) | Owner-reported 964 Carrera 2 widebody underside. 2,400,031 vertices, 4,684,929 triangles, 118,411 boundary edges. Wheels and possible lift hardware retained. Model year and gearbox unknown. |
| [993 photo estimate](../993-turbo-20261226/body/README.md) | A museum Turbo body estimated from photographs. The smooth lower closure is a modelling choice. The shape of the underside was invisible. The median gap for the 13 body landmarks outside the correction fit rose from 12.86 to 17.64 mm in the previous build. |
| Frame sensitivity (`../../twins/964-chassis/README.md`) | In the scan replay the wheelbase fit was 2,277.9 mm, ranging from 2,270.4 to 2,278.8 mm with different tyre assumptions. Ground estimates scattered by 55.1 mm. The [Turbo handbook](../993-turbo-20261226/body/pdf/README.md) gives 2,272 mm wheelbase. |
| Drawing comparison (`manual-spans.csv`) | The 40 scalar observations (`../../twins/964-chassis/993-body-network-20261104/analysis.json`) supply 18 lateral spans. Of those, 13 agree in value and printed tolerance. P3, P15 and P17 differ. The rear subframe references P13 and P14 have no 964 counterpart in this review. |

Both frames use X forward, Y left, Z up with the origin nominally below the front axle. The 964 coordinates retain the original tyre-based pose and assumed millimetre scale. No wheelbase scaling, panel fitting, vertical offset, mirroring or gap filling was applied. The view from below uses 2.5 mm pixels and small point footprints for display only. The perspective of the section is from the front. The 993 Carrera drawing zero has no verified link to either axle. The comparison manual covers the 964 Carrera 4. Matching spans do not locate axes or mating faces on the donor or the Turbo.

## Reproducible measurements

1. Input digests and results (`comparison.json`) bind the raw OBJ, the two vehicle-frame arrays, existing 993 cuts (`../993-turbo-20261226/body/sections.csv`), parts records and drawings. The saved array hashes match the earlier replay. The crop audit (`../../twins/964-chassis/dimensional-correction-20261106/scan-floor-audit.json`) matches all 142,794 selected triangle IDs in order. The two windows require all vertices to lie in X −1400 to −700 mm, Y −450 to −200 or 200 to 450 mm and Z 0 to 900 mm.
2. 86 stations (`stations.csv`) span X −3250 to +900 mm, with the additional rear axle and midpoint cuts. 200,273 scan segments (`scan-segments.csv`) retain zero-based source face indices. Each segment comes from one triangle using a half-open edge rule. Gaps remain open. The central strip and outer sills stay outside the comparison patches.
3. 140 vertical probes (`floor-probes.csv`) sample the 14 interior stations including −1136 mm, at Y ±225, ±275, ±325, ±375 and ±425 mm. ΔZ is single-hit donor Z minus the lowest 993 model intersection. An independent barycentric ray check on both triangle arrays reproduced all hit counts and single-hit donor face IDs. The maximum difference between the PLY and CSV-based photo heights was below 0.0005 mm. This tests computation only.
4. Two probes had three hits each. At (−1150, −225) mm, faces 1255654, 1255655 and 1257083 give Z 266.352, 265.533 and 269.912 mm. At (−1136, −225) mm, faces 1247041, 1248485 and 1248486 give 266.336, 268.483 and 268.117 mm. Both readings are blank in the difference column.
5. A descriptive least-squares plane through the 138 differences gives ΔZ ≈ 83.30 + 0.03106 (X + 1050) + 0.01380 Y in mm. Residual RMS is 2.45 mm. This describes local relief after removing the linear trend and gives no tolerance or registration accuracy. The geometry uses the original coordinates.

## Service part evidence

The PorscheFanatics rows (`pet-rows.csv`) index two references in two editions. Their page fields follow those transcriptions. The following PDF pages count from the cover.

| Component | 964 Kat 013 review (`../../twins/964-chassis/monocoque/component-review-20261029/README.md`) | 993 Kat 017 English and German, 24 July 2017 |
|---|---|---|
| Floor 993 501 501 00 | Plate 801-10, item 1, pp. 391–392. Also lists 964 501 501 02. | Plate 801-20, item 1, pp. 352–353 |
| Centre cover 993 504 043 00 | Plate 801-45, item 8, pp. 421–422 | Plate 801-70, item 7, pp. 374–375 |

Both 993 entries have no printed variant restriction. The same 801-20 plate marks Turbo / M491/495 gussets 993 502 177 01 and 178 01 at item 10, and sills 993 503 961 01 and 962 01 at item 11. The centre cover may hide the tunnel. Installed part identity, the inner floor skin and attachment geometry remain unknown.

Local PET files under research missions (local source) were checked in English (`11-en-data/assets/pet-993-en.pdf`, SHA-256 prefix `b67cf3586f9a92be`) and German (`01-de-oem/assets/993-pet-de.pdf`, `e83c176f5866dcba`). The 964 comparison uses the existing review of Kat 013 (`a9afc3bde88a6d51`).

## Next measurement

The most useful missing evidence is an axle-referenced survey of the actual 993 Turbo. Record tyre sizes and pressures, load, level ground, hub heights, a scale reference and ride height. Survey both ribbed floor regions, the central cover perimeter and the front and rear mounting references in the same frame. Establish which panel is exposed at each location. The tunnel interior requires a separate view. Keep the current model out of clearance, airflow, strength and fit decisions.

## Rebuild and check

The viewer and both 3D files open locally without the external drive. Rebuilding requires the original checkout, the December 26 inputs and the private archive specified by `TWIN_964_SCAN` and `TWIN_964_REVIEW`. Run from this folder on the Mac in a fresh dated sibling copy to preserve this result. Copy `build.py` and `viewer.html.in` into that sibling first.

```sh
umask 077
uv run --offline --no-project --with numpy --with scipy --with pillow --with trimesh --with usd-core python -B build.py
usdchecker Comparison.usdc
usdzip 993-964-Comparison.usdz Comparison.usdc
usdchecker --arkit 993-964-Comparison.usdz
```

The build checks both USD meshes against their input arrays and verifies the floor subset. The private data and derivatives stay off Git and public services. Redistribution rights remain unresolved.
