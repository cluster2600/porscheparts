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
- Largest relative residual of forces and moments: 3.6e-07 on rigid supports and 2e-07 over the 6 runs on springs (limit 1e-06): met.
- At a sprung mount CalculiX prints the force in the spring, not a reaction. The balance of those runs uses the reaction of each spring on the model, stiffness times travel, reversed. The spring forces the solver prints differ from that by at most 4e-07 of the largest reaction.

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

Fold lines are the folds between the web and the folded edges, the creases where the edge of the pad meets the
edge of an arm, and the joints with the back plate. Nodes within 2.5 sheet thicknesses of one are left out.
Positions are in the flat sheet before the bend, in mm: x along the bar from the middle, y up, z through the
sheet, negative towards the free end of the folded edges.

At the edge of the pad the whole strip lies within 2.5 sheet thicknesses of the crease in each folded edge.
That station therefore reads the web alone, in every section. What a folded edge carries next to the crease
appears only as the largest stress outside the stations.

| Variant | Unit load | Stations converged | Largest converged station | Where | Largest outside the stations | Where |
|---|---|---|---|---|---|---|
| A | 1 kN down | 8 of 8 | 17 MPa at lean start right † | x 133.3, y 39.3, z 1.5 | 25.3 MPa, changed 0.0 % | x -74, y -46, z -20 |
| A | 1 kN front to back | 8 of 8 | 183 MPa at lean start right | x 126.9, y 49.1, z -20 | 215 MPa, changed 0.1 % | x 82, y -46, z -20 |
| A | 1 kN along the bar | 8 of 8 | 15.3 MPa at lean start right | x 126.9, y 49.1, z -20 | 18.2 MPa, changed 0.1 % | x 80, y 52, z -20 |
| A | 1 kN·m about the crank direction | 8 of 8 | 43.8 MPa at lean start right † | x 133.4, y -34.1, z 1.5 | 79.3 MPa, changed 0.0 % | x -72, y -46, z -20 |
| B | 1 kN down | 8 of 8 | 13.9 MPa at pad edge right † | x 99.1, y 42.8, z -1.5 | 13.9 MPa †, changed 0.2 % | x 82.3, y 42.6, z -1.5 |
| B | 1 kN front to back | 8 of 8 | 48.8 MPa at lean start right | x 128.9, y -43.6, z -40 | 70.8 MPa †, changed 0.0 % | x 92, y 49, z -40 |
| B | 1 kN along the bar | 8 of 8 | 6.53 MPa at lean start left | x -130.1, y -2.3, z 1.5 | 6.72 MPa †, changed 0.4 % | x -84, y -24.3, z -1.5 |
| B | 1 kN·m about the crank direction | 8 of 8 | 38.7 MPa at pad edge left | x -96.1, y 35.4, z 1.5 | 65.4 MPa, changed 0.9 % | x 80.3, y -36.9, z 1.5 |
| C | 1 kN down | 8 of 8 | 13.3 MPa at lean start right † | x 132.7, y 48.5, z -32.3 | 13.7 MPa †, changed 0.5 % | x 92, y 49, z -40 |
| C | 1 kN front to back | 8 of 8 | 63.5 MPa at lean start right † | x 127.3, y 49.1, z -38.3 | 74.2 MPa †, changed 0.0 % | x 92, y 49, z -40 |
| C | 1 kN along the bar | 8 of 8 | 6.42 MPa at lean start left | x -130.1, y -2.3, z 1.5 | 6.78 MPa †, changed 0.5 % | x 92, y 49, z -40 |
| C | 1 kN·m about the crank direction | 8 of 8 | 41.5 MPa at pad edge left | x -96.1, y 35.4, z 1.5 | 67.1 MPa, changed 0.6 % | x 80.3, y -36.9, z 1.5 |
| D | 1 kN down | 8 of 8 | 15.8 MPa at pad edge right † | x 96.3, y 42.1, z -1.5 | 21.8 MPa †, changed 0.5 % | x 82.3, y 42.6, z -1.5 |
| D | 1 kN front to back | 8 of 8 | 59 MPa at lean start right | x 126.6, y -40.8, z -40 | 77 MPa †, changed 0.3 % | x 107.8, y 48.2, z -40 |
| D | 1 kN along the bar | 8 of 8 | 4.74 MPa at lean start left | x -133.1, y -43.3, z -38.4 | 6.23 MPa †, changed 0.4 % | x -107.8, y 48.2, z -40 |
| D | 1 kN·m about the crank direction | 8 of 8 | 36.4 MPa at pad edge right † | x 99.1, y 42.8, z -1.5 | 43.8 MPa, changed 0.2 % | x 84.2, y 39.6, z -1.5 |
| E | 1 kN down | 8 of 8 | 19.4 MPa at pad edge left † | x -100, y 44.1, z -1.2 | 19.4 MPa †, changed 1.7 % | x -100, y 44.1, z -1.2 |
| E | 1 kN front to back | 7 of 8 | 60.2 MPa at lean start right | x 128.9, y -43.3, z -40 | 92.8 MPa †, changed 3.2 % | x 93.5, y 49.2, z -39.1 |
| E | 1 kN along the bar | 8 of 8 | 8.24 MPa at lean start left | x -130.1, y -2.3, z 1.3 | 8.94 MPa, changed 0.2 % | x -82.9, y -24.5, z -1.2 |
| E | 1 kN·m about the crank direction | 8 of 8 | 48.9 MPa at pad edge left | x -96.1, y 38.9, z 1.2 | 94.6 MPa †, changed 2.1 % | x 77.5, y -38, z 1.2 |

