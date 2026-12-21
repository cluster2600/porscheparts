# 993 Turbo | Engine and engine bay thermal sensitivity

**Measure bypass and fin pressure losses before selecting a shroud.**
In a trial at 45 °C, 250 km/h and 6,500 rpm, raising bypass in the wider
layout from 10% to just 13.48% erases its 3.9 K advantage over split
at 10%. Neither leakage value has been measured. A comparatively small
difference in sealing can change which layout looks better.

![Effect of leakage on the hottest node](sensitivity.png)

**Do not use these temperatures to rate the engine.** The separate
[fin passage tests](../air/README.md) place the track demand well beyond
the sampled range. The [bay simulations](../bay/README.md) also challenge
the assumed inlet pressure allowance. Neither has been used to calibrate
the network.

## Scope and input audit

The [M64/60 engine frame](../../../../twins/m64-engine-system/README.md),
head passages, crank drive, intake, cooling seals, engine lid, grille and
underbody exits still lack the required measurements. Their absence
precludes a vehicle prediction. This is a pressure network with six
lumped head-and-barrel thermal nodes. It uses two existing, hypothetical
circuits with separate feeds and discharge, consistent with the
[750 PS high-temperature study](../../../../twins/993-intercooler/750-hp/hot-weather/README.md).
It does not solve a three-dimensional temperature field or resolve local
hot spots. No temperature limit, gear ratio or hardware release follows.

[Inputs checked by the solver](matrix.py) include the [300 mm stage](../../flat-fan-study/README.md)
with its 11 rotor and 11 stator stations, the two
[shroud CFD cases](../../flat-fan-shroud/flow/README.md) at 6 mm and the
source hashes of the intercooler study. Both nominal ducts passed that
study's outlet checks. The wider variant **failed its two disturbance
tests**. Its steady network comparisons therefore need particular caution.
No measured fan map, pressure coefficient, seal test, contact geometry or
vehicle-specific heat flux enters this screen.

## Scenario matrix

[Results](results.json) contain 30 running cases at a fixed fan-to-engine
speed ratio of 1.0 and six stopped cases. The 20, 35 and 45 °C ambient
sweep uses the same load at each temperature. Each steady cell reports the
maximum of the six illustrative metal temperatures in °C, split / wider.

| Condition | km/h | Engine rpm | Heat to all nodes, kW | 20 °C | 35 °C | 45 °C |
|---|---:|---:|---:|---:|---:|---:|
| Idle | 0 | 900 | 6 | 54 / 53 | 70 / 69 | 81 / 80 |
| Traffic | 20 | 2,000 | 12 | 56 / 55 | 72 / 71 | 83 / 82 |
| Cruise | 100 | 3,000 | 20 | 64 / 62 | 80 / 79 | 91 / 90 |
| Performance | 160 | 5,000 | 55 | 103 / 100 | 121 / 119 | 133 / 130 |
| Track | 250 | 6,500 | 110.3 | 157 / 153 | 176 / 172 | 188 / 184 |
| Shutdown peak after track | 0 | 0 | stored | 166 / 163 | 184 / 181 | 197 / 193 |

Only track uses the 750 metric hp crankshaft hypothesis. Heat to the
head and barrel nodes is arbitrarily set to 20% of 551.6 kW, equally
divided. This is a test input, independent of the air-to-air cooler duty.
Part-load values are separate test inputs. No combustion, oil or exhaust
heat balance is available. For scale, varying that track input by ±25%
moves the split 45 °C result between 153.1 and 223.1 °C. Varying each
node's reference conductance from 130 to 230 W/K moves it from 229.5 to
164.8 °C. These effects dwarf the apparent shroud difference.

### Track at 45 °C and 1:1

| Model quantity | Split | Wider |
|---|---:|---:|
| Engine fan, m³/s | 2.237 | 2.333 |
| Engine fan, kg/s | 2.454 | 2.559 |
| Assumed fin flow, kg/s | 2.208 | 2.303 |
| Fan pressure, Pa | 2,349 | 2,158 |
| Engine fan torque, N m | 8.79 | 8.47 |
| Engine fan shaft, W | 5,980 | 5,767 |
| Combined shafts, W | 15,033 | 14,820 |
| Fan inlet / air delivered, °C | 48.7 / 51.2 | 48.6 / 50.9 |
| Hottest node at 10% bypass | R3 | R2 |

