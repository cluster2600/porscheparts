# Pad-height study of the steel concept of the Turbo carrier — 1 January 2027

> [!CAUTION]
> Concept study only. No specimen of 993 115 021 53 has been measured or scanned, D01 to
> D09 stay open, and the part stays `safety_critical` and `concept`. The interfaces are the
> assumptions and photo estimates of
> [the corrected inputs](../web-geometry-20261223/README.md), used as
> [decision 0026](../../../../docs/decisions/0026-engine-carrier-photo-estimates-in-concept-studies.md)
> allows. Sheet thickness, pad height, edge depth and the inside radius of the bends are
> choices of this concept: none describes the original part, and whether the car leaves
> room for a pad taller than 95 mm is not known. None of the three joints is the real
> joint. "Meets the screening" refers to declared screening limits on a placeholder yield.
> Nothing here supports fit, strength, fatigue life or manufacture.

**State: run and read on 1 January 2027.** The plan and the run script were frozen and
committed before the first production run. The 48 runs and the bent strip ran from that
commit, and the stresses were read afterwards by the rules of the plan.

With the pad compared, 4 mm sheet on the 95 mm pad lies above the service limit at the
highest load under each of the three joints. The sizing study found that candidate to
meet the screening: its verdict compared the eight stations only. It printed the stress
in the bend beside the bolts, 165 MPa against the limit of 140, as the largest stress of
its field and used it in no verdict. See "What the runs show".

## The question

If the pad is made taller, so that the folds move away from the bolts: do the bends come
clear of the zone in which nothing is read around the bolted joint, do the washers seat
on flat web, and does every comparison with a screening limit then come out below its
limit under each of three idealisations of the bolted joint, at the nominal and at the
highest load, and at what mass?

## Why this study

The [sizing study](../steel-concept-sizing-20261231/README.md) screened sheet of 3, 4 and
5 mm with edges 40 to 60 mm deep on a pad 95 mm high. It leaves three things open.

- Under the load cases the largest stress of its fields sits, in most cases, in a bend
  next to a bolt, beside or under the zone that is left out around a washer, and in most
  of those the same bend carries more inside that zone than the value read. The reading
  stops there, and what it finds depends on how the bolted joint is idealised.
- With a pad 95 mm high the flat web between a bolt centre and the nearest bend is
  10.25 mm in 4 mm sheet and 8.25 mm in 5 mm sheet: a washer of 20 mm has no flat seat in
  5 mm sheet.
- Its verdicts for 4 mm sheet at the highest load rest on comparisons within 5 % of their
  limits.

## Model

Eight candidates: sheet of 4 and 5 mm, each with a pad 95, 105, 115 and 125 mm high. A
candidate is named by the two numbers: 4/115 is 4 mm sheet with a pad 115 mm high. Every
candidate has edges 40 mm deep and bends with an inside radius of one and a half sheet
thicknesses.

- **Pad height.** The height of the web between its two outlines over the straight part
  of the pad. The bolt pattern stays where it is, centred in that height, so a taller pad
  puts more flat web between the bolts and the folds. Beyond the rounding the arms taper
  to the same tip height as before, so a taller pad also makes the arms steeper and the
  section at the pad edge deeper.
- **Three joints.** The bracket is one rigid body; which nodes of the web it holds is the
  joint of a run.
  - *Hole walls*: the nodes on the walls of the four bolt holes, through the thickness of
    the web. The least a bolt can hold: its shank in the hole and no grip under the washer.
  - *Washers*: the nodes of the web within a washer radius (10 mm) of one of the four
    bolt centres. The joint of every earlier study.
  - *Bracket face*: the nodes of the web within a washer radius of the quadrilateral
    through the four bolt centres, held as if the web were bonded to the bracket. The
    most a bracket can hold.

  No bolt, preload, contact or friction is modelled, what the face of the real bracket
  covers is not known, and the real joint need not lie between the three in every respect.
  In 5/95 the bends begin 8.25 mm from a bolt centre, so its washer and face joints also
  hold a part of both bends.
- **One mesh per candidate and level.** The three runs of a candidate at a level use one
  mesh and differ only in the nodes the bracket holds.
