# 993 Turbo · Quarter-window induction study

Bridge and engine (`Vehicle.html#bridge`) · Window detail (`Vehicle.html#scoops`) · Deck section (`Vehicle.html#bay`) · Earlier car (`../993-turbo-realism-20261230/Vehicle.html`)

**Design decision.** Keep the 3.6-litre M64/60, its air cleaner and its charge-air cooler. Use the Singer / Williams DLS as a visual reference for the inlets. The display stops at the central carbon envelope. The model data (`vehicle.json`) leave the engine connection, airflow, measured interfaces and power change unset.

Rear view of both inlet windows and carbon bridge (`Ducts.png`)

## Evidence used

| Evidence | What it supports | What remains open |
| --- | --- | --- |
| Supplied image 1, side rendering | A triangular surround with its inlet recessed into the aft end. The branch runs inward and turns down toward the engine. | Perspective, scale and offset from the 993 rear axle |
| Supplied image 2, rear rendering | A broad continuous crosspiece with two vertically stacked openings. A narrow bright return surrounds the lower opening. | Wall sections, interior dividers and outlet |
| Supplied image 3, display engine | Window moulding, recessed glass, dark carbon surface and the relationship to the fan. A broad upper box differs from the exposed centre in the renders. | Revision and compatibility with the Turbo |
| [Top Gear, Singer and Williams](https://www.topgear.com/car-news/big-reads/it-911-reimagined-singer-and-williams) and [engine announcement](https://www.topgear.com/car-news/classic/singer-will-work-williams-build-a-500bhp-911-engine) | The 4.0-litre naturally aspirated DLS uses rear quarter inlets and carbon induction hardware. | No 993 Turbo adaptation dimensions |
| [Jalopnik, detailed inspection](https://www.jalopnik.com/lose-yourself-in-the-details-of-singer-and-williams-rew-1828620119/) | The side tubes pass through cabin space. The roof channel has a separate aerodynamic purpose. | Internal partition, supports and seals |
| [Porsche PET, plate 107-45, pp. 105–106](https://files.porsche.com/f/332100/f97ce31af4/kat017-e-911-98-katalog.pdf#page=105) and local transcription (`pet.csv`) | One cooler 993 110 330 53, guide alternatives ending 340 53 / 340 54, gasket 993 504 325 04, left pressure hose and band widths 12 and 9 mm. | Fitted guide revision, exact profile, fin pitch and right-side routing |
| [Body study](../993-turbo-20261226/body/observations.json) and engine stage (`M64.usdc`) | Outer body surface and relative placement for this study | Measured glass, inner lid, partitions and exact engine registration |

The first draft used an external scoop and narrow pipes approaching the right air cleaner. The supplied views superseded those assumptions. The current design follows the first two views for the carbon bridge and the third for the glass treatment. No third-party photograph, Singer CAD or badge is embedded.

The three supplied images are identified by SHA-256 in display order.

1. `5731222c320eb6afea0909c6ceb920657fd812c9a527e62d01fbd8e66bc463bd`
2. `79786969107cb3f4f476d2ffc056f2d0d75a197558467dbf16491306e85fb0a7`
3. `25f09748ae23ccce55f3839aea67695218f2fbbef4e6a3a6f819a9fbeea63188`

## Construction and checks

The [quarter glass](quarter.py) follows the viewer's projected window border. Each side transitions from a polished surround and rubber seat to recessed glass and a dark throat. The two elliptical ends of the [bridge](intake.py) use 64 vertices apiece. The model sets these at (−2160, ±536, 948) mm with 158 × 106 mm sections. These are design choices in the front-axle frame. None was measured on a car. The material weave is a rendering effect.

[Engine dressing](bay.py) follows the existing two core positions. It adds the perforated air guide, fins, corrugations, clamps, fan rim, blower trim and fasteners. These details partly overlap the earlier representation. The dark recess liner frames a viewer section. The lid does not articulate. The browser masks the original glazing under the new quarter panels and hides the rear deck in the engine view. The USDZ contains the intact body and superimposed concept geometry. Use the browser for transparent cutaways and the intake switch.

Side view of the proposed installation (`SideBridge.png`)

The read-back checks (`package_checks.txt`) use the assembled USDZ and the archived body surface.

| Check | Result in this model |
| --- | --- |
| Window sockets and bridge | 128 coincident edge vertices, maximum nearest-vertex difference 0 mm at exported precision |
| Window and trim | Glass inset reaches 64.06 mm and bright trim rises up to 8.50 mm relative to the reconstructed skin |
| Bridge against outer shell | Minimum vertical separation at sampled bridge vertices 35.33 mm. No inner panel thickness included |
| Bridge and charge cooler | Lowest bridge point Z 822.27 mm. Top of guide seal Z 796.92 mm. At least 25.35 mm vertical separation between these two displays |
| Vertical projection over cooler | 13,517.8 mm² over 112,285.8 mm² of exposed core in plan, or **12.04%**. This flags a possible cooling conflict. It does not predict air loss |
| Rear tyre sidewalls | Maximum Z 711.82 mm across all 601 suspension frames |
| Reference model | Body vertices and triangles, 2,404 wheel transforms, engine package, road replay, travel and circuit results retained |

The projection uses the union of upward-facing USD triangles in the XY plane. Subtract the guide footprint from the two core backings, then intersect the exposed area with the bridge footprint. It omits slanted airflow, seals and the internal lid surface.

## What a functional conversion would require

Survey the exact quarter apertures, rear bulkhead, lid and the air-cleaner entry in a common frame. Identify structural mounting stations and an isolated load path for the bridge. Record engine motion relative to the body, seal compression, water separation, drain routing and the service envelope. A filtered transition upstream of the turbochargers still needs a measured interface. The cooler is a separate part of the pressurised charge circuit. Check pressure drop and charge cooling with the closed lid before changing the performance model. No physical air path, mounting loads, flow rate or thermal benefit has been established.
