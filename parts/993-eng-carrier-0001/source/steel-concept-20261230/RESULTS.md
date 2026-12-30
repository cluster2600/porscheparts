# Results of the steel concept study — 30 December 2026

> [!CAUTION]
> Concept study only. No specimen of 993 115 021 53 has been measured, the interfaces are
> assumptions and photo estimates, and the joints are idealised. Nothing below supports fit,
> strength, fatigue life or manufacture. "Below" and "above" refer to declared screening
> limits, not to design allowables.

This page is written by [summarise.py](summarise.py) from [results/runs.json](results/runs.json).
The plan was frozen first: [plan.json](plan.json), SHA-256 `ea7961ebb0c31518e42990c9601ba734f37d166169cc09d67fc0bb06633adf3b`.

## What ran

- 71 runs with CalculiX 2.24 on meshes from Gmsh 5.0.0; 0 failed.
- Largest relative residual of forces and moments: 3.6e-07 on rigid supports and 4.52e-07 over the 6 runs on springs (limit 1e-06): met.
- At a sprung mount CalculiX prints the force in the spring, and the run script added the spring reaction to it, so the equilibrium entries of the runs on springs in runs.json count the springs twice. Their balance is rebuilt from the applied load, the spring reactions and the moments held at the bracket.

## Checks against closed forms

| Check | Mesh size, mm | Nodes | Deviation | Frozen limit | Met |
|---|---|---|---|---|---|
| strip as a beam, four load cases | 8 | 871 | 0.6 % | 1.0 % | yes |
| strip as a beam, four load cases | 4 | 3,159 | 0.6 % | 1.0 % | yes |
| strip as a beam, four load cases | 2 | 11,947 | 0.7 % | 1.0 % | yes |
| channel twisted, warping held (Vlasov) | 8 | 5,635 | 2.3 % | 4.0 % | yes |
| channel, twist under a force in the web plane | 8 | 5,635 | 0.8 % | 3.0 % | yes |
| channel, twist under a force through the shear centre | 8 | 5,635 | 1.5 % | 2.0 % | yes |
| channel, deflection under that force | 8 | 5,635 | 0.2 % | none | — |
| channel twisted, warping held (Vlasov) | 4 | 22,823 | 2.5 % | 4.0 % | yes |
| channel, twist under a force in the web plane | 4 | 22,823 | 1.0 % | 3.0 % | yes |
| channel, twist under a force through the shear centre | 4 | 22,823 | 1.5 % | 2.0 % | yes |
| channel, deflection under that force | 4 | 22,823 | 0.2 % | none | — |
| channel twisted, warping held (Vlasov) | 2 | 88,761 | 2.6 % | 4.0 % | yes |
| channel, twist under a force in the web plane | 2 | 88,761 | 1.1 % | 3.0 % | yes |
| channel, twist under a force through the shear centre | 2 | 88,761 | 1.5 % | 2.0 % | yes |
| channel, deflection under that force | 2 | 88,761 | 0.2 % | none | — |

All frozen limits are met.

## The sections

| Variant | Section | Mass of the sheet, kg | Nodes at 2 mm |
|---|---|---|---|
| A | open folded sheet, 3 mm, edges 20 mm deep | 1.977 | 100,919 |
| B | open folded sheet, 3 mm, edges 40 mm deep, edges pointing away from the end tubes | 2.659 | 134,435 |
| C | as B, with a 2 mm plate closing the back of each arm from 135 mm outwards | 3.133 | 169,389 |
| D | as B, with the bar bent the other way, so the edges point towards the end tubes | 2.648 | 134,435 |
| E | as B in 2.5 mm sheet | 2.216 | 134,435 |

The mass is that of the modelled sheet only: no tubes, welds or fasteners.

## Stiffness per unit load

Travel of the bracket per unit load on rigid mounts, finest mesh, and its change at the two refinements.

