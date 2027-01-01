# Bolted joint of the steel concept: does friction hold the pad on the bracket?

> [!CAUTION]
> Concept only, not for manufacture. No specimen of 993 115 021 53 has been measured or
> scanned, and of the real joint the repository registers three rows of the parts list and
> nothing else. This is a screening by hand formulas on declared assumptions. It is not a
> verification of a bolted joint and not a statement about the real joint, and nothing
> on it supports a claim of fit, strength, fatigue life or manufacture.

Written on 1 January 2027, after the pad-height study and the
[concept drawing](../steel-concept-drawing-20270101/README.md). Those studies hold the pad
at its four bolts in three idealised ways and model no bolt. This page asks what the bolts
themselves would have to do.

## The question

Under the load cases of the concept studies, which clamp load must each of the four bolts
keep so that the pad does not slip on the bracket, and can an M10 bolt give it?

## What is registered, and what is assumed

The parts list, as transcribed in [`pet-redo/requirements.json`](../pet-redo/requirements.json),
names four bolts M10 x 20, four nuts M10, and washers A 10.5 that it calls shared by the
illustrated joints. Nothing else about this joint is registered: no tightening torque, no
property class, no thread pitch, no length of the grip, nothing about the bracket, and
nothing about the state of the faces.

Every other input is therefore an assumption, a guide value or a choice of the concept.
[`inputs.json`](inputs.json) lists them with a tag each, and it was committed before
`joint.py` was first run on it. Its author had estimated several results by hand while
writing it; the file says which. The main assumptions:

- a coarse thread, and two property classes taken side by side because none is registered;
- tightening with a torque wrench up to the preload the guideline VDI 2230 permits, with
  the scatter it gives for a friction that is estimated;
- the guide values of that guideline for embedding, on a grip as short as a bolt of this
  length allows;
- a friction between the faces in the range commonly quoted for dry steel on steel. The
  material of the bracket is not known, and paint or a coating is not covered.

VDI 2230 itself was not read. Its formulas and guide values are taken as public handbooks
of fastener makers and one public website reproduce them, and some were found in no public
source; `inputs.json` says which.

## How the loads reach the bolts

The loads are those of [`loads-v2.json`](../steel-concept-20261230/loads-v2.json), at the
two bounds the studies read. They act on the bracket at the middle of the bolt group, as in
the model of the studies. In that model the bracket is a rigid body that engine and gearbox
keep from pitching and yawing, so besides the forces it passes two moments into the pad:

- about the bar, the moment the mount points cannot hold. It follows from statics, and the
  runs of the pad-height study give the same;
- about the upright axis, a moment that statics does not give. It is taken at the largest
  value any of those runs shows.

In the plane of the pad each bolt takes a quarter of the force, and of the couple a share
that grows with its distance from the middle. Along the bolts the pull and the two moments
are spread as a plane. A bolt that is pulled loses that much clamp load. The joint is said
to slip when the most loaded bolt needs more friction than its own clamp load gives.

The bolt pattern and the bow of the bar are estimates from photographs, allowed for concept
studies only by [decision 0026](../../../../docs/decisions/0026-engine-carrier-photo-estimates-in-concept-studies.md).
Each state below holds over every combination of the ends of the ranges that
[`study-inputs.json`](../web-geometry-20261223/study-inputs.json) asks a study to cover.

## Results

A case **holds** when the most loaded bolt does not slip with the least clamp load and the
lowest friction. It **does not hold** when that bolt slips even with the most clamp load and
the highest friction. Otherwise it **depends** on the assumptions. The retention case is
reported, not judged, as the load cases have it.

<!-- results: written by joint.py -->
**What an M10 bolt keeps under the assumptions**

| | Class 8.8 | Class 10.9 |
|---|---:|---:|
| Permitted assembly preload, kN | 31.1 | 45.6 |
| Torque that gives it at the lowest friction in thread and under the head, N·m | 36 | 53 |
| After the scatter of tightening, kN | 19.4 to 15.5 | 28.5 to 22.8 |
| Loss by embedding, guide values, kN | 5.3 to 11.3 | 5.3 to 11.3 |
| Most clamp load, kN | 19.4 | 28.5 |
| Least clamp load, kN | 4.3 | 11.5 |
| Shear strength of the shank, MPa | 520 | 645 |

The guide values let the joint settle by 11 to 19.5 µm. The bolt gives 1.73 µm per kN at the short grip and 2.09 at the long one.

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

