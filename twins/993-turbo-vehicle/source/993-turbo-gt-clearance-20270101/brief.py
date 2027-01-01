"""Offline engineering decisions for the two 993 twins. No page content fetched at build time."""
import csv
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent
PROJECT = 'https://porschefanatics.com/projects/993-turbo-gt-sleeper/'
# Additional links extracted from the project. Supplier comparisons require revalidation.
links = {
    'Decklid':'https://www.fvd.net/en-us/shop/rear-decklid-993-factory-design-for-fixed-spoiler-kevlar-carbon-for-paint-99351201001kev~p240069',
    'Doors':'https://www.fvd.net/en-us/shop/lightweight-door-993-kevlar-carbon-street-version-left-with-protection-bar-14-1-lbs-kev53100502~p282167',
    'Acoustics':'https://multimedia.3m.com/mws/media/879998O/3m-thinsulate-acoustic-insulation-tai3047.pdf',
    'Wheels':'https://pnr-prd2-pub2.newsroom.porsche.com/en/press-kits/50-years-porsche-turbo/The-911-Turbo-generations.html',
    'Bonnet':'https://www.fvd.net/en-us/shop/lightweight-european-rs-front-hood-993-aluminum-17-6-lbs-8-kg-for-paint-genuine-99351101034grv~p242105',
    'FrontWings':'https://www.fvd.net/en-us/shop/wide-body-lightweight-front-fender-993-oe-style-kevlar-left-7-2-lb-fvd50399301lkev~p236875',
    'CoolingTin':'https://www.stuttgart-classica.co.uk/enginedrivetrain',
    'RollBar':'https://www.elephantracing.com/porsche/993/swaybars-drop-links-for-993/',
    'FrontSeats':'https://www.recaro-automotive.com/fileadmin/01-products/documents/hotsheets/recaro-hotsheet-sportster-cs.pdf',
    'Theon':'https://theondesign.com/press-release/gbr005-targa/',
    'Kalmar':'https://kalmarautomotive.com/first-kalmar-automotive-7-97-in-california/',
    'GuntherWerks':'https://guntherwerks.com/programs/turbo/',
    'PSAutoart':'https://psautoart.com/993r/',
    'Singer':'https://singervehicledesign.com/press/singer-presents-results-of-classic-turbo-services/',
    'LampCarriers':'https://guntherwerks.com/programs/coupe/',
}
sections = {
    'Constraints':'brief', 'Engine':'blueprint', 'Air and controls':'blueprint',
    'Electrical':'blueprint', 'Driveline':'blueprint', 'Chassis':'blueprint',
    'Body':'blueprint', 'Options':'lighter', 'Development':'builders',
    'Precedents':'builders', 'Body process':'bodywork', 'Release':'validation',
}
register = []

def add(key, title, stock, sleeper, check, status='Candidate'):
    register.append(dict(id=key,group=group,title=title,stock=stock,sleeper=sleeper,check=check,
                         source=links.get(key,PROJECT+'#'+sections[group]),status=status))

group = 'Constraints'
add('Donor','Reference vehicle','European 993 Turbo, M64/60','Use the same donor and coordinate frame throughout.','Record VIN variant, build date, options and prior repairs.','Retain')
add('Glass','Glazing','Original safety glass','Keep every original pane and its seals. Exclude polycarbonate.','Survey apertures, operate the windows and check for leaks.','Retain')
add('Seats','Four places','Two front seats and a rear pair','Preserve the rear cabin, headroom, access and legroom.','Check front recline, slide, egress and rear seating with occupants.','Retain')
add('Belts','Restraints','Factory belt hardware and anchors','Keep the restraints and their structural attachments intact.','Verify anchors, routing, retractor operation and airbag clearance.','Retain')
add('Appearance','Exterior identity','Turbo contours and donor paint','Match panel gaps, body colour, lamps and wheel design. Use satin black hidden faces.','Overlay the donor scan and inspect paint samples, fasteners and undersides.','Retain')
add('Comfort','Road manners','Quiet idle, working climate and instruments','Keep demist, cabin comfort, audio, diagnostic access and reliable starts.','Log hot restarts, idle sound, cold visibility and cabin noise under load.','Retain')
add('Mass','Wet mass','Brief assumption of 1,500 kg','Plan for 1,286.8 kg, a 213.2 kg reduction. Test the separate 90+ kg rear hypothesis.','Weigh both cars at matched fluid levels and locate every removed and installed assembly.','Target')
add('Power','Output','408 PS reference','Investigate 650 mechanical hp at the crank, about 505 hp/t at target mass.','Confirm the power convention, correction method, dyno results and actual mass.','Target')

