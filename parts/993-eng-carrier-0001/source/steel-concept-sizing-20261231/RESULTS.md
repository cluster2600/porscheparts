# Results of the sizing study of the steel concept — 31 December 2026

> [!CAUTION]
> Concept study only. No specimen of 993 115 021 53 has been measured, the interfaces are
> assumptions and photo estimates, and sheet thickness, edge depth and inside radius are
> choices of the concept. Nothing below supports fit, strength, fatigue life or manufacture.
> "Meets the screening" refers to declared screening limits on a placeholder yield, not to
> design allowables.

This page is written by [summarise.py](summarise.py) from [results/runs.json](results/runs.json),
the readings of the two mesh levels ([coarse](results/readings-coarse.json), [fine](results/readings-fine.json))
and [results/strip-check.json](results/strip-check.json).
The plan was frozen first: [plan.json](plan.json), SHA-256 `72555f1f20c3a1372b5b63fbd20926e83137e872388035fde543cf0bad57611f`.
The stresses were read after the runs, by that script and by the rules of the plan.

A candidate is named by its sheet thickness and the depth of its folded edges, in mm: 4/50 is 4 mm sheet
with edges 50 mm deep, measured from the middle of the web. The inside radius of the bends is one and a
half sheet thicknesses. Stresses are von Mises stresses in MPa. Positions are those before the bar is bent.

- † the value changed by 5 % or more from the coarse to the fine level: reported, not compared with anything.
- ‡ the value was read at a node of an element of poor quality (below 0.1).

## In short

- 18 of 18 planned runs ran. The frozen limits on the balance of forces, on the volume of the mesh and on the bent strip are all met: the balance closes within 2.96e-07, the volume of every mesh is within 0.012 % of the drawn solid, and the mean stress on the inside surface of the bent strip is 2.2 % to 2.9 % below the exact value.
- 288 of 288 station values per unit load changed by less than 5 % from the coarse to the fine level.
- At the nominal load 9 of 9 candidates meet the screening (lightest first: 3/40, 3/50, 3/60, 4/40, 4/50, 5/40, 4/60, 5/50, 5/60), 0 do not and 0 are undecided. The lightest that meets it is 3/40: 2.56 kg of sheet. Of those that meet it, 3/50, 3/60 do so with a comparison within 5 % of its limit.
- At the highest load 5 of 9 candidates meet the screening (lightest first: 4/40, 4/50, 5/40, 5/50, 5/60), 4 do not (3/40, 3/50, 3/60, 4/60) and 0 are undecided. The lightest that meets it is 4/40: 3.37 kg of sheet, against 2.56 kg for 3/40. Of those that meet it, 4/40, 4/50 do so with a comparison within 5 % of its limit.
- At the highest load the stress nearest to its limit, or furthest above it, is that of: rough road down (3/40, 3/50, 3/60, 4/40, 4/50, 4/60, 5/40, 5/50, 5/60).
- Station values of 5/40 (the thickest sheet with the edges of the reference) as a multiple of those of 3/40: 1 kN down: 0.451 to 0.627; 1 kN front to back: 0.545 to 0.597; 1 kN along the bar: 0.541 to 0.666; 1 kN·m about the crank direction: 0.455 to 0.622.
- Station values of 3/60 (the deepest edges with the sheet of the reference) as a multiple of those of 3/40: 1 kN down: 0.795 to 1.06; 1 kN front to back: 0.541 to 0.618; 1 kN along the bar: 0.526 to 0.91; 1 kN·m about the crank direction: 0.881 to 0.997.
- 3/40 repeats a run of the bend-radius study: 2 of 2 decks have the SHA-256 recorded there, and every station value per unit load is the same as in that run.
- The largest stress in the field sits in a bend in 25 of 36 pairs of candidate and unit load, 14.05 to 19.83 mm from the nearest bolt centre.
- Under the load cases the largest stress in the field is 1 to 1.4 times the largest converged station value of its case, which is what the screening compares. No verdict uses it. Of the candidates that meet the screening, 3/40, 3/50, 3/60 at the nominal load and 4/40, 4/50 at the highest load have such a value above the screening limit of its tier in at least one case.
- Where that value sits in a bend it lies next to the zone left out around a washer. A node of that zone in the same bend carries a larger stress in 0 of 72 such values in 3 mm sheet, 56 of 68 in 4 mm sheet and 61 of 63 in 5 mm sheet (within 5 mm of the value: 0, 27, 50; within 3 mm of the value: 0, 23, 46). Where none does, the value is a largest value of that bend. Where one does, the bend carries more inside the zone than the value says, most of all next to the rim that the model holds rigid around the bolt, and the value stands where the reading stops. Without the nodes on the two lines that bound a bend: 0, 54, 57.
- From a bolt centre to where the nearest bend begins there are 12.25 mm, 10.25 mm, 8.25 mm of flat web (for 3, 4, 5 mm sheet). In 5 mm sheet that is less than the 10 mm the model holds rigid around a bolt: the rigid zone reaches up to 1.75 mm into the bends, and a washer of 20 mm has no flat seat. What that does to the stresses of those candidates is not examined.
- 0 of the values read (station, region, field and load-case values) sit at a node of an element of poor quality.

## Which candidates meet the screening

A candidate meets the screening at a load level when every comparison of the plan comes out below its limit: the largest converged station value of every service case against 140 MPa and of every abuse case against 350 MPa, and the travel of the bracket in every service case against 1.5 mm.
It is undecided when nothing is above a limit but a station value that is not converged is, when no station value of a case or the travel of the bracket in a service case is converged, or when one of its runs failed.
The last column of each load level gives the comparison nearest to its limit, or furthest above it: the stress over its limit, the load case and where the value sits.

| Candidate | Sheet, mm | Edge depth, mm | Inside radius, mm | Mass of the sheet, kg | Nominal load | Nearest to its limit | Highest load | Nearest to its limit |
|---|---|---|---|---|---|---|---|---|
| 3/40 | 3 | 40 | 4.5 | 2.56 | meets | 0.915: rough road down, pad edge left, bend | does not meet | 1.51: rough road down, pad edge left, bend |
| 3/50 | 3 | 50 | 4.5 | 2.9 | meets | 0.952: rough road down, pad edge right, bend | does not meet | 1.58: rough road down, pad edge right, bend |
| 3/60 | 3 | 60 | 4.5 | 3.24 | meets | 0.966: rough road down, pad edge right, bend | does not meet | 1.6: rough road down, pad edge right, bend |
| 4/40 | 4 | 40 | 6 | 3.37 | meets | 0.583: rough road down, pad edge right, bend | meets | 0.964: rough road down, pad edge right, bend |
| 4/50 | 4 | 50 | 6 | 3.83 | meets | 0.585: rough road down, pad edge right, bend | meets | 0.967: rough road down, pad edge right, bend |
| 4/60 | 4 | 60 | 6 | 4.28 | meets | 0.614: rough road down, pad edge right, bend | does not meet | 1.02: rough road down, pad edge right, bend |
| 5/40 | 5 | 40 | 7.5 | 4.17 | meets | 0.413: rough road down, pad edge left, bend | meets | 0.683: rough road down, pad edge left, bend |
| 5/50 | 5 | 50 | 7.5 | 4.73 | meets | 0.411: rough road down, pad edge left, bend | meets | 0.68: rough road down, pad edge left, bend |
| 5/60 | 5 | 60 | 7.5 | 5.3 | meets | 0.419: rough road down, pad edge left, bend | meets | 0.694: rough road down, pad edge left, bend |