| Assumed fin flow, kg/s | L1 | L2 | L3 | R1 | R2 | R3 |
|---|---:|---:|---:|---:|---:|---:|
| Split | .365 | .382 | .360 | .364 | .380 | .358 |
| Wider | .395 | .373 | .387 | .394 | .370 | .384 |

Ports retain the study labels. The mapping to actual cylinder numbers
is unknown. The 10% bypass assumption gives both layouts the same
fraction of useful flow. An alternative stress case treats all flux outside
the old projected circles as bypass. This gives 36.5% / 44.4% and reverses
the ranking at 228.7 / 241.8 °C. A projection cannot measure leakage.
Both rows require the fin and seal geometry before interpretation.

The 45 °C charge-air calculation separately requests 4.88 kg/s through
the core, 891 Pa core loss, 1,154 Pa including ducts and 9,053 W at
its shaft. It rejects 109.2 kW and assumes a 59 °C charge target.
The independent 800 × 699.6 × 150 mm core still needs duct routing and
a real blower curve. At 1:1, split exceeds the 5,947 W conservative engine
allocation at every track ambient, wider only at 20 °C. Only split at
45 °C exceeds the combined 15 kW budget. These are direct shaft powers,
excluding bearings, gears and drive losses.

### Fixed gearing and balancing experiment

SciPy brackets the ratio at which the 20 °C track case reaches the
engine allocation, holding the full hot-day cooler reserve at all times.
Both ratios were rechecked over all 15 running points, with and without
ideal redistribution. The redistribution replaces the six conductances
by their mean, preserving their sum before fin resistance. It is a target
for baffle design. A real guide will change pressure demand.

| Layout | Budget-limited ratio | Max combined W | Hottest °C | Ideal balance °C |
|---|---:|---:|---:|---:|
| Split | 0.9734 | 14,565 | 190.7 | 187.7 |
| Wider | 0.9852 | 14,565 | 185.6 | 181.9 |

No reserve for transmission losses, validation uncertainty or tolerances
is included. The budget roots are not gear selections.

## Method and checks

1. Use the reference flow of 2.36608 m³/s and CFD density of 0.99954 kg/m³.
   Fit six parallel quadratic branches from the mean port flows and common
   inlet pressure. Recover the original CFD distribution with no additional
   loss or recovery. Then assume recovery of 25% of the uniform exit kinetic
   pressure computed from each meshed area. Each fin path adds 250 Pa at
   one sixth reference flow, scaled with squared through-fin flow.
   Add 80 Pa common bay loss at reference flow. Scale all by inlet density.
2. Assume net road pressure of 0.05 times ambient dynamic pressure.
   Solve the pressure balance using the fixed seven-blade, 15-vane cascade
   at shaft rpm, with ideal gas density from the mixed inlet temperature.
   Reject collapsed exits, stalled rotor or stator sections, high tip speed
   and reduced flow outside the three prior stage points. This screens
   extrapolation in flow coefficient only. Reynolds and speed dependence
   are unverified. The split 1,000 Pa fin trial stalls. Its −0.05 road
   coefficient trial leaves the screened range. Rejected solver roots
   are diagnostics only. Their head and fin results are null.
3. Reuse the existing cooler's high case on track and an assumed 0.32 kg/s
   charge flow at pressure ratio 1.8 for performance. Assume the cooler
   fan off below these duties. At high loads assume cooler exhaust makes
   up 5% of engine fan inlet mass. Another 5% is recirculated engine air at
   mixed discharge temperature at every running point. Solve this return
   balance with fan work included as heat. The reference 45 °C split
   result rises to 196.1 °C if engine return reaches 15%.
4. Apply a uniform-wall exchanger relation to each thermal node. Use
   180 W/K times the ratio of actual to reference mass flow raised to 0.7,
   with one sixth of the reference mass as the denominator. Check each
   prescribed load by both air enthalpy and log mean temperature difference.
   Enforce total flow, pressure and energy closure in code.
