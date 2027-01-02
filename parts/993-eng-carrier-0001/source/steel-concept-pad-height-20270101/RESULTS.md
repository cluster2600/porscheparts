# Results of the pad-height study of the steel concept — 1 January 2027

> [!CAUTION]
> Concept study only. No specimen of 993 115 021 53 has been measured, the interfaces are
> assumptions and photo estimates, and sheet thickness, pad height, edge depth and inside radius are
> choices of the concept. None of the three joints is the real joint. Nothing below supports fit,
> strength, fatigue life or manufacture. "Meets the screening" refers to declared screening limits on a
> placeholder yield, not to design allowables.

This page is written by [summarise.py](summarise.py) from [results/runs.json](results/runs.json),
the readings of the three joints at the two mesh levels ([hole walls, coarse](results/readings-hole-coarse.json), [hole walls, fine](results/readings-hole-fine.json), [washers, coarse](results/readings-washer-coarse.json), [washers, fine](results/readings-washer-fine.json), [bracket face, coarse](results/readings-face-coarse.json), [bracket face, fine](results/readings-face-fine.json))
and [results/strip-check.json](results/strip-check.json). Its numbers are in
[results/summary.json](results/summary.json) and [results/comparisons.json](results/comparisons.json).
The plan was frozen first: [plan.json](plan.json), SHA-256 `611e168fd23989dcc88c27da0e7415821f041420402d2536474c95a51b05e65f`.
The stresses were read after the runs, by that script and by the rules of the plan.

A candidate is named by its sheet thickness and the height of its pad, in mm: 4/115 is 4 mm sheet with a
pad 115 mm high. Every candidate has edges 40 mm deep and an inside radius of one and a half sheet
thicknesses. A joint is one of three ways in which the bracket holds the web in the model: by the walls of
the four bolt holes, by the web under the four washers (the joint of the earlier studies), or by the web
under the whole face of the bracket. Stresses are von Mises stresses in MPa. Positions are those before the
bar is bent.

- † not converged from the coarse to the fine level: a stress that changed by 5 % or more, or a travel per unit load that changed by 1 % or more. Reported, not compared with anything. On a cell that gives the largest of the values under the three joints, it says that a value under one of the joints is left out for that reason.
- ‡ the value was read at a node of an element of poor quality (below 0.1). No value on this page was read at such a node.

## In short

- 48 of 48 runs solved and passed the checks on the balance of forces and on the volume of the mesh.
- Bends clear of the zone that is left out around the bolted joint: 4/115, 4/125, 5/125. Not clear: 4/95, 4/105, 5/95, 5/105, 5/115, where 4,048 to 26,120 nodes of a bend lie in the zone at the fine level, so that the sheet beside the bolts is not read in full. By the drawing the same candidates are clear.
- By the drawing a washer of 20 mm seats on flat web in every candidate but 5/95 (flat web between a bolt centre and the nearest bend: 8.25 mm).
- Screening at the nominal load, the three joints taken together: meets: 4/125, 5/125; undecided: 4/95, 4/105, 5/95, 5/105, 5/115; depends on the joint: 4/115. The lightest that meets it under each joint is 4/125, 3.81 kg.
- Screening at the highest load, the three joints taken together: meets: 4/125, 5/125; does not meet: 4/95, 4/105; undecided: 5/95, 5/105, 5/115; depends on the joint: 4/115. The lightest that meets it under each joint is 4/125, 3.81 kg. Meets it with a comparison within 5 % of a limit: 4/125.
- Undecided because its bends are not clear of the zone around the bolted joint: 4/95 at the nominal load, 4/105 at the nominal load, 5/95, 5/105, 5/115.
- Undecided because the travel of the bracket is not converged: 4/115 under the washers.
- Between the three joints, a converged value read in one strip or in the pad under a load case differs by a factor of up to 1.199 (5/95, rough road down, highest load, pad), and the converged travel of the bracket per unit load by a factor of 1.044 to 1.297.
- 4 mm sheet under 1 kN down, washer joint, pads of 95, 105, 115, 125 mm: the largest converged station value is 1.000, 0.951, 0.933, 0.924 times that of the lowest pad (not always at the same station), and the pad value 1.000, 0.893, 0.831, 0.816 times (the pad of a candidate whose bends are not clear is read in part only).
- 5 mm sheet under 1 kN down, washer joint, pads of 95, 105, 115, 125 mm: the largest converged station value is 1.000, 0.952, 0.908, 0.888 times that of the lowest pad (not always at the same station), and the pad value 1.000, 0.826, 0.772, 0.737 times (the pad of a candidate whose bends are not clear is read in part only).
- 4/95 under the washer joint at the highest load: compared at the eight stations alone, as the verdicts of the earlier studies were, the largest converged stress comes to 0.964 of its limit; the pad value, which enters a verdict here for the first time, comes to 1.178.
- 5/95 under the washer joint at the highest load: compared at the eight stations alone, as the verdicts of the earlier studies were, the largest converged stress comes to 0.683 of its limit; the pad value, which enters a verdict here for the first time, comes to 0.886.
- At the highest load the largest converged stress over its limit is the pad value for 24 of 24 candidates and joints, read in a bend in 24 of them.
- Of those 24 pad values, 6 lie below the floor of the zone around the bolted joint, inside its rim in plan; the others lie 1.27 to 14.51 mm outside the rim.
- 4/95 under the washer joint repeats 4/40 of the sizing study on the same mesh; largest difference of a station value per unit load: none; 5/95 under the washer joint repeats 5/40 of the sizing study on the same mesh; largest difference of a station value per unit load: none.
- 864 of 864 station and pad values per unit load changed by less than 5 % from the coarse to the fine level.
- Under the load cases 1 station or pad value is not converged, and compared with nothing: 5/95, washers, cornering 1g, pad.

## The candidates

| Candidate | Sheet, mm | Pad, mm | Mass, kg | Flat web from a bolt centre to the bend, mm | Washer on flat web | Bend nodes in the zone, coarse / fine | Bends clear of the zone |
|---|---|---|---|---|---|---|---|
| 4/95 | 4 | 95 | 3.37 | 10.25 | yes | 10,148 / 26,120 | no |
| 4/105 | 4 | 105 | 3.52 | 15.25 | yes | 4,093 / 9,531 | no |
| 4/115 | 4 | 115 | 3.67 | 20.25 | yes | 0 / 0 | yes |
| 4/125 | 4 | 125 | 3.81 | 25.25 | yes | 0 / 0 | yes |
| 5/95 | 5 | 95 | 4.17 | 8.25 | no | 9,700 / 24,618 | no |
| 5/105 | 5 | 105 | 4.35 | 13.25 | yes | 6,424 / 15,752 | no |
| 5/115 | 5 | 115 | 4.54 | 18.25 | yes | 1,668 / 4,048 | no |
| 5/125 | 5 | 125 | 4.72 | 23.25 | yes | 0 / 0 | yes |

The mass is the volume of the drawn solid times 7850 kg/m3; tubes, welds and fasteners are not in it. The zone around the bolted joint reaches half a washer plus two sheet thicknesses beyond the quadrilateral through the four bolt centres, down to one sheet thickness below the mid-plane of the web; nothing is read in it, under any of the three joints.

## Screening