The mass is the volume of the drawn solid at 7850 kg/m³. Tubes, welds and fasteners are not in it.

- At the nominal load: meet the screening, lightest first: 3/40, 3/50, 3/60, 4/40, 4/50, 5/40, 4/60, 5/50, 5/60; do not meet it: none; undecided: none. The lightest that meets it is 3/40, 2.56 kg.
- At the highest load: meet the screening, lightest first: 4/40, 4/50, 5/40, 5/50, 5/60; do not meet it: 3/40, 3/50, 3/60, 4/60; undecided: none. The lightest that meets it is 4/40, 3.37 kg.
- Above a limit at the nominal load: nothing.
- Above a limit at the highest load: 3/40: rough road down (stress 212 against 140), launch first gear (stress 145 against 140), fore aft 3g (stress 354 against 350); 3/50: rough road down (stress 221 against 140), launch first gear (stress 150 against 140); 3/60: rough road down (stress 224 against 140), launch first gear (stress 151 against 140); 4/60: rough road down (stress 142 against 140).
- Within 5 % of a limit at the nominal load, the change allowed between the two mesh levels: 3/50: rough road down (stress 133 against 140); 3/60: rough road down (stress 135 against 140).
- Within 5 % of a limit at the highest load, the change allowed between the two mesh levels: 3/40: launch first gear (stress 145 against 140), braking 1g (stress 136 against 140), fore aft 3g (stress 354 against 350); 4/40: rough road down (stress 135 against 140); 4/50: rough road down (stress 135 against 140); 4/60: rough road down (stress 142 against 140).
- What leaves a candidate undecided: nothing.

## What ran

- 18 runs with CalculiX 2.24 on meshes from Gmsh 5.0.0; 0 failed.
- Largest relative residual of forces and moments: 2.96e-07 (limit 1e-06): met.
- Volume of the mesh before the bar is bent against the drawn solid: within 0.012 % (limit 0.2 %): met.
- Numbers are rounded once. The readings hold six figures of every stress, the summary keeps nine figures of what it derives, and this page prints from those. 2 of the stresses in the tables below sit exactly half-way between two numbers of three figures at the six figures kept, so that the last figure printed may be one off: 5/40, 1 kN along the bar, lean start right (2.885, printed as 2.88); 4/50, 1 kN·m about the crank direction, pad edge right (27.85, printed as 27.9).

| Run (candidate, level) | Size / size in the bends, mm | Nodes | Elements | Worst element quality | Elements below 0.1 | Mesh volume against the drawn solid | Balance of forces | Solver time, s |
|---|---|---|---|---|---|---|---|---|
| 3/40, coarse | 4 / 1.5 | 253,411 | 129,244 | 0.15 | 0 | 0.002 % | 3e-07 | 194 |
| 3/50, coarse | 4 / 1.5 | 266,584 | 136,033 | 0.16 | 0 | 0.002 % | 3e-07 | 221 |
| 3/60, coarse | 4 / 1.5 | 279,084 | 142,310 | 0.17 | 0 | 0.001 % | 3e-07 | 232 |
| 4/40, coarse | 4 / 2 | 200,056 | 102,747 | 0.17 | 0 | 0.002 % | 3e-07 | 153 |
| 4/50, coarse | 4 / 2 | 213,085 | 109,214 | 0.15 | 0 | 0.001 % | 3e-07 | 163 |
| 4/60, coarse | 4 / 2 | 226,004 | 115,665 | 0.16 | 0 | 0.001 % | 3e-07 | 177 |
| 5/40, coarse | 4 / 2.5 | 167,525 | 86,488 | 0.16 | 0 | 0.002 % | 3e-07 | 133 |
| 5/50, coarse | 4 / 2.5 | 180,564 | 93,077 | 0.16 | 0 | 0.002 % | 3e-07 | 162 |
| 5/60, coarse | 4 / 2.5 | 194,016 | 99,740 | 0.16 | 0 | 0.002 % | 3e-07 | 176 |
| 3/40, fine | 3 / 1 | 538,804 | 290,284 | 0.17 | 0 | 0.011 % | 3e-07 | 785 |
| 3/50, fine | 3 / 1 | 561,712 | 302,145 | 0.16 | 0 | 0.010 % | 3e-07 | 670 |
| 3/60, fine | 3 / 1 | 583,333 | 312,446 | 0.16 | 0 | 0.009 % | 3e-07 | 1132 |
| 4/40, fine | 3 / 1.333 | 430,209 | 232,514 | 0.15 | 0 | 0.012 % | 3e-07 | 563 |
| 4/50, fine | 3 / 1.333 | 451,634 | 243,080 | 0.18 | 0 | 0.010 % | 3e-07 | 595 |
| 4/60, fine | 3 / 1.333 | 475,060 | 255,248 | 0.0049 | 1 | 0.009 % | 3e-07 | 621 |
| 5/40, fine | 3 / 1.667 | 362,369 | 197,373 | 0.17 | 0 | 0.011 % | 3e-07 | 419 |
| 5/50, fine | 3 / 1.667 | 384,304 | 208,339 | 0.16 | 0 | 0.009 % | 3e-07 | 465 |
| 5/60, fine | 3 / 1.667 | 405,518 | 218,759 | 0.11 | 0 | 0.008 % | 3e-07 | 498 |

## Independent checks

Reactions and the moment the bracket must hold, from statics, against every run:

| Quantity | Statics | Runs | Largest relative gap |
|---|---|---|---|
| down load: reaction at the left mount, N | 500 | 18 | 0 |
| down load: reaction at the right mount, N | 500 | 18 | 0 |
| down load: moment the bracket must hold about the bar, N·mm | 19,000 | 18 | 0 |
| fore-aft load: moment the bracket must hold about the bar, N·mm | -3,000 | 18 | 0 |
| load along the bar: reaction at the left mount along the bar, N | -1,000 | 18 | 0 |
| couple: reaction at the left mount, N | 1,337 | 18 | 2.96e-07 |
| couple: reaction at the right mount, N | -1,337 | 18 | 2.96e-07 |

Bent strip against the exact solution for a curved bar in pure bending, for each sheet thickness with its inside radius and its two sizes in the bend.
Mean von Mises stress on the inside surface between 30 and 60 degrees of the bend, over the exact value there:

| Sheet, mm | Inside radius, mm | Size in the bend, mm | Level | Nodes | Exact inside stress over a straight beam | Mean over exact (lowest to highest node) | Outside surface, mean over exact |
|---|---|---|---|---|---|---|---|
| 3 | 4.5 | 1.5 | coarse | 2,651 | 1.2 | 0.962 (0.875 to 1.013) | 1.008 |
| 3 | 4.5 | 1 | fine | 7,018 | 1.2 | 0.976 (0.918 to 1.010) | 1.008 |
| 4 | 6 | 2 | coarse | 2,021 | 1.2 | 0.957 (0.875 to 1.006) | 1.006 |
| 4 | 6 | 1.333 | fine | 4,872 | 1.2 | 0.971 (0.894 to 1.011) | 1.004 |
| 5 | 7.5 | 2.5 | coarse | 1,414 | 1.2 | 0.973 (0.919 to 1.002) | 1.007 |
| 5 | 7.5 | 1.667 | fine | 3,299 | 1.2 | 0.978 (0.929 to 1.004) | 1.003 |