| Variant | Unit load | Travel | Change 8 to 4 mm | Change 4 to 2 mm | Frozen rule (1 %) |
|---|---|---|---|---|---|
| A | 1 kN down | 0.09527 mm | 0.0 % | 0.2 % | converged |
| A | 1 kN front to back | 2.622 mm | 0.1 % | 0.1 % | converged |
| A | 1 kN along the bar | 0.02383 mm | 0.0 % | 0.2 % | converged |
| A | 1 kN·m about the crank direction | 0.675 mrad | 0.0 % | 0.5 % | converged |
| B | 1 kN down | 0.06369 mm | 0.1 % | 0.2 % | converged |
| B | 1 kN front to back | 0.4587 mm | 0.2 % | 0.0 % | converged |
| B | 1 kN along the bar | 0.009517 mm | 0.0 % | 0.3 % | converged |
| B | 1 kN·m about the crank direction | 0.5334 mrad | 0.0 % | 0.9 % | converged |
| C | 1 kN down | 0.06055 mm | 0.1 % | 0.2 % | converged |
| C | 1 kN front to back | 0.3939 mm | 0.3 % | 0.0 % | converged |
| C | 1 kN along the bar | 0.008728 mm | 0.0 % | 0.4 % | converged |
| C | 1 kN·m about the crank direction | 0.5127 mrad | 0.0 % | 0.9 % | converged |
| D | 1 kN down | 0.05798 mm | 0.0 % | 0.5 % | converged |
| D | 1 kN front to back | 0.4966 mm | 0.2 % | 0.1 % | converged |
| D | 1 kN along the bar | 0.004714 mm | 0.1 % | 0.3 % | converged |
| D | 1 kN·m about the crank direction | 0.4108 mrad | 0.1 % | 0.5 % | converged |
| E | 1 kN down | 0.07873 mm | 0.1 % | 0.1 % | converged |
| E | 1 kN front to back | 0.5813 mm | 0.3 % | 0.0 % | converged |
| E | 1 kN along the bar | 0.01176 mm | 0.0 % | 0.3 % | converged |
| E | 1 kN·m about the crank direction | 0.6769 mrad | 0.1 % | 1.0 % | converged |

## Stress per unit load at the named stations

Largest von Mises stress in each station strip, away from fold lines, washers and end joints, finest mesh.
A station counts only if its value changes by less than 5 % from 4 to 2 mm.

| Variant | Unit load | Stations converged | Largest converged station | Peak anywhere off the folds (not quoted) |
|---|---|---|---|---|
| A | 1 kN down | 8 of 8 | 24.1 MPa at pad edge right | 25.3 MPa, changed 0.0 % |
| A | 1 kN front to back | 8 of 8 | 286 MPa at pad edge right | 286 MPa, changed 0.1 % |
| A | 1 kN along the bar | 8 of 8 | 24.2 MPa at pad edge right | 24.2 MPa, changed 0.1 % |
| A | 1 kN·m about the crank direction | 8 of 8 | 72.9 MPa at pad edge right | 79.3 MPa, changed 0.0 % |
| B | 1 kN down | 8 of 8 | 16.5 MPa at pad edge right | 16.5 MPa, changed 0.3 % |
| B | 1 kN front to back | 8 of 8 | 94.5 MPa at pad edge right | 94.5 MPa, changed 0.7 % |
| B | 1 kN along the bar | 8 of 8 | 8.96 MPa at pad edge right | 8.96 MPa, changed 0.5 % |
| B | 1 kN·m about the crank direction | 8 of 8 | 40.2 MPa at pad edge left | 65.4 MPa, changed 0.9 % |
| C | 1 kN down | 8 of 8 | 16 MPa at pad edge right | 16 MPa, changed 0.4 % |
| C | 1 kN front to back | 8 of 8 | 75.5 MPa at pad edge right | 75.5 MPa, changed 0.0 % |
| C | 1 kN along the bar | 8 of 8 | 6.94 MPa at pad edge right | 6.94 MPa, changed 0.3 % |
| C | 1 kN·m about the crank direction | 8 of 8 | 41.5 MPa at pad edge left | 67.1 MPa, changed 0.6 % |
| D | 1 kN down | 8 of 8 | 16 MPa at pad edge left | 21.8 MPa, changed 0.5 % |
| D | 1 kN front to back | 8 of 8 | 99 MPa at pad edge right | 99 MPa, changed 0.8 % |
| D | 1 kN along the bar | 8 of 8 | 8.05 MPa at pad edge left | 8.05 MPa, changed 0.9 % |
| D | 1 kN·m about the crank direction | 8 of 8 | 38.1 MPa at pad edge left | 43.8 MPa, changed 0.2 % |
| E | 1 kN down | 8 of 8 | 21.1 MPa at pad edge right | 21.1 MPa, changed 0.3 % |
| E | 1 kN front to back | 8 of 8 | 122 MPa at pad edge right | 122 MPa, changed 0.6 % |
| E | 1 kN along the bar | 8 of 8 | 11.2 MPa at pad edge right | 11.2 MPa, changed 0.4 % |
| E | 1 kN·m about the crank direction | 8 of 8 | 52.8 MPa at pad edge left | 94.6 MPa, changed 2.1 % |

