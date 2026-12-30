# Steel concept study of the Turbo carrier — 30 December 2026

> [!CAUTION]
> Concept study only. No specimen of 993 115 021 53 has been measured or scanned, D01 to
> D09 stay open, and the part stays `safety_critical` and `concept`. The interfaces are the
> assumptions and photo estimates of
> [the corrected inputs](../web-geometry-20261223/README.md), used as
> [decision 0026](../../../../docs/decisions/0026-engine-carrier-photo-estimates-in-concept-studies.md)
> allows. Nothing here supports fit, strength, fatigue life or manufacture.

**State: plan frozen, no production run yet.** This commit holds the plan, the model and
its checks against closed forms. Results follow in later commits and cannot change
[plan.json](plan.json).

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
  point is held in translation and free to rotate, or sits on springs.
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

## Files

| File | What it does |
|---|---|
| [plan.json](plan.json) | variants, ranges, criteria and limits |
| [shellfe.py](shellfe.py) | writes the decks, runs CalculiX, reads the results |
| [benchmarks.py](benchmarks.py) | the two checks against closed forms |
| [carrier_model.py](carrier_model.py) | geometry, mesh and one run |
| [run_study.py](run_study.py) | runs the plan and collects numbers and hashes |

Tools: CalculiX 2.24, Gmsh 5.0.0, Python 3.12. Earlier carrier evidence keeps its own
pinned versions. Solver output stays outside Git.