5. After immediate shutdown from each track case, assume zero forced
   airflow. Integrate the hottest 5 kJ/K node and an adjacent 2.5 kJ/K
   reservoir initially 120 K hotter for 600 s. Assume 20 W/K coupling
   and 6 and 4 W/K passive ambient conductances respectively. Check
   integrated ambient losses against storage change. At 45 °C the
   split peak occurs at 67 s. Natural convection and actual thermal
   inertia remain unmeasured.

### Free expansion screen

Use the repository's [F1 material scenarios](../../../../parts/993-eng-cooling-impeller-we43-f1-0001/source/cooling_impeller_f1.py)
with a 150 mm rotor radius and 152 mm AlSi10Mg ring radius referenced
to 20 °C. The nominal static gap is 2 mm. Uniform free expansion of a
WE43 rotor at 120 °C and ring at 60 °C leaves 1.727 mm. At 150 °C rotor
and 20 °C ring it leaves 1.479 mm. The latter gives 1.551 mm for
Scalmalloy and 1.591 mm for AlSi10Mg. All temperatures are hypothetical,
independent of the head calculation. Running clearance still needs measured
growth, runout, bearings, shaft deflection, tip motion and tolerances.

### Inlet size and fixed gearing

**Measure the side-window pressure drop before widening the opening.**
Only the wider duct at K = 1 clears the numerical checks at the
[drawn area](../geometry/inlet.json) of 0.08944 m². Doubling this area
adds just 3.0% to its weakest track branch after re-optimising the
ratio. At K = 2 the same opening fails at idle, traffic and cruise.
The unmeasured loss coefficient changes the decision.

[OpenMDAO results](optimisation.json) show the lowest individual fin
flow on track across six branches and three ambient temperatures.
“Rejected” means at least one of 15 running cases failed the stage
screen. Several drawn cases also trigger the model's stall flags.

| Layout | Assumed K | Drawn kg/s | Idle screen area m² | Double kg/s | Ratio at double |
|---|---:|---:|---:|---:|---:|
| Split | 1 | Rejected | 0.14913 | 0.34515 | 0.97169 |
| Split | 2 | Rejected | 0.21091 | Rejected | — |
| Wider | 1 | 0.35066 | ≤0.08944 | 0.36122 | 0.98275 |
| Wider | 2 | Rejected | 0.10078 | 0.35758 | 0.98044 |

The geometry study asks what fits within the existing pressure allowance
at fixed flow. [This sensitivity](optimise.py) instead reserves the
80 Pa reference term for other bay losses and adds K times fresh-air
dynamic pressure. It recomputes operating flow and density, deducting
both returns from engine fan mass before calculating window speed at
ambient density. The separate charge-cooler branch stays unchanged.
At 45 °C on track, K = 1 and the wider duct, the added loss falls
from 268 to 71 Pa across the area sweep.

OpenMDAO 3.45.1 uses SLSQP with finite differences to maximise the minimum
track flow under both shaft budgets, varying the ratio from 0.90 to 1.02
and area from one to two times drawn. The area floor follows the lower
idle flow boundary at the cold track power root. Three optima reach the
upper area bound. A separate SciPy search brackets the power root at
nine areas and checks all 15 cases there and at the returned designs.
The best flows agree within 0.00001 kg/s. Split at K = 2 crosses the
idle boundary beyond the permitted sweep. All 13 ratios sampled at
double area also fail, so that row has no accepted optimum.

These boundaries describe the cascade model's narrow operating range.
No larger window has been packaged. Missing head and fin geometry,
unresolved leakage and the wider duct's disturbance failures prevent a
prediction of cylinder cooling or a hardware choice.

## Replay

Run from the repository root with Python 3.12, NumPy 2.2.6, SciPy 1.17.1
and Matplotlib 3.10.8. Leave assertions enabled.

```sh
set -eu
T=docs/993/flat-fan-installed/thermal
O=$(mktemp -d)
python3 "$T/matrix.py" > "$O/results.json"
python3 "$T/draw.py" "$O/sensitivity.png"
diff -u "$T/results.json" "$O/results.json"
# Additional study with OpenMDAO 3.45.1 in this Python environment
OPENMDAO_REPORTS=0 python3 "$T/optimise.py" > "$O/optimisation.json"
diff -u "$T/optimisation.json" "$O/optimisation.json"
```

The network and figure run on the CPU. No physical test, CFD mesh of this
installation, fan calibration or manufacturing review is implied.
