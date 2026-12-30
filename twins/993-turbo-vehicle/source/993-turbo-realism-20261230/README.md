# Porsche 911 Turbo (993) · Studio and engineering model

Open the vehicle (`Vehicle.html`) · Animated USDZ (`Vehicle.usdz`) · Engine viewer (`index.html`) · Circuit search (`index.html#electrics`) · Connector map (`index.html#locator`) · Engine clearances (`index.html#fit`) · Engine USDZ (`M64.usdz`)

This private Mac build continues the [whole-car study](../993-turbo-vehicle-20261230/README.md). It uses a Swiss 1PF316, 408 PS M64/60, G64.51 manual, left-hand drive and a MY97 reference. The individual build date, serials, options and installed harness revisions remain unknown. The model supports visual inspection, diagnostic research and sensitivity studies. No physical fit or electrical continuity has been established. Do not use these estimates for repair, wiring, fusing, machining or safety decisions.

Red front three-quarter render from the offline viewer (`Studio.png`)

## Studio views

**Open the interactive car (`Vehicle.html`)** and select **Enlarge** for the large view. Drag to orbit, scroll to zoom or use the keyboard arrows, plus, minus and Home. Five colour samples, tinted glazing, light switches, reflections and cast shadows are available locally. They illustrate surface appearance. The colours and lighting are uncalibrated. Front in red (`Studio.png`) · Rear in blue (`Profile.png`) · Front wheel (`vehicle-Wheel.png`) · Controls (`Instruments.png`).

- **Exterior.** The [finish generator](../993-turbo-intake-20261230/finish.py) reads the front features (`../993-turbo-20261226/body/features.csv`) and panel traces (`../993-turbo-20261226/body/seams.csv`) from the earlier museum study. It projects the bonnet, door seams, indicator insets and fuel flap onto the triangle surface. The left and right treatments assume symmetry except for the fuel flap. The lamps use the photographed centres and pole direction. The trim includes wipers, repeaters, a model-name plate and handles. [Rear lamp and grille notes](../993-turbo-intake-20261230/tail.md) describe the separate tail treatment. The wheel cut-outs, roof and mirrors inherit the source silhouette errors. Paint and glazing hide the missing photographic colour samples. The original study (`../993-turbo-vehicle-20261230/Vehicle.html`) keeps the colour evidence visible.
- **Wheel.** This preset focuses on the front right. In **Acceleration replay**, set the speed to **0.02×** and press **Play pull** to inspect the spokes, rotor and fixed caliper. [Wheel and brake geometry](../993-turbo-intake-20261230/rims.md) keeps the four animated carriers. In the browser the 44 rolling groups rotate about their own static hub axes before each suspension transform. Each revolution corresponds to one effective rolling circumference from the nominal road model. The rotation assumes straight travel with no slip. At higher speeds the screen can alias the motion. Rack and suspension controls are independent of this calculation.
- **Cockpit.** [Cabin references](../993-turbo-intake-20261230/cabin.md) include the instrument layout in the local handbook. The speedometer and tachometer track the road replay. During each gear change the tachometer interpolates across the gap for display only. Underlying unloaded engine values remain blank. The dashboard view hides seats and door cards. Use **Cutaway** to see the seats, shift lever and door trim together.
- **USDZ.** The model contains the new details, preview materials, engine animation and suspension motion. The studio lights, tinted glass pass, alternative colours, wheel spin and gauge replay use WebGL in the HTML viewer. The front and rear visual trim, cockpit and revised wheels are rendering geometry. None of these additions is a surveyed attachment, optical model or approved functional replacement.

The package checks (`package_checks.txt`) compare all body and mirror positions and triangle indices with both PLY files, all 2,404 carrier matrices with the suspension USD, and the drive, travel, circuits and route results with the earlier assembly. The offline browser checks (`vehicle_browser.txt`) cover the interactive controls. The clearance screens below use the earlier numerical envelopes and centrelines. They do not test the new trim solids or establish physical fit.

Blue rear three-quarter view (`Profile.png`)

## Inspect the assembled vehicle

The standalone stage (`Vehicle.usdc`) and USDZ (`Vehicle.usdz`) include the photo-derived exterior, running gear and animated engine. The offline viewer draws 813 mesh objects. In the browser (`Vehicle.html`) switch between the seven views, drag to orbit, scroll to zoom and use the steering and travel presets. The transparent exterior places the cables in context. Select a plug to see its numbered cavities. Each cavity opens the exact terminal records. The engine viewer (`index.html`) retains the detailed systems and local-frame attachments. The system register (`vehicle.json`) lists the knowns and gaps for 20 systems.

