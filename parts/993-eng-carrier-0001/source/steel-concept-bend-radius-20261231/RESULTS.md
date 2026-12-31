# Results of the bend-radius study of the steel concept — 31 December 2026

> [!CAUTION]
> Concept study only. No specimen of 993 115 021 53 has been measured, the interfaces are
> assumptions and photo estimates, the inside radius of the bends is an assumption, and the
> joints are idealised. Nothing below supports fit, strength, fatigue life or manufacture.
> "Below" and "above" refer to declared screening limits, not to design allowables.

This page is written by [summarise.py](summarise.py) from [results/runs.json](results/runs.json),
[results/readings.json](results/readings.json) and [results/strip-check.json](results/strip-check.json).
The plan was frozen first: [plan.json](plan.json), SHA-256 `d9a200de695cdd09b12a6c266bae35f73936eda12f41289ca4cac184c0a7a04d`.
The stresses were read after the runs, by that script and by the rules of the plan.

Stresses are von Mises stresses in MPa. Positions are those before the bar is bent. "Inner" is the side
inside the channel the sheet forms: the face of the web the edges fold towards, the faces of the two
folded edges that look at each other, and the inside surface of a bend.

- † the value changed by 5 % or more from the coarse to the fine level: reported, not compared with anything.
- ‡ the value was read at a node of an element of poor quality (below 0.1).

## In short

- 9 of 9 planned runs ran. The frozen limits on the balance of forces, on the volume of the mesh and on the bent strip are all met: the balance closes within 2.96e-07, the volume of every mesh is within 0.011 % of the drawn solid, and the mean stress on the inside surface of the bent strip is 2.1 % to 4.4 % below the exact value.
- 127 of 128 station values per unit load changed by less than 5 % from the coarse to the fine level (not G, 3 mm, 1 kN·m about the crank direction, pad edge right (5.4 %)); at the extra level no station value of G, 4.5 mm moved by more than 1.6 %.
- Where the station value sits, over the 4 runs at the fine level: 1 kN down: 26 in a bend, 0 in a folded edge, 6 in the flat web; 1 kN front to back: 0 in a bend, 32 in a folded edge, 0 in the flat web; 1 kN along the bar: 3 in a bend, 16 in a folded edge, 13 in the flat web; 1 kN·m about the crank direction: 30 in a bend, 0 in a folded edge, 2 in the flat web.
- Station value over that of the shell model of 30 December, same outline, with the zone that model leaves out around a fold at 2 to 3 sheet thicknesses (in brackets: at 2.5, as that study reads it): 1 kN down: 1.02 to 1.59 (1.02 to 1.52); 1 kN front to back: 0.977 to 1.03 (0.977 to 1.03); 1 kN along the bar: 0.958 to 1.1 (0.958 to 1.1); 1 kN·m about the crank direction: 1.04 to 1.24 (1.04 to 1.24). 178 of 381 ratios lie between 0.95 and 1.05.
- Outline rounded over 30 mm: 3 of 31 station values depend on the inside radius (pad edge left under 1 kN down; pad edge right under 1 kN down; pad edge left under 1 kN·m about the crank direction); they differ by 6.4 % to 7.8 % between the smallest and the largest radius. Of the values per part of a strip, 27 of 92 do.
- Outline rounded over 15 mm instead of 30 mm, inside radius 4.5 mm: station value at the pad edge, as a multiple: 1 kN down: 1.09 to 1.12; 1 kN front to back: 1.21; 1 kN along the bar: 1.01 to 1.2; 1 kN·m about the crank direction: 1.08 to 1.1.
- 15 of 80 comparisons with a screening limit are above it; 6 come out differently from the shell model of the same outline, all above here and below there. Above at the highest load in every run: rough road down, launch first gear, fore aft 3g. 12 comparisons lie within 5 % of their limit.
- The largest stress in the field sits in a bend in 12 of 16 pairs of run and unit load, 16 to 21 mm from the nearest bolt centre; the bracket is rigid within 10 mm of each centre, and nodes within 16 mm of it are left out only down to 3 mm below the middle of the web.
- Under 1 kN·m about the crank direction that largest stress lies 3.4 to 5.6 mm below the middle of the web and 16.5 to 16.6 mm from a bolt centre in the 4 runs. Under 1 kN front to back it sits in a bend in 2 of 4 runs (G, 3 mm: 1.14 times the largest station value †; G, 4.5 mm: 1.02 times the largest station value).
- 0 of the values read (station, region, field and load-case values) sit at a node of an element of poor quality.

## What ran

- 9 runs with CalculiX 2.24 on meshes from Gmsh 5.0.0; 0 failed.
- Largest relative residual of forces and moments: 2.96e-07 (limit 1e-06): met.
- Volume of the mesh before the bar is bent against the drawn solid: within 0.011 % (limit 0.2 %): met.

| Run (outline, inside radius, level) | Size / size in the bends, mm | Nodes | Elements | Worst element quality | Elements below 0.1 | Mesh volume against the drawn solid | Balance of forces | Solver time, s |
|---|---|---|---|---|---|---|---|---|
| G, 3 mm, coarse | 4 / 1.5 | 234,983 | 119,599 | 0.15 | 0 | 0.003 % | 3e-07 | 144 |
| G, 4.5 mm, coarse | 4 / 1.5 | 253,411 | 129,244 | 0.15 | 0 | 0.002 % | 3e-07 | 167 |
| G, 6 mm, coarse | 4 / 1.5 | 272,854 | 139,416 | 0.15 | 0 | 0.010 % | 3e-07 | 182 |
| F, 4.5 mm, coarse | 4 / 1.5 | 254,693 | 129,862 | 0.17 | 0 | 0.004 % | 3e-07 | 161 |
| G, 3 mm, fine | 3 / 1 | 484,338 | 259,009 | 0.014 | 7 | 0.008 % | 3e-07 | 477 |
| G, 4.5 mm, fine | 3 / 1 | 538,804 | 290,284 | 0.17 | 0 | 0.011 % | 3e-07 | 617 |
| G, 6 mm, fine | 3 / 1 | 593,309 | 321,314 | 0.015 | 5 | 0.010 % | 3e-07 | 710 |
| F, 4.5 mm, fine | 3 / 1 | 538,560 | 289,555 | 0.18 | 0 | 0.011 % | 3e-07 | 569 |
| G, 4.5 mm, finest | 3 / 0.75 | 867,720 | 486,526 | 0.013 | 2 | 0.010 % | 3e-07 | 1274 |

## Independent checks

Reactions and the moment the bracket must hold, from statics, against every run:

| Quantity | Statics | Runs | Largest relative gap |
|---|---|---|---|
| down load: reaction at the left mount, N | 500 | 9 | 0 |
| down load: reaction at the right mount, N | 500 | 9 | 0 |
| down load: moment the bracket must hold about the bar, N·mm | 19,000 | 9 | 0 |
| fore-aft load: moment the bracket must hold about the bar, N·mm | -3,000 | 9 | 0 |
| load along the bar: reaction at the left mount along the bar, N | -1,000 | 9 | 0 |
| couple: reaction at the left mount, N | 1,337 | 9 | 3e-07 |
| couple: reaction at the right mount, N | -1,337 | 9 | 3e-07 |

