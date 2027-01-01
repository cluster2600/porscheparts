# Sizing study of the steel concept of the Turbo carrier — 31 December 2026

> [!CAUTION]
> Concept study only. No specimen of 993 115 021 53 has been measured or scanned, D01 to
> D09 stay open, and the part stays `safety_critical` and `concept`. The interfaces are the
> assumptions and photo estimates of
> [the corrected inputs](../web-geometry-20261223/README.md), used as
> [decision 0026](../../../../docs/decisions/0026-engine-carrier-photo-estimates-in-concept-studies.md)
> allows. Sheet thickness, edge depth and the inside radius of the bends are choices of this
> concept: none describes the original part. "Meets the screening" refers to declared
> screening limits on a placeholder yield. Nothing here supports fit, strength, fatigue life
> or manufacture.

**State: read.** The plan was frozen before the first production run. Every planned run
ran, every frozen limit on the model is met, and the stresses were read by a script
written after the freeze. On 1 January 2027 the delivered study was reviewed by AI
reviewers that had no part in making it, and the corrections were looked at again the
same day; what they found, and what was changed for it, is listed under "Departures and
additions". That is not a review by an engineer, and it changes nothing in the caution
above.

**Read further on 1 January 2027.** The
[pad-height study](../steel-concept-pad-height-20270101/README.md) runs 4/40 and 5/40
again and compares with the screening limits what the sheet carries in the bends beside
the bolts, which this study prints as the largest stress of the field and uses in no
verdict. Compared that way, 4/40 lies above the service limit at the highest load under
each of three idealisations of the bolted joint; 5/40 stays below its limits as far as
it is read, and that study leaves it undecided, as it leaves 4/40 at the nominal load,
because the zone in which nothing is read hides a part of their bends. The verdicts
below are those of this study's plan: they compare the eight stations. The other seven
candidates were not read that way.

## The question

With the folds drawn as bends, which combinations of sheet thickness and edge depth bring
every comparison with a screening limit below the limit, at the nominal and at the highest
load, and at what mass?

## Why this study

The [bend-radius study](../steel-concept-bend-radius-20261231/README.md) draws the folds of
one section of the concept as bends: 3 mm sheet with edges 40 mm deep. At the highest load
that section is above a screening limit in three load cases. That study does not say what
thickness or depth would bring them below.

## Model

Nine candidates: sheet of 3, 4 and 5 mm, each with edges 40, 50 and 60 mm deep. A candidate
is named by the two numbers: 4/50 is 4 mm sheet with edges 50 mm deep.

- **Sheet.** The open folded section B of the
  [study of 30 December](../steel-concept-20261230/README.md) with the outline G of its
  addendum, rounded over 30 mm either side of the pad end. The edge depth is measured from
  the middle of the web to the free edge.
- **Bends.** Every fold is a bend with an inside radius of one and a half sheet
  thicknesses: 4.5, 6 and 7.5 mm.
- **Solid.** Built by [bend_model.py](../steel-concept-bend-radius-20261231/bend_model.py)
  of the bend-radius study, used as it is. Ten-node tetrahedra (C3D10), linear statics,
  CalculiX 2.24 on one thread, meshes from Gmsh 5.0.0. Steel with E = 210,000 MPa, a
  Poisson's ratio of 0.3 and 7850 kg/m³ is an assumption; no grade is selected.
- **Mesh.** Two levels: 4 mm with two elements through the sheet in a bend, and 3 mm with
  three. With the inside radius in proportion to the sheet, the bends of the three
  thicknesses are meshed in the same proportions.
- **Bracket, mounts, loads and interfaces** are those of the two earlier studies. The
  stated ranges of the interfaces are not covered again here.
- **Mass** is the volume of the drawn solid at 7850 kg/m³. Tubes, welds and fasteners are
  not in it.

The candidate 3/40 is the run "G, 4.5 mm" of the bend-radius study, made again by this
study's run script.

## Frozen before the first production run

