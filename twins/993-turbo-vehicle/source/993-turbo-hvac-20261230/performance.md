# 993 Turbo · Cabin loads and charging

**ElectroKlima GTS has the lowest estimated input at high demand.** Keep it as the development option. The stock 115 A rating falls short of its 135 A whole-car peak scenario. At 100 A available, even the optimistic model cannot hold the design targets. Existing heat, ventilation, windscreen clearing and rear cooling functions must remain available while testing. These are uncalibrated calculations. No hardware was operated.

Central cases (`performance.json`) · Electrical and thermal sweep (`performance.csv`) · One-hour responses (`performance_transient.csv`) · [Calculation and checks](performance.py)

## Power budget

The factory 993 handbook (P993-Manuel de Bord.pdf · PDF p. 124) gives 1,610 W / 115 A for the 408 PS Turbo. That implies 14 V at rating. The study uses 35 A of other loads, varied separately to 20 and 55 A, with no recharge reserve. The 48 V options assume a 14-to-48 V converter at 90% efficiency, varied to 85 and 95%. At fixed electrical power the currents in the 14 V column include conversion losses and low-voltage fans. A dedicated 48 V generator would change these numbers and the hardware.

| Equipment in use | 48 V rail | HVAC at 14 V | Car total | Margin at 115 A | Margin at 175 A | Margin at 240 A |
|---|---:|---:|---:|---:|---:|---:|
| GTS heating or cooling, peak case | — | 100 A | 135 A | −20 A | +40 A | +105 A |
| BOREAL heating, either configuration | 41.7 A | 165 A | 200 A | −85 A | −25 A | +40 A |
| BOREAL + E-DUO cooling | 53.3 A | 224 A | 259 A | −144 A | −84 A | −19 A |
| BOREAL + split cooling | 29.8 A | 127 A | 162 A | −47 A | +13 A | +78 A |