## Load cases, second version

Loads from [loads-v2.json](loads-v2.json): screening loads from public data and declared assumptions, none measured.
Service cases are set against 140 MPa and abuse cases against the 350 MPa yield placeholder of
[acceptance-criteria.json](../../evidence/acceptance-criteria.json). Each cell gives the largest converged station stress
for the nominal and for the highest load, in MPa, on rigid mounts. `n.c.` marks a case with no converged station.

| Case | Tier | A | B | C | D | E |
|---|---|---|---|---|---|---|
| static 1g | reference | 38.4 / 63.5 | 26.2 / 43.4 | 25.4 / 42 | 25.4 / 42.1 | 33.5 / 55.4 |
| rough road down | service | 173 ▲ / 286 ▲ | 118 / 195 ▲ | 114 / 189 ▲ | 115 / 189 ▲ | 151 ▲ / 249 ▲ |
| rough road up | service | 95.9 / 159 ▲ | 65.6 / 108 | 63.5 / 105 | 63.6 / 105 | 83.7 / 138 |
| launch first gear | service | 146 ▲ / 204 ▲ | 92.2 / 132 | 88.8 / 127 | 90.1 / 129 | 117 / 167 ▲ |
| cornering 1g | service | 76.9 / 127 | 40.3 / 66.7 | 36.4 / 60.2 | 33.8 / 56 | 51.1 / 84.5 |
| braking 1g | service | 304 ▲ / 586 ▲ | 114 / 216 ▲ | 95.7 / 180 ▲ | 113 / 215 ▲ | 147 ▲ / 279 ▲ |
| shock 6g down | abuse | 230 / 381 ▲ | 157 / 260 | 152 / 252 | 153 / 253 | 201 / 332 |
| shock 4g up | abuse | 153 / 254 | 105 / 174 | 102 / 168 | 102 / 168 | 134 / 221 |
| clutch engagement first gear | abuse | 273 / 448 ▲ | 179 / 290 | 173 / 280 | 175 / 283 | 227 / 366 ▲ |
| kerb 3g sideways | abuse | 154 / 255 | 68.7 / 114 | 58.5 / 96.7 | 59.4 / 98.2 | 86.6 / 143 |
| fore aft 3g | abuse | 837 ▲ / 1,632 ▲ | 290 / 561 ▲ | 236 / 456 ▲ | 297 / 578 ▲ | 375 ▲ / 726 ▲ |
| impact 11g | retention | 2,927 / 5,750 | 968 / 1,901 | 774 / 1,520 | 1,015 / 1,993 | 1,254 / 2,462 |

▲ marks a value above its screening limit. Retention cases have no limit here.

### Travel of the bracket under the service cases (limit 1.5 mm, rigid mounts)

| Case | A, mm | B, mm | C, mm | D, mm | E, mm |
|---|---|---|---|---|---|
| rough road down | 0.682 / 1.13 | 0.456 / 0.754 | 0.433 / 0.717 | 0.416 / 0.688 | 0.565 / 0.934 |
| rough road up | 0.379 / 0.626 | 0.253 / 0.419 | 0.241 / 0.398 | 0.231 / 0.382 | 0.314 / 0.519 |
| launch first gear | 0.419 / 0.65 | 0.281 / 0.435 | 0.267 / 0.413 | 0.256 / 0.397 | 0.347 / 0.538 |
| cornering 1g | 0.379 / 0.627 | 0.13 / 0.215 | 0.119 / 0.196 | 0.0994 / 0.164 | 0.163 / 0.269 |
| braking 1g | 2.46 ▲ / 4.82 ▲ | 0.447 / 0.869 | 0.384 / 0.747 | 0.48 / 0.936 | 0.568 / 1.1 |

## How far the assumptions move the answer

One change at a time on the 4 mm mesh. Each cell is the ratio to the unchanged model: travel of the bracket,
then largest stress at the stations that converged. With springs the travel includes the give of the mounts.

`span`: distance between the end tubes. `bolt_upper`, `bolt_lower`: spacing of the upper and lower pair of holes.
`bolt_rows`: distance between the two rows. `group_up`, `group_side`: position of the hole group. `bow`: middle of
the bar to the tube line. `lean_from`: where the arms start to lean. `washer`: diameter held rigid under each bolt.
`joint_strip`: length held rigid at each end. `blend`: half-length of the rounding where the arms start to lean.
`mount_height`: mount point above the middle of the bar. `tube_offset`: mount point in front of the sheet.

