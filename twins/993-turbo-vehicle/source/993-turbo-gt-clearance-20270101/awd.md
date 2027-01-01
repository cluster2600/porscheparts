# Can the 993 Turbo AWD system take 712 N·m?

**Capacity remains unverified.** At the crank, 712 N·m is 31.9% above the standard engine's 540 N·m peak. The original engine figure establishes a reference load only. A suitable clutch listing exists, but none of the sources checked establishes the allowable torque of the complete G64.51 driveline for this duty. Leave the vehicle torque limit unset. A 650 mechanical hp objective at 6,500 rpm requires about 712.1 N·m at that point. Lower engine speeds could produce more torque.

Machine-readable verdict (`awd.json`) · 144 load cases (`awd_loads.csv`) · 8 duty cases (`awd_duty.csv`) · Joint envelopes (`awd_cv.csv`) · [Reproduce](awd.py)

## What the documents support

The reference is a European MY96-onward Turbo with a G64.51, pending identification of the donor. Porsche's handbook pp. 124–125 gives the engine rating, transaxle layout and ratios. The local PET (p. 10) identifies the G64.51 for the Turbo. [GBOX](https://www.gboxweb.com/993specs.html) independently lists its six rounded ratios and final drive. [Porsche's AWD history](https://newsroom.porsche.com/en/history/porsche-all-wheel-drive-milestones-lohner-porsche-cisitalia-racing-car-carrera-4-viscous-coupling-porsche-traction-management-ptm-911-turbo-15046.html) describes direct rear drive with a passive, slip-dependent viscous front take-off.

| Link in load path | PET PDF pages and candidate parts | Evidence still needed |
|---|---|---|
| Flywheel and input | 46, 151. M64.60 dual-mass 996 114 012 50, cover 964 116 028 53 | Exact stack, clamp load, release travel, torsional response, hot slip and wear |
| Six-speed and final drive | 160, 174, 176–178. G64.51, 964 300 020 51, rear 964 302 911 74, 31/9 | Per-gear load and speed limits, tooth contact, bending, bearings, case stiffness and fatigue duty |
| Rear differential | 188. GKN 950 332 083 03, 22/40% | Actual load-dependent locking, preload, temperature and side gear capacity. These percentages describe the rear differential, separate from front torque share |
| Front take-off | 155, 191. Tube 964 421 012 24, viscous unit 964 339 021 01, drive shaft 964 302 112 06 | Coupling torque versus slip, time and temperature, heat rejection, tube shaft strength, splines, joints, critical speed |
| Front final drive | 193. Z64.20 revisions 964 349 010 22/23/24, 31/9 | Identify fitted ratio and revision, torque rating and overspeed capability |
| Wheel drives | 234. Front 993 349 038 03, joint 964 349 030 00. 276. Turbo rear 993 332 024 10 through MY96 or 12/13 from MY97, joints 928 332 030 08 or 993 332 030 00 respectively | Measured working lengths, torque vs articulation and plunge, spline root and shaft fatigue data, hub and fastener loads |

These are catalogue candidates. The [scan and mounting study](../993-turbo-estimates-20261229/README.md) uses a 964 Carrera 2 body and provisional shaft centres. It supplies no Turbo spline geometry, heat treatment or bearing life. A stress or life prediction using those shapes would be unfounded.

## Clutch choices

- The [FVD 116 103 11](https://www.fvd.net/de/shop/sportkupplungskit-965-993-996-997-turbo-gt2-fuer-ems-790-nm-fvd11610311~p270173) listing includes the 993 Turbo, a sprung disc for cars already fitted with a lightweight flywheel. Its claimed 790 N·m exceeds 712 by 78 N·m. This difference is only 11% of demand. A hypothetical 25% overshoot to 890 N·m exceeds the listing by 100 N·m. The [950 N·m version](https://www.fvd.net/de/shop/sportkupplungskit-race-fuer-ems-950nm-fvd11610312~p274950) uses a rigid disc, changing the torsional design.
- An alternative for a road-oriented car would retain the original dual-mass architecture. The SACHS catalogue p. 7 lists cover 883082 999764 at 890 N·m with organic and 1,300 N·m with sintered friction material. Page 274 (p. 274) identifies rigid discs 881864 001098 and 881864 999944. [The application listing](https://www.sachsperformance.com/en/clutch-kit/competition-clutch/porsche-911-993/3-6-turbo-4-300kw) specifies the original flywheel. Neither rating transfers to the trial sprung single-mass twin. The flywheel itself still needs a rating.

No kit is selected, fitted or qualified here. Resolve thermal fade, engagement energy, gearbox rattle, torsional modes, release geometry and fasteners with the supplier for the exact combination.

## What 712 N·m asks of each part

The calculation multiplies crank torque by the selected tooth ratio. A hypothetical fraction of the resulting torque goes forward through the coupling and shaft with unit transfer ratio. Each axle multiplies its pinion input by 31/9. Positive steady drive, no losses, equal left and right share in the main columns. Wheel traction, compliance, torque reversals and inertia can change these loads.

| Gear | Teeth | Output N·m | Per rear shaft at 5% front N·m |
|---|---:|---:|---:|
| 1 | 42/11 | 2,719 | 4,448 |
| 2 | 43/20 | 1,531 | 2,505 |
| 3 | 39/25 | 1,111 | 1,817 |
| 4 | 40/33 | 863 | 1,412 |
| 5 | 36/37 | 693 | 1,133 |
| 6 | 30/40 | 534 | 874 |

First gear implies 9,364 N·m combined at the two axles. With zero front share each rear shaft would see 4,682 N·m if equally loaded. At 40% front share the coupling would need to transfer 1,087 N·m and each front shaft 1,873 N·m. The load table (`awd_loads.csv`) spans 0%, 5%, 20% and 40% front share and 1×, 1.25× and 1.5× load factors on both 540 and 712 N·m. A separate 61/39 rear split illustrates sensitivity to unequal load if the difference is 22% of axle torque. No fixed split, maximum share or actual shock amplitude is implied. The model imposes loads to identify test requirements.

**Service test versus capacity.** The Carrera 4 workshop supplement, PDF pp. 57–58 (`../993-turbo-estimates-20261229/review/workshop-II.pdf#page=57`) and [1997 Turbo service transcription](https://workshop-manuals.com/porsche/911_turbo_awd/f6-3600cc_3.6l_sohc_twin_turbo/transmission_and_drivetrain/differential_assembly/viscous_coupling_differential/component_information/testing_and_inspection/) give the same room-temperature diagnostic example, approximately 580–1,180 N summed front roller force at 3 mph after 20 seconds. With the assumed 1.94 m rollout, force × radius ÷ final ratio gives 52–106 N·m equivalent at the pinion if drag is neglected. The example tests operation at one speed difference. It supplies no peak forward-drive or sustained heat rating.

**Thermal sensitivity.** The 445-row reference speed trace (`../993-turbo-awd-20261227/shaft-speeds.csv`) gives 400 engaged samples. Apply the lower of the torque and power ceilings at each engine speed, 540 N·m / 300 kW or 712 N·m / 484.7 kW. These are artificial loading envelopes on the same time axis. For hypothetical 1% greater front rollout the pinion speed difference is rear speed ÷ 101. Convert that speed difference to radians per second, multiply by imposed coupling torque, and integrate over 27.96 s of same-gear intervals, omitting shifts. At 20% share, equivalent slip energy rises from 16.2 to 22.3 kJ. At 40% the GT case reaches 44.6 kJ. No coupling curve, temperatures, acceleration time or road performance are predicted.

**CV joints.** Reprocessing 10,044 corner poses (`../993-turbo-damper-20261229/corners.csv`) over the extended ±80 mm screen yields peak outer angles of 26.64° front and 10.65° rear at nominal stations. Total span changes are 36.31 mm front and 8.07 mm rear. All station sensitivities (`awd_cv.csv`) include the separate centred-stroke comparison using only saved grid points. Physical travel limits and rated joint loads at angle remain unknown. The extrema and maximum torque need not occur simultaneously.

## Decision and reproduction

Identify the fitted parts and revisions first. Request continuous, transient and fatigue limits by gear, speed, temperature, articulation and load cycles from Porsche or a qualified gearbox builder and component suppliers. Obtain the actual engine torque curve and duty spectrum including shifts, wheel hop and coast. Require a professionally instrumented torsional, thermal and endurance test plan and post-test inspection before assigning an operating limit. The 712 N·m question remains open.

Run `../../.venv-check/bin/python -B awd.py` here with local Poppler. The script verifies input hashes, reads the handbook and PET ratios, checks torque and power balance and independently checks integrated dissipation. Unverified ratings remain null. Supplier pages are cited separately for human review.