The last two columns give the largest stress anywhere away from fold lines, washers and end joints, with its
change from 4 to 2 mm. It is not a station and is not set against any limit.

Stations that missed the rule, with their change from 4 to 2 mm: E under 1 kN front to back at pad edge left (6.4 %).

† marks a value that moves by more than 2 % between the narrowest and the widest zone tried around the fold
lines: it depends on where that zone ends.

### How far the reach of the left-out zones moves these values

The plan says "away from fold lines" and names no distance. The model leaves out the nodes within 2.5 sheet
thicknesses of a fold line. Where the stress still rises towards a fold, the largest value outside the zone sits
at its edge and moves with that choice. The stress fields of the finest meshes are read here again with the zone
at 2 / 2.5 / 3 thicknesses. "Moves by" is the change from the model's reach to the narrowest and to the widest
zone. The zones around the washers and at the end joints are not varied, so a value without a mark can still be
read at the edge of one of those. Which stations count as converged is taken from the model's reach, since the
stress fields of the coarser meshes are not kept.

| Variant | Unit load | Largest converged station at 2 / 2.5 / 3, MPa | Moves by | Largest outside the stations at 2 / 2.5 / 3, MPa | Moves by |
|---|---|---|---|---|---|
| A | 1 kN down | 17.6 / 17 / 16.4 | +3.9 % / -3.3 % | 25.3 / 25.3 / 25.3 | none |
| B | 1 kN down | 14.9 / 13.9 / 12.9 | +7.5 % / -7.0 % | 14.9 / 13.9 / 13.7 | +7.4 % / -1.6 % |
| C | 1 kN down | 13.7 / 13.3 / 12.7 | +3.1 % / -4.7 % | 14.4 / 13.7 / 13 | +5.4 % / -4.4 % |
| D | 1 kN down | 16.5 / 15.8 / 15.5 | +4.2 % / -2.1 % | 22.2 / 21.8 / 20.9 | +1.5 % / -4.3 % |
| E | 1 kN down | 20.6 / 19.4 / 18.2 | +6.2 % / -6.5 % | 20.6 / 19.4 / 18.3 | +6.2 % / -5.9 % |
| A | 1 kN front to back | 183 / 183 / 183 | none | 215 / 215 / 215 | none |
| B | 1 kN front to back | 48.8 / 48.8 / 48.8 | none | 73.1 / 70.8 / 66.6 | +3.3 % / -6.0 % |
| C | 1 kN front to back | 65 / 63.5 / 50.9 | +2.4 % / -19.9 % | 76.6 / 74.2 / 69.9 | +3.2 % / -5.8 % |
| D | 1 kN front to back | 59 / 59 / 59 | none | 79 / 77 / 73.2 | +2.6 % / -5.0 % |
| E | 1 kN front to back | 60.2 / 60.2 / 60.2 | none | 97.1 / 92.8 / 89.3 | +4.7 % / -3.7 % |
| A | 1 kN along the bar | 15.3 / 15.3 / 15.3 | none | 18.2 / 18.2 / 18.2 | none |
| B | 1 kN along the bar | 6.53 / 6.53 / 6.53 | none | 6.9 / 6.72 / 6.72 | +2.6 % / 0 % |
| C | 1 kN along the bar | 6.42 / 6.42 / 6.42 | none | 7 / 6.78 / 6.62 | +3.3 % / -2.4 % |
| D | 1 kN along the bar | 4.74 / 4.74 / 4.74 | none | 6.46 / 6.23 / 5.92 | +3.7 % / -5.0 % |
| E | 1 kN along the bar | 8.24 / 8.24 / 8.24 | none | 8.94 / 8.94 / 8.94 | none |
| A | 1 kN·m about the crank direction | 45.4 / 43.8 / 42.4 | +3.7 % / -3.3 % | 79.3 / 79.3 / 79.3 | none |
| B | 1 kN·m about the crank direction | 38.7 / 38.7 / 38.7 | none | 65.4 / 65.4 / 64.8 | 0 % / -1.0 % |
| C | 1 kN·m about the crank direction | 41.5 / 41.5 / 41.5 | none | 67.1 / 67.1 / 66.6 | 0 % / -0.8 % |
| D | 1 kN·m about the crank direction | 38.3 / 36.4 / 35 | +5.2 % / -4.0 % | 43.8 / 43.8 / 43.8 | none |
| E | 1 kN·m about the crank direction | 48.9 / 48.9 / 48.9 | none | 95.2 / 94.6 / 92.7 | +0.7 % / -1.9 % |

