# Results of the buckling study of the steel concept — 31 December 2026

> [!CAUTION]
> Concept study only. No specimen of 993 115 021 53 has been measured, the interfaces are
> assumptions and photo estimates, and sheet thickness and edge depth are choices of the
> concept. A buckling factor here is that of the ideal elastic model: a sheet that is perfectly
> flat and straight and never yields. It is not a collapse load, and no buckling criterion is
> registered for this part. Nothing below supports fit, strength, fatigue life or manufacture.

This page is written by [summarise.py](summarise.py) from the run records of the two mesh levels
([coarse](results/runs-coarse.json), [fine](results/runs-fine.json)) and from
[results/plate-check.json](results/plate-check.json).
The plan was frozen first: [plan.json](plan.json), SHA-256 `3fe011143e6b407d346d7b6fbe7bdf657cdc8ddd4dcaf69bd7a0c9f1933b015a`.

A candidate is named by its sheet thickness and the depth of its folded edges, in mm: 4/50 is 4 mm sheet
with edges 50 mm deep, measured from the middle of the web. A factor is the multiple of a load at which the
ideal elastic model buckles. Of the six factors computed in a run the lowest is given, at the fine level.
The left mount holds the bar along its length; the right mount is free along it.

- † the factor changed by 5 % or more from the coarse to the fine level: reported, and left out of the smallest factor of a tier and of every ratio.

## In short

- 576 of 576 planned runs ran. The flat plate comes to 0.976 to 0.977 of its closed form (limit 5 % either way): met for every sheet thickness. 0 of 432 runs of a load case lie below their lower bound from the unit loads by more than 1 %; the lowest is at 1.027 times its bound.
- 288 of 288 factors changed by less than 5 % from the coarse to the fine level; the largest change is 0.75 %.
- Smallest factor of a service case at the highest load: from 7.79 for 3/60 (rough road down) to 42 for 5/40 (rough road down).
- Smallest factor of an abuse case at the highest load: from 4.83 for 3/40 (fore aft 3g) to 21.9 for 5/60 (fore aft 3g).
- Smallest factor of a retention case at the highest load: from 1.41 for 3/40 (impact 11g) to 6.64 for 5/60 (impact 11g).
- Load cases with a factor below 1: none, at the nominal or at the highest load.
- Factors of 5/40 (the thickest sheet with the edges of the reference) under the unit loads, as a multiple of those of 3/40: from 3.13 (1 kN along the bar, towards the held mount) to 4.62 (1 kN front to back).
- Factors of 3/60 (the deepest edges with the sheet of the reference) under the unit loads, as a multiple of those of 3/40: from 0.816 (1 kN up) to 1.48 (1 kN back to front).
- The first mode is largest in a folded edge in 216 of 288 runs at the fine level, and in the web in 72. The coarse level gives the same part in 288 of them, and the other side of the bar in 33: the two lowest factors of a run lie close together.
- No buckling criterion is registered for this part: the factors are reported with no limit. A factor of the ideal elastic model is not a collapse load.

## What ran

- 576 runs with CalculiX 2.24 on meshes from Gmsh 5.0.0; 0 failed.
- Factors per run: 6. Runs with a factor that is not positive: 0. Runs whose first factor is not the lowest: 0.
- Numbers are rounded once. The run records hold the factors as the solver printed them, the summary keeps 9 figures of what it derives from them, and this page prints from those. None of the 288 factors of the fine level sits, as the solver printed it, exactly half-way between two numbers as this page prints them (three figures, whole numbers from 1,000 up).

Per candidate, at the coarse / the fine level (6 and 4 mm):

