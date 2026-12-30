# M64/60 intake and secondary air details

[Display geometry](intake_details.py) · PET row index (`pet.csv`) · Local English PET, 24 July 2017 (local source) · [Porsche Classic catalogue](https://files.porsche.com/f/332100/f97ce31af4/kat017-e-911-98-katalog.pdf)

The four Turbo drawings account for **54 rows and 46 callouts**. Alternative listings share one set of shapes. All 107 detail pieces now have provisional positions. These include the 20 fittings from the former hose layouts and six previously loose grommets. The supporting structures and hose paths are counted separately. The locations have no survey datum.

## Reading the drawings

| Plate and PDF pages | Interpreted interfaces | What remains open |
|---|---|---|
| 107-15 · 100–102 | The switch takes two M4 × 10 screws. Item 7 wraps the idle adjuster. The two item 6 clamps and six item 15 connectors follow the bypass and vacuum lines. The oil separator has a separate seal. | Item 43 has a provisional location near item 19. Both [English](https://www.design911.co.uk/parts/99907312909/) and [German](https://www.porsche.at/media/Kwc_Basic_DownloadTag_Component/4740-45397-124814-downloadTag/default/f5000535/1743590232/kat017-d-911-98-katalog.pdf#page=101) references omit item 14 dimensions. The display uses adjacent switch screw dimensions for scale only. |
| 107-20 · 103–104 | Two A16 × 22 seals and A12 adapters sit on the inlet. The wire seal, bush and socket show a single connector sample. The pressure sender takes an [A18 × 24 seal](https://www.boutiqueporschebordeaux.fr/produit/90012310630/). Four clamps per side occupy the visible bypass runs. | Neither the eight true bypass clamp stations nor the meter pinout is established. The five grommet seats and outer breather connections remain hypotheses. |
| 107-45 · 105–106 | Six ST5.5 × 16 screws and six folded speed nuts follow the air guide. The M8 × 45 bridge screws carry the four 8.4 mm washers. Two free-state O-rings use 30 mm bore and 3 mm section. The centre has a single M8 × 110 and two M8 × 35 fasteners. | [Item 13](https://www.design911.co.uk/parts/96411022700/) has no verified dimensions. The seal follows the displayed outlet. Port, groove, washer stack, nut form and through-hole locations need measurement. |
| 108-07 · 109–110 | Two delivery clamps and one clamp at each end of the pump inlet follow the displayed hoses. A valve gasket and two M6 × 20 screws sit over the air manifold. Two [A16 × 22 seals](https://www.design911.co.uk/parts/90012301930/) meet the head fittings. | The fourth M6 locknut is on the support return by assumption. Pump spigot flares, valve gasket perimeter, sealing faces and bank fittings need verification. |

The 46 × 20 item 7 strap wraps the earlier short `IdleClamp` collar and foot. The visible gap allowance follows that 47 mm display collar. There is one strap. The switch and support hardware depict smooth shanks with representative heads only. Ring thickness is illustrative unless the catalogue supplies a section.

## Hose routing

The [route definitions](intake_routes.py) use engine-local millimetres. Of 38 paths, 25 follow individual PET cut lengths totalling 6,740 mm. The other thirteen are illustrative moulded or connecting runs. The path length is the sum of successive centreline chords. A spline bow adjusts the centreline between fixed display endpoints to fit a printed cut. This constrains length but cannot recover the installed position, overlap on a barb, slack, minimum service bend radius or pressure drop.

| Plate and circuit | Evidence used | Unresolved detail |
|---|---|---|
| 107-15 p. 100, purge | The end of 41 joins connector 30, then hose 42 (37 mm), valve 26, one 350 mm hose 31, tee 27 and hose 32 (60 mm). Cap 28 and clamp 29 close the third leg. Seven item 25 clamps follow the drawing. | The [tank ventilation diagram](https://charm.li/Porsche/1997/911%20Turbo%20AWD%20F6-3600cc%203.6L%20SOHC%20Twin%20Turbo/Repair%20and%20Diagnosis/Powertrain%20Management/Computers%20and%20Control%20Systems/Description%20and%20Operation/Monitoring%20of%20Tank%20Ventilation/) supports F as the canister circuit. The [P0444 procedure](https://charm.li/Porsche/1997/911%20Turbo%20AWD%20F6-3600cc%203.6L%20SOHC%20Twin%20Turbo/Repair%20and%20Diagnosis/A%20L%20L%20%20Diagnostic%20Trouble%20Codes%20%28%20DTC%20%29/Testing%20and%20Inspection/P%20Code%20Charts/P0444/) gives its left rear wheel well location. Vehicle-side tubing, valve clocking and throttle tap remain unknown. The PET cap is retained even though the service drawing shows a branch E. |
| 107-15 p. 100, boost | The second 350 mm item 31 joins cycle valve 34 to tee 40. Two 700 mm lengths feed the diaphragms. [1997 service test](https://charm.li/Porsche/1997/911%20Turbo%20AWD%20F6-3600cc%203.6L%20SOHC%20Twin%20Turbo/Repair%20and%20Diagnosis/Powertrain%20Management/Fuel%20Delivery%20and%20Air%20Induction/Turbocharger/Testing%20and%20Inspection/Checking%20Vacuum%20Control%20Unit%20of%20Bypass%20Flaps/) identifies hoses from the throttle casting and front intake. | Item 33 (300 mm) to the inlet Y and formed hose 37 to the throttle are provisional assignments. The six item 39 bands follow the cycle valve circuit. |
| 107-15, vacuum | Items 20–24 use the six 4 × 1 cuts of 250, 40, 400, 300, 300 and 500 mm. The [hose schematic](https://charm.li/images/IMP61Q313/euro425/769096168/) shows a vacuum reservoir, a check valve and a switched branch. | B is a candidate for the secondary air pilot. C and D are unassigned. G is a probable oil tank breather connection beside the separator. See the [hose review](hose_review.md). |
| 107-20 p. 103, ventilation | Each item 24 (145 mm) meets a TS10 tee. The 310 mm cut joins the distributor and item 34 (93 mm). The [oil diagram](https://charm.li/images/IMP61Q313/euro425/581644567/) and hose schematic inform the two collector vent branches. | Connecting item 25 (230 mm) to a third distributor limb, assigning the pot lines to tee branches A and joining 34 to the tank vent are estimates. The fourth port now reaches the throttle separator by inference. A separate case vent runs from the breather lid over the flywheel area to the tank. The tank is displaced for display. |
| 107-20, recirculation | Two 55 mm sleeves at the Y branches, two moulded side branches to the throttle, 350 and 230 mm pilot cuts to the tops. | A separate 400 mm item 30 now follows the pressure sender to a provisional throttle port. Valve heights and left/right branch shapes use display envelopes. |
| 108-07 p. 109 | The secondary air inlet reaches the right airbox. The second hose joins the pump and valve. | The two air hoses use piecewise paths. The spigot, bends and vacuum feed to 13 are estimates. |

Stock 8 × 3 and 12 × 4 are read as bore and wall. Other breather and purge hoses marked 10 × 15 and 7.5 × 13.5 are read as bore and outside diameter. The six item 22 clamps on 107-20 are marked 17 × 9. The display follows the hose outside diameters of 15 and 20 mm. Confirm clamp range on the actual vehicle.

### Endpoint interpretation

The [connection register](hose_connections.csv) records the evidence for each disputed interface. A blank coordinate field means there is no independent measurement. The [full-resolution workshop drawing](https://charm.li/images/IMP61Q313/euro425/769096168/) uses different item numbers from PET.

- **Pressure references.** The small takeoff below service sender 12 leads toward the throttle port cluster. The 400 mm path uses a side takeoff on the existing sender envelope. Service 7 appears to match the PET 107-05 regulator (local source). Its separate 267.94 mm reference line uses an assumed 4 mm outer diameter. The two lines terminate at separate provisional throttle taps.
- **Ventilation.** The [lubrication legend](https://charm.li/Porsche/1997/911%20Turbo%20AWD%20F6-3600cc%203.6L%20SOHC%20Twin%20Turbo/Repair%20and%20Diagnosis/Engine%2C%20Cooling%20and%20Exhaust/Engine/Engine%20Lubrication/Diagrams/) identifies 19 as throttle and 22 as intake pipe. The engine study connects distributor 33 to throttle fitting 45 with a 274.42 mm illustrative hose. Its 10 × 15 section is assumed. The 93 mm cut stays on the tank side. Both four-way limb order and any intervening tee or restriction require confirmation. G branches beside the separator. A continuation into the oil tank vent circuit is inferred, with exact port and hose unknown.
- **Vacuum.** The [air injection drawing](https://charm.li/images/IMP61Q313/euro425/738447392/) shows the pump control valve fed from a branch with a check valve and reservoir. The two drawings use independent letter keys. The 316.80 mm display path to 108-07 tee 13 illustrates the link back toward the reservoir network. The third port faces the check valve in the service drawing. Its bore stays geometrically open because the 107-15 drawing may already represent this same tee. See the [cross-sheet review](hose_review.md) for the alternate B interpretation and unresolved C/D pair.
- **Secondary pilot.** PET pp. 109–110 show two runs of 4 × 1 pipe. Item 17 runs 300 mm between distributor 13 and the separate secondary changeover valve 14. The switched item 18 runs 140 mm to the secondary valve 19. All three moulded ends 16 are represented by short collars. Their bend profile, insertion depth, vacuum tee orientation and valve port axes are unknown. The pump inlet and main delivery hose are separate from the pilot circuit.

### Assembled engine references

- [Freisinger engine gallery](https://www.freisinger-motorsport.de/en/part/26), [flywheel view](https://www.freisinger-motorsport.de/storage/app/uploads/public/66a/be4/6b3/66abe46b36224714655544.jpeg). The inlet Y, right airbox and valves at the two upper limbs guided the layout. The former valve envelopes at the turbochargers were removed.
- [Modified 993 Turbo seen with intercooler removed](https://rennlist.com/forums/993-turbo-forum/1311362-contemplating-buying-an-already-modified-993-turbo.html) and [valve pair behind the cooler](https://rennlist.com/forums/993-turbo-forum/289060-ultimate-motorwerks-turbocharger-check-valve-kit-3.html). These views support the hose arrangement and small pilot connections only. Aftermarket hardware and image perspective preclude transferring scale or stock dimensions.

### Grommets

The 107-15 item 43 symbol lies beside a branch of tee 19. PET1110 is shown on the item 22 approach to the second tee. PET 107-20 item 13 depicts one grommet beside the inlet support slot. The listed five examples in PET1132 occupy a provisional slotted carrier on that side of the inlet. No photograph resolved all five seats or their line occupancy. Slot pitch, support shape, hole sizes, panel thickness and actual grommet axes are unsurveyed.

## Photographic checks

- [FVD photo of 911 606 407 00](https://www.fvd.net/en/shop/grommet-91160640700~p245306) shows a rounded oblong body with two holes and a recessed waist. The five item 13 samples on 107-20 have that profile. Their size and seat positions remain unknown.
- [Eurospares views of 928 574 747 03](https://www.eurospares.co.uk/parts/92857474703/porsche) show a straight tube and an open bore. The six 107-15 connectors therefore use plain hollow sleeves. The small vacuum pipe supplies the display scale. [Porsche Poitiers](https://www.boutiqueporschepoitiers.fr/produit/92857474703/) associates the 03 suffix with 02.
- The different 107-15 grommet 111 971 911 A has a [shared-number listing](https://en.hoffmann-speedster.com/grommet-side-panel-taillight-rear) giving a 16.5 mm diameter without identifying the measurement surface. It sets the sample's outer lip only. The bore and waist remain assumptions.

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

Each input row occurs exactly once, every host resolves in the updated scene, quantities agree with PET and each sample has finite vertices and positive closed volume. The centreline checks screen for obvious crossings away from common joints. Hose bodies approach or overlap their fittings and ends intentionally. No clearance qualification follows.

The surface review (`checks.txt`) led to changes in the purge tee, vacuum hose 22, wastegate pilots, both collector vents and the routing near the filter and clutch. The inlet sleeve bands moved along the assumed branches so the 55 mm valve stubs clear them. The right-hand stub and the attached valve moved together. The wire loom passes around the left stub. These changes preserve the PET cuts. No vehicle dimensions were recovered from the screen.

**Display adjustment.** The previous bridge pad on the positive X side overlapped the throttle envelope. The [bridge display](controls.py) now uses an end axis at X = 63 mm instead of 145 mm in the engine frame. The opposite end remains at X = −79 mm. The shortened arch, rubber pads, sleeves, through screw, nut, washers, centre bolt and lower support fasteners follow the revised layout. The displayed pair of port O-rings also moves clear of the pads. The X bounds of the bridge and its hardware end at 78.5 mm. The throttle and outlet seal bounds begin at 88.34 mm. That separation is a scene check only. Neither coordinate comes from a measured cooler.

The model lacks drilled holes and cut seal recesses. Head, valve and cooler attachments overlap their solid parent envelopes. These checks do not establish installation clearance, torque, thread engagement, sealing, electrical continuity or airflow.