In millimetres the zone reaches 6 / 7.5 / 9 for A, B, C, D and 5 / 6.25 / 7.5 for E: a thinner sheet is read closer to its folds.
The thickness counted is that of the folded sheet, also at the joints with the 2 mm back plate of C.

Station by station, 80 of the 160 values of A, B, C, D, E move by more than 2 %, whether the station converged or not.

Of the 100 comparisons with a limit, 5 change between 2 and 3 thicknesses (◇ in the table of load cases):

| Variant | Case | Load | Limit, MPa | Largest converged station at 2 / 2.5 / 3, MPa |
|---|---|---|---|---|
| A | launch first gear | highest | 140 | 145 ▲ / 139 / 135 |
| C | braking 1g | highest | 140 | 149 ▲ / 145 ▲ / 126 |
| C | fore aft 3g | highest | 350 | 387 ▲ / 377 ▲ / 312 |
| E | rough road down | nominal | 140 | 148 ▲ / 139 / 130 |
| E | clutch engagement first gear | highest | 350 | 363 ▲ / 341 / 317 |

The other comparisons come out the same at all three.

A value that falls from the model's reach to the widest zone is the stress at a distance from a fold that the
model chose, beside a fold drawn as a sharp line without its bend radius. It is not the stress of the fold. A
value that is the same at those two and higher at the narrowest zone is not read beside a fold: a higher stress
lies inside the model's zone. Either way the comparison with a limit holds only as far as the three readings
agree. The values at each reach for every load case are in [results/summary.json](results/summary.json).

## Load cases, second version

Loads from [loads-v2.json](loads-v2.json): screening loads from public data and declared assumptions, none measured.
Service cases are set against 140 MPa and abuse cases against the 350 MPa yield placeholder of
[acceptance-criteria.json](../../evidence/acceptance-criteria.json). Each cell gives the largest converged station stress
for the nominal and for the highest load, in MPa, on rigid mounts. `n.c.` marks a case with no converged station.

| Case | Tier | A | B | C | D | E |
|---|---|---|---|---|---|---|
| static 1g | reference | 27 † / 44.6 † | 22.1 † / 36.5 † | 21.2 † / 35 † | 25.2 † / 41.6 † | 30.9 † / 51.1 † |
| rough road down | service | 121 † / 201 ▲ † | 99.4 † / 164 ▲ † | 95.4 † / 158 ▲ † | 113 † / 187 ▲ † | 139 † ◇ / 230 ▲ † |
| rough road up | service | 67.4 † / 112 † | 55.2 † / 91.3 † | 53 † / 87.6 † | 62.9 † / 104 † | 77.2 † / 128 † |
| launch first gear | service | 98.3 † / 139 † ◇ | 77.3 † / 111 † | 73.5 † / 106 † | 89.1 † / 127 † | 108 † / 155 ▲ † |
| cornering 1g | service | 40.2 † / 66.4 † | 25.6 † / 42.4 † | 28.8 † / 47.6 † | 30.6 † / 50.7 † | 34.4 † / 56.9 † |
| braking 1g | service | 179 ▲ / 349 ▲ | 52 / 99.7 | 76.4 † / 145 ▲ † ◇ | 64.4 / 124 | 64.1 † / 123 † |
| shock 6g down | abuse | 162 † / 268 † | 133 † / 219 † | 127 † / 210 † | 151 † / 250 † | 185 † / 306 † |
| shock 4g up | abuse | 108 † / 178 † | 88.4 † / 146 † | 84.8 † / 140 † | 101 † / 166 † | 124 † / 204 † |
| clutch engagement first gear | abuse | 188 † / 306 † | 151 † / 244 † | 144 † / 232 † | 173 † / 280 † | 211 † / 341 † ◇ |
| kerb 3g sideways | abuse | 81.7 / 135 | 42.7 / 70.7 | 44 † / 72.8 † | 41.9 † / 69.4 † | 53.8 / 88.9 |
| fore aft 3g | abuse | 521 ▲ / 1,020 ▲ | 142 / 277 | 195 † / 377 ▲ † ◇ | 174 / 339 | 174 / 340 |
| impact 11g | retention | 1,878 / 3,688 | 500 / 983 | 650 † / 1,278 † | 605 / 1,188 | 617 / 1,212 |

▲ marks a value above its screening limit. Retention cases have no limit here.
† marks a value that moves by more than 2 % between the narrowest and the widest zone tried around the fold
lines: it depends on where that zone ends.
◇ marks a comparison with a limit that comes out differently when that zone is 2 or 3 sheet thicknesses
wide: see the section on the reach of the left-out zones above.

### Largest stress outside the stations under the same cases

Largest von Mises stress anywhere away from fold lines, washers and end joints, nominal / highest load, in MPa.
It is not set against any limit: its convergence is checked for the unit loads only, in the table above.