group = 'Engine'
add('Crankcase','M64 case and crank','3.6 L flat six','Measure and blueprint the case for a nominal 4.0 L build.','Survey main bores, stud pattern, webs and decks. Validate crank torsion and hot clearances.')
add('Cylinders','Barrels','Original cylinder set','Evaluate LN Engineering billet aluminium barrels.','Establish bore spacing, wall thickness, spigots, sealing, coatings and cooling.')
add('Pistons','Pistons and pins','Original pistons, pins and rings','Evaluate Mahle Motorsport forged box-strut pistons.','Measure deck height, compression, expansion, skirt and valve clearance through the cycle.')
add('Rods','Connecting rods','Original six rod assemblies','Compare Pankl and Arrow titanium rods.','Verify pin and journal interfaces, bolt loads, fatigue, balance and service life.')
add('ValveGear','Valvetrain','Factory valve gear','Investigate hollow-stem valves and titanium spring retainers.','Verify stem heat rejection, spring dynamics, cam contact and piston clearance.')
add('OilPump','Dry-sump system','M64 pressure and scavenge stages','Study adapting the 997 GT3 pump to the case.','Compare drive fit, port alignment, scavenging, aeration, pressure and oil temperature.')
add('CoolingFan','Fan and drive','Separate fan and generator belts','Study a CFRP impeller and housing with one common belt drive.','Check actual groove planes, fan speed, airflow, balance, thermal fatigue and containment.')

group = 'Air and controls'
add('Throttles','Individual throttles','Original common throttle','Evaluate six electronic throttles from Adapt Motorsport or AT Power.','Measure port centres and linkage. Validate synchronization and safe fault response.')
add('Plenums','Charge plenums','Original intercooler under Turbo lid','Keep the lid and glass intact. Fit shallow plenums under the existing profile.','Measure hot clearances during engine movement, distribution and pressure drop.')
add('ECU','Engine management','Factory DME and airflow measurement','Compare MoTeC M130 and Syvecs S7-Plus with speed-density estimation.','Prove sensor plausibility, throttle faults, idle, knock response and boost limits on a bench.')
add('Gauges','VDO instruments','Five analog dials','Drive the original displays via a signal converter.','Calibrate each signal and warning function against independent references, including failures.')
add('Turbo','Turbo matching','Twin turbochargers','Retain two turbos and select maps for the 4.0 L duty cycle.','Check surge margin, shaft speed, response, exhaust temperature and cooling on measured maps.')
add('Exhaust','Exhaust system','Turbo headers, catalysts and silencers','Study thin Inconel headers, titanium fixings, 200-cell catalysts and lighter silencers.','Check backpressure, radiation, expansion, shielding, emissions and cabin and exterior sound.')

group = 'Electrical'
add('Climate','Front climate package','Rear belt-driven compressor','Move compression forward. Compare Classic Retrofit Electrocooler with the ElectroKlima study.','Confirm a stock-profile air path, water control, hose service, demist and front axle load.')
add('Alternator','Charging','115 A reference generator','Study high-output generation including the 240 A option.','Measure hot idle with actual pulley ratio and safety loads. Check wiring protection and reserve.')
add('Heater','Heater blower bypass','Engine heat and after-run cooling','Keep original heating available while assessing the proposed bypass.','Prove glass clearing, fume isolation and after-run thermal protection before any deletion.','Conditional')
add('Starter','Starting system','Factory starter and cable','Compare a lighter geared starter.','Check ring-gear mesh, cold cranking, cable drop, heat soak and repeated hot starts.')
add('Battery','Starter battery','Original battery and restraint','Evaluate a compact lithium unit with compatible charging and protection.','Confirm cold current, reserve, temperature limits, retention, fault protection and transients.')

