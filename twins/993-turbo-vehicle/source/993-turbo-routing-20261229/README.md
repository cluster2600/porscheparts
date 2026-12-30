# 993 Turbo · M64/60 assembly and hose routing

Open the interactive engine (`index.html`) · Animated USDZ (`M64.usdz`) · 24 parts (`assembly24.csv`) · Hose routes (`routes.csv`) · 3D centrelines (`stations.csv`) · All 180 reviewed entries (`details.csv`) · [Parts audit](pet_gaps.md)

Engine assembly seen from the pulley end (`assembly.png`)

The model uses the Swiss 408 PS 1PF316 study with a G64.51 manual transmission. Open **24 parts** to see a fitting in orange and inspect the support around it. Choose **Hoses** to follow an individual run. Drag to orbit. The former loose list (`../993-turbo-details-20261229/loose.csv`) contained 17 catalogue rows that reduce to 15 groups and 24 individual pieces. The viewer keeps alternative configurations separate.

| Where to look | Pieces | What changed |
|---|---:|---|
| Engine and rear bay | 11 | One vacuum grommet, five twin-hole grommets, four steering pump support screws and one disputed return clip now have estimated mounting positions. |
| Steering rack | 6 | Two hollow bolts and four seals form two pressure and return joints in a separate left-hand-drive rack view. The front-to-rear chassis spans are unknown. |
| Conditional assemblies | 7 | Inspect the two shim thicknesses individually, the intake cap and screw together, a plug terminal nut, and the M150 catalyst plug and seal together. Equipment and hole assignments vary in confidence. |

The piece register (`assembly24.csv`) gives the centre of each displayed bounding box, its host, frame and evidence limit. These centres are viewing coordinates. The engine origin is the crank midpoint in mm. Positive X points toward the flywheel, Y toward vehicle left and Z up. Rack coordinates have their own origin with no surveyed transform to the engine. The oil tank, front cooler and DME are displaced for display. The USDZ contains the engine study including the rear bay and remote illustrations. Use the browser for the rack and conditional assemblies.

## Routing

Induction, control and crankcase hoses in the engine frame (`layout.png`)

The 41 routes (`routes.csv`) have 2,310 ordered stations (`stations.csv`) with arc distance and XYZ coordinates. The 39 engine-frame runs include the purge, vacuum, boost, recirculation, breather, secondary-air, cleaner and rear hydraulic circuits. Two more are short rack connections. Twenty-four runs follow PET nominal lengths totalling **6,600 mm**. The other 17 lengths describe only the drawn paths. This is not a cutting list.

