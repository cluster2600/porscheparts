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
written after the freeze. The study has not been reviewed independently yet.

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

The plan also lists what had been seen before it was frozen: a pilot outside the
repository on 3 mm sheet with edges 40 mm deep; the flat plate at the three thicknesses
and both mesh sizes, with the limit of 5 % set knowing that it came to 0.976 to 0.977 of
the closed form; and two trials of the run script at mesh sizes outside the plan, on the
thickest sheet with the deepest edges. The sizing study had been frozen and started;
none of its results had been read.

## How the factors are read

The run script reads the six factors of a run from the output file of the solver, and
reads from the result file where the first mode is largest; it then deletes the result
file. `summarise.py` opens no solver output: everything it reports follows from the run
records in [results/runs-coarse.json](results/runs-coarse.json) and
[results/runs-fine.json](results/runs-fine.json) and from
[results/plate-check.json](results/plate-check.json), and is rebuilt by
`summarise.py --check`.

The plan leaves these points open. They were settled when the script was written, after
the freeze and before a planned run was read:

- **A load case and convergence.** The factor of a load case is the smallest over its
  combinations of signs at the fine level, and it counts as converged when the run it
  comes from is. For a case with one component that run is the unit load.
- **Ratios.** A ratio to the reference candidate is given when both factors are
  converged.
- **Lower bound.** Each run of a load case is set against the bound at its own mesh
  level, from the unit loads of the same candidate and level.
- **Senses of the unit loads.** The left mount holds the bar along its length and the
  right mount is free along it, so a load along the bar is named by the mount it points
  to. The couple is named by the mount it presses down, which follows from statics.
- **First mode.** The run script takes the first mode of the result file as that of the
  lowest factor. The summary counts the runs in which the first factor listed is not the
  lowest.
- **Flat plate.** Had the plate missed its limit for a thickness, the script would stop
  before writing the page: the page has no layout that leaves out one thickness.

## What the runs show

All numbers are in [RESULTS.md](RESULTS.md). The list below is the one that page starts
with, word for word: `summarise.py --check` and a test fail when the two differ. The
text after it gives no number of its own.

<!-- in-short:begin -->

- 576 of 576 planned runs ran. The flat plate comes to 0.976 to 0.977 of its closed form (limit 5 % either way): met for every sheet thickness. 0 of 432 runs of a load case lie below their lower bound from the unit loads by more than 1 %; the lowest is at 1.027 times its bound.
- 288 of 288 factors changed by less than 5 % from the coarse to the fine level; the largest change is 0.75 %.
- Smallest factor of a service case at the highest load: from 7.79 for 3/60 (rough road down) to 42 for 5/40 (rough road down).
- Smallest factor of an abuse case at the highest load: from 4.83 for 3/40 (fore aft 3g) to 21.9 for 5/60 (fore aft 3g).
- Smallest factor of a retention case at the highest load: from 1.41 for 3/40 (impact 11g) to 6.63 for 5/60 (impact 11g).
- Load cases with a factor below 1: none, at the nominal or at the highest load.
- Factors of 5/40 (the thickest sheet with the edges of the reference) under the unit loads, as a multiple of those of 3/40: from 3.13 (1 kN along the bar, towards the held mount) to 4.62 (1 kN front to back).
- Factors of 3/60 (the deepest edges with the sheet of the reference) under the unit loads, as a multiple of those of 3/40: from 0.816 (1 kN up) to 1.48 (1 kN back to front).
- The first mode is largest in a folded edge in 216 of 288 runs at the fine level, and in the web in 72.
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
  upper one. In the others it is largest in the web.
- **The flat plate.** It comes out a little below its closed form, by almost exactly the
  same amount at both mesh sizes: that gap does not close with the mesh. The limit was set
  knowing the value, as the plan records.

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

## Not done

- Collapse. A nonlinear run with imperfections and a yield stress would be needed to say
  at what load a candidate gives way; none is made here.
- The bends: the folds are sharp lines in this model.
- Any thickness or depth between the three of each, or outside them; another section,
  outline or pad height.
- Welds, bolts, tubes and contact, which hold the edges at the joints in ways the rigid
  bodies of this model only idealise.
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
| [results/summary.json](results/summary.json) | factors, convergence, lower bounds, load cases and tiers derived from those |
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
from the run records everything the summary says: the factor of every run, its change
between the levels, the lower bound of every run of a load case, the factor of every
load case and the smallest of each tier. They check that every run of the plan is in the
records, in the order of the plan, with the load the plan gives it. They compute the
closed form of the flat plate themselves. The factors themselves, and where the first
mode is largest, are taken as the run script recorded them.