Limits: 140 MPa for the service cases, 350 MPa for the abuse cases, 1.5 mm of travel of the bracket for the service cases. A candidate meets the screening under a joint only if its bends are clear of the zone; meeting it is a screening result and no more.

At the nominal load (in brackets the largest converged stress over its limit, with its load case and where it was read):

| Candidate | hole walls | washers | bracket face | The three together |
|---|---|---|---|---|
| 4/95 | undecided (0.639: rough road down, pad, bend, below the floor of the zone, 2.07 mm inside its rim) | undecided (0.712: rough road down, pad, bend, below the floor of the zone, 1.24 mm inside its rim) | undecided (0.749: rough road down, pad, bend, below the floor of the zone, 1.21 mm inside its rim) | undecided |
| 4/105 | undecided (0.627: rough road down, pad, bend, 4.69 mm outside the zone) | undecided (0.636: rough road down, pad, bend, 4.69 mm outside the zone) | undecided (0.669: rough road down, pad, bend, 4.69 mm outside the zone) | undecided |
| 4/115 | meets (0.605: rough road down, pad, bend, 9.12 mm outside the zone) | undecided (0.592: rough road down, pad, bend, 11.62 mm outside the zone) | meets (0.608: rough road down, pad, bend, 9.12 mm outside the zone) | depends on the joint |
| 4/125 | meets (0.599: rough road down, pad, bend, 12.51 mm outside the zone) | meets (0.582: rough road down, pad, bend, 14.51 mm outside the zone) | meets (0.579: rough road down, pad, bend, 14.51 mm outside the zone) | meets |
| 5/95 | undecided (0.451: rough road down, pad, bend, below the floor of the zone, 2.99 mm inside its rim) | undecided (0.536: rough road down, pad, bend, below the floor of the zone, 4.95 mm inside its rim) | undecided (0.541: rough road down, pad, bend, below the floor of the zone, 5.61 mm inside its rim) | undecided |
| 5/105 | undecided (0.423: rough road down, pad, bend, 1.27 mm outside the zone) | undecided (0.442: rough road down, pad, bend, 1.86 mm outside the zone) | undecided (0.466: rough road down, pad, bend, 1.27 mm outside the zone) | undecided |
| 5/115 | undecided (0.411: rough road down, pad, bend, 8.41 mm outside the zone) | undecided (0.414: rough road down, pad, bend, 8.41 mm outside the zone) | undecided (0.430: rough road down, pad, bend, 8.41 mm outside the zone) | undecided |
| 5/125 | meets (0.406: rough road down, pad, bend, 11.3 mm outside the zone) | meets (0.395: rough road down, pad, bend, 11.3 mm outside the zone) | meets (0.403: rough road down, pad, bend, 11.3 mm outside the zone) | meets |

At the highest load (in brackets the largest converged stress over its limit, with its load case and where it was read):

| Candidate | hole walls | washers | bracket face | The three together |
|---|---|---|---|---|
| 4/95 | does not meet (1.057: rough road down, pad, bend, below the floor of the zone, 2.07 mm inside its rim) | does not meet (1.178: rough road down, pad, bend, below the floor of the zone, 1.24 mm inside its rim) | does not meet (1.239: rough road down, pad, bend, below the floor of the zone, 1.21 mm inside its rim) | does not meet |
| 4/105 | does not meet (1.036: rough road down, pad, bend, 4.69 mm outside the zone) | does not meet (1.052: rough road down, pad, bend, 4.69 mm outside the zone) | does not meet (1.107: rough road down, pad, bend, 4.69 mm outside the zone) | does not meet |
| 4/115 | does not meet (1.001: rough road down, pad, bend, 9.12 mm outside the zone) | undecided (0.979: rough road down, pad, bend, 11.62 mm outside the zone) | does not meet (1.005: rough road down, pad, bend, 9.12 mm outside the zone) | depends on the joint |
| 4/125 | meets (0.991: rough road down, pad, bend, 12.51 mm outside the zone) | meets (0.962: rough road down, pad, bend, 14.51 mm outside the zone) | meets (0.958: rough road down, pad, bend, 14.51 mm outside the zone) | meets |
| 5/95 | undecided (0.745: rough road down, pad, bend, below the floor of the zone, 2.99 mm inside its rim) | undecided (0.886: rough road down, pad, bend, below the floor of the zone, 4.95 mm inside its rim) | undecided (0.894: rough road down, pad, bend, below the floor of the zone, 5.61 mm inside its rim) | undecided |
| 5/105 | undecided (0.700: rough road down, pad, bend, 1.27 mm outside the zone) | undecided (0.732: rough road down, pad, bend, 1.86 mm outside the zone) | undecided (0.771: rough road down, pad, bend, 1.27 mm outside the zone) | undecided |
| 5/115 | undecided (0.679: rough road down, pad, bend, 8.41 mm outside the zone) | undecided (0.684: rough road down, pad, bend, 8.41 mm outside the zone) | undecided (0.711: rough road down, pad, bend, 8.41 mm outside the zone) | undecided |
| 5/125 | meets (0.671: rough road down, pad, bend, 11.3 mm outside the zone) | meets (0.653: rough road down, pad, bend, 11.3 mm outside the zone) | meets (0.666: rough road down, pad, bend, 11.3 mm outside the zone) | meets |

- Above a limit: 4/95, hole walls, highest load: stress 147.974 MPa against 140 (rough road down).
- Above a limit: 4/95, washers, highest load: stress 164.919 MPa against 140 (rough road down).
- Above a limit: 4/95, bracket face, highest load: stress 173.406 MPa against 140 (rough road down).
- Above a limit: 4/105, hole walls, highest load: stress 145.106 MPa against 140 (rough road down).
- Within 5 % of a limit: 4/105, hole walls, highest load: stress 145.106 MPa against 140 (rough road down).
- Above a limit: 4/105, washers, highest load: stress 147.273 MPa against 140 (rough road down).
- Above a limit: 4/105, bracket face, highest load: stress 154.987 MPa against 140 (rough road down).
- Above a limit: 4/115, hole walls, highest load: stress 140.089 MPa against 140 (rough road down).
- Within 5 % of a limit: 4/115, hole walls, highest load: stress 140.089 MPa against 140 (rough road down).
- Within 5 % of a limit: 4/115, washers, highest load: stress 137.127 MPa against 140 (rough road down).
- Above a limit: 4/115, bracket face, highest load: stress 140.708 MPa against 140 (rough road down).
- Within 5 % of a limit: 4/115, bracket face, highest load: stress 140.708 MPa against 140 (rough road down).
- Within 5 % of a limit: 4/125, hole walls, highest load: stress 138.742 MPa against 140 (rough road down).
- Within 5 % of a limit: 4/125, washers, highest load: stress 134.642 MPa against 140 (rough road down).
- Within 5 % of a limit: 4/125, bracket face, highest load: stress 134.1 MPa against 140 (rough road down).

The verdicts of the earlier studies compared the eight stations only; the sizing study printed the largest stress of its fields, which mostly sits in a bend beside the bolts, and used it in no verdict. Largest converged stress over its limit at the eight stations alone, and in the pad, at the nominal and at the highest load:

| Candidate | Stations, hole walls | Pad, hole walls | Stations, washers | Pad, washers | Stations, bracket face | Pad, bracket face |
|---|---|---|---|---|---|---|
| 4/95 | 0.560 / 0.926 | 0.639 / 1.057 | 0.583 / 0.964 | 0.712 / 1.178 | 0.563 / 0.931 | 0.749 / 1.239 |
| 4/105 | 0.539 / 0.891 | 0.627 / 1.036 | 0.554 / 0.916 | 0.636 / 1.052 | 0.553 / 0.914 | 0.669 / 1.107 |
| 4/115 | 0.536 / 0.887 | 0.605 / 1.001 | 0.544 / 0.899 | 0.592 / 0.979 | 0.547 / 0.905 | 0.608 / 1.005 |
| 4/125 | 0.540 / 0.894 | 0.599 / 0.991 | 0.538 / 0.890 | 0.582 / 0.962 | 0.539 / 0.891 | 0.579 / 0.958 |
| 5/95 | 0.395 / 0.653 | 0.451 / 0.745 | 0.413 / 0.683 | 0.536 / 0.886 | 0.400 / 0.661 | 0.541 / 0.894 |
| 5/105 | 0.379 / 0.626 | 0.423 / 0.700 | 0.393 / 0.650 | 0.442 / 0.732 | 0.392 / 0.649 | 0.466 / 0.771 |
| 5/115 | 0.367 / 0.608 | 0.411 / 0.679 | 0.375 / 0.620 | 0.414 / 0.684 | 0.379 / 0.626 | 0.430 / 0.711 |
| 5/125 | 0.366 / 0.605 | 0.406 / 0.671 | 0.367 / 0.607 | 0.395 / 0.653 | 0.371 / 0.613 | 0.403 / 0.666 |

## What ran

CalculiX 2.24, Gmsh 5.0.0. 48 runs: each candidate is meshed once per level and solved under the three joints on that mesh.

| Candidate | Level | Nodes | Elements | Worst element quality | Elements below 0.1 | Nodes held: hole walls / washers / bracket face | Mesh volume off the drawn solid |
|---|---|---|---|---|---|---|---|
| 4/95 | coarse | 200,056 | 102,747 | 0.174 | 0 | 472 / 1,981 / 15,026 | 0.002 % |
| 4/95 | fine | 430,209 | 232,514 | 0.153 | 0 | 552 / 3,299 / 27,762 | 0.012 % |
| 4/105 | coarse | 203,771 | 104,639 | 0.159 | 0 | 360 / 1,457 / 11,845 | 0.007 % |
| 4/105 | fine | 438,107 | 236,645 | 0.0486 | 1 | 528 / 2,080 / 20,051 | 0.012 % |
| 4/115 | coarse | 208,878 | 107,284 | 0.0172 | 2 | 360 / 1,312 / 11,162 | 0.009 % |
| 4/115 | fine | 445,074 | 240,059 | 0.154 | 0 | 528 / 1,967 / 19,263 | 0.011 % |
| 4/125 | coarse | 212,715 | 109,209 | 0.019 | 5 | 360 / 1,295 / 11,058 | 0.008 % |
| 4/125 | fine | 452,740 | 243,865 | 0.159 | 0 | 528 / 1,928 / 19,186 | 0.011 % |
| 5/95 | coarse | 167,525 | 86,488 | 0.157 | 0 | 472 / 1,934 / 14,368 | 0.002 % |
| 5/95 | fine | 362,369 | 197,373 | 0.172 | 0 | 688 / 3,663 / 28,355 | 0.011 % |
| 5/105 | coarse | 173,239 | 89,545 | 0.173 | 0 | 432 / 1,578 / 12,263 | 0.003 % |
| 5/105 | fine | 370,016 | 201,377 | 0.148 | 0 | 496 / 2,353 / 21,599 | 0.014 % |
| 5/115 | coarse | 177,582 | 91,730 | 0.156 | 0 | 376 / 1,339 / 11,249 | 0.006 % |
| 5/115 | fine | 377,951 | 205,572 | 0.163 | 0 | 496 / 1,917 / 19,344 | 0.013 % |
| 5/125 | coarse | 181,535 | 93,701 | 0.155 | 0 | 376 / 1,295 / 11,056 | 0.003 % |
| 5/125 | fine | 385,011 | 209,004 | 0.155 | 0 | 496 / 1,928 / 19,193 | 0.011 % |

- Balance of forces: at most 2.96e-07 against a limit of 1e-06. Mesh volume before the bar is bent: within 0.014 % of the drawn solid, against 0.2 %.
- Support reactions and the holding moment of the bracket against statics: largest relative gap 2.96e-07.
- One mesh for the three runs of a candidate at a level: yes, for every candidate.
- Numbers are rounded once. The readings hold six figures of every stress, the summary keeps nine figures of what it derives, and this page prints from those. None of the stresses printed with three figures in the tables and lists below sits exactly half-way between two numbers of three figures at the figures kept.

## The three joints on one mesh

Travel of the bracket per unit load in the direction of the load, at the fine level, as the runs gave it, converged or not. Holding more of the web cannot let the bracket move further under its own load, so on one mesh the values must fall from left to right.

| Candidate | Unit load | hole walls | washers | bracket face | Hole walls over bracket face |
|---|---|---|---|---|---|
| 4/95 | 1 kN down | 5.057e-05 | 4.868e-05 | 4.72e-05 | 1.071 |
| 4/95 | 1 kN front to back | 0.0003274 | 0.0003156 | 0.0002933 | 1.116 |
| 4/95 | 1 kN along the bar | 7.516e-06 | 7.199e-06 | 6.944e-06 | 1.082 |
| 4/95 | 1 kN·m about the crank direction | 4.371e-10 | 3.712e-10 | 3.524e-10 | 1.240 |
| 4/105 | 1 kN down | 4.355e-05 | 4.203e-05 | 4.139e-05 | 1.052 |
| 4/105 | 1 kN front to back | 0.0003316 | 0.0003217 | 0.000307 | 1.080 |
| 4/105 | 1 kN along the bar | 7.389e-06 | 7.083e-06 | 6.85e-06 | 1.079 |
| 4/105 | 1 kN·m about the crank direction | 4.266e-10 | 3.54e-10 | 3.309e-10 | 1.289 |
| 4/115 | 1 kN down | 3.83e-05 | 3.689e-05 | 3.655e-05 | 1.048 |
| 4/115 | 1 kN front to back | 0.0003385 | 0.0003293 | 0.0003192 | 1.061 |
| 4/115 | 1 kN along the bar | 7.283e-06 | 6.997e-06 | 6.786e-06 | 1.073 |
| 4/115 | 1 kN·m about the crank direction | 4.187e-10 | 3.469e-10 | 3.229e-10 | 1.297 |
| 4/125 | 1 kN down | 3.427e-05 | 3.294e-05 | 3.265e-05 | 1.049 |
| 4/125 | 1 kN front to back | 0.0003482 | 0.0003394 | 0.000332 | 1.049 |
| 4/125 | 1 kN along the bar | 7.192e-06 | 6.94e-06 | 6.743e-06 | 1.067 |
| 4/125 | 1 kN·m about the crank direction | 4.061e-10 | 3.435e-10 | 3.204e-10 | 1.268 |
| 5/95 | 1 kN down | 4.055e-05 | 3.899e-05 | 3.764e-05 | 1.077 |
| 5/95 | 1 kN front to back | 0.0002559 | 0.0002454 | 0.000227 | 1.127 |
| 5/95 | 1 kN along the bar | 5.996e-06 | 5.763e-06 | 5.562e-06 | 1.078 |
| 5/95 | 1 kN·m about the crank direction | 3.338e-10 | 2.927e-10 | 2.791e-10 | 1.196 |
| 5/105 | 1 kN down | 3.469e-05 | 3.35e-05 | 3.28e-05 | 1.058 |
| 5/105 | 1 kN front to back | 0.0002567 | 0.000248 | 0.0002343 | 1.096 |
| 5/105 | 1 kN along the bar | 5.853e-06 | 5.621e-06 | 5.435e-06 | 1.077 |
| 5/105 | 1 kN·m about the crank direction | 3.162e-10 | 2.695e-10 | 2.541e-10 | 1.244 |
| 5/115 | 1 kN down | 3.025e-05 | 2.923e-05 | 2.887e-05 | 1.048 |
| 5/115 | 1 kN front to back | 0.0002591 | 0.0002513 | 0.0002414 | 1.073 |
| 5/115 | 1 kN along the bar | 5.738e-06 | 5.515e-06 | 5.346e-06 | 1.073 |
| 5/115 | 1 kN·m about the crank direction | 3.052e-10 | 2.572e-10 | 2.408e-10 | 1.267 |
| 5/125 | 1 kN down | 2.681e-05 | 2.591e-05 | 2.568e-05 | 1.044 |
| 5/125 | 1 kN front to back | 0.0002631 | 0.0002559 | 0.0002485 | 1.059 |
| 5/125 | 1 kN along the bar | 5.639e-06 | 5.436e-06 | 5.279e-06 | 1.068 |
| 5/125 | 1 kN·m about the crank direction | 2.952e-10 | 2.506e-10 | 2.341e-10 | 1.261 |

