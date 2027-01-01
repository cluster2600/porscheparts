# Buckling study of the steel concept of the Turbo carrier — 31 December 2026

> [!CAUTION]
> Concept study only. No specimen of 993 115 021 53 has been measured or scanned, D01 to
> D09 stay open, and the part stays `safety_critical` and `concept`. The interfaces are the
> assumptions and photo estimates of
> [the corrected inputs](../web-geometry-20261223/README.md), used as
> [decision 0026](../../../../docs/decisions/0026-engine-carrier-photo-estimates-in-concept-studies.md)
> allows. Sheet thickness and edge depth are choices of this concept: neither describes the
> original part. A buckling factor here is that of the ideal elastic model: a sheet that is
> perfectly flat and straight and never yields. It is not a collapse load, and no buckling
> criterion is registered for this part. Nothing here supports fit, strength, fatigue life
> or manufacture.

**State: read.** The plan was frozen before the first production run. Every planned run
ran, both frozen checks on the model are met, and the tables were derived by a script
written after the freeze. AI reviewers that had no part in making the study looked at it
on 1 January 2027; what they found is corrected, and listed under "Departures and
additions". It is not a review by an engineer.

## The question

At what multiple of each load does the ideal elastic model of each candidate of the sizing
study buckle, and in which part of the sheet?

## Why this study

The [study of 30 December](../steel-concept-20261230/README.md) lists the buckling of the
folded edges in compression as not done. The
[sizing study](../steel-concept-sizing-20261231/README.md) makes the edges deeper, and a
deeper edge is more slender.

## Model

- **Candidates.** The nine of the sizing study: sheet of 3, 4 and 5 mm, each with edges
  40, 50 and 60 mm deep. A candidate is named by the two numbers: 4/50 is 4 mm sheet with
  edges 50 mm deep.
- **Sheet.** The shell model of the study of 30 December, used as it is: the open folded
  section B with the outline G of its addendum, six-node shell elements (S6), folded along
  sharp lines. The bends of the two studies in between are not drawn here.
- **Procedure.** Linear buckling. The load is applied once to the unloaded model, and the
  solver computes the factors by which it must be multiplied for the model to lose its
  stiffness. Six factors are computed per run; the lowest is the factor of the run.
- **Mesh.** Two levels, 6 mm and 4 mm.
- **Loads.** The four unit loads of the earlier studies, each in both senses, and every
  load case of [loads-v2.json](../steel-concept-20261230/loads-v2.json) with more than one
  component, at the nominal and at the highest load, with every combination of signs the
  case asks for: 32 loads per candidate and level, 576 runs. The solver returns positive
  factors only, so each sense of a load is a run of its own. A load case with one
  component is not run: its factor is that of the unit load in the same sense, scaled.
- **Bracket, mounts and interfaces** are those of the study of 30 December, with the
  support it calls roller. The stated ranges of the interfaces are not covered again here.
- **Material.** Steel with E = 210,000 MPa and a Poisson's ratio of 0.3 is an assumption;
  no grade is selected. The model has no yield stress.

## Frozen before the first production run

`plan.json` has SHA-256 `3fe011143e6b407d346d7b6fbe7bdf657cdc8ddd4dcaf69bd7a0c9f1933b015a`.
[buckle_model.py](buckle_model.py), which builds, meshes and runs, has SHA-256
`dc9a231f211c8fbd73dacf503633b4520251e29273b4c4f804d20ff5fd83956d`. Every run record
carries a fingerprint of both files, of the two sources reused from the study of
30 December, of the load cases, of the tool versions and of its own settings.

The plan fixes, among other things:

- the factor of a run is the lowest of its six, and the factor of a load case is the
  smallest over its combinations of signs;
- where the first mode is largest is given by the position before the bar is bent: in the
  web, or in the upper or the lower folded edge;
- a factor counts as converged when it changes by less than 5 % from the coarse to the
  fine level; otherwise it is left out of the smallest factor of its tier;
- the flat plate: for each sheet thickness, at the fine mesh size, the first factor of a
  simply supported square plate must be within 5 % of its closed form, or no factor is
  quoted for that thickness;
- the lower bound: the factor of a run with several components must not lie more than
  1 % below the bound that follows from its components alone, or it is not quoted;
- no buckling criterion is registered for this part, so the factors are reported and
  compared with no limit.