The limit of the plan is 10 % on that mean at the fine level. 3 mm sheet: met. 4 mm sheet: met. 5 mm sheet: met.

## Convergence from the coarse to the fine level

Travel of the bracket per unit load at the fine level, with its change from the coarse level (limit on the change 1 %). In mm per N, or in rad per N·mm for the couple:

| Candidate | 1 kN down | 1 kN front to back | 1 kN along the bar | 1 kN·m about the crank direction |
|---|---|---|---|---|
| 3/40 | 6.573e-05 (0.00 %) | 0.0004421 (0.06 %) | 9.742e-06 (0.06 %) | 5.177e-10 (0.30 %) |
| 3/50 | 5.823e-05 (0.01 %) | 0.0002626 (0.04 %) | 8.028e-06 (0.14 %) | 4.918e-10 (0.48 %) |
| 3/60 | 5.379e-05 (0.02 %) | 0.0001795 (0.12 %) | 7.053e-06 (0.09 %) | 4.813e-10 (0.40 %) |
| 4/40 | 4.868e-05 (0.06 %) | 0.0003156 (0.02 %) | 7.199e-06 (0.05 %) | 3.712e-10 (0.13 %) |
| 4/50 | 4.243e-05 (0.04 %) | 0.0001827 (0.02 %) | 5.908e-06 (0.06 %) | 3.456e-10 (0.16 %) |
| 4/60 | 3.843e-05 (0.01 %) | 0.0001202 (0.07 %) | 5.163e-06 (0.01 %) | 3.333e-10 (0.10 %) |
| 5/40 | 3.899e-05 (0.08 %) | 0.0002454 (0.01 %) | 5.763e-06 (0.06 %) | 2.927e-10 (0.20 %) |
| 5/50 | 3.366e-05 (0.08 %) | 0.0001408 (0.03 %) | 4.72e-06 (0.09 %) | 2.692e-10 (0.25 %) |
| 5/60 | 3.011e-05 (0.09 %) | 9.088e-05 (0.01 %) | 4.111e-06 (0.11 %) | 2.566e-10 (0.33 %) |

- Station values per unit load: 288 of 288 changed by less than 5 %.
- Values per part of a strip (flat web, bend, folded edge): 859 of 864 changed by less than 5 %. Not converged: 4/40, 1 kN front to back, lean start right, bend (19.2 MPa, changed by 5.9 %); 4/40, 1 kN along the bar, pad edge right, bend (2.85 MPa, changed by 5.3 %); 4/40, 1 kN along the bar, lean start right, bend (1.9 MPa, changed by 6.1 %); 4/60, 1 kN along the bar, pad edge right, bend (2.56 MPa, changed by 5.9 %); 5/50, 1 kN front to back, lean start left, bend (11 MPa, changed by 5.6 %). 1 of them is the station value of its strip at the fine level. 4/60, 1 kN along the bar, pad edge right: at the coarse level the largest value of the strip sat in the folded edge, 2.5 MPa, so the station value changed by 2.5 % and counts as converged. In the other strips another part holds the larger stress. The values per part are in the two files of readings; this page gives the station values.

## Load cases against the screening limits

The load cases of the study of 30 December ([loads-v2.json](../steel-concept-20261230/loads-v2.json)), combined from the stress fields of the unit loads at every node.
Each cell is the largest station value of the case that changed by less than 5 % from the coarse to the fine level. A value above its limit is in bold.

### Nominal load

| Case | Tier | Limit, MPa | 3/40 | 3/50 | 3/60 | 4/40 | 4/50 | 4/60 | 5/40 | 5/50 | 5/60 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| static 1g | reference | — | 28.5 | 29.6 | 30 | 18.1 | 18.2 | 19.1 | 12.9 | 12.8 | 13 |
| rough road down | service | 140 | 128 | 133 | 135 | 81.6 | 81.8 | 85.9 | 57.8 | 57.6 | 58.7 |
| rough road up | service | 140 | 71.2 | 74.1 | 75.1 | 45.3 | 45.5 | 47.7 | 32.1 | 32 | 32.6 |
| launch first gear | service | 140 | 101 | 105 | 105 | 64.8 | 64.8 | 67.2 | 46.2 | 45.8 | 45.9 |
| cornering 1g | service | 140 | 33.6 | 34.8 | 34.7 | 20.9 | 21.1 | 21.8 | 16.3 | 14.6 | 14.6 |
| braking 1g | service | 140 | 71.8 | 63.1 | 59.6 | 51.3 | 38.1 | 36 | 39.7 | 29.4 | 24.2 |
| shock 6g down | abuse | 350 | 171 | 178 | 180 | 109 | 109 | 115 | 77.1 | 76.7 | 78.3 |
| shock 4g up | abuse | 350 | 114 | 119 | 120 | 72.5 | 72.7 | 76.4 | 51.4 | 51.2 | 52.2 |
| clutch engagement first gear | abuse | 350 | 196 | 203 | 205 | 125 | 125 | 131 | 88.8 | 88.2 | 89.3 |
| kerb 3g sideways | abuse | 350 | 46.9 | 46.2 | 44.9 | 33.7 | 29.5 | 28.3 | 26.5 | 23 | 20.9 |
| fore aft 3g | abuse | 350 | 183 | 137 | 126 | 130 | 93.1 | 75.8 | 100 | 71.6 | 54.5 |
| impact 11g | retention | — | 609 | 430 | 372 | 432 | 303 | 227 | 332 | 233 | 173 |

### Highest load

| Case | Tier | Limit, MPa | 3/40 | 3/50 | 3/60 | 4/40 | 4/50 | 4/60 | 5/40 | 5/50 | 5/60 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| static 1g | reference | — | 47.1 | 49 | 49.7 | 30 | 30.1 | 31.6 | 21.3 | 21.2 | 21.6 |
| rough road down | service | 140 | **212** | **221** | **224** | 135 | 135 | **142** | 95.6 | 95.2 | 97.1 |
| rough road up | service | 140 | 118 | 123 | 124 | 74.9 | 75.2 | 79 | 53.1 | 52.9 | 54 |
| launch first gear | service | 140 | **145** | **150** | **151** | 92.4 | 92.3 | 96.2 | 65.7 | 65.2 | 65.8 |
| cornering 1g | service | 140 | 55.5 | 57.6 | 57.3 | 34.6 | 34.9 | 36 | 27 | 24.1 | 24.2 |
| braking 1g | service | 140 | 136 | 115 | 109 | 97.1 | 71.5 | 65.5 | 75 | 55.1 | 43.9 |
| shock 6g down | abuse | 350 | 283 | 294 | 298 | 180 | 180 | 190 | 128 | 127 | 129 |
| shock 4g up | abuse | 350 | 188 | 196 | 199 | 120 | 120 | 126 | 85 | 84.6 | 86.3 |
| clutch engagement first gear | abuse | 350 | 318 | 329 | 332 | 203 | 203 | 211 | 144 | 143 | 145 |
| kerb 3g sideways | abuse | 350 | 77.6 | 76.4 | 74.2 | 55.7 | 48.8 | 46.8 | 43.8 | 38.1 | 34.5 |
| fore aft 3g | abuse | 350 | **354** | 261 | 240 | 251 | 180 | 144 | 194 | 138 | 105 |
| impact 11g | retention | — | 1,197 | 844 | 731 | 849 | 595 | 445 | 653 | 457 | 340 |

- Cases in which a station value larger than the one in the table is not compared, because it changed by 5 % or more between the levels: none.