### Variant B

| Change | Kind | 1 kN down | 1 kN front to back | 1 kN along the bar | 1 kN·m about the crank direction |
|---|---|---|---|---|---|
| both ends held along the bar | support | 0.998 / 0.945 | 0.335 / 0.47 | 0.265 / 0.26 | 1 / 1 |
| mounts on springs of 200 N/mm | support | 40.2 / 1 | 6.45 / 0.998 | 262 / 0.681 | 34.2 / 0.997 |
| mounts on springs of 500 N/mm | support | 16.7 / 1 | 3.17 / 0.996 | 105 / 0.507 | 14.3 / 0.998 |
| mounts on springs of 2000 N/mm | support | 4.92 / 0.999 | 1.53 / 0.985 | 26.6 / 0.32 | 4.32 / 0.999 |
| span = 740 | interface | 0.969 / 0.988 | 0.97 / 0.991 | 0.991 / 1 | 0.989 / 1 |
| span = 760 | interface | 1.05 / 1.02 | 1.05 / 1.01 | 1.01 / 0.997 | 1.02 / 0.995 |
| bolt_upper = 137.5 | interface | 1 / 1 | 1 / 1 | 1 / 0.995 | 1.01 / 1 |
| bolt_upper = 142.5 | interface | 0.996 / 0.996 | 0.997 / 0.997 | 0.998 / 1 | 0.992 / 1.01 |
| bolt_lower = 133 | interface | 1 / 1 | 1 / 1 | 1 / 1 | 1.01 / 1 |
| bolt_lower = 139 | interface | 0.996 / 1 | 0.997 / 0.997 | 0.997 / 0.996 | 0.992 / 0.995 |
| bolt_rows = 56.5 | interface | 1.01 / 1.01 | 1 / 0.999 | 1 / 0.979 | 1.04 / 1.02 |
| bolt_rows = 60.5 | interface | 0.996 / 0.993 | 0.999 / 1 | 0.996 / 1.02 | 0.965 / 0.997 |
| group_up = 1 | interface | 0.999 / 0.958 | 0.998 / 0.982 | 0.998 / 0.969 | 0.999 / 0.971 |
| group_up = 5 | interface | 1 / 1.04 | 1 / 1.02 | 1 / 1.03 | 1 / 1.03 |
| group_side = 8 | interface | 0.999 / 1.05 | 0.999 / 1.04 | 1 / 1.02 | 0.998 / 1.26 |
| bow = 16 | interface | 0.981 / 0.982 | 1 / 1 | 0.881 / 0.886 | 0.967 / 0.988 |
| bow = 22 | interface | 1.02 / 1.02 | 1 / 1 | 1.13 / 1.12 | 1.04 / 1.01 |
| lean_from = 116 | interface | 0.979 / 0.917 | 1 / 0.958 | 0.966 / 0.945 | 0.972 / 0.992 |
| lean_from = 145 | interface | 1.02 / 1.1 | 1 / 1.02 | 1.04 / 1.03 | 1.03 / 1 |
| washer = 11 | idealisation | 1.08 / 1.07 | 1.05 / 1.02 | 1.08 / 0.9 | 1.48 / 1.41 |
| washer = 26 | idealisation | 0.974 / 0.971 | 0.977 / 0.992 | 0.97 / 1.05 | 0.883 / 1.03 |
| joint_strip = 4 | idealisation | 1 / 0.997 | 1 / 1 | 1.01 / 1 | 1 / 1 |
| joint_strip = 16 | idealisation | 0.993 / 1.01 | 0.999 / 1 | 0.978 / 0.998 | 0.994 / 1 |
| blend = 5 | idealisation | 1 / 1 | 1 / 1 | 1 / 1 | 1 / 1 |
| blend = 20 | idealisation | 0.998 / 0.992 | 1 / 0.993 | 0.996 / 0.991 | 0.998 / 0.997 |
| mount_height = 30 | idealisation | 1 / 1 | 1.16 / 1.24 | 1.37 / 1.21 | 0.99 / 0.99 |
| tube_offset = 10 | idealisation | 1.24 / 1.45 | 0.993 / 0.997 | 1.73 / 1.43 | 1.32 / 1.33 |
| tube_offset = 17.5 | idealisation | 1.57 / 1.79 | 0.988 / 0.995 | 2.46 / 1.75 | 1.71 / 1.66 |

### Variant C