- **Solid, mesh levels, mounts, loads and interfaces** are those of the sizing study:
  built by [bend_model.py](../steel-concept-bend-radius-20261231/bend_model.py), ten-node
  tetrahedra, linear statics, CalculiX 2.24 on one thread, meshes from Gmsh 5.0.0 at 4 mm
  with two elements through the sheet in a bend and at 3 mm with three. Steel with
  E = 210,000 MPa, a Poisson's ratio of 0.3 and 7850 kg/m³ is an assumption; no grade is
  selected.
- **Mesh at the bolts.** No refinement is added around the bolt holes: the size there is
  what the grading from the bends gives. So the mesh at the held nodes gets coarser as
  the pad gets taller, and a difference between two pad heights holds a part that comes
  from the mesh at the joint.
- **Mass** is the volume of the drawn solid at 7850 kg/m³. Tubes, welds and fasteners are
  not in it.

4/95 and 5/95 under the washer joint are the candidates 4/40 and 5/40 of the sizing
study, made again by this study's run script.

## Frozen before the first production run

`plan.json` has SHA-256 `611e168fd23989dcc88c27da0e7415821f041420402d2536474c95a51b05e65f`.
[pad_model.py](pad_model.py), which builds, meshes and runs, has SHA-256
`121436457add0a1ed86eb374280454b296f6a0ac5b11e1a44bc7a1d891e41f25`. It reads the travel of
the bracket and the balance of forces only. Every run record carries a fingerprint of
both files, of the five sources reused from the two earlier studies, of the tool versions
and of its own settings. Both files were committed before the first production run.

The plan fixes, among other things:

- **one zone for the three runs of a candidate.** Nothing is read at a node within half
  a washer plus two sheet thicknesses (18 and 20 mm for 4 and 5 mm sheet), in plan, of the
  quadrilateral through the four bolt centres, down to one sheet thickness below the
  middle of the web. That is the area the widest of the three joints holds, grown by two
  sheet thicknesses; it contains the zone the earlier studies left out around each washer.
  The ends are left out as before;
- **the pad as a fifth reading.** Beside the four stations on each side, the pad is every
  node less than 96 mm from the middle of the bar that is not left out. Its value is
  compared with the screening limits as a station value is. It is the planned reading of
  what the sheet carries beside the bolts, which the earlier studies reported only as the
  largest value of the field;
- **bends clear of the zone.** The bends of a candidate are clear when no node of a bend
  is left out around the bolted joint at the fine level. By the drawing that is so for a
  pad taller than 110.5 mm in 4 mm sheet and 118.5 mm in 5 mm sheet: for 4/115, 4/125 and
  5/125. Where the bends are not clear, the zone hides a part of the bends beside the
  bolts, and the candidate cannot meet the screening: it can come out as not meeting it,
  or as undecided;
- **the verdict under a joint**, by the first of three rules that applies: not met when a
  comparison is above its limit; undecided when the bends are not clear, or when a value
  that is not converged is larger than its limit, or when no value of a compared case is
  converged, or when the travel of the bracket in a service case is not converged;
  otherwise met. A failed run, runs of a level that are not on one mesh, joints out of
  order and a bent strip that misses its limit make a candidate undecided before that;
- **the verdict across the joints.** A candidate meets the screening when it meets it
  under each of the three joints. When the three verdicts differ it is reported as
  depending on the joint;
- **the order of the three joints.** On one mesh, a joint that holds the nodes of another
  and more cannot let the bracket travel further under its own load. The travel per unit
  load under the face joint must be at most that under the washer joint, and that at most
  that under the hole joint, within one part in a million;
- convergence, the bent strip, the load cases and the screening limits as in the sizing
  study: a value counts as converged when it changes by less than 5 % from the coarse to
  the fine level, and the travel of the bracket by less than 1 %;
- two comparisons that are reported without a threshold: every value against that of the
  lowest pad of the same sheet, and the values under the three joints against each other.