Travel of the bracket in mm at the nominal / the highest load (limit 1.5 mm for a service case; a value above it is in bold):

| Case | Tier | 3/40 | 3/50 | 3/60 | 4/40 | 4/50 | 4/60 | 5/40 | 5/50 | 5/60 |
|---|---|---|---|---|---|---|---|---|---|---|
| static 1g | reference | 0.105 / 0.173 | 0.0927 / 0.153 | 0.0857 / 0.142 | 0.0774 / 0.128 | 0.0675 / 0.112 | 0.0611 / 0.101 | 0.062 / 0.103 | 0.0535 / 0.0885 | 0.0479 / 0.0792 |
| rough road down | service | 0.47 / 0.778 | 0.417 / 0.69 | 0.386 / 0.638 | 0.348 / 0.576 | 0.304 / 0.502 | 0.275 / 0.455 | 0.279 / 0.461 | 0.241 / 0.398 | 0.216 / 0.356 |
| rough road up | service | 0.261 / 0.432 | 0.232 / 0.383 | 0.214 / 0.354 | 0.194 / 0.32 | 0.169 / 0.279 | 0.153 / 0.253 | 0.155 / 0.256 | 0.134 / 0.221 | 0.12 / 0.198 |
| launch first gear | service | 0.29 / 0.449 | 0.257 / 0.398 | 0.237 / 0.368 | 0.214 / 0.332 | 0.187 / 0.289 | 0.169 / 0.262 | 0.172 / 0.266 | 0.148 / 0.23 | 0.133 / 0.205 |
| cornering 1g | service | 0.131 / 0.217 | 0.108 / 0.179 | 0.0964 / 0.159 | 0.0961 / 0.159 | 0.0778 / 0.129 | 0.068 / 0.112 | 0.0763 / 0.126 | 0.0613 / 0.101 | 0.053 / 0.0876 |
| braking 1g | service | 0.431 / 0.838 | 0.269 / 0.517 | 0.196 / 0.372 | 0.307 / 0.597 | 0.186 / 0.358 | 0.131 / 0.249 | 0.239 / 0.464 | 0.144 / 0.276 | 0.0994 / 0.188 |
| shock 6g down | abuse | 0.627 / 1.04 | 0.556 / 0.92 | 0.514 / 0.851 | 0.464 / 0.768 | 0.405 / 0.67 | 0.367 / 0.607 | 0.372 / 0.615 | 0.321 / 0.531 | 0.287 / 0.475 |
| shock 4g up | abuse | 0.418 / 0.692 | 0.371 / 0.613 | 0.343 / 0.567 | 0.31 / 0.512 | 0.27 / 0.446 | 0.245 / 0.404 | 0.248 / 0.41 | 0.214 / 0.354 | 0.192 / 0.317 |
| clutch engagement first gear | abuse | 0.637 / 0.986 | 0.565 / 0.874 | 0.522 / 0.808 | 0.472 / 0.73 | 0.411 / 0.636 | 0.372 / 0.576 | 0.378 / 0.584 | 0.326 / 0.505 | 0.292 / 0.452 |
| kerb 3g sideways | abuse | 0.252 / 0.417 | 0.179 / 0.297 | 0.145 / 0.239 | 0.183 / 0.303 | 0.129 / 0.213 | 0.102 / 0.168 | 0.145 / 0.239 | 0.101 / 0.167 | 0.0789 / 0.131 |
| fore aft 3g | abuse | 1.25 / 2.45 | 0.75 / 1.47 | 0.52 / 1.02 | 0.892 / 1.75 | 0.521 / 1.02 | 0.348 / 0.679 | 0.693 / 1.36 | 0.401 / 0.785 | 0.262 / 0.512 |
| impact 11g | retention | 4.55 / 8.95 | 2.71 / 5.32 | 1.85 / 3.64 | 3.25 / 6.39 | 1.89 / 3.7 | 1.24 / 2.44 | 2.53 / 4.97 | 1.45 / 2.85 | 0.939 / 1.84 |

## Thickness and depth

Station value per unit load at the fine level and, in brackets, its ratio to that of 3/40. A ratio is given when both values are converged. Reported; no threshold is set on these ratios.

### 1 kN down

| Station | 3/40 | 3/50 | 3/60 | 4/40 | 4/50 | 4/60 | 5/40 | 5/50 | 5/60 |
|---|---|---|---|---|---|---|---|---|---|
| pad edge left | 17.9 (1) | 18.3 (1.02) | 18.6 (1.04) | 11.3 (0.63) | 11.4 (0.637) | 11.8 (0.657) | 8.08 (0.451) | 8.05 (0.449) | 8.21 (0.458) |
| pad edge right | 17.8 (1) | 18.6 (1.05) | 18.9 (1.06) | 11.4 (0.64) | 11.4 (0.642) | 12 (0.674) | 8.05 (0.451) | 8.01 (0.449) | 8.07 (0.453) |
| lean start left | 14.6 (1) | 14.9 (1.02) | 15.4 (1.05) | 9.72 (0.664) | 9.65 (0.659) | 9.61 (0.656) | 7.46 (0.509) | 6.76 (0.462) | 6.86 (0.469) |
| lean start right | 14.7 (1) | 15 (1.02) | 15.5 (1.06) | 9.54 (0.65) | 9.44 (0.643) | 9.82 (0.67) | 7.46 (0.508) | 6.79 (0.463) | 6.84 (0.466) |
| arm mid left | 9.54 (1) | 8.33 (0.873) | 7.58 (0.795) | 7.12 (0.746) | 6.12 (0.641) | 5.46 (0.572) | 5.73 (0.601) | 4.9 (0.513) | 4.31 (0.452) |
| arm mid right | 9.54 (1) | 8.32 (0.872) | 7.59 (0.796) | 7.12 (0.747) | 6.11 (0.641) | 5.45 (0.571) | 5.73 (0.601) | 4.89 (0.513) | 4.31 (0.452) |
| arm outer left | 5.57 (1) | 5.42 (0.973) | 5.31 (0.953) | 4.23 (0.76) | 4.09 (0.734) | 3.99 (0.717) | 3.49 (0.627) | 3.33 (0.597) | 3.23 (0.579) |
| arm outer right | 5.58 (1) | 5.42 (0.97) | 5.32 (0.953) | 4.23 (0.758) | 4.09 (0.732) | 3.99 (0.715) | 3.48 (0.623) | 3.3 (0.592) | 3.21 (0.575) |

### 1 kN front to back