Engine, powertrain and cabin with shell removed (`vehicle-Cutaway.png`)

**Registration.** Coordinates are in millimetres from the front axle on the ground plane. X points forward, Y left and Z up. The 26 body references (`mounts.csv`) are estimates. A translation of (−2667.77, 0, 392.92) aligns the midpoint of the illustrative engine carrier tabs with P16. The tabs use ±361 mm while P16 uses ±374 mm. This leaves **13 mm per side**. The engine stays at unit scale. The crank and estimated rear drive output centres differ in height by about 77 mm. The crank and differential are separate axes. Neither value verifies the gearbox interface.

The exterior (`../993-turbo-20261226/body/993-Turbo-3D.html`) derives from museum photographs by Valder137. Credits and source pages are embedded in the stage and retained with the [body study](../993-turbo-20261226/body/observations.json). There is no measured inner surface. The dashboard, seats, casing, front drive, battery cable, fuel and oil volumes and body loom paths are schematic. The under-seat controller and front cooler have been repositioned. Some remote lines, fittings and the local tank illustration remain exclusively in the engine viewer. A displayed line ending near a component does not establish a union. The [964 scan audit](../993-turbo-intake-20261230/scan_audit.md) retains 1,345 probes (`scan_audit.csv`). A band across two line-like surfaces offers a routing clue only.

**Motion.** The USD timeline presents one slow 720° engine cycle alongside a separate 600-interval suspension sweep at 30 frames per second. The browser samples every fifth frame, yielding 121 poses and 484 corner checks (`travel.csv`) against the wheel transforms. The wheel-centre tolerance for file agreement is 0.001 mm. The phases are illustrative. The [independent suspension study](../993-turbo-damper-20261229/README.md) retains every computed position, including the extended range outside the assumed comparison stroke. The front rim, rear spring and rear arch checks still fail in parts of that sweep. The actual stops, joint plunge limits, flexible bushings, loaded tyre shapes and rear link surfaces remain unknown.

**Road replay.** The 445 samples (`road.csv`) run from 39.83 to 255 km/h in 28.776 seconds. This is a rolling full-load calculation. Each of the 400 engaged samples links the engine curve to ratio, wheel rpm, available thrust, resistance, acceleration, K16 speed, charge temperature and oil heat. Force times speed is checked against brake power times transmission efficiency before the grip limit. The five shifts each last 0.25 seconds and use free coast. No engine data are assigned during shifts. The mixed-reservoir calculation accumulates 27.526 seconds under load and holds the state through each shift. The three final reservoir estimates are 82.6, 91.5 and 100.6 °C. Halving the integration step changes the sampled reservoir results by less than 0.04 K. This checks integration error only. Oil heat input, airflow and net delivery are assumptions. The road calculation and suspension sweep have independent clocks.

## Vehicle route checks

- The 36 body wiring guides (`corridors.csv`) and two oil lines use estimated paths and 13 and 16 mm display diameters. The three additional vent paths (`body_vents.csv`) extend F to a left rear canister envelope and show crankcase and intake connections to the right rear tank region. These display diameters are 14, 20 and 18 mm, respectively. The canister silhouette uses the catalogue clamp diameter as a visual cue. The tank unions and engine-side oil level cable folded into the local engine illustration are omitted from the car. The tyre screen (`wheel_guides.csv`) checks 411,804 guide and pose combinations. At each of 10,044 discrete wheel positions it minimises distance along each segment to the solid tyre cylinder by bisection of the squared-distance derivative, then subtracts the guide radius. Right-side wheel states reflect Y and reverse rack sign. Every hub is reconciled against the corner export (`../993-turbo-damper-20261229/corners.csv`). A negative result indicates overlap, with the magnitude capped at the guide radius. This does not bound intermediate poses, deformation or uncertainty.
- The initial left lamp route (`wheel_guides_before.csv`) intersected the tyre envelope at 60 positions. The two initial cooler paths (`oil_guides_before.csv`) intersected it at 1,672 and 2,081 positions. After moving the estimated paths inboard, the minimum model gaps are 64.31 mm for the left lamp and 51.63 mm for the closer oil line. The smallest overall guide gap is **29.60 mm**, at the right rear oil-level lead at +80 mm bump.
- Static guide checks (`vehicle_pairs.csv`) include 820 guide pairs and 3,854 guide-to-engine pairs against 94 visible engine paths. We separated connector branches, changed the right sill route and revised the engine bay approach. Earlier paths (`corridors_before.csv`) and earlier checks (`vehicle_pairs_before.csv`) record 11 interior overlaps in the original 38-guide study. The new study also includes the three vent lines and omits the displaced oil-level run. After revision, 85 pairs overlap near junctions or ends. Ten are too short to assess after trimming. None of the other 75 has a remaining interior overlap after the same trim described below. The test excludes panels, hot surfaces, connector solids, retainers and dynamic movement of the engine and harness. See screen results (`wheel_checks.txt`).