The plan also lists what had been seen before it was frozen: the stresses of the study
of 30 December and of the bend-radius study; a pilot outside the repository on 3 mm
sheet with edges 40 mm deep, with its lowest factor under each unit load; the flat plate
at the three thicknesses and both mesh sizes, with the limit of 5 % set knowing that it
came to 0.976 to 0.977 of the closed form; and two trials of the run script at mesh
sizes outside the plan, on the thickest sheet with the deepest edges. The first trial
gave its factors under the unit loads. The second ran the whole path, so its factors
under the unit loads and under every load case had been seen, and where its first modes
were largest. The sizing study had been frozen and started; none of its results had
been read.

## How the factors are read

The run script reads the six factors of a run from the output file of the solver, and
reads from the result file where the first mode is largest; it then deletes the result
file. It does not read the log of the solver for warnings: see "A warning of the solver
in every run" under "Departures and additions". `summarise.py` opens no solver output:
everything it reports follows from the run records in
[results/runs-coarse.json](results/runs-coarse.json) and
[results/runs-fine.json](results/runs-fine.json) and from
[results/plate-check.json](results/plate-check.json), and is rebuilt by
`summarise.py --check`.

The plan leaves these points open. They were settled when the script was written, after
the freeze and before a planned run was read:

- **A load case and convergence.** The factor of a load case is the smallest over its
  combinations of signs at the fine level, and it counts as converged when the run it
  comes from is. For a case with one component that run is the unit load.
- **Ratios.** A ratio to the reference candidate is given when both factors are
  converged and, for a run of a load case, when neither lies below its lower bound at
  the fine level.
- **Lower bound.** Each run of a load case is set against the bound at its own mesh
  level, from the unit loads of the same candidate and level. Whether a factor is quoted
  is decided at the fine level: a run that lay below its bound at the coarse level only
  would be listed as such, and its fine factor would still be quoted. No run lies below
  its bound at either level.
- **Rounding.** Numbers are rounded once. The run records hold the factors as the solver
  printed them. The summary holds the factor of a run as its record does and keeps nine
  figures of what it derives; RESULTS.md prints from the summary. A smallest or a largest
  value is chosen on those nine figures, not on a printed number. What is left is a
  factor that the solver printed exactly half-way between two numbers of the page;
  RESULTS.md says whether there is one.
- **Senses of the unit loads.** The left mount holds the bar along its length and the
  right mount is free along it, so a load along the bar is named by the mount it points
  to. The couple is named by the mount it presses down, which follows from statics.
- **First mode.** The run script takes the first mode of the result file as that of the
  lowest factor. The summary counts the runs in which the first factor listed is not the
  lowest.
- **Side of the bar.** Where RESULTS.md gives a side for the first mode, it is the side
  of the point at which the mode is largest, by its position along the bar before it is
  bent, and the middle where that position rounds to 0 mm. The summary also gives how
  far the second factor of a run lies above its first, because two modes with close
  factors can change places from one mesh to the next.
- **Flat plate.** Had the plate missed its limit for a thickness, the script would stop
  before writing the page: the page has no layout that leaves out one thickness.

## What the runs show

All numbers are in [RESULTS.md](RESULTS.md). The list below is the one that page starts
with, word for word: `summarise.py --check` and a test fail when the two differ. The
text after it, down to the next heading, gives no number of its own.

<!-- in-short:begin -->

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

<!-- in-short:end -->

How to read that list:

- **No verdict.** No buckling criterion is registered for this part, so no candidate is
  called stable enough, whatever its factors.
- **A factor is not a collapse load.** The model is ideal: a sheet that is perfectly flat
  and straight, and elastic at any stress. At the load at which it buckles, the stress may
  be far above any yield stress; the
  [sizing study](../steel-concept-sizing-20261231/RESULTS.md) gives the stresses under the
  same load cases. A real sheet would yield, or give way through its imperfections, at a
  load this study does not give.
- **What comes lowest.** In every candidate the smallest factor is that of the retention
  case. In the thinnest sheet it is not far above one at the highest load. The smallest
  factors of the service and of the abuse cases are a few times larger.
- **Thickness.** A thicker sheet raises the factor under every load.
- **Edge depth.** A deeper edge lowers the factor under the vertical loads, in every
  thickness. Under the other unit loads it raises the factor or leaves it about where it
  is, except under the couple, where it goes either way.
