# Bend-radius study of the steel concept of the Turbo carrier — 31 December 2026

> [!CAUTION]
> Concept study only. No specimen of 993 115 021 53 has been measured or scanned, D01 to
> D09 stay open, and the part stays `safety_critical` and `concept`. The interfaces are the
> assumptions and photo estimates of
> [the corrected inputs](../web-geometry-20261223/README.md), used as
> [decision 0026](../../../../docs/decisions/0026-engine-carrier-photo-estimates-in-concept-studies.md)
> allows. The inside radius of the bends is a declared assumption: no radius of the original
> part is known and none is used. Nothing here supports fit, strength, fatigue life or
> manufacture.

**State: run and summarised.** [plan.json](plan.json) and the run script were frozen in
commit `587943e3`, before the first production run and before any stress of this model
was read. One solve at a planned size had been made before that, for its cost; the plan
lists it, and its stress field was deleted unopened. The nine runs of the plan ran once,
from that commit, and all finished. The stresses were read afterwards by
[summarise.py](summarise.py), which was written from the plan. The tables are in
[RESULTS.md](RESULTS.md).

## The question

With every fold drawn as a bend of a stated inside radius and the sheet modelled with solid
elements, what is the largest stress at each station when nothing is left out at the folds,
where does it sit, and how much does it move with the radius?

## Why this study

The [study of 30 December](../steel-concept-20261230/README.md) folds the sheet along a
sharp line and reads no stress within 2.5 sheet thicknesses of it. Half of its station
stresses depend on where that zone ends, and it cannot say what the stress in a fold is.

Drawing the bend in that shell model would not answer it. Before this plan, a strip folded
through a quarter turn was run with shell elements, outside the repository, against the
exact solution for a curved bar in pure bending. On the inside surface of the bend the
shell elements returned 0.73, 0.80 and 0.84 of the exact stress for inside radii of 3, 4.5
and 6 mm, whatever the mesh size. Solid elements came within 2 to 8 % of it at the two
sizes this study uses in the bends, and within 1 % at 0.5 mm. This study therefore models
the sheet as a solid. Its limit of 10 % on the bent strip was set knowing those numbers.

## Model

| Run | Outline rounded either side of the pad end | Inside radius of the bends |
|---|---|---|
| G, 3 mm | 30 mm (G of the study of 30 December) | 3 mm, one sheet thickness |
| G, 4.5 mm | 30 mm | 4.5 mm |
| G, 6 mm | 30 mm | 6 mm, two sheet thicknesses |
| F, 4.5 mm | 15 mm (F of that study) | 4.5 mm |

- **Sheet.** Variant B of the study of 30 December: 3 mm sheet, edges 40 mm deep, with
  the rounded outline of its addendum. Sheet thickness, edge depth, outline and inside
  radius are choices of this concept. None describes the original part.
- **Solid.** The web is the outline, 3 mm thick. Each folded edge is a band 3 mm thick
  that stands on the outline. Each fold is rounded on the inside with the inside radius and
  on the outside with that radius plus 3 mm, about one axis, so the bend keeps the
  thickness of the sheet. The edges keep their place and their depth; the flat part of the
  web ends 1.5 mm plus the inside radius short of the outline.
- **Elements and tools.** Ten-node tetrahedra (C3D10), linear statics, CalculiX 2.24 on
  one thread, meshes from Gmsh 5.0.0. Steel with E = 210,000 MPa and a Poisson's ratio of
  0.3 is an assumption; no grade is selected.
- **Mesh.** Two levels: 4 mm with 1.5 mm in the bends, and 3 mm with 1 mm in the bends.
  One extra level for G with 4.5 mm: 3 mm with 0.75 mm in the bends, reported only.
- **Bracket, mounts and loads** are those of the study of 30 December. The web within a
  washer radius of the four bolt centres moves as one rigid body, which can neither pitch
  nor yaw. The last 8 mm of each arm move as one rigid body about a point on the tube axis;
  the right one is free along the bar. The unit loads are 1 kN down, 1 kN front to back,
  1 kN along the bar and 1 kN·m about the crank direction.
- **Interfaces.** Span, bolt pattern and bend of the bar are the study values of the
  corrected inputs. Their stated ranges are not covered again here.

An outline with a sharp corner (A to E of the study of 30 December) is not modelled: a
bend cannot follow a sharp corner of the outline without a relief cut, which is a design
decision outside this study. The closed back of C is not modelled either.

## Frozen before the first production run

`plan.json` has SHA-256 `d9a200de695cdd09b12a6c266bae35f73936eda12f41289ca4cac184c0a7a04d`.
[bend_model.py](bend_model.py), which builds, meshes and runs, has SHA-256
`8e1c5324c81d2a98aa24a8460abbdd3001792e1fa9f92a9f2d7fe69984def523`. It reads the travel of
the bracket and the balance of forces only. Every run record carries a fingerprint of
both files, of the three sources reused from the study of 30 December, of the tool
versions and of its own settings.

The plan fixes, among other things:

