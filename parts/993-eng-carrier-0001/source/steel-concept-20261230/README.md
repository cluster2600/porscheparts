# Steel concept study of the Turbo carrier — 30 December 2026

> [!CAUTION]
> Concept study only. No specimen of 993 115 021 53 has been measured or scanned, D01 to
> D09 stay open, and the part stays `safety_critical` and `concept`. The interfaces are the
> assumptions and photo estimates of
> [the corrected inputs](../web-geometry-20261223/README.md), used as
> [decision 0026](../../../../docs/decisions/0026-engine-carrier-photo-estimates-in-concept-studies.md)
> allows. Nothing here supports fit, strength, fatigue life or manufacture.

**State: run, repeated after review, and summarised.** The plan was frozen in commit
`d507e6be`, before any production run. A review of the first pass found stresses read on a
crease of the folded edges; the model was corrected and every run repeated. The 71 runs of
the plan, the 6 runs of the addendum and the solid-element check all come from the sources
of commit `5426a78f`. A review of those results found that many of the quoted stresses are
read at the edge of a zone left out around a fold line, and move with the width of that
zone. No run was repeated for it. The page now gives the largest station value and the
largest value outside the stations of every unit load at three widths, marks every
load-case value that moves and lists the comparisons with a limit that change. The three
readings of every load case are in `results/summary.json`. The tables are in
[RESULTS.md](RESULTS.md); [plan.json](plan.json) has not changed.

## The question

Which folded steel section carries the corrected load directions with the bend of the bar,
and how much do the photo estimates and the idealised joints move the answer?

The earlier studies used a bar 560 mm wide, flat, loaded through its thickness. On the car
the bar is about 748 mm wide, bent by about 19 mm, and gravity acts in the plane of its pad.
A folded sheet twists when the load misses its shear centre, and the bend moves the load.
The first hand sums could not say by how much.

## What is compared

Five concept sections, all in steel sheet. Their thickness, edge depth and outline are
choices of this study. **None describes the original part**, whose sheet thickness, edge
depth and tube sizes stay unknown.

| Variant | Section |
|---|---|
| A | open folded sheet, 3 mm, edges 20 mm deep |
| B | open folded sheet, 3 mm, edges 40 mm deep, pointing away from the end tubes |
| C | as B, with a 2 mm plate closing the back of each arm |
| D | as B, bent the other way, so the edges point towards the end tubes |
| E | as B in 2.5 mm sheet |

Two additions followed the review, each with its own plan.

| Addition | What it is |
|---|---|
| F and G | as B, with the outline rounded over 15 mm (F) and 30 mm (G) either side of the end of the pad, so that the folded edges have no crease |
| solid check | B again as a solid of the sheet thickness, to test the shell model, not the part |

## Model

- CalculiX S6 shells on the mid-surface, linear statics, one solver thread.
- The nodes under the four washers move as one rigid body, the engine bracket. It cannot
  pitch or yaw: engine and gearbox hold it. The loads act on it.
- The last strip of each arm moves as one rigid body about a point on the tube axis. That
  point is held in translation and free to rotate, or sits on springs. Unless stated, one
  mount is free to slide along the bar.
- Four unit cases: 1 kN down in the plane of the pad, 1 kN front to back, 1 kN along the
  bar, and 1 kN·m about the crank direction. Any load case is a sum of these.
- No weld, bolt, tube or contact is modelled.
- **What is quoted.** The largest von Mises stress in a strip of 4 mm either side of four
  stations on each arm: the edge of the pad, the start of the lean, the middle of the arm
  and 40 mm before its end. Nodes within 2.5 sheet thicknesses of a fold line, measured
  across it, are left out. So are the web under the washers and the end joints.
- **Fold lines are of three kinds:** the folds between the web and the folded edges, the
  creases that the corner of the outline at each end of the pad puts in the folded edges,
  and the joints between the folded edges and the back plate of C.
- **What that rule cannot see.** At the edge of the pad the whole strip of each folded edge
  lies within reach of the crease, so in A to E that station reads the web alone. The
  largest stress anywhere outside the left-out zones is reported next to the stations,
  with its position. It is set against no limit.
