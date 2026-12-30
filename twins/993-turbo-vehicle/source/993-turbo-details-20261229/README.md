# Porsche 993 Turbo · M64/60 engine and 180 catalogue entries

Open the interactive engine (`index.html`) · Animated USDZ (`M64.usdz`) · Reviewed entries (`details.csv`) · Loose parts (`loose.csv`) · Assembly register (`assembly.csv`) · [Parts audit](pet_gaps.md) · Operating points (`rpm.csv`) · Valve lift (`lift.csv`) · Warm pull (`warm_pull.csv`)

M64/60 engine assembly (`assembly.png`)

Stock 408 PS Swiss 1PF316 study with G64.51 manual transmission. All geometry uses the previous engine-local axes in millimetres. The crank midpoint is the origin. Positive X points toward the flywheel, Y toward vehicle left and Z up. No common survey locates the parts on an actual car. This is a private reconstruction for inspection and sensitivity analysis. Installed fit, production geometry, strength and operating limits remain unverified.

## What you can inspect

- **Assembly** shows the engine, cooling fan, compressor, intake, ignition, heat exchangers and exhaust. Switch to **Valve detail** and select **Valve overlap** to see the intake and exhaust events. **Oil circuit** unfolds the remote equipment. The tank, front cooler and DME are displaced in the USD file. Opposing oil flow paths appear together in USD. The browser can switch them separately.
- **180 details** filters the 2,897-row source index (`pet.csv`) to the entries left open in the [previous study](../993-turbo-calibration-20261229/README.md). Choose **Part** and **Show support** to inspect a fitting in orange. Try `999 707 320 40` for the pair of 15 × 2 mm case seals. **Group** opens earlier related geometry. Select **All PET rows** to return to the full index.
- The original register (`../../twins/m64-engine-system/bom/m64-bom-v1.json`) has 55 illustrative links and two exclusions, Pauter rods and the Tiptronic drive plate. The complete audit (`pet_gaps.csv`) still separates stock Turbo listings from mixed applicability and other equipment.

## What changed

| Status of reviewed entries | Rows | Model groups | Individual examples |
|---|---:|---:|---:|
| Estimated positions on the engine and accessories | 153 | 122 | 359 |
| Two separate hose layouts | 10 | 8 | 20 |
| Loose in the viewer | 17 | 15 | 24 |
| Total | 180 | 145 | 403 |

These counts describe the review. One group can cover alternative numbers, repeated plate references and several identical pieces. They cannot be used as an order list. The viewer has 451 named meshes including the hose layouts, plus the 15 loose groups. The USDZ excludes all bench and loose geometry. The review table (`details.csv`) links each item to its printed listing, drawing page, quantity, evidence and uncertainties. The [audit notes](pet_gaps.md) describe which pieces remain unlocated.

Photographs guided the profiles of the cylinder air guides, steering reservoir, pump connections, exhaust seals and grommets. Scale comes from printed dimensions where available. Unspecified sizes and placement are estimates. The viewer provides five quick inspections under **Parts**. The notes link to the original pictures.

| Detail evidence | Main change |
|---|---|
| [Case, fan and ignition](case_details.md) | Six upper slotted deflectors, their fasteners and two detached shim options |
| [Intake and controls](intake_details.md) | Idle, boost and intercooler fittings with separate bleed and breather layouts |
| [Exhaust and turbochargers](exhaust_details.md) | Bank-specific hardware, shared inlet seals and return fittings |
| [Hydraulic system, clutch and A/C](accessories_details.md) | Pump joints, reservoir lug, shared recovery pump bracket and rotating clutch fixings |

Two hose layouts with catalogue cut lengths (`layout.png`)

The rebuild checks all 359 engine pieces and 20 hose details against bounding boxes of their displayed neighbours. This catches obvious gaps, including missing bank references. Overlapping boxes cannot prove surface contact or clearances. Checks (`checks.txt`) cover the 180 rows, USDZ and retained simulations. Browser checks (`browser_checks.txt`) isolate all 145 groups.

The loose and bench samples are available through the self-contained viewer. Shaded shapes represent nominal features. Some hardware overlaps uncut parent bodies. Threads, engagement, gasket compression, machining, full clearance and strength have not been verified. The register and review tables leave verified fits blank. Nothing in this update authorizes physical assembly.

### Staging and evidence

| Assembly | Component and source notes |
|---|---|
| Short block, heads, timing, charge and oil path | [Base reconstruction and scan limits](../993-turbo-systems-20261229/README.md), [case joints and seals](hardware.md), [sender branch and shaft](joints.md) |
| Chain drive and mounts | [Carrier, covers, rails and tensioners](../993-turbo-intake-20261230/supports.md) |
| Accessories and output | [Pulley assumptions, fan, clutch, generator](../993-turbo-intake-20261230/accessories.md) |
| Air, fuel and control | [Intake sleeves](hoses.md), [injection and ignition](../993-turbo-routing-20261229/controls.md), [boost regulation, secondary air and DME](auxiliaries.md) |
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

The earlier edition (`edition_check.csv`) was indexed using `python -B editions.py /path/to/E_993_KATALOG.pdf` from the [January 2010 PDF](https://porschecarshistory.com/wp-content/old/manuals/E/E_993_KATALOG.pdf). The script verifies its hash. This optional extraction can be skipped when using the included index. The 2017 Mac catalogue, prior calibration folder and scan inputs remain required for a full rebuild. The interactive viewer runs offline. Browser tests use the Playwright builds installed on this Mac.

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
