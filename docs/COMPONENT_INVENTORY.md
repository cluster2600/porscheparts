# Inventory of the twin's physical components

## Admission rule

A component enters `catalog/components/` only if the following four items are
sourced: size, mass, material and application to the 993. A source must also
identify the part unambiguously.

Every component mass needs a source in `catalog/sources/`. Cite its `SRC-`
identifier directly or give the local citation a `registry_source_id`.
The URL must match exactly. Other inline citations keep their existing rules.

| Mass basis | Registered source type |
|---|---|
| `manufacturer` | `manufacturer` |
| `measured` | `measured` |
| `official_document` | `official` |
| `distributor_net` | `marketplace` |

For inventory only, `distributor_net` requires an explicit net unit mass for
the exact article. Exclude gross and shipping weights. Both `logical_assembly`
and `spatial_check` must be false. The mass stays outside vehicle totals.

Geometry is classified separately:

- `interface_proxy`: only the known nominal parameters are represented;
- `envelope`: the external envelope is documented;
- `detailed_solid`: the shape is complete enough for local checks;
- `scan`: acquired geometry, with declared scale and accuracy.

A complete component can join a `logical` assembly even if its 3D transforms are
unknown. It can take part in a spatial check only if its interfaces and their
accuracy are known.

Each positioned instance needs a unique placement, a named frame, known
interface accuracy, spatial eligibility and a `transform_source_id` in the
assembly's sources. Split grouped quantities before assigning transforms.
A cited pairing alone supplies no coordinates. Keep transforms null until
the cited measurements support them. The [mass budget](ROADMAP.md) counts
the glass only once when a complete door includes it.

## Admitted components

| Component | Size | Mass | Material | Geometry | Assembly |
|---|---|---:|---|---|---|
| `COMP-FUCHS-37024.013` | 7J x 17 ET55, 5x130, bore 71.58 mm | 7.50 kg | forged aluminium | interface proxy | front axle, quantity 2 |
| `COMP-FUCHS-37026.013` | 9J x 17 ET55, 5x130, bore 71.58 mm | 7.95 kg | forged aluminium | interface proxy | rear axle, quantity 2 |
| `COMP-FUCHS-37027.011` | 8J x 18 ET52, 5x130, bore 71.58 mm | 8.20 kg | forged aluminium | interface proxy | front axle, quantity 2 |
| `COMP-FUCHS-37028.011` | 10J x 18 ET65, 5x130, bore 71.58 mm | 8.80 kg | forged aluminium | interface proxy | rear axle, quantity 2 |
| `COMP-PAUTER-993-230-580-1270F` | 127.0 mm centre to centre, bores 58.01 / 23.01 mm | 0.535 kg | 4340 steel, shot-peened; forming route not declared | none, inventory only | engine, quantity 6 |
| [`COMP-PMS-FLW-964-102-239-31-LW`](../catalog/components/comp-pms-flw-964-102-239-31-lw.json) | 41 mm nominal friction width | 11 lb (about 4.99 kg) | machined steel billet, grade unknown | none, inventory only | none |
| [`COMP-AASCO-106413-11`](../catalog/components/comp-aasco-106413-11.json) | HS9565 insert, 9.5 in OD, 6.5 in ID, 12 holes | 14 lb nominal, discrepancy below | billet aluminium body, grade unknown | none, inventory only | none |
| [`COMP-PHILIPS-12258PRC1-82985660`](../catalog/components/comp-philips-12258prc1-82985660.json) | H1 filament category e 25 mm, f 5 mm | 6.255 g net | UV-coated quartz glass bulb | none, inventory only | none |
| [`COMP-PHILIPS-12336WVS2-77872730`](../catalog/components/comp-philips-12336wvs2-77872730.json) | H3 filament category e 18 mm | 6.38 g net | UV-coated quartz glass bulb | none, inventory only | none |
| [`COMP-PHILIPS-12961CP-8711500490902`](../catalog/components/comp-philips-12961cp-8711500490902.json) | W5W filament category e 12.7 mm | 1.13 g net | glass base | none, inventory only | none |
| [`COMP-DENSO-K22PBR-S-5062`](../catalog/components/comp-denso-k22pbr-s-5062.json) | 0.85 mm catalogue gap, 19 mm thread length | 43 g distributor net | nickel electrodes | none, inventory only | none |
| [`COMP-DENSO-IK22-5310`](../catalog/components/comp-denso-ik22-5310.json) | 0.8 mm catalogue gap, 19 mm thread length | 43 g distributor net | iridium centre electrode | none, inventory only | none |
| [`COMP-DENSO-VK22-5610`](../catalog/components/comp-denso-vk22-5610.json) | 0.8 mm catalogue gap, 19 mm thread length | 43 g distributor net | iridium centre and platinum ground electrodes | none, inventory only | none |