Bent strip against the exact solution for a curved bar in pure bending: 6 mm wide, 3 mm thick, two legs of 15 mm joined by a quarter turn, Poisson's ratio 0.
Mean von Mises stress on the inside surface between 30 and 60 degrees of the bend, over the exact value there:

| Inside radius, mm | Size in the bend, mm | Nodes | Exact inside stress over a straight beam | Mean over exact (lowest to highest node) | Outside surface, mean over exact | Legs over a straight beam |
|---|---|---|---|---|---|---|
| 3 | 1.5 | 2,600 | 1.29 | 0.940 (0.745 to 0.999) | 1.013 | 0.997 to 1.003 |
| 3 | 1 | 6,575 | 1.29 | 0.956 (0.887 to 1.000) | 1.003 | 0.997 to 1.004 |
| 3 | 0.75 | 14,118 | 1.29 | 0.978 (0.931 to 1.009) | 1.000 | 0.998 to 1.001 |
| 4.5 | 1.5 | 2,651 | 1.2 | 0.962 (0.875 to 1.013) | 1.008 | 0.995 to 1.004 |
| 4.5 | 1 | 7,018 | 1.2 | 0.976 (0.918 to 1.010) | 1.008 | 0.994 to 1.006 |
| 4.5 | 0.75 | 14,757 | 1.2 | 0.985 (0.954 to 1.003) | 1.003 | 0.999 to 1.001 |
| 6 | 1.5 | 2,880 | 1.16 | 0.974 (0.933 to 1.003) | 1.010 | 0.999 to 1.000 |
| 6 | 1 | 7,325 | 1.16 | 0.979 (0.936 to 1.006) | 1.005 | 0.998 to 1.002 |
| 6 | 0.75 | 15,616 | 1.16 | 0.989 (0.957 to 1.010) | 1.003 | 0.998 to 1.002 |

The limit of the plan is 10 % on that mean at 1 mm in the bend. Radius 3 mm: met. Radius 4.5 mm: met. Radius 6 mm: met.
At that size the mean on the inside surface of the strip comes out 2.1 % to 4.4 % below the exact value, and its highest node 0.0 % to 1.0 % above it.

## Convergence from the coarse to the fine level

Travel of the bracket per unit load (limit on the change 1 %):

| Run | 1 kN down | 1 kN front to back | 1 kN along the bar | 1 kN·m about the crank direction |
|---|---|---|---|---|
| G, 3 mm | 6.489e-05 (0.09 %) | 0.0004424 (0.07 %) | 9.634e-06 (0.16 %) | 5.16e-10 (0.42 %) |
| G, 4.5 mm | 6.573e-05 (0.00 %) | 0.0004421 (0.06 %) | 9.742e-06 (0.06 %) | 5.177e-10 (0.30 %) |
| G, 6 mm | 6.661e-05 (0.07 %) | 0.0004416 (0.10 %) | 9.85e-06 (0.03 %) | 5.199e-10 (0.07 %) |
| F, 4.5 mm | 6.614e-05 (0.02 %) | 0.0004483 (0.01 %) | 9.776e-06 (0.14 %) | 5.208e-10 (0.22 %) |

Travel in mm per N, or in rad per N·mm for the couple, at the fine level, with its change from the coarse level.

- Station values: 127 of 128 changed by less than 5 %. Not converged: G, 3 mm, 1 kN·m about the crank direction, pad edge right (5.4 %).
- Values per region of a strip: 380 of 384 changed by less than 5 %; the others carry † in the tables below.

## Stress per unit load at the stations

Largest von Mises stress in a strip of 4 mm either side of each station, at the fine level, with nothing left out
at the folds. Left out, as in the study of 30 December: nodes within 16 mm of a bolt centre and no deeper than 3 mm below the middle of the web, and the last 18 mm of the sheet at each end.

### 1 kN down

| Station | G, 3 mm | G, 4.5 mm | G, 6 mm | F, 4.5 mm | Between the smallest and the largest radius | F over G | Where (G, 4.5 mm) |
|---|---|---|---|---|---|---|---|
| pad edge left | 19 | 17.9 | 17.5 | 19.6 | 7.8 % depends | 1.09 | upper bend, inside surface, 37° from the web |
| pad edge right | 18.6 | 17.8 | 17.4 | 19.9 | 6.4 % depends | 1.12 | upper bend, inside surface, 42° from the web |
| lean start left | 15 | 14.6 | 14.5 | 14.5 | 3.5 % | 0.989 | upper bend, inside surface, 16° from the web |
| lean start right | 15 | 14.7 | 14.4 | 14.4 | 3.9 % | 0.985 | upper bend, inside surface, 17° from the web |
| arm mid left | 9.5 | 9.54 | 9.59 | 9.61 | 1.0 % | 1.01 | upper bend, outside surface, 61° from the web |
| arm mid right | 9.49 | 9.54 | 9.59 | 9.61 | 1.0 % | 1.01 | upper bend, outside surface, 63° from the web |
| arm outer left | 5.54 | 5.57 | 5.62 | 5.57 | 1.4 % | 1 | web, inner face, 25 mm inside the lower outline |
| arm outer right | 5.59 | 5.58 | 5.64 | 5.58 | 0.8 % | 0.999 | web, inner face, 26 mm inside the lower outline |

Largest value in each part of the strip: flat web / bend / folded edge.

| Station | G, 3 mm | G, 4.5 mm | G, 6 mm | F, 4.5 mm |
|---|---|---|---|---|
| pad edge left | 15.3 / 19 / 15 | 14.6 / 17.9 / 14.4 | 14 / 17.5 / 14 | 15.9 / 19.6 / 15.5 |
| pad edge right | 15.4 / 18.6 / 15.1 | 14.5 / 17.8 / 14.4 | 14 / 17.4 / 14 | 15.7 / 19.9 / 15.3 |
| lean start left | 13.8 / 15 / 12.2 | 13.5 / 14.6 / 11.8 | 13.2 / 14.5 / 11.4 | 13.5 / 14.5 / 12.2 |
| lean start right | 13.8 / 15 / 12.1 | 13.5 / 14.7 / 11.8 | 13.2 / 14.4 / 11.5 | 13.5 / 14.4 / 12.2 |
| arm mid left | 8.45 / 9.5 / 9.19 | 8.18 / 9.54 / 9.15 | 7.99 / 9.59 / 9.12 | 8.29 / 9.61 / 9.21 |
| arm mid right | 8.44 / 9.49 / 9.18 | 8.2 / 9.54 / 9.15 | 7.97 / 9.59 / 9.14 | 8.29 / 9.61 / 9.18 |
| arm outer left | 5.52 / 5.54 / 4.68 | 5.57 / 5.47 / 4.7 | 5.62 / 5.47 / 4.71 | 5.57 / 5.5 / 4.74 |
| arm outer right | 5.51 / 5.59 / 4.67 | 5.58 / 5.48 / 4.69 | 5.64 / 5.47 / 4.72 | 5.58 / 5.47 / 4.75 |