| Candidate | Nodes | Elements | Worst element quality | Runs that ran | Solver time, s |
|---|---|---|---|---|---|
| 3/40 | 20,281 / 39,615 | 9,964 / 19,562 | 0.71 / 0.74 | 32 of 32 / 32 of 32 | 587 / 1180 |
| 3/50 | 22,553 / 44,079 | 11,096 / 21,788 | 0.71 / 0.74 | 32 of 32 / 32 of 32 | 631 / 1370 |
| 3/60 | 24,317 / 48,187 | 11,976 / 23,838 | 0.69 / 0.74 | 32 of 32 / 32 of 32 | 805 / 1426 |
| 4/40 | 20,281 / 39,615 | 9,964 / 19,562 | 0.71 / 0.74 | 32 of 32 / 32 of 32 | 562 / 1129 |
| 4/50 | 22,553 / 44,079 | 11,096 / 21,788 | 0.71 / 0.74 | 32 of 32 / 32 of 32 | 617 / 1335 |
| 4/60 | 24,317 / 48,187 | 11,976 / 23,838 | 0.69 / 0.74 | 32 of 32 / 32 of 32 | 924 / 1455 |
| 5/40 | 20,281 / 39,615 | 9,964 / 19,562 | 0.71 / 0.74 | 32 of 32 / 32 of 32 | 650 / 1051 |
| 5/50 | 22,553 / 44,079 | 11,096 / 21,788 | 0.71 / 0.74 | 32 of 32 / 32 of 32 | 632 / 1228 |
| 5/60 | 24,317 / 48,187 | 11,976 / 23,838 | 0.69 / 0.74 | 32 of 32 / 32 of 32 | 657 / 1422 |

## Independent checks

A square plate 40 thicknesses wide, simply supported on its four edges and pressed evenly on two opposite edges, against the closed form (four times π² times the bending stiffness over the width squared):

| Sheet, mm | Width, mm | Mesh size, mm | Level | Nodes | Closed form, N/mm | First factor over the closed form |
|---|---|---|---|---|---|---|
| 3 | 120 | 6 | coarse | 1,969 | 1,424 | 0.977 |
| 3 | 120 | 4 | fine | 4,369 | 1,424 | 0.977 |
| 4 | 160 | 6 | coarse | 3,581 | 1,898 | 0.977 |
| 4 | 160 | 4 | fine | 7,569 | 1,898 | 0.976 |
| 5 | 200 | 6 | coarse | 5,621 | 2,373 | 0.977 |
| 5 | 200 | 4 | fine | 11,833 | 2,373 | 0.976 |

The limit of the plan is 5 % at the fine level. 3 mm sheet: met. 4 mm sheet: met. 5 mm sheet: met.

Lower bound for combined loads. The loads at which a linear model buckles enclose a convex region, so the factor of a load case with several components cannot be below one over the sum, over its components, of the component over the load at which the model buckles under that component alone, in the same sense.

- 432 of 432 runs of a load case were set against that bound, at both levels. Factor over bound: from 1.027 (5/40, braking 1g, nominal load, FZ+, fine level) to 3.56.
- Below the bound by more than 1 %, and so not quoted: none.

## Convergence from the coarse to the fine level

| Candidate | Factors | Changed by less than 5 % | Largest change | Under |
|---|---|---|---|---|
| 3/40 | 32 | 32 | 0.38 % | 1 kN up |
| 3/50 | 32 | 32 | 0.44 % | 1 kN·m about the crank direction, right mount pressed down |
| 3/60 | 32 | 32 | 0.75 % | 1 kN·m about the crank direction, right mount pressed down |
| 4/40 | 32 | 32 | 0.36 % | 1 kN up |
| 4/50 | 32 | 32 | 0.34 % | 1 kN·m about the crank direction, right mount pressed down |
| 4/60 | 32 | 32 | 0.63 % | 1 kN·m about the crank direction, right mount pressed down |
| 5/40 | 32 | 32 | 0.40 % | kerb 3g sideways, highest load, FX− |
| 5/50 | 32 | 32 | 0.32 % | 1 kN·m about the crank direction, right mount pressed down |
| 5/60 | 32 | 32 | 0.60 % | 1 kN·m about the crank direction, right mount pressed down |

- Not converged: none.

## Unit loads

Factor on each unit load in each sense and, in brackets, its ratio to that of 3/40. A ratio is given when both factors are quoted and converged. A factor of 30 on 1 kN is a load of 30 kN.

