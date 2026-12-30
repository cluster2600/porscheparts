# Fuel, ignition, sensors and protective hardware

[Display source](controls.py) · Porsche PET 911 94, English edition of 24 July 2017 (local source)

The PET pages identify the equipment and quantities in the table. All positions, contours, wire lengths, connector orientations and cross sections are illustrative. The drawings do not establish functional interfaces. The existing M64/60 viewer provides the engine frame, six plug bodies, intake runners, cooler sensor, throttle, hot-film meter, exhaust pipes and catalysts.

| Viewer group | PET plate and PDF pages | Evidence and interpretation |
|---|---|---|
| Injection | 107-05, 89–90 | Six 993 606 122 00 Turbo injector valves on a pair of rails, pressure regulator 993 110 199 00 and schematic crossover. M64.60 fuel line variants 993 110 040 51 / 52 and 993 110 415 56 remain separate service references. |
| IgnitionGear | 901-01, 595–596 | One 993 602 016 00 distributor, one 993 602 073 00 ignition coil, one 993 602 060 27 coil lead, and six ignition leads to the previously modelled plug positions. The six cap terminals follow firing sequence for visual indexing. Terminal clocking is unknown. |
| Sensors | 102-05, 52 and 901-03, 602 | Two 993 104 391 00 bridges carry two 993 606 141 00 knock sensors. The [Porsche 993 Carrera training illustration](https://data.club911.net/divers/964tech/964doc.pdf#page=60) shows how cylinder lugs support one bridge per bank. |
| Sensors | 103-00, 55 | One 993 606 013 00 temperature sensor. The head NTC location on cylinder 3 uses [964/993 service discussion](https://forums.pelicanparts.com/porsche-964-993-technical-forum/797909-dme-temp-sensor-print.html) as a family reference. Exact axis and calibration remain open. |
| Sensors | 202-15, 140–142 | Two oxygen-sensor positions each for callouts 20 and 22. The model places a probe upstream and downstream of each catalyst and adds a short reference outlet. The 1997-onward entries leave part numbers blank. The earlier numbers are not assigned to this car. |
| Wiring | 902-20, 622–623 | The engine loom terminates at a schematic connector. PET switches from 993 607 016 10 to 993 607 016 12 at engine 61T 02072. The [electrical register](dme.md) records year-specific pin functions. Serial, installed variant, connector orientation and calibration remain open. The 54 display branches (`bundles.csv`) include an estimated cross-bank ignition path ahead of the alternator and around the A/C compressor. |
| Shields | 202-15, 140–142 and 202-16, 143–144 | Handed turbo covers 993 123 113 51 / 114 51 and catalyst covers 993 113 243 51 / 244 51 are represented as partial jackets around the existing bodies. The separate muffler shields are outside this module. |
| CoolerMount | 107-45, 105–106 | One cooler bracket 993 110 110 50 / 52 and four rubber mountings 930 113 430 00. The arch footprint follows the approximate envelope of an [FVD replacement bracket](https://www.fvd.net/de/shop/traeger-ladeluftkuehler-993-turbo-gt2-verstaerkt-fvd11011050~p265005). Hole positions and mounting compression remain unknown. |

The source register (`sources.json`) identifies the local PET hash. This module illustrates routing and location. It does not simulate injector delivery, knock response, electrical behaviour, shield temperatures or support loads. Use a common-frame survey and exact revision data before checking wire clearance or attachment fit.

## Protective covers and retainers

The following placements are estimates. The ignition references come from PET plate 901-01, PDF pages 595–596. The drawing places holder 25 on the leads to cylinders 4–6 and holder 26 on two leads of the opposite bank. PET lists eight and two individual pieces respectively with a pairing instruction. The display interprets those counts as four complete three-lead holders and one complete two-lead holder. The [three-wire holder listing](https://www.mavment.com/en/electrical-hardware-spare-parts-porsche-928/25347-cable-holder-92860232300.html) corroborates the first holder type.

| Group and mesh | Position and part | Estimated placement |
|---|---|---|
| IgnitionGear / DistributorDustCover | 2 · 930 602 918 00 | Inside the distributor cap, around the rotor hub and above the body. |
| IgnitionGear / CoilProtectionCap | 10 · 993 602 801 00 | Around the central coil outlet, over the top of the coil. |
| IgnitionGear / TripleLeadHolders | 25 · 928 602 323 00 | Two stations along the cross-engine cable run and one above each bank before the leads separate. The second bank assignment is illustrative. |
| IgnitionGear / TwinLeadHolder | 26 · 928 602 322 00 | On leads 2 and 3 after lead 1 branches away. |
| IgnitionGear / LeadSupportL | Unnumbered · 993 602 092 00 | Left upper cover rail to the nearest three-lead holder. |
| IgnitionGear / LeadSupportR | Unnumbered · 911 602 091 00 | Right upper cover rail to the nearest three-lead holder. |
| Oil / OilHoseHolder | 104-01, pages 68–70, position 40 · 993 207 332 01 | The shared M64.08/60 entry is shown on two tank-side oil runs, the bypass and cooler return. The drawing shows the holder beside the return-line group without identifying the retained hoses. Their selection and the attachment remain open. |

The holder centres follow the displayed cable axes. Contact and minor overlaps at the clips, leads and supports are schematic. The two support feet use the existing cover rails as display anchors. The model supplies no measured clip spacing, preload, bolt pattern or service clearances.