The order holds in every candidate at both levels. Millimetres per newton for the three forces, radians per newton millimetre for the couple.

## Convergence

| Candidate | Joint | Change of the travel per unit load (down, front to back, along the bar, couple) | Station and pad values within 5 % | Values per region within 5 % |
|---|---|---|---|---|
| 4/95 | hole walls | 0.04 %, 0.06 %, 0.03 %, 0.21 % | 36 of 36 | 106 of 108 |
| 4/95 | washers | 0.06 %, 0.02 %, 0.05 %, 0.13 % | 36 of 36 | 105 of 108 |
| 4/95 | bracket face | 0.06 %, 0.01 %, 0.06 %, 0.13 % | 36 of 36 | 106 of 108 |
| 4/105 | hole walls | 0.05 %, 0.08 %, 0.04 %, 0.20 % | 36 of 36 | 108 of 108 |
| 4/105 | washers | 0.09 %, 0.06 %, 0.11 %, 0.62 % | 36 of 36 | 108 of 108 |
| 4/105 | bracket face | 0.09 %, 0.12 %, 0.02 %, 0.26 % | 36 of 36 | 108 of 108 |
| 4/115 | hole walls | 0.07 %, 0.09 %, 0.05 %, 0.20 % | 36 of 36 | 108 of 108 |
| 4/115 | washers | 0.12 %, 0.08 %, 0.23 %, 1.49 % † | 36 of 36 | 108 of 108 |
| 4/115 | bracket face | 0.11 %, 0.15 %, 0.14 %, 0.79 % | 36 of 36 | 108 of 108 |
| 4/125 | hole walls | 0.08 %, 0.12 %, 0.06 %, 0.17 % | 36 of 36 | 108 of 108 |
| 4/125 | washers | 0.14 %, 0.05 %, 0.11 %, 0.63 % | 36 of 36 | 107 of 108 |
| 4/125 | bracket face | 0.12 %, 0.07 %, 0.10 %, 0.58 % | 36 of 36 | 107 of 108 |
| 5/95 | hole walls | 0.03 %, 0.06 %, 0.03 %, 0.19 % | 36 of 36 | 107 of 108 |
| 5/95 | washers | 0.08 %, 0.01 %, 0.06 %, 0.20 % | 36 of 36 | 108 of 108 |
| 5/95 | bracket face | 0.12 %, 0.11 %, 0.07 %, 0.21 % | 36 of 36 | 108 of 108 |
| 5/105 | hole walls | 0.03 %, 0.05 %, 0.01 %, 0.22 % | 36 of 36 | 108 of 108 |
| 5/105 | washers | 0.02 %, 0.08 %, 0.05 %, 0.30 % | 36 of 36 | 108 of 108 |
| 5/105 | bracket face | 0.07 %, 0.14 %, 0.02 %, 0.28 % | 36 of 36 | 108 of 108 |
| 5/115 | hole walls | 0.03 %, 0.05 %, 0.03 %, 0.14 % | 36 of 36 | 108 of 108 |
| 5/115 | washers | 0.04 %, 0.04 %, 0.16 %, 0.46 % | 36 of 36 | 108 of 108 |
| 5/115 | bracket face | 0.06 %, 0.03 %, 0.08 %, 0.35 % | 36 of 36 | 108 of 108 |
| 5/125 | hole walls | 0.04 %, 0.06 %, 0.04 %, 0.11 % | 36 of 36 | 108 of 108 |
| 5/125 | washers | 0.11 %, 0.13 %, 0.12 %, 0.44 % | 36 of 36 | 107 of 108 |
| 5/125 | bracket face | 0.10 %, 0.12 %, 0.10 %, 0.38 % | 36 of 36 | 108 of 108 |

- Every station and pad value per unit load is converged.
- Not converged under a load case: 5/95, washers, cornering 1g, nominal load, pad: 19.6 MPa at the coarse level, 20.7 MPa at the fine level (5.4 %), bend.
- Not converged under a load case: 5/95, washers, cornering 1g, highest load, pad: 32.4 MPa at the coarse level, 34.2 MPa at the fine level (5.4 %), bend.
- 11 of 2,592 values per region and unit load changed by 5 % or more. A value per region is compared with nothing; the readings hold them all.

## Under the unit loads: the pad and the stations

Largest von Mises stress per unit load at the fine level, in MPa, and in brackets its ratio to the value of the lowest pad of the same sheet. The pad is everything nearer to the middle of the bar than the strips of the pad edge that is not left out; in a candidate whose bends are not clear of the zone it is read in part only. The mesh at the joint also changes with the pad height. The largest station value is the largest converged one of the eight stations, and a ratio is given where both values are converged. Every station value is in `results/comparisons.json`.

1 kN down:

| Candidate | Pad, hole walls | Pad, washers | Pad, bracket face | Largest converged station value, hole walls | Largest converged station value, washers | Largest converged station value, bracket face | Where the pad value sits (washers) | Where the largest converged station value sits (washers) |
|---|---|---|---|---|---|---|---|---|
| 4/95 | 12.5 (1.000) | 13.9 (1.000) | 14.7 (1.000) | 11 (1.000) | 11.4 (1.000) | 11 (1.000) | bend, below the floor of the zone, 1.24 mm inside its rim | pad edge right, bend |
| 4/105 | 12.3 (0.981) | 12.4 (0.893) | 13.1 (0.894) | 10.5 (0.963) | 10.8 (0.951) | 10.8 (0.982) | bend, 4.69 mm outside the zone | pad edge right, bend |
| 4/115 | 11.8 (0.947) | 11.6 (0.831) | 11.9 (0.811) | 10.5 (0.958) | 10.6 (0.933) | 10.7 (0.973) | bend, 11.62 mm outside the zone | pad edge right, bend |
| 4/125 | 11.7 (0.938) | 11.4 (0.816) | 11.3 (0.773) | 10.6 (0.965) | 10.5 (0.924) | 10.5 (0.957) | bend, 14.51 mm outside the zone | pad edge left, bend |
| 5/95 | 8.82 (1.000) | 10.5 (1.000) | 10.6 (1.000) | 7.73 (1.000) | 8.08 (1.000) | 7.82 (1.000) | bend, below the floor of the zone, 4.95 mm inside its rim | pad edge left, bend |
| 5/105 | 8.28 (0.939) | 8.66 (0.826) | 9.13 (0.863) | 7.41 (0.959) | 7.69 (0.952) | 7.68 (0.981) | bend, 1.86 mm outside the zone | pad edge right, bend |
| 5/115 | 8.03 (0.911) | 8.1 (0.772) | 8.42 (0.796) | 7.19 (0.930) | 7.34 (0.908) | 7.41 (0.947) | bend, 8.41 mm outside the zone | pad edge right, bend |
| 5/125 | 7.94 (0.900) | 7.73 (0.737) | 7.89 (0.745) | 7.16 (0.926) | 7.18 (0.888) | 7.25 (0.927) | bend, 11.3 mm outside the zone | pad edge right, bend |

1 kN front to back:

| Candidate | Pad, hole walls | Pad, washers | Pad, bracket face | Largest converged station value, hole walls | Largest converged station value, washers | Largest converged station value, bracket face | Where the pad value sits (washers) | Where the largest converged station value sits (washers) |
|---|---|---|---|---|---|---|---|---|
| 4/95 | 43.6 (1.000) | 42.2 (1.000) | 42.6 (1.000) | 43.4 (1.000) | 42.2 (1.000) | 42.6 (1.000) | folded edge, 11.17 mm outside the zone | pad edge left, folded edge |
| 4/105 | 44.3 (1.018) | 43.2 (1.024) | 42.7 (1.002) | 44 (1.014) | 43 (1.019) | 42.6 (1.002) | folded edge, 11.08 mm outside the zone | pad edge left, folded edge |
| 4/115 | 45.3 (1.041) | 44.4 (1.051) | 43.5 (1.021) | 44.8 (1.033) | 43.9 (1.041) | 43.4 (1.019) | folded edge, 14.8 mm outside the zone | pad edge right, folded edge |
| 4/125 | 46.4 (1.066) | 45.6 (1.081) | 44.8 (1.052) | 45.9 (1.057) | 45.1 (1.070) | 44.5 (1.045) | folded edge, 19.1 mm outside the zone | pad edge left, folded edge |
| 5/95 | 33.6 (1.000) | 32.4 (1.000) | 32.8 (1.000) | 33.4 (1.000) | 32.4 (1.000) | 32.8 (1.000) | folded edge, 10.1 mm outside the zone | pad edge left, folded edge |
| 5/105 | 34 (1.014) | 33 (1.017) | 32.7 (0.998) | 33.8 (1.010) | 32.9 (1.014) | 32.7 (0.998) | folded edge, 10.73 mm outside the zone | pad edge left, folded edge |
| 5/115 | 34.7 (1.033) | 33.8 (1.042) | 33.1 (1.010) | 34.3 (1.026) | 33.5 (1.033) | 33.1 (1.008) | folded edge, 12.41 mm outside the zone | pad edge right, folded edge |
| 5/125 | 35.4 (1.056) | 34.7 (1.069) | 33.8 (1.032) | 35 (1.045) | 34.2 (1.056) | 33.7 (1.027) | folded edge, 16.4 mm outside the zone | pad edge left, folded edge |

1 kN along the bar:

| Candidate | Pad, hole walls | Pad, washers | Pad, bracket face | Largest converged station value, hole walls | Largest converged station value, washers | Largest converged station value, bracket face | Where the pad value sits (washers) | Where the largest converged station value sits (washers) |
|---|---|---|---|---|---|---|---|---|
| 4/95 | 4.77 (1.000) | 4.49 (1.000) | 4.59 (1.000) | 4.81 (1.000) | 4.67 (1.000) | 4.78 (1.000) | folded edge, 12.35 mm outside the zone | lean start left, flat web |
| 4/105 | 4.74 (0.995) | 4.6 (1.025) | 4.27 (0.930) | 4.82 (1.004) | 4.67 (1.001) | 4.77 (0.998) | flat web, 0.06 mm outside the zone | lean start left, flat web |
| 4/115 | 4.48 (0.941) | 4.78 (1.066) | 4.06 (0.885) | 4.83 (1.005) | 4.69 (1.005) | 4.78 (1.0001) | flat web, 0.23 mm outside the zone | lean start left, flat web |
| 4/125 | 4.45 (0.934) | 4.75 (1.058) | 4.06 (0.883) | 4.81 (1.002) | 4.7 (1.008) | 4.8 (1.003) | flat web, 0.05 mm outside the zone | lean start left, flat web |
| 5/95 | 3.54 (1.000) | 3.55 (1.000) | 3.62 (1.000) | 3.68 (1.000) | 3.6 (1.000) | 3.68 (1.000) | folded edge, 10.1 mm outside the zone | arm outer left, flat web |
| 5/105 | 3.54 (1.002) | 3.36 (0.947) | 3.41 (0.943) | 3.66 (0.994) | 3.55 (0.987) | 3.63 (0.986) | folded edge, 12.85 mm outside the zone | lean start left, flat web |
| 5/115 | 3.44 (0.973) | 3.22 (0.908) | 3.2 (0.885) | 3.65 (0.991) | 3.54 (0.983) | 3.61 (0.980) | flat web, 0.46 mm outside the zone | lean start left, flat web |
| 5/125 | 3.3 (0.934) | 3.31 (0.932) | 3.02 (0.834) | 3.63 (0.986) | 3.54 (0.983) | 3.6 (0.979) | flat web, 0.11 mm outside the zone | lean start left, flat web |

1 kN·m about the crank direction:

| Candidate | Pad, hole walls | Pad, washers | Pad, bracket face | Largest converged station value, hole walls | Largest converged station value, washers | Largest converged station value, bracket face | Where the pad value sits (washers) | Where the largest converged station value sits (washers) |
|---|---|---|---|---|---|---|---|---|
| 4/95 | 56.8 (1.000) | 48.2 (1.000) | 42.4 (1.000) | 28.4 (1.000) | 27.8 (1.000) | 28.4 (1.000) | bend, below the floor of the zone, 2.08 mm inside its rim | pad edge left, bend |
| 4/105 | 51.7 (0.909) | 46.9 (0.972) | 40.3 (0.951) | 31.6 (1.115) | 28 (1.009) | 27.9 (0.984) | bend, 2.54 mm outside the zone | pad edge right, bend |
| 4/115 | 46.2 (0.814) | 45 (0.933) | 38.2 (0.902) | 33.7 (1.186) | 29.7 (1.067) | 28.1 (0.989) | flat web, 0.15 mm outside the zone | pad edge right, flat web |
| 4/125 | 45.2 (0.795) | 49 (1.015) | 42.9 (1.012) | 34 (1.198) | 31.6 (1.138) | 27.8 (0.979) | flat web, 0.11 mm outside the zone | pad edge right, flat web |
| 5/95 | 38 (1.000) | 33.4 (1.000) | 30.5 (1.000) | 21.2 (1.000) | 20 (1.000) | 20.5 (1.000) | bend, below the floor of the zone, 5.95 mm inside its rim | lean start right, bend |
| 5/105 | 35.4 (0.931) | 31.4 (0.938) | 26.9 (0.882) | 23.1 (1.089) | 19.5 (0.974) | 19.8 (0.966) | bend, below the floor of the zone, 0.57 mm inside its rim | pad edge right, bend |
| 5/115 | 34.4 (0.904) | 31.2 (0.933) | 25.8 (0.847) | 24.8 (1.170) | 21.7 (1.084) | 19.7 (0.963) | bend, 0.46 mm outside the zone | pad edge left, flat web |
| 5/125 | 31.2 (0.820) | 30.1 (0.899) | 26.2 (0.858) | 25.8 (1.215) | 23.3 (1.168) | 20.4 (0.997) | flat web, 0.14 mm outside the zone | pad edge left, flat web |

## Under the load cases

Largest converged value among the eight station values and the pad value, in MPa: the largest of the three joints, with the factor between the largest and the smallest of the three in brackets. The three are not always read in the same strip. Where a value under one joint is not converged (†), the largest converged value of that joint may be read elsewhere, and the factor then says less about the joint. The values per strip under each joint are in `results/comparisons.json`.

At the nominal load:

| Load case | Limit, MPa | 4/95 | 4/105 | 4/115 | 4/125 | 5/95 | 5/105 | 5/115 | 5/125 |
|---|---|---|---|---|---|---|---|---|---|
| static 1g | — | 23.3 (1.172) | 20.8 (1.068) | 18.9 (1.026) | 18.6 (1.035) | 16.8 (1.199) | 14.5 (1.103) | 13.4 (1.048) | 12.6 (1.027) |
| rough road down | 140 | 105 (1.172) | 93.7 (1.068) | 85.1 (1.026) | 83.9 (1.035) | 75.7 (1.199) | 65.3 (1.103) | 60.2 (1.048) | 56.8 (1.027) |
| rough road up | 140 | 58.2 (1.172) | 52.1 (1.068) | 47.3 (1.026) | 46.6 (1.035) | 42 (1.199) | 36.3 (1.103) | 33.5 (1.048) | 31.5 (1.027) |
| launch first gear | 140 | 87 (1.061) | 78.4 (1.023) | 74 (1.029) | 70.1 (1.041) | 62.8 (1.116) | 54 (1.030) | 50.7 (1.028) | 48.6 (1.020) |
| cornering 1g | 140 | 29.6 (1.177) | 26.8 (1.086) | 24.7 (1.046) | 23.8 (1.019) | 21.1 † (1.296) | 18.5 (1.107) | 17.4 (1.072) | 16.6 (1.032) |
| braking 1g | 140 | 58.4 (1.080) | 55.4 (1.047) | 55 (1.025) | 55.5 (1.020) | 41.9 (1.045) | 42.2 (1.048) | 42.5 (1.055) | 42.9 (1.053) |
| shock 6g down | 350 | 140 (1.172) | 125 (1.068) | 113 (1.026) | 112 (1.035) | 101 (1.199) | 87.1 (1.103) | 80.3 (1.048) | 75.7 (1.027) |
| shock 4g up | 350 | 93.2 (1.172) | 83.3 (1.068) | 75.6 (1.026) | 74.6 (1.035) | 67.3 (1.199) | 58 (1.103) | 53.5 (1.048) | 50.5 (1.027) |
| clutch engagement first gear | 350 | 164 (1.111) | 147 (1.033) | 136 (1.022) | 132 (1.040) | 119 (1.162) | 102 (1.062) | 94.5 (1.027) | 90.5 (1.020) |
| kerb 3g sideways | 350 | 42.9 (1.179) | 39.7 (1.112) | 37.2 (1.093) | 35.8 (1.066) | 30.4 (1.092) | 27 (1.042) | 25.8 (1.060) | 25 (1.072) |
| fore aft 3g | 350 | 135 (1.036) | 137 (1.044) | 139 (1.047) | 142 (1.042) | 104 (1.040) | 106 (1.043) | 107 (1.051) | 109 (1.049) |
| impact 11g | — | 446 (1.031) | 454 (1.040) | 464 (1.043) | 475 (1.037) | 344 (1.034) | 349 (1.039) | 355 (1.047) | 363 (1.047) |

At the highest load:

| Load case | Limit, MPa | 4/95 | 4/105 | 4/115 | 4/125 | 5/95 | 5/105 | 5/115 | 5/125 |
|---|---|---|---|---|---|---|---|---|---|
| static 1g | — | 38.5 (1.172) | 34.4 (1.068) | 31.3 (1.026) | 30.8 (1.035) | 27.8 (1.199) | 24 (1.103) | 22.1 (1.048) | 20.9 (1.027) |
| rough road down | 140 | 173 (1.172) | 155 (1.068) | 141 (1.026) | 139 (1.035) | 125 (1.199) | 108 (1.103) | 99.6 (1.048) | 93.9 (1.027) |
| rough road up | 140 | 96.3 (1.172) | 86.1 (1.068) | 78.2 (1.026) | 77.1 (1.035) | 69.5 (1.199) | 60 (1.103) | 55.3 (1.048) | 52.2 (1.027) |
| launch first gear | 140 | 122 (1.092) | 110 (1.027) | 102 (1.021) | 98.4 (1.040) | 88.2 (1.145) | 76 (1.048) | 70.4 (1.022) | 67.7 (1.017) |
| cornering 1g | 140 | 49 (1.177) | 44.4 (1.086) | 40.9 (1.046) | 39.3 (1.019) | 35 † (1.296) | 30.6 (1.107) | 28.8 (1.072) | 27.4 (1.032) |
| braking 1g | 140 | 108 (1.056) | 103 (1.030) | 104 (1.038) | 105 (1.020) | 79 (1.044) | 79.6 (1.047) | 80.3 (1.055) | 81.1 (1.052) |
| shock 6g down | 350 | 231 (1.172) | 207 (1.068) | 188 (1.026) | 185 (1.035) | 167 (1.199) | 144 (1.103) | 133 (1.048) | 125 (1.027) |
| shock 4g up | 350 | 154 (1.172) | 138 (1.068) | 125 (1.026) | 123 (1.035) | 111 (1.199) | 96 (1.103) | 88.5 (1.048) | 83.5 (1.027) |
| clutch engagement first gear | 350 | 269 (1.092) | 241 (1.027) | 225 (1.021) | 216 (1.040) | 194 (1.145) | 167 (1.048) | 155 (1.022) | 149 (1.017) |
| kerb 3g sideways | 350 | 70.9 (1.179) | 65.6 (1.112) | 61.5 (1.093) | 59.3 (1.066) | 50.2 (1.092) | 44.7 (1.042) | 42.7 (1.060) | 41.4 (1.072) |
| fore aft 3g | 350 | 261 (1.036) | 265 (1.043) | 270 (1.046) | 275 (1.041) | 202 (1.039) | 204 (1.043) | 207 (1.050) | 211 (1.049) |
| impact 11g | — | 877 (1.031) | 892 (1.040) | 912 (1.043) | 934 (1.037) | 675 (1.034) | 685 (1.039) | 698 (1.047) | 713 (1.047) |