- **The reach is a choice of the model.** The plan says "away from fold lines" and names
  no distance. Where the stress still rises towards a fold, the largest value outside the
  zone sits at its edge and moves with the reach. RESULTS.md therefore reads the stress
  fields of the finest meshes again with the zone at 2 and at 3 sheet thicknesses. It marks
  with † every value that moves by more than 2 % between the two, and with ◇ every
  comparison with a limit that comes out differently. The reach is counted in thicknesses
  of the folded sheet, also at the joints with the 2 mm back plate of C. So the 2.5 mm
  sheet of E is read 6.25 mm from a fold and the 3 mm sheets 7.5 mm. The zones around the
  washers and at the end joints were not varied: a value without a mark can still be read
  at the edge of one of those.

## Frozen before the first run

- Three mesh sizes: 8, 4 and 2 mm.
- Convergence: the compliance of every unit case changes by less than 1 % at both
  refinements, and the stress at each named station by less than 5 % from 4 to 2 mm.
  A value that misses this is reported as not converged and compared with no limit.
- Each photo estimate and the span are moved to both ends of their stated range, one at a
  time, on variants B and C.
- Mount stiffness has no source. It is bounded at 200, 500 and 2,000 N/mm, next to rigid
  supports.
- The checks against closed forms have to pass first: a strip as a beam, and a channel
  twisted with its warping held (Vlasov).

The plans of the two additions were committed in `6d5ce565`:
[solid-check-plan.json](solid-check-plan.json) and
[rounded-outline-plan.json](rounded-outline-plan.json). That was before any run of the
solid model of the carrier at a planned size, and before any run of the rounded outline
at 4 or 2 mm. Two things had been run at planned sizes before that commit: the strip of
the solid check at 4, 3 and 2 mm, after its plan was written, and the two rounded
outlines at 8 mm, as pilots.

- The solid check sets its own limits: travel within 5 % and station stresses within 10 %
  of the shell model at 2 mm, and a strip against beam theory within 3 %. A gap smaller
  than the solid model's own change at its last refinement counts as not resolved.
- The rounded outline takes the criteria of plan.json unchanged.
- Pilot runs came before that commit, to see that both models build and solve: a strip
  test at 4, 3 and 2 mm, the sizes of its plan, one solid run of the carrier at 6 mm, a
  size outside its plan, and the two rounded outlines at 8 mm, the coarsest size of
  theirs. Their numbers were on screen. The plan of the solid check was written before
  its pilots and committed after them; the plan of the rounded outline was written after
  its pilots, as its status line says.
- Between that commit and the runs, the whole chain was rehearsed on coarser meshes in a
  private copy, to test the scripts. Nothing from the pilots or the rehearsals is used, and
  no plan changed after its commit: a test pins the SHA-256 of all three.

## Loads

[loads-v2.json](loads-v2.json) is the second load case, written by
[loads_v2.py](loads_v2.py). It turns the loads onto the car, adds the reaction of the
first-gear drive torque between the carrier and the gearbox mount, and separates service
from abuse cases. Every value is a published figure or a declared assumption with a range.
**No load is measured**, and this is not the load case SAFETY.md section 5 asks for.
Every source with an address is a record of `catalog/sources/` and is cited by its id.

## What the runs show

Every figure is in [RESULTS.md](RESULTS.md) or in `results/summary.json`. None is a
strength or fit result. Stresses are per unit load, 1 kN or, for the couple, 1 kN·m,
unless a load case is named. Three values separated by strokes are the same reading with
the left-out zone 2, 2.5 and 3 sheet thicknesses wide. A single value is the reading at
2.5, the reach of the model.

- **The numbers are stable on the mesh.** Both checks against closed forms meet their
  limits at 8, 4 and 2 mm. Every stiffness changes by less than 1 % at both refinements.
  Of the 160 station values of the five sections, 159 meet the 5 % rule. The exception is
  the left edge of the pad in E under the front-to-back load (6.4 %); it is reported as
  not converged and compared with nothing.