| Station | 3/40 | 3/50 | 3/60 | 4/40 | 4/50 | 4/60 | 5/40 | 5/50 | 5/60 |
|---|---|---|---|---|---|---|---|---|---|
| pad edge left | 59.4 (1) | 41.9 (0.705) | 36 (0.606) | 42.2 (0.71) | 29.6 (0.498) | 22.1 (0.372) | 32.4 (0.546) | 22.7 (0.382) | 16.9 (0.285) |
| pad edge right | 59.5 (1) | 41.9 (0.705) | 36.3 (0.611) | 42.2 (0.709) | 29.5 (0.497) | 22.1 (0.372) | 32.4 (0.545) | 22.7 (0.382) | 16.9 (0.284) |
| lean start left | 45.4 (1) | 31.9 (0.703) | 28 (0.618) | 33.3 (0.733) | 22.7 (0.501) | 17 (0.374) | 26.5 (0.584) | 17.8 (0.393) | 13.2 (0.29) |
| lean start right | 45.5 (1) | 31.8 (0.699) | 28 (0.615) | 33.3 (0.732) | 22.7 (0.5) | 17 (0.373) | 26.5 (0.583) | 17.8 (0.392) | 13.2 (0.29) |
| arm mid left | 26.4 (1) | 18.6 (0.703) | 14.3 (0.541) | 19.6 (0.743) | 13.4 (0.509) | 10.1 (0.382) | 15.7 (0.594) | 10.6 (0.401) | 7.88 (0.298) |
| arm mid right | 26.5 (1) | 18.5 (0.699) | 14.3 (0.542) | 19.6 (0.74) | 13.4 (0.507) | 10.1 (0.381) | 15.7 (0.592) | 10.6 (0.4) | 7.87 (0.297) |
| arm outer left | 12.1 (1) | 8.45 (0.698) | 6.66 (0.55) | 9.03 (0.746) | 6.12 (0.505) | 4.65 (0.384) | 7.22 (0.597) | 4.83 (0.399) | 3.59 (0.297) |
| arm outer right | 12.1 (1) | 8.46 (0.699) | 6.68 (0.551) | 9.04 (0.747) | 6.11 (0.505) | 4.64 (0.383) | 7.22 (0.597) | 4.83 (0.399) | 3.59 (0.296) |

### 1 kN along the bar

| Station | 3/40 | 3/50 | 3/60 | 4/40 | 4/50 | 4/60 | 5/40 | 5/50 | 5/60 |
|---|---|---|---|---|---|---|---|---|---|
| pad edge left | 5.4 (1) | 5.1 (0.945) | 4.92 (0.91) | 3.79 (0.703) | 3.56 (0.659) | 3.43 (0.634) | 2.98 (0.552) | 2.77 (0.513) | 2.64 (0.49) |
| pad edge right | 6.05 (1) | 4.32 (0.715) | 3.9 (0.645) | 4.49 (0.742) | 3.29 (0.544) | 2.56 (0.423) | 3.55 (0.587) | 2.63 (0.435) | 2.02 (0.334) |
| lean start left | 6.64 (1) | 6.05 (0.911) | 5.67 (0.854) | 4.67 (0.703) | 4.21 (0.633) | 3.92 (0.59) | 3.6 (0.541) | 3.22 (0.484) | 2.98 (0.449) |
| lean start right | 4.64 (1) | 3.27 (0.704) | 2.78 (0.599) | 3.55 (0.766) | 2.54 (0.547) | 1.91 (0.412) | 2.88 (0.622) | 2.08 (0.449) | 1.58 (0.341) |
| arm mid left | 4.98 (1) | 4.51 (0.906) | 4.18 (0.839) | 3.86 (0.774) | 3.46 (0.694) | 3.18 (0.638) | 3.2 (0.642) | 2.84 (0.571) | 2.6 (0.522) |
| arm mid right | 2.6 (1) | 1.82 (0.701) | 1.37 (0.526) | 2.05 (0.786) | 1.45 (0.559) | 1.1 (0.421) | 1.69 (0.648) | 1.21 (0.464) | 0.918 (0.353) |
| arm outer left | 5.51 (1) | 5.01 (0.91) | 4.63 (0.84) | 4.31 (0.782) | 3.88 (0.704) | 3.56 (0.646) | 3.6 (0.653) | 3.22 (0.584) | 2.94 (0.533) |
| arm outer right | 1.17 (1) | 0.805 (0.688) | 0.618 (0.528) | 0.939 (0.803) | 0.654 (0.559) | 0.491 (0.419) | 0.78 (0.666) | 0.549 (0.469) | 0.414 (0.353) |

### 1 kN·m about the crank direction

| Station | 3/40 | 3/50 | 3/60 | 4/40 | 4/50 | 4/60 | 5/40 | 5/50 | 5/60 |
|---|---|---|---|---|---|---|---|---|---|
| pad edge left | 43.6 (1) | 43.6 (1) | 43.5 (0.996) | 27.8 (0.637) | 28.1 (0.644) | 27.8 (0.637) | 19.8 (0.455) | 19.6 (0.45) | 19.8 (0.455) |
| pad edge right | 43.4 (1) | 43.5 (1) | 43.3 (0.997) | 27.7 (0.638) | 27.9 (0.641) | 28 (0.646) | 19.9 (0.459) | 19.6 (0.451) | 19.6 (0.452) |
| lean start left | 36.3 (1) | 35.8 (0.986) | 35.3 (0.973) | 25.6 (0.704) | 23.7 (0.654) | 23 (0.633) | 20 (0.55) | 18.1 (0.499) | 17.1 (0.472) |
| lean start right | 36.4 (1) | 35.7 (0.982) | 35.6 (0.978) | 25.6 (0.703) | 23.6 (0.647) | 23.3 (0.641) | 20 (0.549) | 18.2 (0.499) | 17.2 (0.472) |
| arm mid left | 26.6 (1) | 24.6 (0.923) | 23.5 (0.881) | 19.5 (0.731) | 17.5 (0.659) | 16.5 (0.618) | 15.5 (0.583) | 13.8 (0.519) | 12.8 (0.481) |
| arm mid right | 26.6 (1) | 24.5 (0.921) | 23.5 (0.881) | 19.5 (0.731) | 17.5 (0.658) | 16.4 (0.617) | 15.5 (0.583) | 13.8 (0.519) | 12.8 (0.481) |
| arm outer left | 15 (1) | 14.5 (0.968) | 14.4 (0.957) | 11.3 (0.753) | 10.9 (0.724) | 10.7 (0.709) | 9.35 (0.622) | 8.95 (0.595) | 8.72 (0.58) |
| arm outer right | 15 (1) | 14.5 (0.966) | 14.4 (0.96) | 11.3 (0.751) | 10.9 (0.724) | 10.6 (0.707) | 9.32 (0.62) | 8.87 (0.59) | 8.68 (0.577) |

Where the station value sits (flat web / bend / folded edge), counted over the eight stations:

| Unit load | 3/40 | 3/50 | 3/60 | 4/40 | 4/50 | 4/60 | 5/40 | 5/50 | 5/60 |
|---|---|---|---|---|---|---|---|---|---|
| 1 kN down | 2 / 6 / 0 | 2 / 6 / 0 | 2 / 6 / 0 | 2 / 6 / 0 | 2 / 6 / 0 | 2 / 6 / 0 | 0 / 8 / 0 | 0 / 8 / 0 | 0 / 8 / 0 |
| 1 kN front to back | 0 / 0 / 8 | 0 / 0 / 8 | 0 / 4 / 4 | 0 / 0 / 8 | 0 / 0 / 8 | 0 / 0 / 8 | 0 / 0 / 8 | 0 / 0 / 8 | 0 / 0 / 8 |
| 1 kN along the bar | 3 / 1 / 4 | 3 / 1 / 4 | 3 / 3 / 2 | 3 / 1 / 4 | 3 / 1 / 4 | 3 / 2 / 3 | 3 / 1 / 4 | 3 / 1 / 4 | 3 / 1 / 4 |
| 1 kN·m about the crank direction | 0 / 8 / 0 | 0 / 8 / 0 | 0 / 8 / 0 | 1 / 7 / 0 | 2 / 6 / 0 | 1 / 7 / 0 | 0 / 8 / 0 | 0 / 8 / 0 | 0 / 8 / 0 |

Travel of the bracket per unit load as a multiple of that of 3/40:

| Unit load | 3/40 | 3/50 | 3/60 | 4/40 | 4/50 | 4/60 | 5/40 | 5/50 | 5/60 |
|---|---|---|---|---|---|---|---|---|---|
| 1 kN down | 1 | 0.886 | 0.818 | 0.741 | 0.645 | 0.585 | 0.593 | 0.512 | 0.458 |
| 1 kN front to back | 1 | 0.594 | 0.406 | 0.714 | 0.413 | 0.272 | 0.555 | 0.318 | 0.206 |
| 1 kN along the bar | 1 | 0.824 | 0.724 | 0.739 | 0.606 | 0.53 | 0.592 | 0.484 | 0.422 |
| 1 kN·m about the crank direction | 1 | 0.95 | 0.93 | 0.717 | 0.668 | 0.644 | 0.565 | 0.52 | 0.496 |

## The reference candidate against the bend-radius study

3/40 is built with the settings of the run G_round30_r4p5 of the [bend-radius study](../steel-concept-bend-radius-20261231/README.md), by this study's run script.

- Coarse level: the deck has the SHA-256 recorded for that run. Largest difference of a station value per unit load: 0.00 %; of the travel of the bracket: 0.00 %.
- Fine level: the deck has the SHA-256 recorded for that run. Largest difference of a station value per unit load: 0.00 %; of the travel of the bracket: 0.00 %.

## Largest stress in the field

The largest von Mises stress per unit load at any node that is not left out, at the fine level, with its change from the coarse level. Reported, not compared with a limit.
The bracket is rigid within 10 mm of each bolt centre. Nodes within 16 mm, 18 mm, 20 mm of a bolt centre (for 3, 4, 5 mm sheet) are left out, but only down to one sheet thickness below the middle of the web.
From a bolt centre to where the nearest bend begins there are 12.25 mm, 10.25 mm, 8.25 mm of flat web (for 3, 4, 5 mm sheet). In 5 mm sheet that is less than the 10 mm the model holds rigid around a bolt: the rigid zone reaches up to 1.75 mm into the bends, and a washer of 20 mm has no flat seat. The plan did not look at this. It was found after the runs, and what it does to the stresses of those candidates is not examined ([README.md](README.md), "Departures and additions").
The zone left out around a washer is wider than that flat web: it reaches 3.75 mm, 7.75 mm, 11.75 mm past the start of the nearest bend (for 3, 4, 5 mm sheet), and in 5 mm sheet 1.75 mm past the outline. The nodes of a bend inside it are left out down to one sheet thickness below the middle of the web, and are read below that.

| Candidate | Unit load | MPa | Change from the coarse level | Where | From the nearest bolt centre, mm | Below the middle of the web, mm |
|---|---|---|---|---|---|---|
| 3/40 | 1 kN down | 21.7 | 1.2 % | upper bend, inside surface, 49.6° from the web, 77.26 mm from the middle of the bar | 17.34 | 3.08 |
| 3/40 | 1 kN front to back | 60.9 | 0.8 % | upper bend, inside surface, 50.1° from the web, 81.75 mm from the middle of the bar | 19.67 | 3.11 |
| 3/40 | 1 kN along the bar | 6.96 | 0.4 % | upper bend, inside surface, 60.8° from the web, 78.25 mm from the middle of the bar | 18.22 | 3.81 |
| 3/40 | 1 kN·m about the crank direction | 84 | 3.1 % | upper bend, inside surface, 68.1° from the web, 71.97 mm from the middle of the bar | 16.57 | 4.33 |
| 3/50 | 1 kN down | 22.3 | 0.3 % | upper bend, inside surface, 50° from the web, 80.75 mm from the middle of the bar | 19.08 | 3.11 |
| 3/50 | 1 kN front to back | 51.5 | 0.4 % | upper bend, inside surface, 50° from the web, 80.75 mm from the middle of the bar | 19.08 | 3.11 |
| 3/50 | 1 kN along the bar | 6.5 | 3.2 % | web, inner face, 22.4 mm inside the lower outline, 84.04 mm from the middle of the bar | 16.61 | 1.5 |
| 3/50 | 1 kN·m about the crank direction | 93 | 1.6 % | upper bend, inside surface, 68.9° from the web, 70.99 mm from the middle of the bar | 16.49 | 4.38 |
| 3/60 | 1 kN down | 22.5 | 2.4 % | upper bend, inside surface, 49.8° from the web, 80.26 mm from the middle of the bar | 18.8 | 3.09 |
| 3/60 | 1 kN front to back | 45.4 | 1.1 % | upper bend, inside surface, 55.3° from the web, 80.51 mm from the middle of the bar | 19.16 | 3.44 |
| 3/60 | 1 kN along the bar | 6.42 | 1.1 % | web, inner face, 19.99 mm inside the lower outline, 84.48 mm from the middle of the bar | 16.58 | 1.5 |
| 3/60 | 1 kN·m about the crank direction | 96.8 | 0.4 % | upper bend, inside surface, 64.3° from the web, 70.86 mm from the middle of the bar | 16.34 | 4.05 |
| 4/40 | 1 kN down | 13.9 | 0.2 % | upper bend, inside surface, 49.6° from the web, 77.68 mm from the middle of the bar | 16.76 | 4.11 |
| 4/40 | 1 kN front to back | 42.2 | 0.0 % | upper folded edge, inner face, at its free edge, 94.32 mm from the middle of the bar | 29.17 | 40 |
| 4/40 | 1 kN along the bar | 4.67 | 0.2 % | web, outer face, 41.21 mm inside the lower outline, 130.16 mm from the middle of the bar | 67.23 | -2 |
| 4/40 | 1 kN·m about the crank direction | 48.2 | 0.2 % | upper bend, inside surface, 69° from the web, 71.28 mm from the middle of the bar | 15.92 | 5.85 |
| 4/50 | 1 kN down | 14 | 1.6 % | upper bend, inside surface, 49.7° from the web, 79.67 mm from the middle of the bar | 17.77 | 4.12 |
| 4/50 | 1 kN front to back | 31.3 | 1.7 % | upper bend, inside surface, 55.4° from the web, 82.67 mm from the middle of the bar | 19.83 | 4.59 |
| 4/50 | 1 kN along the bar | 4.29 | 0.3 % | web, inner face, 19.76 mm inside the lower outline, 85.99 mm from the middle of the bar | 18.07 | 2 |
| 4/50 | 1 kN·m about the crank direction | 54.3 | 0.3 % | upper bend, inside surface, 61.5° from the web, 72.4 mm from the middle of the bar | 15.74 | 5.14 |
| 4/60 | 1 kN down | 14 | 1.4 % | upper bend, inside surface, 38.8° from the web, 81.66 mm from the middle of the bar | 18.29 | 3.32 |
| 4/60 | 1 kN front to back | 27 | 1.7 % | upper bend, inside surface, 55.2° from the web, 80 mm from the middle of the bar | 18.24 | 4.58 |
| 4/60 | 1 kN along the bar | 4.15 | 0.6 % | web, inner face, 19.76 mm inside the lower outline, 85.99 mm from the middle of the bar | 18.07 | 2 |
| 4/60 | 1 kN·m about the crank direction | 59.2 | 1.0 % | upper bend, inside surface, 68.9° from the web, 68.03 mm from the middle of the bar | 15.94 | 5.84 |
| 5/40 | 1 kN down | 10.5 | 2.8 % | upper bend, inside surface, 49.7° from the web, 75.41 mm from the middle of the bar | 15.05 | 5.15 |
| 5/40 | 1 kN front to back | 32.4 | 0.1 % | upper folded edge, inner face, at its free edge, 95.75 mm from the middle of the bar | 30.1 | 40 |
| 5/40 | 1 kN along the bar | 3.61 | 0.1 % | web, outer face, 12.25 mm inside the upper outline, 325.24 mm from the middle of the bar | 256.13 | -2.5 |
| 5/40 | 1 kN·m about the crank direction | 33.4 | 0.2 % | upper bend, inside surface, 50.6° from the web, 70 mm from the middle of the bar | 14.05 | 5.24 |
| 5/50 | 1 kN down | 10 | 2.4 % | upper bend, inside surface, 49.7° from the web, 77.06 mm from the middle of the bar | 15.73 | 5.15 |
| 5/50 | 1 kN front to back | 22.7 | 0.1 % | upper folded edge, inner face, at its free edge, 92.89 mm from the middle of the bar | 27.73 | 50 |
| 5/50 | 1 kN along the bar | 3.23 | 0.0 % | web, outer face, 10.58 mm inside the upper outline, 327 mm from the middle of the bar | 257.78 | -2.5 |
| 5/50 | 1 kN·m about the crank direction | 36.7 | 2.4 % | upper bend, inside surface, 61.9° from the web, 70 mm from the middle of the bar | 14.87 | 6.46 |
| 5/60 | 1 kN down | 9.77 | 2.0 % | upper bend, inside surface, 49.6° from the web, 77.92 mm from the middle of the bar | 16.13 | 5.14 |
| 5/60 | 1 kN front to back | 18.2 | 2.6 % | upper bend, inside surface, 55° from the web, 80.86 mm from the middle of the bar | 18.1 | 5.7 |
| 5/60 | 1 kN along the bar | 2.98 | 0.2 % | web, outer face, 40.71 mm inside the lower outline, 131.49 mm from the middle of the bar | 68.32 | -2.5 |
| 5/60 | 1 kN·m about the crank direction | 39.9 | 2.0 % | upper bend, inside surface, 63.9° from the web, 68.61 mm from the middle of the bar | 15.03 | 6.7 |