- The [GTS installation guide](https://classic-retrofit.com/forum/index.php?/topic/2551-chapter-2-compressor-installation-rs-gts/) gives 80 A peak for the pump. Additional blower, fan and control loads are assumed at 20 A, with 10 and 30 A alternatives. Pump settings at 40 and 60 A give 95 and 115 A total at the central accessory load. Sustained operation at peak is an optimistic capacity bound. The [G-body prerequisites](https://classic-retrofit.com/forum/index.php?/topic/2547-03-prerequisites/) call for at least a 175 A alternator.
- [BOREAL 0370 1000](https://www.siroco-hvac.com/app/uploads/2026/09/boreal-performa-ehvac.pdf) supplies a 2 kW heater and 3 kW cooling core with a 91 W blower. Heating input is inferred at unity conversion. [E-DUO 0327 0075](https://www.siroco-hvac.com/app/uploads/2021/04/catalogue-2025-e-duo-condenseur-compresseur.pdf) uses 2,560 W and a 195 W fan. The alternative [0400 1031](https://www.siroco-hvac.com/app/uploads/2021/04/elec-compressor.pdf) uses 1,430 W plus a [Cierzo 360](https://www.siroco-hvac.com/app/uploads/2021/04/cierzo-360.pdf) 100 W fan. The 3 kW core is the smaller cooling rating in both combinations. Matching, controls, hose losses and permitted cycling remain unknown. Peak 48 V conversion alone sheds about 222 W heating, 284 W E-DUO cooling or 159 W split cooling. At 3 kW evaporator load the split condenser would reject about 4.43 kW before fan heat, close to its 5 kW rating under unspecified installation conditions.
- The [175 A option](https://www.classicretrofit.com/products/porsche-964-993-high-output-175a-alternator-1989-1995) advertises about 75 A idle. The [240 A version](https://www.classicretrofit.com/products/porsche-964-993-240a-high-output-alternator) advertises over 100 A idle and recommends a tensioned serpentine drive. These motivated 75 and 100 A test points. Neither is a measured hot-idle curve. At 100 A, the central GTS case leaves 45 A for its pump. Full operation would need 35 A from the battery, equivalent to 5.8 Ah over ten minutes if sustained. This is no estimate of starting reserve.

## Thermal screen

| Assumed case | Winter outside → 20 °C | Summer outside → 24 °C | Shell W/K | Outside air m³/h | Summer solar / latent W | Heat / cool demand kW |
|---|---:|---:|---:|---:|---:|---:|
| Mild | +5 °C | 30 °C | 45 | 30 | 500 / 100 | 0.68 / 1.08 |
| Design | −5 °C | 35 °C | 65 | 60 | 900 / 250 | 1.98 / 2.24 |
| Severe | −12 °C | 40 °C | 90 | 90 | 1,500 / 500 | 3.69 / 4.07 |

All cases include 150 W of occupant sensible heat. Heat transfer equals shell conductance plus 0.335 W/K per m³/h of fresh air, multiplied by the indoor–outdoor temperature difference. Winter demand subtracts internal gains. Summer demand adds them, solar gain and a fixed moisture load. No measured 993 heat-loss coefficient, air leakage, glass transmission or humidity trace was available.

| Modelled thermal ceiling at design set point, heat / cool | 75 A | 100 A | 115 A | 175 A | 240 A |
|---|---:|---:|---:|---:|---:|
| GTS, kW | 0.67 / 0.67 | 1.51 / 1.51 | 2.02 / 2.02 | 2.69 / 2.38 | 2.69 / 2.38 |
| E-DUO, kW | 0.42 / 0.29 | 0.74 / 0.66 | 0.93 / 0.88 | 1.68 / 1.77 | 2.00 / 2.08 |
| Split, kW | 0.42 / 0.70 | 0.74 / 1.36 | 0.93 / 1.75 | 1.68 / 2.08 | 2.00 / 2.08 |

The load-limited calculation reserves other loads and auxiliaries first, scales thermal capacity in proportion to remaining drive current up to the full-load value, then limits it by supply airflow. This assumes ideal modulation or duty cycling, fixed fan loads and no battery draw. The 115 A calculation illustrates an electrical limit only. It does not satisfy the GTS supplier's alternator requirement.

The GTS model assumes a coefficient of performance of 2.4 in both modes based on a [prototype discussion](https://forums.pelicanparts.com/home/forum/porsche-forums/porsche-911-technical-forum/1107075-classic-retrofit-electric-ac-heat/page2). At 1.5 it delivers at most 1.68 kW even at 80 A. At peak input the required coefficients before air limits are about 1.77 heating and 2.00 cooling. No production compressor map, frost cycle or condenser airflow data were available.

The common outlet limits of 45 °C heating and 5 °C cooling are scenario assumptions. Room sensible demand divided by supply heat-capacity flow gives the required outlet-to-cabin temperature difference. The fresh and latent loads are accounted for upstream. At 300 m³/h assumed GTS flow the design case needs 34.7 °C heat and 6.4 °C cooling. The [manufacturer's vent results](https://www.classicretrofit.com/products/electroklima-gts-12v-electric-hvac-system-uk) of 25 °C and 9 °C would require roughly 881 and 351 m³/h respectively if held at the same cabin targets. Their delivered airflow, return conditions and heating cycle are unknown. The apparent GTS margin therefore depends on unverified outlet performance. BOREAL at its nominal 253 m³/h needs 37.4 °C and 3.2 °C. Its cooling misses the assumed 5 °C floor. No option meets the severe case under these assumptions.

## One-hour response

A single effective cabin node starts at −5 °C in winter and at 50 °C after summer soak. Each second, shell exchange, internal gains and the lesser of available conditioning and the supply-air limit update the temperature. The balance recomputes fresh-air conditioning at the current cabin temperature. An ideal controller holds target when reached. The central assumed 100 kJ/K combined interior and air heat capacity is varied to 50 and 200 kJ/K.

| Available output for the whole car | GTS | E-DUO | Split |
|---|---:|---:|---:|
| 100 A, winter / summer cabin after 60 min | 13.6 / 33.3 °C | 4.9 / 42.9 °C | 4.9 / 35.1 °C |
| 175 A, winter / summer cabin after 60 min | 20 / 24 °C | 15.5 / 30.5 °C | 15.5 / 25.2 °C |
| 240 A, winter / summer cabin after 60 min | 20 / 24 °C | 19.1 / 25.2 °C | 19.1 / 25.2 °C |

The optimistic 175 A GTS calculation reaches target after about 27 min heating and 41 min cooling. With twice the thermal mass, cooling takes longer than the hour tested. The assumed mass, solar soak and continuous peak drive dominate these times. The model cannot establish windscreen clearing, comfort or defrost compliance.

## Verification

Run `python3 -B performance.py` in this directory. It checks the local handbook and four supplier-sheet hashes, recomputes 126 steady cases at five currents and 90 one-hour responses, checks rail power balance, limiting cases and available-current monotonicity, and requires a half-step repeat within 0.02 K at each recorded checkpoint. Blank target times mean the target was not reached within one hour.

Before selecting hardware, measure hot alternator current versus engine speed with the vehicle accessories active. Confirm protection, cable ratings, battery starting margin and drive compatibility. Measure actual vent flow, supply and return temperatures, dew point, condenser inlet temperature and pressure drop, then repeat winter defrost and hot-soak performance tests with the intended air paths.