- **Where.** In most runs the first mode is largest in a folded edge, in most of those the
  upper one. In the others it is largest in the web. The two mesh levels agree on the
  part in every run.
- **Which side of the bar is not a firm result.** In most runs the two lowest factors lie
  close together, and the coarse level puts the first mode on the other side of the bar
  in part of the runs. A side given in RESULTS.md is that of the fine level, and no more.
- **One candidate stands apart under three loads.** Under the load along the bar towards
  the held mount, and under the two runs of the kerb load sideways that push the same
  way, the second factor of 5/40 lies far above its first. The two are close in every
  other candidate under those loads, and in no other run of the study do they lie that
  far apart. The first mode of 5/40 under those loads may be of another kind than
  theirs, so its ratios to the reference candidate there may not compare like with like.
  The result files were deleted as planned: what is kept cannot settle it.
- **The flat plate.** It comes out a little below its closed form, by almost exactly the
  same amount at both mesh sizes: that gap does not close with the mesh. The limit was set
  knowing the value, as the plan records. Shear deformation, which the closed form leaves
  out, accounts for a small part of the gap; the rest is not explained. The plate has no
  fold and no rigid body, so it says nothing about either.

## Departures and additions

- The runs departed from the plan in nothing: every planned run ran at its planned size
  and in the planned order, none failed and none was replaced.
- The points the plan leaves open, and how they were settled, are listed under "How the
  factors are read".
- The script was tried while the runs were going, on the coarse runs that existed, with
  the coarse level standing in for the fine one. That showed coarse-level factors before
  the fine level existed. The output of those trials was discarded. The script has not
  been changed since before its first trial. One test was corrected after it: the result
  file holds the shell expanded to a solid, so the position at which the first mode is
  largest can lie half a sheet thickness outside the middle of the sheet, and the test now
  allows for that.
- The run records are committed as two files, one per mesh level: a single file would come
  close to the size the repository refuses. The plan names no file for them.
- A look by AI reviewers on 1 January 2027, at commit `dfd29897`: one on the model and
  the plan, one that recomputed the tables from the run records with a script of its
  own, one on what the pages and the tests claim, and one more for each to confirm or
  refute every finding of weight. They had no part in making the study. It is not a
  review by an engineer. The recomputation found the choice of runs and cases right, and
  837 of the 864 cells of the four tables of factors equal to the records rounded once.
  What was found, and what was done about it:
  - **Numbers rounded twice.** The summary kept four or five figures of a factor or a
    ratio and the page printed three of those. 27 cells were one off in their last
    figure, as was one number of the list the page starts with (6.63 for 6.64), and two
    tables disagreed about the same run in two places. The summary now holds the factors
    as the records do and keeps nine figures of what it derives, and the page does the
    only rounding. No factor changed.
  - **The wrong run named, twice.** Two choices were made on rounded values. The
    smallest factor over its lower bound was put at the coarse level and is at the fine
    one; the two differ in the fifth figure. The largest change of 5/40 was put under
    the kerb run at the nominal load and is under the one at the highest load; those two
    differ in the fourth figure. Both are chosen on the nine figures the summary keeps
    now. The numbers printed were right.
  - **The side of the first mode.** The page gave a side of the bar for the first mode
    under every unit load and did not say that the coarse level gives the other side in
    33 of the 288 runs. RESULTS.md now says so and gives how close the two lowest
    factors lie. A point at the middle of the bar was printed as "0 right"; it is printed
    as at the middle.
  - **5/40 under the load towards the held mount.** The reviewer of the tables pointed
    to this factor: its second factor lies 36 % above it, where the other candidates have
    a few per cent under that load. RESULTS.md now gives that gap beside theirs. The
    reading under "What the runs show" is a possibility, not a finding.
  - **A warning of the solver in every run.** Each of the 576 logs carries one warning
    and no other warning or error: `*WARNING in gen3dmpc: nodes belonging to shell
    elements must not be subject to a RIGID MPC. It may work or not.` It is printed 3,459
    to 5,301 times per run, 2,500,704 times in all. It concerns the three rigid bodies of
    the model of 30 December, which stand for the bracket and the two mounts and take
    hold of nodes of shell elements; every load enters the model through them. No page
    said so. What bears on the rigid bodies: static runs of the same shell model print
    the same warning (six kept logs of a pilot of that study were looked at), and the
    study of 30 December set that model against a solid model of the same sheet, which
    has no shell nodes. The travel of the bracket differs by 1.3 to 1.7 % between the two
    under the three forces and by 5.7 % under the couple, against a limit of 5 %: by the
    plan of that study the two models do not agree on stiffness under the couple. Every
    station stress is within 10 % when the gap is taken on the shell value. What that
    does not cover: it compares static runs of one candidate, not buckling runs. This
    study has no check of its own on the rigid bodies, and its decks print no reactions,
    so not even the balance of forces is checked here.
  - **What the tests hold.** This README and the tests said that the tests recompute
    everything the summary says. They did not: six changes to `summarise.py` that made
    the page wrong passed every test, because the page was compared only with what that
    script writes. The tests now recompute from the records what "Run it again" lists,
    and that section says what is still compared only with the script and what is taken
    as recorded.
  - **The shear estimate of the plan.** The plan estimates by hand that shear deformation
    lowers the factor of the flat plate by a little under 1 %. Plate theory with shear
    deformation gives 0.35 % for a simply supported square plate 40 thicknesses wide.
    So about 2 % of the gap of 2.3 % is not explained, more than the plan implies. The
    plan is frozen and is left as it is.
  - **Smaller points.** The run script, started again, would run a failed run again and
    replace its record, where the plan says that a run that fails is not replaced; no
    run failed, and the frozen script is left as it is. The level that decides whether a
    factor is quoted, and when a ratio is withheld, are now under "How the factors are
    read". The account of what was seen before the freeze now names the load cases of the
    second trial and the stresses of the earlier studies. A test that would have stopped
    with an error, had no combination of signs of a case been quoted, now checks that
    case; another now holds the upper and the lower edge to the recorded position.
  - **Left as they are.** Two findings were refuted by the second reviewer and changed
    nothing: that RESULTS.md does not repeat when the limit of the flat plate was set,
    which this README says twice, and the wording of the line on factors below 1.