The [assembled M64/60 photos](https://www.freisinger-motorsport.de/en/part/26) show the airbox over the right bank, a transverse meter, inlet Y and recirculation valves. An [installed 1996 car](https://collectingcars.com/for-sale/1996-porsche-911-993-turbo-22) and [another removed engine](https://rennlist.com/forums/993-turbo-forum/872848-993-twin-turbo-engine-value.html) help check orientation around the cooler. The photographs give no calibrated scale. The [300 mm cleaner hose](../993-turbo-intake-20261230/hoses.md) ends at a candidate clutch vent. The far end of 107-20 item 30, a breather distributor port, off-sheet vacuum branches, purge continuation and the car-side steering lines remain open. The five twin-hole grommets have provisional seats. The corresponding lines could not be identified.

| Evidence and assumptions | Scope |
|---|---|
| [Case, fan and ignition](../993-turbo-intake-20261230/case_details.md) | Alternator shims, intake cap and screw, spark plug terminal |
| [Air and controls](intake_details.md) | Grommet locations, valve pilots, both 350 mm cuts and assumed ports |
| [Turbo and exhaust](exhaust_details.md) | Right catalyst port and the two M150 pieces |
| [Clutch, hydraulics and A/C](accessories_details.md) | Right wheelhouse reservoir, pump, line ends and rack joints |

## What the checks establish

Verification (`checks.txt`) reconciles the 180 entries into 145 groups with 390 engine or bay examples, six rack pieces and seven conditional pieces. Each of the 403 examples overlaps a display neighbour’s bounding box. The assembly register (`assembly.csv`) and row audit (`pet_gaps.csv`) remain broader than this review. None of those counts is the installed bill of materials.

The route check compares all 742 pairs sharing a frame, sampling at most 1 mm apart using the displayed outside diameters. It flags 17 pairs near end fittings. In each case the overlap lies within the sum of the two outside diameters from the respective ends. The test cannot verify sealing, sleeve engagement, bends, movement, hot clearance or interference with every solid. Some fittings intersect uncut display bodies. Verified positions, fits and routes stay blank.

A separate static screen compares samples at up to 3 mm spacing against nearby triangles in the browser meshes. The 94 entries marked `Surface` in checks.txt (`checks.txt`) give the first and last flagged sample indices for each hose and mesh, including intentional joints, clamps and uncut inlet bodies. A flag means the centreline comes within the display radius less 0.2 mm of a surface. The first and last indices can describe separate contact patches. Review the cycle valve bracket and secondary pump bands in particular. The test skips rotating and moving parts, conditional pieces and other route meshes. It can miss containment and unsampled contacts.

Browser checks (`browser_checks.txt`) cover all 145 groups, all 41 runs and 21 views offline. The USD check (`usdcheck.txt`) covers the package. The animation checks cover all 241 frames. The [previous study](../993-turbo-details-20261229/README.md) remains available for comparison. Kinematics, lift, torque and thermal tables are unchanged. No pressure loss or hose dynamics were calculated from this geometry.

## Staging and evidence

| Assembly | Component and source notes |
|---|---|
| Short block, heads, timing, charge and oil path | [Base reconstruction and scan limits](../993-turbo-systems-20261229/README.md), [case joints and seals](../993-turbo-intake-20261230/hardware.md), [sender branch and shaft](../993-turbo-intake-20261230/joints.md) |
| Chain drive and mounts | [Carrier, covers, rails and tensioners](../993-turbo-intake-20261230/supports.md) |
| Accessories and output | [Pulley assumptions, fan, clutch, generator](../993-turbo-intake-20261230/accessories.md) |
| Air, fuel and control | [Intake sleeves](../993-turbo-intake-20261230/hoses.md), [injection and ignition](controls.md), [boost regulation, secondary air and DME](auxiliaries.md) |
| Exhaust | [Bank-specific silencers, guards and heating](../993-turbo-intake-20261230/outlets.md) |

Mac catalogue PDF (local source) · [Porsche Classic catalogue](https://files.porsche.com/f/332100/f97ce31af4/kat017-e-911-98-katalog.pdf) · Mac handbook (local source) · Technical booklet (`../993-turbo-estimates-20261229/review/booklet.pdf`) · Input hashes (`sources.json`)

This version uses PET 103-00 intake 993 105 409 02 and exhaust 993 105 419 52. The exhaust remains a 42.5 mm replacement reference with a 43.5 mm source conflict. PET 101-05 lists 24 studs. Plate 107-20 locates the pressure transmitter family 993 606 103 00/01 and through-1996 meter 993 606 124 01. One 993 110 330 53 cooler has two inferred core envelopes. The oil cooler belongs at the right front of the vehicle. The display uses early Turbo fan and alternator belts of 760 and 753 mm, with the later 757 mm option documented separately. The original catalogue and register remain unchanged.

The 964 rear underside, 917 case, 935 head, fan-drive cloud and 624,492-vertex impeller cloud lack a shared M64/60 datum. The five comparison records (`sources.json`) include file hashes. The impeller source has unresolved alignment. The viewer retains their comparison projections and rejects dimension transfer. The animations drive crank, rods, pistons, two camshafts, all 12 valves, springs, schematic followers, flywheel and the engaged clutch. A follower aims at the tip. Cam surface contact, coil stress, lash dynamics, belt and chain motion, turbine rotation and driveline slip are unresolved. The USD timeline is a slow two-revolution cycle, independent of speed selection.

## Engine calibration

Conditional speed and heat plots (`sweep.png`)

Simulation inputs (`assumptions.json`) · Machine-readable model (`model.json`) · [Code](../993-turbo-connections-20261229/calibration.py) · [K16 map points](../993-turbo-intake-20261230/k16.json)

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

Use a fresh private sibling of this folder. Copy the Python files, viewer.in, k16.json, raw.csv, edition_check.csv and linked documentation. Retain the sibling snapshots and local Mac source files. Reproduce with Python, NumPy, SciPy, trimesh, manifold3d, usd-core, Pillow, ezdxf, Playwright, Poppler, usdzip and usdchecker.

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
