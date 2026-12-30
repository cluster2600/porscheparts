# M64/60 · air cleaner, intake couplers and throttle fittings

[Display source](hoses.py) · Local Porsche PET, 24 July 2017 (local source) · Catalogue index (`pet.csv`)

The stationary `Hoses` group includes the trial clutch vent neck. Quantities count catalogue components. The ribs, collars and bosses are visual details within each group. The lower cross duct belongs to the throttle housing and adds no separate part to the count.

| PET plate | PDF drawing / list | Item | Porsche number | Qty | Mesh |
|---|---|---|---|---:|---|
| 106-00 | 85 / 86 | (7) | 993 110 118 50 | 1 | CleanerElbow |
| 106-00 | 85 / 86 | 11 | 999 782 043 90 | 1 | CleanerFlex |
| 302-01 | 159 / 160–161 | 23, 25 | 993 116 061 00 interface | Trial stub | ClutchVent |
| 107-10 | 91 / 92 | 3 | 993 110 685 51 | 2 | UpperCouplers |
| 107-10 | 91 / 92 | 6 | 993 110 686 51 | 2 | LowerCouplers |
| 107-10 | 91 / 92 | 9 | 993 110 687 51 | 6 | RunnerCouplers |
| 107-15 | 100 / 101 | 1 | 993 110 026 54 | Part of housing | LowerCrossDuct |
| 107-15 | 100 / 101 | 26 | 993 605 242 00 | 1 | BleederValve |
| 107-15 | 100 / 102 | 45 | 993 110 138 50 | 1 | OilSeparator |
| 107-15 | 100 / 102 | 46 | 993 110 139 50 | 1 | SeparatorBracket |
| 107-20 | 103 / 104 | 4 | 993 110 368 51 | 1 | MeterSleeve |
| 107-20 | 103 / 104 | 5 | 999 512 539 00 or 01 | 2 | MeterBands |
| 107-20 | 103 / 104 | 17 | 993 110 693 52 | 2 | BranchSleeves |
| 107-20 | 103 / 104 | 16 | 999 512 317 00 | 4 | BranchBands |
| 107-20 | 103 / 104 | 19 | 993 110 397 50 or 51 | 2 | CompressorSleeves |
| 107-20 | 103 / 104 | 20 | 999 512 349 02 or 01 | 4 | CompressorBands |

PET explicitly marks the 106-00 entries Turbo and the 107-10 sleeves M64.60. The 107-15 entries appear under the Turbo throttle body heading. That heading supports their inclusion even though the individual model cells are blank.

## Which dimensions carry evidence

The Turbo hose on page 86 is listed as **41 × 46 × 300 mm**. The model interprets those figures as bore, outer crest diameter and nominal centreline length. Two equal straight legs and a semicircle give a 300 mm analytical centreline before tessellation. The bend radius, rib pitch and orientation are illustrative. [FVD’s Turbo flex hose listing](https://www.fvd.net/en-us/shop/flex-hose-993-tt-for-air-filter-99978204390~p253418) corroborates the size and associates it with the Turbo elbow. Its recommendation includes pipe 993 110 020 02, which [Porsche’s model list](https://www.boutiqueporschetoulon.fr/pieces/911-classic/993/1997/106-000/) and local PET page 86 assign to Carrera. That pipe and its clamps are omitted. The elbow enters the right air cleaner. The other end now reaches an estimated vent stub near the transmission. [PET 302-01](https://files.porsche.com/f/332100/f97ce31af4/kat017-e-911-98-katalog.pdf#page=159) and [G64.51 housing photos](https://msroadrace.com/Porsche-993-TURBO-Transmission-Bell-Housing-G6451-96430101055) identify the bellhousing family. A [manual 993 field report](https://993servicerepair.blogspot.com/2020/02/an-interesting-intake-fix-rerouting.html) suggests an airbox to clutch vent connection. The Turbo-specific joint, route and destination are provisional. The secondary air pump has its own route on plate 108-07.

Page 91 shows two mouths on the inboard face of the intake distributor. Page 92 assigns two sleeves each to items 3 and 6 on M64.60. The Turbo throttle housing on page 100 shows corresponding upper and lower necks on both sides. Together they support a second exterior bridge between the smaller sleeves. The central flattening makes room for existing control lines in the scene. Its section, internal continuity, relationship to the upper passage and any internal flap remain unresolved. Six small sleeves sit on the individual runners. Their diameters, ring profiles and placement illustrate relative size and grouping only.

## Turbocharger inlet sleeves

Plate 107-20 shows **five sleeves and ten clamps**. From the air meter towards the compressors, item 4 joins the meter to the common intake, the two item 17 sleeves connect its branches to ducts 18 and 21, and item 19 sits at the far end of each duct. The two catalogue rows for item 19 are alternatives. The display leaves the revision open. These sleeves follow the existing fresh-air paths ahead of the compressors, separate from the charge-air hoses on 107-45.

Page 104 lists clamp ranges of 90–110, 60–80 and 50–70 mm for items 5, 16 and 20 respectively, each with a 9 mm band. Each sleeve has a band at each end. The display uses that width and diameters within the listed ranges. The seats, overlaps, rubber thickness, clamp thickness and installation positions are assumed. The screw housings and clamp tension remain unresolved.

The bleeder valve appears between hose sections 42 and 31 in the [purge circuit](intake_details.md). The engine export includes these estimated paths. The vehicle-side end remains open. The small oil separator is a fitting at the throttle with a separate adjacent bracket. Its seal and port details remain unresolved. These placements add no calibrated flow, leak rate, pump demand or oil separation efficiency.

The current checks (`checks.txt`) compare sampled hose axes and display diameters. The earlier static surface check predates the revised intake and cannot establish clearance in the current assembly.