### 1 kN front to back

| Station | G, 3 mm | G, 4.5 mm | G, 6 mm | F, 4.5 mm | Between the smallest and the largest radius | F over G | Where (G, 4.5 mm) |
|---|---|---|---|---|---|---|---|
| pad edge left | 59.6 | 59.4 | 59.2 | 71.7 | 0.6 % | 1.21 | upper folded edge, inner face, at its free edge |
| pad edge right | 59.6 | 59.5 | 59.1 | 71.8 | 0.9 % | 1.21 | upper folded edge, inner face, at its free edge |
| lean start left | 45.4 | 45.4 | 45.3 | 48.5 | 0.3 % | 1.07 | lower folded edge, inner face, at its free edge |
| lean start right | 45.5 | 45.5 | 45.2 | 48.4 | 0.7 % | 1.06 | lower folded edge, inner face, at its free edge |
| arm mid left | 26.4 | 26.4 | 26.5 | 26.5 | 0.3 % | 1 | lower folded edge, outer face, at its free edge |
| arm mid right | 26.4 | 26.5 | 26.5 | 26.5 | 0.6 % | 1 | lower folded edge, outer face, at its free edge |
| arm outer left | 12.1 | 12.1 | 12.2 | 12.2 | 0.8 % | 1.01 | lower folded edge, outer face, at its free edge |
| arm outer right | 12.1 | 12.1 | 12.2 | 12.2 | 0.8 % | 1 | lower folded edge, outer face, at its free edge |

Largest value in each part of the strip: flat web / bend / folded edge.

| Station | G, 3 mm | G, 4.5 mm | G, 6 mm | F, 4.5 mm |
|---|---|---|---|---|
| pad edge left | 35.3 / 51.2 / 59.6 | 32.4 / 46 / 59.4 | 29.7 / 43.3 / 59.2 | 35.1 / 51.1 / 71.7 |
| pad edge right | 35.3 / 51.3 † / 59.6 | 32.6 / 45.6 / 59.5 | 29.7 / 43.3 / 59.1 | 35.3 / 51.4 / 71.8 |
| lean start left | 32.1 / 37.7 / 45.4 | 30.5 / 34.9 / 45.4 | 28.9 / 31.6 / 45.3 | 30.8 / 35.3 / 48.5 |
| lean start right | 32.1 / 38.2 / 45.5 | 30.3 / 34 / 45.5 | 28.7 / 31.4 † / 45.2 | 30.7 / 34.2 / 48.4 |
| arm mid left | 12.2 / 12 / 26.4 | 12.3 / 12.2 / 26.4 | 12.4 / 12.3 / 26.5 | 12.3 / 12.2 / 26.5 |
| arm mid right | 12.2 / 12 / 26.4 | 12.3 / 12.2 / 26.5 | 12.4 / 12.3 / 26.5 | 12.3 / 12.2 / 26.5 |
| arm outer left | 6.79 / 6.84 / 12.1 | 6.85 / 6.77 / 12.1 | 6.93 / 6.86 / 12.2 | 6.9 / 6.81 / 12.2 |
| arm outer right | 6.79 / 6.74 / 12.1 | 6.85 / 6.79 / 12.1 | 6.92 / 6.86 / 12.2 | 6.85 / 6.81 / 12.2 |

### 1 kN along the bar

| Station | G, 3 mm | G, 4.5 mm | G, 6 mm | F, 4.5 mm | Between the smallest and the largest radius | F over G | Where (G, 4.5 mm) |
|---|---|---|---|---|---|---|---|
| pad edge left | 5.42 | 5.4 | 5.39 | 5.43 | 0.6 % | 1.01 | web, outer face, 8 mm inside the lower outline |
| pad edge right | 5.99 | 6.05 | 6.09 | 7.27 | 1.6 % | 1.2 | upper folded edge, inner face, at its free edge |
| lean start left | 6.6 | 6.64 | 6.7 | 6.66 | 1.6 % | 1 | web, outer face, 39 mm inside the lower outline |
| lean start right | 4.57 | 4.64 | 4.7 | 4.75 | 2.8 % | 1.02 | upper folded edge, inner face, at its free edge |
| arm mid left | 4.92 | 4.98 | 5.05 | 4.99 | 2.6 % | 1 | lower bend, outside surface, 3° from the web |
| arm mid right | 2.57 | 2.6 | 2.64 | 2.58 | 2.8 % | 0.99 | upper folded edge, outer face, at its free edge |
| arm outer left | 5.41 | 5.51 | 5.63 | 5.51 | 4.0 % | 1 | web, outer face, 13 mm inside the lower outline |
| arm outer right | 1.15 | 1.17 | 1.19 | 1.16 | 3.4 % | 0.989 | upper folded edge, outer face, at its free edge |

Largest value in each part of the strip: flat web / bend / folded edge.

| Station | G, 3 mm | G, 4.5 mm | G, 6 mm | F, 4.5 mm |
|---|---|---|---|---|
| pad edge left | 5.42 / 5.23 / 3.94 | 5.4 / 5.28 / 3.9 | 5.39 / 5.32 / 3.85 | 5.43 / 5.29 / 4.5 |
| pad edge right | 3.2 / 5.05 † / 5.99 | 2.88 / 4.58 / 6.05 | 2.64 / 4.41 / 6.09 | 3.24 / 5.15 / 7.27 |
| lean start left | 6.6 / 6.1 / 4.78 | 6.64 / 6.13 / 4.76 | 6.7 / 6.19 / 4.74 | 6.66 / 6.13 / 5.02 |
| lean start right | 3.02 / 3.67 / 4.57 | 2.86 / 3.29 / 4.64 | 2.74 / 3.08 / 4.7 | 2.89 / 3.29 / 4.75 |
| arm mid left | 4.92 / 4.92 / 3.8 | 4.98 / 4.98 / 3.62 | 5.05 / 5.05 / 3.66 | 4.99 / 4.99 / 3.64 |
| arm mid right | 1.22 / 1.21 / 2.57 | 1.25 / 1.24 / 2.6 | 1.27 / 1.27 / 2.64 | 1.24 / 1.24 / 2.58 |
| arm outer left | 5.41 / 5.35 / 4.14 | 5.51 / 5.47 / 3.93 | 5.63 / 5.6 / 3.72 | 5.51 / 5.48 / 3.92 |
| arm outer right | 0.664 / 0.657 / 1.15 | 0.678 / 0.675 / 1.17 | 0.693 / 0.689 / 1.19 | 0.676 / 0.674 / 1.16 |

### 1 kN·m about the crank direction