| Unit load | 3/40 | 3/50 | 3/60 | 4/40 | 4/50 | 4/60 | 5/40 | 5/50 | 5/60 |
|---|---|---|---|---|---|---|---|---|---|
| 1 kN down | 113 (1) | 98.8 (0.876) | 92.2 (0.817) | 259 (2.3) | 221 (1.96) | 200 (1.77) | 497 (4.4) | 417 (3.69) | 370 (3.28) |
| 1 kN up | 111 (1) | 97.4 (0.875) | 90.8 (0.816) | 256 (2.3) | 218 (1.96) | 197 (1.77) | 490 (4.41) | 412 (3.7) | 367 (3.29) |
| 1 kN front to back | 28.4 (1) | 28.8 (1.01) | 29.2 (1.03) | 67.4 (2.37) | 68 (2.4) | 68.9 (2.42) | 131 (4.62) | 132 (4.65) | 134 (4.7) |
| 1 kN back to front | 103 (1) | 129 (1.24) | 153 (1.48) | 233 (2.26) | 296 (2.87) | 358 (3.46) | 436 (4.22) | 559 (5.42) | 683 (6.61) |
| 1 kN along the bar, towards the free mount | 349 (1) | 366 (1.05) | 383 (1.1) | 784 (2.24) | 802 (2.3) | 832 (2.38) | 1,472 (4.21) | 1,487 (4.26) | 1,522 (4.36) |
| 1 kN along the bar, towards the held mount | 379 (1) | 410 (1.08) | 435 (1.15) | 833 (2.2) | 933 (2.46) | 992 (2.62) | 1,186 (3.13) | 1,731 (4.57) | 1,864 (4.92) |
| 1 kN·m about the crank direction, left mount pressed down | 68.7 (1) | 71.3 (1.04) | 80.5 (1.17) | 147 (2.13) | 143 (2.09) | 151 (2.2) | 269 (3.91) | 255 (3.72) | 260 (3.78) |
| 1 kN·m about the crank direction, right mount pressed down | 68.7 (1) | 71.3 (1.04) | 80.4 (1.17) | 147 (2.13) | 143 (2.09) | 151 (2.2) | 269 (3.91) | 255 (3.72) | 260 (3.78) |

## Load cases

The load cases of the study of 30 December ([loads-v2.json](../steel-concept-20261230/loads-v2.json)). The factor of a case is the smallest over the combinations of signs the case asks for. A case with one component is not run: its factor is that of the unit load in the same sense, scaled. A factor below 1 is in bold: the ideal model buckles before the load of the case is reached.

### Nominal load

| Case | Tier | Run or scaled | 3/40 | 3/50 | 3/60 | 4/40 | 4/50 | 4/60 | 5/40 | 5/50 | 5/60 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| static 1g | reference | scaled | 71 | 62.2 | 58 | 163 | 139 | 126 | 312 | 262 | 233 |
| rough road down | service | scaled | 15.8 | 13.8 | 12.9 | 36.3 | 30.9 | 27.9 | 69.4 | 58.2 | 51.7 |
| rough road up | service | scaled | 28 | 24.5 | 22.8 | 64.5 | 55 | 49.7 | 123 | 104 | 92.2 |
| launch first gear | service | run | 23.7 | 21.3 | 20.2 | 53.9 | 46.9 | 43.1 | 102 | 87.7 | 79.2 |
| cornering 1g | service | run | 56.1 | 50.8 | 48.3 | 129 | 114 | 105 | 247 | 215 | 195 |
| braking 1g | service | run | 22.2 | 21.9 | 22 | 51.7 | 49.9 | 49.2 | 99.7 | 95.1 | 92.6 |
| shock 6g down | abuse | scaled | 11.8 | 10.4 | 9.67 | 27.2 | 23.2 | 20.9 | 52.1 | 43.7 | 38.8 |
| shock 4g up | abuse | scaled | 17.5 | 15.3 | 14.3 | 40.3 | 34.3 | 31 | 77.1 | 64.8 | 57.6 |
| clutch engagement first gear | abuse | run | 11.4 | 10.1 | 9.44 | 26.2 | 22.5 | 20.4 | 50 | 42.2 | 37.7 |
| kerb 3g sideways | abuse | run | 38.5 | 36.5 | 35.7 | 87.8 | 81.3 | 77.6 | 167 | 152 | 144 |
| fore aft 3g | abuse | run | 9.3 | 9.48 | 9.76 | 21.7 | 21.8 | 22.1 | 42 | 41.6 | 41.8 |
| impact 11g | retention | scaled | 2.77 | 2.81 | 2.85 | 6.58 | 6.64 | 6.72 | 12.8 | 12.9 | 13 |