| Change | Kind | 1 kN down | 1 kN front to back | 1 kN along the bar | 1 kN·m about the crank direction |
|---|---|---|---|---|---|
| both ends held along the bar | support | 0.999 / 0.958 | 0.36 / 0.524 | 0.282 / 0.332 | 1 / 1 |
| mounts on springs of 200 N/mm | support | 42.2 / 1 | 7.34 / 0.998 | 286 / 0.64 | 35.5 / 1 |
| mounts on springs of 500 N/mm | support | 17.5 / 1 | 3.53 / 0.996 | 115 / 0.491 | 14.8 / 1 |
| mounts on springs of 2000 N/mm | support | 5.12 / 0.999 | 1.62 / 0.988 | 29 / 0.412 | 4.45 / 1 |
| span = 740 | interface | 0.969 / 0.988 | 0.972 / 0.993 | 0.991 / 1.01 | 0.989 / 0.99 |
| span = 760 | interface | 1.05 / 1.02 | 1.04 / 1.01 | 1.01 / 0.994 | 1.02 / 0.998 |
| bolt_upper = 137.5 | interface | 1 / 1 | 1 / 1 | 1 / 0.995 | 1.01 / 0.999 |
| bolt_upper = 142.5 | interface | 0.996 / 0.995 | 0.997 / 0.998 | 0.997 / 1 | 0.992 / 1.03 |
| bolt_lower = 133 | interface | 1 / 1 | 1 / 1 | 1 / 1 | 1.01 / 0.995 |
| bolt_lower = 139 | interface | 0.996 / 0.999 | 0.996 / 0.997 | 0.997 / 0.995 | 0.992 / 1.01 |
| bolt_rows = 56.5 | interface | 1.01 / 1.01 | 1 / 0.999 | 1 / 0.976 | 1.04 / 1.05 |
| bolt_rows = 60.5 | interface | 0.995 / 0.995 | 0.998 / 1 | 0.995 / 1.02 | 0.964 / 0.953 |
| group_up = 1 | interface | 0.999 / 0.955 | 0.999 / 0.978 | 0.998 / 0.964 | 1 / 0.985 |
| group_up = 5 | interface | 1 / 1.04 | 1 / 1.02 | 1 / 1.03 | 1 / 0.989 |
| group_side = 8 | interface | 0.999 / 1.03 | 0.998 / 1.05 | 1 / 1.02 | 0.999 / 1.26 |
| bow = 16 | interface | 0.982 / 0.991 | 0.997 / 1 | 0.889 / 0.887 | 0.968 / 0.982 |
| bow = 22 | interface | 1.02 / 1.01 | 1 / 0.998 | 1.12 / 1.11 | 1.03 / 1.02 |
| lean_from = 116 | interface | 0.982 / 0.942 | 1 / 0.967 | 0.971 / 0.958 | 0.975 / 0.989 |
| lean_from = 145 | interface | 1.02 / 1.04 | 1 / 1.01 | 1.03 / 1.02 | 1.02 / 1.01 |
| washer = 11 | idealisation | 1.08 / 1.08 | 1.06 / 1.01 | 1.08 / 1 | 1.45 / 1.42 |
| washer = 26 | idealisation | 0.972 / 0.969 | 0.975 / 0.991 | 0.967 / 1.06 | 0.879 / 0.928 |
| joint_strip = 4 | idealisation | 1 / 1 | 1 / 1 | 1.01 / 1 | 1 / 0.999 |
| joint_strip = 16 | idealisation | 0.991 / 0.999 | 0.999 / 1 | 0.978 / 0.999 | 0.993 / 1 |
| blend = 5 | idealisation | 1 / 1 | 1 / 1 | 1 / 1 | 1 / 0.999 |
| blend = 20 | idealisation | 0.998 / 0.993 | 0.999 / 0.993 | 0.995 / 0.992 | 0.997 / 1 |
| mount_height = 30 | idealisation | 1 / 1 | 1.04 / 1.12 | 1.29 / 1.07 | 0.994 / 1 |
| tube_offset = 10 | idealisation | 1.12 / 1.18 | 0.994 / 0.997 | 1.62 / 1.4 | 1.19 / 1.1 |
| tube_offset = 17.5 | idealisation | 1.26 / 1.32 | 0.989 / 0.995 | 2.22 / 1.7 | 1.39 / 1.19 |

## Independent checks

Statics gives the reactions and the moment the bracket must hold without any stiffness.