group = 'Driveline'
add('AWD','All-wheel drive','Front and rear torque paths','Preserve the full AWD system.','Trace load through the coupling, propeller shaft, differentials, CV joints and hubs at peak demand.','Retain')
add('Gearbox','Manual gearbox','G64.51 six-speed reference','Keep the manual transmission and shift character.','Obtain allowable torques and duty cycles. Evaluate gears, shafts, bearings, lubrication and launch.','Retain')
add('Flywheel','Flywheel','Dual-mass flywheel','Consider a GT2 or RS single-mass alternative.','Check crank attachment, starter ring, speed pickup, torsional resonance and idle rattle.')
add('Clutch','Clutch','Factory clutch assembly','Evaluate a Sachs sprung-hub clutch with the selected flywheel.','Verify spline engagement, stack, release travel, torque margin and launch heat.')
add('Mounts','Powertrain mounts','Factory isolation system','Investigate RS-style rubber mounts.','Measure stiffness, powertrain roll, joint alignment and cabin vibration.')
add('Crossmember','Powertrain support','Factory support and hardware','Assess a titanium crossmember.','Survey all mounting interfaces. Prove load paths, fatigue, joining and corrosion isolation.')

group = 'Chassis'
add('Carriers','Front uprights','Standard ride height and carriers','Compare Elephant Racing billet uprights at the proposed lowered height.','Verify AWD shaft, bearing and brake interfaces, scrub, travel, joint limits and wheel clearance.')
add('TieRods','Steering links','Factory tie rods','Evaluate GT2 tie rods with the revised uprights.','Sweep toe through bump and steering lock. Check joint travel and rack clearance.')
add('RearLinks','Rear links','Original multilink suspension','Evaluate DRS links and a titanium alternative.','Measure loaded compliance, fatigue and rear steer before selecting alignment.')
add('Brakes','Brake package','Standard discs, calipers and hydraulics','Evaluate carbon-ceramic discs as a complete braking system.','Check friction pairing, thermal cycles, pedal feel, ABS, balance and unsprung mass.')
add('WheelBolts','Wheel retention','Original five-lug hardware','Study titanium wheel fasteners with the same external appearance.','Qualify seat geometry, engagement, preload retention, fatigue and galvanic protection.')

group = 'Body'
add('Roof','Roof','Original steel roof and donor options','Study a bonded composite roof with a continuous outer skin.','Verify the load path, stiffness, glazing, drainage and occupant protection.')
add('Quarters','Rear quarters','Factory Turbo rear arches','Preserve the widebody profile in painted composite panels.','Confirm seams, hinge and latch interfaces, wheel travel and thermal barriers.')
add('Spoiler','Rear spoiler','Original tea-tray profile','Investigate a lighter composite assembly with the same exterior shape.','Check aerodynamic loads, latch, supports, intercooler seals and heat shielding.')
add('Beams','Impact structures','Factory beams and bumper covers','Assess composite bumper structures under the original covers.','Retain original protection until crash performance and attachments receive independent review.','Conditional')
add('FrontSeats','Reclining seats','Original front seat pair','Evaluate Recaro Sportster CS seats with matching leather and factory-style trim.','Confirm rails, occupant height, belt geometry, folding access and seat certification.')