The plan also lists what had been seen before it was frozen: the results of the sizing
and buckling studies; a pilot with the shell model of the study of 30 December, outside
the repository, in which a taller pad lowered the largest station value under 1 kN down
by 5 to 14 % and raised the value at the pad edge under a couple; the meshes of the eight
candidates at both levels, without a solve; two trials of the run script at sizes that
are not a level of the plan, read for the travel of the bracket and the balance of forces
only, whose stress fields were deleted unopened; the bent strip of the sizing study; and
a review of a draft of the plan and of the run script by two AI readers, whose seventeen
points were applied before the freeze.

## How the stresses are read

[summarise.py](summarise.py) was written after the freeze. It takes the functions that
read a stress field, judge convergence and combine the load cases from the readers of the
[bend-radius study](../steel-concept-bend-radius-20261231/summarise.py) and of the
[sizing study](../steel-concept-sizing-20261231/summarise.py), used as they are; the
summary records the SHA-256 of both files. Its own part is what the plan adds: the one
zone, the pad, the order of the joints, the verdict across the joints and the two
comparisons.

- Stresses are von Mises stresses at nodes. Positions are those before the bar is bent.
- A node is in the flat web, in a bend or in a folded edge by its position, as in the
  earlier studies. Item 11 of "Departures and additions" says how the distance from the
  outline is taken where the outline is rounded, and what hangs on it.
- Under a load case the stress tensors of the unit loads are combined at every node, then
  the von Mises stress is taken, for every combination of signs the case asks for.
- A pad value comes with its distance from the nearest bolt centre and from the rim of
  the zone. The zone has a floor, one sheet thickness below the middle of the web: a value
  read under that floor, in a bend or an edge, lies inside the rim in plan and is given as
  "below the floor of the zone".
- The largest stress at any node that is not left out is reported and is not compared
  with a limit.

The plan leaves these points open. They were settled when the script was written or when
it was reviewed (see "Departures and additions"), before it read a run of the fine level:

- **Undecided.** The plan words two reasons of its second rule for a stress: a station
  value or the pad value that is not converged and lies above its limit, and a case in
  which no station value and no pad value is converged. The summary gives the reason in
  those words and says whether it is a station value or the pad value.
- **A failed run.** Where a run of a candidate under a joint fails at one level, the page
  shows no value of that candidate under that joint, at either level. What its other run
  gave stays in the readings.
- **The order of the joints after a failed run** is judged between the runs that are
  left, as the plan says. If the washer run is the one that failed, the bracket face is
  then compared with the hole walls directly.
- **Runs of a level that are not on one mesh.** The plan leaves such a candidate
  undecided. For its bends, the summary then keeps the largest number of bend nodes in
  the zone that any of its runs gave.
- **Bent strip.** Had the strip missed its limit for a thickness, the script would stop
  before writing the page, as the reader of the sizing study does: the page has no layout
  that leaves out the bends of one thickness.
- **The largest of the three joints.** Where the page gives one value for the three
  joints, it is the largest of those that are converged, and the cell is marked when a
  value under one of the joints is not converged and so left out. Before the fine level
  was read the mark was set only when a joint had no converged value at all; item 10 of
  "Departures and additions" says why that was widened.
- **On a limit.** A value exactly on its limit counts as below it, as the plan says. The
  page prints a compared stress with the six figures the readings hold, and a ratio that
  would print as 1.000 without being one with as many decimals as it takes to tell.
- **Rounding.** Numbers are rounded once. The readings hold six figures of every stress,
  the summary keeps nine figures of what it derives, and RESULTS.md prints from those. A
  stress whose six figures sit exactly half-way between two numbers of three figures may
  be one off in its last figure against the value the solver gave; RESULTS.md names
  those, under "What ran".

## What the runs show

Six things to take from the tables of [RESULTS.md](RESULTS.md). A ratio is the largest
converged stress of a candidate over its screening limit, at the highest load; in every
candidate and under every joint it is read in the pad, in the load case rough road down.