Primary sources: for the wheels, public documentation from the manufacturer
Otto Fuchs; for the connecting rod, the Pauter Machine Company product page,
cross-checked with the TZR Motorsport listing of the same part number. The
wheels are compatible wheels, not Porsche CAD files, nor a claim that they were
fitted at the factory on every variant. The rod is an aftermarket part, not the
original Porsche rod.

Admitted assemblies: a 30.90 kg 17-inch set, a 34.00 kg 18-inch Carrera set and
a 3.21 kg logical set of six Pauter rods, recorded for inventory only. The Turbo
wheel fitments with spacers remain separate and incomplete.

The KBA ECE R124 approvals of the four wheels give a 71.58 mm wheel centre bore
and list the vehicle hub as 5/130/71.5. [CTR-0012](../catalog/registers/contradictions.json)
distinguishes these nominal values. Neither supplies a tolerance or establishes
clearance. The approvals also restrict the scope: the 17-inch pair is listed for the
Carrera only with the widened Turbo-Look body, and the 18-inch pair needs the
25 mm rear spacer on the Turbo-Look and Turbo.

The Pauter rod is an aftermarket part, recorded for inventory only: a connecting
rod is a highly loaded engine part, so no geometry or manufacturing file is
produced. Pauter declares its size, its 535 g mass, 4340 steel and the 993 and
993 Turbo application. Whether it is forged or machined from billet is not
declared for this product, and that gap is a recorded limitation. Its logical
set of six weighs 3.21 kg and must not be added to an engine mass that already
contains the rods.

