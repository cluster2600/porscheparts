# Flat-fan GT charge cooling and airboxes

This alternative moves the heat exchangers to either side of the horizontal fan. It keeps the original GT lid contour, two charge risers, six throttle assemblies and their bank spacing. The central core, its bridge, guide, seals, sensor, centre distributor, feeds and clamps are withdrawn in this variant. The combined fan assembly adds a trial charge probe and lead on the left cold tank. The drilling and connector remain unverified. The study introduces no measured interfaces or supplier performance data.

## Geometry and joints

Distances use the GT engine frame in millimetres. Add (−2667.773, 0, 392.917) for the world frame. Read ± as positive at the left bank and negative at the right bank.

* The 50 mm riser end centre is (10, ±354, 278). A 44 mm bore transition starts on its inclined end face and ends at (13, ±348, 318). The upper clamp follows the final segment. The old riser mesh retains its display cap, so it needs a fluid-domain rebuild before a flow analysis.
* Both cores span X −145 to 109, absolute Y 222 to 322 and Z 318 to 373. The right outer tank has a stepped corner for the decklid loom. Each core has 25 individual 4 × 49 mm charge slots through matching headers, giving 4,900 mm² of charge flow area per bank. Air crosses vertically between the tubes. The 24 inner gaps have 16 fins each. Two edge gaps remain beside the cheeks.
* The cold tanks extend inward to absolute Y 170. Short 44 mm bore drops at (65, ±196) join the new top bores at Z 271. The former side ports are capped. The lower plenum shell and its three throttle interfaces per bank retain the GT positions.

## Reproduce the local screen

From this folder, run `../../.venv-check/bin/python -B flat_charge.py`. The script loads the prior GT in memory, installs the engine, driveline, shell and electrical packages, then adds just the charge adaptation. It checks all 50 component link groups, redirects inspection targets for this isolated trial, checks the active study targets and compares 18 cooling and plenum meshes against the car and three fan envelopes. It leaves the assembled files untouched.

At frame zero, the closest cold tank sits 5 mm from a conservative 165 mm radius inlet envelope and 14 mm from the 156 mm stator envelope. The 128 mm diffuser and outer body surfaces remain outside the 20 mm reporting window. Both adapter ends meet the corresponding risers. The left airbox retains the boost sender contact. No further outside contacts were found among those 18 items after excluding mutual contacts and throttle joints. This triangle proximity check does not cover solid containment, hose motion, vibration or hot operation. The combined vehicle screen takes precedence for the final fan hardware.

## Cooling demand

The [moving-car study](cooling.md) adds the two outer grille guides and checks the exported core coverage. The figures below give the original full-throat reference. The right guide leaves 11,217 mm² aligned because of the wiring recess. Its corresponding peak speed requirements increase to 37.53 and 45.16 m/s in the projected area calculation.

The two gross face areas total 50,800 mm², or 36.18% of the former pair of 270 × 260 mm cores. The clear air throat per side is 11,924 mm² after deducting tubes, cheeks and fins. The following estimates reuse the heat targets in the engine sweep (`engine_sim.csv`) and ambient air assumptions from the local calibration (`../993-turbo-calibration-20261229/assumptions.json`). They exclude the old fan speed column. Cooling air demand equals heat duty divided by 1,005 J/(kg K) and an assumed 40 K temperature rise. Velocities use equal bank flow and air density at 20 °C and 101,325 Pa.

| Requested torque schedule | Peak duty rpm | Required heat rejection | Cooling air kg/s | Gross face m/s | Clear throat m/s |
|---|---:|---:|---:|---:|---:|
| 712 Nm | 6,500 | 40.76 kW | 1.014 | 16.57 | 35.31 |
| 890 Nm | 5,200 | 49.04 kW | 1.220 | 19.94 | 42.48 |

The peak per-bank feed velocity over each loaded schedule is 65.25 m/s. Reaching the former charge temperature targets with less gross area requires 2.76 times the previous face velocity at equal air temperature rise. Actual airflow, heat transfer, bypass, recirculation, inlet temperature, boost loss and thermal margin remain unknown. The assembly needs independent mounts, duct seals, pressure tests, verification of the relocated sensor wiring and measurements of lid sweep and hot engine motion. It remains a packaging study.