- **Half of the station stresses depend on where the left-out zone ends.** Stable on the
  mesh does not mean independent of the reach. Of the 160 station values of the five
  sections, 80 move by more than 2 % between a zone of 2 and of 3 thicknesses. Of their 20
  largest station values, 8 do: all five under the down load, two under the couple and
  one front to back. B's largest station value under the down load reads 14.9 / 13.9 /
  12.9 MPa. The stiffnesses do not depend on the reach, and neither do the largest station
  values front to back of A, B, D and E. Convergence was judged at 2.5 thicknesses only:
  the stress fields of the coarser meshes were not kept.
- **Front to back is the weak direction.** Variant B moves about seven times further
  through the thickness of the pad than in its plane, and its largest station stress is
  three and a half times higher.
- **Edge depth does most of the work.** Going from 20 mm edges (A) to 40 mm (B) cuts the
  front-to-back travel to less than a fifth and the largest station stress to about a
  quarter, for about 0.7 kg of sheet.
- **The largest stress sits on the free edge of a folded edge, beside the end of the
  pad,** under the front-to-back load. With the cornered outline no station can read it,
  because of the crease. In B the largest value outside the left-out zones is 70.8 MPa. It
  lies at the edge of the zone around the crease, 8 mm from it: the stress is still
  climbing towards the crease there, so the value moves with the reach, 73.1 / 70.8 /
  66.6 MPa, and is no hot-spot stress. The station at the edge of the pad reads the web
  alone, 33.7 MPa. That value sits at the edge of the zone around the fold between web
  and edge and moves more: 37.6 / 33.7 / 30.2 MPa.
- **The rounded outline shows that a stress of this size is there without the crease.**
  Without a crease the same place is read at the station and converges: 72.5 MPa with a
  rounding of 15 mm (F) and 60.5 MPa with 30 mm (G). Neither value moves with the reach.
  The stress does not need the corner; the corner hid it from the stations. What a sharp
  corner adds inside the left-out zone is not read. With a rounding of 15 mm the value is
  no lower than B's reading at the edge of that zone, 70.8 MPa; with 30 mm it is about a
  sixth lower than with 15. Neither costs stiffness or mass: the travel falls by 0.2 to
  2.5 % and the mass changes by less than 0.1 %.
- **Closing the back of the arms (C) stiffens a little and lowers the front-to-back
  stress at three of the four stations.** The front-to-back travel falls by 14 %, for
  about 0.5 kg. Under that load C reads 28.4 MPa against 33.7 for B at the edge of the
  pad, 9.7 against 26.7 at the middle of an arm and 5.8 against 12.2 at its outer end,
  and it is the lower of the two at all three widths. At the middle and the outer end of
  an arm the two do not read the same place: C's stations leave out a band along each
  joint with the plate, which takes in the free edges that B's stations read, and their
  largest values sit on the plate. The fourth station, where the arms start to lean, is
  higher in C and is its largest: 63.5 against 48.8 MPa, 30 % above B's largest. Under
  the other loads C's largest station stress is 4 % lower under the down load, 2 % lower
  along the bar and 7 % higher under the couple. The 63.5 MPa is read on a folded edge
  8 mm before the back plate begins, at the edge of the zone left out around that joint.
  Of the largest station values it is the one the reach moves most: 65.0 / 63.5 /
  50.9 MPa, against 48.8 for B at all three. It belongs to the start of the plate: when
  the arms start to lean at 116 or 145 mm instead of 130, which moves that station away
  from it, the value falls to 0.88 and 0.71 of itself. With the lean at 145 mm C then
  reads 44.6 MPa against 50.4 for B on the 4 mm mesh, below B. The stress beside the end
  of the pad stays, 76.6 / 74.2 / 69.9 against 73.1 / 70.8 / 66.6 MPa: the pad is open in
  both.
- **Which way the edges point (D against B) is mixed.** D moves less under the down load
  (9 %), under the couple (23 %) and along the bar (half), and 8 % more front to back. Its
  largest station stress is 14 % higher under the down load, where both values are read
  at the edge of a zone, and 21 % higher front to back, where neither is. It is lower in
  the other two cases.
- **Thinner sheet (E)** raises the travel by about a quarter and the largest station
  stresses by 23 to 40 %. The 40 % is under the down load, where both values sit at the
  edge of a zone and E is read closer to its fold. Read at the same 7.5 mm, E at 3
  thicknesses against B at 2.5, the ratio is 1.31.