- what is left out when a stress is read, as on 30 December: nodes within 16 mm of a bolt
  centre and no deeper than 3 mm below the middle of the web, and the last 18 mm of the
  sheet at each end; nothing is left out at a fold;
- the stations and their strips, and the three parts of a strip: flat web, bend and
  folded edge;
- a value counts as converged when it changes by less than 5 % from the coarse to the
  fine level, and the travel of the bracket by less than 1 %; a value that does not is
  reported and compared with nothing;
- the bent strip: at 1 mm in the bend the mean stress on its inside surface must be
  within 10 % of the exact value, for each radius, or no stress in a bend is quoted for
  that radius;
- a value depends on the radius when it differs by more than 5 % between 3 and 6 mm;
- a ratio to the shell model between 0.95 and 1.05 is called agreement, and no limit is
  set on that ratio;
- the load cases and screening limits of the study of 30 December, unchanged.

The plan also lists what had been seen before it was frozen: the results of the study of
30 December; the two strip pilots; the meshes of all planned runs; one solve at the fine
level and one trial of the run script at an unplanned size, both read for time, memory,
travel and balance of forces only. Their stress fields were deleted unopened.

## How the stresses are read

`summarise.py --work` reads the result file of every run, checks its SHA-256 against the
run record, and writes what it reads to [results/readings.json](results/readings.json).
Everything else follows from the committed files and is rebuilt by `summarise.py --check`.

The plan leaves these points open. They were settled when the script was written, before
its first run:

- **Regions.** A bend turns about an axis that lies 1.5 mm plus the inside radius inside
  the outline and as far below the middle of the web. A node further inside than that axis
  is in the flat web, a node below it is in a folded edge, and the rest is the bend. A node
  within 0.01 mm of one of the two bounding lines counts as in the bend. Every node of
  every mesh was checked against the drawn solid this way: none lies more than 0.003 mm
  outside the part of the solid its region names.
- **Change between two levels** is taken on the finer value, as on 30 December.
- **Load cases.** For each station, the value of a case is that of the combination of
  signs that gives the largest value at the fine level. Its change is that of the same
  combination from the coarse level.
- **Extra level.** The unit loads are read; the load cases are not.
- **Radius.** A value is compared between the radii when it is converged at 3 mm and at
  6 mm, the two values the plan names. The value at 4.5 mm is shown beside them.
- **Shell model.** A ratio is judged against 0.95 and 1.05 as computed, not as printed.
  The plan asks for the shell value with its zone at 2, 2.5 and 3 sheet thicknesses, so
  every station gives three ratios and the ranges cover all three. The range at 2.5
  thicknesses, the zone the shell study itself reads with, is given beside them.
- **Bent strip.** Had the strip missed its limit for a radius, the script would stop
  before writing the page: the page has no layout that leaves out the bends of one radius.

## What the runs show

All numbers are in [RESULTS.md](RESULTS.md). The list below is the one that page starts
with, word for word: `summarise.py --check` and a test fail when the two differ. The
text after it gives no number of its own.

<!-- in-short:begin -->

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

<!-- in-short:end -->

How to read the list:

- **Front to back, the drawn bend changes nothing at the stations.** This is the weak
  direction of the study of 30 December. The station value sits on the free edge of a
  folded edge at every station, and the two models agree there. This holds for the
  station values of section B with the two rounded outlines. It does not hold for the
  whole field: in two of the four runs the largest front-to-back stress is in the upper
  bend beside the upper bolts, above every station value.
- **Under the down load and the couple, the largest stress is in a bend.** Under the down
  load it sits on the inside surface of the bend at the pad edge and where the arms start
  to lean, in all four runs. Under the couple it does so at the pad edge; where the arms
  start to lean it is on the inside surface in two runs and on the outside surface in the
  other two. The station values are above those of the shell model, most of all at the
  pad edge under the down load. The shell model left out the place where the stress is
  highest.
- **The radius matters little at the stations.** The station values that depend on it
  are at the pad edge, and they fall as the radius grows.
- **The outline matters at the pad edge**, most of all front to back.
- **Screening limits.** The limits are declared screening values on a placeholder yield;
  a value below one is a screening result only. RESULTS.md lists, under the tables of the
  load cases, the comparisons above a limit, those close to one, and those that come out
  differently from the shell model of the same outline.

**The largest stress in the field sits beside the upper bolts.** In most pairs of run and
unit load it is in the upper bend there. Nodes within 16 mm of a bolt centre are left
out, but only down to 3 mm below the middle of the web, and the bracket is rigid within
10 mm. Under the couple the largest value lies just outside that radius and below that
depth in all four runs; the list gives both distances. How much of it comes from the
rigid patch of the bracket is not known. The plan reports this value and compares it with
nothing. The stations are not in that position: the nearest strip of a station starts
26 mm from a bolt centre.

What this means for the study of 30 December: its station values front to back stand,
for section B with a rounded outline. Its station values under the down load and the
couple are lower than the stress in the folds it left out, by the ratios in the list. Its
comparison of the five sections is not repeated here; only B with a rounded outline is
modelled.