| Case | Tier | A | B | C | D | E |
|---|---|---|---|---|---|---|
| static 1g | reference | 40.3 / 66.6 | 22.1 † / 36.6 † | 21.7 † / 35.9 † | 34.7 † / 57.4 † | 30.9 † / 51.1 † |
| rough road down | service | 181 / 300 | 99.5 † / 165 † | 97.7 † / 162 † | 156 † / 258 † | 139 † / 230 † |
| rough road up | service | 101 / 167 | 55.3 † / 91.4 † | 54.3 † / 89.7 † | 86.7 † / 143 † | 77.2 † / 128 † |
| launch first gear | service | 154 / 215 | 82.3 † / 115 † | 85.6 / 114 | 118 † / 171 † | 113 † / 156 † |
| cornering 1g | service | 68.1 / 113 | 31 † / 51.3 † | 32.5 † / 53.7 † | 39.5 † / 65.3 † | 41.6 / 68.7 |
| braking 1g | service | 239 / 457 | 86.4 † / 163 † | 90.8 † / 172 † | 88.3 † / 168 † | 113 † / 214 † |
| shock 6g down | abuse | 242 / 400 | 133 † / 219 † | 130 † / 215 † | 208 † / 344 † | 185 † / 306 † |
| shock 4g up | abuse | 161 / 267 | 88.4 † / 146 † | 86.8 † / 144 † | 139 † / 229 † | 124 † / 204 † |
| clutch engagement first gear | abuse | 288 / 473 | 153 † / 252 † | 149 † / 251 | 234 † / 376 † | 211 † / 343 † |
| kerb 3g sideways | abuse | 126 / 208 | 52.2 † / 86.4 † | 54 † / 89.3 † | 51 † / 84.4 † | 68.1 † / 113 † |
| fore aft 3g | abuse | 640 / 1,245 | 218 † / 422 † | 229 † / 443 † | 232 † / 450 † | 286 † / 554 † |
| impact 11g | retention | 2,208 / 4,336 | 726 † / 1,425 † | 760 † / 1,493 † | 789 † / 1,550 † | 950 † / 1,867 † |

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
| both ends held along the bar | support | 0.998 / 1 | 0.335 / 0.39 | 0.265 / 0.358 | 1 / 1 |
| mounts on springs of 200 N/mm | support | 40.2 / 1 | 6.45 / 0.998 | 262 / 0.609 | 34.2 / 1 |
| mounts on springs of 500 N/mm | support | 16.7 / 1 | 3.17 / 0.995 | 105 / 0.53 | 14.3 / 1 |
| mounts on springs of 2000 N/mm | support | 4.92 / 1 | 1.53 / 0.982 | 26.6 / 0.44 | 4.32 / 1 |
| span = 740 | interface | 0.969 / 0.962 | 0.97 / 0.983 | 0.991 / 1.01 | 0.989 / 0.999 |
| span = 760 | interface | 1.05 / 1 | 1.05 / 1.02 | 1.01 / 0.992 | 1.02 / 1 |
| bolt_upper = 137.5 | interface | 1 / 1.01 | 1 / 1 | 1 / 1 | 1.01 / 1 |
| bolt_upper = 142.5 | interface | 0.996 / 1.01 | 0.997 / 0.998 | 0.998 / 1 | 0.992 / 1.04 |
| bolt_lower = 133 | interface | 1 / 0.999 | 1 / 0.996 | 1 / 1 | 1.01 / 0.994 |
| bolt_lower = 139 | interface | 0.996 / 1 | 0.997 / 1 | 0.997 / 1 | 0.992 / 1.02 |
| bolt_rows = 56.5 | interface | 1.01 / 1.01 | 1 / 0.998 | 1 / 1.01 | 1.04 / 1.05 |
| bolt_rows = 60.5 | interface | 0.996 / 0.996 | 0.999 / 1 | 0.996 / 0.987 | 0.965 / 0.956 |
| group_up = 1 | interface | 0.999 / 0.955 | 0.998 / 0.989 | 0.998 / 1 | 0.999 / 0.991 |
| group_up = 5 | interface | 1 / 1.03 | 1 / 1.01 | 1 / 1 | 1 / 0.987 |
| group_side = 8 | interface | 0.999 / 1.03 | 0.999 / 1.07 | 1 / 0.984 | 0.998 / 1.29 |
| bow = 16 | interface | 0.981 / 1.01 | 1 / 0.991 | 0.881 / 0.911 | 0.967 / 0.987 |
| bow = 22 | interface | 1.02 / 0.992 | 1 / 1.01 | 1.13 / 1.09 | 1.04 / 1.01 |
| lean_from = 116 | interface | 0.979 / 1.02 | 1 / 1.07 | 0.966 / 0.962 | 0.972 / 1.01 |
| lean_from = 145 | interface | 1.02 / 0.984 | 1 / 1.03 | 1.04 / 1.03 | 1.03 / 1 |
| washer = 11 | idealisation | 1.08 / 0.96 | 1.05 / 0.977 | 1.08 / 1.07 | 1.48 / 1.45 |
| washer = 26 | idealisation | 0.974 / 1 | 0.977 / 1 | 0.97 / 0.978 | 0.883 / 0.865 |
| joint_strip = 4 | idealisation | 1 / 1 | 1 / 1 | 1.01 / 1 | 1 / 1 |
| joint_strip = 16 | idealisation | 0.993 / 1 | 0.999 / 1 | 0.978 / 1 | 0.994 / 0.999 |
| blend = 5 | idealisation | 1 / 0.999 | 1 / 1.01 | 1 / 1.07 | 1 / 1 |
| blend = 20 | idealisation | 0.998 / 1 | 1 / 1.01 | 0.996 / 0.89 | 0.998 / 1 |
| mount_height = 30 | idealisation | 1 / 1 | 1.16 / 1.14 | 1.37 / 1.45 | 0.99 / 1.02 |
| tube_offset = 10 | idealisation | 1.24 / 0.952 | 0.993 / 0.997 | 1.73 / 1.15 | 1.32 / 1.02 |
| tube_offset = 17.5 | idealisation | 1.57 / 1.03 | 0.988 / 0.995 | 2.46 / 1.44 | 1.71 / 1.06 |