- **Against the screening limits, at the stations.** At the nominal loads B, C, D and E
  stay below the service and the abuse limits in every case; A does not. At the highest
  declared loads the rough road down is above the service limit in all five, at 158 to
  230 MPa against 140. Beyond that B and D stay below every limit. C is above under 1 g
  braking and in the 3 g fore-aft case, on the value read at the start of its back plate.
  E is above at launch, and A under braking and fore-aft.
- **Five of those 100 comparisons hang on the reach.** E under the nominal rough road
  down reads 148 / 139 / 130 MPa against 140. At the highest loads A at launch reads 145 /
  139 / 135 MPa against 140, and E under clutch engagement 363 / 341 / 317 MPa against
  350. Both marks of C go at 3 thicknesses: 149 / 145 / 126 MPa against 140 under braking
  and 387 / 377 / 312 MPa against 350 in the fore-aft case. The other 95 come out the same
  at all three widths, the rough road down at the highest loads among them.
- **That standing flatters the cornered sections.** Braking and the fore-aft case load the
  bar front to back, and the stations of A to E do not read the place that load stresses
  most. F and G do. At the nominal loads they stay below every limit, like B. At the
  highest declared loads F reaches 166 MPa under 1 g braking, against 140, and 431 MPa in
  the 3 g fore-aft case, against the 350 MPa yield placeholder; G reaches 137 and 358 MPa.
  B shows 99.7 and 277 MPa at its stations, for the same sheet, edge depth and loads. For
  a 40 mm folded edge in 3 mm sheet, F and G are the variants to read. The spread of the
  assumed loads still decides the outcome: the engine mass, the share of weight on this
  carrier and its share of the fore-aft load.
- **The photo estimates are not what limits the answer.** Over their whole ranges the
  span, the bolt pattern, the bend and the start of the lean move B's travel and largest
  station stresses by about 7 % or less, with two exceptions. The bend moves the travel
  along the bar by 12 to 13 % and the stress there by 9 %, and a bolt group 8 mm off
  centre raises the stress under the couple by 29 %. C follows B, except for the start of
  the lean, for the reason given above. These ratios come from the 4 mm mesh at the
  model's reach.
- **Four idealisations matter more.** First, where the mount point sits in front of the
  sheet, which depends on the unknown tube size: 10 to 17.5 mm raises B's travel under the
  down load by 24 to 57 % and multiplies its travel along the bar by 1.7 to 2.5. B's
  station stresses follow only along the bar, 15 to 44 % higher; in C the largest station
  stress under the down load rises by 26 to 47 %. Second, how high the mount point sits.
  The study puts it level with the middle of the bar; 30 mm above raises B's travel and
  largest station stress by 16 and 14 % front to back and by 37 and 45 % along the bar,
  and C's by 4 and 16 %, and 29 and 26 %. Third, how the ends are held along the bar:
  holding both instead of one cuts the front-to-back travel to about a third, and the
  largest station stress to 0.39 in B and 0.48 in C. Fourth, the diameter held rigid under
  each bolt: between 11 and 26 mm B's travel under the couple ranges from 48 % above to
  12 % below that of the 20 mm of the study, and the stress with it. Smaller: the length
  of the rounding where the arms start to lean moves the stress along the bar from 7 %
  above to 11 % below.
- **On springs the mounts set the travel, not the bar.** With 200 to 2,000 N/mm the
  bracket moves 5 to 42 times further under the down load than on rigid supports. The
  station stresses stay within 2 %, except along the bar: on springs both mounts hold in
  that direction, and the stress falls to between 0.44 and 0.67. Those stiffness bounds
  have no source.
