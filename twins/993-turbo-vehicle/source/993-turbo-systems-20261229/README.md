# 993 Turbo · M64/60 engine systems

Private Mac revision · 29 December 2026 · Stock 3.6-litre Swiss reference · 1PF316, G64.51, 18-inch wheels

Interactive twin (`index.html`) · Animated USDZ (`M64.usdz`) · OpenUSD stage (`M64.usdc`) · Model and circuits (`model.json`) · Source register (`sources.json`)

Choose **Assembly** for the overall arrangement, **Camshafts** to follow a complete cycle or **Oil circuit** to trace the supply and return. The oil view has a **Show engine** switch for context. In **Cranktrain**, select a cylinder and compare **Firing TDC** with **Valve overlap**. The same piston reaches the same position one turn later while both cams turn 180°.

Assembled reference (`assembly.png`)

This is an editable kinematic and routing study. Porsche documents identify the standard Turbo components and several operating thresholds. Engine-local positions, housings, ports and line routes remain estimates. No common measurement locates these six systems relative to an actual crankshaft or car. The existing five interface records (`../../twins/m64-engine-system/README.md`) retain their missing-data status. There is no manufacturing, fit, thermal, strength or interference claim.

## What changed

| System | Reconstructed | Remaining uncertainty |
|---|---|---|
| Crankcase | Two shell halves, six open register seats, 24 studs, seven main webs, nose and intermediate drive | Actual deck heights, stud axes, mating surfaces and galleries |
| Cylinder heads | Six finned heads, one plug and two valves per cylinder, guides, springs and rockers | Port and chamber surfaces, seat centres and rocker pivots |
| Camshafts | Two rotating shafts with four journal positions and six lobes each, duplex chain paths and carriers | Actual profiles, lift, clocking, chain guides and tensioner positions |
| K16 turbochargers | Two compressor and turbine housings, shafts, wheel profiles, actuators, three exhaust branches per bank and catalyst envelopes | Housing clocking, blade surfaces, rpm, wastegate duty and compressor maps |
| Intercooler | One saddle assembly with two core sections, outboard risers, central outlet, throttle and six runners | Core internals, pressure loss, cooling performance, mounts and duct axes |
| Lubrication | Dry sump pressure and return stages, tank, filters, jets, two turbo trays, common recovery pump, thermostat and remote cooler | Actual pipe bends and bores, oil flow, temperatures, leakage and pressure as a function of speed |

The crank, rods, pistons and cams move. Valve positions are static. The intake and exhaust indicators use the published 1 mm events. Chain runs, fan, rotors and pump bodies remain stationary. Their shapes indicate layout. The animated USD contains all layers, including alternative oil routes together. Use the HTML controls to switch routes and expose internals.

## Source checks on this Mac