### Variant C

| Change | Kind | 1 kN down | 1 kN front to back | 1 kN along the bar | 1 kN·m about the crank direction |
|---|---|---|---|---|---|
| both ends held along the bar | support | 0.999 / 0.963 | 0.36 / 0.477 | 0.282 / 0.357 | 1 / 1 |
| mounts on springs of 200 N/mm | support | 42.2 / 1 | 7.34 / 0.998 | 286 / 0.672 | 35.5 / 1 |
| mounts on springs of 500 N/mm | support | 17.5 / 0.999 | 3.53 / 0.996 | 115 / 0.546 | 14.8 / 1 |
| mounts on springs of 2000 N/mm | support | 5.12 / 0.999 | 1.62 / 0.987 | 29 / 0.443 | 4.45 / 1 |
| span = 740 | interface | 0.969 / 0.987 | 0.972 / 0.991 | 0.991 / 1.01 | 0.989 / 0.99 |
| span = 760 | interface | 1.05 / 1.01 | 1.04 / 1.01 | 1.01 / 0.99 | 1.02 / 0.998 |
| bolt_upper = 137.5 | interface | 1 / 1 | 1 / 0.998 | 1 / 1 | 1.01 / 0.999 |
| bolt_upper = 142.5 | interface | 0.996 / 0.997 | 0.997 / 1 | 0.997 / 0.999 | 0.992 / 1.03 |
| bolt_lower = 133 | interface | 1 / 1 | 1 / 1 | 1 / 1 | 1.01 / 0.995 |
| bolt_lower = 139 | interface | 0.996 / 0.997 | 0.996 / 0.997 | 0.997 / 0.999 | 0.992 / 1.01 |
| bolt_rows = 56.5 | interface | 1.01 / 1 | 1 / 0.997 | 1 / 1.01 | 1.04 / 1.05 |
| bolt_rows = 60.5 | interface | 0.995 / 1 | 0.998 / 1 | 0.995 / 0.985 | 0.964 / 0.953 |
| group_up = 1 | interface | 0.999 / 0.942 | 0.999 / 0.995 | 0.998 / 0.999 | 1 / 0.985 |
| group_up = 5 | interface | 1 / 1.04 | 1 / 1.01 | 1 / 1 | 1 / 0.989 |
| group_side = 8 | interface | 0.999 / 1.02 | 0.998 / 1.06 | 1 / 0.98 | 0.999 / 1.26 |
| bow = 16 | interface | 0.982 / 1.01 | 0.997 / 1.01 | 0.889 / 0.911 | 0.968 / 0.982 |
| bow = 22 | interface | 1.02 / 0.993 | 1 / 0.99 | 1.12 / 1.09 | 1.03 / 1.02 |
| lean_from = 116 | interface | 0.982 / 0.937 | 1 / 0.879 | 0.971 / 0.973 | 0.975 / 0.989 |
| lean_from = 145 | interface | 1.02 / 0.87 | 1 / 0.714 | 1.03 / 1.01 | 1.02 / 1.01 |
| washer = 11 | idealisation | 1.08 / 0.983 | 1.06 / 0.97 | 1.08 / 1.11 | 1.45 / 1.42 |
| washer = 26 | idealisation | 0.972 / 0.992 | 0.975 / 0.995 | 0.967 / 0.971 | 0.879 / 0.86 |
| joint_strip = 4 | idealisation | 1 / 0.999 | 1 / 1 | 1.01 / 1 | 1 / 0.999 |
| joint_strip = 16 | idealisation | 0.991 / 1 | 0.999 / 1 | 0.978 / 1 | 0.993 / 1 |
| blend = 5 | idealisation | 1 / 0.98 | 1 / 1 | 1 / 1.07 | 1 / 0.999 |
| blend = 20 | idealisation | 0.998 / 1.02 | 0.999 / 1.01 | 0.995 / 0.903 | 0.997 / 1 |
| mount_height = 30 | idealisation | 1 / 1 | 1.04 / 1.16 | 1.29 / 1.26 | 0.994 / 1 |
| tube_offset = 10 | idealisation | 1.12 / 1.26 | 0.994 / 0.997 | 1.62 / 1.34 | 1.19 / 1.1 |
| tube_offset = 17.5 | idealisation | 1.26 / 1.47 | 0.989 / 0.995 | 2.22 / 1.67 | 1.39 / 1.19 |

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
treats the corners roughly. Second, beam theory gives one bending stress for a whole folded edge.
In the model the stress falls from the fold to the free edge in every variant, the boxed one included, and the
beam value lies between the two. What causes that fall is not separated here.

