# Concept drawing of the steel concept — 1 January 2027

> [!CAUTION]
> Concept only, not for manufacture. No specimen of 993 115 021 53 has been measured or
> scanned. The span, the bolt pattern and the bend of the bar are an assumption and estimates
> from photographs ([decision 0026](../../../../docs/decisions/0026-engine-carrier-photo-estimates-in-concept-studies.md)).
> Every other length is a choice of the concept, or follows from one of these and a choice.
> The sheet shows one candidate of the pad-height study, as the models of the concept studies
> draw it. It is not a manufacturing drawing and not geometry meant to fit, and nothing
> on it supports a claim of fit, strength, fatigue life or manufacture.

![One candidate of the steel concept, as the models of the concept studies draw it: seen on its flat side, seen from above, and two sections. Not for manufacture.](concept-drawing.svg)

## What the sheet shows

- **One candidate of the pad-height study.** It is the solid that the
  [bend-radius study](../steel-concept-bend-radius-20261231/README.md) draws and that the
  [pad-height study](../steel-concept-pad-height-20270101/README.md) ran: seen on its flat
  side, seen from above, cut through the pad, and cut at the end of the sheet. The earlier
  studies, the buckling study among them, ran a lower pad and not this geometry.
- **Two candidates, one drawn.** The table on the sheet lists the candidates that the
  pad-height study finds to meet its screening at the highest load under each of its three
  idealisations of the bolted joint. The one drawn is the lightest of them, and that study
  does not call its verdict settled: under each of the three joints one comparison lies
  within 5 % of its limit. Meeting a screening is not a proof of strength.
- **What that screening is.** Linear statics with declared limits on a placeholder yield,
  on one support, at the study values of the assumption and of the estimates only. None of
  its three joints is the real joint. Its load case impact 11g has no limit and is compared
  with nothing; in that model its stress lies above the placeholder yield in both
  candidates. Buckling of these candidates is not examined and no fatigue value is applied.
  `dimensions.json` carries the limits of that study in its own words.
- **Where each length comes from.** Every length that dimensions the drawn part carries a
  letter: (A) for an assumption, (P) for an estimate from photographs, (C) for a choice of
  this concept, and two letters where a length follows from both. The table below gives the
  margin or the range that goes with each.
- **The mass** is that of the folded sheet alone, as drawn: no tube, inner plate or weld.

## What it leaves out

- The end tubes, their openings, the inner plates and the welds. The studies hold the sheet
  at idealised end joints. Nothing there is designed, and the crosses on the sheet mark only
  where the tube centres are assumed to be.
- Every hole but the four bolt holes. Nothing is read from photographs beyond what decision
  0026 allows.
- Material, tolerances and finish.
- Developed lengths. A length along the bar is its projection on the plane of the pad: the
  model bends the bar by moving each point of the middle of the web off that plane, so the
  leaning arms are longer along their own slope than the sheet shows.
- Whether the car leaves room for the pad, at this height or at any other. The studies do
  not examine it.
- The open points of the [measurement plan](../../evidence/measurement-plan.md). Nothing here
  fills one of them, the sheet checks no measurement or scan, and the first admitted
  measurement or scan replaces every (A) and (P).

## Where each length comes from

Written by `draw.py`; the same rows are in [dimensions.json](dimensions.json).

<!-- dimensions: written by draw.py -->
| On the sheet | What it is | Value, mm | Where it comes from | Margin or range, mm |
|---|---|---|---|---|
| 748 (A) | between the centres of the two end tubes | 748 | assumption | 740 to 760 to be covered |
| 139.5 (P) | between the centres of the upper pair of bolt holes | 139.5 | estimate from photographs (decision 0026) | estimate 139.7 ± 0.5; 137.5 to 142.5 to be covered |
| 136 (P) | between the centres of the lower pair of bolt holes | 136 | estimate from photographs (decision 0026) | estimate 135.8 ± 0.9; 133 to 139 to be covered |
| 58.5 (P) | between the two rows of bolt holes | 58.5 | estimate from photographs (decision 0026) | estimate 58.5 ± 0.9; 56.5 to 60.5 to be covered |
| 3 (P) above the line through the tube centres | centre of the bolt group above the line through the tube centres | 3 | estimate from photographs (decision 0026) | estimate 3.1 ± 1.7; 1 to 5 to be covered |
| sideways the photographs give 4.5 ± 3.3 (P) towards one arm, and a study has to cover 0 to 8 | centre of the bolt group off the middle of the bar | 0 | estimate from photographs (decision 0026) | estimate 4.5 ± 3.3; 0 to 8 to be covered |
| 19 (P) | from the middle of the web at the pad to the tube centres | 19 | estimate from photographs (decision 0026) | estimate 19 ± 2.3; 16 to 22 to be covered |
| 130 (P) | from the centre of the bar to where the arms lean | 130 | estimate from photographs (decision 0026) | estimate 130 ± 12; 116 to 145 to be covered |
| 16 (C) before each tube centre | from each end of the sheet to the tube centre, left for the end joint | 16 | choice of this concept |  |
| 200 (C) | length of the pad, between the corners its outline would have | 200 | choice of this concept |  |
| outline rounded over 70 to 130 from the centre (C) | from the centre: where the outline is rounded, in a parabola | 70 to 130 | choice of this concept |  |
| H = 125 (C) | height of the pad, between the middles of the folded edges | 125 | choice of this concept |  |
| 46 (C) | height at the ends of the sheet, between the middles of the edges | 46 | choice of this concept |  |
| 4 × Ø11 (C) | diameter of the four bolt holes | 11 | choice of this concept |  |
| 10 (C) either side of where the arms lean | either side of where the arms lean: over this the lean of an arm sets in | 10 | choice of this concept |  |
| t = 4 (C) | thickness of the sheet | 4 | choice of this concept |  |
| 40 (C) | depth of a folded edge, from the middle of the web | 40 | choice of this concept |  |
| R6 inside (C) | inside radius of the bends | 6 | choice of this concept |  |
| 716 (A+C) | length of the sheet along the pad: it ends before each tube centre | 716 | follows from the assumption and a choice of this concept | within 708 to 728 over the range of 748 (A) |
| over 120 to 140 (P+C) | from the centre: over this stretch the lean of an arm sets in, in a parabola | 120 to 140 | follows from an estimate from photographs (decision 0026) and a choice of this concept | within 106 to 155 over the range of 130 (P) |