group = 'Options'
add('Decklid','Lid beneath the spoiler','Original engine lid','Consider the FVD painted composite base for a fixed spoiler.','Confirm exact tea-tray provision, seal geometry, hinge loading and heat shields.')
add('Doors','Protected street doors','Steel doors retained by default','Compare FVD carbon and aramid street doors with beams, glass, motors, mirrors, trim and handles.','Check both sides fully dressed, crash protection, water management and approvals.','Conditional')
add('Acoustics','Acoustic treatment','Factory damping and insulation','Study 3M TAI3047 fibre under carpet, quarter trim and behind rear seats. Preserve thermal barriers.','Map heat and moisture. Exclude continuous exposure above 120 °C. Compare noise and damping.')
add('Wheels','Wheel inventory','Factory hollow-spoke Turbo design','Retain original appearance. Establish what the donor already has.','Read wheel numbers and weigh tyres and wheels separately. Avoid credit for the historical design.','Retain')
add('Bonnet','Front lid','Original bonnet, latch and supports','Compare a genuine aluminium 993 RS lid with one painted composite alternative.','Select one. Check Turbo fit, latch, supports, axle loads and complete painted mass.')
add('FrontWings','Front wings','Turbo front arches','Compare FVD stock-profile widebody composite wings.','Check liner and fuel flap, headlamp and indicator datums, seams, tyre clearance and axle loads.')
add('CoolingTin','Engine perimeter panels','Original engine tin and seals','Consider black composite tinware from Stuttgart Classica.','Confirm Turbo fit with heat and steering, air sealing, resin temperature, fire and shield protection.')
add('RollBar','Front anti-roll bar','Turbo bar, links and bushes','Compare the Elephant Racing hollow 25.4 mm RS-style bar in black.','Confirm Turbo routing and wheel rates front to rear. RS comparison and C2/C4 listing need review.')
add('LoomAudit','Redundant hardware','Original loom and supports','Identify unused branches and duplicate brackets after the ECU and climate changes.','Verify retained circuits, earths, fusing and diagnostics. Count within the complete harness.')
add('Audio','Concealed audio','Original grilles, amplifier and speakers if fitted','Compare compact audio modules behind existing trim.','Audit actual equipment, parasitic load, sound quality, cooling and service access.')

group = 'Development'
add('CustomLoom','Complete harness','Donor wiring and protection','Develop one documented harness for engine control, climate and all retained cabin functions.','Prove conductor sizing, protection, grounds, fault diagnostics, continuity and service drawings.')
add('TrimSupports','Hidden interior supports','Original trim and seat supports','Study leather-covered carbon door cards, console and parcel shelf. Evaluate removable floorboards separately.','Preserve steel floor, belt paths, padding, vents and airbag space. Qualify load-bearing supports.')
add('Steering','Front steering assistance','Engine-driven assistance and hydraulic rack','Assess a front electro-hydraulic pump driving the existing rack.','Compare steering feel, hydraulic reliability, electrical peak load, installed mass and axle reactions.')
add('LampCarriers','Headlamp supports','Original lights, lenses and adjusters','Study lighter aluminium or carbon lamp buckets behind standard trim.','Check optical alignment, vibration, heat, adjustment range, mounting life and service access.')
add('MagnesiumWheels','Alternative wheel construction','Original hollow-spoke benchmark','Investigate forged magnesium in the original Turbo pattern with five-lug fixing.','Compare like-for-like sizes and load ratings. Require coating, fatigue and inspection evidence.')
add('ChargeCooling','Integrated charge cooling','Original air-to-air cooler','Shorten air ducts and combine supports first. Study plenum-integrated liquid cooling separately.','Compare pressure loss and heat rejection. Include pumps, fluid and exchangers on the liquid option.')

group = 'Precedents'
add('Theon','Theon GBR005','993 Turbo AWD coupé','964 Targa precedent for custom wiring, trimmed carbon substrates and forward steering assistance.','Check system boundaries. Its 1,190 kg with fluids and claimed loom saving do not transfer.','Reference')
add('Kalmar','KALMAR 7-97 C1','Twin-turbo AWD and four seats','993 AWD example with electric ancillaries, concealed audio, carbon panels and A/C.','The reported sub-1,215 kg running figure concerns a 401 hp naturally aspirated build with different glazing.','Reference')
add('GuntherWerks','Gunther Werks Turbo','AWD and rear seats retained','Review composite bodywork, upright design and alternative wheel materials.','Its advertised 2,700 lb curb mass is for a rear-drive two-seater.','Reference')
add('PSAutoart','PS Autoart 993R','Factory glass and full cabin','Study the aluminium bonnet, lighter loom, front A/C and composite panels.','The 1,190 kg dry and 1,220 kg wet figures concern a stripped Carrera 2 with motorsport glazing.','Reference')
add('Singer','Singer Classic Turbo','Turbo lid and AWD','Study integrated charge cooling, heated seats and climate packaging.','A rear-drive example without a comparable mass figure supplies no weight allowance.','Reference')