`plan.json` has SHA-256 `72555f1f20c3a1372b5b63fbd20926e83137e872388035fde543cf0bad57611f`.
[sizing_model.py](sizing_model.py), which builds, meshes and runs, has SHA-256
`04e0b1331266fcbd999f431f624e9dd41b7becf51bfb7971ced1ffd29fabb04e`. It reads the travel of
the bracket and the balance of forces only. Every run record carries a fingerprint of
both files, of the five sources reused from the two earlier studies, of the tool versions
and of its own settings.

The plan fixes, among other things:

- what is left out when a stress is read, as in the bend-radius study. The zone around a
  washer grows with the sheet: 16, 18 and 20 mm from a bolt centre for 3, 4 and 5 mm sheet,
  down to one sheet thickness below the middle of the web;
- the stations, their strips and the three parts of a strip;
- a value counts as converged when it changes by less than 5 % from the coarse to the
  fine level, and the travel of the bracket by less than 1 %;
- the bent strip: for each sheet thickness, at the fine level, the mean stress on its
  inside surface must be within 10 % of the exact value, or the three candidates of that
  thickness are undecided;
- when a candidate meets the screening, when it does not, and when it is undecided;
- a comparison within 5 % of its limit is listed as close, and does not change a verdict;
- the load cases and screening limits of the study of 30 December, unchanged.

The plan also lists what had been seen before it was frozen: the results of the two
earlier studies, and the review of the first summary of the bend-radius study; a beam
estimate of the section at the pad edge, used to choose the three thicknesses and depths
so that the grid has candidates on both sides of it; the meshes of all planned runs; one
trial of the run script at a size outside the plan, read for the travel of the bracket
and the balance of forces only, whose stress field was deleted unopened; the bent strip
at the three thicknesses; and a pilot for a later study of buckling, outside the
repository, with the shell model of the study of 30 December. That pilot gave buckling
factors per unit load for the 3 mm sheet with the shallowest edges and set a flat plate
against its closed form, and read no stress.

## How the stresses are read

`summarise.py --work` reads the result file of every run, checks its SHA-256 against the
run record, and writes what it reads to
[results/readings-coarse.json](results/readings-coarse.json) and
[results/readings-fine.json](results/readings-fine.json). `summarise.py --work --beside`
opens the stress fields of the fine level once more and writes
[results/field-beside-washers.json](results/field-beside-washers.json): see "Departures
and additions". Everything else follows from the committed files and is rebuilt by
`summarise.py --check`.

The reader takes its functions from
[the reader of the bend-radius study](../steel-concept-bend-radius-20261231/summarise.py):
the same left-out zones, regions, stations and rule for the load cases, as the plan asks.
The summary records the SHA-256 of that file. When the file changes, `--check` fails
until the summary is rebuilt, and the change then shows in `results/summary.json`.

The plan leaves these points open. They were settled when the script was written, after
the freeze and before it read a result:

- **Close to a limit** is judged for a stress and for the travel of the bracket alike.
- **Undecided.** The plan names two reasons: a station value that is not converged and
  lies above the limit, and a failed run. The script adds two cases the plan does not
  word: no station value of a case is converged, or the travel of the bracket under a
  unit load of a service case is not converged.
- **The values per station of the load cases** are not committed a second time. They
  follow from the readings, and `--check` rebuilds them.
- **The values per part of a strip** are in the two files of readings. RESULTS.md counts
  how many of them changed by less than the rule allows and names the others.
- **On a limit.** A value exactly on its limit counts as below it: the reader of the
  bend-radius study compares with "at most". No compared value lies on a limit.
- **Rounding.** Numbers are rounded once. The readings hold six figures of every stress.
  The summary keeps nine figures of what it derives, and RESULTS.md prints a number from
  those or with the figures it is stored with. A stress whose six figures sit exactly
  half-way between two numbers of three figures may still be one off in its last figure
  against the value the solver gave; RESULTS.md names those, under "What ran". How far
  the largest stress of a field lies from the nearest bolt centre, and from the zone left
  out around a washer, is taken from the position of its node before that position is
  rounded to 0.01 mm.
- **Bent strip.** Had the strip missed its limit for a thickness, the script would stop
  before writing the page: the page has no layout that leaves out the bends of one
  thickness.