- A second look, at those corrections (commit `4cd4f965`), on the same day: two AI
  reviewers of the same kind, and one more for each to confirm or refute its findings.
  It is not a review by an engineer either. It recomputed all 917 cells of the nine
  tables of RESULTS.md and the numbers of its sentences from the run records and found
  no difference. What it found, and what was done about it:
  - **5/40 stands apart under three loads, not one.** The pages named the run with the
    widest gap between the two lowest factors. Two more runs of 5/40, the kerb load
    sideways at its nominal and at its highest load in the same sense, have a gap nearly
    as wide, and no other run of the 288 has one of 10 % or more. RESULTS.md now names
    every such run.
  - **What the comparison with the solid model shows.** The entry on the warning of the
    solver quoted the figures of the study of 30 December and left out that the travel
    under the couple misses the limit of that study, and on which value its stress gaps
    are taken. Both are now said there.
  - **What the tests hold, again.** Thirteen changes to `summarise.py` that put a wrong
    number or a wrong name on the page passed every test, each in a place where the page
    is compared only with what that script writes. "Run it again" listed such places too
    narrowly and gave an account of the trial of the tests that was kinder than this.
    It now says so. The tests were not widened for it.
  - **A run below its bound at the coarse level alone.** This page says that such a run
    would be listed as such with its fine factor quoted; the script would have listed it
    as not quoted. No run is in that case. The script now follows this page.
- The tests were widened on 1 January 2027 for the last but one of those points, which
  the second look had left as a declared gap. They now compare with values of their own
  the places where the reviewers' changes had passed: see "Run it again". No committed
  result, summary or page changed with it.

## Not done

- Collapse. A nonlinear run with imperfections and a yield stress would be needed to say
  at what load a candidate gives way; none is made here.
- The bends: the folds are sharp lines in this model.
- Any thickness or depth between the three of each, or outside them; another section,
  outline or pad height.
- Welds, bolts, tubes and contact, which hold the edges at the joints in ways the rigid
  bodies of this model only idealise.