group = 'Body process'
add('Datums','01 · Record the shell','Complete uncut donor','Capture body scan, fitted gaps, seams, glass openings, suspension points, diagonals and bare-shell mass.','Archive calibrated datums, repeatability and before-work photos.','Open')
add('Fixture','02 · Support the shell','Undisturbed apertures','Plan a verified jig with door aperture bracing and protected reference surfaces.','Approve the fixture and removal plan for glazing and trim before disturbing the donor.','Open')
add('TrialFit','03 · Trial assembly','Original closures and seals','Dry-fit roof, quarters, beams, spoiler, glass, lids, seals and bumper covers together.','Measure fit, heat clearance, drainage, access and component removal.','Open')
add('Bonding','04 · Joint qualification','Factory joint network','Obtain engineering approval for substrates, adhesive, geometry, cure and galvanic isolation.','Require joint tests and an inspection plan before structural work.','Open')
add('Finish','05 · Surface finish','Factory paint and texture','Match colour and panel finish, black hidden surfaces, gaps and visible hardware.','Compare witness panels under multiple lights and include coatings in mass records.','Open')
add('Assembly','06 · Shell acceptance','Recorded donor datums','Inspect joints and movement, then repeat alignment and water tests before final trim.','Require torsion, leak, crash-system and road-use evidence.','Open')

group = 'Release'
add('Package','01 · Packaging','Surveyed donor required','Verify the engine bay, AWD, front climate system and glazing in one coordinate frame.','Record measured clearances, tolerances, clashes and service access for each interface.','Open')
add('Integrity','02 · Integrity','Original load paths and protections','Review joints, crash systems, lubrication, thermal shields, charging and brakes.','Require inspection records and validated structural, hydraulic, thermal and electrical margins.','Open')
add('Calibration','03 · Calibration','Reference response and instruments','Exercise electronic throttle faults, boost, knock, VDO signals, idle, hot starts and climate.','Record independent signals and failures before accepting any power or road trial.','Open')
add('Measurement','04 · Outcome','Matched donor measurements','Weigh wet and at all four corners. Compare calibrated dyno output and controlled dynamic tests.','Document cooling, braking, handling and comfort against the same reference conditions.','Open')