Largest converged travel of the bracket under a service case, in mm, the largest of the three joints (limit 1.5 mm):

| Candidate | Nominal load | Highest load |
|---|---|---|
| 4/95 | 0.362 (rough road down) | 0.619 (braking 1g) |
| 4/105 | 0.32 (braking 1g) | 0.623 (braking 1g) |
| 4/115 | 0.324 † (braking 1g) | 0.633 † (braking 1g) |
| 4/125 | 0.332 (braking 1g) | 0.65 (braking 1g) |
| 5/95 | 0.29 (rough road down) | 0.484 (braking 1g) |
| 5/105 | 0.248 (rough road down) | 0.482 (braking 1g) |
| 5/115 | 0.248 (braking 1g) | 0.485 (braking 1g) |
| 5/125 | 0.251 (braking 1g) | 0.49 (braking 1g) |

- † 4/115: the travel under launch first gear under the washers is not converged and is left out: 0.162 mm at the nominal load and 0.252 mm at the highest load.

## The largest stress of the field

The largest von Mises stress at any node that is not left out, per unit load at the fine level, in MPa. Reported; it is not compared with a limit.

| Candidate | Joint | 1 kN down | 1 kN front to back | 1 kN along the bar | 1 kN·m about the crank direction |
|---|---|---|---|---|---|
| 4/95 | hole walls | 12.5 (bend, 15.93 mm from a bolt centre, below the floor of the zone, 2.07 mm inside its rim) | 43.6 (folded edge, 25.77 mm from a bolt centre, 7.77 mm outside the zone) | 4.81 (flat web, 67.23 mm from a bolt centre, 43.37 mm outside the zone) | 56.8 (bend, 15.07 mm from a bolt centre, below the floor of the zone, 2.93 mm inside its rim) |
| 4/95 | washers | 13.9 (bend, 16.76 mm from a bolt centre, below the floor of the zone, 1.24 mm inside its rim) | 42.2 (folded edge, 29.17 mm from a bolt centre, 11.17 mm outside the zone) | 4.67 (flat web, 67.23 mm from a bolt centre, 43.37 mm outside the zone) | 48.2 (bend, 15.92 mm from a bolt centre, below the floor of the zone, 2.08 mm inside its rim) |
| 4/95 | bracket face | 14.7 (bend, 16.79 mm from a bolt centre, below the floor of the zone, 1.21 mm inside its rim) | 42.6 (folded edge, 32.77 mm from a bolt centre, 14.77 mm outside the zone) | 4.78 (flat web, 67.23 mm from a bolt centre, 43.37 mm outside the zone) | 42.4 (bend, 15.92 mm from a bolt centre, below the floor of the zone, 2.08 mm inside its rim) |
| 4/105 | hole walls | 12.3 (bend, 22.69 mm from a bolt centre, 4.69 mm outside the zone) | 44.3 (folded edge, 29.08 mm from a bolt centre, 11.08 mm outside the zone) | 4.82 (flat web, 66.31 mm from a bolt centre, 43.22 mm outside the zone) | 51.7 (bend, 19.73 mm from a bolt centre, 1.52 mm outside the zone) |
| 4/105 | washers | 12.4 (bend, 22.69 mm from a bolt centre, 4.69 mm outside the zone) | 43.2 (folded edge, 29.08 mm from a bolt centre, 11.08 mm outside the zone) | 4.67 (flat web, 66.31 mm from a bolt centre, 43.22 mm outside the zone) | 46.9 (bend, 20.54 mm from a bolt centre, 2.54 mm outside the zone) |
| 4/105 | bracket face | 13.1 (bend, 22.69 mm from a bolt centre, 4.69 mm outside the zone) | 42.7 (folded edge, 33.15 mm from a bolt centre, 15.15 mm outside the zone) | 4.77 (flat web, 67.61 mm from a bolt centre, 43.6 mm outside the zone) | 40.3 (bend, 21.12 mm from a bolt centre, 3.12 mm outside the zone) |
| 4/115 | hole walls | 11.8 (bend, 27.12 mm from a bolt centre, 9.12 mm outside the zone) | 45.3 (folded edge, 32.8 mm from a bolt centre, 14.8 mm outside the zone) | 4.83 (flat web, 68.61 mm from a bolt centre, 44.19 mm outside the zone) | 46.2 (flat web, 18.17 mm from a bolt centre, 0.17 mm outside the zone) |
| 4/115 | washers | 11.6 (bend, 29.62 mm from a bolt centre, 11.62 mm outside the zone) | 44.4 (folded edge, 32.8 mm from a bolt centre, 14.8 mm outside the zone) | 4.78 (flat web, 18.34 mm from a bolt centre, 0.23 mm outside the zone) | 45 (flat web, 18.15 mm from a bolt centre, 0.15 mm outside the zone) |
| 4/115 | bracket face | 11.9 (bend, 27.12 mm from a bolt centre, 9.12 mm outside the zone) | 43.5 (folded edge, 35.45 mm from a bolt centre, 17.45 mm outside the zone) | 4.78 (flat web, 68.61 mm from a bolt centre, 44.19 mm outside the zone) | 38.2 (bend, 25.89 mm from a bolt centre, 7.89 mm outside the zone) |
| 4/125 | hole walls | 11.7 (bend, 30.51 mm from a bolt centre, 12.51 mm outside the zone) | 46.4 (folded edge, 37.1 mm from a bolt centre, 19.1 mm outside the zone) | 4.81 (flat web, 68.2 mm from a bolt centre, 44.1 mm outside the zone) | 45.2 (flat web, 18.03 mm from a bolt centre, 0.03 mm outside the zone) |
| 4/125 | washers | 11.4 (bend, 32.51 mm from a bolt centre, 14.51 mm outside the zone) | 45.6 (folded edge, 37.1 mm from a bolt centre, 19.1 mm outside the zone) | 4.75 (flat web, 18.49 mm from a bolt centre, 0.05 mm outside the zone) | 49 (flat web, 18.11 mm from a bolt centre, 0.11 mm outside the zone) |
| 4/125 | bracket face | 11.3 (bend, 32.51 mm from a bolt centre, 14.51 mm outside the zone) | 44.8 (folded edge, 39.48 mm from a bolt centre, 21.48 mm outside the zone) | 4.8 (flat web, 68.1 mm from a bolt centre, 43.67 mm outside the zone) | 42.9 (flat web, 18.11 mm from a bolt centre, 0.11 mm outside the zone) |
| 5/95 | hole walls | 8.82 (bend, 17.01 mm from a bolt centre, below the floor of the zone, 2.99 mm inside its rim) | 33.6 (folded edge, 27.73 mm from a bolt centre, 7.73 mm outside the zone) | 3.68 (flat web, 68.32 mm from a bolt centre, 42.71 mm outside the zone) | 38 (bend, 15.01 mm from a bolt centre, below the floor of the zone, 5.9 mm inside its rim) |
| 5/95 | washers | 10.5 (bend, 15.05 mm from a bolt centre, below the floor of the zone, 4.95 mm inside its rim) | 32.4 (folded edge, 30.1 mm from a bolt centre, 10.1 mm outside the zone) | 3.61 (flat web, 256.13 mm from a bolt centre, 235.91 mm outside the zone) | 33.4 (bend, 14.05 mm from a bolt centre, below the floor of the zone, 5.95 mm inside its rim) |
| 5/95 | bracket face | 10.6 (bend, 14.39 mm from a bolt centre, below the floor of the zone, 5.61 mm inside its rim) | 32.8 (folded edge, 32.54 mm from a bolt centre, 12.54 mm outside the zone) | 3.68 (flat web, 67.29 mm from a bolt centre, 40.79 mm outside the zone) | 30.5 (bend, 15.07 mm from a bolt centre, below the floor of the zone, 4.93 mm inside its rim) |
| 5/105 | hole walls | 8.28 (bend, 21.27 mm from a bolt centre, 1.27 mm outside the zone) | 34 (folded edge, 28.72 mm from a bolt centre, 8.72 mm outside the zone) | 3.66 (flat web, 66.76 mm from a bolt centre, 42.18 mm outside the zone) | 35.4 (bend, 19.05 mm from a bolt centre, below the floor of the zone, 0.95 mm inside its rim) |
| 5/105 | washers | 8.66 (bend, 21.86 mm from a bolt centre, 1.86 mm outside the zone) | 33 (folded edge, 30.73 mm from a bolt centre, 10.73 mm outside the zone) | 3.55 (flat web, 66.76 mm from a bolt centre, 42.18 mm outside the zone) | 31.4 (bend, 19.43 mm from a bolt centre, below the floor of the zone, 0.57 mm inside its rim) |
| 5/105 | bracket face | 9.13 (bend, 21.27 mm from a bolt centre, 1.27 mm outside the zone) | 32.7 (folded edge, 33.94 mm from a bolt centre, 13.94 mm outside the zone) | 3.63 (flat web, 67.84 mm from a bolt centre, 41.28 mm outside the zone) | 26.9 (bend, 19.85 mm from a bolt centre, below the floor of the zone, 0.15 mm inside its rim) |
| 5/115 | hole walls | 8.03 (bend, 28.41 mm from a bolt centre, 8.41 mm outside the zone) | 34.7 (folded edge, 32.41 mm from a bolt centre, 12.41 mm outside the zone) | 3.65 (flat web, 67.39 mm from a bolt centre, 41.29 mm outside the zone) | 34.4 (bend, 24.08 mm from a bolt centre, 0.49 mm outside the zone) |
| 5/115 | washers | 8.1 (bend, 28.41 mm from a bolt centre, 8.41 mm outside the zone) | 33.8 (folded edge, 32.41 mm from a bolt centre, 12.41 mm outside the zone) | 3.54 (flat web, 67.39 mm from a bolt centre, 41.29 mm outside the zone) | 31.2 (bend, 22.79 mm from a bolt centre, 0.46 mm outside the zone) |
| 5/115 | bracket face | 8.42 (bend, 28.41 mm from a bolt centre, 8.41 mm outside the zone) | 33.1 (folded edge, 36.05 mm from a bolt centre, 16.05 mm outside the zone) | 3.61 (flat web, 67.39 mm from a bolt centre, 41.29 mm outside the zone) | 25.8 (bend, 24.8 mm from a bolt centre, 4.8 mm outside the zone) |
| 5/125 | hole walls | 7.94 (bend, 31.3 mm from a bolt centre, 11.3 mm outside the zone) | 35.4 (folded edge, 36.4 mm from a bolt centre, 16.4 mm outside the zone) | 3.63 (flat web, 69.17 mm from a bolt centre, 42.99 mm outside the zone) | 31.2 (flat web, 20.25 mm from a bolt centre, 0.25 mm outside the zone) |
| 5/125 | washers | 7.73 (bend, 31.3 mm from a bolt centre, 11.3 mm outside the zone) | 34.7 (folded edge, 36.4 mm from a bolt centre, 16.4 mm outside the zone) | 3.54 (flat web, 69.17 mm from a bolt centre, 42.99 mm outside the zone) | 30.1 (flat web, 20.14 mm from a bolt centre, 0.14 mm outside the zone) |
| 5/125 | bracket face | 7.89 (bend, 31.3 mm from a bolt centre, 11.3 mm outside the zone) | 33.8 (folded edge, 37.93 mm from a bolt centre, 17.93 mm outside the zone) | 3.6 (flat web, 68.05 mm from a bolt centre, 41.55 mm outside the zone) | 26.2 (flat web, 20.14 mm from a bolt centre, 0.14 mm outside the zone) |

