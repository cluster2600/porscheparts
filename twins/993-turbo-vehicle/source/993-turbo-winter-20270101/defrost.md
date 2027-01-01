# 993 Turbo · Winter visibility study with 20 A auxiliaries

The table below uses the earlier VA11 electrical budget. The [integrated VA15 case](README.md) reserves 24 A for auxiliaries and has less compressor current at idle. See both fans (`index.html`).

**Retain an independent means of clearing the windscreen.** With 100 A available at idle, the heat pump alone misses the one-hour melt target at −12 °C in the central model. At −5 °C, a 25 A increase in other vehicle loads pushes the combined melt and dry time from about 15½ minutes to 51 minutes. This study cannot establish visibility, demist compliance or readiness to drive.

Simulation inputs and checkpoints (`defrost_cases.csv`) · One-minute traces (`defrost_trace.csv`) · Twin data (`defrost.json`) · [Reproduce](defrost.py)

## Results

The exterior ice and inner humidity tests run together for one hour under continuous defrost demand. The table gives minutes until both the initial exterior ice is gone and the interior film has evaporated with no subsequent dew risk. A dash means the model did not meet both conditions within the hour. Values are for the assumed mixed glass area. They do not predict when an actual driver can see the road.

| Outdoor air and scenario | Idle, 45 A pump | Loaded idle, 20 A pump | Higher output, 80 A pump |
|---|---:|---:|---:|
| −5 °C, reference | 15.5 | 51.1 | 8.0 |
| −5 °C, vent capped at 25 °C | 15.5 | 51.1 | 8.4 |
| −5 °C, 25% of outlet flow to glass | 25.3 | — | 13.8 |
| −5 °C, 65% of outlet flow to glass | 11.9 | 37.5 | 6.1 |
| −5 °C, 2 min without heat every 20 min | 15.5 | — | 8.0 |
| −5 °C, reduced COP and 3 min without heat every 20 min | 26.7 | — | 11.0 |
| −5 °C, same reduced heating with 65% to glass | 20.9 | — | 8.4 |
| −12 °C, reference | — | — | 15.5 |
| −12 °C, 65% to glass | 39.6 | — | 11.4 |
| −12 °C, reduced COP and 3 min without heat every 20 min | — | — | 35.3 |
| −12 °C, same reduced heating with 65% to glass | — | — | 26.1 |

**Defrost and demist can diverge.** In the −5 °C idle reference, the inside dries at 355 s and exterior ice melts at 928 s. Under higher electrical loads, outside ice melts at 2,976 s but inside drying takes 3,065 s. At −12 °C, 78 and 440 g/m² of exterior ice remain after an hour in the two idle references despite positive final indoor dew margins. Under the −5 °C loaded-idle frost stress, the final inner glass temperature is 0.84 K below the cabin frost point.

**Airflow distribution matters.** A 65% screen mode would direct 195 m³/h of the assumed 300 m³/h to the glass. It is worth measuring this split. The −12 °C idle benefit vanishes in the reduced-COP test. At a fixed 45 A allowance, changing total flow alone from 200 to 400 m³/h changes the −5 °C reference time from 14.5 to 16.0 minutes. The test holds fan current constant to isolate jet temperature and speed effects.

## What was measured and what was assumed

The intake audit matched the prior [thermal model](../993-turbo-hvac-20261230/performance.py) SHA-256 and reuses its weather and air constants. The vehicle has no calibrated glass layers, air register flow map, outdoor-coil frost or pump-current map, hot-idle output trace, humidity history or glass thermocouple series. This permits conditional balances only. No 964 donor dimensions were used to infer a 993 windscreen.

