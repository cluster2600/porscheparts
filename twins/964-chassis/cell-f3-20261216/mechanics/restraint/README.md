# How much does axial end restraint change the divider result?

**Keeping the same perimeter supports, the divider increases calculated
rigidity by 24.17% at a reference spring stiffness and 4.56% at ten times
that stiffness.** The bulkhead response therefore needs to be characterised
before using this comparison to select a partition.

The [finite tunnel](../finite/README.md) supplies the two aperture models,
elastic surrogate, grids and end rotations. Only axial restraint changes.
Both transverse end profiles remain rigid in their own planes. The lid
still shares nodes with the webs outside the opening. This idealisation
provides no measured fixture, joint, chassis stiffness, fit or strength data.

## Equivalent rigidity at 18 mm maximum grid interval

Entries are rear reaction torque times 1.369 m divided by 0.001 rad, in
N·m². The main comparison adds springs on the divider edge. The last
column removes those extra springs so both designs have the same total
axial spring stiffness and distribution on the outside contour.

| Spring factor | Opening | With divider | Gain | Gain with equal perimeter supports |
|---:|---:|---:|---:|---:|
| 0.0001 | 376,276 | 573,304 | 52.36% | — |
| 0.1 | 395,667 | 582,912 | 47.32% | — |
| 1 | 520,786 | 649,738 | 24.76% | 24.17% |
| 10 | 785,203 | 824,734 | 5.03% | 4.56% |
| 100 | 879,283 | 900,868 | 2.45% | — |
| 10,000 | 892,892 | 912,593 | 2.21% | — |
| 1,000,000 | 893,036 | 912,718 | 2.20% | — |

Each end receives independent linear SPRING2 elements acting in global X
against fixed nodes. The 100 mm drawing offset has no stiffness effect.
Unit factor gives Et/L = 131.804 N/mm² per mm of contour for the 3 mm
surrogate. Quadratic edge weights of 1/6, 4/6, 1/6 split each edge length
among its nodes. Contributions sum at corners and T intersections.
Supported length per end is 1,182 mm, or 1,509 mm with divider springs.

## Checks and limitations

* 42 main cases, six equal-perimeter cases and two controls ran locally
  in the pinned offline CalculiX 2.21 CPU image. At 35, 24 and 18 mm,
  rigidity increases monotonically with restraint. The main cases
  change by at most 0.65% from 24 to 18 mm. The soft and stiff ends
  differ from the free and locked references by up to 0.006% and 0.041%
  respectively. The stiff-end discrepancy increases with refinement.
  Treat the two formulations as distinct end conditions.
* A 3 N load across two springs in series gives 0.030 mm travel and
  −3 N support force. An exploratory prescribed-travel version failed
  equilibrium in the local solver and was excluded. All retained tunnel
  runs use zero prescribed axial displacement only at the ground nodes.
* Sum axial reactions at fixed anchors only. Count transverse reactions
  only at the shell ends and check each transverse displacement against
  the prescribed rotation. Compare half the rear torque times rotation
  with shell ELSE plus the sum of squared axial anchor forces divided by
  twice their individual stiffnesses. A separate spring ELSE print for
  the 35 mm unit case confirms 37.52693 N·mm. The largest relative work,
  torque or force residual is 2.69 × 10⁻⁷. Force is normalised by rear
  torque divided by 163.5 mm. Local shell-node axial output can differ
  from spring extension, so this study uses global response only.

## Reproduce from the repository root

Use a fresh scratch path and the local image identified in [result.json](result.json).
Append `--replay` after the scratch path to check existing decks, logs
and raw results without starting Docker.

```sh
m=twins/964-chassis/cell-f3-20261216/mechanics/restraint
python3 -B "$m/restraint.py" work/964-f3/next/restraint/reproduction > /tmp/f3-restraint.json
python3 -B -m unittest discover -s tests -p test_964_f3_restraint.py
```