### Under the load cases

The same value under every load case, at the fine level, for the combination of signs that gives the largest value. In brackets: that value over the largest converged station value of the same case, which is what the screening compares.
The plan reports the largest stress in the field per unit load and compares it with nothing. The two tables below were added after the results had been read ([README.md](README.md), "Departures and additions"). No verdict uses them.

#### Field at the nominal load

| Case | Tier | Limit of the tier for a station value, MPa | 3/40 | 3/50 | 3/60 | 4/40 | 4/50 | 4/60 | 5/40 | 5/50 | 5/60 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| static 1g | reference | — | 34.5 (1.21) | 35.4 (1.19) | 35.7 (1.19) | 22.2 (1.22) | 22.2 (1.22) | 22.2 (1.16) | 16.7 (1.3) | 15.9 (1.24) | 15.5 (1.19) |
| rough road down | service | 140 | 155 (1.21) | 159 (1.19) | 161 (1.19) | 99.7 (1.22) | 99.8 (1.22) | 100 (1.16) | 75 (1.3) | 71.5 (1.24) | 69.9 (1.19) |
| rough road up | service | 140 | 86.2 (1.21) | 88.4 (1.19) | 89.4 (1.19) | 55.4 (1.22) | 55.5 (1.22) | 55.5 (1.16) | 41.7 (1.3) | 39.7 (1.24) | 38.8 (1.19) |
| launch first gear | service | 140 | 134 (1.32) | 136 (1.3) | 141 (1.33) | 83.8 (1.29) | 84.1 (1.3) | 86 (1.28) | 62.8 (1.36) | 60.8 (1.33) | 60.1 (1.31) |
| cornering 1g | service | 140 | 44.3 (1.32) | 43.9 (1.26) | 43.6 (1.26) | 27.9 (1.33) | 27.4 (1.3) | 27.1 (1.24) | 20.7 † (1.27) | 19.6 (1.34) | 18.7 (1.27) |
| braking 1g | service | 140 | 88 (1.23) | 81.2 (1.29) | 75.8 (1.27) | 55.4 (1.08) | 49 (1.29) | 45.6 (1.27) | 40.1 (1.01) | 33.9 (1.15) | 31 (1.28) |
| shock 6g down | abuse | 350 | 207 (1.21) | 212 (1.19) | 214 (1.19) | 133 (1.22) | 133 (1.22) | 133 (1.16) | 100 (1.3) | 95.4 (1.24) | 93.2 (1.19) |
| shock 4g up | abuse | 350 | 138 (1.21) | 141 (1.19) | 143 (1.19) | 88.6 (1.22) | 88.7 (1.22) | 88.9 (1.16) | 66.7 (1.3) | 63.6 (1.24) | 62.1 (1.19) |
| clutch engagement first gear | abuse | 350 | 247 (1.26) | 252 (1.24) | 256 (1.25) | 157 (1.26) | 157 (1.26) | 157 (1.2) | 118 (1.33) | 113 (1.28) | 111 (1.24) |
| kerb 3g sideways | abuse | 350 | 65.6 (1.4) | 62.9 (1.36) | 61.6 (1.37) | 40.5 (1.2) | 38.5 (1.3) | 38.1 (1.35) | 29.3 (1.11) | 27.2 (1.18) | 25.8 (1.23) |
| fore aft 3g | abuse | 350 | 200 (1.1) | 176 (1.29) | 159 (1.26) | 130 (1) | 106 (1.14) | 95.2 (1.26) | 100 (1) | 72.3 (1.01) | 64.3 (1.18) |
| impact 11g | retention | — | 624 (1.02) | 527 (1.23) | 465 (1.25) | 433 (1) | 320 (1.06) | 276 (1.22) | 332 (1) | 233 (1) | 187 (1.08) |

#### Field at the highest load