| Station | G, 3 mm | G, 4.5 mm | G, 6 mm | F, 4.5 mm | Between the smallest and the largest radius | F over G | Where (G, 4.5 mm) |
|---|---|---|---|---|---|---|---|
| pad edge left | 45.8 | 43.6 | 42.3 | 47.3 | 7.6 % depends | 1.08 | upper bend, inside surface, 64° from the web |
| pad edge right | 45.3 † | 43.4 | 42.3 | 47.7 | not compared | 1.1 | upper bend, inside surface, 59° from the web |
| lean start left | 36.9 | 36.3 | 36.1 | 36.5 | 2.2 % | 1 | upper bend, inside surface, 16° from the web |
| lean start right | 36.9 | 36.4 | 36.1 | 36.4 | 2.3 % | 1 | upper bend, inside surface, 17° from the web |
| arm mid left | 26.7 | 26.6 | 26.6 | 26.9 | 0.5 % | 1.01 | upper bend, outside surface, 61° from the web |
| arm mid right | 26.7 | 26.6 | 26.6 | 26.8 | 0.4 % | 1.01 | upper bend, outside surface, 57° from the web |
| arm outer left | 15.3 | 15 | 15 | 15.1 | 2.1 % | 1.01 | upper bend, inside surface, 15° from the web |
| arm outer right | 15.5 | 15 | 15 | 15.1 | 2.8 % | 1 | upper bend, inside surface, 10° from the web |

Largest value in each part of the strip: flat web / bend / folded edge.

| Station | G, 3 mm | G, 4.5 mm | G, 6 mm | F, 4.5 mm |
|---|---|---|---|---|
| pad edge left | 36 / 45.8 / 39.1 | 34.3 / 43.6 / 38.1 | 33.3 / 42.3 / 37.5 | 36.8 / 47.3 / 40.7 |
| pad edge right | 36.2 / 45.3 † / 39 | 34.1 / 43.4 / 38.1 | 32.9 / 42.3 / 37.5 | 36.6 / 47.7 / 40.3 |
| lean start left | 35 / 36.9 / 31.5 | 34.9 / 36.3 / 30.1 | 34.8 / 36.1 / 29.3 | 34.8 / 36.5 / 31.1 |
| lean start right | 34.9 / 36.9 / 31.4 | 34.9 / 36.4 / 30.2 | 34.8 / 36.1 / 29.2 | 34.9 / 36.4 / 31 |
| arm mid left | 23.9 / 26.7 / 25.6 | 23 / 26.6 / 25.3 | 22.3 / 26.6 / 25.1 | 23.3 / 26.9 / 25.5 |
| arm mid right | 23.9 / 26.7 / 25.6 | 23.1 / 26.6 / 25.3 | 22.3 / 26.6 / 25.1 | 23.3 / 26.8 / 25.4 |
| arm outer left | 14.7 / 15.3 / 13.4 | 14.8 / 15 / 13.3 | 15 / 14.9 / 13.2 | 14.8 / 15.1 / 13.5 |
| arm outer right | 14.7 / 15.5 / 13.4 | 14.9 / 15 / 13.3 | 15 / 14.9 / 13.2 | 14.9 / 15.1 / 13.4 |

## How far the values move with the inside radius

Outline rounded over 30 mm, inside radii 3 / 4.5 / 6 mm. A converged value is said to depend on the radius when its values at the smallest and the largest radius differ by more than 5 % of the larger one.

- Station values: 3 of 31 compared depend on the radius.
- Values per region: 27 of 92 compared depend on the radius.

Values per region that depend on the radius:

| Unit load | Station | Part of the strip | 3 mm | 4.5 mm | 6 mm | Difference |
|---|---|---|---|---|---|---|
| 1 kN down | pad edge left | flat web | 15.3 | 14.6 | 14 | 8.4 % |
| 1 kN down | pad edge left | bend | 19 | 17.9 | 17.5 | 7.8 % |
| 1 kN down | pad edge left | folded edge | 15 | 14.4 | 14 | 6.7 % |
| 1 kN down | pad edge right | flat web | 15.4 | 14.5 | 14 | 9.2 % |
| 1 kN down | pad edge right | bend | 18.6 | 17.8 | 17.4 | 6.4 % |
| 1 kN down | pad edge right | folded edge | 15.1 | 14.4 | 14 | 7.2 % |
| 1 kN down | lean start left | folded edge | 12.2 | 11.8 | 11.4 | 5.9 % |
| 1 kN down | lean start right | folded edge | 12.1 | 11.8 | 11.5 | 5.7 % |
| 1 kN down | arm mid left | flat web | 8.45 | 8.18 | 7.99 | 5.5 % |
| 1 kN down | arm mid right | flat web | 8.44 | 8.2 | 7.97 | 5.5 % |
| 1 kN front to back | pad edge left | flat web | 35.3 | 32.4 | 29.7 | 16.0 % |
| 1 kN front to back | pad edge left | bend | 51.2 | 46 | 43.3 | 15.4 % |
| 1 kN front to back | pad edge right | flat web | 35.3 | 32.6 | 29.7 | 15.9 % |
| 1 kN front to back | lean start left | flat web | 32.1 | 30.5 | 28.9 | 10.0 % |
| 1 kN front to back | lean start left | bend | 37.7 | 34.9 | 31.6 | 16.3 % |
| 1 kN front to back | lean start right | flat web | 32.1 | 30.3 | 28.7 | 10.6 % |
| 1 kN along the bar | pad edge right | flat web | 3.2 | 2.88 | 2.64 | 17.5 % |
| 1 kN along the bar | lean start right | flat web | 3.02 | 2.86 | 2.74 | 9.3 % |
| 1 kN along the bar | lean start right | bend | 3.67 | 3.29 | 3.08 | 16.1 % |
| 1 kN along the bar | arm outer left | folded edge | 4.14 | 3.93 | 3.72 | 10.2 % |
| 1 kN·m about the crank direction | pad edge left | flat web | 36 | 34.3 | 33.3 | 7.6 % |
| 1 kN·m about the crank direction | pad edge left | bend | 45.8 | 43.6 | 42.3 | 7.6 % |
| 1 kN·m about the crank direction | pad edge right | flat web | 36.2 | 34.1 | 32.9 | 9.1 % |
| 1 kN·m about the crank direction | lean start left | folded edge | 31.5 | 30.1 | 29.3 | 7.0 % |
| 1 kN·m about the crank direction | lean start right | folded edge | 31.4 | 30.2 | 29.2 | 7.1 % |
| 1 kN·m about the crank direction | arm mid left | flat web | 23.9 | 23 | 22.3 | 6.9 % |
| 1 kN·m about the crank direction | arm mid right | flat web | 23.9 | 23.1 | 22.3 | 6.7 % |

## Against the shell model of 30 December

Station value of this model over the station value of the shell model of the same outline on its 2 mm mesh.
The shell model reads no stress within a zone around each fold line; its value is taken with that zone at 2 / 2.5 / 3 sheet thicknesses. Each cell gives the ratio at 2.5 thicknesses and, in brackets, the ratios at 2 and 3.
A ratio between 0.95 and 1.05 is called agreement; no limit is set on it.