## Electrical system

Engine wiring and displaced controller (`electrical.png`)

Choose **Electrical** to rotate the harness. Use the branch selector to inspect a run and **Show connections** to see its neighbours. In circuit search (`index.html#electrics`), click a number in the DME index or search for a component, X60, K11 or a fuse. The 88 positions form a lookup table. They do not show the connector face. Use **Clear** to return to all systems.

- **54 3D branches** use 286 model points (`bundle_stations.csv`). The branch list (`bundles.csv`) covers ignition, injector plugs, sensor leads, actuators, charging, supply, returns and the DME connection. Colour separates display groups. Only the corresponding circuit records supply conductor colours and copper areas. Junction coordinates do not imply splices. The DME, vehicle boundaries and tank are displaced. No cut lengths, harness clips, service loops or body pass-throughs are qualified.
- **1,115 distinct records (`circuits.csv`)** include 599 with colour and area and 306 with those fields plus both terminal fields. Repeated terminals, alternate equipment, comparison cases and partial segments prevent counting these as separate car wires. A pin function alone does not establish its far-end cavity. The 3D links show the associated branch, including relay-controlled equipment where noted.
- **53 of 88 DME positions** carry a function in the reference lists. The 57 rows include 42 diagram entries, two test-based choices, four terminal references and nine function-only assignments. Pin 9 is Japan only. Pin 7 stays unassigned. P0236 traces pin 57 via X60/4 to the boost control valve at terminal 2. P0444 traces pin 61 via X60/19 to purge valve terminal 2. Select a pin to follow [MY97 workshop segments](../993-turbo-intake-20261230/conflict_traces.csv) through matching numbered connectors. The traversal excludes comparison and option branches.
- **92 locations** comprise [25 plugs](../993-turbo-intake-20261230/plug_grid.csv) indexed using the [late MY96 plug index](https://charm.li/Porsche/1996/911%20Turbo%20AWD%20F6-3600cc%203.6L%20SOHC%20Twin%20Turbo/Repair%20and%20Diagnosis/Diagrams/Electrical%20Diagrams/Diagrams%20By%20Coordinates/Component%20Index/Plug%20Connection%20Index/Late%20Models/) (P96 / PL96L), [MY97 index](../993-turbo-intake-20261230/decisions.md) (P97 / PL97) and [67 components](../993-turbo-intake-20261230/component_grid.csv) from the [vehicle indexes](../993-turbo-intake-20261230/component_grid.md). The grid uses columns 1–18 from nose to tail and rows K–R across the car. The middle letter a–e is the side-view height band. Choose a map cell or use the selector. The grid is independent of the 3D engine frame. X3 and X60 belong on the engine carrier plate. The combined body connector in the scene represents a boundary only. For X4/2 the dedicated indexes take priority over the relay legend. The model places 14-way X4/2 and 10-way X4/3 under the left seat. See [all 14 decisions](../993-turbo-intake-20261230/decisions.md) and their [data](../993-turbo-intake-20261230/decisions.csv).
- **241 displayed connector cavities (`terminals.csv`)** cover the 25 marker references. The count uses each displayed plug size, including earlier variants. Of these, 90 have at least one reference, 21 have only comparisons and 130 are untraced. A reference may still be year, option, market or steering-side dependent. X4/3, X28, X29 and X34 have no indexed terminal paths. X60 cavities 11 and 21 are untraced and 10 and 20 have comparison evidence only. Untraced positions can include unused cavities. Enter `X60 #4` in the search field to isolate one contact. Cross-check the installed connector face and applicable drawing before assigning any conductor.

Porsche grid reference with engine carrier selected (`locations.png`)

| Scope | Records | Evidence and limits |
|---|---:|---|
| [DME](../993-turbo-intake-20261230/dme.csv) | 57 | [MY96/97 pin lists, X60 and branch notes](../993-turbo-intake-20261230/dme.md) |
| [Power and instruments](../993-turbo-intake-20261230/wiring_body.csv) | 297 | [Fuses, relays, starter, charging, earths and cluster](../993-turbo-intake-20261230/wiring_body.md) |
| [Heating and A/C](../993-turbo-intake-20261230/body_extra.csv) | 33 | [MY97 drawings and climate references](../993-turbo-intake-20261230/vehicle_sheets.md) |
| [Lighting, seats, wiper and audio](../993-turbo-intake-20261230/vehicle_front.csv) | 114 | [MY97 inputs and visible ends](../993-turbo-intake-20261230/vehicle_front.md) |
| [Other systems](../993-turbo-intake-20261230/vehicle_other.csv) | 84 | [ABS, mirrors and comparison configurations](../993-turbo-intake-20261230/vehicle_other.md), including 42 comparison rows |
| [Doors and instruments](../993-turbo-intake-20261230/supplemental.csv) | 76 | [Driver window, locking, trip computer and grounds](../993-turbo-intake-20261230/supplemental.md) |
| [Controllers](../993-turbo-intake-20261230/additions.csv) | 57 | [Airbag, cruise, climate and audio references](../993-turbo-intake-20261230/additions.md) |
| [Brakes and speakers](../993-turbo-intake-20261230/brake_audio.csv) | 44 | [ABS and audio](../993-turbo-intake-20261230/brake_audio.md), including 14 cross-year estimates |
| [MY96 additional circuits](../993-turbo-intake-20261230/lighting96.csv) | 78 | [Lighting, fog, seats, washer and horn](../993-turbo-intake-20261230/lighting96.md) |
| [Workshop segments](../993-turbo-intake-20261230/conflict_traces.csv) | 106 | [Diagnostic charts, conflicts and alternatives](../993-turbo-intake-20261230/decisions.md) |
| [Grounds and continuations](../993-turbo-intake-20261230/continuation.csv) | 146 | [36 Turbo grounds and 110 Carrera comparisons](../993-turbo-intake-20261230/continuation.md) |
| [Other comparisons](../993-turbo-intake-20261230/additions2.csv) | 23 | [Carrera amplifier and clock](../993-turbo-intake-20261230/additions2.md) |

The [MY97 sheet index](../993-turbo-intake-20261230/vehicle_sheets.csv) records 33 pages, 17 different figures, 15 repeat views and one pointer. Available figures show portions of each sheet. MY96 portions add evidence. Cross-year continuations remain hypotheses. For example, the manual ABS/ABD tables cover 34 active controller positions but ten valve pairings still depend on cross-year alignment.

**Variant checks.** PET 902-20 changes the 993 607 016 engine loom from suffix 10 through 61T 02071 to suffix 12 from 61T 02072. The 993 612 173 DME harness has a separate 99TS3 71089/71090 chassis break and M150 alternative. The [later loom photo](https://www.kroonwireharnesses.com/porsche-993/porsche-993-1996/porsche-993-turbo-engine-harness-m64-60-1996-1998) helps distinguish branches, boots, eyelets and grommets. It gives no installed lengths. The [M64/60 assembly photos](https://www.freisinger-motorsport.de/en/part/26) help orient the rail, coil, inlet and airbox. No image supplies a surveyed datum.

**Still open.** F22/F23 low-beam ratings disagree across references. A retrofit bulletin cannot settle the installed rating. The circuit sheet favours the rear shift valve for climate output K11. The connector lists retain the conflicting condenser description. Litronic colours and sections vary by year. The [Turbo power-window index](https://portal-diagnostov.com/en/2020/04/13/power-windows-porsche-911-turbo-1996-system-wiring-diagrams/) identifies both motors and the second driver's switch. The [horn index](https://portal-diagnostov.com/en/2020/04/13/horn-porsche-911-turbo-1996-system-wiring-diagrams/) identifies components. Neither supplies the missing terminal pairs. Cruise servo, telephone, ABS speed source, lighting and restraint circuits also lack build-specific end-to-end evidence. The model simulates no current flow, protection or safety control behaviour.

## Mounts and hoses

24 pieces (`assembly24.csv`) · All 180 detail entries (`details.csv`) · [Parts audit](../993-turbo-intake-20261230/pet_gaps.md) · [Hose ends](../993-turbo-intake-20261230/hose_connections.csv) · Hose paths (`routes.csv`) · Stations (`stations.csv`)

| Where to look | Pieces | What changed |
|---|---:|---|
| Engine and rear bay | 11 | One vacuum grommet, five twin-hole grommets, four steering pump support screws and one disputed return clip now have estimated mounting positions. |
| Steering rack | 6 | Two hollow bolts and four seals form two pressure and return joints in a separate left-hand-drive rack view. The front-to-rear chassis spans are unknown. |
| Conditional assemblies | 7 | Inspect the two shim thicknesses individually, the intake cap and screw together, a plug terminal nut, and the M150 catalyst plug and seal together. Equipment and hole assignments vary in confidence. |

The piece register (`assembly24.csv`) gives the centre of each displayed bounding box, its host, frame and evidence limit. These centres are viewing coordinates. The engine origin is the crank midpoint in mm. Positive X points toward the flywheel, Y toward vehicle left and Z up. Rack coordinates have their own origin with no surveyed transform to the engine. The oil tank, front cooler and DME are displaced for display. The USDZ contains the engine study including the rear bay and remote illustrations. Use the browser for the rack and conditional assemblies.

Estimated hose layout (`layout.png`)

The 46 paths include 44 engine-frame runs and two rack-local lines. Their 2,715 stations carry arc distances. Twenty-six follow nominal lengths totalling 7,040 mm. For the other 20, length refers only to the drawn path.

The [22 connection decisions](../993-turbo-intake-20261230/hose_connections.csv) separate service connections, inferred routes and vehicle boundaries. The [diagram review](../993-turbo-intake-20261230/hose_review.md) traces F toward the left rear evaporative canister and the secondary-air tee 108-07/13 to the check valve and reservoir circuit. These are system destinations. Their fittings, lengths and installed positions remain open. **C and D are unassigned.** The two likely destinations are the recirculation control and the engine fresh-air flap. B may represent an alternative view of the secondary-air pilot. G appears to serve tank ventilation. Neither hypothesis justifies an extra hose. The [300 mm cleaner hose](../993-turbo-intake-20261230/hoses.md) has a provisional clutch vent destination. The front-to-rear steering spans and the lines through the five twin-hole grommets remain unidentified.

| Evidence and assumptions | Scope |
|---|---|
| [Case, fan and ignition](../993-turbo-intake-20261230/case_details.md) | Alternator shims, intake cap and screw, spark plug terminal |
| [Air and controls](../993-turbo-intake-20261230/intake_details.md) | Grommet locations, valve pilots, both 350 mm cuts and assumed ports |
| [Turbo and exhaust](../993-turbo-intake-20261230/exhaust_details.md) | Right catalyst port and the two M150 pieces |
| [Clutch, hydraulics and A/C](../993-turbo-intake-20261230/accessories_details.md) | Right wheelhouse reservoir, pump, line ends and rack joints |

## What the checks establish

- 24 mounts (`mount_screen.csv`) were compared with their listed display neighbours using the original solid meshes. The screen records the closest surface within 10 mm and flags any individual intersection over 0.01 mm³. After adding reliefs at the catalyst and rack and revising the pump screw and return clip seats, 23 pieces have a neighbour within 0.05 mm. PET1110 has a **0.867 mm model gap** to the small vacuum line. No pair exceeded the volume threshold. The closest neighbour can be another fitting. This cannot verify the load path or fit on the vehicle.
- Hose to wiring (`hose_wiring.csv`) covers all 2,376 pairs in the engine frame. Six sampled gaps are below 5 mm. Click each pair under **Clearances** to see both paths. The nearest is 107-15/23 b and the generator B+ branch at 2.348 mm. The sampling bound is 1.350 mm. Five millimetres is a review filter with no engineering acceptance value.
- Wiring pairs (`wiring_pairs.csv`) covers 1,431 combinations. The battery and generator leads, lambda pairs, oil pressure branch and throttle branch now avoid the five previous interior crossings. We routed the six ignition leads inside the side-tin lip and turned the throttle lead away from the switch screws. The remaining 72 overlapping pairs include 59 with a common point. A common station does not establish a splice.
- The continuous segment screen (`continuous.csv`) computes the minimum distance of every finite segment pair, minus both display radii. Among 4,754 same-frame pairs, no hose-to-wire overlap occurs. The minimum mixed gap is **2.34422 mm**. The 20 hose-to-hose and 72 wire-to-wire overlaps are reviewed after trimming each end by twice the sum of the two radii. Nine pairs (three hose and six wire) have insufficient length to repeat the check. The remaining 83 have no interior overlaps after trimming. Trimming is diagnostic only. Every full-path result remains in the file. Distance checks (`distances.txt`).
- Flywheel and clutch (`rotating_screen.csv`) covers all 98 engine paths. Each moving part is enclosed by its full axial cylinder about X. The smallest model bound is 3.5214 mm at the case vent. Both screens subtract the display radii and half the sampling interval for each sampled path to bound discretisation error. Neither includes uncertainty in the geometry.
- The verification log (`checks.txt`) lists 947 same-frame hose pairs at spacing up to 1 mm and 20 overlapping pairs near ends. The independent static triangle screen flags 105 hose-to-mesh and 80 cable-to-mesh pairs, including intentional joints and clamps. It records first and last sample indices within the display radius less 0.2 mm, at up to 3 mm spacing. The oil temperature lead still crosses the right cylinder seat, base ring and fins. Neither the sender position nor the final exit is established. The side panel and switch screw flags cleared after rerouting. These flags remain open. The screen skips moving parts, other routes and equipment alternatives. It may miss containment. Physical separation inside the bundles, heat, vibration and full vehicle motion remain untested.

Browser checks (`browser_checks.txt`) cover 22 views, 145 detail groups, 46 routes, 54 cable selections, all DME numbers, the location grid and six close pairs offline. The USD check (`usdcheck.txt`) and animation checks cover the package and all 241 frames. The assembly register (`assembly.csv`) and catalogue audit (`pet_gaps.csv`) include alternatives. Kinematics, lift, torque and thermal tables remain unchanged.

## Staging and evidence

| Assembly | Component and source notes |
|---|---|
| Short block, heads, timing, charge and oil path | [Base reconstruction and scan limits](../993-turbo-systems-20261229/README.md), [case joints and seals](../993-turbo-intake-20261230/hardware.md), [sender branch and shaft](../993-turbo-intake-20261230/joints.md) |
| Chain drive and mounts | [Carrier, covers, rails and tensioners](../993-turbo-intake-20261230/supports.md) |
| Accessories and output | [Pulley assumptions, fan, clutch, generator](../993-turbo-intake-20261230/accessories.md) |
| Air, fuel and control | [Intake sleeves](../993-turbo-intake-20261230/hoses.md), [injection and ignition](../993-turbo-intake-20261230/controls.md), [boost regulation, secondary air and DME](../993-turbo-intake-20261230/auxiliaries.md) |
| Exhaust | [Bank-specific silencers, guards and heating](../993-turbo-intake-20261230/outlets.md) |

Mac catalogue PDF (local source) · [Porsche Classic catalogue](https://files.porsche.com/f/332100/f97ce31af4/kat017-e-911-98-katalog.pdf) · Mac handbook (local source) · Technical booklet (`../993-turbo-estimates-20261229/review/booklet.pdf`) · Input hashes (`sources.json`)

This version uses PET 103-00 intake 993 105 409 02 and exhaust 993 105 419 52. The exhaust remains a 42.5 mm replacement reference with a 43.5 mm source conflict. PET 101-05 lists 24 studs. Plate 107-20 locates the pressure transmitter family 993 606 103 00/01 and through-1996 meter 993 606 124 01. One 993 110 330 53 cooler has two inferred core envelopes. The oil cooler belongs at the right front of the vehicle. The display uses early Turbo fan and alternator belts of 760 and 753 mm, with the later 757 mm option documented separately. The original catalogue and register remain unchanged.

The 964 rear underside, 917 case, 935 head, fan-drive cloud and 624,492-vertex impeller cloud lack a shared M64/60 datum. The five comparison records (`sources.json`) include file hashes. The impeller source has unresolved alignment. The viewer retains their comparison projections and rejects dimension transfer. The animations drive crank, rods, pistons, two camshafts, all 12 valves, springs, schematic followers, flywheel and the engaged clutch. A follower aims at the tip. Cam surface contact, coil stress, lash dynamics, belt and chain motion, turbine rotation and driveline slip are unresolved. The USD timeline is a slow two-revolution cycle, independent of speed selection.

## Engine calibration

Conditional speed and heat plots (`sweep.png`)

Simulation inputs (`assumptions.json`) · Machine-readable model (`model.json`) · [Code](../993-turbo-intake-20261230/calibration.py) · [K16 map points](../993-turbo-intake-20261230/k16.json)

The local handbook (PDF pp. 48, 124–127, 134), [Porsche's Turbo history](https://newsroom.porsche.com/en_AU/2020/history/porsche-klassik-magazine-911-turbo-technology-22533.html) and [earlier curve extraction](../993-turbo-engine-20261229/README.md) set the reference. Each of three cases evaluates 1,185 points from 800 through 6,720 rpm in 5 rpm steps. The lower boundary is a display floor. Brake torque, power, fuel power and oil heating stop outside the 1,100–6,250 rpm digitised range. The published torque curve is an **input**. The gas-path calculations do not independently predict it.

| Crank rpm | Torque N·m | Power kW | Shaft rpm per K16 | Oil supply L/min | After cooler °C |
|---:|---:|---:|---:|---:|---:|
| 4,000 | 536.6 | 224.8 | 98,017 | 35.5 | 47.0 |
| 4,500 | 540.0 | 254.5 | 99,526 | 40.0 | 46.9 |
| 5,750 | 498.2 | 300.0 | 103,227 | 51.1 | 47.4 |
| 6,250 | 437.0 | 286.0 | 102,313 | 55.5 | 46.5 |
| 6,720 | — | — | 99,993 | 59.7 | 44.8 |

The last three columns are central scenario estimates. Output digits support model comparisons, without implying measurement precision.

### Valve motion

The [Turbo .51 cam timing table](https://workshop-manuals.com/porsche/911_turbo_awd/f6-3600cc_3.6l_sohc_twin_turbo/engine_cooling_and_exhaust/engine/camshaft_lifters_and_push_rods/camshaft_engine/component_information/specifications/camshaft_timing/) specifies intake at 348–603° and exhaust at 124–365° relative to firing TDC at 1 mm lift and zero clearance. Both windows overlap for 17°. The [dial-gauge procedure](https://charm.li/Porsche/1997/911%20Turbo%20AWD%20F6-3600cc%203.6L%20SOHC%20Twin%20Turbo/Repair%20and%20Diagnosis/Engine%2C%20Cooling%20and%20Exhaust/Engine/Camshaft%2C%20Lifters%20and%20Push%20Rods/Camshaft/Adjustments/Camshaft%20Timing%20Adjustment%20Using%20Dial%20Gauge/) uses 0.10 mm test clearance for a 1.01 ± 0.04 mm intake reading at exchange TDC and specifically calls out engines 61T00500–61T00657. The engine serial and .51 versus .53 cam revision remain open.

Assuming static lost travel equal to the test clearance gives 1.11 mm at 360°. The unconstrained symmetric fit gave 1.710 mm. The updated intake opening uses quintic interpolation through the 1 mm and 1.11 mm anchors and joins the cosine-fourth closing flank with continuous first and second derivatives. Exhaust retains the symmetric assumption. [Porsche P10L training PDF p. 61](https://data.club911.net/divers/964tech/964doc.pdf#page=61) gives Carrera peak lifts of 12 and 11 mm. Those peaks, shape and seat duration are substitutes. The 721-angle lift table (`lift.csv`) retains the old intake shape for comparison.

The display clearance screen (`crown_screen.csv`) compares the proxy dome with each valve face every crank degree using 1,001 chord positions. It found 2.55 mm intake and 2.89 mm exhaust interference with the old assumed seat centre 206 mm from the crank. At **210 mm**, chosen to clear the display dome, the minimum axial gaps are 1.45 mm at 361° and 1.11 mm at 356°. This sensitivity is evidence that the earlier assumed shapes conflict. It cannot determine the true seat depth, dome, pocket or valve-to-piston clearance. Bore, valves, rods and covers still require a surveyed assembly and full interference review.

### K16 speed and charge temperature

[KKK 2467 GGA/GGB diagram](https://www.rbracing-rsr.com/turbo/TurboMaps/k16_2467.gif) · [Chart collection](https://www.rbracing-rsr.com/turbotech.html). The 1983 family chart has five digitised speed curves, with 293 K and 98.1 kPa references. Equal bank mass flow, no tract pressure losses and an assumed volumetric efficiency schedule convert manifold density and four-stroke displacement into flow per turbo. Inlet volume is corrected by √(293/T). Corrected speed is multiplied by √(T/293). Pressure cancels in the reference-volume conversion. Speed is interpolated only inside adjacent strips and beyond the chart's left boundary. Central speed first appears at 1,690 rpm. Efficiency falls back to 0.68 where the surface is unavailable, leaving the mapped efficiency field blank. The exact production wheels, losses, turbine balance, inertia, wastegate schedule and overspeed limit are unverified.

The handbook supports about 0.7 bar gauge near 4,000 rpm in fourth or fifth. The rest of the boost schedule is assumed. A [single 408 PS test account](https://rennlist.com/forums/993-turbo-forum/342190-bigger-maf-2.html) suggests 45 °C charge air at 20 °C ambient and 300 km/h. Sixth-gear kinematics put that point near 6,658 rpm, beyond rated road speed. It is a weak comparison only. Fitting that one point gives about 56.9% effective cooling under these assumptions. Ambient, heat soak, vehicle speed and airflow through the cores are not independently calibrated. The separate 4,000 rpm airflow illustration fixes 40 °C for comparison.

### Oil and heat

[P10L p. 24](https://data.club911.net/divers/964tech/964doc.pdf#page=24) gives approximately 65 L/min pressure delivery for the 964. The [secondary oil pump discussion](https://forums.pelicanparts.com/porsche-911-technical-forum/88545-more-hp-oil-cooler.html) supplies the weaker 6,000 rpm basis and 120 L/min scavenge reference. Linear speed scaling gives nominal stage capacities. Assumed delivered fractions are 95%, 82% and 70%. Scavenge capacity includes air. It cannot be added to oil delivery. The [Turbo lubrication legend](https://charm.li/Porsche/1997/911%20Turbo%20AWD%20F6-3600cc%203.6L%20SOHC%20Twin%20Turbo/Repair%20and%20Diagnosis/Engine%2C%20Cooling%20and%20Exhaust/Engine/Engine%20Lubrication/Diagrams/) and [oil pressure test](https://workshop-manuals.com/porsche/911_turbo_awd/f6-3600cc_3.6l_sohc_twin_turbo/engine_cooling_and_exhaust/engine/engine_lubrication/engine_oil_pressure/component_information/specifications/) describe operating thresholds, without a measured flow curve. Oil circuit sliders remain independent.

A separate warm pull rises from 1,100 to 6,250 rpm in 51.5 s. Each case starts at 85 °C reservoir and 20 °C ambient. Fuel energy uses air mass, assumed mixture and 44 MJ/kg. Subtract brake work and charge heat, then allocate 7%, 10% or 13% of the residual to oil. The remainder includes exhaust and direct air cooling. A mixed 11.5 L oil inventory plus 25 kJ/K coupled thermal mass exchanges heat through a flow-limited cooler. The assumed opening ramp starts at 83 °C and spans 12 K. A 110 °C threshold adds fan conductance. The 0.05 s explicit energy update was checked at 0.025 s.

| Heating case | Final reservoir °C | Modelled hot return °C |
|---|---:|---:|
| Lower | 78.2 | 105.0 |
| Central | 83.4 | 133.7 |
| Higher | 92.8 | 178.3 |

Large differences reflect the assumed oil heat share, mixture, airflow and net delivery. These are sensitivity cases, without statistical confidence bounds. Hot return is a lumped energy estimate upstream of rejection. It cannot establish actual gauge readings, head or piston temperatures, durability, or safe engine operation.

## Reproduction

Use a fresh private sibling of this folder. Copy the Python files, viewer.in, vehicle.in, k16.json, raw.csv, edition_check.csv, linked documentation, all twelve electrical input CSVs in the table, decisions.csv, plug_grid.csv, component_grid.csv, vehicle_sheets.csv and hose_connections.csv. Retain the sibling snapshots and local Mac source files. Reproduce with Python, NumPy, SciPy, trimesh, manifold3d, usd-core, Pillow, ezdxf, Playwright, Poppler, usdzip and usdchecker.

The earlier edition (`edition_check.csv`) was indexed using `python -B editions.py /path/to/E_993_KATALOG.pdf` from the [January 2010 PDF](https://porschecarshistory.com/wp-content/old/manuals/E/E_993_KATALOG.pdf). The script verifies its hash. This optional extraction can be skipped when using the included index. The 2017 Mac catalogue, prior calibration and details folders and scan inputs remain required for a full rebuild. The interactive viewer runs offline. Browser tests use the Playwright builds installed on this Mac.

```sh
umask 077
python -B sources.py
python -B pet_index.py
python -B build.py
python -B verify.py | tee checks.txt
usdchecker M64.usdz 2>&1 | tee usdcheck.txt
python -B browser_check.py | tee browser_checks.txt
python -B continuous.py
python -B vehicle.py
usdchecker Vehicle.usdz 2>&1 | tee vehicle_usd.txt
python -B vehicle_clear.py
python -B vehicle_browser.py | tee vehicle_browser.txt
python -B studio.py
python -B check_package.py
```

Package checks (`package_checks.txt`) · Whole-car assembly and thermal checks (`vehicle_checks.txt`) · Vehicle USD validation (`vehicle_usd.txt`) · Browser tests (`vehicle_browser.txt`) · Tyre and guide checks (`wheel_checks.txt`)

The files with names ending in `_before.csv` are archived intermediate screens. Rebuilding the current routes regenerates the revised geometry and current results only.

Build results (`build_checks.txt`) · Checks (`checks.txt`) · Browser checks (`browser_checks.txt`) · USD validation (`usdcheck.txt`) · Checksums (`SHA256SUMS`)

The new runs use the Mac CPU. Drive comparison (`drive_compare.csv`) replays the archived vehicle calculation. No GPU job or new vehicle validation is implied. The main prerequisites for stronger calibration are the engine serial, cam markings and measured lift trace, registered seat and crown sections, exact turbo maps or speed logs, and time-aligned boost, charge temperature, oil flow, pressure and temperature measurements from the same car.
