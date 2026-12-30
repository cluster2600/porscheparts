# M64/60 intake and secondary air details

[Display geometry](intake_details.py) · PET row index (`pet.csv`) · Local English PET, 24 July 2017 (local source) · [Porsche Classic catalogue](https://files.porsche.com/f/332100/f97ce31af4/kat017-e-911-98-katalog.pdf)

The four Turbo drawings account for **54 rows and 46 callouts**. Alternative listings share one set of shapes. Of the 107 detail pieces, 81 appear on engine display hosts, 20 on the separate hose bench and six as loose grommets. The corresponding callout counts are 36, eight and two. This count excludes the hose paths and existing valve that support the bench display. The locations have no survey datum.

## Reading the drawings

| Plate and PDF pages | Interpreted interfaces | What remains open |
|---|---|---|
| 107-15 · 100–102 | The switch takes two M4 × 10 screws. Item 7 wraps the idle adjuster. The two item 6 clamps and six item 15 connectors follow the bypass and vacuum lines. The oil separator has a separate seal. | Item 43 remains loose. Both [English](https://www.design911.co.uk/parts/99907312909/) and [German](https://www.porsche.at/media/Kwc_Basic_DownloadTag_Component/4740-45397-124814-downloadTag/default/f5000535/1743590232/kat017-d-911-98-katalog.pdf#page=101) references omit item 14 dimensions. The display uses adjacent switch screw dimensions for scale only. |
| 107-20 · 103–104 | Two A16 × 22 seals and A12 adapters sit on the inlet. The wire seal, bush and socket show a single connector sample. The pressure sender takes an [A18 × 24 seal](https://www.boutiqueporschebordeaux.fr/produit/90012310630/). Four clamps per side occupy the visible bypass runs. | Neither the eight true bypass clamp stations nor the meter pinout is established. Five item 13 grommets remain loose. The existing oil vent trace cannot establish the smaller breather routes. |
| 107-45 · 105–106 | Six ST5.5 × 16 screws and six folded speed nuts follow the air guide. The M8 × 45 bridge screws carry the four 8.4 mm washers. Two free-state O-rings use 30 mm bore and 3 mm section. The centre has a single M8 × 110 and two M8 × 35 fasteners. | [Item 13](https://www.design911.co.uk/parts/96411022700/) has no verified dimensions. The seal follows the displayed outlet. Port, groove, washer stack, nut form and through-hole locations need measurement. |
| 108-07 · 109–110 | Two delivery clamps and one clamp at each end of the pump inlet follow the displayed hoses. A valve gasket and two M6 × 20 screws sit over the air manifold. Two [A16 × 22 seals](https://www.design911.co.uk/parts/90012301930/) meet the head fittings. | The fourth M6 locknut is on the support return by assumption. Pump spigot flares, valve gasket perimeter, sealing faces and bank fittings need verification. |

The 46 × 20 item 7 strap wraps the earlier short `IdleClamp` collar and foot. The visible gap allowance follows that 47 mm display collar. There is one strap. The switch and support hardware depict smooth shanks with representative heads only. Ring thickness is illustrative unless the catalogue supplies a section.

## Hose bench

The separate `Bench` view lays out the cut stock straight so the published lengths can be checked without guessing a route on the engine. It reuses the one existing `BleederValve` and adds two hose groups. Bench coordinates have no installed meaning. Overlap at a barb, tee dimensions and clamp rotation are illustrative. The drawing leaders indicate connections without specifying flow direction.

| Bench group | Read from the local drawings | Display decision |
|---|---|---|
| `BleedHoses` · 107-15 | On page 100 the end of 41 joins connector 30, then hose 42, valve 26, hose 31, tee 27 and hose 32. Cap 28 and clamp 29 close the third leg. The seven 25 markers correspond to the end of 41 and both ends of 42, 31 and 32. | Hose 42 measures 37 mm. Hoses 31 and 32 measure 350 and 60 mm. Only the bleeder-side occurrence of 31 is shown here. PET lists a second cut in the cycle-valve circuit. The short 22 mm display stub of 41 identifies the joint only. Its true length and the installed route to the throttle remain unknown. |
| `InletBreathers` · 107-20 | On page 103 each item 24 meets a TS10 tee 23. Item 25 descends from one tee, item 26 from the other. Only 26 and 34 have leaders to the four-way distributor 33. Six 22 markers identify clamp sites. | Two 145 mm cuts meet the tees. The 230 mm cut ends free. The 310 mm cut meets the distributor, with a 93 mm branch at right angles. Two distributor ports and the unassigned tee outlets remain open. The display makes no connection to the existing folded oil-tank route. |

For hose stock 8 × 3 and 12 × 4, the display interprets the numbers as bore and wall, giving 14 and 20 mm outside diameters. The 7.5 × 13.5 and 10 × 15 listings are interpreted as bore and outside diameter. [Porsche’s second catalogue listing for 107-20](https://assets-v2.porsche.com/us/-/media/Project/PCOM/SharedSite/PorscheClassic/Original-Parts-Catalogue/PDF-EN-US/KAT517_USA_911_98_KATALOG#page=103) also gives 17 × 9 for clamp 22. Five nominal 17 mm rings surround 15 mm hose with a visible gap. The sixth is drawn expanded around the inferred 20 mm outside diameter of item 34. The available clamp travel and sealing fit remain unknown.

## Photographic checks

- [FVD photo of 911 606 407 00](https://www.fvd.net/en/shop/grommet-91160640700~p245306) shows a rounded oblong body with two holes and a recessed waist. The five item 13 samples on 107-20 have that profile. Their size and seat positions remain unknown.
- [Eurospares views of 928 574 747 03](https://www.eurospares.co.uk/parts/92857474703/porsche) show a straight tube and an open bore. The six 107-15 connectors therefore use plain hollow sleeves. The small vacuum pipe supplies the display scale. [Porsche Poitiers](https://www.boutiqueporschepoitiers.fr/produit/92857474703/) associates the 03 suffix with 02.
- The different 107-15 grommet 111 971 911 A has a [shared-number listing](https://en.hoffmann-speedster.com/grommet-side-panel-taillight-rear) giving a 16.5 mm diameter without identifying the measurement surface. It sets the loose sample's outer lip only. The bore and waist remain assumptions.

The shapes are original display primitives. No photograph or extracted catalogue image is embedded. No dimension was scaled from a photograph or exploded view.

## Alternative numbers and wording conflicts

These are catalogue and service cross-references. They do not identify the revision installed on a particular car.

| PET callout | Evidence used to count one set |
|---|---|
| 107-15 · 29 | [Partworks](https://partworks.de/Hose-clamp-for-PORSCHE-911-F-G-964-924-944-928-968-99951216003) relates 999 512 160 02 and PCG 512 160 02 to 999 512 160 03. |
| 107-15 · 47 | PET page 102 calls the M6 × 12 a nut, while page 100 draws a shank. [Porsche Marseille](https://www.boutiqueporschemarseille.fr/produit/n0102844-n-0102844-vis-6-pans-porsche/) and [ECS](https://www.ecstuning.com/b-genuine-porsche-parts/hex-head-bolt-priced-each/99907200501/) group 999 072 005 09 with 999 072 005 01 as a hex bolt. The display follows the bolt interpretation, with the conflict retained. |
| 107-20 · 12 and 108-07 · 9 | [Eurospares](https://www.eurospares.co.uk/parts/99951255100/porsche) marks 999 512 551 00 discontinued. [Vertex](https://www.vertexauto.com/ss-99951255101-genuine-porsche-p-341119.aspx) points to 01. [FCP Euro](https://www.fcpeuro.com/products/clone-porsche-air-intake-hose-clamp-911-boxster-genuine-porsche-99951263000) describes a 12 mm band for 01. The display keeps the original PET 9 mm width. |
| 107-20 · 22 | [Porsche Roissy](https://www.boutiqueporscheroissy.fr/produit/n0241011-n-0241011-collier-de-tuyau-porsche/) groups 999 512 198 02 and PCG 512 198 02. |
| 107-45 · 3 and 8 | [Porsche Marseille](https://www.boutiqueporschemarseille.fr/produit/90018702302-vis-a-tole-6-pans-porsche/) relates the two 900 187 115 suffixes. [Porsche Poitiers](https://www.boutiqueporschepoitiers.fr/produit/90006710302-sostituito-da-n-0147153-porsche/) lists N 014 715 3 alongside 900 067 103 01. |
| 107-45 · 15, 16 and 17 | Dealer listings pair [900 067 142 02 with 900 067 431 01](https://www.boutiqueporschenantes.fr/produit/90006714202-vis-cylindrique-porsche/), [900 031 001 02 with 900 031 105 01](https://www.boutiqueporscheroissy.fr/produit/90003100102/) and [900 067 276 02 with 900 067 276 01](https://www.boutiqueporschemarseille.fr/produit/90006727602-vis-cylindrique-porsche/). |

## Checks and limits

Each input row occurs exactly once, every host resolves in the prior scene, quantities agree with PET and each sample has finite vertices and positive closed volume. A static vertex screen against nearby display bodies helped separate the bypass clamps from the charge risers and move connectors clear of the tank.

**Display adjustment.** The previous bridge pad on the positive X side overlapped the throttle envelope. The [bridge display](controls.py) now uses an end axis at X = 63 mm instead of 145 mm in the engine frame. The opposite end remains at X = −79 mm. The shortened arch, rubber pads, sleeves, through screw, nut, washers, centre bolt and lower support fasteners follow the revised layout. The displayed pair of port O-rings also moves clear of the pads. The X bounds of the bridge and its hardware end at 78.5 mm. The throttle and outlet seal bounds begin at 88.34 mm. That separation is a scene check only. Neither coordinate comes from a measured cooler.

The model lacks drilled holes and cut seal recesses. Head, valve and cooler attachments overlap their solid parent envelopes. These checks do not establish installation clearance, torque, thread engagement, sealing, electrical continuity or airflow.
