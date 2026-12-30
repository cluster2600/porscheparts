# Vehicle evidence · 25 December 2026

Selected profile **CH 1PF316**, approved 27 November 1996. This choice narrows the 1995–98 programme to one documented road configuration. It identifies no particular car. All numbers below are documentary or explicitly derived. Hashes identify representations checked during preparation. The raw documents stay off the workstation.

## Sources checked

| ID | Edition and locator | Use |
|---|---|---|
| FR | Owner’s manual (local source), Porsche WKD 993 030 96, 6/95, PDF p.3 imprint, pp.124–125, 129, 131–132 read in the rendered Turbo columns | Engine, transmission, wheel options, vehicle at DIN kerb, separate gross-load conditions |
| CH | [ASTRA original directory](https://opendata.astra.admin.ch/ivzod/2000-Typengenehmigungen_TG_TARGA/2200-Basisdaten_TG_ab_1995/), TG-Automobil.txt dated 30 July 2026, line 76,007 including header, 1PF316. [Readable mirror](https://www.dauto.ch/de/typenscheine/1pf316-porsche-911-turbo) | One original record, the mirror is a reading aid. One-based fields 13, 26–28, 64–68, 93/95/97/99/101/103, 109–110, 113–114, 145/147/149/151, 191–193 and remarks 47–48 |
| PET | [Porsche Classic Kat 017](https://files.porsche.com/f/332100/f97ce31af4/kat017-e-911-98-katalog.pdf), 24 July 2017, local pet-993-en.pdf, 674 pages. The page references below count from the PDF cover. | Catalogue application and service alternatives. Installation identity remains open. |
| UK | [Porsche WVK 142 020](https://raw.githubusercontent.com/pubstack/pubstack.github.io/master/static/993/Brochure%20-%20Porsche%20UK%20993%20-%20the%20Turbo%20%5B1995%5D.pdf#page=22), 2/95, community-hosted scan, technical spread p.22, imprint p.27 | Comparison only. The depicted specification is German. The clearance load condition is unspecified. |
| TY | [Porsche Classic summer tyres](https://files.porsche.com/f/332100/4b3ae76046/summer-tyres-classic-20210924-schwarz-en.pdf#page=10), September 2021 p.10, Type 993 Turbo | Independent publication check on 18-inch sizes. The ET65 rear alternative calls out 25 mm spacers. No conclusion on aftermarket fit. |
| P | [Porsche Klassik on the 1995 Turbo](https://newsroom.porsche.com/en_AU/2020/history/porsche-klassik-magazine-911-turbo-technology-22533.html) and [Porsche model history](https://newsroom.porsche.com/en/history/porsche-911-seven-generations-part-4-type-993-16486.html) | Two parallel K16 units, AWD, six-speed, 408 PS. The published 0.8 bar figure supplies no compressor map. |

### SHA-256

```text
FR   830c01f09918d82d3907d9a7a5c849a7bf014446fd70cfb1bf2328895103c032
CH   5851dc2bf2cd06efee42a380e75b661eafa4b577a2edc8ecca2269cb9f950b4b
row  2515162468cd7e332eefd1508bd14fb5dcf6106a0fb70cdc0e59709d2031f272
PET  b67cf3586f9a92bee5ccc8e84462515231c84ddd23c610e4a2e739fedb1166aa
UK   1311fc0a3b993f13ad265024b535f26814e92ed25d3b9dc27aae94e6fb20f64e
TY   4f78758ee77fe3d39c4da3ac336fd474d32335cfceb3b1b665fd811115622064
```

CH row includes the LF, byte offsets 112221424–112223097 inclusive in the stated edition. A later edition needs a fresh lookup by ID. FR, UK and PET are reference copies. No rights to redistribute those publications are assumed.

## Dispatch decisions

- **Body.** FR p.132 Turbo and CH agree on 4,245 × 1,795 × 1,285 mm and wheelbase 2,272 mm. CH supplies the front and rear spans, 923 + 2,272 + 1,050 = 4,245. In ADR 0004 axes, X goes from −3,322 to +923, Y from −897.5 to +897.5 assuming symmetric width, Z from 0 to 1,285. FR gives 100 mm clearance at permitted gross mass. It cannot locate the underbody at kerb. UK p.22 lists 4,247 × 1,792 × 1,290 and 88 mm clearance. Keep both publications separate. Local workshop manual volume I pp.15 and 19 gives Carrera context and is excluded.
- **Wheels.** FR p.129 summer and CH, checked against PET pp.286–287 item 1A and TY, agree on 8J×18 ET52 front and 10J×18 ET40 rear. The rear wheel under review is 993 362 140 00. Nominal track + 2 × offset gives the same 1,515 front and 1,584 rear for both FR options. This arithmetic cannot locate a hub face. CH field 193 says 255/45 R17 rear winter, FR says 225/45 R17. Do not model a winter tyre from that conflict.
- **Mass.** FR p.131 distinguishes DIN 1,500 kg and European 1,575 kg including 75 kg. CH records 1,575 kg. Gross mass 1,840 kg, individual maxima 760 and 1,150 kg. Do not sum the maxima or infer a distribution. The local coverage script counts 223.97 kg including unscoped items. Its 14.9% ratio to DIN mass is a research inventory, never a mass model.
- **Powertrain.** FR pp.124–125 and PET pp.7–8, 10–11 and 174 support a stock M64.60 and G64.51 candidate. The six PET tooth pairs reproduce all six printed FR ratios at two decimals. UK p.22 differs for gears 3, 5 and 6. Its differential percentage also differs from the GKN 950 332 083 03 on PET p.188. Keep the UK profile separate and leave locking behaviour open. PET pp.191 and 193 show viscous clutch 964 339 021 01 and Z64.20 front final drive 31/9 for Turbo from MY96. Confirm fitted revisions before drivetrain analysis.
- **Engine supports.** PET p.116, 109-00 items 17–21 and ADR 0021 support the path from engine to bracket 993 115 103 52, carrier 993 115 021 53, two 993 375 049 05 mounts and body. Confirm both sides, bolt axes, face normals, seats, tolerances, installed heights, preload and stiffness independently. Suffix 54 is a separate lead.
- **Induction and cooling.** PET p.144, 202-16 lists K16 candidates 993 123 013 51/52 left and 014 51/52 right. PET p.106, 107-45 shows cooler 993 110 330 53 and bracket alternatives 993 110 110 50/52. PET p.78, 105-00 lists 993 106 667 50 housing and two impeller revisions. [Porsche Originale 05 p.37](https://files.porsche.com/f/332100/b63ef139f2/originale-05-ww.pdf#page=37) points to 964 106 015 22 for Turbo. None establishes the installed pulley ratio, shroud clearance or airflow. Exclude the Carrera airflow and engine mass under CTR-0006/7.
- **Running gear.** PET pp.244 and 271 list 22/21 mm stabilisers 993 343 707 01 and 993 333 701 04. PET pp.291 and 295 list front discs 993 351 045 10 / 046 10 and rear 993 352 045 00 / 046 00. The UK brochure’s nominal front 322 × 32 and rear 322 × 28 mm are leads. Confirm hats, calipers, actual rotor surfaces, travel and tolerances independently.

## Smallest next evidence request

Use one anonymised installation. Ask for existing, licensed evidence of installed wheels and spacers, the nominal ground plane, hub axes and faces, front and rear suspension datums and engine mount faces in one frame. Require scale bars or calibration, repeats, uncertainty, revision, state of load and independent points withheld from the fit. Reject a mirrored bank or a fit assessed solely on its own alignment points. Retain shell geometry, physical interfaces and solver eligibility as separate review decisions.