- **With the pad compared, 4 mm sheet on the 95 mm pad does not meet the screening at the
  highest load.** Under the washer joint 4/95 is the candidate 4/40 of the sizing study,
  run again on the same mesh with the same station values. At the eight stations its
  ratio is 0.964; that is what the sizing study compared, and why it found the candidate
  to meet the screening. In the bends beside the bolts, which this study reads as the
  pad, the ratio is 1.178 under the washer joint, 1.057 under the hole joint and 1.239
  under the face joint. The sizing study printed that stress, 165 MPa against the limit
  of 140, as the largest stress of its field and used it in no verdict. Its verdict for
  this candidate holds for the eight stations, not for the sheet beside the bolts. The
  pad of 4/95 is read in part only: the zone hides a part of its bends, and its value is
  read below the floor of the zone. At the nominal load its ratio is 0.639 to 0.749 and
  it is undecided, because its bends are not clear of the zone.
- **The value read in the pad falls as the pad gets taller, and in 4 mm sheet it ends
  just below the limit.** Across the three joints the ratio is 1.036 to 1.107 for 4/105,
  0.979 to 1.005 for 4/115 and 0.958 to 0.991 for 4/125. The pads of 4/95 and 4/105 are
  read in part only, and the mesh at the joint changes with the pad height: a difference
  between two pad heights is not all due to the pad. 4/105 does not meet the screening
  at the highest load; at the nominal load it is undecided, as 4/95 is. 4/115 lies within
  about 2 % of the limit on either side: above it by 0.06 % under the hole joint and by
  0.51 % under the face joint, where it does not meet the screening, and 2.05 % below it
  under the washer joint, where it is undecided. 4/125 meets the screening under each
  joint, at 3.81 kg. Its margin is 0.90 % under the hole joint, 3.83 % under the washer
  joint and 4.21 % under the face joint. The smallest of the three is smaller than the
  5 % by which a value may change between the two meshes and still count as converged,
  about as large as the 0.88 % by which that value rose from the coarse to the fine
  mesh, smaller than the 2.9 % by which the bent strip of 4 mm sheet reads the inside of
  a bend low at the fine level, and smaller than the 3.5 % between the three joints. All
  three values are read on the inside surface of a bend, 38.5 to 39 degrees round it,
  within the range over which the strip is judged. A verdict that rests on a comparison
  this close is not settled. 4/125 meets the screening in the sense of the plan, and the
  study supports no more than that.

  What leaves 4/115 undecided under the washer joint is a rule of the plan. The travel of
  the bracket under a load case counts as converged only when the travel per unit load
  of every unit case it uses is, and the travel per unit couple changed by 1.49 % between
  the two meshes, where the plan allows less than 1 %. One service case uses the couple,
  launch first gear. Its travel changed by 0.13 % and comes to 0.17 of its limit at the
  highest load. The rule was applied as frozen. Judged on the travel under the load case
  instead, 4/115 would meet the screening at the nominal load under each joint, at
  3.67 kg; at the highest load it lies above the limit under two joints either way.
- **5 mm sheet.** 5/125 meets the screening under each joint with a ratio of 0.653 to
  0.671, at 4.72 kg. 5/95, 5/105 and 5/115 are undecided by rule: their bends are not
  clear of the zone, so the sheet beside the bolts is read in part only. What is read of
  them gives ratios of 0.679 to 0.894.
- **Not every value falls with a taller pad.** Under 1 kN front to back the pad value of
  the tallest pad is 1.032 to 1.081 times that of the lowest. Under the couple the
  largest station value of the tallest pad is 1.138 to 1.215 times that of the lowest
  under the hole and washer joints. Under fore aft 3g and under impact 11g the largest of
  the values under the three joints rises with every step of the pad height, in both
  sheets. Fore aft 3g stays below its limit, at 0.79 of it at most. Impact 11g has no
  screening limit and is compared with nothing; its values at the highest load, 675 to
  934 MPa in this linear model, lie above the placeholder yield in every candidate.
- **Where the values are read.** The pad values behind the verdicts are read in a bend:
  below the floor of the zone for the pads of 95 mm, outside its rim for the others.
  Under 1 kN along the bar and under the couple, 20 of the 48 pad values sit in the flat
  web less than half a millimetre outside the rim of the zone. A largest value on the rim
  of what is read suggests that the stress goes on rising inside the zone. That was not
  looked at. The zone is also where the three joints hold the web differently, so it is
  where they can be expected to differ most.
