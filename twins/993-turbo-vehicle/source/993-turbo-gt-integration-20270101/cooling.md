# GT Flat Fan · Cooling in motion

Road-speed slider (`index.html#cooling`) · [Bridge installation](rear_intake.md) · [Airflow model](cooling_check.py) · [Results](cooling_results.json) · Prior model (`../993-turbo-gt-integration-20270101-before-cooling/GTFlatFan.usdz`)

**The direction of flow through the quarter windows depends on the pressure at the mouths relative to the rear grille.** A higher road speed can help or hurt. The new bridge provides a path to the fan. Its cooling capacity remains unknown. Keep this model unpowered because the [fan supports cross the piston travel](flat_fan.md).

Cooling control at 200 km/h (`RoadAir.png`)

## Speed sensitivity

In **GT Flat Fan → Cooling**, move the road-speed slider to compare three hypothetical pressure differences. The slider changes the airflow calculation independently of the slow mechanical animation. A positive number means the two window pipes together feed the fan. A negative number means the grille supplies the entire trial demand and some air escapes through the pipes.

| Road speed | Free-stream q | Adverse −0.2 | Equal 0 | Favourable +0.2 |
|---:|---:|---:|---:|---:|
| 0 km/h | 0 Pa | 49.6 L/s | 49.6 L/s | 49.6 L/s |
| 100 km/h | 465 Pa | 30.1 L/s | 49.6 L/s | 63.9 L/s |
| 200 km/h | 1,858 Pa | −57.1 L/s | 49.6 L/s | 95.6 L/s |
| 300 km/h | 4,181 Pa | −107.0 L/s | 49.6 L/s | 133.2 L/s |

The [31 speed points](cooling_road.csv) assume still air, zero yaw, 20 °C, 101,325 Pa and equal conditions on both sides. [NASA Glenn defines dynamic pressure](https://www.grc.nasa.gov/WWW/K-12/WindTunnel/WTExpKids/tsld017.htm) as q = ½ρV². The three columns impose window pressure minus grille pressure equal to ΔCp × q. The coefficients are sensitivity inputs. There is no measured pressure map for this custom body.

A one-dimensional steady flow balance holds total fan demand at **450 L/s** to isolate speed. This round test value is of the order of an earlier 300 mm study (`README.md`) with different hardware. The installed fan curve is unknown. The model assigns one velocity head to each of the centre grille and aligned bell sections, and four to the combined pipe area. It solves signed flow through both parallel paths until their sum equals the trial demand. Each restriction uses Δp = KρQ|Q|/(2A²). The assumed losses include no measured bend, seal or recirculation data.

With the **new grille alone** the trial needs 160 Pa of suction relative to the grille. At equal external pressures, adding the pipes lowers that to 127 Pa, or 103 Pa if the assumed pipe K falls from four to one. Reversal begins if the window pressure falls more than 160 Pa below the grille at that demand. This gives about 131 km/h **only for the assumed −0.2 case**. Fan speed, engine suction at the shared mouths, wind angle and body pressure can all change the result. The old shell blocked the vertical grille path, so no baseline vehicle airflow is assigned.

## Intercooler demand by gear

The engine loads (`cooling_loads.csv`) use 1,290 high-load rows from the engine sweep (`engine_sim.csv`). At a 40 K rise, required cooling mass flow is heat duty divided by 1,005 J/(kg K) and by 40 K. Split this equally between banks. Each bank has one velocity-head loss at the grille and one at the covered core throat. The bypass column increases the grille demand only, allowing 15% to miss the core.

| Schedule at peak heat | Heat target | Air needed | Left / right pressure | With 15% bypass |
|---|---:|---:|---:|---:|
| 712 N·m at 6,500 rpm | 40.76 kW | 1.014 kg/s | 875 / 973 Pa | 924 / 1,021 Pa |
| 890 N·m at 5,200 rpm | 49.04 kW | 1.220 kg/s | 1,267 / 1,409 Pa | 1,337 / 1,478 Pa |

The 7,740 combinations (`cooling_gears.csv`) use the [six G64.51 gear pairs](drive_gears.csv), [31/9 final drive](../993-turbo-gt-driveline-20270101/gearbox.md) and assumed 1.94 m rollout with zero slip. The script checks wheel speeds on all 445 prior replay samples and engine speed on the 400 engaged samples. Gear speed is kinematic. It does not establish attainable speed, torque capacity or sustainable operation.

For the 890 N·m schedule at 5,200 rpm the fan turns at 4,600 rpm. The right cooler requires a grille-to-exit ΔCp of **2.39 in third** at 112.6 km/h and **0.55 in sixth** at 234.3 km/h in this loss model. Each value is the pressure needed divided by free-stream q. This is why the lower-gear high-load case matters. The speed table also evaluates grille-to-exit differences of 0.05, 0.2 and 0.5 times q. Its kW columns describe air heat capacity at 40 K rise with the weaker bank limiting both sides. At 200 km/h, even the +0.5 trial gives 39.8 kW. No charge heat transfer, cylinder-head temperature, oil temperature or horsepower benefit is established.

## Evidence needed

Measure both quarter mouths, the centre and outer grille zones, bell pressure and each core exit against the same reference over speed, yaw and load. Obtain fan pressure and flow versus rpm, both core loss curves and heat transfer data. Check for reverse flow with the cleaner drawing air. Compare six head temperatures, oil temperatures and charge temperatures at matched conditions. Resolve the support interference before powered operation. No moving-ground CFD, wind-tunnel data, hot-clearance validation or road test is included.