## What the runs show

All numbers are in [RESULTS.md](RESULTS.md). The list below is the one that page starts
with, word for word: `summarise.py --check` and a test fail when the two differ. The
text after it gives no number of its own.

<!-- in-short:begin -->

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

<!-- in-short:end -->

How to read that list:

- **A verdict is narrow.** It compares the largest converged station value of each load
  case with a screening limit, and the travel of the bracket with its limit. No verdict
  compares the largest stress of the field with a limit, as in the two earlier studies;
  under most unit loads it sits in the upper bend, a short way from a bolt. Joints, welds,
  bolts and fatigue are outside a verdict.
- **The largest stress is not at a station.** RESULTS.md gives the largest stress of the
  field under every load case, beside the station value the screening compares. In most
  cases it sits in the upper bend next to a bolt, beside or just under the zone left out
  around a washer. What that means differs with the sheet. In 3 mm sheet no node of the
  zone in the same bend carries a larger stress: the value is a largest value of that
  bend, and the zone does not cut it off. In 4 and 5 mm sheet a node of the zone in the
  same bend carries a larger stress in most of the values, 56 of 68 and 61 of 63: there
  the bend carries more inside the zone than the value says, and the value stands where
  the reading stops. What it carries most lies on the line where the bend leaves the
  web, next to the rim that the model holds rigid around the bolt; with the nodes on the
  two lines that bound a bend left out the counts are 54 of 68 and 57 of 63. A look
  close to the value shows only part of that: in 4/50 no node
  of the zone within 5 mm carries a larger stress, and one further along the same bend
  does in 18 of 24 values. In every sheet its size depends on how the bolted joint is
  idealised, because the model holds the bracket rigid a few millimetres away. The
  plan compares it with nothing and no verdict uses it. A reader should still know that
  it lies above a screening limit in candidates that meet the screening: in the three in
  3 mm sheet at the nominal load, and in the two in 4 mm sheet that meet it at the highest
  load. "Meets the screening" says nothing about that place.
- **In 5 mm sheet the washers have no flat seat.** The bends of the three candidates in
  5 mm sheet begin closer to a bolt than the zone the model holds rigid around it. The
  model therefore ties the start of each bend to the bracket, and a washer of the size
  assumed would sit partly on the bend. What that does to the stresses of those three
  candidates is not examined, and they are the ones that clear the screening by the
  widest margin. A tighter bend, a smaller washer or a taller pad would give the seat;
  none is in the grid.
- **The limits are placeholders.** The abuse limit is a placeholder yield stress and no
  grade is selected. With another yield stress the verdicts change.
- **A verdict that rests on a close comparison is not settled.** The bent strip shows
  that this mesh reads the stress on the inside of a bend a few per cent low, and a value
  may change by almost 5 % between the two mesh levels and still count as converged. A
  comparison closer to its limit than that could come out on the other side with a finer
  mesh. RESULTS.md lists every such comparison as close. At the highest load the verdict
  of every candidate in 4 mm sheet rests on one, on one side of the limit or the other.
  At the nominal load so does that of the two candidates in 3 mm sheet with the deeper
  edges.
- **What governs.** In every candidate the comparison nearest to its limit is the same
  load case, and its value sits in a bend at the pad edge. Deeper edges leave that value
  about where it is, or raise it; a thicker sheet lowers it.
- **Lightest of nine.** The mass is that of the sheet alone, and the grid has three
  thicknesses and three depths.
- **Stability is not examined.** A deeper or thinner edge is more slender.
- A fine mesh holds an element of poor quality. RESULTS.md shows which; no value was read
  at one of its nodes.

## Departures and additions

- The runs departed from the plan in nothing: every planned run ran at its planned size,
  none failed and none was replaced.
- The points the plan leaves open, and how they were settled, are listed under "How the
  stresses are read".
- The script was tried while the fine runs were still going, on the coarse runs alone,
  with the coarse level standing in for the fine one. That showed coarse-level values
  before the fine level existed. Its output was discarded. After that trial only wording
  and the layout of one table of the page were changed, and one test was widened to a case
  that does not occur in these runs. No rule that decides a value or a verdict was touched.