- **Convergence.** Every station and pad value per unit load changed by less than 5 %
  between the two meshes. Under the load cases one value did not: the pad value of 5/95
  under the washer joint in the cornering case, which changed by 5.4 % and lies far below
  its limit. One travel per unit load did not: that of 4/115 under the washer joint,
  under the couple.

The list below is written by `summarise.py` and is the list RESULTS.md starts with.

<!-- in-short:begin -->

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

<!-- in-short:end -->

## Departures and additions

Nothing in `plan.json` or in `pad_model.py` was changed after the freeze. What the plan
left open, and what was added to it, is listed here.

1. **The reader was tried on coarse runs while the fine runs were going.** It was written
   during the production runs and tried on the coarse runs as they finished: first 4/95
   and 4/105, then 4/115, then all eight candidates under the three joints, each time
   with the coarse run standing in for the fine one. The coarse-level values of all 24
   coarse runs were therefore seen before the reader was finished and before the fine
   level existed, and so were the verdicts those values would give: the pad value was
   the largest compared value in every candidate, 4/95 and 4/105 lay above the service
   limit at the highest load under each joint, and 4/115 lay within 3 % of it on either
   side, depending on the joint. The rules of the reading were frozen in the plan before
   that. What was added to the page after those trials is in items 2, 6 and 8; no rule
   that decides a value or a verdict was written or changed after them.
2. **Stations alone beside the pad.** The trial showed the pad value above every station
   value in the cases that govern. A table of RESULTS.md and three items of the list
   above therefore set the largest converged stress at the eight stations alone, as the
   earlier studies read it, beside the pad value, and say where the pad values that
   govern lie against the zone. They are drawn from the summary and the comparisons and
   change no verdict.
3. **Distance from the zone.** The plan asks for the distance of a pad value from the
   zone around the bolted joint and does not define it. It is the distance in plan from
   the rim of the zone; it is zero or negative for a node under the floor of the zone,
   and the readings say of every such value whether it lies under that floor.
4. **The pad per load case.** As in the sizing study, the values per region of a strip
   and of the pad are read for the unit loads; under a load case the value of the strip or
   of the pad is read, with its region.
5. **Files.** The plan names no files. The readings fill six files, one per joint and mesh
   level, and the two comparisons that carry no threshold fill
   [results/comparisons.json](results/comparisons.json) beside the summary, so that every
   file stays below 1 MiB.
6. **Additions to the two comparisons.** By pad height: beside the value at every
   station, the largest converged value of the eight stations and the travel of the
   bracket are set against those of the lowest pad of the same sheet. That largest value
   is not always read at the same station in two candidates. By joint: beside the values
   per station and for the pad, which the plan asks for, the comparisons hold for every
   load case the largest converged value under each joint, with the strip it was read in.
   The three are not always read in the same strip, so the factor the list above gives
   between the joints is taken strip by strip.
7. **Against the sizing study.** Beside what the plan asks, it is reported whether the
   solver deck is the same file, and how many of the station values were read at the same
   node.
8. **A review of the reader before it read the fine level.** While the fine runs were
   going, one AI reviewer that had no part in writing the reader compared it with the
   frozen plan, rule by rule. It is not a review by an engineer, and it looked at no
   result. It found no case in which the reader gives a verdict or a number other than
   the plan asks. It found the following, and the reader as committed carries the
   corrections:
   - The script stopped with an error where the plan says "undecided": when the three
     runs of a candidate at a level are not on one mesh.
   - The mark for a value read at an element of poor quality was printed in one table
     only. It is now printed wherever such a value is printed.
   - The reason given for an undecided comparison called the pad value "a station value".
   - A sentence of the list above gave one factor "between the three joints" that mixed
     values read in different strips. See item 6.
   - Cells that give the largest of the values under the three joints did not say that a
     value that is not converged is left out of them.
   - The candidates that meet the screening with a comparison within 5 % of a limit were
     in the summary and not on the page. The plan asks that they be named.
   - Sentences of the page that hold only when every run counts ("every candidate",
     "every value is converged") were printed unconditionally.
   - Smaller points: the file named for the station values, the legend of the mark for a
     value that is not converged, how a value under the floor of the zone is worded when
     its distance rounds to zero, and the points now listed under "How the stresses are
     read".