| Variant | Quantity | Statics | Model | Gap |
|---|---|---|---|---|
| A | down load: reaction at the left mount, N | 500 | 500 | 0.0 % |
| A | down load: reaction at the right mount, N | 500 | 500 | 0.0 % |
| A | down load: moment the bracket must hold about the bar, N·mm | 19,000 | 19,000 | 0.0 % |
| A | fore-aft load: moment the bracket must hold about the bar, N·mm | -3,000 | -3,000 | 0.0 % |
| A | couple: reaction at the left mount, N | 1,337 | 1,337 | 0.0 % |
| A | couple: reaction at the right mount, N | -1,337 | -1,337 | 0.0 % |
| B | down load: reaction at the left mount, N | 500 | 500 | 0.0 % |
| B | down load: reaction at the right mount, N | 500 | 500 | 0.0 % |
| B | down load: moment the bracket must hold about the bar, N·mm | 19,000 | 19,000 | 0.0 % |
| B | fore-aft load: moment the bracket must hold about the bar, N·mm | -3,000 | -3,000 | 0.0 % |
| B | couple: reaction at the left mount, N | 1,337 | 1,337 | 0.0 % |
| B | couple: reaction at the right mount, N | -1,337 | -1,337 | 0.0 % |
| C | down load: reaction at the left mount, N | 500 | 500 | 0.0 % |
| C | down load: reaction at the right mount, N | 500 | 500 | 0.0 % |
| C | down load: moment the bracket must hold about the bar, N·mm | 19,000 | 19,000 | 0.0 % |
| C | fore-aft load: moment the bracket must hold about the bar, N·mm | -3,000 | -3,000 | 0.0 % |
| C | couple: reaction at the left mount, N | 1,337 | 1,337 | 0.0 % |
| C | couple: reaction at the right mount, N | -1,337 | -1,337 | 0.0 % |
| D | down load: reaction at the left mount, N | 500 | 500 | 0.0 % |
| D | down load: reaction at the right mount, N | 500 | 500 | 0.0 % |
| D | down load: moment the bracket must hold about the bar, N·mm | -19,000 | -19,000 | 0.0 % |
| D | fore-aft load: moment the bracket must hold about the bar, N·mm | -3,000 | -3,000 | 0.0 % |
| D | couple: reaction at the left mount, N | 1,337 | 1,337 | 0.0 % |
| D | couple: reaction at the right mount, N | -1,337 | -1,337 | 0.0 % |
| E | down load: reaction at the left mount, N | 500 | 500 | 0.0 % |
| E | down load: reaction at the right mount, N | 500 | 500 | 0.0 % |
| E | down load: moment the bracket must hold about the bar, N·mm | 19,000 | 19,000 | 0.0 % |
| E | fore-aft load: moment the bracket must hold about the bar, N·mm | -3,000 | -3,000 | 0.0 % |
| E | couple: reaction at the left mount, N | 1,337 | 1,337 | 0.0 % |
| E | couple: reaction at the right mount, N | -1,337 | -1,337 | 0.0 % |

Two checks of the stress field at the middle of an arm under 1 kN down. First, the model's stresses summed over
the section must return the bending moment that statics gives; the sum uses bin averages of nodal values and
treats the corners roughly. Second, beam theory gives one bending stress for a whole folded edge. In the model
the stress falls from the fold to the free edge in every variant, the boxed one included, and the beam value
lies between the two. What causes that fall is not separated here.

| Variant | Station, mm | Section there | Moment from statics, N·mm | Model's section moment / statics | Beam theory, MPa | Model near the fold, MPa | Model near the free edge, MPa |
|---|---|---|---|---|---|---|---|
| A | 244 | open | 65,197 | 0.935 | 10.3 | 11.5 | 5.45 |
| B | 244 | open | 65,197 | 0.955 | 6.26 | 8.03 | 2.92 |
| C | 244 | closed | 65,197 | 0.953 | 5.46 | 6.77 | 3.23 |
| D | 244 | open | 65,197 | 0.96 | 6.26 | 7.05 | 4.72 |
| E | 244 | open | 65,197 | 0.962 | 7.52 | 9.92 | 3.1 |

## Limits

No specimen was measured. The interfaces are assumptions and photo estimates. Joints are idealised: no weld, bolt, tube or contact is modelled. Linear statics only. Nothing here establishes fit, strength, fatigue life or safety, and nothing may be manufactured from it.

The stress fields of the finest meshes stay outside Git. Their SHA-256 values are in
[results/summary.json](results/summary.json), with every number of this page.
