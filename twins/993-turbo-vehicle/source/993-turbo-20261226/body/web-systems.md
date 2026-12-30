# Stock 993 Turbo · additional systems evidence

25 December 2026 · [Swiss 1PF316 profile](../job/profile.json) · [Original source review](../sources.md) · [20-system register](../gpu993/systems.json)

The simulated vehicle remains the 300 kW M64/60 with G64.51 and the original spoiler. The findings below extend the documentary record. None changes the archived GPU inputs or establishes the measured state of an individual car.

## Swiss configuration

Rechecked [ASTRA TG-Automobil.txt](https://opendata.astra.admin.ch/ivzod/2000-Typengenehmigungen_TG_TARGA/2200-Basisdaten_TG_ab_1995/TG-Automobil.txt) in the [30 July 2026 release](https://opendata.astra.admin.ch/ivzod/2000-Typengenehmigungen_TG_TARGA/2200-Basisdaten_TG_ab_1995/). The 1PF316 record, line 76,007 including the header, matches the earlier SHA-256 beginning `2515162468cd`. Field numbers below are one-based. The [readable record](https://www.dauto.ch/de/typenscheine/1pf316-porsche-911-turbo) gives corresponding labels.

| System | Evidence and use |
|---|---|
| Shell and aerodynamics | Fields 200–203 distinguish the original spoiler integrated into the engine lid from the optional front and rear spoiler sets Aerokit Turbo II (approval ending 0004*05) and Aerokit GT2 (0004*03). Check the lips and wing against the original specification before registering any surface. [Porsche Classic’s 993 Turbo overview](https://www.porsche.com/usa/accessoriesandservice/classic/models/993/993-turbo/) also identifies three main front openings, lower side brake ducts, Cup mirrors and a painted rear spoiler. |
| Underbody and exhaust | Fields 69–71 give alternative emissions hardware combinations `1/993/52-3 + 1/993/52-4` or `993/52-5 + 993/52-6` and silencer markings `1/993/53 + 1/993/54`. Fields 78–79 describe partial acoustic lining in the engine bay and a sound enclosure below the engine. The enclosure shape and gaps need a separate underside survey. These markings are not PET numbers. |
| Suspension, steering and brakes | Fields 24–25 and 43–45, 54 give coil springs and dampers, hydraulic steering assistance, front/rear hydraulic disc circuits with ABS, and rear parking drums. Homologation allows either presence or absence of the rear pressure limiter. The fitted arrangement and hydraulic balance are unresolved. |
| Mass | Fields 145–151 give 1,575 kg European kerb, 1,840 kg gross, and limits of 760 kg front and 1,150 kg rear. Independent wheel scales remain necessary. |
| Performance and acoustics | Field 39 and [ASTRA emissionen.txt](https://opendata.astra.admin.ch/ivzod/2000-Typengenehmigungen_TG_TARGA/2200-Basisdaten_TG_ab_1995/emissionen.txt), 1PF316 row 90,428 including the header, give 290 km/h. The latter records stationary noise of 95 dB(A) at 4,314 rpm under code GAAB. Row SHA-256 including LF is `af774375ac43f956855052fcee5e4d74d64ad349939c5efa157da614b279badc`. Neither result identifies drag area or exhaust pressure losses. |

## Manufacturer and service cross-checks

- **Drive architecture.** [Porsche’s second-generation all-wheel-drive description](https://newsroom.porsche.com/en/history/porsche-all-wheel-drive-milestones-lohner-porsche-cisitalia-racing-car-carrera-4-viscous-coupling-porsche-traction-management-ptm-911-turbo-15046.html) confirms direct rear drive, passive viscous front coupling under axle speed difference, a rear differential lock and wheel-selective ABD braking. A fixed axle torque split would misrepresent these mechanisms. Coupling and control curves remain absent.
- **Boost.** [Porsche’s 1995 biturbo history](https://newsroom.porsche.com/en/products/porsche-911-innovations-production-anniversary-13743.html) describes integrated bypass flaps and 0.8 bar. The [1996 Turbo service transcription](https://charm.li/Porsche/1996/911%20Turbo%20AWD%20F6-3600cc%203.6L%20SOHC%20Twin%20Turbo/Repair%20and%20Diagnosis/Powertrain%20Management/Fuel%20Delivery%20and%20Air%20Induction/Turbocharger/Specifications/) gives a 0.6–0.7 bar gauge check under acceleration at 4,000–5,000 rpm in second or third. The French handbook p. 48 gives about 0.7 bar near 4,000 rpm in fourth or fifth at full throttle. Preserve these conditions separately. None supplies either compressor map or transient boost response.
- **Brakes.** [Brembo’s 300 kW Turbo 4 catalogue, March 1995 to September 1997](https://www.bremboparts.com/europe/en/catalogue/porsche-911-993-3-6-turbo-4/000004672-1) lists rear disc 09.C883.11, ventilated, 322 × 28 mm, 68 mm overall height and 103 mm centring diameter. Its replacement pads measure 132 × 75 × 18 mm front and 132 × 71 × 18 mm rear in width, height and thickness. The [Zimmermann distributor listing](https://www.design911.co.uk/porsche/993--911--1994-98/zimmermann-formula-z-brake-disc/) matches PET front 993 351 045 10 / 046 10 to 322 × 32 mm. These dimensions corroborate the earlier brochure. Replacement sizes cannot establish OE mounting faces, friction surfaces or installed clearances.

## Comparisons excluded from Swiss geometry

The [1996 Turbo front alignment](https://charm.li/Porsche/1996/911%20Turbo%20AWD%20F6-3600cc%203.6L%20SOHC%20Twin%20Turbo/Repair%20and%20Diagnosis/Maintenance/Alignment/Specifications/Front%20End%20Alignment/Turbo%20Model/) and [rear alignment](https://charm.li/Porsche/1996/911%20Turbo%20AWD%20F6-3600cc%203.6L%20SOHC%20Twin%20Turbo/Repair%20and%20Diagnosis/Maintenance/Alignment/Specifications/Rear%20End%20Alignment/Turbo%20Model/) service transcriptions use DIN kerb conditions with full fuel, tools and spare. Front total toe is +5′ ±5′ and caster 5°20′ (+15′ / −30′). Rear toe per wheel is +10′ ±5′ and camber −1°10′ ±15′. The transcribed front camber sign is uncertain. The [height table](https://charm.li/Porsche/1996/911%20Turbo%20AWD%20F6-3600cc%203.6L%20SOHC%20Twin%20Turbo/Repair%20and%20Diagnosis/Maintenance/Alignment/Specifications/Suspension%20Height/Turbo%20Model/) lists 174 ±10 mm front and 157 ±10 mm rear, measured at [chassis reference points](https://charm.li/Porsche/1996/911%20Turbo%20AWD%20F6-3600cc%203.6L%20SOHC%20Twin%20Turbo/Repair%20and%20Diagnosis/Maintenance/Alignment/Service%20and%20Repair/Standard%20Model/Height%20Measurements/). These are not hub heights. The market and suspension package need confirmation before use in a Swiss model.

[MotorTrend, June 1995, US model year 1996 test](https://www.motortrend.com/reviews/1996-porsche-911-turbo) reports a 40/60 mass split and a 16.5 to 1 steering ratio with 2.5 turns between locks. Wheelbase, tracks and six rounded ratios match the reference. US length and height are 4,260 and 1,315 mm, respectively. The test lists 400 SAE hp and gives no corner scale readings.

The [US EPA 1996](https://www.epa.gov/sites/default/files/2016-07/96mftcl.zip) and [1997](https://www.epa.gov/sites/default/files/2016-07/97mftcl.zip) test lists, records 360 and 353, identify the same EC TU-5-T vehicle. They record 3,625 lb equivalent test weight, 3.44 axle ratio and 9.7 hp dynamometer setting. [EPA field definitions](https://www.epa.gov/system/files/documents/2026-08/fuel-economy-test-car-list-field-definitions-model-years-1999-and-earlier.pdf), fields 12–14 and 26, distinguish test settings from vehicle properties. Neither record gives a coast-down curve. A [mixed-model enthusiast table](https://www.pff.de/thread/2625993-cw-werte-porsche-typen/?postID=14373984) quotes 0.34 × 1.93 m², yielding 0.656 m². It groups the Turbo with other bodies and lacks a test report. Keep the original 0.60–0.72 m² sensitivity range, with 0.66 m² identified as an assumption.

## Independent road-test comparison

Subtracting the US test’s elapsed standing-start times at 60, 100 and 140 mph removes the initial launch interval. For the model, use 1 mph = 1.609344 km/h and linearly interpolate the first rising crossing in the nominal GPU trace (`../gpu993/drive.csv`). Model crossing times are 2.79336, 8.69275 and 20.01013 s. No fit was performed.

| Interval | US test | Model | Model minus test |
|---|---:|---:|---:|
| 60–100 mph | 5.4 s | 5.90 s | +0.50 s |
| 100–140 mph | 11.9 s | 11.32 s | −0.58 s |
| 60–140 mph | 17.3 s | 17.22 s | −0.08 s |

The small total difference masks opposite errors in the two intervals. Test mass, shift strategy, weather, instrumentation and market differences prevent a physical calibration claim. The first measurements to resolve the dynamic uncertainty are matched-vehicle coast-down data and synchronised engine speed, gear, wheel speed, boost and wheel torque.