### Highest load

| Case | Tier | Run or scaled | 3/40 | 3/50 | 3/60 | 4/40 | 4/50 | 4/60 | 5/40 | 5/50 | 5/60 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| static 1g | reference | scaled | 42.9 | 37.6 | 35.1 | 98.7 | 84.1 | 76 | 189 | 158 | 141 |
| rough road down | service | scaled | 9.54 | 8.35 | 7.79 | 21.9 | 18.7 | 16.9 | 42 | 35.2 | 31.3 |
| rough road up | service | scaled | 16.9 | 14.8 | 13.8 | 39 | 33.2 | 30 | 74.6 | 62.7 | 55.8 |
| launch first gear | service | run | 16 | 14.1 | 13.3 | 36.5 | 31.4 | 28.6 | 69.4 | 58.9 | 52.8 |
| cornering 1g | service | run | 33.9 | 30.7 | 29.2 | 78.1 | 68.8 | 63.5 | 149 | 130 | 118 |
| braking 1g | service | run | 11.9 | 11.8 | 11.9 | 27.7 | 26.9 | 26.7 | 53.4 | 51.3 | 50.3 |
| shock 6g down | abuse | scaled | 7.15 | 6.27 | 5.85 | 16.4 | 14 | 12.7 | 31.5 | 26.4 | 23.5 |
| shock 4g up | abuse | scaled | 10.6 | 9.26 | 8.63 | 24.4 | 20.8 | 18.8 | 46.6 | 39.2 | 34.9 |
| clutch engagement first gear | abuse | run | 7.26 | 6.43 | 6.05 | 16.6 | 14.3 | 13 | 31.6 | 26.8 | 24 |
| kerb 3g sideways | abuse | run | 23.3 | 22.1 | 21.6 | 53.1 | 49.2 | 46.9 | 101 | 92.2 | 86.8 |
| fore aft 3g | abuse | run | 4.83 | 4.94 | 5.1 | 11.3 | 11.4 | 11.5 | 21.8 | 21.7 | 21.9 |
| impact 11g | retention | scaled | 1.41 | 1.43 | 1.45 | 3.35 | 3.38 | 3.42 | 6.52 | 6.56 | 6.64 |

Smallest factor of each tier, with its case. A factor that is not converged is left out:

| Tier | Load | 3/40 | 3/50 | 3/60 | 4/40 | 4/50 | 4/60 | 5/40 | 5/50 | 5/60 |
|---|---|---|---|---|---|---|---|---|---|---|
| reference | nominal | 71 (static 1g) | 62.2 (static 1g) | 58 (static 1g) | 163 (static 1g) | 139 (static 1g) | 126 (static 1g) | 312 (static 1g) | 262 (static 1g) | 233 (static 1g) |
| reference | highest | 42.9 (static 1g) | 37.6 (static 1g) | 35.1 (static 1g) | 98.7 (static 1g) | 84.1 (static 1g) | 76 (static 1g) | 189 (static 1g) | 158 (static 1g) | 141 (static 1g) |
| service | nominal | 15.8 (rough road down) | 13.8 (rough road down) | 12.9 (rough road down) | 36.3 (rough road down) | 30.9 (rough road down) | 27.9 (rough road down) | 69.4 (rough road down) | 58.2 (rough road down) | 51.7 (rough road down) |
| service | highest | 9.54 (rough road down) | 8.35 (rough road down) | 7.79 (rough road down) | 21.9 (rough road down) | 18.7 (rough road down) | 16.9 (rough road down) | 42 (rough road down) | 35.2 (rough road down) | 31.3 (rough road down) |
| abuse | nominal | 9.3 (fore aft 3g) | 9.48 (fore aft 3g) | 9.44 (clutch engagement first gear) | 21.7 (fore aft 3g) | 21.8 (fore aft 3g) | 20.4 (clutch engagement first gear) | 42 (fore aft 3g) | 41.6 (fore aft 3g) | 37.7 (clutch engagement first gear) |
| abuse | highest | 4.83 (fore aft 3g) | 4.94 (fore aft 3g) | 5.1 (fore aft 3g) | 11.3 (fore aft 3g) | 11.4 (fore aft 3g) | 11.5 (fore aft 3g) | 21.8 (fore aft 3g) | 21.7 (fore aft 3g) | 21.9 (fore aft 3g) |
| retention | nominal | 2.77 (impact 11g) | 2.81 (impact 11g) | 2.85 (impact 11g) | 6.58 (impact 11g) | 6.64 (impact 11g) | 6.72 (impact 11g) | 12.8 (impact 11g) | 12.9 (impact 11g) | 13 (impact 11g) |
| retention | highest | 1.41 (impact 11g) | 1.43 (impact 11g) | 1.45 (impact 11g) | 3.35 (impact 11g) | 3.38 (impact 11g) | 3.42 (impact 11g) | 6.52 (impact 11g) | 6.56 (impact 11g) | 6.64 (impact 11g) |