- The readings are committed as two files, one per mesh level: a single file would be
  larger than the repository accepts. The plan names no file for them.
- After the results had been read, two tables were added to RESULTS.md and one line to
  the list above: the largest stress in the field under every load case, beside the
  station value the screening compares. The plan reports that value per unit load and
  compares it with nothing. The reader had stored it for every load case at the first
  read, so the tables follow from the committed readings, and no stress field was opened
  for them. They were added because the verdicts alone do not show how much larger the
  stress beside the upper bolts is. No rule that decides a value or a verdict was
  touched, and no verdict changed.
- A flaw of the plan, found after the runs. The plan sets the inside radius of a bend to
  one and a half sheet thicknesses and did not look at the room that leaves beside the
  bolts. In 5 mm sheet it leaves too little: see "In 5 mm sheet the washers have no flat
  seat" above. The page and the list above now give the flat web between a bolt centre
  and the nearest bend for each sheet thickness, from the parameters of the runs. The
  frozen plan and run script are unchanged, and the three candidates were not run again.
- An independent review of the delivered study, on 1 January 2027 (commit `90e3bd1e`),
  by AI reviewers that had no part in making it: four of them, each with one question
  (the plan, a recomputation from the stress fields, the claims of the pages, the tests),
  and a second one to confirm or refute every finding of weight. It is not a review by an
  engineer. It found no wrong verdict and no reading that differs from the stress fields.
  It found the following, and the files as they are now carry the corrections:
  - Numbers rounded twice. The summary kept three or four figures of what it derives
    and the page printed fewer, so that some printed numbers were one off in their last
    figure: the mass of the lightest candidate that meets the screening at the highest
    load, and a number of ratios, travels of the bracket, mesh figures and changes
    between the mesh levels. The summary now keeps nine figures and the page prints from
    those, or prints a position with the figures it is stored with. Two choices inside
    the summary had used a number it had already rounded, the value nearest to its limit
    and the list of travels close to the limit; no verdict, list or order changed.
  - The values per part of a strip that did not converge were counted and not named.
    RESULTS.md now names them, and says so where such a value is the station value of
    its strip at the fine level. A station value of that kind still counts as converged
    when the largest value of its strip changed by less than the rule allows: the rule
    of the plan compares the largest value of the strip at the two levels, wherever it
    sits.
  - The item on the largest stress of the field said that the reading stops beside it.
    That holds for most of the values in 4 and 5 mm sheet and for none in 3 mm sheet.
    To say which, the stress fields of the nine runs of the fine level were opened once
    more, for one question: does a node of the left-out zone close to the quoted node
    carry a larger stress? The answers are in `results/field-beside-washers.json` and
    in RESULTS.md. No stress inside the zone is written down, and no verdict uses them.
    The distance of such a value from the zone is now taken from its position before
    that position is rounded. The question was too narrow: see the next entry.
  - This page left out two items of what the plan lists as seen before the freeze: the
    buckling pilot and the review of the first summary of the bend-radius study.
  - The tests let several kinds of change to the committed files pass: to the travel of
    the bracket, to the drawn volumes, readings moved from one candidate to another,
    and a change of the limits or of the loads. They now tie the reference candidate to
    the run it repeats in travel and volume, the volumes to each other across the grid,
    every reading to the edge depth and the node counts of its own run, the travel to
    its order across the grid, and the limits and the load file to fixed values. What
    they still take as written is said under "Run it again".
  - Smaller points: a value exactly on a limit, the wording of the page for a candidate
    left undecided by a failed run, the size of the kept files, and that the zone left
    out around a washer reaches over the bends beside the bolts in every sheet
    thickness.
