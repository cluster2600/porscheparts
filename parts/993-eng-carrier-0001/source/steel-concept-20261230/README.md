# Steel concept study of the Turbo carrier — 30 December 2026

> [!CAUTION]
> Concept study only. No specimen of 993 115 021 53 has been measured or scanned, D01 to
> D09 stay open, and the part stays `safety_critical` and `concept`. The interfaces are the
> assumptions and photo estimates of
> [the corrected inputs](../web-geometry-20261223/README.md), used as
> [decision 0026](../../../../docs/decisions/0026-engine-carrier-photo-estimates-in-concept-studies.md)
> allows. Nothing here supports fit, strength, fatigue life or manufacture.

**State: run and summarised.** The plan was frozen in commit `d507e6be`, before any
production run. All 71 runs of the plan come from the sources of commit `c17f6eeb`. The
tables are in [RESULTS.md](RESULTS.md); [plan.json](plan.json) has not changed.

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

## Model

- CalculiX S6 shells on the mid-surface, linear statics, one solver thread.
- The nodes under the four washers move as one rigid body, the engine bracket. It cannot
  pitch or yaw: engine and gearbox hold it. The loads act on it.
- The last strip of each arm moves as one rigid body about a point on the tube axis. That
  point is held in translation and free to rotate, or sits on springs. Unless stated, one
  mount is free to slide along the bar.
- Four unit cases: 1 kN down in the plane of the pad, 1 kN front to back, 1 kN along the
  bar, and 1 kN·m about the crank direction. Any load case is a sum of these.
- No weld, bolt, tube or contact is modelled. Peaks on fold lines, under washers and in the
  end joints are never quoted.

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

## Loads

[loads-v2.json](loads-v2.json) is the second load case, written by
[loads_v2.py](loads_v2.py). It turns the loads onto the car, adds the reaction of the
first-gear drive torque between the carrier and the gearbox mount, and separates service
from abuse cases. Every value is a published figure or a declared assumption with a range.
**No load is measured**, and this is not the load case SAFETY.md section 5 asks for. Its
sources are cited by address; they are not yet registered in `catalog/sources/`.

## What the runs show

Every figure is in [RESULTS.md](RESULTS.md). None is a strength or fit result.

- **The numbers are stable.** Both checks against closed forms meet their limits at 8, 4
  and 2 mm. Every stiffness changes by 1 % or less at both refinements, and every named
  station meets the 5 % rule.
- **Front to back is the weak direction.** Variant B moves about seven times further per
  kilonewton through the thickness of the pad than in its plane, and its stress per
  kilonewton is nearly six times higher.
- **Edge depth does most of the work.** Going from 20 mm edges (A) to 40 mm (B) cuts the
  front-to-back travel to less than a fifth and the stress to a third, for about 0.7 kg of
  sheet.
- **Closing the back of the arms (C) gains little here:** about 14 % in front-to-back
  travel and 20 % in stress, for about 0.5 kg. The highest stresses sit where the pad
  meets the arms, and the pad stays open.
- **Which way the edges point (D against B) is a small, mixed effect:** less travel under
  the down load and the couple, more front to back, stresses within about 10 %.
- **Thinner sheet (E)** raises the stresses by 25 to 30 %.
- **Against the screening limits.** At the nominal loads B, C and D stay below the service
  and the abuse limits in every case; A and E do not. At the highest declared loads no
  variant does: rough road down and 1 g braking pass the service limit, and the 3 g
  fore-aft case passes the yield placeholder, in all five. The spread of the assumed loads
  decides this: the engine mass, the share of weight on this carrier and its share of the
  fore-aft load.
- **The photo estimates are not what limits the answer.** Over their whole ranges the
  span, the bolt pattern and the bend move travel and station stresses by about 10 % or
  less, with two exceptions. The bend moves travel and stress along the bar by about 12 %,
  and a bolt group 8 mm off centre raises the stress under the couple by about a quarter.
- **Three idealisations matter more.** First, where the mount point sits in front of the
  sheet, which depends on the unknown tube size: 10 to 17.5 mm raises the travel under the
  down load by a quarter to more than a half and the stress by 45 to 80 % in B, and about
  half as much in C. Second, how the ends are held along the bar: holding both instead of
  one cuts the front-to-back travel to about a third and the stress to about half. Third,
  the diameter held rigid under each bolt, which moves the travel under the couple by up
  to a half.
- **On springs the mounts set the travel, not the bar.** With 200 to 2,000 N/mm the
  bracket moves 5 to 40 times further under the down load than on rigid supports, while
  the station stresses barely change. Those stiffness bounds have no source.
- **The governing station is the edge of the pad,** where the outline of this concept has
  a corner as the arms start to taper. That value belongs to this outline. A rounded
  outline is not studied.

## Departures and repairs

- **Spring cards.** The first pass stopped on the spring-supported runs: CalculiX 2.24
  reads a spring constant without a decimal point as another line of degrees of freedom.
  Fixed in `c17f6eeb`, which changes only decks with springs.
- **First pass interrupted.** The host ran short of memory with four runs at once, at 53 of
  71 runs and before any 2 mm run. Every run was then repeated from `c17f6eeb`, two at a
  time. Nothing of the first pass is used.
- **Force balance of the runs on springs.** At a sprung mount CalculiX prints the force in
  the spring, and the run script added the spring reaction to it. The `equilibrium`
  entries of those six runs in `results/runs.json` therefore count the springs twice.
  The summary rebuilds their balance from the applied load, the spring reactions and the
  moments held at the bracket. The solver output is not affected.
- **Beam check.** The plan asked for the bending stress at the middle of an arm from beam
  theory. Beam theory gives one stress for a whole folded edge; the model shows the stress
  falling from the fold to the free edge in every variant. The page reports both ends next
  to the beam value. It also sums the model's stresses over the section: a rough sum puts
  them within about 7 % of the bending moment of statics. What causes the fall is not
  separated.

## Not done

- The second model with solid elements named in the plan.
- Welds, bolts, tubes and contact; buckling of the edges in compression; fatigue.
- A rounded outline at the edge of the pad, and any section other than these five.
- Registration of the load sources in `catalog/sources/`.

## Files

| File | What it does |
|---|---|
| [plan.json](plan.json) | variants, ranges, criteria and limits, frozen first |
| [loads_v2.py](loads_v2.py), [loads-v2.json](loads-v2.json) | the second load case and its generator |
| [shellfe.py](shellfe.py) | writes the decks, runs CalculiX, reads the results |
| [benchmarks.py](benchmarks.py) | the two checks against closed forms |
| [carrier_model.py](carrier_model.py) | geometry, mesh and one run |
| [run_study.py](run_study.py) | runs the plan and collects numbers and hashes |
| [summarise.py](summarise.py) | writes `results/summary.json` and RESULTS.md, and checks them |
| [results/](results/) | collected runs, benchmark figures and the summary |
| [RESULTS.md](RESULTS.md) | the tables |

Tools: CalculiX 2.24, Gmsh 5.0.0, Python 3.12 with NumPy. Earlier carrier evidence keeps
its own pinned versions. Solver output and stress fields stay outside Git; their hashes are
in `results/`.

## Run it again

```bash
python benchmarks.py --work WORK/bench --output WORK/benchmarks.json --sizes 8 4 2
python run_study.py --plan plan.json --work WORK --output WORK/results.json --workers 2
python summarise.py --work WORK      # writes results/ and RESULTS.md
python summarise.py --check          # rebuilds summary and page from results/ and compares
```

A 2 mm run takes between about 3 and 8 minutes on one thread and several gigabytes of
memory. `--check` needs no solver and no extra package.
