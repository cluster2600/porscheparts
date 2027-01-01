# Concept drawing of the steel concept — 1 January 2027

> [!CAUTION]
> Concept only, not for manufacture. No specimen of 993 115 021 53 has been measured or
> scanned. The span, the bolt pattern and the bend of the bar are an assumption and estimates
> from photographs ([decision 0026](../../../../docs/decisions/0026-engine-carrier-photo-estimates-in-concept-studies.md)).
> Every other length is a choice of the concept. The sheet shows the geometry the concept
> studies model. It is not a manufacturing drawing and not geometry meant to fit, and nothing
> on it supports a claim of fit, strength, fatigue life or manufacture.

![The steel concept as the concept studies model it: seen on its flat side, seen from above, and two sections. Not for manufacture.](concept-drawing.svg)

## What the sheet shows

- **The folded sheet of the concept studies.** It is the solid that the
  [bend-radius study](../steel-concept-bend-radius-20261231/README.md) draws and that the
  [pad-height study](../steel-concept-pad-height-20270101/README.md) ran: seen on its flat
  side before the bar is bent, seen from above with the bar bent, cut through the pad, and
  cut at the ends of the sheet.
- **Two candidates, one drawn.** The table on the sheet lists the candidates that the
  pad-height study finds to meet its screening at the highest load under each of its three
  idealisations of the bolted joint. The one drawn is the lightest of them. Meeting a
  screening is not a proof of strength, and that study says how close its comparisons are
  and what it does not examine.
- **Where each length comes from.** Every length on the sheet carries a letter: (A) for an
  assumption, (P) for an estimate from photographs, (C) for a choice of this concept. The
  table below gives the margin or the range that goes with each (A) and (P).

## What it leaves out

- The end tubes, their openings, the inner plates and the welds. The studies hold the sheet
  at idealised end joints. Nothing there is designed, and the crosses on the sheet mark only
  where the tube centres are assumed to be.
- Every hole but the four bolt holes. Nothing is read from photographs beyond what decision
  0026 allows.
- Material, tolerances and finish.
- Whether the car leaves room for the pad as tall as it is drawn. The pad-height study does
  not examine that.
- The open points of the [measurement plan](../../evidence/measurement-plan.md). Nothing here
  fills one of them, and the first admitted measurement or scan replaces every (A) and (P).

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
| the photographs leave 0 to 8 sideways (P) | centre of the bolt group off the middle of the bar | 0 | estimate from photographs (decision 0026) | estimate 4.5 ± 3.3; 0 to 8 to be covered |
| 19 (P) | from the middle of the web at the pad to the tube centres | 19 | estimate from photographs (decision 0026) | estimate 19 ± 2.3; 16 to 22 to be covered |
| 130 (P) | from the centre of the bar to where the arms lean | 130 | estimate from photographs (decision 0026) | estimate 130 ± 12; 116 to 145 to be covered |
| 716 (C) | length of the sheet: it ends before each tube centre | 716 | choice of this concept |  |
| 16 (C) before each tube centre | from each end of the sheet to the tube centre, left for the end joint | 16 | choice of this concept |  |
| 200 (C) | length of the pad, between the corners its outline would have | 200 | choice of this concept |  |
| rounded from 70 to 130 (C) | from the centre: where the outline is rounded, in a parabola | 70 to 130 | choice of this concept |  |
| H = 125 (C) | height of the pad, between the middles of the folded edges | 125 | choice of this concept |  |
| 46 (C) | height at the ends of the sheet, between the middles of the edges | 46 | choice of this concept |  |
| 4 × Ø11 (C) | diameter of the four bolt holes | 11 | choice of this concept |  |
| over 120 to 140 (C) | from the centre: over this stretch the lean of an arm sets in, in a parabola | 120 to 140 | choice of this concept |  |
| t = 4 (C) | thickness of the sheet | 4 | choice of this concept |  |
| 40 (C) | depth of a folded edge, from the middle of the web | 40 | choice of this concept |  |
| R6 inside (C) | inside radius of the bends | 6 | choice of this concept |  |
<!-- end of dimensions -->

## How it is made

[draw.py](draw.py) writes the sheet, [dimensions.json](dimensions.json) and the table above.
It invents no length.

- The outline, the bend of the bar and the bolt pattern come from the functions of the shell
  model of the [first study](../steel-concept-20261230/README.md), `carrier_model.py`, run
  from its source.
- The faces of the folded edges and the bends are those `bend_model.py` of the bend-radius
  study builds.
- Which candidates are listed, which one is drawn and their masses come from the summary of
  the pad-height study.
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
  the one drawn and the masses.
- Every length stands on the sheet in the words the record gives, and no number stands on
  the sheet that the record does not hold.
- The drawn lines are set against the solid of the studies. Gmsh builds that solid with
  `bend_model.py`, for both candidates, and points 0.05 mm either side of the drawn outline,
  of the sections, of the bolt holes and of the lines where the bends start are asked whether
  they lie in it. The volume of the solid is set against the mass on the sheet.
- The view from above is set against the bend of the bar, worked out again from the constants
  of the model.

No test can see whether the sheet reads well. It was looked at as a picture on 1 January 2027.