Local Porsche PET, edition 24 July 2017 (local source) · [Porsche Classic online catalogue](https://assets-v2.porsche.com/us/-/media/Project/PCOM/SharedSite/PorscheClassic/Original-Parts-Catalogue/PDF-EN-US/KAT517_USA_911_98_KATALOG) · Local technical booklet (`../993-turbo-estimates-20261229/review/booklet.pdf`) · Owner's handbook (local source)

The [source script](../993-turbo-calibration-20261229/sources.py) checked 43 part references against 18 local PET pages. Page numbers below are PDF pages in the local English edition. Other editions may use different pagination. Alternative service numbers are retained without assigning an engine serial.

| PET plate and pages | Relevant listings |
|---|---|
| 101-05 / 101-10 · 34–41 | 964 101 905 10 or 11 service case, 993 101 170 51 studs, 993 107 203 04 Turbo filter |
| 103-00 · 53–55 | M64.60 heads 993 104 033 52 or 053 52, intake 993 105 409 02 and exhaust 993 105 419 52 |
| 103-07 / 10 / 15 · 58–65 | Carriers 993 105 011 50 and 012 50. Left cam 993 105 247 51 or 53, right 993 105 246 51 or 53. Two 993 105 529 00 chains |
| 104 · 67–75 | Pump 964 107 011 14, tank 993 207 070 51, thermostat 993 207 058 03, return filter 993 207 201 02, cooler 964 207 220 02 |
| 107 · 100–106 | One 993 110 026 54 throttle, one 993 110 330 53 cooler assembly, temperature sensor and handed pressure hoses |
| 202 · 138–144 | Two heat exchangers. K16 left 993 123 013 51/52 and right 993 123 014 51/52. Two collection pots, two separate suction pipes, one pump bracket 993 107 005 52/53 |

### Scan use

The viewer includes four point-density projections and the input hashes and comparison spans (`sources.json`). The 917 and 935 OBJ files and the fan drive matched the repository scan register. The 964 data come from the [Mac's previously verified 964 scan stage](../993-turbo-20261227/README.md). Each image fits its own principal axes and scale. Spans are in native coordinates. None is promoted to a Turbo measurement.

| Input | Points reviewed | Decision |
|---|---:|---|
| 917 engine case with cylinders (`Case917.png`) | 1,282,880 | The flat-twelve case has a different register pattern. Its pitch was excluded. |
| 935 Xtreme billet head (`Head935.png`) | 1,281,608 | The visible register and chamber lack a common M64 datum. See the prior section review (`../../twins/reference-935-cylinder-head/README.md`). |
| Fan drive (`Drive.png`) | 1,256,836 | Unconfirmed identity and scale. No transfer of pulley or timing ratios. |
| 964 widebody rear underside (`Rear964.png`) | 413,820 of 2,400,031 | Crop at −3,200 < X < −2,360 and absolute Y < 520 in the prior vehicle frame. Exterior coverage cannot locate internal oil passages or a Turbo installation. |

The aftermarket four-valve project, 750 hp cooler studies and 997 header STL were excluded. The original scans and manufacturer pages remain outside this package.

## Case and valve gear

The [previous engine calculation](../993-turbo-engine-20261229/README.md) retains the handbook's 100 × 76.4 mm bore and stroke, compression ratio of eight, firing order 1–6–2–4–3–5 and 6,720 rpm permissible ceiling. X points to the flywheel, Y left, Z up. The origin is midway between the crankpin stations. Cylinder pitch 118 mm, stagger 59 mm, rod length 127 mm and zero pin offset remain assumptions or replacement references.

- The deck proxy is 38.2 + 127 + 31.8 − 77.27 = **119.73 mm** from the crank axis. This assumes zero deck clearance at the piston compression-height datum and the MAHLE standard replacement dimensions (`../../docs/research/m64-dimensions-deep-20261024/README.md`). The [90 mm square stud pattern](https://forums.pelicanparts.com/9329650-post32.html) is a low-confidence family estimate. A 130.2 mm family projection is taken from [service bulletin 9604](https://charm.li/Porsche/1990/911%20Carrera%202%20Targa%20F6-3600cc%203.6L%20SOHC/Repair%20and%20Diagnosis/Engine/Technical%20Service%20Bulletins/All%20Technical%20Service%20Bulletins/Cylinder%20Head%20Studs%20-%20Installation%20Precautions/).
- Booklet p. 33 gives the shared Carrera intake reference of 49.0 × 110.1 mm. The exhaust uses [SM 864452-6](https://media.sm-original-germany.com/wp-content/uploads/2026/09/VM18.pdf#page=1649) at 42.5 × 108.9 mm. A 43.5 mm retail conflict is retained in the source review (`../../docs/research/m64-dimensions-deep-20261024/README.md`). Nominal 8 mm stems are for display. The splay is borrowed from [FIA GT2-003, p. 4](https://historicdb.fia.com/sites/default/files/car_attachment/1601074501/homologation_form_number_3_group_gt2.pdf#page=4), with 25°30′ intake and 30°15′ exhaust interpreted relative to the outward bore axis. The GT2 angles remain unverified for a road Turbo.
- Booklet pp. 26 and 29 give the 48.926–48.942 mm journal family range and sprocket face offsets 98.07 and 43.27 mm. The display uses 48.934 mm and their 54.80 mm difference. Absolute shaft locations are illustrative. [Porsche service training](https://data.club911.net/divers/964tech/964doc.pdf#page=60) supports the gear and chain arrangement. One external gear mesh reverses direction. The two uncrossed chains preserve it, so both cams rotate at −½ crank speed. The display omits exact tooth counts.
- [Turbo timing](https://workshop-manuals.com/porsche/911_turbo_awd/f6-3600cc_3.6l_sohc_twin_turbo/engine_cooling_and_exhaust/engine/camshaft_lifters_and_push_rods/camshaft_engine/component_information/specifications/camshaft_timing/) at zero test lash gives exhaust 124–365° and intake 348–603° relative to firing TDC, with 17° overlap. Illustrative lobe noses face the rocker side at the respective window midpoints. This cannot predict lift, mechanical contact or valve-to-piston clearance.

## Turbocharging and charge cooling

[Porsche's technical history](https://newsroom.porsche.com/en_AU/2020/history/porsche-klassik-magazine-911-turbo-technology-22533.html) and [1995 press material](https://www.no-speedlimit.it/Porsche_Werkfoto_1995_DE_993_Turbo.html) support two parallel K16s. One meter supplies the split. Each compressor feeds its own cooler section. Both sections discharge through the common throttle. Each bank drives its own turbine. The air and exhaust graph (`model.json`) represents the main flow path only. Wastegate bypass flows, idle branches and catalyst chemistry are outside this model.

| Reference | Display interpretation |
|---|---|
| [MAMBA replacement compressor](https://www.mambatek.com/en/products/billet-turbo-compressor-wheel-k16-porsche-993-996-405605-mm-66-blade) | 40.5 / 60.5 mm inducer and exducer, 6 + 6 blades. The other service listing differs by 0.1 mm at the inlet. |
| [K16 6736 service listing](https://www.invasionautoproducts.com/94pocark16tu1.html) | 54.96 / 48.97 mm turbine and 12 blades. The [6735](https://www.turbomaster.com/en/turbo/borgwarner/5316-988-6735/) and [6736](https://www.turbomaster.com/en/turbo/borgwarner/5316-988-6736/) share wheel references. Housing orientation and blade sections are illustrative. |
| [AKS DASIS 177020T](https://www.buycarparts.co.uk/porsche/911-993/4672/10493/intercooler) and local source record (`../../catalog/sources/src-aks-dasis-993-intercooler-dimensions.json`) | The 260 × 270 × 60 mm core declaration is applied once per section as an inference. The pair has a gross projected area of 0.1404 m². The 80 mm centre section and tank contours are assumed. |

The previous 4,000 rpm sensitivity remains in the viewer. At 0.7 bar gauge, 1.013 bar ambient and 40 °C manifold air, per-turbo flow ranges from 91.5 to 114.3 g/s for 80–100% assumed volumetric efficiency. These calculations do not identify compressor efficiency or intercooler outlet temperatures. No change to the fitted full-load curve is justified by these display surfaces.

## Dry sump

[1997 Turbo workshop diagram and legend](https://charm.li/Porsche/1997/911%20Turbo%20AWD%20F6-3600cc%203.6L%20SOHC%20Twin%20Turbo/Repair%20and%20Diagnosis/Engine%2C%20Cooling%20and%20Exhaust/Engine/Engine%20Lubrication/Diagrams/) · [Diagram](https://charm.li/images/IMP61Q313/euro425/581644567/) · [Turbo pump service drawing](https://workshop-manuals.com/porsche/911_turbo_awd/f6-3600cc_3.6l_sohc_twin_turbo/engine_cooling_and_exhaust/engine/engine_lubrication/oil_pump_turbocharger/component_information/diagrams/)

1. Tank → pressure stage → engine filter → main gallery. Branches supply crank and intermediate shaft, piston jets, tensioners and both cam housings. Each cam distributor also feeds a turbo bearing.
2. Valve gear and bearing drains return to the case. Each K16 drains to its own pot. Separate suction pipes feed the shared intermediate-shaft-driven pump in the accessory bracket, which returns oil to the crankcase. Vents are outside the liquid circuit.
3. Sump → scavenge stage → combined full-flow filter and thermostat housing → direct return or right-front cooler → tank. The [family diagram](https://data.club911.net/divers/964tech/964doc.pdf#page=65) informs the order inside that housing. The remote tank and front cooler are brought alongside the engine for display. No pipe length can be inferred from this layout.

The viewer compares independent slider values with the Turbo legend. Jets open at 3.0 bar, relief to the inlet at 5.3 bar and safety to the case at 9 bar. The cooler path starts at 83 °C and the fan switches at 110 °C. The diagram switches paths discretely. Actual blending, hysteresis, sensor location and hydraulic losses need data. The handbook on PDF p. 127 lists approximately 11.5 L total and 9 L drained. The [pressure specification](https://workshop-manuals.com/porsche/911_turbo_awd/f6-3600cc_3.6l_sohc_twin_turbo/engine_cooling_and_exhaust/engine/engine_lubrication/engine_oil_pressure/component_information/specifications/) and handbook operating examples have different test conditions. No pressure curve was fitted.

## Reproduction and verification

Use a fresh private sibling directory with the Python files, viewer.in, raw.csv and this README. Keep the prior engine and scan snapshots in place. Python needs NumPy, SciPy, trimesh, Pillow, usd-core and Playwright. Local utilities include pdftotext, pdftoppm, usdzip and usdchecker. The browser script uses the installed Mac browser builds.

```sh
umask 077
python -B sources.py
python -B build.py
python -B verify.py
usdchecker M64.usdz
python -B browser_check.py
```

Source audit (`source_checks.txt`) · Numerical checks (`verification.txt`) · Browser checks (`browser_checks.txt`) · SHA-256 manifest (`SHA256SUMS`)

The 241 USD poses cover two crank revolutions and one cam revolution. Checks include both cam transforms, twelve lobe phases, chain-plane separation, core sizes, air and exhaust paths, oil return connectivity and previous crank and drive data. They establish digital consistency. Real calibration still requires the stock case datum, head sections, cam traces, turbo and cooler mounting surveys, oil gallery sections and time-aligned pressure, temperature and flow measurements from one identified engine.
