# 993 Turbo · M64/60 wiring, connections and clearance review

Open the twin (`index.html`) · Circuit search (`index.html#electrics`) · Vehicle map (`index.html#locator`) · Inspect gaps (`index.html#fit`) · Animated USDZ (`M64.usdz`)

This private Mac build continues the [routing study](../993-turbo-routing-20261229/README.md) for the Swiss 408 PS 1PF316, left-hand drive, G64.51 manual. The year, chassis range, engine serial, options and installed harness labels remain open. The viewer keeps year and market evidence on each row. No measured assembly fit or installed continuity has been assigned. Do not use the display for wiring, cutting, fusing or restraint repairs.

## Electrical system

Engine wiring and displaced controller (`electrical.png`)

Choose **Electrical** to rotate the harness. Use the branch selector to inspect a run and **Show connections** to see its neighbours. In circuit search (`index.html#electrics`), click a number in the DME index or search for a component, X60, K11 or a fuse. The 88 positions form a lookup table. They do not show the connector face. Use **Clear** to return to all systems.

- **54 3D branches** use 267 model points (`bundle_stations.csv`). The branch list (`bundles.csv`) covers ignition, injector plugs, sensor leads, actuators, charging, supply, returns and the DME connection. Colour separates display groups. Only the corresponding circuit records supply conductor colours and copper areas. Junction coordinates do not imply splices. The DME, vehicle boundaries and tank are displaced. No cut lengths, harness clips, service loops or body pass-throughs are qualified.
- **840 distinct records** include 428 with colour and area and 241 with those fields plus both terminal fields. Repeated terminals, alternate equipment, comparison cases and partial segments prevent counting these as separate car wires. A pin function alone does not establish its far-end cavity. The 3D links show the associated branch, including relay-controlled equipment where noted.
- **53 of 88 DME positions** carry a function in the reference lists. The 57 rows include 19 traced diagram records, six terminal references, one trunk and 31 function assignments. Pin 9 is Japan only. Pin 7 conflicts between lists and drawing. Pin 57 has no confirmed physical valve assignment.
- **91 locations** comprise [24 plugs](plug_grid.csv) from the [late MY96 plug index](https://charm.li/Porsche/1996/911%20Turbo%20AWD%20F6-3600cc%203.6L%20SOHC%20Twin%20Turbo/Repair%20and%20Diagnosis/Diagrams/Electrical%20Diagrams/Diagrams%20By%20Coordinates/Component%20Index/Plug%20Connection%20Index/Late%20Models/) (P96) and [67 components](../993-turbo-intake-20261230/component_grid.csv) from the [vehicle indexes](../993-turbo-intake-20261230/component_grid.md). The grid uses columns 1–18 from nose to tail and rows K–R across the car. The middle letter a–e is the side-view height band. Choose a map cell or use the selector. The grid is independent of the 3D engine frame. X3 and X60 belong on the engine carrier plate. The combined body connector in the scene represents a boundary only. The X4/2 location differs between indexes.

Porsche grid reference with engine carrier selected (`locations.png`)

| Scope | Records | Evidence and limits |
|---|---:|---|
| [DME](dme.csv) | 57 | [MY96/97 pin lists, X60 and branch notes](dme.md) |
| [Power and instruments](../993-turbo-intake-20261230/wiring_body.csv) | 297 | [Fuses, relays, starter, charging, earths and cluster](wiring_body.md) |
| [Heating and A/C](../993-turbo-intake-20261230/body_extra.csv) | 33 | [MY97 drawings and climate references](vehicle_sheets.md) |
| [Lighting, seats, wiper and audio](../993-turbo-intake-20261230/vehicle_front.csv) | 114 | [MY97 inputs and visible ends](../993-turbo-intake-20261230/vehicle_front.md) |
| [Other systems](../993-turbo-intake-20261230/vehicle_other.csv) | 84 | [ABS, mirrors and comparison configurations](../993-turbo-intake-20261230/vehicle_other.md), including 42 comparison rows |
| [Doors and instruments](../993-turbo-intake-20261230/supplemental.csv) | 76 | [Driver window, locking, trip computer and grounds](../993-turbo-intake-20261230/supplemental.md) |
| [Controllers](../993-turbo-intake-20261230/additions.csv) | 57 | [Airbag, cruise, climate and audio references](additions.md) |
| [Brakes and speakers](../993-turbo-intake-20261230/brake_audio.csv) | 44 | [ABS and audio](../993-turbo-intake-20261230/brake_audio.md), including 14 cross-year estimates |
| [MY96 additional circuits](../993-turbo-intake-20261230/lighting96.csv) | 78 | [Lighting, fog, seats, washer and horn](lighting96.md) |

The [MY97 sheet index](../993-turbo-intake-20261230/vehicle_sheets.csv) records 33 pages, 17 different figures, 15 repeat views and one pointer. Available figures show portions of each sheet. MY96 portions add evidence. Cross-year continuations remain hypotheses. For example, the manual ABS/ABD tables cover 34 active controller positions but ten valve pairings still depend on cross-year alignment.

**Variant checks.** PET 902-20 changes the 993 607 016 engine loom from suffix 10 through 61T 02071 to suffix 12 from 61T 02072. The 993 612 173 DME harness has a separate 99TS3 71089/71090 chassis break and M150 alternative. The [later loom photo](https://www.kroonwireharnesses.com/porsche-993/porsche-993-1996/porsche-993-turbo-engine-harness-m64-60-1996-1998) helps distinguish branches, boots, eyelets and grommets. It gives no installed lengths. The [M64/60 assembly photos](https://www.freisinger-motorsport.de/en/part/26) help orient the rail, coil, inlet and airbox. No image supplies a surveyed datum.

**Still open.** F22/F23 low-beam ratings disagree across references. Climate output K11 has competing labels. Litronic colours and sections vary by year. The passenger window motor, horn endpoints, full cruise servo path, telephone and parts of the lighting and restraint circuits lack end-to-end evidence. Body routes remain at the schematic and grid level. Resolving them requires matching production identifiers, full sheets and connector or harness measurements. The model simulates no current flow, circuit protection or safety control behaviour.

## Mounts and hoses

24 pieces (`assembly24.csv`) · All 180 detail entries (`details.csv`) · [Parts audit](../993-turbo-intake-20261230/pet_gaps.md) · [Hose ends](hose_connections.csv) · Hose paths (`routes.csv`) · Stations (`stations.csv`)

| Where to look | Pieces | What changed |
|---|---:|---|
| Engine and rear bay | 11 | One vacuum grommet, five twin-hole grommets, four steering pump support screws and one disputed return clip now have estimated mounting positions. |
| Steering rack | 6 | Two hollow bolts and four seals form two pressure and return joints in a separate left-hand-drive rack view. The front-to-rear chassis spans are unknown. |
| Conditional assemblies | 7 | Inspect the two shim thicknesses individually, the intake cap and screw together, a plug terminal nut, and the M150 catalyst plug and seal together. Equipment and hole assignments vary in confidence. |

The piece register (`assembly24.csv`) gives the centre of each displayed bounding box, its host, frame and evidence limit. These centres are viewing coordinates. The engine origin is the crank midpoint in mm. Positive X points toward the flywheel, Y toward vehicle left and Z up. Rack coordinates have their own origin with no surveyed transform to the engine. The oil tank, front cooler and DME are displaced for display. The USDZ contains the engine study including the rear bay and remote illustrations. Use the browser for the rack and conditional assemblies.

Estimated hose layout (`layout.png`)

The 46 paths include 44 engine-frame runs and two rack-local lines. Their 2,715 stations carry arc distances. Twenty-six follow nominal lengths totalling 7,040 mm. For the other 20, length refers only to the drawn path.

The [22 connection decisions](hose_connections.csv) distinguish drawing evidence, inferences, boundaries and four open ends. The model adds the throttle references for the pressure sender and fuel regulator, the separator branch at distributor 33, and the two secondary-air pilots of 300 and 140 mm. The sender takeoff, fourth distributor port and C supply remain inferred. F leads toward the canister. The chassis union remains unknown. B, D, G and the third limb of 108-07/13 remain unresolved. The [300 mm cleaner hose](../993-turbo-intake-20261230/hoses.md) has a provisional clutch vent destination. The front-to-rear steering spans and the lines through the five twin-hole grommets remain unidentified.

| Evidence and assumptions | Scope |
|---|---|
| [Case, fan and ignition](../993-turbo-intake-20261230/case_details.md) | Alternator shims, intake cap and screw, spark plug terminal |
| [Air and controls](intake_details.md) | Grommet locations, valve pilots, both 350 mm cuts and assumed ports |
| [Turbo and exhaust](../993-turbo-intake-20261230/exhaust_details.md) | Right catalyst port and the two M150 pieces |
| [Clutch, hydraulics and A/C](../993-turbo-intake-20261230/accessories_details.md) | Right wheelhouse reservoir, pump, line ends and rack joints |

## What the checks establish

- 24 mounts (`mount_screen.csv`) were compared with their listed display neighbours using the original solid meshes. The screen records the closest surface within 10 mm and flags any individual intersection over 0.01 mm³. After adding reliefs at the catalyst and rack and revising the pump screw and return clip seats, 23 pieces have a neighbour within 0.05 mm. PET1110 has a **0.867 mm model gap** to the small vacuum line. No pair exceeded the volume threshold. The closest neighbour can be another fitting. This cannot verify the load path or fit on the vehicle.
- Hose to wiring (`hose_wiring.csv`) covers all 2,376 pairs in the engine frame. Six sampled gaps are below 5 mm. Click each pair under **Clearances** to see both paths. The nearest is 107-15/23 b and the generator B+ branch at 2.348 mm. The sampling bound is 1.350 mm. Five millimetres is a review filter with no engineering acceptance value.
- Wiring pairs (`wiring_pairs.csv`) covers 1,431 combinations. The initial overlap screen led to changes around the distributor, heater flap solenoid, crank pickup and generator feed. Of the 72 pairs that still overlap in the model, 59 share a routing point and 13 touch a bank loom. Five pairs also overlap farther along their paths, including the battery and generator feeds approaching the starter, both lambda pairs, the oil pressure lead by the crossover and the throttle and charge temperature leads. See `Interior bundle review` in the log. A common station gives no evidence of a splice. These contacts need confirmation against the insulated loom and its retainers.
- Flywheel and clutch (`rotating_screen.csv`) covers all 98 engine paths. Each moving part is enclosed by its full axial cylinder about X. The smallest model bound is 3.5214 mm at the case vent. Both screens subtract the display radii and half the sampling interval for each sampled path to bound discretisation error. Neither includes uncertainty in the geometry.
- The verification log (`checks.txt`) lists 947 same-frame hose pairs at spacing up to 1 mm and 20 overlapping pairs near ends. The independent static triangle screen flags 105 hose-to-mesh and 87 cable-to-mesh pairs, including intentional joints and clamps. It records first and last sample indices within the display radius less 0.2 mm, at up to 3 mm spacing. Review the oil temperature lead at the right cylinder seat and fins, the plug exits through the side panels and the throttle switch screws. These flags remain open. The screen skips moving parts, other routes and equipment alternatives. It may miss containment. Physical separation inside the bundles, heat, vibration and full vehicle motion remain untested.

Browser checks (`browser_checks.txt`) cover 22 views, 145 detail groups, 46 routes, 54 cable selections, all DME numbers, the location grid and six close pairs offline. The USD check (`usdcheck.txt`) and animation checks cover the package and all 241 frames. The assembly register (`assembly.csv`) and catalogue audit (`pet_gaps.csv`) include alternatives. Kinematics, lift, torque and thermal tables remain unchanged.

## Staging and evidence

| Assembly | Component and source notes |
|---|---|
| Short block, heads, timing, charge and oil path | [Base reconstruction and scan limits](../993-turbo-systems-20261229/README.md), [case joints and seals](../993-turbo-intake-20261230/hardware.md), [sender branch and shaft](../993-turbo-intake-20261230/joints.md) |
| Chain drive and mounts | [Carrier, covers, rails and tensioners](../993-turbo-intake-20261230/supports.md) |
| Accessories and output | [Pulley assumptions, fan, clutch, generator](../993-turbo-intake-20261230/accessories.md) |
| Air, fuel and control | [Intake sleeves](../993-turbo-intake-20261230/hoses.md), [injection and ignition](../993-turbo-intake-20261230/controls.md), [boost regulation, secondary air and DME](auxiliaries.md) |
| Exhaust | [Bank-specific silencers, guards and heating](../993-turbo-intake-20261230/outlets.md) |

Mac catalogue PDF (local source) · [Porsche Classic catalogue](https://files.porsche.com/f/332100/f97ce31af4/kat017-e-911-98-katalog.pdf) · Mac handbook (local source) · Technical booklet (`../993-turbo-estimates-20261229/review/booklet.pdf`) · Input hashes (`sources.json`)

This version uses PET 103-00 intake 993 105 409 02 and exhaust 993 105 419 52. The exhaust remains a 42.5 mm replacement reference with a 43.5 mm source conflict. PET 101-05 lists 24 studs. Plate 107-20 locates the pressure transmitter family 993 606 103 00/01 and through-1996 meter 993 606 124 01. One 993 110 330 53 cooler has two inferred core envelopes. The oil cooler belongs at the right front of the vehicle. The display uses early Turbo fan and alternator belts of 760 and 753 mm, with the later 757 mm option documented separately. The original catalogue and register remain unchanged.

The 964 rear underside, 917 case, 935 head, fan-drive cloud and 624,492-vertex impeller cloud lack a shared M64/60 datum. The five comparison records (`sources.json`) include file hashes. The impeller source has unresolved alignment. The viewer retains their comparison projections and rejects dimension transfer. The animations drive crank, rods, pistons, two camshafts, all 12 valves, springs, schematic followers, flywheel and the engaged clutch. A follower aims at the tip. Cam surface contact, coil stress, lash dynamics, belt and chain motion, turbine rotation and driveline slip are unresolved. The USD timeline is a slow two-revolution cycle, independent of speed selection.

## Engine calibration

Conditional speed and heat plots (`sweep.png`)

Simulation inputs (`assumptions.json`) · Machine-readable model (`model.json`) · [Code](calibration.py) · [K16 map points](../993-turbo-intake-20261230/k16.json)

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

Use a fresh private sibling of this folder. Copy the Python files, viewer.in, k16.json, raw.csv, edition_check.csv, linked documentation, all nine electrical input CSVs in the table, plug_grid.csv, component_grid.csv, vehicle_sheets.csv and hose_connections.csv. Retain the sibling snapshots and local Mac source files. Reproduce with Python, NumPy, SciPy, trimesh, manifold3d, usd-core, Pillow, ezdxf, Playwright, Poppler, usdzip and usdchecker.

The earlier edition (`edition_check.csv`) was indexed using `python -B editions.py /path/to/E_993_KATALOG.pdf` from the [January 2010 PDF](https://porschecarshistory.com/wp-content/old/manuals/E/E_993_KATALOG.pdf). The script verifies its hash. This optional extraction can be skipped when using the included index. The 2017 Mac catalogue, prior calibration and details folders and scan inputs remain required for a full rebuild. The interactive viewer runs offline. Browser tests use the Playwright builds installed on this Mac.

```sh
umask 077
python -B sources.py
python -B pet_index.py
python -B build.py
python -B verify.py
usdchecker M64.usdz
python -B browser_check.py
```

Build results (`build_checks.txt`) · Checks (`checks.txt`) · Browser checks (`browser_checks.txt`) · USD validation (`usdcheck.txt`) · Checksums (`SHA256SUMS`)

The new runs use the Mac CPU. Drive comparison (`drive_compare.csv`) replays the archived vehicle calculation. No GPU job or new vehicle validation is implied. The main prerequisites for stronger calibration are the engine serial, cam markings and measured lift trace, registered seat and crown sections, exact turbo maps or speed logs, and time-aligned boost, charge temperature, oil flow, pressure and temperature measurements from the same car.
