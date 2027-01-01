# 993 Turbo · Design register

[GT Sleeper project](https://porschefanatics.com/projects/993-turbo-gt-sleeper/) · Register data (`brief.json`) · Measurement template (`mass.csv`)

73 entries cover the retained functions, candidate hardware, development options, precedents, body process and acceptance tests. Each row states intent and the evidence still needed. No part is released. The project images supply no dimensions. The stock column describes reference functions and donor items to inspect. Confirm actual specification against the VIN.

## Mass accounting

The 50 hardware and development entries map once each into 33 complete comparison groups. None has verified before and after masses. Leave the totals unknown. The project starts with an assumed 1,500 kg and proposes removing 213.2 kg, yielding a design point of 1,286.8 kg. Rebase against the actual wet donor before accepting a reduction. Treat 650 hp as mechanical horsepower for this comparison. At 1,286.8 kg the 460 hp/t reference requires about 592 hp.

Copy the CSV for each donor and build. Record net saving as removed minus installed mass on one calibrated scale. Include all hardware, coatings, adhesives, shields and fluids. Keep matched fuel levels and occupants. Weigh four corners for both complete cars. Record wheel and brake assemblies per corner with separate rotating and unsprung shares.

Measure positions in mm from the front axle, positive forward. Use the measured wheelbase L. A mass m at coordinate x contributes −m x / L at the rear axle and m (1 + x / L) at the front. Evaluate removed and installed contributions separately. Split assemblies that span the rear axle before testing the rear overhang target. A 90 kg reduction behind the axle is a subset of the overall target. Never add it twice.

Keep the original steel doors unless the protected alternative passes structural review. Evaluate one front lid per build. The [composite bonnet lead](https://clubautosport.co.uk/product/porsche-964-965-bonnet/) names the 964/965 in its URL, so obtain separate Turbo fitment evidence. Do not transfer savings from another car.

## Evidence and traceability

The register was transcribed from the linked virtual project on 1 January 2027. Source page SHA-256 `cc9008b4bda80956a36d55ae384c68b1b52f809e4c002ac42ee983716a0bb6fb`. The linked builder and vendor pages are research leads from that project. No independent supplier confirmation is assumed. The [earlier engine study](../993-turbo-calibration-20261229/README.md) documents the M64/60 baseline. The [winter study](../993-turbo-winter-20270101/README.md) explores visible vents and other climate options that require separate assessment against the unchanged exterior and glazing.

For all titanium candidates obtain alloy, manufacturing process, orientation if additive, finishing, heat treatment, inspection, load spectrum, fatigue, fastener and galvanic compatibility records. Structural, steering, wheel, brake, restraint and powertrain decisions require qualified review. Retain physical evidence separately from any AI proposal or simulation result.

## [Constraints](https://porschefanatics.com/projects/993-turbo-gt-sleeper/#brief)

| Study item | Standard reference | GT Sleeper study | Verification | Status |
|---|---|---|---|---|
| [Reference vehicle](https://porschefanatics.com/projects/993-turbo-gt-sleeper/#brief) | European 993 Turbo, M64/60 | Use the same donor and coordinate frame throughout. | Record VIN variant, build date, options and prior repairs. | Retain |
| [Glazing](https://porschefanatics.com/projects/993-turbo-gt-sleeper/#brief) | Original safety glass | Keep every original pane and its seals. Exclude polycarbonate. | Survey apertures, operate the windows and check for leaks. | Retain |
| [Four places](https://porschefanatics.com/projects/993-turbo-gt-sleeper/#brief) | Two front seats and a rear pair | Preserve the rear cabin, headroom, access and legroom. | Check front recline, slide, egress and rear seating with occupants. | Retain |
| [Restraints](https://porschefanatics.com/projects/993-turbo-gt-sleeper/#brief) | Factory belt hardware and anchors | Keep the restraints and their structural attachments intact. | Verify anchors, routing, retractor operation and airbag clearance. | Retain |
| [Exterior identity](https://porschefanatics.com/projects/993-turbo-gt-sleeper/#brief) | Turbo contours and donor paint | Match panel gaps, body colour, lamps and wheel design. Use satin black hidden faces. | Overlay the donor scan and inspect paint samples, fasteners and undersides. | Retain |
| [Road manners](https://porschefanatics.com/projects/993-turbo-gt-sleeper/#brief) | Quiet idle, working climate and instruments | Keep demist, cabin comfort, audio, diagnostic access and reliable starts. | Log hot restarts, idle sound, cold visibility and cabin noise under load. | Retain |
| [Wet mass](https://porschefanatics.com/projects/993-turbo-gt-sleeper/#brief) | Brief assumption of 1,500 kg | Plan for 1,286.8 kg, a 213.2 kg reduction. Test the separate 90+ kg rear hypothesis. | Weigh both cars at matched fluid levels and locate every removed and installed assembly. | Target |
| [Output](https://porschefanatics.com/projects/993-turbo-gt-sleeper/#brief) | 408 PS reference | Investigate 650 mechanical hp at the crank, about 505 hp/t at target mass. | Confirm the power convention, correction method, dyno results and actual mass. | Target |

## [Engine](https://porschefanatics.com/projects/993-turbo-gt-sleeper/#blueprint)

| Study item | Standard reference | GT Sleeper study | Verification | Status |
|---|---|---|---|---|
| [M64 case and crank](https://porschefanatics.com/projects/993-turbo-gt-sleeper/#blueprint) | 3.6 L flat six | Measure and blueprint the case for a nominal 4.0 L build. | Survey main bores, stud pattern, webs and decks. Validate crank torsion and hot clearances. | Candidate |
| [Barrels](https://porschefanatics.com/projects/993-turbo-gt-sleeper/#blueprint) | Original cylinder set | Evaluate LN Engineering billet aluminium barrels. | Establish bore spacing, wall thickness, spigots, sealing, coatings and cooling. | Candidate |
| [Pistons and pins](https://porschefanatics.com/projects/993-turbo-gt-sleeper/#blueprint) | Original pistons, pins and rings | Evaluate Mahle Motorsport forged box-strut pistons. | Measure deck height, compression, expansion, skirt and valve clearance through the cycle. | Candidate |
| [Connecting rods](https://porschefanatics.com/projects/993-turbo-gt-sleeper/#blueprint) | Original six rod assemblies | Compare Pankl and Arrow titanium rods. | Verify pin and journal interfaces, bolt loads, fatigue, balance and service life. | Candidate |
| [Valvetrain](https://porschefanatics.com/projects/993-turbo-gt-sleeper/#blueprint) | Factory valve gear | Investigate hollow-stem valves and titanium spring retainers. | Verify stem heat rejection, spring dynamics, cam contact and piston clearance. | Candidate |
| [Dry-sump system](https://porschefanatics.com/projects/993-turbo-gt-sleeper/#blueprint) | M64 pressure and scavenge stages | Study adapting the 997 GT3 pump to the case. | Compare drive fit, port alignment, scavenging, aeration, pressure and oil temperature. | Candidate |
| [Fan and drive](https://porschefanatics.com/projects/993-turbo-gt-sleeper/#blueprint) | Separate fan and generator belts | Study a CFRP impeller and housing with one common belt drive. | Check actual groove planes, fan speed, airflow, balance, thermal fatigue and containment. | Candidate |

## [Air and controls](https://porschefanatics.com/projects/993-turbo-gt-sleeper/#blueprint)

| Study item | Standard reference | GT Sleeper study | Verification | Status |
|---|---|---|---|---|
| [Individual throttles](https://porschefanatics.com/projects/993-turbo-gt-sleeper/#blueprint) | Original common throttle | Evaluate six electronic throttles from Adapt Motorsport or AT Power. | Measure port centres and linkage. Validate synchronization and safe fault response. | Candidate |
| [Charge plenums](https://porschefanatics.com/projects/993-turbo-gt-sleeper/#blueprint) | Original intercooler under Turbo lid | Keep the lid and glass intact. Fit shallow plenums under the existing profile. | Measure hot clearances during engine movement, distribution and pressure drop. | Candidate |
| [Engine management](https://porschefanatics.com/projects/993-turbo-gt-sleeper/#blueprint) | Factory DME and airflow measurement | Compare MoTeC M130 and Syvecs S7-Plus with speed-density estimation. | Prove sensor plausibility, throttle faults, idle, knock response and boost limits on a bench. | Candidate |
| [VDO instruments](https://porschefanatics.com/projects/993-turbo-gt-sleeper/#blueprint) | Five analog dials | Drive the original displays via a signal converter. | Calibrate each signal and warning function against independent references, including failures. | Candidate |
| [Turbo matching](https://porschefanatics.com/projects/993-turbo-gt-sleeper/#blueprint) | Twin turbochargers | Retain two turbos and select maps for the 4.0 L duty cycle. | Check surge margin, shaft speed, response, exhaust temperature and cooling on measured maps. | Candidate |
| [Exhaust system](https://porschefanatics.com/projects/993-turbo-gt-sleeper/#blueprint) | Turbo headers, catalysts and silencers | Study thin Inconel headers, titanium fixings, 200-cell catalysts and lighter silencers. | Check backpressure, radiation, expansion, shielding, emissions and cabin and exterior sound. | Candidate |

## [Electrical](https://porschefanatics.com/projects/993-turbo-gt-sleeper/#blueprint)

| Study item | Standard reference | GT Sleeper study | Verification | Status |
|---|---|---|---|---|
| [Front climate package](https://porschefanatics.com/projects/993-turbo-gt-sleeper/#blueprint) | Rear belt-driven compressor | Move compression forward. Compare Classic Retrofit Electrocooler with the ElectroKlima study. | Confirm a stock-profile air path, water control, hose service, demist and front axle load. | Candidate |
| [Charging](https://porschefanatics.com/projects/993-turbo-gt-sleeper/#blueprint) | 115 A reference generator | Study high-output generation including the 240 A option. | Measure hot idle with actual pulley ratio and safety loads. Check wiring protection and reserve. | Candidate |
| [Heater blower bypass](https://porschefanatics.com/projects/993-turbo-gt-sleeper/#blueprint) | Engine heat and after-run cooling | Keep original heating available while assessing the proposed bypass. | Prove glass clearing, fume isolation and after-run thermal protection before any deletion. | Conditional |
| [Starting system](https://porschefanatics.com/projects/993-turbo-gt-sleeper/#blueprint) | Factory starter and cable | Compare a lighter geared starter. | Check ring-gear mesh, cold cranking, cable drop, heat soak and repeated hot starts. | Candidate |
| [Starter battery](https://porschefanatics.com/projects/993-turbo-gt-sleeper/#blueprint) | Original battery and restraint | Evaluate a compact lithium unit with compatible charging and protection. | Confirm cold current, reserve, temperature limits, retention, fault protection and transients. | Candidate |

## [Driveline](https://porschefanatics.com/projects/993-turbo-gt-sleeper/#blueprint)

| Study item | Standard reference | GT Sleeper study | Verification | Status |
|---|---|---|---|---|
| [All-wheel drive](https://porschefanatics.com/projects/993-turbo-gt-sleeper/#blueprint) | Front and rear torque paths | Preserve the full AWD system. | Trace load through the coupling, propeller shaft, differentials, CV joints and hubs at peak demand. | Retain |
| [Manual gearbox](https://porschefanatics.com/projects/993-turbo-gt-sleeper/#blueprint) | G64.51 six-speed reference | Keep the manual transmission and shift character. | Obtain allowable torques and duty cycles. Evaluate gears, shafts, bearings, lubrication and launch. | Retain |
| [Flywheel](https://porschefanatics.com/projects/993-turbo-gt-sleeper/#blueprint) | Dual-mass flywheel | Consider a GT2 or RS single-mass alternative. | Check crank attachment, starter ring, speed pickup, torsional resonance and idle rattle. | Candidate |
| [Clutch](https://porschefanatics.com/projects/993-turbo-gt-sleeper/#blueprint) | Factory clutch assembly | Evaluate a Sachs sprung-hub clutch with the selected flywheel. | Verify spline engagement, stack, release travel, torque margin and launch heat. | Candidate |
| [Powertrain mounts](https://porschefanatics.com/projects/993-turbo-gt-sleeper/#blueprint) | Factory isolation system | Investigate RS-style rubber mounts. | Measure stiffness, powertrain roll, joint alignment and cabin vibration. | Candidate |
| [Powertrain support](https://porschefanatics.com/projects/993-turbo-gt-sleeper/#blueprint) | Factory support and hardware | Assess a titanium crossmember. | Survey all mounting interfaces. Prove load paths, fatigue, joining and corrosion isolation. | Candidate |

## [Chassis](https://porschefanatics.com/projects/993-turbo-gt-sleeper/#blueprint)

| Study item | Standard reference | GT Sleeper study | Verification | Status |
|---|---|---|---|---|
| [Front uprights](https://porschefanatics.com/projects/993-turbo-gt-sleeper/#blueprint) | Standard ride height and carriers | Compare Elephant Racing billet uprights at the proposed lowered height. | Verify AWD shaft, bearing and brake interfaces, scrub, travel, joint limits and wheel clearance. | Candidate |
| [Steering links](https://porschefanatics.com/projects/993-turbo-gt-sleeper/#blueprint) | Factory tie rods | Evaluate GT2 tie rods with the revised uprights. | Sweep toe through bump and steering lock. Check joint travel and rack clearance. | Candidate |
| [Rear links](https://porschefanatics.com/projects/993-turbo-gt-sleeper/#blueprint) | Original multilink suspension | Evaluate DRS links and a titanium alternative. | Measure loaded compliance, fatigue and rear steer before selecting alignment. | Candidate |
| [Brake package](https://porschefanatics.com/projects/993-turbo-gt-sleeper/#blueprint) | Standard discs, calipers and hydraulics | Evaluate carbon-ceramic discs as a complete braking system. | Check friction pairing, thermal cycles, pedal feel, ABS, balance and unsprung mass. | Candidate |
| [Wheel retention](https://porschefanatics.com/projects/993-turbo-gt-sleeper/#blueprint) | Original five-lug hardware | Study titanium wheel fasteners with the same external appearance. | Qualify seat geometry, engagement, preload retention, fatigue and galvanic protection. | Candidate |

## [Body](https://porschefanatics.com/projects/993-turbo-gt-sleeper/#blueprint)

| Study item | Standard reference | GT Sleeper study | Verification | Status |
|---|---|---|---|---|
| [Roof](https://porschefanatics.com/projects/993-turbo-gt-sleeper/#blueprint) | Original steel roof and donor options | Study a bonded composite roof with a continuous outer skin. | Verify the load path, stiffness, glazing, drainage and occupant protection. | Candidate |
| [Rear quarters](https://porschefanatics.com/projects/993-turbo-gt-sleeper/#blueprint) | Factory Turbo rear arches | Preserve the widebody profile in painted composite panels. | Confirm seams, hinge and latch interfaces, wheel travel and thermal barriers. | Candidate |
| [Rear spoiler](https://porschefanatics.com/projects/993-turbo-gt-sleeper/#blueprint) | Original tea-tray profile | Investigate a lighter composite assembly with the same exterior shape. | Check aerodynamic loads, latch, supports, intercooler seals and heat shielding. | Candidate |
| [Impact structures](https://porschefanatics.com/projects/993-turbo-gt-sleeper/#blueprint) | Factory beams and bumper covers | Assess composite bumper structures under the original covers. | Retain original protection until crash performance and attachments receive independent review. | Conditional |
| [Reclining seats](https://www.recaro-automotive.com/fileadmin/01-products/documents/hotsheets/recaro-hotsheet-sportster-cs.pdf) | Original front seat pair | Evaluate Recaro Sportster CS seats with matching leather and factory-style trim. | Confirm rails, occupant height, belt geometry, folding access and seat certification. | Candidate |

## [Options](https://porschefanatics.com/projects/993-turbo-gt-sleeper/#lighter)

| Study item | Standard reference | GT Sleeper study | Verification | Status |
|---|---|---|---|---|
| [Lid beneath the spoiler](https://www.fvd.net/en-us/shop/rear-decklid-993-factory-design-for-fixed-spoiler-kevlar-carbon-for-paint-99351201001kev~p240069) | Original engine lid | Consider the FVD painted composite base for a fixed spoiler. | Confirm exact tea-tray provision, seal geometry, hinge loading and heat shields. | Candidate |
| [Protected street doors](https://www.fvd.net/en-us/shop/lightweight-door-993-kevlar-carbon-street-version-left-with-protection-bar-14-1-lbs-kev53100502~p282167) | Steel doors retained by default | Compare FVD carbon and aramid street doors with beams, glass, motors, mirrors, trim and handles. | Check both sides fully dressed, crash protection, water management and approvals. | Conditional |
| [Acoustic treatment](https://multimedia.3m.com/mws/media/879998O/3m-thinsulate-acoustic-insulation-tai3047.pdf) | Factory damping and insulation | Study 3M TAI3047 fibre under carpet, quarter trim and behind rear seats. Preserve thermal barriers. | Map heat and moisture. Exclude continuous exposure above 120 °C. Compare noise and damping. | Candidate |
| [Wheel inventory](https://pnr-prd2-pub2.newsroom.porsche.com/en/press-kits/50-years-porsche-turbo/The-911-Turbo-generations.html) | Factory hollow-spoke Turbo design | Retain original appearance. Establish what the donor already has. | Read wheel numbers and weigh tyres and wheels separately. Avoid credit for the historical design. | Retain |
| [Front lid](https://www.fvd.net/en-us/shop/lightweight-european-rs-front-hood-993-aluminum-17-6-lbs-8-kg-for-paint-genuine-99351101034grv~p242105) | Original bonnet, latch and supports | Compare a genuine aluminium 993 RS lid with one painted composite alternative. | Select one. Check Turbo fit, latch, supports, axle loads and complete painted mass. | Candidate |
| [Front wings](https://www.fvd.net/en-us/shop/wide-body-lightweight-front-fender-993-oe-style-kevlar-left-7-2-lb-fvd50399301lkev~p236875) | Turbo front arches | Compare FVD stock-profile widebody composite wings. | Check liner and fuel flap, headlamp and indicator datums, seams, tyre clearance and axle loads. | Candidate |
| [Engine perimeter panels](https://www.stuttgart-classica.co.uk/enginedrivetrain) | Original engine tin and seals | Consider black composite tinware from Stuttgart Classica. | Confirm Turbo fit with heat and steering, air sealing, resin temperature, fire and shield protection. | Candidate |
| [Front anti-roll bar](https://www.elephantracing.com/porsche/993/swaybars-drop-links-for-993/) | Turbo bar, links and bushes | Compare the Elephant Racing hollow 25.4 mm RS-style bar in black. | Confirm Turbo routing and wheel rates front to rear. RS comparison and C2/C4 listing need review. | Candidate |
| [Redundant hardware](https://porschefanatics.com/projects/993-turbo-gt-sleeper/#lighter) | Original loom and supports | Identify unused branches and duplicate brackets after the ECU and climate changes. | Verify retained circuits, earths, fusing and diagnostics. Count within the complete harness. | Candidate |
| [Concealed audio](https://porschefanatics.com/projects/993-turbo-gt-sleeper/#lighter) | Original grilles, amplifier and speakers if fitted | Compare compact audio modules behind existing trim. | Audit actual equipment, parasitic load, sound quality, cooling and service access. | Candidate |

## [Development](https://porschefanatics.com/projects/993-turbo-gt-sleeper/#builders)

| Study item | Standard reference | GT Sleeper study | Verification | Status |
|---|---|---|---|---|
| [Complete harness](https://porschefanatics.com/projects/993-turbo-gt-sleeper/#builders) | Donor wiring and protection | Develop one documented harness for engine control, climate and all retained cabin functions. | Prove conductor sizing, protection, grounds, fault diagnostics, continuity and service drawings. | Candidate |
| [Hidden interior supports](https://porschefanatics.com/projects/993-turbo-gt-sleeper/#builders) | Original trim and seat supports | Study leather-covered carbon door cards, console and parcel shelf. Evaluate removable floorboards separately. | Preserve steel floor, belt paths, padding, vents and airbag space. Qualify load-bearing supports. | Candidate |
| [Front steering assistance](https://porschefanatics.com/projects/993-turbo-gt-sleeper/#builders) | Engine-driven assistance and hydraulic rack | Assess a front electro-hydraulic pump driving the existing rack. | Compare steering feel, hydraulic reliability, electrical peak load, installed mass and axle reactions. | Candidate |
| [Headlamp supports](https://guntherwerks.com/programs/coupe/) | Original lights, lenses and adjusters | Study lighter aluminium or carbon lamp buckets behind standard trim. | Check optical alignment, vibration, heat, adjustment range, mounting life and service access. | Candidate |
| [Alternative wheel construction](https://porschefanatics.com/projects/993-turbo-gt-sleeper/#builders) | Original hollow-spoke benchmark | Investigate forged magnesium in the original Turbo pattern with five-lug fixing. | Compare like-for-like sizes and load ratings. Require coating, fatigue and inspection evidence. | Candidate |
| [Integrated charge cooling](https://porschefanatics.com/projects/993-turbo-gt-sleeper/#builders) | Original air-to-air cooler | Shorten air ducts and combine supports first. Study plenum-integrated liquid cooling separately. | Compare pressure loss and heat rejection. Include pumps, fluid and exchangers on the liquid option. | Candidate |

## [Precedents](https://porschefanatics.com/projects/993-turbo-gt-sleeper/#builders)

| Study item | Standard reference | GT Sleeper study | Verification | Status |
|---|---|---|---|---|
| [Theon GBR005](https://theondesign.com/press-release/gbr005-targa/) | 993 Turbo AWD coupé | 964 Targa precedent for custom wiring, trimmed carbon substrates and forward steering assistance. | Check system boundaries. Its 1,190 kg with fluids and claimed loom saving do not transfer. | Reference |
| [KALMAR 7-97 C1](https://kalmarautomotive.com/first-kalmar-automotive-7-97-in-california/) | Twin-turbo AWD and four seats | 993 AWD example with electric ancillaries, concealed audio, carbon panels and A/C. | The reported sub-1,215 kg running figure concerns a 401 hp naturally aspirated build with different glazing. | Reference |
| [Gunther Werks Turbo](https://guntherwerks.com/programs/turbo/) | AWD and rear seats retained | Review composite bodywork, upright design and alternative wheel materials. | Its advertised 2,700 lb curb mass is for a rear-drive two-seater. | Reference |
| [PS Autoart 993R](https://psautoart.com/993r/) | Factory glass and full cabin | Study the aluminium bonnet, lighter loom, front A/C and composite panels. | The 1,190 kg dry and 1,220 kg wet figures concern a stripped Carrera 2 with motorsport glazing. | Reference |
| [Singer Classic Turbo](https://singervehicledesign.com/press/singer-presents-results-of-classic-turbo-services/) | Turbo lid and AWD | Study integrated charge cooling, heated seats and climate packaging. | A rear-drive example without a comparable mass figure supplies no weight allowance. | Reference |

## [Body process](https://porschefanatics.com/projects/993-turbo-gt-sleeper/#bodywork)

| Study item | Standard reference | GT Sleeper study | Verification | Status |
|---|---|---|---|---|
| [01 · Record the shell](https://porschefanatics.com/projects/993-turbo-gt-sleeper/#bodywork) | Complete uncut donor | Capture body scan, fitted gaps, seams, glass openings, suspension points, diagonals and bare-shell mass. | Archive calibrated datums, repeatability and before-work photos. | Open |
| [02 · Support the shell](https://porschefanatics.com/projects/993-turbo-gt-sleeper/#bodywork) | Undisturbed apertures | Plan a verified jig with door aperture bracing and protected reference surfaces. | Approve the fixture and removal plan for glazing and trim before disturbing the donor. | Open |
| [03 · Trial assembly](https://porschefanatics.com/projects/993-turbo-gt-sleeper/#bodywork) | Original closures and seals | Dry-fit roof, quarters, beams, spoiler, glass, lids, seals and bumper covers together. | Measure fit, heat clearance, drainage, access and component removal. | Open |
| [04 · Joint qualification](https://porschefanatics.com/projects/993-turbo-gt-sleeper/#bodywork) | Factory joint network | Obtain engineering approval for substrates, adhesive, geometry, cure and galvanic isolation. | Require joint tests and an inspection plan before structural work. | Open |
| [05 · Surface finish](https://porschefanatics.com/projects/993-turbo-gt-sleeper/#bodywork) | Factory paint and texture | Match colour and panel finish, black hidden surfaces, gaps and visible hardware. | Compare witness panels under multiple lights and include coatings in mass records. | Open |
| [06 · Shell acceptance](https://porschefanatics.com/projects/993-turbo-gt-sleeper/#bodywork) | Recorded donor datums | Inspect joints and movement, then repeat alignment and water tests before final trim. | Require torsion, leak, crash-system and road-use evidence. | Open |

## [Release](https://porschefanatics.com/projects/993-turbo-gt-sleeper/#validation)

| Study item | Standard reference | GT Sleeper study | Verification | Status |
|---|---|---|---|---|
| [01 · Packaging](https://porschefanatics.com/projects/993-turbo-gt-sleeper/#validation) | Surveyed donor required | Verify the engine bay, AWD, front climate system and glazing in one coordinate frame. | Record measured clearances, tolerances, clashes and service access for each interface. | Open |
| [02 · Integrity](https://porschefanatics.com/projects/993-turbo-gt-sleeper/#validation) | Original load paths and protections | Review joints, crash systems, lubrication, thermal shields, charging and brakes. | Require inspection records and validated structural, hydraulic, thermal and electrical margins. | Open |
| [03 · Calibration](https://porschefanatics.com/projects/993-turbo-gt-sleeper/#validation) | Reference response and instruments | Exercise electronic throttle faults, boost, knock, VDO signals, idle, hot starts and climate. | Record independent signals and failures before accepting any power or road trial. | Open |
| [04 · Outcome](https://porschefanatics.com/projects/993-turbo-gt-sleeper/#validation) | Matched donor measurements | Weigh wet and at all four corners. Compare calibrated dyno output and controlled dynamic tests. | Document cooling, braking, handling and comfort against the same reference conditions. | Open |

Run `../../.venv-check/bin/python -B brief.py` in this folder to rebuild the register and check the empty measurement template offline.