- 178 of 381 ratios are in agreement. All 381 run from 0.958 to 1.59; with the zone at 2.5 thicknesses, as the shell study reads it, from 0.958 to 1.52.
- 1 kN down: 24 of 96 in agreement; all 96 run from 1.02 to 1.59, and from 1.02 to 1.52 at 2.5 thicknesses.
- 1 kN front to back: 96 of 96 in agreement; all 96 run from 0.977 to 1.03, and from 0.977 to 1.03 at 2.5 thicknesses.
- 1 kN along the bar: 40 of 96 in agreement; all 96 run from 0.958 to 1.1, and from 0.958 to 1.1 at 2.5 thicknesses.
- 1 kN·m about the crank direction: 18 of 93 in agreement; all 93 run from 1.04 to 1.24, and from 1.04 to 1.24 at 2.5 thicknesses.
- Shell values: [steel-concept-20261230/results/summary.json](../steel-concept-20261230/results/summary.json), SHA-256 `52b1ba5bdc65cc17b262bba31e20cad7f89d2cb79241eb3a0beefc0e32be5ad5`.

1 kN down:

| Station | G, 3 mm | G, 4.5 mm | G, 6 mm | F, 4.5 mm |
|---|---|---|---|---|
| pad edge left | 1.52 (1.46, 1.59) | 1.44 (1.38, 1.51) | 1.41 (1.35, 1.47) | 1.47 (1.41, 1.52) |
| pad edge right | 1.50 (1.43, 1.56) | 1.44 (1.37, 1.50) | 1.40 (1.34, 1.47) | 1.50 (1.43, 1.56) |
| lean start left | 1.28 (1.23, 1.32) | 1.25 (1.20, 1.29) | 1.23 (1.19, 1.28) | 1.23 (1.20, 1.28) |
| lean start right | 1.27 (1.24, 1.33) | 1.25 (1.21, 1.30) | 1.22 (1.19, 1.28) | 1.24 (1.19, 1.28) |
| arm mid left | 1.16 (1.12, 1.20) | 1.16 (1.13, 1.20) | 1.17 (1.14, 1.21) | 1.16 (1.14, 1.20) |
| arm mid right | 1.15 (1.12, 1.18) | 1.16 (1.12, 1.19) | 1.17 (1.13, 1.20) | 1.16 (1.13, 1.20) |
| arm outer left | 1.02 (1.02, 1.02) | 1.02 (1.02, 1.02) | 1.03 (1.03, 1.03) | 1.02 (1.02, 1.02) |
| arm outer right | 1.03 (1.03, 1.03) | 1.02 (1.02, 1.02) | 1.03 (1.03, 1.03) | 1.02 (1.02, 1.02) |

1 kN front to back:

| Station | G, 3 mm | G, 4.5 mm | G, 6 mm | F, 4.5 mm |
|---|---|---|---|---|
| pad edge left | 0.98 (0.98, 0.98) | 0.98 (0.98, 0.98) | 0.98 (0.98, 0.98) | 0.99 (0.99, 0.99) |
| pad edge right | 0.99 (0.99, 0.99) | 0.98 (0.98, 0.98) | 0.98 (0.98, 0.98) | 0.99 (0.99, 0.99) |
| lean start left | 0.99 (0.99, 0.99) | 0.99 (0.99, 0.99) | 0.98 (0.98, 0.98) | 1.03 (1.03, 1.03) |
| lean start right | 0.99 (0.99, 0.99) | 0.99 (0.99, 0.99) | 0.98 (0.98, 0.98) | 1.03 (1.03, 1.03) |
| arm mid left | 0.99 (0.99, 0.99) | 1.00 (1.00, 1.00) | 1.00 (1.00, 1.00) | 1.00 (1.00, 1.00) |
| arm mid right | 0.99 (0.99, 0.99) | 1.00 (1.00, 1.00) | 1.00 (1.00, 1.00) | 1.00 (1.00, 1.00) |
| arm outer left | 1.00 (1.00, 1.00) | 1.00 (1.00, 1.00) | 1.01 (1.01, 1.01) | 1.00 (1.00, 1.00) |
| arm outer right | 1.00 (1.00, 1.00) | 1.00 (1.00, 1.00) | 1.01 (1.01, 1.01) | 1.00 (1.00, 1.00) |

1 kN along the bar:

| Station | G, 3 mm | G, 4.5 mm | G, 6 mm | F, 4.5 mm |
|---|---|---|---|---|
| pad edge left | 0.96 (0.96, 0.96) | 0.96 (0.96, 0.96) | 0.96 (0.96, 0.96) | 0.96 (0.96, 0.96) |
| pad edge right | 1.04 (1.04, 1.04) | 1.05 (1.05, 1.05) | 1.06 (1.06, 1.06) | 1.06 (1.06, 1.06) |
| lean start left | 1.01 (1.01, 1.01) | 1.02 (1.02, 1.02) | 1.03 (1.03, 1.03) | 1.02 (1.02, 1.02) |
| lean start right | 1.04 (1.04, 1.04) | 1.06 (1.06, 1.06) | 1.07 (1.07, 1.07) | 1.10 (1.10, 1.10) |
| arm mid left | 1.04 (1.04, 1.04) | 1.05 (1.05, 1.05) | 1.07 (1.06, 1.07) | 1.05 (1.05, 1.05) |
| arm mid right | 1.05 (1.05, 1.05) | 1.06 (1.06, 1.06) | 1.08 (1.08, 1.08) | 1.07 (1.07, 1.07) |
| arm outer left | 1.05 (1.05, 1.05) | 1.07 (1.07, 1.07) | 1.09 (1.09, 1.09) | 1.07 (1.07, 1.07) |
| arm outer right | 1.06 (1.06, 1.06) | 1.07 (1.07, 1.07) | 1.09 (1.09, 1.09) | 1.07 (1.07, 1.07) |

1 kN·m about the crank direction:

| Station | G, 3 mm | G, 4.5 mm | G, 6 mm | F, 4.5 mm |
|---|---|---|---|---|
| pad edge left | 1.19 (1.19, 1.19) | 1.13 (1.13, 1.13) | 1.10 (1.10, 1.10) | 1.22 (1.22, 1.22) |
| pad edge right | not compared | 1.14 (1.14, 1.14) | 1.11 (1.11, 1.11) | 1.24 (1.24, 1.24) |
| lean start left | 1.14 (1.11, 1.16) | 1.12 (1.10, 1.14) | 1.11 (1.09, 1.14) | 1.12 (1.09, 1.15) |
| lean start right | 1.14 (1.11, 1.16) | 1.12 (1.10, 1.14) | 1.11 (1.09, 1.13) | 1.12 (1.09, 1.14) |
| arm mid left | 1.15 (1.11, 1.20) | 1.15 (1.10, 1.20) | 1.15 (1.10, 1.19) | 1.15 (1.11, 1.20) |
| arm mid right | 1.15 (1.10, 1.18) | 1.14 (1.10, 1.18) | 1.14 (1.10, 1.18) | 1.15 (1.11, 1.20) |
| arm outer left | 1.06 (1.06, 1.06) | 1.04 (1.04, 1.04) | 1.04 (1.04, 1.04) | 1.05 (1.05, 1.05) |
| arm outer right | 1.07 (1.07, 1.07) | 1.04 (1.04, 1.04) | 1.04 (1.04, 1.04) | 1.04 (1.04, 1.04) |