| Case | Tier | Limit of the tier for a station value, MPa | 3/40 | 3/50 | 3/60 | 4/40 | 4/50 | 4/60 | 5/40 | 5/50 | 5/60 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| static 1g | reference | — | 57 (1.21) | 58.5 (1.19) | 59.1 (1.19) | 36.6 (1.22) | 36.7 (1.22) | 36.7 (1.16) | 27.6 (1.3) | 26.3 (1.24) | 25.7 (1.19) |
| rough road down | service | 140 | 257 (1.21) | 263 (1.19) | 266 (1.19) | 165 (1.22) | 165 (1.22) | 165 (1.16) | 124 (1.3) | 118 (1.24) | 116 (1.19) |
| rough road up | service | 140 | 143 (1.21) | 146 (1.19) | 148 (1.19) | 91.6 (1.22) | 91.7 (1.22) | 91.9 (1.16) | 68.9 (1.3) | 65.7 (1.24) | 64.2 (1.19) |
| launch first gear | service | 140 | 185 (1.28) | 189 (1.26) | 193 (1.28) | 117 (1.27) | 117 (1.27) | 118 (1.23) | 88.1 (1.34) | 84.6 (1.3) | 83 (1.26) |
| cornering 1g | service | 140 | 73.3 (1.32) | 72.7 (1.26) | 72.1 (1.26) | 46.2 (1.33) | 45.3 (1.3) | 44.8 (1.24) | 34.2 † (1.27) | 32.4 (1.34) | 30.9 (1.27) |
| braking 1g | service | 140 | 163 (1.2) | 149 (1.29) | 138 (1.27) | 103 (1.06) | 89.7 (1.26) | 83.1 (1.27) | 75.7 (1.01) | 62 (1.12) | 56.3 (1.28) |
| shock 6g down | abuse | 350 | 342 (1.21) | 351 (1.19) | 355 (1.19) | 220 (1.22) | 220 (1.22) | 220 (1.16) | 165 (1.3) | 158 (1.24) | 154 (1.19) |
| shock 4g up | abuse | 350 | 228 (1.21) | 234 (1.19) | 236 (1.19) | 147 (1.22) | 147 (1.22) | 147 (1.16) | 110 (1.3) | 105 (1.24) | 103 (1.19) |
| clutch engagement first gear | abuse | 350 | 408 (1.28) | 416 (1.26) | 424 (1.28) | 258 (1.27) | 257 (1.27) | 260 (1.23) | 194 (1.34) | 186 (1.3) | 183 (1.26) |
| kerb 3g sideways | abuse | 350 | 109 (1.4) | 104 (1.36) | 102 (1.37) | 66.9 (1.2) | 63.6 (1.3) | 63.1 (1.35) | 48.5 (1.11) | 45.1 (1.18) | 42.6 (1.23) |
| fore aft 3g | abuse | 350 | 384 (1.09) | 336 (1.29) | 303 (1.26) | 252 (1) | 203 (1.13) | 181 (1.25) | 194 (1) | 139 (1.01) | 122 (1.16) |
| impact 11g | retention | — | 1,225 (1.02) | 1,036 (1.23) | 913 (1.25) | 850 (1) | 629 (1.06) | 543 (1.22) | 653 (1) | 458 (1) | 366 (1.08) |

- Over the largest converged station value of its case: 1 to 1.4 times, in 214 converged values.
- 203 of 216 values sit in a bend (203 of them in the upper one), 14.57 to 19.83 mm from the nearest bolt centre and 0.11 to 3.67 mm from the zone left out around a washer; 13 sit in a folded edge and 0 in the flat web.
- Larger than the screening limit of its tier at the nominal load: 3/40: rough road down (155 against 140); 3/50: rough road down (159 against 140); 3/60: rough road down (161 against 140), launch first gear (141 against 140).
- Larger than the screening limit of its tier at the highest load: 3/40: rough road down (257 against 140), rough road up (143 against 140), launch first gear (185 against 140), braking 1g (163 against 140), clutch engagement first gear (408 against 350), fore aft 3g (384 against 350); 3/50: rough road down (263 against 140), rough road up (146 against 140), launch first gear (189 against 140), braking 1g (149 against 140), shock 6g down (351 against 350), clutch engagement first gear (416 against 350); 3/60: rough road down (266 against 140), rough road up (148 against 140), launch first gear (193 against 140), shock 6g down (355 against 350), clutch engagement first gear (424 against 350); 4/40: rough road down (165 against 140); 4/50: rough road down (165 against 140); 4/60: rough road down (165 against 140).
- Of these, in a case whose largest converged station value is below that limit at the nominal load: 3/40: rough road down; 3/50: rough road down; 3/60: rough road down, launch first gear.
- Of these, in a case whose largest converged station value is below that limit at the highest load: 3/40: rough road up, braking 1g, clutch engagement first gear; 3/50: rough road up, braking 1g, shock 6g down, clutch engagement first gear; 3/60: rough road up, shock 6g down, clutch engagement first gear; 4/40: rough road down; 4/50: rough road down.
- Values that changed by 5 % or more between the levels, compared with nothing: 5/40, cornering 1g, nominal load (20.7 MPa, changed by 5.4 %); 5/40, cornering 1g, highest load (34.2 MPa, changed by 5.4 %).

#### Against the zone left out around a washer

A value of the two tables that sits in a bend lies next to the zone left out around a washer, beside that zone or under it: inside its radius around a bolt centre and deeper than one sheet thickness below the middle of the web.
After the independent review of the study the stress fields of the fine level were opened once more for these values ([README.md](README.md), "Departures and additions"): does a node of the zone carry a larger stress in the same load case, within 3 mm or 5 mm of the node of the value, or anywhere in the parts of the same bend that the zone covers, at every bolt the bend passes? No stress inside the zone is written down, and no verdict uses the answer.
Where no node of the zone in the same bend does, the value is a largest value of that bend. Where one does, the bend carries more inside the zone than the value says, and the value stands where the reading stops. The look within 3 mm or 5 mm shows only part of that: it can answer no where a node further along the bend carries more. As in the readings, the nodes on the two lines that bound a bend belong to the bend; the last column leaves them out.

| Candidate | Values in a bend | Of them under the zone | From the zone, mm | A larger stress in the zone within 3 mm | A larger stress in the zone within 5 mm | A larger stress in the zone, in the same bend | The same, without the nodes on the two lines |
|---|---|---|---|---|---|---|---|
| 3/40 | 24 of 24 | 0 | 1.34 to 3.67 | 0 | 0 | 0 | 0 |
| 3/50 | 24 of 24 | 0 | 0.77 to 3.08 | 0 | 0 | 0 | 0 |
| 3/60 | 24 of 24 | 0 | 1.05 to 3.19 | 0 | 0 | 0 | 0 |
| 4/40 | 20 of 24 | 18 | 0.11 to 1.16 | 13 | 16 | 20 | 18 |
| 4/50 | 24 of 24 | 20 | 0.12 to 1.92 | 0 | 0 | 18 | 18 |
| 4/60 | 24 of 24 | 6 | 0.12 to 1.06 | 10 | 11 | 18 | 18 |
| 5/40 | 18 of 24 | 18 | 0.15 to 0.15 | 18 | 18 | 18 | 18 |
| 5/50 | 21 of 24 | 21 | 0.14 to 0.15 | 14 | 16 | 21 | 19 |
| 5/60 | 24 of 24 | 24 | 0.14 to 0.72 | 14 | 16 | 22 | 20 |

- Of the values in a bend, 42 have no node of the zone within 3 mm, so that the look within 3 mm says nothing about them; every one has nodes of the zone within 5 mm; every one has nodes of the zone in the same bend.
- In 40 of the values in a bend no node of the zone within 5 mm carries a larger stress, and one further along the same bend does: 4 in 4/40, 18 in 4/50, 7 in 4/60, 5 in 5/50, 6 in 5/60.
- Where a node of the zone in the same bend carries more, the node of the zone that carries the most lies on the line where the bend leaves the web in 117 of 117 values, 0.19 to 0.69 mm from the rim of the zone that the model holds rigid around the bolt, outside it. What the bend carries there depends on how the bolted joint is idealised.
- Of the values that do not sit in a bend, none has a node of the zone within 5 mm: the look says nothing about them.

## What this does not show

No specimen was measured. The interfaces are assumptions and photo estimates. Sheet thickness, edge depth and inside radius are choices of the concept. A bend is modelled as drawn: no thinning, no residual stress and no work hardening from the bending; how a deeper edge would be formed along a rounded outline is not examined. A deeper or thinner edge is more slender: buckling is not examined. Joints are idealised: no weld, bolt, tube or contact is modelled. Linear statics only. Convergence is judged between two mesh levels. One support and the study values of the interfaces only. The screening limits are declared values on a placeholder yield, and the fatigue screening value of the criteria file is not applied. Nothing here establishes fit, strength, fatigue life or safety, and nothing may be manufactured from it.