9. **Two more trials before the fine level was read.** Both ran on copies of the trial
   runs of item 1, with the coarse level standing in for the fine one; neither is a
   result, and no rule of the reading was changed after them.
   - *A failed run.* Two runs of the copy were marked as failed, one at each level. The
     reader left the candidate undecided under that joint only, named the two runs, put a
     dash in the cells of that joint and changed nothing else.
   - *The tests against the page.* The tests compared the page only as a whole with what
     the reader writes again, so an error in the page writer would have passed them. Two
     tests now work out again, from the runs, the readings and the summary, the list the
     page starts with and every table of the page. They were then tried: thirty errors
     were written into the page writer of a copy, one at a time (a wrong candidate named
     as the lightest, a ratio 1 % off, two columns swapped, the nominal load under the
     words "highest load", a distance to a bolt centre given as the distance to the rim,
     and so on), and the page written again each time. Each of the thirty failed one of
     the two tests and no other test. The thirty were chosen by the author of the tests;
     a change that nobody thought of is not covered by that count. The sentences between
     the tables are still compared as a whole only; the head of the test file says so.
   - *The tests against the rules.* Twelve more errors were written, one at a time, into
     the part of the reader that applies the rules of the plan: bends that are clear
     treated as not clear, "undecided" in place of "depends on the joint", the heaviest
     candidate that meets named as the lightest, the washer judged by its diameter, a
     ratio upside down, and so on. Each failed a test. Two of them failed only the tests
     of the page; the test of the comparisons now holds those two values as well. A rule
     that the trial runs do not exercise could not be tried this way: a value that is
     not converged, and a failed run.
10. **After the fine level was read.** The 48 runs ended at 10:34 on 1 January 2027 and
    were first read at 11:11. Every test passed on that first reading as the tests stood
    before it. Reading the page then showed things it did not say, and the page writer
    was changed for them in two rounds; after each round the reader ran again over the
    same stress fields. No value of the readings and no verdict changed: the six files of
    readings, `runs.json`, `strip-check.json` and `summary.json` are byte for byte those
    of the first reading, and `comparisons.json` differs from it by one key more,
    `not_converged`, in each of its 192 entries under `by_joint.load_cases`.
    - *What the page did not say.* One pad value under a load case is not converged: that
      of 5/95 under the washer joint in the cornering case (at the nominal load 19.6 MPa
      at the coarse level and 20.7 MPa at the fine level, 5.4 %). Every value per unit
      load is converged; under a load case a value is judged again, on the combination of
      signs that is largest at the fine level. The first page listed what is not converged
      per unit load only. In the table of the load cases its cell for 5/95 gave a factor
      of 1.296 "between the three joints" with no mark: the pad value under two joints
      against a station value under the third, because the pad value of the third was
      left out.
    - *First round.* Such a cell now carries the mark for a value that is not converged,
      and the text above the table says what the factor then means. The values that are
      not converged under a load case are listed under "Convergence" with both mesh
      levels, and named in the list above. They are kept in `results/comparisons.json`
      under `not_converged`. A candidate that is undecided for a reason under some of the
      joints only is named with those joints. The tests hold each of these.
    - *What it does not touch.* The value lies at 0.15 of its limit at the nominal load
      and at 0.24 at the highest, and 5/95 is undecided because its bends are not clear
      of the zone: no verdict hangs on it.
    - *Second round, after the checks of item 11.* A candidate that is undecided at one
      load level only is named with that level: 4/95 and 4/105 are undecided at the
      nominal load and do not meet the screening at the highest. The travel that is left
      out of the table of the travel because it is not converged is named under that
      table, with its value. The values per region that changed by 5 % or more are counted
      under "Convergence". The legend says that no value on the page was read at a node
      of an element of poor quality. Three wordings were put right: the first page said
      that the earlier studies "read the eight stations only", where the sizing study had
      printed the stress beside the bolts and used it in no verdict; the two mesh levels
      of a value that is not converged read as a range; and the text above the tables of
      the load cases gave the mark as the only reason for which the three joints are read
      in different strips. The tests hold each of these as well.
    - The six points at the head of "What the runs show" were written after the reading
      and rewritten after the checks of item 11. A test works their numbers out again
      from the summary, the comparisons, the run records and the readings.
