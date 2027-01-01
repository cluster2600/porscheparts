# 993 Turbo and GT Sleeper · Mechanical comparison

**The retained AWD driveline is the first capacity question.** If the 4.0 reaches 650 hp within the original 6,720 rpm ceiling, the engine must deliver at least 689 N·m at the power peak. That is at least 27.6% above the original engine's peak torque. There is no verified torque capacity here for the clutch, G64.51, viscous coupling, differentials, shafts, CV joints or mounts.

Machine-readable comparison (`performance.json`) · Original engine sweep (`../993-turbo-calibration-20261229/rpm.csv`) · [AWD references](../993-turbo-awd-20261227/README.md) · [Reproduce](../993-turbo-gt-driveline-20270101/performance.py)

## Match the units first

| Quantity | Standard European Turbo | GT Sleeper target |
|---|---:|---:|
| Nominal displacement | 3,600 cm³ | 4,000 cm³ |
| Crank power | 300 kW at 5,750 rpm | 484.7 kW at unspecified rpm |
| Metric horsepower | 408 PS as published | 659.0 PS equivalent |
| Mechanical horsepower | 402.3 hp equivalent | 650 hp assumed |
| Peak torque | 540 N·m at 4,500 rpm | Unknown |
| DIN mass | 1,500 kg | 1,286.8 kg if 213.2 kg net is removed |
| Mechanical hp per tonne | 268.2 | 505.1 |

The Porsche handbook (p. 124) gives engine, transmission and road figures on PDF pages 124–126. It reports 4.5 seconds to 100 km/h and 290 km/h for the original Turbo. The mass table on p.131 lists 1,575 kg under 70/156/EEC including 75 kg for the driver and luggage. Use 1,500 kg DIN in the comparison. The [Swiss 1PF316 source profile](../993-turbo-20261226/job/profile.json) is a documentary cross-check. No specific donor has been identified or weighed.

The [project brief](https://porschefanatics.com/projects/993-turbo-gt-sleeper/) uses hp. This trial assumes crankshaft mechanical hp at 745.70 W per hp, with 735.50 W per PS. If the intent were 650 PS, the target would instead be 478.1 kW. The implied power-to-weight increase of 88.3% depends on both targets. At 650 hp, **1,400 kg already yields 464.3 hp per tonne**. That makes a 100 kg net reduction a useful intermediate check before accepting more invasive body changes. See six mass cases (`performance_mass.csv`). The 1,286.8 kg line remains the full brief.

## Which 4.0?

The geometry study (`performance_geometry.csv`) evaluates six cylinders using π × bore² × stroke ÷ 4 per cylinder. The illustrative 103 × 80 mm case gives 3,999.5 cm³. It adds 1.5 mm to the bore radius and 1.8 mm to the crank throw relative to 100 × 76.4 mm. Mean piston speed at a comparison speed of 6,500 rpm rises from 16.55 to 17.33 m/s. Other nearly equal volumes result from 102.75 × 80.4 mm or 105.41 × 76.4 mm.

[LN Engineering](https://lnengineering.com/porsche-pistons-and-porsche-cylinders-the-ultimate-guide-for-air-cooled-911-engines/) discusses the bore and stroke trade for the 964/993 engine family. None of the calculated pairs establishes a compatible Turbo cylinder kit. Keep production bore, stroke, compression and speed limits open until the crankcase, studs, bore spacing, spigots, rods, pin and ring pack, crank clearance, valve motion, sealing surfaces, thermal margins and oil system are verified together.

## Power and torque paths

The independent rating points (`performance_points.csv`) answer how much torque would be needed **if** 650 hp were reached at each speed. They do not form a torque curve. The original engine trace anchors 540 N·m at 4,500 rpm and 300 kW at 5,750 rpm. Its 800–6,720 rpm numerical grid includes blank power outside the digitised range.

| Hypothetical 650 hp speed | Required torque | Four-stroke brake mean effective pressure at 4.0 L |
|---|---:|---:|
| 5,750 rpm | 805 N·m | 25.29 bar |
| 6,250 rpm | 741 N·m | 23.27 bar |
| 6,500 rpm | 712 N·m | 22.37 bar |
| 6,720 rpm | 689 N·m | 21.64 bar |

The original 540 N·m is an engine rating. It cannot establish a gearbox limit. Even maintaining 540 N·m all the way to 6,720 rpm would produce only 509.6 hp. Peak torque at lower speeds could exceed the listed rating-point requirements.

The 126 driveline cases (`performance_awd.csv`) use the six tooth-count ratios and 31/9 final drives from the [Porsche PET](https://files.porsche.com/f/332100/f97ce31af4/kat017-e-911-98-katalog.pdf) and earlier AWD study (`../993-turbo-awd-20261227/evidence.json`). [Porsche's Turbo history](https://newsroom.porsche.com/en/press-kits/50-years-porsche-turbo/The-911-Turbo-generations.htm) supplies the 5% and 40% front torque endpoints. The 20% row is an intermediate sensitivity. An equal-roll speed reference converts the input into ideal axle torque. The fractions are imposed load cases, independent of the speed calculation. The real viscous coupling responds to slip and temperature.

At 6,500 rpm and 712 N·m in first gear, the ideal pre-final-drive torque is 2,719 N·m. A 40% front case routes 1,088 N·m forward versus 825 N·m at the original engine's torque peak. These are whole-branch values. No shock amplification, gear losses, transfer calibration, wheel slip, differential lock or axle compliance is estimated. Check the installed gearbox revision, clutch clamp and damping, flywheel inertia, hot coupling behaviour and joint articulation before rating the driveline. The original road replay retains its original powertrain.

## Heat and braking

The three heat cases (`performance_heat.csv`) hold the earlier 5,750 rpm model's assumed brake thermal efficiencies constant at the new power target. At the central 27.4% efficiency, the non-shaft energy rate grows by 489 kW. The assumptions span 431–547 kW of additional energy across all losses, including exhaust. This cannot size a radiator or intercooler. Measure fuel flow, compressor maps, charge heat rejection, exhaust enthalpy, oil temperatures and engine cooling air separately. The GT oil and charge loads remain blank.

The 54 brake cases (`performance_brakes.csv`) allocate translational kinetic energy across 60%, 70% and 75% assumed front shares with equal sides. From 200 to 80 km/h the body sheds 1.944 MJ at 1,500 kg and 1.668 MJ at 1,286.8 kg. At 70% front share the target works out to 584 kJ per front corner. At 250 to 80 km/h even the lighter car sheds 2.785 MJ, above the standard car’s 200 to 80 km/h demand. This comparison omits rotation, grade, drag, cooling and repeated-stop effects. Measure complete corner inertia, pad behaviour, rotor heat capacity, airflow, balance and pedal response before selecting carbon-ceramic hardware.

## Reproduction

Run `../../.venv-check/bin/python -B performance.py` here. The script checks hashes for six private inputs, tests the handbook anchors, confirms each tooth-count ratio rounds to the printed value, cross-checks all 445 reference shaft-speed rows including open-clutch shifts, and tests power and brake energy conservation. Output blanks and JSON nulls preserve missing measurements. No GT acceleration, top speed, lap time, rotor temperature, boost target, or load rating is inferred.