# One installed comparison per boundary. Record mutually exclusive options together.
ledger = [
    ('Case','Crankcase Cylinders Pistons Rods ValveGear','Long block including crank, heads and all internal hardware',''),
    ('Oil','OilPump','Pump, drives, adapters, lines and change in oil inventory',''),
    ('Fan','CoolingFan','Fan, housing, shaft, belts, pulleys, guards and idler','Generator excluded.'),
    ('Induction','Throttles Plenums ChargeCooling','Throttle units, plenums, cooler, ducts, sensors and supports','One cooler layout. Include liquid circuit mass if used.'),
    ('Control','ECU Gauges','ECU, converters, enclosures and local supports','Retain the VDO gauges. Harness excluded.'),
    ('Boost','Turbo','Turbo pair, controls, lines and hardware',''),
    ('HotSide','Exhaust','Headers to tips including catalyst assemblies, heat shields and mounts',''),
    ('HVAC','Climate Heater','All removed and added climate equipment, hoses, fluids, seals and fittings','Enter retained heat equipment on both sides or exclude on both.'),
    ('Generator','Alternator','Generator and unique mounting hardware','Drive hardware in Fan.'),
    ('Starting','Starter','Starter, mounting and heat protection',''),
    ('Storage','Battery','Battery, restraint, enclosure and battery management',''),
    ('Wiring','LoomAudit CustomLoom','Complete harness, grounds, fuses, relays and wiring supports','Theon cites about 40 kg. Its scope differs. No duplicate branch savings.'),
    ('Traction','AWD Gearbox','Transaxle, driveline, shafts, differentials and associated fluids','Exclude clutch and engine-side mounts.'),
    ('Coupling','Flywheel Clutch','Flywheel, fasteners, clutch and release assembly','Compare a matched combination.'),
    ('Support','Mounts Crossmember','Powertrain crossmember, mount pair and fasteners',''),
    ('FrontLinks','Carriers TieRods','Uprights, steering links and changed bearing hardware','Record change by side and unsprung share.'),
    ('RearLinks','RearLinks','Rear links and all joints','Record change by side and unsprung share.'),
    ('Steering','Steering','Assistance pump, controls, mounts, lines, rack and fluid','A relocation can increase total mass.'),
    ('RollBar','RollBar','Bar, bushes, clamps and both drop links','Half the mass refers to an RS bar, not this donor.'),
    ('Brakes','Brakes','Rotors, calipers, pads, hydraulics and any cooling kit','Measure each corner and the rotating share.'),
    ('WheelSet','Wheels MagnesiumWheels WheelBolts','Complete wheels with tyres, valves, balance weights and hardware','Porsche historical 3 kg per wheel is already embodied if hollow spokes are fitted.'),
    ('Roof','Roof','Roof panel, original roof equipment, adhesive, reinforcement and finish',''),
    ('RearBody','Quarters','Both dressed quarters with joints, protection and paint',''),
    ('Tail','Spoiler Decklid','Painted lid, spoiler, supports, latch, seals and shielding','FVD lists 2.83 kg for a panel only.'),
    ('Impact','Beams','Both beam assemblies, absorbers, covers and fixings','Maintain the original protection baseline.'),
    ('FrontSeats','FrontSeats','Seat pair including mechanisms, rails, upholstery and fasteners','Sportster CS about 15 kg per seat before mounts.'),
    ('Doors','Doors','Full door pair, protection, glass, electrics, mirrors, handles and door cards','FVD lists 6.4 kg and compares about 8 kg saved per side. Confirm both complete assemblies.'),
    ('Cabin','TrimSupports Acoustics','Console, rear shelf, floorboards, carpets and acoustic and thermal layers','Account for door cards only in Doors.'),
    ('Bonnet','Bonnet','One painted front lid with latch and supports','FVD compares steel 14.8 kg with RS aluminium 8 kg. Composite is an alternative.'),
    ('Wings','FrontWings','Both front wings with paint, seals, liners and hardware','FVD lists about 3.3 kg per replacement panel.'),
    ('Tin','CoolingTin','Black cooling perimeter panels, seals and heat barriers',''),
    ('Audio','Audio','Amplifier, speakers, grilles and attachments','Only if present. All cables in Wiring.'),
    ('Lighting','LampCarriers','Complete lamp assemblies with carriers, adjusters and hardware',''),
]

