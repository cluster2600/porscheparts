# GT Flat Fan · Rear quarter bridge

Inspect the bridge (`index.html#bridge`) · Cooling and road speed (`index.html#cooling`) · [Pressure calculations](cooling.md) · USDZ (`GTFlatFan.usdz`) · [Installation checks](rear_intake.json)

**Keep the [fan assembly](flat_fan.md) unpowered.** The bridge is a private packaging study. The [photographic reference](../993-turbo-intake-20261230/intake.md) establishes the design direction. The internal routing, dimensions and interfaces are hypotheses. Standard, GT Sleeper and GT Alternative retain their previous geometry.

Window pipes and air cleaner in the assembled engine bay (`Bridge.png`)

## Three air paths

1. **Combustion air** passes around the two pipes in the [recessed sockets](quarter_cut.md), through the carbon bridge and down the existing right branch to the cleaner upstream of the turbochargers. The broad rear windscreen remains intact. The filter housing is a simplified envelope.
2. **Engine cooling** draws from a central rear grille guide and two separate tubes through the arms of the bridge. The tubes share the window mouths with the cleaner. Their 66 mm bores have separate walls from there to the fan. The blind tail of the bridge moves forward by up to 138 mm and up by 25 mm. The two reveals and matching bright edge remain. The tube centres finish at X −2,603, Y ±55 and Z 850 mm in the vehicle frame.
3. **Charge cooling** has two guides from the outer grille columns to the left and right intercoolers. The right guide steps inward around the decklid wiring. The [49 grille openings](grille_cut.md) now penetrate the exterior and backing. The previous lid covered the projected slots. The new deck exposes 110,098 mm² after bars and lips.

Window cooling passages with the surrounding bridge hidden (`WindowFeeds.png`)

## What changed in the delivered geometry

| Measurement from both archives | Before | Revised |
|---|---:|---:|
| Carbon bridge and drop to fan inlet | 5.96 mm | 66.67 mm |
| Shell projection over the 56,365 mm² reference fan annulus | 9,777 mm² | 0 mm² |
| Socket area available to the cleaner at Y ±536.01 mm | 26,268 mm² | 18,582 mm² |
| Combined dedicated cooling bore area there | 0 mm² | 6,832 mm² |
| Required average socket velocity at 0.494 kg/s combustion demand | 15.6 m/s | 22.1 m/s |

The projection excludes the spinner silhouette. It describes the shell alone. Both pipe outlet bores project inside that annulus. The feed walls occupy space, and the new passages reduce the area left to the cleaner by 29.3%. Pressure at the mouths must be checked with the engine drawing air.

| Guide | Grille area above inlet | Receiver area aligned with outlet | Static distance to receiver |
|---|---:|---:|---:|
| Central | 49,278 mm² | 33,276 mm² of the fan annulus | 9.08 mm to bell |
| Left | 29,209 mm² | 11,924 mm² of clear core | 9.17 mm to cheek |
| Right | 29,212 mm² | 11,217 mm² of clear core | 9.17 mm to cheek |

The [area check](cooling_check.py) uses the original slot outlines after trim, excluding the 0.01 mm cutting allowance. The right guide (`Cooling.png`) clears the lid loom by 9.68 mm. The pipes clear the inlet by 24.08 mm and the leading rail by 11.51 mm. The bridge shell and drop clear the spinner by 161.51 mm, rail by 155.39 mm, body by 17.42 mm and rear shelf by 47.31 mm. The nearest left and right cooler gaps are 147.21 and 85.24 mm. All distances use static meshes. Engine motion, tolerances and thermal growth could consume them.

## Installation evidence

The [export check](rear_check.py) replays body faces and subsets and matches the separate and combined USDZ files. It joins 128 socket edges, 64 drop edges and 64 neck edges with opposite traversal within 0.001 mm. Two new pass-through rims seat against the outer tube surfaces with under 0.0002 mm sampled mismatch. All 129 rings per pipe reproduce the two radii within 0.001 mm. A 65 mm swept probe clears the modeled walls, sockets, glass, bridge and cleaner branch. This leaves no evidence of a cap across either bore. Actual seal compression remains unknown.

The next measurements are the two window lands and frame load paths, lid hinge arc, guide seats, compliant engine joint and engine sweep. The duct load must transfer to the body and lid without using the fan or core fins as supports. No mount pattern is assigned. The open guide ends need compliant seals, drainage and debris control. The model lacks an airtight CFD domain, weatherproofing, impact evidence and measured thermal performance. See [the speed study](cooling.md) for loss assumptions and conditions that can reverse flow.