11. **Checked by three AI agents after the reading, before anything was committed.** None
    of this is a review by an engineer. Two agents recomputed results without opening
    `summarise.py` or the tests; the third set the prose against the results.
    - *From the result files.* One agent wrote its own parser for the solver's result
      files and its own reading of the plan: zone, ends, pad, stations, regions, load
      cases and convergence. The stress tensors of all 48 runs equal those the reader
      keeps. All 1,728 station and pad values per unit load and all 16,416 under the load
      cases agree with the readings to the six figures kept, at the same nodes. So do the
      counts of nodes left out and of bend nodes in the zone, the ratios of both tables
      of verdicts, and the one value and the one travel that are not converged.
    - *From the readings.* The other agent worked the verdicts out from the committed
      readings and run records by the text of the plan: the 48 verdicts under a joint,
      the verdicts across the joints, the lightest candidates, the fifteen notes under
      the tables of verdicts and the convergence of every travel. All agree.
    - *What differs: how far inside the outline a node lies.* The plan measures it
      "across the outline". The reader, with the function of the earlier studies, takes
      the gap to the outline along the height of the pad, at the node's own place along
      the bar, turned by the slope of the outline there. Where the outline is rounded
      that is not exactly the perpendicular distance. Measured as the perpendicular
      distance, 44 nodes of 5/125 at the fine level, 28 at the coarse level and a single
      node of 4/125 and of 5/115 count as bend instead of flat web; all lie on the drawn
      line where a bend leaves the web. 15 of the 5,184 values per region then differ:
      the largest value in the flat web of the pad-edge strips of 5/125, which comes out
      up to 6.8 % lower. No station value, no pad value, no count of bend nodes in the
      zone and no verdict differs. The reader's own check of its regions against the
      drawn solid gives 0.00335 mm for 4/95 and rises with the pad height to 0.00992 mm
      for 5/125, just inside the 0.01 mm of the rule. The reader was left as it is, so
      that the regions are those of the earlier studies.
    - *Where the plan can be read two ways.* The rule on the travel, as said under "What
      the runs show": it decides whether 4/115 is undecided at the nominal load. "Within
      5 % of its limit" is taken as 5 % of the limit; taken as 5 % of the value, one more
      comparison would be listed as close, that of 4/105 under the washer joint at the
      highest load (147 MPa). A comparison is made once per candidate, joint, load case
      and load level, on the largest converged value; made per station, the two values at
      the pad edge of 4/95 under the washer joint (134 and 135 MPa) would be listed as
      close as well. Neither of the last two touches a verdict.
    - *Not recomputed by either agent.* The largest stress of the field, the bent strip,
      the comparison with the sizing study, the tables by pad height and between the
      joints beyond spot checks, and the travel of the bracket from the result files
      other than for 4/115 under the washer joint. Rules that none of these runs
      exercises were not tried: a failed run, runs that are not on one mesh, a value
      exactly on a limit, a value that is not converged and lies above its limit.
    - *The prose.* The third agent set this README, the page, the note in the README of
      the sizing study and the paragraph of the part page against the results. It found
      every number equal to the results, and twelve places where the text said more or
      less than the results hold. All twelve were taken up. The largest: the sizing study
      had printed the stress beside the bolts and not "read the eight stations only"; the
      margins of 4/125 against the bent strip and against the change between the meshes;
      pads read in part set beside pads read in full; and impact 11g, which has no limit.
    - *The tests against errors, on these runs.* The trial of item 9 was run again on the
      48 real runs, on the reader as committed: 57 errors, written one at a time into a
      copy. 41 went into the page writer, 13 into the part of the reader that applies the
      rules of the plan, and 3 into the two readers it takes its functions from: a travel
      that is not converged no longer leaving a candidate undecided, "undecided" in place
      of "does not meet", and a stress counted as converged up to twice the change
      allowed. After each, the reader read the stress fields again and the tests ran. 56
      failed a test. The one that did not exchanges two numbers of the comparison with
      the sizing study that are both zero on these runs, so that the page is the same.
      These runs exercise two rules that the trial runs of item 9 could not: a value and
      a travel that are not converged. A failed run is still not exercised. The tests
      were those committed, less one check of this README that was added while the trial
      ran.