- [Classic Retrofit specifies over 100 A at idle](https://www.classicretrofit.com/products/porsche-964-993-240a-high-output-alternator) for its nominal 240 A unit. The 100 A test is an assumption, with 35 or 60 A vehicle demand and 20 A auxiliaries. At 14 V, the resulting 45 and 20 A pump limits correspond to 1,512 and 672 W heating at the assumed COP of 2.4. The 175 A supply case limits the pump to its [published 80 A peak](https://classic-retrofit.com/forum/index.php?/topic/2551-chapter-2-compressor-installation-rs-gts/), giving an optimistic 2,688 W. Sustained peak operation, ideal modulation, no battery contribution and no charging reserve are assumptions. The high-output case varies current only. It introduces no road-speed wind.
- The [GTS supplier](https://www.classicretrofit.com/products/electroklima-gts-12v-electric-hvac-system-uk) reports 25 °C at the vent in −5 °C air. Flow, return temperature and elapsed time are unknown. The 25 °C sensitivity caps available air temperature in that weather and never adds heating power. A 45 °C cap is used in the other trials.
- The outdoor heat exchanger acts as an evaporator in heating mode. [Experimental automotive heat-pump work](https://www.mdpi.com/1996-1073/18/9/2244) describes frost-driven airflow restrictions and the importance of defrost initiation on a different system. No measured values transfer here. The stress cases assume zero useful heat during the last 120 or 180 s of each 1,200 s interval, with continued airflow. The 180 s case also lowers active COP from 2.4 to 1.8, averaging 964 W at normal idle. Starting with an unfrosted coil favours early clearing. No reverse-cycle cabin heat extraction, compressor ramp, replenishment of exterior snow or direct electric backup is included.
- The [EU 2021/535 Annex VI ice loading](https://eur-lex.europa.eu/eli/reg_impl/2021/535/2024-04-11/eng/pdf#page=58) supplies a 0.44 kg/m² challenge. A separate [humidity procedure](https://eur-lex.europa.eu/eli/reg_impl/2021/535/2024-04-11/eng/pdf#page=60) motivates 70 g/h per simulated occupant, here two. These inputs are combined at different temperatures and without the prescribed area, time, engine or observation procedures. No regulatory result follows.

## Balances and limits

The cabin, glass and ice start at outdoor temperature. Cabin heat capacity is 100 kJ/K, with 150 W sensible gains and no sun. The −5 and −12 °C cases adopt 65 and 90 W/K total shell losses and 60 and 90 m³/h fresh intake respectively. The remaining outlet flow recirculates. The explicit glass model replaces 6 W/m²K of the shell estimate across 0.9 m². The calculation assumes continuous windscreen demand, so the cabin is allowed to exceed 20 °C. This differs from the cabin comfort controller.

Each glass face gets half the capacity of an assumed 4.8 mm effective laminate at 2,500 kg/m³ and 750 J/kg K. Conductivity is 1 W/m K. Outdoor loss is 14 W/m²K, varied to 30. The interior jet takes 45% of 300 m³/h, with a trial coefficient of 28 W/m²K times the flow ratio raised to 0.8. Heat delivered to glass uses the finite-flow effectiveness 1 − exp(−hA/ṁcp). The remaining sensible energy warms the cabin. The outer node warms glass and ice with ice capacity 2,100 J/kg K, then stays at 0 °C until it absorbs 132.08 kJ of fusion energy using the [NBS value of 333.535 kJ/kg](https://nvlpubs.nist.gov/nistpubs/jres/081/1/V81.N01.A02.pdf#page=4). Meltwater may refreeze before complete melt. After that it drains ideally.

Humidity starts at 90% of saturation referenced to ice. Moist air is mixed over 2.4 m³ at 1.2 kg/m³ and 101.325 kPa. [Buck saturation equations](https://www.eol.ucar.edu/data-software/conventions-and-standards/water-vapor-pressure-formulations) give frost point below zero and dew point above. The inside starts with a 5 g/m² film. A Lewis-number-one approximation uses the jet conductance divided by air heat capacity to exchange water according to the supply-to-glass humidity ratio difference. Evaporation cannot exceed remaining film. The model uses 2.5 MJ/kg for inner latent exchange, neglecting fusion of the thin inner film. Excess cabin humidity deposits on other surfaces and releases latent heat without further evaporation. No active dehumidification is credited. Inside dryness requires negligible film and the inner surface at or above the mixed-cabin dew or frost point for the remainder of the run, at least 60 s.

Run `python3 -B defrost.py` here. For 81 one-hour cases the one-second and half-second runs agree on all event classifications, to within one second for recorded event times, 0.008 K for temperature checkpoints and 0.16 g/m² for remaining ice. The script also checks water and energy closure, direction of sensitivity to current, saturation inversion and fusion energy. Numerical consistency cannot verify the physical assumptions.

**Required test before retiring the existing heater.** Measure hot-idle charging with lights, wipers, rear glass heater and fans on. Cold-soak the actual car with a defined ice and moisture load, log supply flow and direction, glass temperatures across the driver's view, return humidity, pump current, coil pressure drop and heat interruptions. Record cleared area and re-fogging during recovery with the intended outside air paths.