| Variant | Station, mm | Section there | Moment from statics, N·mm | Model's section moment / statics | Beam theory, MPa | Model near the fold, MPa | Model near the free edge, MPa |
|---|---|---|---|---|---|---|---|
| A | 244 | open | 65,197 | 0.935 | 10.3 | 11.5 | 5.45 |
| B | 244 | open | 65,197 | 0.955 | 6.26 | 8.03 | 2.92 |
| C | 244 | closed | 65,197 | 0.953 | 5.46 | 6.77 | 3.23 |
| D | 244 | open | 65,197 | 0.96 | 6.26 | 7.05 | 4.72 |
| E | 244 | open | 65,197 | 0.962 | 7.52 | 9.92 | 3.1 |

## Second model with solid elements

Variant B again, as a solid of the sheet thickness meshed with second-order tetrahedra (CalculiX 2.24,
Gmsh 5.0.0). The outline, supports, loads and the reading of the results are the same; the element, the
mesh and the deck are not. Its plan, [solid-check-plan.json](solid-check-plan.json), was written before its
first run: SHA-256 `e29d68f61c67bd100cbb0d1a7097da3215ee89fe2ef007819634f88e5cf293dd`.

| Solid mesh size, mm | Nodes | Elements | Mass of the sheet, kg | Largest residual of forces and moments |
|---|---|---|---|---|
| 4 | 118,019 | 58,490 | 2.659 | 2.96e-07 |
| 3 | 193,438 | 96,064 | 2.659 | 2.96e-07 |
| 2 | 409,979 | 203,738 | 2.659 | 2.96e-07 |

A straight strip as a cantilever with the same tetrahedra, against beam theory: largest deviation 0.0 % at 4 mm, 0.0 % at 3 mm, 0.0 % at 2 mm (limit 3.0 % at the finest size): met.

Travel of the bracket per unit load: shell model at 2 mm against the solid model at 2 mm. A gap is resolved when it is larger than the change of the solid model at its
last refinement.

| Unit load | Shell model | Solid model | Gap | Change of the solid model at its last refinement | Within 5.0 % | Gap resolved |
|---|---|---|---|---|---|---|
| 1 kN down | 0.06369 mm | 0.06286 mm | 1.3 % | 0.1 % | yes | yes |
| 1 kN front to back | 0.4587 mm | 0.451 mm | 1.7 % | 0.0 % | yes | yes |
| 1 kN along the bar | 0.009517 mm | 0.009367 mm | 1.6 % | 0.2 % | yes | yes |
| 1 kN·m about the crank direction | 0.5334 mrad | 0.503 mrad | 5.7 % | 0.8 % | no | yes |

Stress at the named stations, away from fold lines, washers and end joints, for the stations that met the
convergence rule of the shell study. Each gap is taken on the shell value.

| Unit load | Stations compared | Within 10.0 % | Gap not resolved | Largest gap | Shell there, MPa | Solid there, MPa | Change of the solid value at its last refinement |
|---|---|---|---|---|---|---|---|
| 1 kN down | 8 | 8 | 4 | 2.6 % at lean start left | 11.8 | 11.5 | 0.4 % |
| 1 kN front to back | 8 | 8 | 5 | 1.3 % at arm mid right | 26.7 | 26.3 | 0.1 % |
| 1 kN along the bar | 8 | 8 | 0 | 3.5 % at arm outer right | 1.08 | 1.12 | 1.5 % |
| 1 kN·m about the crank direction | 8 | 8 | 0 | 9.7 % at pad edge left | 38.7 | 35 | 1.0 % |

Largest stress outside the stations, not compared with any limit. Both models leave out the same zones, so a
value read at the edge of a zone is read at the same distance from the fold in both.

| Unit load | Shell model, MPa | Where | Solid model, MPa | Where |
|---|---|---|---|---|
| 1 kN down | 13.9 | x 82.3, y 42.6, z -1.5 | 14.8 | x 84.7, y 37.9, z -1.5 |
| 1 kN front to back | 70.8 | x 92, y 49, z -40 | 68.9 | x -91.9, y 49, z -40 |
| 1 kN along the bar | 6.72 | x -84, y -24.3, z -1.5 | 6.74 | x -84.1, y -25.4, z -1.5 |
| 1 kN·m about the crank direction | 65.4 | x 80.3, y -36.9, z 1.5 | 57.1 | x -80.1, y -36.9, z 1.5 |

By the limits written beforehand, the two models do NOT agree on stiffness. On the station stresses they agree, over 32 stations compared.
A gap that is not resolved still counts as within or outside its limit, as the plan defines it.
The plan names no base for the gap. Taken on the solid value, 2 of the station gaps counted as within would be outside the limit: pad edge left under 1 kN·m about the crank direction (10.7 %), pad edge right under 1 kN·m about the crank direction (10.1 %).
Two models of the same idealisation that agree say nothing about the part.