- Load cases with a factor below 1: none.

## Every run of a load case

Factor of every run and, in brackets, its ratio to that of 3/40. After the load level, the components the case runs in both senses: + is the sense the case gives, − the opposite one.

| Run | 3/40 | 3/50 | 3/60 | 4/40 | 4/50 | 4/60 | 5/40 | 5/50 | 5/60 |
|---|---|---|---|---|---|---|---|---|---|
| launch first gear, nominal load, MZ+ | 23.7 (1) | 21.3 (0.896) | 20.2 (0.85) | 54 (2.27) | 46.9 (1.98) | 43.1 (1.82) | 102 (4.31) | 87.7 (3.69) | 79.2 (3.33) |
| launch first gear, nominal load, MZ− | 23.7 (1) | 21.3 (0.896) | 20.2 (0.851) | 53.9 (2.27) | 46.9 (1.98) | 43.1 (1.82) | 102 (4.31) | 87.7 (3.69) | 79.2 (3.34) |
| launch first gear, highest load, MZ+ | 16 (1) | 14.1 (0.886) | 13.3 (0.834) | 36.5 (2.29) | 31.4 (1.97) | 28.6 (1.79) | 69.4 (4.35) | 58.9 (3.69) | 52.8 (3.31) |
| launch first gear, highest load, MZ− | 16 (1) | 14.1 (0.886) | 13.3 (0.834) | 36.5 (2.28) | 31.4 (1.97) | 28.6 (1.79) | 69.4 (4.35) | 58.9 (3.69) | 52.8 (3.31) |
| cornering 1g, nominal load, FX+ | 56.1 (1) | 50.8 (0.905) | 48.3 (0.86) | 129 (2.3) | 114 (2.03) | 105 (1.87) | 247 (4.4) | 215 (3.82) | 195 (3.47) |
| cornering 1g, nominal load, FX− | 93.1 (1) | 78.5 (0.843) | 71.8 (0.771) | 211 (2.27) | 173 (1.86) | 153 (1.65) | 400 (4.29) | 324 (3.48) | 282 (3.03) |
| cornering 1g, highest load, FX+ | 33.9 (1) | 30.7 (0.905) | 29.2 (0.86) | 78.1 (2.3) | 68.8 (2.03) | 63.5 (1.87) | 149 (4.4) | 130 (3.82) | 118 (3.47) |
| cornering 1g, highest load, FX− | 56.3 (1) | 47.5 (0.843) | 43.4 (0.771) | 128 (2.27) | 105 (1.86) | 92.8 (1.65) | 242 (4.29) | 196 (3.48) | 171 (3.03) |
| braking 1g, nominal load, FZ+ | 22.2 (1) | 21.9 (0.986) | 22 (0.992) | 51.7 (2.33) | 49.9 (2.25) | 49.2 (2.22) | 99.7 (4.49) | 95.1 (4.28) | 92.6 (4.17) |
| braking 1g, nominal load, FZ− | 102 (1) | 124 (1.22) | 145 (1.42) | 228 (2.24) | 284 (2.79) | 334 (3.29) | 420 (4.13) | 529 (5.2) | 629 (6.19) |
| braking 1g, highest load, FZ+ | 11.9 (1) | 11.8 (0.992) | 11.9 (1) | 27.7 (2.33) | 26.9 (2.27) | 26.7 (2.25) | 53.4 (4.5) | 51.3 (4.32) | 50.3 (4.23) |
| braking 1g, highest load, FZ− | 53 (1) | 65.2 (1.23) | 76.3 (1.44) | 119 (2.25) | 149 (2.81) | 177 (3.33) | 220 (4.15) | 278 (5.25) | 333 (6.29) |
| clutch engagement first gear, nominal load, MZ+ | 11.4 (1) | 10.1 (0.881) | 9.44 (0.826) | 26.2 (2.29) | 22.5 (1.96) | 20.4 (1.78) | 50 (4.37) | 42.2 (3.69) | 37.7 (3.3) |
| clutch engagement first gear, nominal load, MZ− | 11.4 (1) | 10.1 (0.882) | 9.44 (0.826) | 26.2 (2.29) | 22.5 (1.96) | 20.4 (1.78) | 50 (4.37) | 42.2 (3.69) | 37.7 (3.3) |
| clutch engagement first gear, highest load, MZ+ | 7.26 (1) | 6.43 (0.886) | 6.05 (0.834) | 16.6 (2.29) | 14.3 (1.97) | 13 (1.79) | 31.6 (4.35) | 26.8 (3.69) | 24 (3.31) |
| clutch engagement first gear, highest load, MZ− | 7.26 (1) | 6.43 (0.886) | 6.05 (0.834) | 16.6 (2.28) | 14.3 (1.97) | 13 (1.79) | 31.6 (4.35) | 26.8 (3.69) | 24 (3.31) |
| kerb 3g sideways, nominal load, FX+ | 38.5 (1) | 36.5 (0.949) | 35.7 (0.928) | 87.8 (2.28) | 81.3 (2.11) | 77.6 (2.02) | 167 (4.33) | 152 (3.96) | 144 (3.73) |
| kerb 3g sideways, nominal load, FX− | 75.2 (1) | 81.4 (1.08) | 85.7 (1.14) | 163 (2.17) | 184 (2.44) | 194 (2.57) | 234 (3.11) | 336 (4.47) | 359 (4.77) |
| kerb 3g sideways, highest load, FX+ | 23.3 (1) | 22.1 (0.949) | 21.6 (0.928) | 53.1 (2.28) | 49.2 (2.11) | 46.9 (2.02) | 101 (4.33) | 92.2 (3.96) | 86.8 (3.73) |
| kerb 3g sideways, highest load, FX− | 45.5 (1) | 49.2 (1.08) | 51.8 (1.14) | 98.7 (2.17) | 111 (2.44) | 117 (2.57) | 141 (3.11) | 203 (4.47) | 217 (4.77) |
| fore aft 3g, nominal load, FZ+ | 9.3 (1) | 9.48 (1.02) | 9.76 (1.05) | 21.7 (2.34) | 21.8 (2.34) | 22.1 (2.37) | 42 (4.51) | 41.6 (4.47) | 41.8 (4.49) |
| fore aft 3g, nominal load, FZ− | 36.6 (1) | 45.5 (1.24) | 54 (1.48) | 82.6 (2.26) | 105 (2.86) | 126 (3.45) | 154 (4.21) | 197 (5.38) | 240 (6.55) |
| fore aft 3g, highest load, FZ+ | 4.83 (1) | 4.94 (1.02) | 5.1 (1.06) | 11.3 (2.34) | 11.4 (2.35) | 11.5 (2.39) | 21.8 (4.52) | 21.7 (4.5) | 21.9 (4.53) |
| fore aft 3g, highest load, FZ− | 18.7 (1) | 23.3 (1.24) | 27.6 (1.48) | 42.2 (2.26) | 53.4 (2.86) | 64.5 (3.45) | 78.7 (4.21) | 101 (5.39) | 123 (6.57) |