- **The solid model agrees on the station stresses and misses its stiffness limit under
  the couple.**
  B as a solid at 2 mm, 410,000 nodes, against the shell model at 2 mm: the travel differs
  by 1.3 to 1.7 % under the three forces and by 5.7 % under the couple, against a limit of
  5 %. By its plan the two models therefore do not agree on stiffness, and the page says
  so. All 32 station stresses are within the 10 % limit. The largest gap is 9.7 %, at the
  edge of the pad under the couple, and nine gaps are smaller than the solid model's own
  change at its last refinement. The plan does not say on which value a gap is taken; the
  page takes it on the shell value. Taken on the solid value, the two gaps at the edge of
  the pad under the couple would be 10.7 and 10.1 %, outside the limit. Outside the
  left-out zones both models find the largest front-to-back stress on the free edge of a
  folded edge at the edge of the zone around the crease, at opposite ends of the pad:
  70.8 and 68.9 MPa. Both leave out the same zones, so these are two readings at the same
  distance from the crease, not two peaks. Outside the stations the two models differ
  most under the couple: 65.4 MPa in the shell model against 57.1 in the solid, both read
  on the web at the edge of the zone left out around a lower bolt, on opposite sides of
  the pad. The plan sets no limit on that value. The cause of the gap under the couple
  was not separated; the couple is also the load whose travel depends most on the
  diameter held rigid under each bolt. Two models that share an outline, supports and
  loads can agree and both be wrong about the part.

## Departures and repairs

- **Spring cards.** The first pass stopped on the spring-supported runs: CalculiX 2.24
  reads a spring constant without a decimal point as another line of degrees of freedom.
  Fixed in `c17f6eeb`. That commit changes no deck without springs. It also lets an
  environment variable set the memory cap of the solver.
- **First pass interrupted.** The host ran short of memory with four runs at once, at 53 of
  71 runs and before any 2 mm run. Every run was then repeated from `c17f6eeb`, two at a
  time.
- **Stresses read on a crease.** The first pass left out the folds between the web and the
  folded edges and, in C, a band along the whole free edge of the folded edges, also at
  the pad, where there is no back plate. It did not leave out the creases. The review of
  pull request 810 found its largest station values on the crease at the end of the pad.
  For B front to back that was a peak on the fold line, which is withdrawn; the station
  now reads the web. From `837a4c72` the model leaves out all three kinds of fold line,
  the band at the back plate only along the plate and one reach before its start, and
  every run was repeated. The limits table of the first pass had B above the service
  limit under 1 g braking and above the yield placeholder in the 3 g fore-aft case at the
  highest loads, on that crease value.
- **Stale records could be reused.** The same review found that the first runner returned
  any record already in the work folder, whatever had produced it. From `837a4c72` every
  run carries a fingerprint of the sources, the solver, the mesher and its own inputs. A
  record is reused only if that fingerprint matches and the run succeeded. The sources are
  hashed again around every run, and the pass stops if one has changed. A test rebuilds
  every fingerprint from the committed plans and sources.
- **Force balance of the runs on springs.** At a sprung mount CalculiX prints the force in
  the spring, and the first version of `shellfe.py` added the spring reaction to it,
  counting the springs twice. The first summary rebuilt the balance. From `837a4c72`
  `carrier_model.py` takes the reaction of each spring as stiffness times travel,
  reversed, `shellfe.py` balances with it, and the summary uses it as it is.
- **Second review, before the repeat was finished.** Three points changed the model in
  `5426a78f`. The zone left out under each washer ran through the depth of the folded
  edges and hid part of them from the search for the largest stress, in the runs with
  26 mm washers and with the bolt rows 60.5 mm apart; it now stops at the web. A rounding
  shorter than the reach of a fold line is still a crease, and the model now refuses it.
  The reach is measured across the fold; on the leaning arms it was up to 0.04 mm short.
- **Repeat restarted once.** A first repeat, from the sources of `837a4c72`, was stopped at
  47 of 71 runs for those three points. Every run was then made from `5426a78f`. The
  records of the stopped repeat carry another fingerprint and are not used.
- **Third review, of the results.** It checked the figures of this page against the
  generated tables and found three things. Many quoted stresses are read at the edge of a
  left-out zone and move with its reach, which neither page said: the summariser now
  reads the stored fields at two more reaches and marks what moves. No test tied the
  stresses of the combined load cases to the runs, or looked at what the solid model
  reads at the edge of the pad: both are tested now. And the page did not say on which
  value the gap between the two models is taken. No run was repeated and no model source
  changed. A second reading of those changes corrected the wording of both pages and
  tightened the tests: they now rebuild the list of comparisons that change and the
  convergence flags, hold the scan between two bounds at every reach, and read the
  sentence on the gap of the solid model. It changed no value.