Travel of the bracket per unit load over that of the shell model (reported, no limit: a bend takes material away from the corner):

| Run | 1 kN down | 1 kN front to back | 1 kN along the bar | 1 kN·m about the crank direction |
|---|---|---|---|---|
| G, 3 mm | 1.03 | 0.9889 | 1.019 | 0.9742 |
| G, 4.5 mm | 1.043 | 0.9883 | 1.03 | 0.9776 |
| G, 6 mm | 1.057 | 0.9871 | 1.042 | 0.9817 |
| F, 4.5 mm | 1.043 | 0.9871 | 1.03 | 0.9785 |

## Load cases against the screening limits

The load cases of the study of 30 December ([loads-v2.json](../steel-concept-20261230/loads-v2.json)), combined from the
stress fields of the unit loads at every node. For each case: the largest station value that changed by less than 5 % from the coarse to the fine level,
against 140 MPa for a service case and 350 MPa for an abuse case (declared screening limits; a pass is a screening result only).
The last two columns give the same reading of the shell model of the same outline, with its zone at 2.5 thicknesses: for information, not a comparison the plan names.

### G, 3 mm

| Case | Tier | Limit, MPa | Nominal load, MPa | At | Against the limit | Highest load, MPa | At | Against the limit | Shell model, nominal | Shell model, highest |
|---|---|---|---|---|---|---|---|---|---|---|
| static 1g | reference | — | 30.1 | pad edge left, bend | — | 49.8 | pad edge left, bend | — | 19.8 | 32.7 |
| rough road down | service | 140 | 136 | pad edge left, bend | below | 224 | pad edge left, bend | above | 88.9 | 147 |
| rough road up | service | 140 | 75.3 | pad edge left, bend | below | 125 | pad edge left, bend | below | 49.4 | 81.7 |
| launch first gear | service | 140 | 107 | pad edge left, bend | below | 153 | pad edge left, bend | above | 72.6 | 103 |
| cornering 1g | service | 140 | 31.8 | pad edge left, bend | below | 52.6 | pad edge left, bend | below | 25.5 | 42.2 |
| braking 1g | service | 140 | 73.1 | pad edge left, bend | below | 136 | pad edge right, folded edge | below | 72.2 | 137 |
| shock 6g down | abuse | 350 | 181 | pad edge left, bend | below | 299 | pad edge left, bend | below | 119 | 196 |
| shock 4g up | abuse | 350 | 121 | pad edge left, bend | below | 199 | pad edge left, bend | below | 79.1 | 131 |
| clutch engagement first gear | abuse | 350 | 207 | pad edge left, bend | below | 337 | pad edge left, bend | below | 138 | 226 |
| kerb 3g sideways | abuse | 350 | 46.8 | lean start left, bend | below | 77.3 | lean start left, bend | below | 43.3 | 71.6 |
| fore aft 3g | abuse | 350 | 183 | pad edge right, folded edge | below | 354 | pad edge right, folded edge | above | 185 | 358 |
| impact 11g | retention | — | 611 | pad edge right, folded edge | — | 1,200 | pad edge right, folded edge | — | 620 | 1,218 |

### G, 4.5 mm

| Case | Tier | Limit, MPa | Nominal load, MPa | At | Against the limit | Highest load, MPa | At | Against the limit | Shell model, nominal | Shell model, highest |
|---|---|---|---|---|---|---|---|---|---|---|
| static 1g | reference | — | 28.5 | pad edge left, bend | — | 47.1 | pad edge left, bend | — | 19.8 | 32.7 |
| rough road down | service | 140 | 128 | pad edge left, bend | below | 212 | pad edge left, bend | above | 88.9 | 147 |
| rough road up | service | 140 | 71.2 | pad edge left, bend | below | 118 | pad edge left, bend | below | 49.4 | 81.7 |
| launch first gear | service | 140 | 101 | pad edge left, bend | below | 145 | pad edge left, bend | above | 72.6 | 103 |
| cornering 1g | service | 140 | 33.6 | pad edge right, bend | below | 55.5 | pad edge right, bend | below | 25.5 | 42.2 |
| braking 1g | service | 140 | 71.8 | pad edge right, folded edge | below | 136 | pad edge right, folded edge | below | 72.2 | 137 |
| shock 6g down | abuse | 350 | 171 | pad edge left, bend | below | 283 | pad edge left, bend | below | 119 | 196 |
| shock 4g up | abuse | 350 | 114 | pad edge left, bend | below | 188 | pad edge left, bend | below | 79.1 | 131 |
| clutch engagement first gear | abuse | 350 | 196 | pad edge left, bend | below | 318 | pad edge left, bend | below | 138 | 226 |
| kerb 3g sideways | abuse | 350 | 46.9 | lean start left, bend | below | 77.6 | lean start left, bend | below | 43.3 | 71.6 |
| fore aft 3g | abuse | 350 | 183 | pad edge right, folded edge | below | 354 | pad edge right, folded edge | above | 185 | 358 |
| impact 11g | retention | — | 609 | pad edge right, folded edge | — | 1,197 | pad edge right, folded edge | — | 620 | 1,218 |

### G, 6 mm

| Case | Tier | Limit, MPa | Nominal load, MPa | At | Against the limit | Highest load, MPa | At | Against the limit | Shell model, nominal | Shell model, highest |
|---|---|---|---|---|---|---|---|---|---|---|
| static 1g | reference | — | 27.8 | pad edge left, bend | — | 46 | pad edge left, bend | — | 19.8 | 32.7 |
| rough road down | service | 140 | 125 | pad edge left, bend | below | 207 | pad edge left, bend | above | 88.9 | 147 |
| rough road up | service | 140 | 69.5 | pad edge left, bend | below | 115 | pad edge left, bend | below | 49.4 | 81.7 |
| launch first gear | service | 140 | 99 | pad edge left, bend | below | 141 | pad edge left, bend | above | 72.6 | 103 |
| cornering 1g | service | 140 | 32.7 | pad edge right, bend | below | 54 | pad edge right, bend | below | 25.5 | 42.2 |
| braking 1g | service | 140 | 72 | pad edge left, folded edge | below | 136 | pad edge left, folded edge | below | 72.2 | 137 |
| shock 6g down | abuse | 350 | 167 | pad edge left, bend | below | 276 | pad edge left, bend | below | 119 | 196 |
| shock 4g up | abuse | 350 | 111 | pad edge left, bend | below | 184 | pad edge left, bend | below | 79.1 | 131 |
| clutch engagement first gear | abuse | 350 | 191 | pad edge left, bend | below | 310 | pad edge left, bend | below | 138 | 226 |
| kerb 3g sideways | abuse | 350 | 47.3 | lean start left, bend | below | 78.2 | lean start left, bend | below | 43.3 | 71.6 |
| fore aft 3g | abuse | 350 | 182 | pad edge left, folded edge | below | 353 | pad edge left, folded edge | above | 185 | 358 |
| impact 11g | retention | — | 607 | pad edge left, folded edge | — | 1,192 | pad edge left, folded edge | — | 620 | 1,218 |