- A second look, at those corrections, on the same day (commit `c9328dcb`), by AI
  reviewers of the same kind: two of them, and one more for each to confirm or refute
  every finding of weight. It is not a review by an engineer either. It recomputed the
  answers of the new file from the stress fields and found them as committed. It found
  the following, and the files as they are now carry the corrections:
  - The look beside the washers asked only for a node of the zone within 3 or 5 mm of
    the value. Where it found none, the pages called the value "a largest value of the
    bend itself". That was wrong for part of the values in 4 and 5 mm sheet: in 4/50 no
    node within 5 mm carries more, and one further along the same bend does in 18 of 24
    values. The fields were opened a third time, and the look now also
    follows the bend: for every value in a bend, does a node of the zone in the same
    bend carry a larger stress, at any distance? The pages now rest on that answer. The
    bend is told from the web and from the folded edge as in the readings, with the
    nodes on its two bounding lines counted as bend. As first written, that look stopped
    at the bolt nearest to the value: see the next entry.
  - One distance was still rounded twice. The reader of the bend-radius study takes the
    distance of the largest stress per unit load from the nearest bolt centre from a
    position already rounded, and one value was printed as 14.1 mm where the node lies
    14.05 mm away. These distances now come from the positions before they are rounded,
    with the look beside the washers. The reader of the bend-radius study is left as it
    is; whether its own page carries an error of that kind is not examined here.
  - The tests let a shift of the drawn volume of one whole sheet thickness pass. They
    now hold the drawn volume of every run to the volume of its mesh before the bar is
    bent, within 0.02 %.
  - Smaller points: what this page says of the trial run and of the buckling pilot seen
    before the freeze, that a depth below the floor of the zone is negative for a node
    above it, and the wording of three sentences.
- A third look, at the corrections of the second (commit `7182645e`), on the same day:
  one AI reviewer and a second one to confirm or refute its findings. It is not a review
  by an engineer either. It recomputed all 216 answers of the look beside the washers
  from the stress fields with its own code and found them as committed. It found the
  following, and the files as they are now carry the corrections:
  - **A wrong line on both pages, put there by the second correction.** The list that
    RESULTS.md and this page start with said that 288 of 288 station values changed by
    less than 5 %, and then named all nine candidates as exceptions. A name was used
    twice in the script that writes the page. No value was wrong and no test noticed;
    one does now.
  - **The look along the bend stopped at the nearest bolt.** The upper bend passes both
    upper bolts. For two values of 4/40 (braking at 1 g, nominal and highest load) the
    zone at the nearest bolt holds no larger stress in the bend, and the zone at the
    other bolt of that side does. The pages called those two values a largest value of
    their bend. The fields were opened a fourth time and the look now takes the zone at
    every bolt the bend passes: 56 of 68 values in 4 mm sheet, where the pages said 54.
    The counts of 3 and 5 mm sheet did not change.
  - **Where the bend carries more.** In every value where the bend carries more inside
    the zone, the node of the zone that carries the most lies on the line where the bend
    leaves the web, a fraction of a millimetre outside the rim that the model holds
    rigid around the bolt. The pages said that the size of the value depends on how the
    joint is idealised, and did not say that what the bend carries there sits at that
    rim every time. RESULTS.md now gives where it lies, and the counts without the nodes
    on the two lines that bound a bend.
  - **The volume tie.** This page said that a change made alike to the drawn and to the
    mesh volume of a run would still pass. For one run or one candidate it does not; for
    every run of one sheet thickness it does, and it can change a printed mass. And a
    shift of the drawn volume alone, by less than the 0.02 % of the tie, also passed and
    changed the printed mass of 4/40. The coarse level is now held within 0.004 %, and a
    test checks that the room this leaves cannot change a printed mass.

## Not done

- Buckling. A deeper or thinner edge is more slender; whether it stays stable is not
  examined here.
- A bend as it is made: thinning, residual stress and work hardening from the bending,
  and how a deeper edge would be formed along a rounded outline.
- Any thickness or depth between the three of each, or outside them; another section,
  outline or pad height.
- Welds, bolts, tubes and contact; fatigue. The fatigue screening value of the criteria
  file is not applied.
- The ranges of the interfaces, the supports on springs or with both ends held: one
  support and the study values only.
- Convergence beyond two mesh levels.

## Files