- **Beam check.** The plan asked for the bending stress at the middle of an arm from beam
  theory. Beam theory gives one stress for a whole folded edge; the model shows the stress
  falling from the fold to the free edge in every variant. The page reports both ends next
  to the beam value. It also sums the model's stresses over the section: a rough sum puts
  them within about 7 % of the bending moment of statics. What causes the fall is not
  separated.

## Not done

- Welds, bolts, tubes and contact; buckling of the edges in compression; fatigue.
- A stress beside a fold of any of the three kinds that does not depend on the reach of
  the left-out zone: beside the folds between web and edges, beside a crease, or at the
  start of the back plate of C. That needs the bend radius or the weld in the model, or a
  rule for reading beside them that is fixed beforehand.
- Convergence at any reach but 2.5 sheet thicknesses, and any reach beyond 2 to 3.
- The cause of the gap between the two models under the couple; a solid model of any
  variant but B, on springs, or with both ends held.
- How a folded edge that follows a rounded outline would be formed. It has to be stretched
  or shrunk; thinning and residual stress are not modelled.
- Any section other than these seven.

## Files

| File | What it does |
|---|---|
| [plan.json](plan.json) | variants, ranges, criteria and limits, frozen first |
| [rounded-outline-plan.json](rounded-outline-plan.json) | the addendum with the rounded outline, variants F and G |
| [solid-check-plan.json](solid-check-plan.json) | the second model: sizes, limits and what it does not cover |
| [loads_v2.py](loads_v2.py), [loads-v2.json](loads-v2.json) | the second load case and its generator |
| [shellfe.py](shellfe.py) | writes the decks, runs CalculiX, reads the results |
| [benchmarks.py](benchmarks.py) | the two checks against closed forms |
| [carrier_model.py](carrier_model.py) | geometry, mesh, one run, and which stresses are quoted |
| [run_study.py](run_study.py) | runs a plan, fingerprints every run, collects numbers and hashes |
| [solid_check.py](solid_check.py) | the solid model of B and its strip check |
| [summarise.py](summarise.py) | combines the load cases, scans the reach of the left-out zones, writes `results/summary.json` and RESULTS.md, and checks them |
| [results/](results/) | collected runs of both plans, the solid check, benchmark figures and the summary |
| [RESULTS.md](RESULTS.md) | the tables |

Tools: CalculiX 2.24, Gmsh 5.0.0, Python 3.12 with NumPy. Earlier carrier evidence keeps
its own pinned versions. Solver output and stress fields stay outside Git. The hashes of
the deck of every run of the two plans and of the solid check, and of the stress fields
of the finest shell meshes, are in `results/`. The decks of the two checks against
closed forms are not hashed, and no test can check the hashes of the fields.

## Run it again

```bash
python benchmarks.py --work WORK/bench --output WORK/benchmarks.json --sizes 8 4 2
python run_study.py --plan plan.json --work WORK --output WORK/results.json
python run_study.py --plan rounded-outline-plan.json --work WORK/rounded --output WORK/rounded/results.json
python solid_check.py --work WORK/solid --output results/solid-check.json
python summarise.py --work WORK      # writes results/ and RESULTS.md
python summarise.py --check          # rebuilds summary and page from results/ and compares
```

A 2 mm shell run takes between about 2.5 and 6.5 minutes on one thread and several
gigabytes of memory; the solid run at 2 mm took about 7 minutes. The runner starts two
runs at a time for the coarser meshes and one at a time for the finest.

`--check` needs no solver and no extra package. Two blocks of the summary need the stress
fields and cannot be rebuilt by it: the block of the combined load cases, which also
holds the reading of the section at the middle of an arm and the hashes of the fields,
and the scan of the reach. It takes them from the committed summary. The tests tie them
to the committed runs as far as that goes without the fields. A load case with one
component must be its unit load scaled, and the others must lie between their largest
part and the sum of their parts, at every reach of the scan. The scan must return the
runs at the model's reach and never rise as the zone widens. The reading at the middle
of an arm must fall from the fold to the free edge, with the beam value between. The two
bounds are about 30 % apart at the median, and for 9 of the 84 comparisons of such cases
with a limit the limit lies between them. Only `summarise.py --work`, with the fields,
confirms the rest.