- A check of this model on a folded section or on its rigid bodies: the flat plate has
  neither, and the solver warns about the rigid bodies in every run (see "Departures
  and additions").
- The kind of each first mode: the result files were deleted as planned, and a record
  holds only where the mode is largest.
- The ranges of the interfaces, the supports on springs or with both ends held: one
  support and the study values only.
- Natural frequencies, and convergence beyond two mesh levels.

## Files

| File | What it does |
|---|---|
| [plan.json](plan.json) | candidates, mesh levels, loads, reading rules and criteria, frozen first |
| [buckle_model.py](buckle_model.py) | builds every candidate with the shell model of 30 December, runs one buckling step per load, fingerprints every run |
| [summarise.py](summarise.py) | derives the tables from the run records by the plan, writes `results/summary.json` and RESULTS.md, and checks them |
| [results/runs-coarse.json](results/runs-coarse.json), [results/runs-fine.json](results/runs-fine.json) | the run records, per mesh level: factors, where the first mode is largest, hashes of the kept files |
| [results/plate-check.json](results/plate-check.json) | the flat plate at the three thicknesses and both mesh sizes |
| [results/summary.json](results/summary.json) | factors, convergence, lower bounds, load cases and tiers derived from those; the side of each first mode and how far the second factor of a run lies above its first |
| [RESULTS.md](RESULTS.md) | the tables |

The two sources reused from the study of 30 December are `shellfe.py` and
`carrier_model.py`; the plan holds their hashes. Solver output stays outside Git. The run
records hold the SHA-256 of every deck and of every output file the factors were read
from; no test can check those hashes.

## Run it again

```bash
python buckle_model.py WORK/plate --plate            # the flat plate, first
python buckle_model.py WORK/runs                     # 576 runs, one at a time
python summarise.py --work WORK/runs --plate WORK/plate/plate-check.json
python summarise.py --check                          # rebuilds summary and page from results/ and compares
```

The 576 runs took 5 h 5 min on one solver thread, with the sizing study running beside
them for the first two hours; the solver time per candidate and level is in RESULTS.md.
The run script keeps the deck, the log and the output file of every run and deletes the
result file. What is kept takes 1.5 GB and stays outside Git.

`summarise.py` needs no solver and no extra package in either mode. The tests recompute
from the run records, without that script: the factor of every run and its change
between the levels, the ratios to the reference candidate, the lower bound of every run
of a load case and the smallest and the largest factor over it, the factor of every load
case and the smallest of each tier, on which part and on which side the first mode is
largest and how often the two levels agree, how far the second factor of a run lies
above its first, the mesh figures and the solver time per candidate, and every factor
and ratio that the tables of RESULTS.md print, rounded once. They check that every run
of the plan is in the records, in the order of the plan, with the load the plan gives
it. They compute the closed form of the flat plate themselves.

What the tests do not hold:

- The wording of RESULTS.md, the layout of its tables and the words for the senses of
  the unit loads are compared only with what `summarise.py` itself writes. A sentence
  that is wrong in the script passes unless a test names it.
- The factors, where the first mode is largest, the node and element counts, the
  element quality and the solver times are taken as the run script recorded them. No
  test can set them against the solver output, which stays outside Git.
- Of this README, only the list it shares with RESULTS.md and a few sentences are
  compared with anything.
- Of the numbers RESULTS.md prints, the tests compare with a value of their own every
  cell of its tables but the words for a unit load, the run that a table or a sentence
  names, and the counts and ranges of the list the page starts with and of the sentences
  under "What ran", "Independent checks", "Convergence" and "Where the first mode is
  largest". A number in a sentence that no test names is compared only with what
  `summarise.py` writes.

The tests were themselves tried in a copy, with sixteen changes to the script or to a
record, each followed by a rebuild of the summary and the page. Twelve are caught. Four
pass, each of a kind listed above: the words for the two senses along the bar swapped,
every solver time of one level doubled, a node count raised, and the recorded side of
one first mode flipped. Those sixteen were aimed at what the tests recompute. The
reviewers of the second look made eighteen changes of their own to the script, each
putting a wrong number or a wrong name on the page. Four were caught and the others
passed: in the two last columns of the table of the convergence, in the node counts of
the flat plate and the level of its verdict, in the run named beside the smallest factor
over its bound, and in counts and ranges of the list and of the sentences. On 1 January
2027 the tests were widened to those places and the same eighteen changes were made
again, each followed by a rebuild: all eighteen are caught.