## Against the sizing study

| Candidate, washer joint | Repeats, of the sizing study | Level | Same node and element counts | Same node positions | Same deck | Largest difference of the travel per unit load | Largest difference of a station value per unit load |
|---|---|---|---|---|---|---|---|
| 4/95 | 4/40 | coarse | yes | yes | yes | none | none (32 of 32 at the same node) |
| 4/95 | 4/40 | fine | yes | yes | yes | none | none (32 of 32 at the same node) |
| 5/95 | 5/40 | coarse | yes | yes | yes | none | none (32 of 32 at the same node) |
| 5/95 | 5/40 | fine | yes | yes | yes | none | none (32 of 32 at the same node) |

## The bent strip

| Sheet, mm | Inside radius, mm | Size in the bend, mm | Level | Nodes | Mean stress on the inside surface over the exact value |
|---|---|---|---|---|---|
| 4 | 6 | 2 | coarse | 2,021 | 0.957 |
| 4 | 6 | 1.333 | fine | 4,872 | 0.971 |
| 5 | 7.5 | 2.5 | coarse | 1,414 | 0.973 |
| 5 | 7.5 | 1.667 | fine | 3,299 | 0.978 |

The limit is 10 % at the fine level: met for every sheet thickness. The strip ran with the stamp of the runs.

## What this does not show

No specimen was measured. The interfaces are assumptions and photo estimates. Sheet thickness, edge depth, pad height and inside radius are choices of the concept; whether the car leaves room for a taller pad is not known. The three joints are idealisations: no bolt, preload, contact or friction is modelled, what the face of the real bracket covers is not known, and the real joint need not lie between them in every respect. The zone around the bolted joint is left out in every run, so that under the two joints that leave the web between the bolts free, what that web carries is not read. A bend is modelled as drawn: no thinning, no residual stress and no work hardening from the bending; how an edge would be formed along a rounded outline is not examined. Buckling of these candidates is not examined; the buckling study covers a pad of 95 mm only. Joints at the ends are idealised: no weld, tube or contact is modelled. Linear statics only. Convergence is judged between two mesh levels. One support and the study values of the interfaces only. The screening limits are declared values on a placeholder yield, and the fatigue screening value of the criteria file is not applied. Nothing here establishes fit, strength, fatigue life or safety, and nothing may be manufactured from it.