| File | What it does |
|---|---|
| [plan.json](plan.json) | candidates, mesh levels, reading rules, criteria and limits, frozen first |
| [sizing_model.py](sizing_model.py) | builds every candidate with the model of the bend-radius study, meshes it, runs CalculiX, fingerprints every run; reads no stress |
| [summarise.py](summarise.py) | reads the stresses by the plan, writes `results/` and RESULTS.md, and checks them |
| [results/runs.json](results/runs.json) | the run records: mesh, travel, balance of forces, hashes of the kept files. Its `mass_kg` comes from the volume of the mesh after the bar is bent, which is slightly more than that of the drawn solid; the pages take the mass from `volume_drawn_mm3`, as the plan asks |
| [results/readings-coarse.json](results/readings-coarse.json), [results/readings-fine.json](results/readings-fine.json) | what was read from the stress fields, per mesh level |
| [results/field-beside-washers.json](results/field-beside-washers.json) | for the largest stress of the field under every load case: where it lies against the zone left out around a washer, and whether a node of that zone carries a larger stress, close to it or in the same bend, and where the zone carries the most; for the largest stress per unit load: how far it lies from the nearest bolt centre; read from the stress fields after the review |
| [results/strip-check.json](results/strip-check.json) | the bent strip at the three thicknesses |
| [results/summary.json](results/summary.json) | verdicts, tables and checks derived from those |
| [RESULTS.md](RESULTS.md) | the tables |

The five sources reused from the two earlier studies are `bend_model.py` and
`strip_check.py` of the bend-radius study and `shellfe.py`, `carrier_model.py` and
`solid_check.py` of the study of 30 December; the plan holds their hashes. Solver output
and stress fields stay outside Git. The run records hold the SHA-256 of every result file
and of the node positions; no test can check those hashes.

## Run it again

```bash
python sizing_model.py WORK/runs                     # 18 runs, one at a time
python sizing_model.py WORK/strip --strip
python summarise.py --work WORK/runs --strip WORK/strip/strip-check.json
python summarise.py --work WORK/runs --beside        # only the look beside the washers, readings left as they are
python summarise.py --check                          # rebuilds summary and page from results/ and compares
```

The 18 runs took 2 h 12 min on one solver thread each, with another study running beside
them; the solver time of every run is in RESULTS.md. The fine level is run with a memory
cap of 22 GB for the solver. The result files the readings were taken from take 4.7 GB
and the node positions 0.15 GB; both stay outside Git.

`--check` needs no solver and no extra package. It cannot rebuild the two files of
readings or the look beside the washers, which need the stress fields. The tests tie
them to the committed runs as far as that goes without the fields: every reading must
sit in the strip of its station, outside the left-out zones, in the region its position
gives and no deeper than the edge of its own candidate; the node counts of a run must be
those of its record; a station value must be the largest of the values of its three
parts, and no value may exceed the largest value of its field; a load case with one
component must be its unit load scaled, at the same node, and the others must lie between
two bounds from their unit loads. That a reading is the largest value of its strip is
confirmed only by `summarise.py --work`, with the fields, and so is every answer of the
look beside the washers.

What the run script wrote into `results/runs.json` and `results/strip-check.json` is
taken as written: the travel of the bracket, the balance of forces, the volumes, the
mesh figures and the numbers of the bent strip. No test can rebuild them. The tests
check what ties them together: the travel per unit load falls with a thicker sheet and
with a deeper edge, the volume a millimetre of edge depth adds is even and in proportion
to the sheet, the drawn volume of every run lies within 0.02 % of the volume of its mesh
before the bar is bent, and within 0.004 % at the coarse level, the reference candidate
has the travel and the volume of the run of the bend-radius study it repeats, and the
bent strip is set against its exact solution. What these ties leave: a change made alike
to the drawn and to the mesh volume of every run of one sheet thickness would still
pass, and it could change a printed mass. A shift of the drawn volume alone is held to
the room the coarse level leaves, which is too small to change a printed mass.

The test of the rounding compares the printed masses, the values nearest to a limit, the
travels under the load cases and the station values with the committed files, cell by
cell. The other tables are printed by the same functions and are not compared cell by
cell.