### F, 4.5 mm

| Case | Tier | Limit, MPa | Nominal load, MPa | At | Against the limit | Highest load, MPa | At | Against the limit | Shell model, nominal | Shell model, highest |
|---|---|---|---|---|---|---|---|---|---|---|
| static 1g | reference | — | 31.7 | pad edge right, bend | — | 52.4 | pad edge right, bend | — | 21.1 | 34.9 |
| rough road down | service | 140 | 143 | pad edge right, bend | above | 236 | pad edge right, bend | above | 95.1 | 157 |
| rough road up | service | 140 | 79.2 | pad edge right, bend | below | 131 | pad edge right, bend | below | 52.8 | 87.4 |
| launch first gear | service | 140 | 113 | pad edge right, bend | below | 161 | pad edge right, bend | above | 77.4 | 110 |
| cornering 1g | service | 140 | 38.1 | pad edge right, bend | below | 63 | pad edge right, bend | below | 31.1 | 51.4 |
| braking 1g | service | 140 | 88.1 | pad edge right, folded edge | below | 166 | pad edge right, folded edge | above | 87.6 | 166 |
| shock 6g down | abuse | 350 | 190 | pad edge right, bend | below | 314 | pad edge right, bend | below | 127 | 210 |
| shock 4g up | abuse | 350 | 127 | pad edge right, bend | below | 210 | pad edge right, bend | below | 84.5 | 140 |
| clutch engagement first gear | abuse | 350 | 218 | pad edge right, bend | below | 354 | pad edge right, bend | above | 148 | 241 |
| kerb 3g sideways | abuse | 350 | 55.8 | pad edge right, folded edge | below | 92.3 | pad edge right, folded edge | below | 52.9 | 87.4 |
| fore aft 3g | abuse | 350 | 222 | pad edge right, folded edge | below | 429 | pad edge right, folded edge | above | 223 | 431 |
| impact 11g | retention | — | 736 | pad edge right, folded edge | — | 1,446 | pad edge right, folded edge | — | 743 | 1,460 |

- 80 comparisons with a limit; 15 are above it: rough road down, nominal load, F, 4.5 mm; rough road down, highest load, G, 3 mm; rough road down, highest load, G, 4.5 mm; rough road down, highest load, G, 6 mm; rough road down, highest load, F, 4.5 mm; launch first gear, highest load, G, 3 mm; launch first gear, highest load, G, 4.5 mm; launch first gear, highest load, G, 6 mm; launch first gear, highest load, F, 4.5 mm; braking 1g, highest load, F, 4.5 mm; clutch engagement first gear, highest load, F, 4.5 mm; fore aft 3g, highest load, G, 3 mm; fore aft 3g, highest load, G, 4.5 mm; fore aft 3g, highest load, G, 6 mm; fore aft 3g, highest load, F, 4.5 mm.
- Comparisons within 5 % of their limit, the change allowed between the two mesh levels (12): rough road down, nominal load, G, 3 mm (136 against 140); rough road down, nominal load, F, 4.5 mm (143 against 140); launch first gear, highest load, G, 4.5 mm (145 against 140); launch first gear, highest load, G, 6 mm (141 against 140); braking 1g, highest load, G, 3 mm (136 against 140); braking 1g, highest load, G, 4.5 mm (136 against 140); braking 1g, highest load, G, 6 mm (136 against 140); clutch engagement first gear, highest load, G, 3 mm (337 against 350); clutch engagement first gear, highest load, F, 4.5 mm (354 against 350); fore aft 3g, highest load, G, 3 mm (354 against 350); fore aft 3g, highest load, G, 4.5 mm (354 against 350); fore aft 3g, highest load, G, 6 mm (353 against 350).
- Comparisons whose outcome differs between the runs: rough road down, nominal load (G, 3 mm: below, G, 4.5 mm: below, G, 6 mm: below, F, 4.5 mm: above); braking 1g, highest load (G, 3 mm: below, G, 4.5 mm: below, G, 6 mm: below, F, 4.5 mm: above); clutch engagement first gear, highest load (G, 3 mm: below, G, 4.5 mm: below, G, 6 mm: below, F, 4.5 mm: above).
- Comparisons whose outcome differs from the shell model of the same outline: launch first gear, highest load, G, 3 mm (above here, below in the shell model); launch first gear, highest load, G, 4.5 mm (above here, below in the shell model); launch first gear, highest load, G, 6 mm (above here, below in the shell model); rough road down, nominal load, F, 4.5 mm (above here, below in the shell model); launch first gear, highest load, F, 4.5 mm (above here, below in the shell model); clutch engagement first gear, highest load, F, 4.5 mm (above here, below in the shell model).
- Cases in which a station value larger than the one in the table is not compared, because it changed by 5 % or more between the levels: cornering 1g, nominal load, G, 3 mm (35.9 MPa at pad edge right, changed by 6.3 %); cornering 1g, highest load, G, 3 mm (59.4 MPa at pad edge right, changed by 6.3 %); kerb 3g sideways, nominal load, G, 3 mm (50.1 MPa at pad edge right, changed by 8.3 %); kerb 3g sideways, highest load, G, 3 mm (82.9 MPa at pad edge right, changed by 8.3 %).

Travel of the bracket in mm at the nominal / the highest load (limit 1.5 mm for a service case):

