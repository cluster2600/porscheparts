# 993 Turbo · Cold-start windscreen trial at −12 °C

**Keep the original heater and after-run functions available.** The strongest result comes from using the engine heat exchangers to supply the missing heat at idle. This is a measured-output requirement for a future test. There is no evidence yet that the exchangers can meet it from cold. The electric-only change helps at normal load but misses the 20-minute comparison under heavy loads or frost stress.

Summary (`winter.json`) · One-hour cases (`winter_cases.csv`) · Minute traces (`winter_trace.csv`) · Thresholds (`winter_targets.csv`) · [Solver](winter.py)

## Evidence used

- The 993 handbook, PDF p.58, printed p.59 (P993-Manuel de Bord.pdf) disables recirculation during defrost, closes the centre and foot outlets, and sends flow to the windscreen and side outlets at maximum blower setting. It also warns about snow or ice blocking the outside intake. The 80% screen and 20% side split and all volumetric rates here are assumptions. Only the first two comparison rows below retain the old partially recirculated model.
- Porsche PET 202-10, PDF p.139 (pet-993-en.pdf) identifies Turbo heat exchangers 993 211 039 and 040 with suffixes 55 and 56. The [964/993 HVAC description](https://www.bergvillfx.no/categories/964993-ventilasjon-detaljer) explains the temperature mixer, rear blower duties and additional cooling after shutdown. The engine calculation (`../993-turbo-calibration-20261229/rpm.csv`) has no fuel or waste-heat value at 800 rpm. Full-load exhaust energy cannot establish idle heat.
- The [ElectroKlima GTS supplier](https://www.classicretrofit.com/products/electroklima-gts-12v-electric-hvac-system-uk) reports 25 °C at the vents at −5 °C in a G-body application. No published −12 °C performance map, minimum running current or 993 hybrid integration was established. Combining its output with retained exchanger heat requires a separate controlled mixing path. No change to the real heating system or its safety controls has been made.

## Time until both exterior melt and stable interior drying

The 100 A source scenarios use 35 or 60 A of vehicle loads, 14 V, no charge reserve and a 0.9 m² patch starting with 440 g/m² of ice. A dash means the combined criterion was missed after an hour. The temperatures and cleared area of a real windscreen are unknown.

| Scenario | Airflow to glass / total, m³/h | Normal load | Heavy load |
|---|---:|---:|---:|
| Existing electric case | 135 / 300 | — | — |
| Earlier split sensitivity | 195 / 300 | 56.9 min | — |
| Full outside air and more flow to glass | 240 / 300 | — | — |
| Electric, reduced outside flow | 72 / 90 | 16.8 min | — |
| Electric plus a 3 kW retained-heat test | 240 / 300 | 12.6 min | 14.1 min |
| Retained heat only, same test | 240 / 300 | 14.1 min | 14.1 min |

**Electric-only limits.** With full outside air, 41 A of pump power at assumed COP 2.4 raises 300 m³/h from −12 °C to just 1.7 °C. The trial at 90 m³/h predicts 33.7 °C at the outlet, but the weaker jet and reduced side flow need testing. Capping the outlet at 25 °C increases clearing time to 27.9 min. Holding back 10 A increases the uncapped time to 34.7 min. At COP 1.8 with a three-minute outage every twenty minutes, the reduced-flow case leaves 206 g/m² after one hour even with no reserve. Lowering the total flow is an experiment outside the Porsche full-blower strategy.

**If electric-only is essential, test 150 m³/h.** Among the six outside-air flow trials (`winter_electric.csv`), this is the lowest tested flow that still meets the 20-minute goal under the 25 °C outlet cap and frost interruption together, provided 68 A reach the compressor. That means 127 A of hot-idle output under normal loads or 152 A under heavy loads, before any charge reserve. At COP 2.4 without pauses this flow needs 107 or 132 A. The solver brackets the first passing whole amp and checks it and its lower neighbour at a half-second step. A blank means no passing point within the 80 A ceiling. The source rating gives no assurance that those currents are available at idle.

**Retained-heat control.** The test counts 12 A for the indoor blower and controls, a provisional combined 18 A for rear fans, and 12 A for the outdoor fan when the pump is enabled. These are current allowances, independent of actual fan speeds. The supplemental stream uses outside-origin air. Its net heat at the mixing point is zero for the first minute, ramps over five minutes to a 3 kW ceiling, then is modulated to limit the blended outlet target to 18 °C. Separate branch losses, port geometry, warm-up, leakage and flow sharing need measurement. Use the original temperature limits and after-run protection as constraints. The 18 °C figure is a supply temperature goal for the trial, distinct from the handbook's cabin control setting.

At normal load the remaining 23 A runs the heat pump. Holding 10 A in reserve allows 13 A and gives 13.2 min, or 13.4 min with frost stress. At heavy load the pump and outdoor fan are disabled, leaving 90 A of total draw and 10 A headroom. If the combined rear fans need more than 18 A, that 10 A reserve cannot be maintained with these other loads. No credit is taken for a battery discharge. The retained-only row tests the case where the compressor cannot run at the calculated low current. All cases are visibility studies. Even the nominal assisted run leaves the cabin near 1 °C after twenty minutes.

## Acceptance measurements to collect

For the illustrative 20-minute target, the first passing retained heat ceilings on 10 W increments are as follows. These are net heat at the front mixer after losses, not ratings on the exhaust.

| Test | 1 min delay + 5 min ramp | 2 min delay + 10 min ramp |
|---|---:|---:|
| Normal load, no reserve | 1.68 kW | 1.93 kW |
| Normal load, 10 A reserve, lower COP and pauses | 2.21 kW | 2.52 kW |
| Heavy load or compressor disabled | **2.50 kW** | **2.80 kW** |

A 3 kW input at 300 m³/h gives about 29.9 K temperature rise. Check net delivery from the measured branch mass flow and temperature rise above outdoor temperature. Log the first twelve minutes of blower currents, voltage, outlet airflow, supply temperatures and charge balance from a cold start. Verify exchanger integrity, cabin air quality and the windscreen and side-window cleared areas in a controlled test. Check re-fogging and the timing of any loss of compressor heat. Real load capacity, exposure, visibility and compliance remain unverified.

Run `python -B winter.py` after `operate.py`. The [glass model](defrost.py) retains the earlier [energy and moisture balances](defrost.md). It caps pump heat using the current VA15 central outside airflow and 10 K assumed air drop. The script checks 50 hour-long cases, repeats 48 at half the one-second step and checks both sides of 32 calculated thresholds. All half-step event times agree within two seconds. Energy and moisture residual limits are 0.0001 J and 10⁻¹⁰ kg. The numerical check cannot validate the heat source or the actual car.