What [study-inputs.json](../web-geometry-20261223/study-inputs.json) says of its estimates, in its words:

- *Status*: declared assumptions estimated from two photographs; not measurements; concept studies only.
- *Margin, the ± above; it is not a tolerance*: 2 sigma of 40 repeats with noise on the readings, the image centre and the lens; covers neither a wrong span nor a part that differs from the one photographed.
- *Scale*: the photographs carry none; every value is proportional to the 748 mm of the span.
- *To be covered*: the range a study has to cover: the estimate at both ends of the span range, plus and minus the margin, rounded outwards.
- *Not settled, bolt pattern*: group_sideways is measured away from the arm with the two small holes. Its margin leaves anything from about 1 to 8 mm, so a study starts from a centred group and covers the whole shift.
- *Not settled, bend*: Where the lean starts was read from two small holes that only one arm has; the other arm is assumed to be the same. The sheet draws both arms alike.
- *Replaced by*: the first measurement or scan admitted under decision 0019 or 0024.
- *The span*: The end tubes stand as far apart as the body's two engine support references (P16). That record gives no coordinates or axes, so this link is not verified.
<!-- end of dimensions -->

## How it is made

[draw.py](draw.py) writes the sheet, [dimensions.json](dimensions.json) and the table and
list above. It invents no length.

- The outline, the bend of the bar and the bolt pattern come from the functions of the shell
  model of the [first study](../steel-concept-20261230/README.md), `carrier_model.py`, run
  from its source.
- The faces of the folded edges and the bends are those `bend_model.py` of the bend-radius
  study builds.
- Sheet thickness, pad height, edge depth and inside radius of each candidate come from the
  plan of the pad-height study, `plan.json`. So does what that study lists as close to a
  limit.
- Which candidates are listed, which one is drawn and their masses come from the summary of
  the pad-height study, `results/summary.json`.
- The margins and ranges come from
  [study-inputs.json](../web-geometry-20261223/study-inputs.json).

`dimensions.json` records the SHA-256 of these five files as they were read.

```sh
python3 draw.py           # write the sheet, its record and the table above
python3 draw.py --check   # build them again and compare with what is committed
```

## How it is checked

[The tests](../../../../tests/test_993_carrier_steel_concept_drawing_20270101.py) do not take
the word of `draw.py` for what they can work out themselves.

- Every length of the record is worked out again from its source, and so are the candidates,
  the one drawn, the masses and the joints under which a comparison is close to its limit.
- Every length stands on the sheet in the words the record gives, and no number stands on
  the sheet that the record does not hold.
- What the sheet says of the screening is set against the plan, the summary and the README
  of the pad-height study.
- The drawn lines are set against the solid of the studies. Gmsh builds that solid with
  `bend_model.py`, for both candidates, and points 0.05 mm either side of the drawn outline,
  of the sections, of the bolt holes and of the lines where the bends start are asked whether
  they lie in it: more than 1,000 points for each candidate. The volume of the solid is set
  against the mass on the sheet. This test needs Gmsh. The job `check` of the CI installs it;
  where Gmsh is missing the test is skipped and the other tests still run.
- The view from above is set against the bend of the bar, worked out again from the constants
  of the model.

**Planted errors.** 32 errors were written into a copy of `draw.py`, one at a time; the
sheet, its record and the table were written again with the error, and the tests were run
on them. 31 failed a test. The one that did not moves a control point of a rounding of the
outline by 0.14 to 0.20 mm, which moves the drawn outline by less than 0.01 mm: below the
0.05 mm at which the outline is probed.

**Read by one AI reviewer** before the pull request, against the decision, the registered
inputs and the pad-height study: the wording and the claims, not the drawn lines. It found
nothing wrong with a number and eleven points of wording, which are taken up: what the
sheet said of the drawn candidate's verdict and of the screening, a sentence that could be
read as a pad that fits, the letters of two lengths that follow from an assumption or an
estimate, and the marks of section B-B, which stood at the other end. This is not a review
by an engineer, and no engineer has seen the sheet.

No test can see whether the sheet reads well. Its author, an AI coding assistant, looked at
it as a picture on 1 January 2027.