The [Patrick Motorsports flywheel](https://patrickmotorsports.com/products/flw96410223931lwpms)
is a single-mass conversion for the 993 Carrera and Turbo. The 240 mm
dimension refers to a compatible disc. Flywheel diameter remains unknown.
The [conversion kit](https://patrickmotorsports.com/products/clu964100smfcpms)
names the same product. The [clutch package](https://patrickmotorsports.com/products/pkg964993rslwckpms)
groups a pilot bearing with its 11 lb flywheel. Keep the declared product
mass separate from any bare rotor, package or original vehicle mass.
The crank flange, pilot seat, fastener pattern, stack height and ring gear
still need independent measurements on the chosen gearbox configuration.

[Aasco 106413-11](https://www.aascomotorsports.com/products/993-n-t-part-106413-11)
is a separate alternative for the 1996–98 non-turbo 993 with a 3.6 L M64,
G50 six-speed and OBD II. On 2026-12-27 the manufacturer page listed 14 lb.
An older search snapshot of the same URL showed 13.6 lb without a traceable
revision. The difference and which items each weight includes remain unresolved.
Exclude both flywheels from vehicle mass and keep their hardware separate.

Aasco names the [HS9565 replacement surface](https://www.aascomotorsports.com/products/hs9565).
Its nominal 240 mm designation differs from its listed 9.5 in outside diameter
(241.3 mm). The diameters and 12 holes describe the insert alone. Flywheel
diameter, crank bolt pattern, clutch pairing and fit remain unverified.

For the standard headlamps, [Kat 017, page 648](https://a.storyblok.com/f/332100/f97ce31af4/kat017-e-911-98-katalog.pdf#page=648)
lists four H1 lamps at position 4 of 905-00. [Porsche Classic](https://shop.porsche.com/gb/en-GB/p/replacement-bulb-box-PCG96810001-B/PCG99310001)
confirms 12 V and 55 W. This comparison excludes M601 Litronic.
[Philips](https://www.documents.philips.com/assets/20230914/5faee3aa29344f258ab8b07d0186ae13.pdf#page=4) gives a net 6.255 g per lamp for order
82985660. The [2022 catalogue](https://www.philips.co.uk/c-dam/b2c/en_GB/experience/automotive/led-headlights/brochure/EN-EN_Philips_Lamps_LEDs_Catalog_2022_LR.pdf#page=18) also uses 12258PRC1 for
order 47518360. Keep the two codes separate.

The [H1/2 normal production column](https://unece.org/DAM/trans/main/wp29/wp29resolutions/ECE-TRANS-WP29-1127e.pdf#page=18) supplies nominal filament
dimensions only. The bulb envelope and socket position remain unknown.
There is no evidence for a Philips installation, so no lamp instance
or mass enters the vehicle graph.

For the front fog lamps, [Kat 017, page 650](https://a.storyblok.com/f/332100/f97ce31af4/kat017-e-911-98-katalog.pdf#page=650)
lists two H3 bulbs at position 31 with the two housings at position 30.
[Philips](https://www.documents.philips.com/assets/20230914/0f1f29d427284a45a92ab07d0181cfab.pdf#page=2) identifies order 77872730 as a 12 V, 55 W front
fog lamp and [describes its coating](https://www.philips.co.id/c-p/12336WVS2/weathervision-headlight-bulb). The
[H3/3 sheet](https://unece.org/DAM/trans/main/wp29/wp29resolutions/ECE-TRANS-WP29-1127e.pdf#page=22) gives 18 mm for e. It gives only a minimum for f.
Philips lists the ECE marking as N/A. The catalogue establishes neither
a supplier pairing nor approval for this vehicle.

The [993 spare kit](https://shop.porsche.com/gb/en-GB/p/replacement-bulb-box-PCG96810001-B/PCG99310001) names one W5W side indicator spare and excludes
Litronic. [Kat 017, page 651](https://a.storyblok.com/f/332100/f97ce31af4/kat017-e-911-98-katalog.pdf#page=651)
lists two 12 V, 5 W lamps under 999 631 032 90. [Philips](https://www.documents.philips.com/assets/20230914/6fa3e1176130436da245b07d0185bfd5.pdf#page=2)
gives 1.13 g net per bulb. [Winparts](https://www.winparts.eu/car-lights/car-bulbs/c1020/philips-vision-w5w/p107345.html)
and [Hartje](https://meinhartje.com/en/philips-glass-base-bulb/15402829) identify a glass base for EAN 8711500490902.
The [W5W/1 sheet](https://unece.org/DAM/trans/main/wp29/wp29resolutions/ECE-TRANS-WP29-1127e.pdf#page=175)
gives 12.7 mm nominal for e. Its maximum length and diameter are limits.
No Philips installation or mass enters the vehicle graph.

[DENSO](https://www.denso.com/global/en/products-and-services/automotive-service-parts-and-accessories/plug/catalog/pdf/catalog_5_europe.pdf#page=35)
lists twelve K22PBR-S plugs for the 3.6 Carrera E-993 from November 1993.
[Row 275](https://www.denso.com/jp/ja/products-and-services/automotive-service-parts-and-accessories/plug/pdf/partnumber.pdf#page=4)
identifies stock 5062, nickel electrodes and a 0.85 mm gap.
[Arnold Clark](https://www.arnoldclarkautoparts.com/products/denso-spark-plug-k22pbrs)
lists 43 g net, 3 g packaging and 46 g gross. Its cross-reference matches
999 170 183 90 in [Kat 017, position 22](https://a.storyblok.com/f/332100/f97ce31af4/kat017-e-911-98-katalog.pdf#page=598).
Supplier identity on an actual car and installation remain unverified.

The same E-993 Carrera row lists two alternatives for those twelve positions.
DENSO identifies [IK22, stock 5310](https://www.denso.com/jp/ja/products-and-services/automotive-service-parts-and-accessories/plug/pdf/partnumber.pdf#page=1)
and [VK22, stock 5610](https://www.denso.com/jp/ja/products-and-services/automotive-service-parts-and-accessories/plug/pdf/partnumber.pdf#page=8)
with a 0.8 mm gap. Arnold Clark reports 43 g net per plug for both
[IK22](https://www.arnoldclarkautoparts.com/products/denso-spark-plug-ik22)
and [VK22](https://www.arnoldclarkautoparts.com/products/denso-spark-plug-vk22).
Both listings give a packing unit of one alongside separate package
quantities of four for IK22 and ten for VK22.
Keep all three alternatives out of vehicle mass totals.

## Wheel and hub evidence still missing (#485)

Match each [interface](../catalog/twins/twin-993-wheel-hub-interfaces-0001.json)
by vehicle year, body, axle, side, brake package and wheel marking. Keep
the [17-inch](../catalog/assemblies/asm-993-fuchs-17-wheel-set.json) and
[18-inch](../catalog/assemblies/asm-993-fuchs-18-wheel-set.json) cases separate.

| Interface | Fuchs type | Scope of the proposed comparison |
|---|---|---|
| `IF_FRONT_17_HUB` | 37024.013 | Widened Carrera (E42). Narrow body application unresolved |
| `IF_REAR_17_HUB` | 37026.013 | Same E42 car, paired with 37024 on the front axle |
| `IF_FRONT_18_HUB` | 37027.011 | Carrera. Record any Turbo or Turbo-Look case separately |
| `IF_REAR_18_HUB` | 37028.011 | Carrera. A 25 mm rear spacer on Turbo or Turbo-Look adds two interfaces |

All four rows lack independent wheel and host evidence for `HUB_PCD` (hole
and stud positions), `HUB_CENTERING_DIAMETER` (both diameters and limits),
`HUB_BOLT_SEAT_GEOMETRY` (seat profiles and available engagement),
`HUB_CONTACT_FACE` (planes and offset) and `BRAKE_CLEARANCE_ENVELOPE`
(caliper and swept inner rim and spoke surfaces). The STEP cylinders omit
the surfaces needed to bound interference. Keep these checks at `missing_data`.

For each side, request authorised drawings or repeat measurements in mm,
with datum definitions, instrument and calibration, uncertainty, applicable
tolerances, source revision and independent review. The outboard axis
reverses across the car. Resolve handedness before registration. A reflection
is invalid as a rigid transform. Require a positive margin after uncertainty
and an approved validation plan and professional [safety review](SAFETY.md)
before any fit claim.

## Mounting relations

An assembly may carry `mounting_relations`. A relation is recorded only when a
source confirms it, and it names the instances, the counterpart (a component or
a named interface such as `front_wheel_hubs_unpositioned`), the fastener and the
tightening torque. A count or a torque that no source gives stays `null`.
`scripts/validate_components.py` checks that every cited source is listed by the
assembly, that a `SRC-` id resolves to `catalog/sources/` with the same URL, that
a record-local source id also defined by a member component names the same URL,
that a fastener count, inferred one fastener per hole, equals a sourced count
parameter of the component, that a torque cites at least one measurement value
and equals it (unit, value, thread, source, and no raw OCR), and that a twin
interface link resolves to a fastener interface whose components include the
derived geometry file of every member (for the wheels, this ties the link to the
axle and the size). An instance is listed once per relation.

First relations: each Fuchs wheel is fastened to its hub with series wheel nuts,
M14x1.5 with a 28 mm spherical collar, at 130 Nm. The wheel approvals give the
nuts and the torque; the workshop manual gives the same torque
(`MNL-TORQUE-0134` front, `MNL-TORQUE-0155` rear, `MNL-TORQUE-0168`). The count
of five nuts per wheel is inferred from the sourced five-hole pattern, one nut
per hole; no source states it directly. No relation
is recorded for the connecting rods: their bolt size and torque are not sourced.
These relations are documentary. They allow no spatial check and are not a
fitting instruction.

The 17-inch Michelin Pilot Sport PS2 N3 tires are candidates well identified by
Porsche and Michelin. They are not admitted yet: the available masses come from
sellers and vary, and the exact material construction of these references is not
given in the manufacturer documents retained.

The first braking batch is also qualified but not admitted. Brembo and ATE
cross-check the dimensions of the Carrera front discs; ATE gives the associated
Porsche part numbers, and Brembo also documents the rear disc. None of the
retained manufacturer documents, however, publishes the net unit mass or a
complete material grade. The details and the exit gate are recorded in
[the German-language braking research](research/phase-2-german-braking.md).

## Acquisition queue

The next batches are researched by subassembly: wheels and tires, braking,
standardised bearings and seals, drivetrain, engine, body, interior. An
incomplete record stays in the source register or in a research issue; it does
not receive a fake default weight or material.