## Where the first mode is largest

By the position before the bar is bent. Over the 288 runs at the fine level the first mode is largest in the lower edge in 20, in the upper edge in 196, in the web in 72. The coarse level gives the same part of the sheet in 288 of them.
The side of the bar is less firm than the part. In 225 runs the point lies off the middle of the bar at both levels, and in 33 of them the coarse level gives the other side: runs whose two lowest factors lie 0.6 % to 2.2 % apart.
The two lowest factors of a run lie close together: the second is 2.8 % above the first at the median of the 288 runs of the fine level, and less than 2 % above it in 89 and less than 5 % above it in 279. With two factors that close, which side the first mode favours is not a firm result, and neither is its shape.
The widest gap is 36 %, in 5/40 under 1 kN along the bar, towards the held mount; the other candidates have 3.2 % to 4.8 % under that load, so that the mode that gives the factor of 5/40 there may be of another kind than theirs. A gap of 10 % or more is found in 3 of the 288 runs, all of 5/40: 1 kN along the bar, towards the held mount; kerb 3g sideways, highest load, FX−; kerb 3g sideways, nominal load, FX−. Their gaps are 35.6 % to 35.9 %, and the other candidates have 3.2 % to 5.4 % under those loads. The mode shapes were not kept, and this was not looked into.
Under the unit loads, with the distance from the middle of the bar in mm and the side:

| Unit load | 3/40 | 3/50 | 3/60 | 4/40 | 4/50 | 4/60 | 5/40 | 5/50 | 5/60 |
|---|---|---|---|---|---|---|---|---|---|
| 1 kN down | upper edge, at the middle | upper edge, at the middle | upper edge, at the middle | upper edge, at the middle | upper edge, at the middle | upper edge, at the middle | upper edge, at the middle | upper edge, at the middle | upper edge, at the middle |
| 1 kN up | lower edge, at the middle | lower edge, at the middle | lower edge, at the middle | lower edge, at the middle | lower edge, at the middle | lower edge, at the middle | lower edge, at the middle | lower edge, at the middle | lower edge, at the middle |
| 1 kN front to back | lower edge, at the middle | lower edge, at the middle | lower edge, at the middle | lower edge, at the middle | lower edge, at the middle | lower edge, at the middle | lower edge, at the middle | lower edge, at the middle | lower edge, at the middle |
| 1 kN back to front | web, 116 left | web, 116 left | web, 116 left | web, 119 left | web, 119 left | web, 119 left | web, 119 left | web, 119 left | web, 119 left |
| 1 kN along the bar, towards the free mount | upper edge, 81 right | lower edge, 85 right | lower edge, 132 right | upper edge, 85 right | upper edge, 72 right | upper edge, 142 right | upper edge, 91 right | upper edge, 134 right | upper edge, 140 right |
| 1 kN along the bar, towards the held mount | web, 116 left | web, 115 left | web, 115 left | web, 126 left | web, 119 left | web, 119 left | web, 119 left | web, 122 left | web, 122 left |
| 1 kN·m about the crank direction, left mount pressed down | upper edge, 50 left | upper edge, 119 left | upper edge, 34 left | upper edge, 115 left | upper edge, 121 left | upper edge, 126 left | upper edge, 113 left | upper edge, 121 left | upper edge, 126 left |
| 1 kN·m about the crank direction, right mount pressed down | upper edge, 50 right | upper edge, 119 right | upper edge, 34 right | upper edge, 115 right | upper edge, 121 right | upper edge, 126 right | upper edge, 113 right | upper edge, 119 right | upper edge, 126 right |

## What this does not show

No specimen was measured. The interfaces are assumptions and photo estimates. A buckling factor of the ideal elastic model is not a collapse load: the sheet is taken as perfectly flat and straight and as elastic at any stress, so yielding, imperfections and residual stress from the bending are not in it; at the load at which the ideal model buckles, the stress may be far above any yield stress. The folds are sharp lines, not bends. Joints are idealised: no weld, bolt, tube or contact is modelled. One support and the study values of the interfaces only. No buckling criterion is registered, so nothing here says that a candidate is stable enough. Nothing here establishes fit, strength, fatigue life or safety, and nothing may be manufactured from it.