| Case | Tier | G, 3 mm | G, 4.5 mm | G, 6 mm | F, 4.5 mm |
|---|---|---|---|---|---|
| static 1g | reference | 0.103 / 0.171 | 0.104 / 0.173 | 0.106 / 0.175 | 0.105 / 0.174 |
| rough road down | service | 0.465 / 0.768 (below / below) | 0.47 / 0.778 (below / below) | 0.477 / 0.788 (below / below) | 0.473 / 0.783 (below / below) |
| rough road up | service | 0.258 / 0.427 (below / below) | 0.261 / 0.432 (below / below) | 0.265 / 0.438 (below / below) | 0.263 / 0.435 (below / below) |
| launch first gear | service | 0.286 / 0.443 (below / below) | 0.29 / 0.449 (below / below) | 0.293 / 0.455 (below / below) | 0.291 / 0.451 (below / below) |
| cornering 1g | service | 0.13 / 0.215 (below / below) | 0.132 / 0.217 (below / below) | 0.133 / 0.22 (below / below) | 0.133 / 0.22 (below / below) |
| braking 1g | service | 0.431 / 0.838 (below / below) | 0.431 / 0.838 (below / below) | 0.431 / 0.837 (below / below) | 0.437 / 0.85 (below / below) |
| shock 6g down | abuse | 0.619 / 1.02 | 0.627 / 1.04 | 0.636 / 1.05 | 0.631 / 1.04 |
| shock 4g up | abuse | 0.413 / 0.683 | 0.418 / 0.692 | 0.424 / 0.701 | 0.421 / 0.696 |
| clutch engagement first gear | abuse | 0.629 / 0.973 | 0.637 / 0.986 | 0.645 / 0.999 | 0.641 / 0.992 |
| kerb 3g sideways | abuse | 0.25 / 0.414 | 0.252 / 0.417 | 0.254 / 0.42 | 0.255 / 0.421 |
| fore aft 3g | abuse | 1.25 / 2.45 | 1.25 / 2.45 | 1.25 / 2.45 | 1.27 / 2.49 |
| impact 11g | retention | 4.56 / 8.95 | 4.55 / 8.95 | 4.55 / 8.94 | 4.62 / 9.07 |

## Once more, finer in the bends (G, 4.5 mm)

The same variant with 0.75 mm in the bends (867,720 nodes against 538,804). Reported; it does not change which values count as converged.

- Largest change of a station value from the fine level: 1.6 %.
- Largest change of a value per region or of the largest value in the field: 3.1 %.

Station value at the extra level, with its change from the fine level:

| Station | 1 kN down | 1 kN front to back | 1 kN along the bar | 1 kN·m about the crank direction |
|---|---|---|---|---|
| pad edge left | 17.9 (0.2 %) | 59.5 (0.1 %) | 5.4 (0.1 %) | 43.6 (0.1 %) |
| pad edge right | 17.8 (0.1 %) | 59.5 (0.1 %) | 6.05 (0.0 %) | 43.9 (1.0 %) |
| lean start left | 14.9 (1.6 %) | 45.3 (0.1 %) | 6.64 (0.0 %) | 36.8 (1.2 %) |
| lean start right | 14.8 (1.2 %) | 45.3 (0.3 %) | 4.62 (0.3 %) | 36.7 (0.7 %) |
| arm mid left | 9.55 (0.0 %) | 26.4 (0.0 %) | 4.98 (0.0 %) | 26.7 (0.1 %) |
| arm mid right | 9.55 (0.1 %) | 26.5 (0.0 %) | 2.6 (0.0 %) | 26.7 (0.1 %) |
| arm outer left | 5.57 (0.0 %) | 12.1 (0.1 %) | 5.51 (0.0 %) | 15 (0.1 %) |
| arm outer right | 5.57 (0.3 %) | 12.1 (0.1 %) | 1.17 (0.1 %) | 15 (0.0 %) |

## Largest stress in the field

The largest von Mises stress per unit load at any node that is not left out, at the fine level, with its change from the coarse level. Reported, not compared with a limit.
The last two columns place it against the bracket, which is rigid within 10 mm of each bolt centre: nodes within 16 mm of a bolt centre are left out, but only down to 3 mm below the middle of the web.

| Run | Unit load | MPa | Change from the coarse level | Where | From the nearest bolt centre, mm | Below the middle of the web, mm |
|---|---|---|---|---|---|---|
| G, 3 mm | 1 kN down | 23.5 | 3.0 % | upper bend, inside surface, 55° from the web, 83 mm from the middle of the bar | 20.7 | 2.8 |
| G, 3 mm | 1 kN front to back | 68.3 † | 5.6 % | upper bend, inside surface, 55° from the web, 83 mm from the middle of the bar | 20.7 | 2.8 |
| G, 3 mm | 1 kN along the bar | 7.57 † | 7.5 % | upper bend, inside surface, 68° from the web, 77 mm from the middle of the bar | 18.1 | 3.4 |
| G, 3 mm | 1 kN·m about the crank direction | 92.9 | 1.8 % | upper bend, inside surface, 68° from the web, 71 mm from the middle of the bar | 16.6 | 3.4 |
| G, 4.5 mm | 1 kN down | 21.7 | 1.1 % | upper bend, inside surface, 50° from the web, 77 mm from the middle of the bar | 17.3 | 3.1 |
| G, 4.5 mm | 1 kN front to back | 60.9 | 0.8 % | upper bend, inside surface, 50° from the web, 82 mm from the middle of the bar | 19.7 | 3.1 |
| G, 4.5 mm | 1 kN along the bar | 6.96 | 0.4 % | upper bend, inside surface, 61° from the web, 78 mm from the middle of the bar | 18.2 | 3.8 |
| G, 4.5 mm | 1 kN·m about the crank direction | 84 | 3.1 % | upper bend, inside surface, 68° from the web, 72 mm from the middle of the bar | 16.6 | 4.3 |
| G, 6 mm | 1 kN down | 20.9 | 0.2 % | upper bend, inside surface, 46° from the web, 79 mm from the middle of the bar | 17.5 | 3.3 |
| G, 6 mm | 1 kN front to back | 59.4 | 0.3 % | upper folded edge, inner face, at its free edge, 94 mm from the middle of the bar | 29.4 | 40.0 |
| G, 6 mm | 1 kN along the bar | 7.04 | 0.7 % | web, inner face, 20 mm inside the lower outline, 84 mm from the middle of the bar | 16.3 | 1.5 |
| G, 6 mm | 1 kN·m about the crank direction | 75.3 | 2.2 % | upper bend, inside surface, 72° from the web, 71 mm from the middle of the bar | 16.5 | 5.6 |
| F, 4.5 mm | 1 kN down | 22 | 1.0 % | upper bend, inside surface, 41° from the web, 81 mm from the middle of the bar | 18.8 | 2.6 |
| F, 4.5 mm | 1 kN front to back | 71.8 | 0.3 % | upper folded edge, inner face, at its free edge, 99 mm from the middle of the bar | 33.2 | 40.0 |
| F, 4.5 mm | 1 kN along the bar | 7.27 | 0.4 % | upper folded edge, inner face, at its free edge, 99 mm from the middle of the bar | 33.2 | 40.0 |
| F, 4.5 mm | 1 kN·m about the crank direction | 81.1 | 0.8 % | upper bend, inside surface, 74° from the web, 70 mm from the middle of the bar | 16.6 | 4.7 |

## What this does not show

No specimen was measured. The interfaces are assumptions and photo estimates. The inside radius of a bend is an assumption. A bend is modelled as drawn: no thinning, no residual stress and no work hardening from the bending. Joints are idealised: no weld, bolt, tube or contact is modelled. Linear statics only. Convergence is judged between two mesh levels. Nothing here establishes fit, strength, fatigue life or safety, and nothing may be manufactured from it.
