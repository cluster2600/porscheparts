# 993 Turbo · AWD and suspension

27 December 2026 · Private Mac build · Open the offline viewer (`index.html`) · Preview (`Layout.png`) · Quick Look (`993-AWD.usdz`) · OpenUSD (`993-AWD.usdc`) · GLB (`993-AWD.glb`)

**Use for reference and packaging review only.** This study adds the AWD route, wheel ends and suspension layout to the [Swiss 1PF316 reference](../993-turbo-20261226/job/profile.json). The previous body and drive study (`../993-turbo-20261226/body/993-Turbo-3D.html`), 993 floor drawing (`../993-turbo-chassis-20261227/index.html`) and 964 donor inspection (`../993-turbo-20261227/index.html`) retain their own evidence and coordinate systems.

Select **Front** or **Rear**, then **Wheels off** to inspect the links. Drag to turn, scroll to zoom or use the arrow keys, +, − and Home with the canvas focused. The **Body** slider overlays the earlier photo reconstruction of a museum Turbo. It includes an artificial lower closure. Selecting a view hides this overlay again. The 76 mesh groups in the 3D exports exclude the photo body. **Play** advances the numerical replay while the component drawing stays still.

## What sets the dimensions

Model values and unknowns (`evidence.json`) · 57 catalogue records (`parts.csv`) · [Base vehicle sources](../993-turbo-20261226/sources.md)

The ground origin is under the front axle centre. X points forward, Y left and Z up. The wheelbase is 2,272 mm. Values in the table use millimetres except where marked.

| Quantity | Front | Rear |
|---|---:|---:|
| Axle X | 0 | −2,272 |
| Ground track | 1,411 | 1,504 |
| Tyre | 225/40 ZR18 | 285/30 ZR18 |
| Nominal unloaded diameter | 637.2 | 628.2 |
| Wheel and offset | 8J × 18 ET52 | 10J × 18 ET40 |
| Half track plus ET, wheels upright | 757.5 | 792 |
| Disc OD × thickness × total height | 322 × 32 × 72 | 322 × 28 × 68 |
| Disc centring diameter | 103 | 103 |
| FAG bearing ID × OD × width | 42 × 75 × 37 | 45 × 85 × 47 |
| Stabiliser diameter | 22 | 21 |
| Toe-in per wheel for display | +2.5′ | +10′ |
| Camber for display | −20′ conditional | −1°10′ |

