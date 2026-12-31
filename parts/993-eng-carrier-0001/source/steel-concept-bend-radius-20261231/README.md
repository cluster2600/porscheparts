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
commit `587943e3`, before any run at a planned size and before any stress of this model
was read. The nine runs of the plan ran once, from that commit, and all finished. The
stresses were read afterwards by [summarise.py](summarise.py), which was written from the
plan. The tables are in [RESULTS.md](RESULTS.md).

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
and 6 mm, whatever the mesh size. Solid elements returned it. This study therefore models
the sheet as a solid.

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

## Frozen before the first run

`plan.json` has SHA-256 `d9a200de695cdd09b12a6c266bae35f73936eda12f41289ca4cac184c0a7a04d`.
[bend_model.py](bend_model.py), which builds, meshes and runs, has SHA-256
`8e1c5324c81d2a98aa24a8460abbdd3001792e1fa9f92a9f2d7fe69984def523`. It reads the travel of
the bracket and the balance of forces only. Every run record carries a fingerprint of
both files, of the three sources reused from the study of 30 December, of the tool
versions and of its own settings.

The plan fixes, among other things:

- what is left out when a stress is read: the washers and the last 18 mm of the sheet at
  each end, as on 30 December, and nothing at a fold;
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

## What the runs show

All numbers are in [RESULTS.md](RESULTS.md), which starts with a short list.

- **The frozen limits are met.** The balance of forces closes within 3e-07 and the volume
  of every mesh is within 0.011 % of the drawn solid. The bent strip meets its limit for
  the three radii: at 1 mm in the bend its mean inside-surface stress is 2.1 to 4.4 % low.
- **The values are converged.** 127 of the 128 station values per unit load change by
  less than 5 % from the coarse to the fine level. The one that does not is the right pad
  edge of G with 3 mm under the couple (5.4 %). With 0.75 mm in the bends no station value
  of G with 4.5 mm moves by more than 1.6 %.
- **Front to back, the drawn bend changes nothing.** This is the weak direction of the
  study of 30 December. The station value still sits on the free edge of a folded edge, at
  all 32 stations, and the two models agree: every ratio lies between 0.977 and 1.03.
- **Under the down load and the couple, the largest stress is in a bend.** That is so at
  26 of 32 stations under the down load and at 30 of 32 under the couple. Under the down
  load it sits on the inside surface of the bend at the pad edge and where the arms start
  to lean, in all four runs. Under the couple it does so at the pad edge; where the arms
  start to lean it is on the inside surface in two runs and on the outside surface in the
  other two. The station values are 1.02 to 1.59 times those of the shell model under the
  down load and 1.04 to 1.24 times under the couple. The largest ratios are at the pad edge
  under the down load, 1.34 to 1.59. The shell model left out the place where the stress
  is highest.
- **The radius matters little at the stations.** 3 of 31 station values depend on it: the
  pad edge under the down load, both sides, and its left side under the couple. They fall
  by 6 to 8 % from 3 to 6 mm. Of the values per part of a strip, 27 of 92 depend on it.
- **The outline matters at the pad edge.** With the outline rounded over 15 mm instead of
  30 mm the station value at the pad edge is 1.21 times as high front to back, and 1.08 to
  1.12 times under the down load and the couple.
- **Screening limits.** 15 of 80 comparisons are above their limit. Three cases are above
  it at the highest load in all four runs: rough road down, launch in first gear and 3 g
  fore and aft. Six comparisons come out differently from the shell model of the same
  outline, all above here and below there: launch in first gear at the highest load in all
  four runs, and for the 15 mm outline also rough road down at the nominal load and clutch
  engagement at the highest load. The limits are declared screening values on a placeholder
  yield; a value below one is a screening result only.

**The largest stress in the field is read at the border of a left-out zone.** In 12 of
the 16 pairs of run and unit load it sits in the upper bend beside the upper bolts, 16 to
21 mm from a bolt centre. Nodes within 16 mm of a bolt centre are left out, and the
bracket is rigid within 10 mm. Under the couple it is 16.5 to 16.6 mm away in all four
runs, so it sits at the border of that zone and would move with its width, as the station
values of 30 December moved with the zone around a fold. How much of it comes from the
rigid patch of the bracket is not known. The plan reports this value and compares it with
nothing. The stations are not in that position: the nearest strip of a station starts
26 mm from a bolt centre.

What this means for the study of 30 December: its stresses front to back stand. Its
station values under the down load and the couple are lower than the stress in the folds
it left out, by up to the ratios above. Its comparison of the five sections is not
repeated here; only B with a rounded outline is modelled.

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
- The reading rules did not change after the first reading.

## Not done

- A bend as it is made: thinning, residual stress and work hardening from the bending,
  and how an edge that follows a rounded outline would be formed.
- Welds, bolts, tubes and contact; buckling of the edges in compression; fatigue.
- A stress beside a washer that does not depend on the width of the zone left out around
  it: the largest value in the field is read at the border of that zone.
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

The solver takes 8 to 12 minutes for a run at the fine level, on one thread; the one run
whose memory was measured, G with 4.5 mm, used 8.7 GB. The extra level took 21 minutes
under a cap of 22 GB. The kept files of the nine runs take 3.4 GB.

`--check` needs no solver and no extra package. It cannot rebuild `results/readings.json`,
which needs the stress fields. The tests tie the readings to the committed runs as far as
that goes without the fields. Every reading must sit in the strip of its station, outside
the left-out zones and in the region its position gives. A load case with one component
must be its unit load scaled, at the same node. The others must lie between two bounds
from their unit loads. That a reading is the largest value of its strip is confirmed only
by `summarise.py --work`, with the fields.