def build():
    index = {row['id']:row for row in register}
    assert len(index)==len(register)==73 and {r['group'] for r in register}==set(sections)
    assert all(re.fullmatch(r'[A-Za-z][A-Za-z_0-9]*',r['id']) and r['source'].startswith('https://')
               and all(isinstance(v,str) and v for v in r.values()) for r in register)
    assert set(links)<=set(index)
    components = [r['id'] for r in register if r['group'] not in {'Constraints','Precedents','Body process','Release'}]
    assert sorted(components)==sorted(k for _,members,_,_ in ledger for k in members.split())
    assert len({key for key,*_ in ledger})==len(ledger)
    template = ROOT/'mass.csv'
    rows = []
    for key,members,scope,notes in ledger:
        refs = [index[k] for k in members.split()]
        rows.append(dict(id=key,title=' / '.join(r['title'] for r in refs),members=members,scope=scope,
                         removed_kg='',installed_kg='',saving_kg='',removed_x_mm='',installed_x_mm='',
                         scale_record='',source=next((links[k] for k in members.split() if k in links),refs[0]['source']),
                         comparison_only=notes))
    if template.exists():
        with template.open(newline='') as f:
            if list(csv.DictReader(f)) != rows:
                raise ValueError('The mass template was edited. Preserve measurements before regenerating it.')
    else:
        with template.open('x',newline='') as f:
            writer=csv.DictWriter(f,fieldnames=rows[0].keys())
            writer.writeheader()
            writer.writerows(rows)
    (ROOT/'brief.json').write_text(json.dumps(register,indent=2,ensure_ascii=False)+'\n')
    doc = ['# 993 Turbo · Design register',
           '',f'[GT Sleeper project]({PROJECT}) · [Register data](brief.json) · [Measurement template](mass.csv)',
           '',f'{len(register)} entries cover the retained functions, candidate hardware, development options, precedents, body process and acceptance tests. Each row states intent and the evidence still needed. No part is released. The project images supply no dimensions. The stock column describes reference functions and donor items to inspect. Confirm actual specification against the VIN.',
           '', '## Mass accounting',
           '',f'The {len(components)} hardware and development entries map once each into {len(rows)} complete comparison groups. None has verified before and after masses. Leave the totals unknown. The project starts with an assumed 1,500 kg and proposes removing 213.2 kg, yielding a design point of 1,286.8 kg. Rebase against the actual wet donor before accepting a reduction. Treat 650 hp as mechanical horsepower for this comparison. At 1,286.8 kg the 460 hp/t reference requires about 592 hp.',
           '', 'Copy the CSV for each donor and build. Record net saving as removed minus installed mass on one calibrated scale. Include all hardware, coatings, adhesives, shields and fluids. Keep matched fuel levels and occupants. Weigh four corners for both complete cars. Record wheel and brake assemblies per corner with separate rotating and unsprung shares.',
           '', 'Measure positions in mm from the front axle, positive forward. Use the measured wheelbase L. A mass m at coordinate x contributes −m x / L at the rear axle and m (1 + x / L) at the front. Evaluate removed and installed contributions separately. Split assemblies that span the rear axle before testing the rear overhang target. A 90 kg reduction behind the axle is a subset of the overall target. Never add it twice.',
           '', 'Keep the original steel doors unless the protected alternative passes structural review. Evaluate one front lid per build. The [composite bonnet lead](https://clubautosport.co.uk/product/porsche-964-965-bonnet/) names the 964/965 in its URL, so obtain separate Turbo fitment evidence. Do not transfer savings from another car.',
           '', '## Evidence and traceability',
           '', 'The register was transcribed from the linked virtual project on 1 January 2027. Source page SHA-256 `cc9008b4bda80956a36d55ae384c68b1b52f809e4c002ac42ee983716a0bb6fb`. The linked builder and vendor pages are research leads from that project. No independent supplier confirmation is assumed. The [earlier engine study](../993-turbo-calibration-20261229/README.md) documents the M64/60 baseline. The [winter study](../993-turbo-winter-20270101/README.md) explores visible vents and other climate options that require separate assessment against the unchanged exterior and glazing.',
           '', 'For all titanium candidates obtain alloy, manufacturing process, orientation if additive, finishing, heat treatment, inspection, load spectrum, fatigue, fastener and galvanic compatibility records. Structural, steering, wheel, brake, restraint and powertrain decisions require qualified review. Retain physical evidence separately from any AI proposal or simulation result.']
    for section,anchor in sections.items():
        doc.extend(['',f'## [{section}]({PROJECT}#{anchor})','',
                    '| Study item | Standard reference | GT Sleeper study | Verification | Status |',
                    '|---|---|---|---|---|'])
        for r in register:
            if r['group']==section:
                doc.append('| [{title}]({source}) | {stock} | {sleeper} | {check} | {status} |'.format(**r))
    doc.extend(['','Run `../../.venv-check/bin/python -B brief.py` in this folder to rebuild the register and check the empty measurement template offline.'])
    (ROOT/'brief.md').write_text('\n'.join(doc)+'\n')
    print(len(register),'entries,',len(components),'hardware and development items,',len(rows),'distinct weighing groups')

if __name__=='__main__':
    build()