## Addendum: outline rounded where the pad meets the arms

The outline of the five sections has a corner at each end of the pad, so each folded edge has a crease there,
and a stress on a crease is never quoted. In this addendum the corner is a rounding. The folded edge follows
it without a crease, and its free edge at the end of the pad is read like any other place.
Plan: [rounded-outline-plan.json](rounded-outline-plan.json), SHA-256 `586bcdaa0089e1511691474d41fcdefa9033aebdac9e81d4a5139f15907fe2d6`.

6 runs, 0 failed. Largest relative residual of forces and moments: 2.96e-07 (limit 1e-06): met.
These runs and those of the five sections come from the same sources, solver and mesher, at the same mesh sizes.

**The station at the edge of the pad does not read the same metal in B and in the rounded variants.**
In B every node of a folded edge inside that strip lies within 2.5 sheet thicknesses of the crease,
so the station value comes from the web alone, and the folded edge next to the crease appears only under
"largest outside the stations". In the rounded variants the station also reads the folded edges, down to
their free edge. A higher station value there is first of all a wider reading.

| Variant | Section | Mass of the sheet, kg | Nodes at the finest size |
|---|---|---|---|
| B | open folded sheet, 3 mm, edges 40 mm deep, edges pointing away from the end tubes | 2.659 | 134,435 |
| F | as B, with the outline rounded over 15 mm either side of the end of the pad | 2.659 | 135,831 |
| G | as B, with the outline rounded over 30 mm either side of the end of the pad | 2.658 | 135,939 |

Per unit load, finest mesh. The station at the edge of the pad is given on its more stressed side.

| Unit load | Variant | Travel | Frozen rule (1 %) | Station at the edge of the pad | Where | Largest converged station | Largest outside the stations | Where |
|---|---|---|---|---|---|---|---|---|
| 1 kN down | B | 0.06369 mm | converged | 13.9 MPa †, web only | x 99.1, y 42.8, z -1.5 | 13.9 MPa at pad edge right † | 13.9 MPa † | x 82.3, y 42.6, z -1.5 |
| 1 kN down | F | 0.0634 mm | converged | 13.3 MPa † | x 97, y 48.7, z -7.5 | 13.3 MPa at pad edge right † | 13.7 MPa † | x 84.4, y 38.9, z -1.5 |
| 1 kN down | G | 0.06302 mm | converged | 12.4 MPa † | x -96, y 48.4, z -7.9 | 12.4 MPa at pad edge left † | 13.6 MPa † | x -81.8, y 42.8, z -1.5 |
| 1 kN front to back | B | 0.4587 mm | converged | 33.7 MPa †, web only | x 99.1, y 42.8, z 1.5 | 48.8 MPa at lean start right | 70.8 MPa † | x 92, y 49, z -40 |
| 1 kN front to back | F | 0.4542 mm | converged | 72.5 MPa | x 98.1, y 48.7, z -40 | 72.5 MPa at pad edge right | 72.5 MPa | x 98.1, y 48.7, z -40 |
| 1 kN front to back | G | 0.4473 mm | converged | 60.5 MPa | x 96.1, y 48.4, z -40 | 60.5 MPa at pad edge right | 60.9 MPa | x 91.3, y 48.6, z -40 |
| 1 kN along the bar | B | 0.009517 mm | converged | 5.65 MPa, web only | x -103.5, y -36.1, z 1.5 | 6.53 MPa at lean start left | 6.72 MPa † | x -84, y -24.3, z -1.5 |
| 1 kN along the bar | F | 0.009496 mm | converged | 6.87 MPa | x 98.1, y 48.7, z -40 | 6.87 MPa at pad edge right | 6.87 MPa | x 98.1, y 48.7, z -40 |
| 1 kN along the bar | G | 0.009455 mm | converged | 5.76 MPa | x 97.1, y 48.3, z -40 | 6.52 MPa at lean start left | 6.69 MPa | x -84, y -24.2, z -1.5 |
| 1 kN·m about the crank direction | B | 0.5334 mrad | converged | 38.7 MPa, web only | x -96.1, y 35.4, z 1.5 | 38.7 MPa at pad edge left | 65.4 MPa | x 80.3, y -36.9, z 1.5 |
| 1 kN·m about the crank direction | F | 0.5322 mrad | converged | 38.7 MPa | x -96, y 36.8, z 1.5 | 38.7 MPa at pad edge left | 66.5 MPa | x -81.4, y -35.1, z 1.5 |
| 1 kN·m about the crank direction | G | 0.5296 mrad | converged | 38.5 MPa | x -96, y 38.1, z 1.5 | 38.5 MPa at pad edge left | 66.7 MPa | x -81.5, y -34.8, z 1.5 |

† marks a value that depends on the reach of the zone around the fold lines, as in the section on that reach
above. The same values at each reach; the station at the edge of the pad is the larger of its sides that
converged:

| Variant | Unit load | Station at the edge of the pad at 2 / 2.5 / 3, MPa | Moves by | Largest converged station at 2 / 2.5 / 3, MPa | Moves by | Largest outside the stations at 2 / 2.5 / 3, MPa | Moves by |
|---|---|---|---|---|---|---|---|
| B | 1 kN down | 14.9 / 13.9 / 12.9 | +7.5 % / -7.0 % | 14.9 / 13.9 / 12.9 | +7.5 % / -7.0 % | 14.9 / 13.9 / 13.7 | +7.4 % / -1.6 % |
| F | 1 kN down | 13.9 / 13.3 / 12.9 | +4.7 % / -3.2 % | 13.9 / 13.3 / 12.9 | +4.7 % / -3.2 % | 14.3 / 13.7 / 13.7 | +4.3 % / 0 % |
| G | 1 kN down | 13 / 12.4 / 11.9 | +4.4 % / -4.3 % | 13 / 12.4 / 11.9 | +4.4 % / -4.3 % | 13.8 / 13.6 / 13.4 | +1.6 % / -1.5 % |
| B | 1 kN front to back | 37.6 / 33.7 / 30.2 | +11.7 % / -10.3 % | 48.8 / 48.8 / 48.8 | none | 73.1 / 70.8 / 66.6 | +3.3 % / -6.0 % |
| F | 1 kN front to back | 72.5 / 72.5 / 72.5 | none | 72.5 / 72.5 / 72.5 | none | 72.5 / 72.5 / 72.5 | none |
| G | 1 kN front to back | 60.5 / 60.5 / 60.5 | none | 60.5 / 60.5 / 60.5 | none | 60.9 / 60.9 / 60.9 | none |
| B | 1 kN along the bar | 5.65 / 5.65 / 5.63 | 0 % / -0.3 % | 6.53 / 6.53 / 6.53 | none | 6.9 / 6.72 / 6.72 | +2.6 % / 0 % |
| F | 1 kN along the bar | 6.87 / 6.87 / 6.87 | none | 6.87 / 6.87 / 6.87 | none | 6.87 / 6.87 / 6.87 | none |
| G | 1 kN along the bar | 5.76 / 5.76 / 5.76 | none | 6.52 / 6.52 / 6.52 | none | 6.69 / 6.69 / 6.69 | none |
| B | 1 kN·m about the crank direction | 38.7 / 38.7 / 38.7 | none | 38.7 / 38.7 / 38.7 | none | 65.4 / 65.4 / 64.8 | 0 % / -1.0 % |
| F | 1 kN·m about the crank direction | 38.7 / 38.7 / 38.7 | none | 38.7 / 38.7 / 38.7 | none | 66.5 / 66.5 / 66.5 | none |
| G | 1 kN·m about the crank direction | 38.5 / 38.5 / 38.5 | none | 38.5 / 38.5 / 38.5 | none | 66.7 / 66.7 / 66.7 | none |

In millimetres the zone reaches 6 / 7.5 / 9 for B, F, G.

Station by station, 33 of the 96 values of B, F, G move by more than 2 %, whether the station converged or not.

None of the 60 comparisons with a limit changes between 2 and 3 thicknesses.

Largest converged station stress under the load cases, nominal / highest load, in MPa, with the limits and
marks of the table of load cases above.

| Case | Tier | B | F | G |
|---|---|---|---|---|
| static 1g | reference | 22.1 † / 36.5 † | 21.1 † / 34.9 † | 19.8 † / 32.7 † |
| rough road down | service | 99.4 † / 164 ▲ † | 95.1 † / 157 ▲ † | 88.9 † / 147 ▲ † |
| rough road up | service | 55.2 † / 91.3 † | 52.8 † / 87.4 † | 49.4 † / 81.7 † |
| launch first gear | service | 77.3 † / 111 † | 77.4 † / 110 † | 72.6 † / 103 † |
| cornering 1g | service | 25.6 † / 42.4 † | 31.1 / 51.4 | 25.5 † / 42.2 † |
| braking 1g | service | 52 / 99.7 | 87.6 / 166 ▲ | 72.2 / 137 |
| shock 6g down | abuse | 133 † / 219 † | 127 † / 210 † | 119 † / 196 † |
| shock 4g up | abuse | 88.4 † / 146 † | 84.5 † / 140 † | 79.1 † / 131 † |
| clutch engagement first gear | abuse | 151 † / 244 † | 148 † / 241 † | 138 † / 226 † |
| kerb 3g sideways | abuse | 42.7 / 70.7 | 52.9 / 87.4 | 43.3 / 71.6 |
| fore aft 3g | abuse | 142 / 277 | 223 / 431 ▲ | 185 / 358 ▲ |
| impact 11g | retention | 500 / 983 | 743 / 1,460 | 620 / 1,218 |

## Limits

No specimen was measured. The interfaces are assumptions and photo estimates. Joints are idealised: no weld, bolt, tube or contact is modelled. Linear statics only. Nothing here establishes fit, strength, fatigue life or safety, and nothing may be manufactured from it.

The stress fields of the finest meshes stay outside Git. Their SHA-256 values are in
[results/summary.json](results/summary.json), with every number of this page.