## Not done

- Any other way to hold the web at the bolts: a bolt with preload, contact and friction
  under the washers and the bracket.
- What the web carries inside the zone around the bolted joint. Under the two joints that
  leave the web between the bolts free, what that web carries is not read.
- Buckling of these candidates. The [buckling study](../steel-concept-buckling-20261231/README.md)
  covers a pad of 95 mm only.
- A bend as it is made: thinning, residual stress and work hardening from the bending,
  and how an edge would be formed along a rounded outline.
- Sheet of 3 mm, another edge depth, inside radius, outline or tip height; a pad lower
  than 95 mm, taller than 125 mm or between the four heights.
- Whether the car leaves room for a taller pad.
- Welds, bolts, tubes and contact; fatigue. The fatigue screening value of the criteria
  file is not applied.
- The ranges of the interfaces, the supports on springs or with both ends held: one
  support and the study values only.
- Convergence beyond two mesh levels, and a mesh at the joint that stays the same as the
  pad gets taller.

## Files

| File | What it does |
|---|---|
| [plan.json](plan.json) | candidates, joints, mesh levels, reading rules, criteria and limits, frozen first |
| [pad_model.py](pad_model.py) | builds every candidate with the model of the bend-radius study, meshes it once per level, runs CalculiX under the three joints, fingerprints every run; reads no stress |
| [summarise.py](summarise.py) | reads the stresses by the plan, writes `results/` and RESULTS.md, and checks them |
| [results/runs.json](results/runs.json) | the run records: mesh, held nodes, travel, balance of forces, hashes of the kept files. Its `mass_kg` comes from the volume of the mesh after the bar is bent; the pages take the mass from `volume_drawn_mm3`, as the plan asks |
| `results/readings-JOINT-LEVEL.json` | what was read from the stress fields, per joint (`hole`, `washer`, `face`) and mesh level (`coarse`, `fine`) |
| [results/strip-check.json](results/strip-check.json) | the bent strip at the two thicknesses |
| [results/summary.json](results/summary.json) | run checks, zone, order of the joints, convergence, verdicts and load cases derived from those |
| [results/comparisons.json](results/comparisons.json) | the values by pad height and by joint, side by side |
| [RESULTS.md](RESULTS.md) | the tables |

The five sources reused from the earlier studies are `bend_model.py` and `strip_check.py`
of the bend-radius study and `shellfe.py`, `carrier_model.py` and `solid_check.py` of the
study of 30 December; the plan holds their hashes. Solver output and stress fields stay
outside Git. The run records hold the SHA-256 of every result file and of the node
positions; no test can check those hashes.

## Run it again

```bash
python pad_model.py WORK/runs                        # 48 runs, one at a time
python pad_model.py WORK/strip --strip
python summarise.py --work WORK/runs --strip WORK/strip/strip-check.json
python summarise.py --check                          # rebuilds summary, comparisons and page from results/ and compares
```

The 48 runs took 3 h 41 min by the clock, one at a time on one thread, 214 minutes of it
in the solver: 1.5 to 2.5 minutes for a run of the coarse level, 5 to 10 for a run of
the fine level. The result files the readings are taken from take 11.0 GB and stay
outside Git. The bent strip takes seconds. The reading takes 4 minutes the first time
and under a minute afterwards, from the fields it keeps beside the result files. The
fine level is run with a memory cap of 22 GB for the solver. `--check` needs no solver
and no extra package. It cannot rebuild the six files of readings, which need the
stress fields. The tests tie them to the committed runs as far as that goes without the
fields: every reading must sit in the strip of its station or in the pad, outside the
zone and the ends, in the region its position gives; the node counts of a run must be
those of its record; the value of a strip or of the pad must be the largest of the values
of its three parts, and no value may exceed the largest value of its field; a load case
with one component must be its unit load scaled, at the same node, and the others must
lie between two bounds from their unit loads. That a reading is the largest value of its
strip or of the pad, and how many nodes of a bend the zone holds, is confirmed only by
`summarise.py --work`, with the fields.