Friction needed between the faces: from the most clamp load to the least, over the covered ranges of the estimates from photographs. The faces are taken to give 0.10 to 0.23.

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
| clutch_engagement_first_gear | abuse | highest | 0.43 to 5.95 | does not hold | 0.28 to 0.90 | does not hold |
| kerb_3g_sideways | abuse | nominal | 0.07 to 0.35 | depends | 0.04 to 0.12 | depends |
| kerb_3g_sideways | abuse | highest | 0.11 to 0.67 | depends | 0.08 to 0.20 | depends |
| fore_aft_3g | abuse | nominal | 0.02 to 0.13 | depends | 0.01 to 0.04 | holds |
| fore_aft_3g | abuse | highest | 0.04 to 0.31 | depends | 0.02 to 0.07 | holds |
| impact_11g | retention | nominal | 0.00 to 0.00 | not judged | 0.00 to 0.00 | not judged |
| impact_11g | retention | highest | 0.00 to no clamp load left | not judged | 0.00 to 0.00 | not judged |

**How many cases hold**

| Tier | Load | Class 8.8: holds | depends | does not hold | Class 10.9: holds | depends | does not hold |
|---|---|---:|---:|---:|---:|---:|---:|
| reference | nominal | 0 | 1 | 0 | 1 | 0 | 0 |
| reference | highest | 0 | 1 | 0 | 1 | 0 | 0 |
| service | nominal | 0 | 5 | 0 | 3 | 2 | 0 |
| service | highest | 0 | 5 | 0 | 2 | 3 | 0 |
| abuse | nominal | 0 | 5 | 0 | 1 | 4 | 0 |
| abuse | highest | 0 | 4 | 1 | 1 | 3 | 1 |

**If it slips**

| Case | Load | Bearing pressure, sheet of 4 mm, MPa | Bearing pressure, sheet of 5 mm, MPa | Shear stress in the shank, MPa |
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

- **With class 8.8 no judged case holds over the whole of the assumptions.** The least
  clamp load the assumptions leave is small: in a grip this short the guide values for
  embedding take a large share of the preload.
- **One case does not hold with either class: the clutch engagement in first gear at the
  highest load.** There the couple about the crank direction loads the bolts as much as
  the weight does.
- **With class 10.9 the static load, cornering, braking and the fore-and-aft abuse case
  hold at both loads.** The rough road downwards, the launch and the two shock cases
  depend on the assumptions at both loads.
- Where the joint holds, the load passes through the clamped faces, which the washer and
  face joints of the pad-height study idealise. Where it slips, the shanks bear on the
  walls of their holes, which its hole joint idealises. This screening cannot say which the
  real joint does, and it changes no verdict of that study.
- The bearing pressures and shear stresses are compared with nothing: no limit for either
  is declared for the concept. A joint that slips back and forth can work loose; whether
  this one would is not examined.

## What is not done

- No margin against slipping is applied, though the guideline asks for one: "holds" means
  no more than that the limit is not reached.
- Of the guideline's procedure these steps are missing: the load factor of the joint, the
  stress in the bolt under load, the alternating stress, the surface pressure under head
  and nut, and the thread engagement.
- Loss of preload by temperature, by creep of a coating or by relaxation.
- Loosening, fretting and fatigue; prying of the thin pad; the stiffness of the bracket.
- That the other bolts take over when one slips.
- The loads are the screening loads of the concept studies. None is measured.

## How it is made

```sh
python3 parts/993-eng-carrier-0001/source/steel-concept-bolted-joint-20270101/joint.py
```

writes `summary.json` and the results block above from `inputs.json` and five files of
the repository: the load cases, the constants of the model, the registered interface
inputs, the run records of the pad-height study and the parts list. It runs no solver.
`joint.py --check` says whether both are what it writes.

## How it is checked

`tests/test_993_carrier_steel_concept_bolted_joint_20270101.py` does not take the word of
`joint.py` for what it can work out itself. It works out the loads on the bolts a second
way and checks that they balance the loads of each case; it derives the permitted preload
and the torque from the yield condition and sets them against the values a public handbook
of a fastener maker tabulates from the guideline; it works out the clamp loads, the
friction needed over the covered ranges, the states and their counts; and it sets each
sentence of "What the results say" against the record.

At the time of this commit no second reader has read the page, and no planted errors have
been tried on the tests. No engineer has seen it.