- **Wheels.** PorscheFanatics tyre approvals (local source), handbook WKD 993 030 96 p.129, [Porsche Classic summer approvals p.10](https://files.porsche.com/f/332100/4b3ae76046/summer-tyres-classic-20210924-schwarz-en.pdf#page=10) and PET pp.286–287 support the summer sizes. The drawing uses ET40 at the rear. ET65 with a 25 mm spacer is a separate option. The winter track and ET give the same upright plane arithmetic. Tyre diameter uses the 18-inch seat plus twice the nominal sidewall. The drawing rests the tilted, unloaded tread on Z = 0. Actual hub faces, loaded heights, deflection and rolling radii remain unmeasured.
- **Discs.** [ATE approval p.2](https://www.ate.de/media/2315/abe_24_0132_0163_2_u_0132_0164_2_de.pdf#page=2) ties front references 993 351 045 10 and 046 10 to the Turbo 4. [Porsche Poitiers](https://www.boutiqueporschepoitiers.fr/produit/99335104510/) gives the front height, centring diameter and 130 mm bolt circle. [Brembo](https://www.bremboparts.com/europe/en/catalogue/porsche-911-993-3-6-turbo-4/000004672-1) lists the standard rear disc. Disc height runs inboard from the nominal wheel mounting plane. The friction ring midplanes sit 56 and 54 mm inboard respectively. Hat profiles, vents, studs, caliper position and pad clearance are illustrative.
- **Bearings.** The [FAG vehicle table p.330](https://eurobearing.eu/wp-content/uploads/2025/07/FAG-Automotive-Wheel-Bearings-Catalogue-PDF.pdf#page=330) specifically lists the 300 kW 993 Turbo 4 for March 1995 to September 1997. Front kit 713 6122 80 maps to 999 053 041 03. Rear kit 713 6122 90 maps to 999 053 055 02. See the [OE index p.482](https://eurobearing.eu/wp-content/uploads/2025/07/FAG-Automotive-Wheel-Bearings-Catalogue-PDF.pdf#page=482) and [dimension table p.519](https://eurobearing.eu/wp-content/uploads/2025/07/FAG-Automotive-Wheel-Bearings-Catalogue-PDF.pdf#page=519). The OE index also lists rear kit 713 6122 70 with the same sizes. [Schaeffler p.75](https://www.schaeffler.com/remotemedien/media/_shared_media/03_worldwide/02_websites_worldwide/japan_1/aam_jp/AAM__2017.pdf#page=75) confirms that alternative. [FVD](https://www.fvd.net/en-us/shop/wheel-brg-rear-85-x-42-x-47-mm-99905305502~p264405) lists 42 mm for the rear bore. The model uses the vehicle-specific FAG row and 45 mm, consistent with the [SNR listing](https://partworks.de/1x-Wheel-bearing-for-PORSCHE-928-993-964-996-997-Carrera-turbo-99905305502). Bearing positions, installed revisions and seats remain unverified.

## Catalogue and suspension

The build checks every item and part number against its page in [Porsche Classic PET Kat 017](https://files.porsche.com/f/332100/f97ce31af4/kat017-e-911-98-katalog.pdf), counted from the cover of the local PDF (local source). The 24 previous entries and 33 additional entries include alternatives. Of 57 entries, 55 match the PorscheFanatics export (`../993-turbo-20261226/body/pf-all.csv`) by number, plate and position. The two missing keys are 964 421 012 AX on 301-10/1 and 993 331 131 05 on 501-00/9. The latter appears at position 8. Only the two brackets 993 375 023 00 and 993 375 313 01 have explicit Turbo tags in this selection. Shared PET ancestry limits independence. These records cannot identify the parts fitted to one car.

PET plates 401–403 support the front wishbone, strut, carrier, steering rack and tie rods. The rear follows [Porsche's LSA multi-link description](https://newsroom.porsche.com/en/products/porsche-911-innovations-production-anniversary-13743.html) and PET 501–502. Local PorscheFanatics manual entries (local source) identify the subframe and toe, camber and caster links. No OCR torque values were used. The catalogue gives separate rear shaft options through MY96 and from MY97.

The [1997 Turbo front service transcription](https://workshop-manuals.com/porsche/911_turbo_awd/f6-3600cc_3.6l_sohc_twin_turbo/maintenance/alignment/system_information/specifications/suspension_height/page_283/) gives +5′ ±5′ total unpressed toe and 5°20′ caster (+15′/−30′). Front toe is divided equally for display. The camber entry reads 20′ ±10′ without a reliable sign. The negative sign comes from the 993 family booklet, printed pp.95–97 (`review/booklet.pdf#page=52`). The [rear table](https://workshop-manuals.com/porsche/911_turbo_awd/f6-3600cc_3.6l_sohc_twin_turbo/maintenance/alignment/system_information/specifications/suspension_height/page_285/) gives +10′ ±5′ per wheel and −1°10′ ±15′ camber. These are comparison settings. The steering axis is unknown.

[Turbo service heights](https://workshop-manuals.com/porsche/911_turbo_awd/f6-3600cc_3.6l_sohc_twin_turbo/maintenance/alignment/system_information/specifications/suspension_height/) are 174 ±10 front and 157 ±10 rear at DIN kerb with full tank, spare and tools. The [front datum](https://workshop-manuals.com/porsche/911_turbo_awd/f6-3600cc_3.6l_sohc_twin_turbo/maintenance/alignment/system_information/service_and_repair/standard_model/page_289/) is the bottom of the outer crossmember-to-body bolt head. The [rear datum](https://workshop-manuals.com/porsche/911_turbo_awd/f6-3600cc_3.6l_sohc_twin_turbo/maintenance/alignment/system_information/service_and_repair/standard_model/page_290/) is the underside rear mating face of the suspension subframe. Left-to-right difference is limited to 5 mm and the difference between axle mean deviations from target to 10 mm. Neither datum gives a hub height. Market and suspension option remain unresolved.

The [scanned technical booklet](https://raw.githubusercontent.com/anstack/anstack.github.io/master/static/993/Technical%20-%20993%20Technical%20Specification%20Booklet.pdf#page=65) confirms a conflict in the [earlier floor study](../993-turbo-chassis-20261227/README.md). R appears to connect P12 and P22 in the drawing on printed p.110. The table on p.111 repeats P19–P22 for P and R with different distances. The P12 construction remains conditional. No suspension point was registered to that drawing or to the 964 C2 scan.

## AWD and shaft speed

[Porsche's AWD history](https://newsroom.porsche.com/en/history/porsche-all-wheel-drive-milestones-lohner-porsche-cisitalia-racing-car-carrera-4-viscous-coupling-porsche-traction-management-ptm-911-turbo-15046.html) describes direct rear drive with a speed-sensitive viscous coupling to the front. PET pp.155, 174, 191 and 193 identify a central tube candidate 964 421 012 24, rear G64.51 final drive, coupling 964 339 021 01 and front Z64.20 alternative for MY96 onward. Both reference final drives use 31 teeth over 9. The [central tube listing](https://www.boutiqueporschepoitiers.fr/pieces/911-classic/993/1994/301-010/) gives no reliable installed length or flange axes.

Shaft speed series (`shaft-speeds.csv`) uses all 445 rows of the saved GPU drive (`../993-turbo-20261226/gpu993/drive.csv`) and the original assumed 1.94 m rollout. For straight rolling without slip, rear wheel rpm equals road km/h × 60 ÷ 3.6 ÷ 1.94. Multiply by 31/9 for the rear pinion. Divide that result by 1 + δ for the front pinion, where δ is the fractional difference in front rollout relative to rear. The viewer reports rear minus front.

At the final sample of 255 km/h, equal rollout gives 7,545.8 rpm at both pinions. With +1% front rollout, front speed falls to 7,471.1 rpm and the difference reaches +74.7 rpm. This is a sensitivity example at the replay cutoff. It supplies no top speed, coupling torque, temperature, traction or axle load. Multiplying rear pinion speed by each selected tooth ratio reproduces engine speed within 0.000001 rpm across 400 engaged samples. The remaining 45 shifts retain blank engine speed. This checks the arithmetic against the same drive model. Physical validation requires independent measurements.

## Checks and reproduction

The assembly checks all four tyre centres, ground contact of the unloaded drawing, diameters, widths, angles recovered from the mesh, rotor face position, total height, centring and bearing envelopes. It reads back each triangle and position in both GLB and USD and compares the USDZ payload with the USDC. USD uses millimetres and Z up. GLB uses metres and maps XYZ to X, Z, −Y. The browser rounds positions to 0.125 mm for display. None of these numerical checks measures vehicle accuracy.

Rebuild in a fresh private sibling directory. Copy [references.py](references.py), [layout.py](layout.py), [assemble.py](assemble.py), [viewer.html.in](viewer.html.in), this README, Layout.png and the review subdirectory. Keep the three prior builds and the PorscheFanatics and PET inputs in their original locations. Poppler, USD tools and cached Python packages are required. The build writes its outputs into the script directory. Run without Python optimisation so the checks remain active.

```sh
umask 077
uv run --offline --no-project --with numpy --with scipy --with trimesh --with usd-core python -B assemble.py
usdchecker 993-AWD.usdc
usdchecker --arkit 993-AWD.usdz
```

**Remaining geometry.** The rack, links, springs, housings, engine symbol and shaft routing show connectivity. Their illustrated coordinates are unsuitable for fit, motion, collision, fabrication or CFD. A calibrated survey of the same Turbo under recorded load must tie the wheel faces, suspension pivot axes, subframe seats, tube flanges and engine/transmission mounts to common chassis datums. Retain independent checkpoints to measure registration error. Coupling behaviour also needs measured torque versus speed difference and temperature.
