# Bolted joint of the steel concept: does friction hold the pad on the bracket?

> [!CAUTION]
> Concept only, not for manufacture. No specimen of 993 115 021 53 has been measured or
> scanned, and of the real joint the repository registers three rows of the parts list and
> nothing else. This is a screening by hand formulas on declared assumptions. It is not a
> verification of a bolted joint and not a statement about the real joint, and nothing
> on it supports a claim of fit, strength, fatigue life or manufacture.

Written on 1 January 2027, after the
[pad-height study](../steel-concept-pad-height-20270101/README.md) and the
[concept drawing](../steel-concept-drawing-20270101/README.md). Those studies hold the pad
at its four bolts in three idealised ways and model no bolt. This page asks what the bolts
themselves would have to do. It was reviewed the same day, and the review changed what the
results can be said to show: see [What the review found](#what-the-review-found).

The part, as the studies model it: a bar that hangs the engine from two mount points on the
body. Its middle is a flat pad, bolted by four bolts to a bracket on the engine. The bar
runs along X, Y is upright and Z goes through the pad, which stands off the line through
the mount points by the bow of the bar.

## The question

Under the load cases of the concept studies, which clamp load must each of the four bolts
keep so that the pad does not slip on the bracket, and can an M10 bolt give it?

## What is registered, and what is assumed

The parts list, as transcribed in [`pet-redo/requirements.json`](../pet-redo/requirements.json),
names four bolts M10 x 20, four nuts M10, and washers A 10.5 that it calls shared by the
illustrated joints. Each of the three rows lists two alternative part numbers, which were
not decoded. The bracket is a row of the list too, with its part number and nothing more.
Nothing else about this joint is registered: no tightening torque, no property class, no
thread pitch, no length of the grip, no thickness, material or face of the bracket, and
nothing about the state of the faces.

Every other input is therefore an assumption, a guide value or a choice of the concept.
[`inputs.json`](inputs.json) lists them with a tag each. The main ones:

- a coarse thread, and two property classes taken side by side because none is registered;
- tightening with a torque wrench, aimed at the preload the guideline VDI 2230 permits, with
  the scatter it gives for a friction that is estimated;
- the guide values of that guideline for embedding, for its two finer classes of roughness,
  on a grip between the shortest the inputs picture (a sheet on a flange as thick, without
  washers) and the longest a bolt of this length leaves under its nut;
- pad and bracket taken as rigid where embedding is worked out, which gives the largest loss;
- the whole pull on a bolt taken off its clamp load;
- a friction between the faces in a range for dry steel on steel for which no public source
  was found. The material of the bracket is not known, and paint or a coating is not covered.

VDI 2230 itself was not read. Its formulas and guide values are taken as public handbooks
of fastener makers and one public website reproduce them, and some were found in no public
source; `inputs.json` says which.

### What the freeze covers

`inputs.json` was committed before `joint.py` was first run on it. The order of the two
commits shows that it came first; that the script had not been run is the author's word.
The author, an AI coding assistant, had estimated by hand, while writing the inputs, the
range of clamp load that a class 8.8 bolt keeps and the load of the highest rough-road case
on a bolt, and settled the range of the grip and the two ends of the clamp load with those
estimates in view. `inputs.json` says so. The freeze therefore protects the case-by-case
states. It does not protect the range of the clamp load, on which most of them turn.

## How the loads reach the bolts

The loads are those of [`loads-v2.json`](../steel-concept-20261230/loads-v2.json), each at
two levels, the nominal and the highest, as the studies read them. The load cases come in
tiers: a reference case, which is the weight, then service cases, abuse cases and one
retention case. The loads act on the bracket at the middle of the bolt group, as in the
model of the studies. In that model the bracket is a rigid body that engine and gearbox
keep from pitching and yawing, so besides the forces and the couple about the normal of the
pad it passes two moments into the pad:

- about the bar, the moment the mount points cannot hold. It follows from statics, and the
  runs of the pad-height study give the same;
- about the upright axis, a moment that statics does not give. It is taken at the largest
  value any of those runs shows.

In the plane of the pad each bolt takes a quarter of the force, and of the couple a share
that grows with its distance from the middle. Along the bolts the pull and the two moments
are spread as a plane. A bolt that is pulled loses that much clamp load; one that is pressed
is credited with nothing. Which face of the pad the bracket sits on, and the sense of the
moment about the upright axis, are not known: the worse of each is taken throughout. The
joint is said to slip when the most loaded bolt needs more friction than its own clamp load
gives.

The bolt pattern and the bow of the bar are estimates from photographs, allowed for concept
studies only by [decision 0026](../../../../docs/decisions/0026-engine-carrier-photo-estimates-in-concept-studies.md).
Five of them enter here, and every state is worked out at the study values and at every
combination of the ends of the ranges that
[`study-inputs.json`](../web-geometry-20261223/study-inputs.json) asks a study to cover.
Two more have a range there and change nothing in this model: where the group sits
sideways, and where the arms begin to lean. The moment about the upright axis is not varied
with them: it is known from runs at the study values only.

## Results

The three states are those of the frozen inputs. They describe the set of assumptions, not
the joint:

- a case **holds** when the most loaded bolt does not slip with the "least clamp load" and
  the lowest friction, at the study values and at every covered combination. It carries no
  margin against slipping;
- it **does not hold** when that bolt slips with the "most clamp load" and the highest
  friction, at the study values and at every covered combination;
- otherwise it **depends** on the assumptions.

The "most clamp load" of the inputs is not the most a bolt can carry. Tightening as assumed
leaves a bolt somewhere between the permitted preload and that preload divided by the
scatter, which the inputs take between two values. Their "most clamp load" is the permitted
preload divided by the smaller of the two, with nothing lost afterwards: the least a bolt
has with the better tightening. Their "least clamp load" is the permitted preload divided
by the larger, less the largest loss by embedding. The review found the "most" on the wrong
side for the state "does not hold", and the rule of the most loaded bolt as well. A state
that does not survive the review carries a mark in the tables. The retention case is
reported, not judged, as the load cases have it.

<!-- results: written by joint.py -->
**What an M10 bolt keeps under the assumptions**

| | Class 8.8 | Class 10.9 |
|---|---:|---:|
| Permitted assembly preload, kN | 31.1 | 45.6 |
| Torque that gives it at the lowest friction in thread and under the head, N·m | 36 | 53 |
| Least preload after tightening, at a scatter of 1.6 and of 2, kN | 19.4 and 15.5 | 28.5 and 22.8 |
| Loss by embedding, guide values, kN | 5.3 to 11.3 | 5.3 to 11.3 |
| "Most clamp load": the least preload at a scatter of 1.6, nothing lost, kN | 19.4 | 28.5 |
| "Least clamp load": the least preload at a scatter of 2, less the largest loss, kN | 4.3 | 11.5 |

The guide values let the joint settle by 11 to 19.5 µm. The bolt stretches by 1.73 µm per kN at the short grip and by 2.09 at the long one. The torque is what these assumptions give, for information: no tightening torque is registered for this joint.

**What the joint has to carry, at the study values**

| Case | Tier | Load | In the plane, on the most loaded bolt, N | Largest pull on a bolt, N | Clamp load needed at friction 0.23, kN | at friction 0.10, kN |
|---|---|---|---:|---:|---:|---:|
| static_1g | reference | nominal | 397 | 259 | 2.0 | 4.2 |
| static_1g | reference | highest | 657 | 428 | 3.3 | 7.0 |
| rough_road_down | service | nominal | 1788 | 1164 | 8.9 | 19.0 |
| rough_road_down | service | highest | 2958 | 1926 | 14.8 | 31.5 |
| rough_road_up | service | nominal | 994 | 647 | 5.0 | 10.6 |
| rough_road_up | service | highest | 1643 | 1070 | 8.2 | 17.5 |
| launch_first_gear | service | nominal | 2870 | 730 | 13.2 | 29.4 |
| launch_first_gear | service | highest | 3459 | 1124 | 16.2 | 35.7 |
| cornering_1g | service | nominal | 562 | 384 | 2.8 | 6.0 |
| cornering_1g | service | highest | 930 | 635 | 4.7 | 9.9 |
| braking_1g | service | nominal | 397 | 517 | 2.2 | 4.5 |
| braking_1g | service | highest | 657 | 934 | 3.8 | 7.5 |
| shock_6g_down | abuse | nominal | 2385 | 1552 | 11.9 | 25.4 |
| shock_6g_down | abuse | highest | 3944 | 2567 | 19.7 | 42.0 |
| shock_4g_up | abuse | nominal | 1590 | 1035 | 7.9 | 16.9 |
| shock_4g_up | abuse | highest | 2629 | 1712 | 13.1 | 28.0 |
| clutch_engagement_first_gear | abuse | nominal | 4163 | 1590 | 19.7 | 43.2 |
| clutch_engagement_first_gear | abuse | highest | 7606 | 2470 | 35.5 | 78.5 |
| kerb_3g_sideways | abuse | nominal | 1257 | 634 | 6.1 | 13.2 |
| kerb_3g_sideways | abuse | highest | 2078 | 1049 | 10.1 | 21.8 |
| fore_aft_3g | abuse | nominal | 397 | 1032 | 2.8 | 5.0 |
| fore_aft_3g | abuse | highest | 657 | 1947 | 4.8 | 8.5 |
| impact_11g | retention | nominal | 0 | 2836 | 2.8 | 2.8 |
| impact_11g | retention | highest | 0 | 5571 | 5.6 | 5.6 |

**Whether friction holds it**

Friction needed between the faces: from the "most clamp load" to the "least", over the covered ranges of the estimates from photographs. The faces are taken to give 0.10 to 0.23.

| Case | Tier | Load | Class 8.8: friction needed | state | Class 10.9: friction needed | state |
|---|---|---|---|---|---|---|
| static_1g | reference | nominal | 0.02 to 0.1009 | depends | 0.01 to 0.04 | holds |
| static_1g | reference | highest | 0.03 to 0.18 | depends | 0.02 to 0.06 | holds |
| rough_road_down | service | nominal | 0.0969 to 0.63 | depends | 0.06 to 0.18 | depends |
| rough_road_down | service | highest | 0.17 to 1.52 | depends | 0.11 to 0.32 | depends |
| rough_road_up | service | nominal | 0.05 to 0.29 | depends | 0.04 to 0.09 | holds |
| rough_road_up | service | highest | 0.09 to 0.55 | depends | 0.06 to 0.16 | depends |
| launch_first_gear | service | nominal | 0.15 to 0.86 | depends | 0.1013 to 0.27 | depends |
| launch_first_gear | service | highest | 0.18 to 1.21 | depends | 0.12 to 0.34 | depends |
| cornering_1g | service | nominal | 0.03 to 0.15 | depends | 0.02 to 0.05 | holds |
| cornering_1g | service | highest | 0.05 to 0.26 | depends | 0.03 to 0.09 | holds |
| braking_1g | service | nominal | 0.02 to 0.11 | depends | 0.01 to 0.04 | holds |
| braking_1g | service | highest | 0.04 to 0.21 | depends | 0.02 to 0.06 | holds |
| shock_6g_down | abuse | nominal | 0.13 to 1.00 | depends | 0.09 to 0.25 | depends |
| shock_6g_down | abuse | highest | 0.2278 to 3.36 | depends | 0.15 to 0.47 | depends |
| shock_4g_up | abuse | nominal | 0.09 to 0.53 | depends | 0.06 to 0.15 | depends |
| shock_4g_up | abuse | highest | 0.15 to 1.20 | depends | 0.0970 to 0.28 | depends |
| clutch_engagement_first_gear | abuse | nominal | 0.2275 to 1.79 | depends | 0.15 to 0.44 | depends |
| clutch_engagement_first_gear | abuse | highest | 0.43 to 5.95 | does not hold \* | 0.28 to 0.90 | does not hold \* |
| kerb_3g_sideways | abuse | nominal | 0.07 to 0.35 | depends | 0.04 to 0.12 | depends |
| kerb_3g_sideways | abuse | highest | 0.11 to 0.67 | depends | 0.08 to 0.20 | depends |
| fore_aft_3g | abuse | nominal | 0.02 to 0.13 | depends | 0.01 to 0.04 | holds |
| fore_aft_3g | abuse | highest | 0.04 to 0.31 | depends | 0.02 to 0.07 | holds |
| impact_11g | retention | nominal | 0.00 to 0.00 | not judged | 0.00 to 0.00 | not judged |
| impact_11g | retention | highest | 0.00 to no clamp load left | not judged | 0.00 to 0.00 | not judged |

A friction is printed with four decimals where two would not show on which side of a limit it lies.

"No clamp load left": the pull on a bolt is larger than its clamp load, so the faces would part. It occurs in impact_11g at the highest load with the least clamp load of class 8.8.

\* By the rule of the frozen inputs. The state does not survive the review: see the table on what such a state rests on.

**How many cases hold**

| Tier | Load | Class 8.8: holds | depends | does not hold | Class 10.9: holds | depends | does not hold |
|---|---|---:|---:|---:|---:|---:|---:|
| reference | nominal | 0 | 1 | 0 | 1 | 0 | 0 |
| reference | highest | 0 | 1 | 0 | 1 | 0 | 0 |
| service | nominal | 0 | 5 | 0 | 3 | 2 | 0 |
| service | highest | 0 | 5 | 0 | 2 | 3 | 0 |
| abuse | nominal | 0 | 5 | 0 | 1 | 4 | 0 |
| abuse | highest | 0 | 4 | 1 | 1 | 3 | 1 |

The counts are by the rule of the frozen inputs: the marked states are in the last column.

**What a state of "does not hold" rests on** (added at review)

The friction needed is the lowest over the covered ranges, to be set against the highest friction of the faces, 0.23. The clamp load needed is at that friction, with no pull counted, from its lowest to its highest over the covered ranges.

| Case | Load | Class | Friction needed with the "most clamp load" | with the permitted preload | Clamp load needed if the pad slips only when all four bolts slip, kN | "Most clamp load", kN | Permitted preload, kN |
|---|---|---|---:|---:|---:|---:|---:|
| clutch_engagement_first_gear | highest | 8.8 | 0.43 | 0.26 | 28.1 to 28.8 | 19.4 | 31.1 |
| clutch_engagement_first_gear | highest | 10.9 | 0.28 | 0.17 | 28.1 to 28.8 | 28.5 | 45.6 |

- Class 8.8, clutch_engagement_first_gear at the highest load: with the permitted preload it still does not hold; if the pad slips only when all four bolts slip it still does not hold; with both it depends.
- Class 10.9, clutch_engagement_first_gear at the highest load: with the permitted preload it depends; if the pad slips only when all four bolts slip it depends; with both it depends.

With a grip and inner faces that go together the largest loss by embedding is 9.3 kN and the least clamp load is 6.2 kN with class 8.8 and 13.5 kN with class 10.9. These entries would then hold: static_1g at the nominal load with class 8.8; cornering_1g at the nominal load with class 8.8; braking_1g at the nominal load with class 8.8; kerb_3g_sideways at the nominal load with class 10.9; fore_aft_3g at the nominal load with class 8.8.

At the study values alone these entries would read otherwise: static_1g at the nominal load with class 8.8, holds (over the covered ranges: depends); shock_6g_down at the highest load with class 8.8, does not hold (over the covered ranges: depends); clutch_engagement_first_gear at the nominal load with class 8.8, does not hold (over the covered ranges: depends).

**If it slips**

| Case | Load | Bearing pressure, sheet of 4 mm, MPa | Bearing pressure, sheet of 5 mm, MPa | Shear stress on the stress area of the thread, MPa |
|---|---|---:|---:|---:|
| static_1g | nominal | 10 | 8 | 7 |
| static_1g | highest | 16 | 13 | 11 |
| rough_road_down | nominal | 45 | 36 | 31 |
| rough_road_down | highest | 74 | 59 | 51 |
| rough_road_up | nominal | 25 | 20 | 17 |
| rough_road_up | highest | 41 | 33 | 28 |
| launch_first_gear | nominal | 72 | 57 | 50 |
| launch_first_gear | highest | 86 | 69 | 60 |
| cornering_1g | nominal | 14 | 11 | 10 |
| cornering_1g | highest | 23 | 19 | 16 |
| braking_1g | nominal | 10 | 8 | 7 |
| braking_1g | highest | 16 | 13 | 11 |
| shock_6g_down | nominal | 60 | 48 | 41 |
| shock_6g_down | highest | 99 | 79 | 68 |
| shock_4g_up | nominal | 40 | 32 | 27 |
| shock_4g_up | highest | 66 | 53 | 45 |
| clutch_engagement_first_gear | nominal | 104 | 83 | 72 |
| clutch_engagement_first_gear | highest | 190 | 152 | 131 |
| kerb_3g_sideways | nominal | 31 | 25 | 22 |
| kerb_3g_sideways | highest | 52 | 42 | 36 |
| fore_aft_3g | nominal | 10 | 8 | 7 |
| fore_aft_3g | highest | 16 | 13 | 11 |
| impact_11g | nominal | 0 | 0 | 0 |
| impact_11g | highest | 0 | 0 | 0 |

**The moments the bracket passes into the pad**

- About the bar, by statics: 19 N·mm per N of load in the plane of the pad and 3 N·mm per N of load through it. The 48 runs of the pad-height study give 19 and 3.
- About the upright axis, the largest in those runs: 21.4 N·mm per N of load along the bar (run `t5_h95__face__fine`; the smallest is 9.4), 0.10 per N in the plane of the pad, 0.33 per N through it, and 6.9 N·mm per N·m of the couple.
<!-- end of results -->

## What the results say

- **No case is shown to slip.** By the rule of the frozen inputs one case does not hold
  with either class: the clutch engagement in first gear at the highest load, where the
  couple about the normal of the pad loads the bolts about as much as the vertical load of
  the case does. The table on what such a state rests on shows that it does not survive the
  review. With class 10.9 it falls to "depends" as soon as the bolts are taken at the
  permitted preload, and also as soon as the pad is let slip only when all four bolts slip.
  With class 8.8 it survives either change alone and not the two together.
- **With class 8.8 no judged case is shown to hold.** The "least clamp load" is small: in a
  grip this short the guide values for embedding take most of the preload that the larger
  scatter leaves. For the static load at the nominal level it is a close call, which turns
  at one end of the ranges from photographs. And the largest loss pairs the short grip with
  the face count of a joint with washers, which do not go together: with ends that do, the
  entries listed under that table would hold.
- **With class 10.9 the static load, cornering, braking and the fore-and-aft abuse case
  hold at both load levels, and the rough road upwards at the nominal level.** Every other
  judged entry depends on the assumptions, but for the one of the first point. "Holds"
  stands for these assumptions only: the two finer classes of roughness, the friction class
  taken for thread and head, the stretch of the bolt as worked out here, and no margin. A
  rougher face, a stiffer bolt or a margin each takes from it; by how much is not worked
  out here.
- Where the joint holds, the load passes through the clamped faces, which the washer and
  face joints of the pad-height study idealise. Where it slips, the bolts bear on the
  walls of their holes, which its hole joint idealises. This screening cannot say which the
  real joint does, and it changes no verdict of that study.
- The bearing pressures and shear stresses are compared with nothing: no limit for either
  is declared for the concept. They take the four bolts to bear alike; in holes larger than
  the bolts one of them can bear alone before the others touch. The bolt is taken as
  threaded over the whole grip, so the holes would bear on thread crests. A joint that
  slips back and forth can work loose; whether this one would is not examined.

## What the review found

The first version of this page was read by three reviewers, all of them AI models: one set
the formulas against public sources and worked the numbers out again, one set every
statement of the page against the record, and one planted errors to see whether the tests
would notice. The numbers stood. Four things about the states did not:

- **The "most clamp load" is not the most.** It is the least preload of the better
  tightening. Public sources give the scatter of tightening as the ratio of the largest
  preload to the smallest, with the largest no higher than the permitted preload. A state
  of "does not hold" has to be tried at the favourable end, and that is the permitted
  preload.
- **The most loaded bolt is the wrong rule for "does not hold".** It is the usual rule of
  design and errs towards slipping, which suits "holds". But a pad does not slide because
  one bolt has reached its friction: the other three take over until all four slip. The
  table gives the clamp load needed for that, with no pull counted, worked out as the limit
  load of four equal friction patches.
- **The largest loss by embedding pairs ends that do not go together**: the three inner
  faces of a joint with washers and the short grip of one without. It errs towards
  slipping, so no "holds" rests on it, but the statement that class 8.8 holds nothing does.
- **A state can read otherwise at the study values.** "Holds" and "does not hold" are
  claimed only when they are true at the study values and at every covered combination.
  The entries that would read otherwise at the study values alone are listed under the
  table.

`inputs.json` is frozen and is not corrected. The states in the record and in the tables
stay those of its rule. `joint.py` adds the figures of that table beside them, and those
were worked out after the results had been seen.

Which way the other choices lean, none of them worked out here:

- towards slipping, which suits "holds" and not "does not hold": the whole pull taken off
  the clamp load; nothing credited to a bolt that is pressed; the moment about the upright
  axis at the largest value of the runs; the worse face and sense; rigid plates where
  embedding is worked out;
- towards holding: tightening taken to reach the permitted preload at the lowest friction
  in the thread; the two finer classes of roughness; the stretch of the bolt, of which the
  terms for the engaged thread and the nut were found in a public worked example and the
  term for the head in no public source, while one public calculation site appears to take
  a stiffer bolt; no margin against slipping; no loss by temperature, creep or relaxation;
  no prying or bending of the thin pad; no check of the pressure under head and nut.

## What is not done

- No margin against slipping is applied, though the guideline asks for one: "holds" means
  no more than that the limit is not reached.
- Of the guideline's procedure these steps are missing: the load factor of the joint, the
  stress in the bolt under load, the alternating stress, the surface pressure under head
  and nut, and the thread engagement.
- Loss of preload by temperature, by creep of a coating or by relaxation.
- Loosening, fretting and fatigue; prying of the thin pad; the stiffness of the bracket.
- That the other bolts take over when one slips is worked out only where a state of "does
  not hold" turns on it.
- The loads are the screening loads of the concept studies. None is measured.

## How it is made

```sh
python3 parts/993-eng-carrier-0001/source/steel-concept-bolted-joint-20270101/joint.py
```

writes `summary.json` and the results block above from `inputs.json` and five files of
the repository: the load cases, the constants of the model, the interface inputs with the
estimates from photographs, the run records of the pad-height study and the parts list. It
runs no solver. `joint.py --check` says whether both are what it writes.

## How it is checked

`tests/test_993_carrier_steel_concept_bolted_joint_20270101.py` does not take the word of
`joint.py` for what it can work out itself. It works out the loads on the bolts a second
way and checks that they balance the loads of each case; it derives the permitted preload
and the torque from the yield condition and sets them against the values a public handbook
of a fastener maker tabulates from the guideline; it works out the clamp loads, the
friction needed over the covered ranges, the states and their counts; it finds the load at
which four friction patches all slip by a search of its own, and shows by the balance of
the friction forces with the load that the answer is the limit and not only a bound; it
builds the rows of every table from the record with formats of its own; and it pins the
five statements of "What the results say" and sets those that name cases against the
record.

The planted-error trial of the review put 136 errors, one at a time, into `joint.py` (with
the record written again each time), into the record and into the page. The tests of the
first version caught 84 and `joint.py` refused 2. The other 50 passed unnoticed, most of
them in the writer of the tables and in sentences that no test pinned, and 13 of them change
nothing that is written.

The tests were then extended, and the trial was run again on the files as they are now, by
the author and with the driver of the reviewer. Of the 136 errors, 18 have no place any
more in the rewritten script and page. The other 118 were planted again, with 36 more in
what the review added. Of these 154 the tests caught 148, `joint.py` refused 2, and one
stopped it because it no longer fits the script. Three passed unnoticed. They change
nothing that is written, and cannot for a bolt pattern alike left and right: two touch a
term that is zero for such a pattern, and the third a sign that the two senses of the
moment about the upright axis cover between them. The 36 new errors were chosen by the
author, who had written the tests, so that part of the trial is not independent.

The reviewers are AI models, and so is the author. No engineer has seen this page.