## Departures and additions

- The plan says "eight runs" and then the extra level: nine runs in all.
- The plan's list of what was seen says the fine meshes of the 3 and 6 mm radii hold six
  and four elements below a quality of 0.1. The runs have seven and five. No value in the
  tables was read at a node of such an element.
- [strip_check.py](strip_check.py) was written after the freeze. It runs the strip of the
  plan with the mesher settings of the carrier's bends. The pilot named in the plan had
  legs of 18 mm and another sizing rule, so its means (0.95, 0.96 and 0.98 at 1 mm) differ
  a little from the check's (0.956, 0.976 and 0.979). The check also runs the 0.75 mm size
  and reports the middle half of the width beside the whole width the plan names.
- Three things on the page are additions made after the first reading, to say what the
  values are, not to change them: the reading of the shell model beside each load case,
  the distance of the largest value in the field from the nearest bolt centre, and the
  list of cases in which a larger station value is not compared because it is not
  converged. None is a comparison the plan names.
- **Corrected after an independent review of the first summary** (commit `a160bfab`).
  That version judged agreement with the shell model on the ratio as printed, with four
  digits, and so counted four ratios between 1.0501 and 1.0503 as agreement: 182 of 381,
  and 44 of 96 along the bar. Judged as computed, 178 and 40 agree. No stress and no
  comparison with a limit changed.
- The first README said that the largest stress in the field sits at the border of the
  zone left out around a washer and would move with its width. That was not shown. The
  zone is also limited in depth, and the four values under the couple lie below that
  limit. The page now gives that depth for every such value.
- Also added after the review, to say what the values are: the range of the shell ratios
  at 2.5 thicknesses, and the list of comparisons within 5 % of their limit. The radius
  comparison now needs convergence at 3 and 6 mm only, as the plan words it; before, it
  needed it at 4.5 mm as well. No count changed with that.
- The rules by which a stress is read did not change after the first reading.

## Not done

- A bend as it is made: thinning, residual stress and work hardening from the bending,
  and how an edge that follows a rounded outline would be formed.
- Welds, bolts, tubes and contact; buckling of the edges in compression; fatigue.
- A stress beside the bolts that is free of the rigid patch of the bracket: the largest
  value in the field lies beside the upper bolts, just outside the zone left out around a
  washer.
- Any sheet thickness, edge depth or section other than B; a sharp corner of the outline
  with a relief cut; the closed back of C.
- The ranges of the interfaces, the supports on springs or with both ends held: one
  support and the study values only.
- Convergence beyond two mesh levels, apart from the extra level of one run.

## Files

| File | What it does |
|---|---|
| [plan.json](plan.json) | variants, mesh levels, reading rules, criteria and limits, frozen first |
| [bend_model.py](bend_model.py) | draws the solid with its bends, meshes it, runs CalculiX, fingerprints every run; reads no stress |
| [strip_check.py](strip_check.py) | the bent strip against the exact solution for a curved bar |
| [summarise.py](summarise.py) | reads the stresses by the plan, writes `results/` and RESULTS.md, and checks them |
| [results/runs.json](results/runs.json) | the run records: mesh, travel, balance of forces, hashes of the kept files |
| [results/readings.json](results/readings.json) | what was read from the stress fields |
| [results/strip-check.json](results/strip-check.json) | the result of the strip check |
| [results/summary.json](results/summary.json) | everything derived from those three |
| [RESULTS.md](RESULTS.md) | the tables |

The three sources reused from the study of 30 December are `shellfe.py`,
`carrier_model.py` and `solid_check.py`; the plan holds their hashes. Solver output and
stress fields stay outside Git. The run records hold the SHA-256 of every result file and
of the node positions; no test can check those hashes.

## Run it again

```bash
python bend_model.py WORK/runs                       # nine runs, one at a time
python strip_check.py WORK/strip
python summarise.py --work WORK/runs --strip WORK/strip/strip-check.json
python summarise.py --check                          # rebuilds summary and page from results/ and compares
```

The solver takes 8 to 12 minutes for a run at the fine level, on one thread. Memory was
measured once, in the solve of G with 4.5 mm at the fine level that the plan lists as made
before the freeze: 8.7 GB. The extra level took 21 minutes under a cap of 22 GB. The kept
files of the nine runs take 3.6 GB.

`--check` needs no solver and no extra package. It cannot rebuild `results/readings.json`,
which needs the stress fields. The tests tie the readings to the committed runs as far as
that goes without the fields. Every reading must sit in the strip of its station, outside
the left-out zones and in the region its position gives. A station value must be the
largest of the values of its three parts, and no value may exceed the largest value of
its field. A load case with one component must be its unit load scaled, at the same node.
The others must lie between two bounds from their unit loads. That a reading is the
largest value of its strip is confirmed only by `summarise.py --work`, with the fields.
The numbers of the bent strip in `results/strip-check.json` are taken as
`strip_check.py` wrote them; the tests check its exact solution and its verdict, not its
finite-element values, which that script reproduces in a few minutes.
