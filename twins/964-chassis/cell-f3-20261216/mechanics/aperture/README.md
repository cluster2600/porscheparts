# C2 shifter aperture at X = 980 mm

**Keep a separate shear path under review.** The two lid strips leave the
section open even if each attaches perfectly to its web. Across the same
267 mm outside height, the lips add only 5.4–8.5% to the torsional rigidity
of an ideal uniform U. A continuous lid across that space would cut straight
through the shifter tower.

![Tunnel profiles at the C2 aperture, including the tower envelope](sections.svg)

## What was measured in the model

Intersecting the reopened USD cover triangles with X = 980 mm gives edges
at Y = −165, −133, 133 and 165 mm. The 266 mm opening leaves a 32 mm strip
on each side. At Y = 0 the opening extends from X = 860 to 1,100 mm.
These are [F3 design dimensions](inputs.json). No donor measurement,
exact model year or gearbox is established by this check.

## What the calculation compares

Each transverse profile is extended as a **uniform prism** under pure twist
with free axial warping. All have a 330 mm outer width, separate bottom wall
and ideal 3 mm thickness. The isotropic shear modulus is 23,133.28 MPa.
The 26 mm web and 18 mm lid envelopes in CAD define space only.

| Tunnel profile | Height (mm) | Ideal material area (mm²) | Section GJ (N·m²) |
|---|---:|---:|---:|
| Bare U to the base of the lid | 249 | 2,466 | 169.8–172.2 |
| U extended to the lid top, no lips | 267 | 2,574 | 177.2–179.8 |
| Two perfectly attached lips at the aperture | 267 | 2,748 | 189.5–192.2 |
| Two closed web boxes below the lid | 249 | 4,062 | 33,584–33,639 |
| C2 lower box with upper walls | 249 | 3,438 | 331,498–331,803 |
| Uninterrupted lid, reference only | 267 | 3,546 | 1,757,661–1,758,749 |

**The F3 opening is only 240 mm long.** Its ends, corner radii and
surrounding panels can restrain warping and divert shear. These results cannot
quantify the effect of that local opening on a finite tunnel or the car.
The [finite-length comparison](../finite/README.md) includes both ends of
the opening. Joint stiffness and the surrounding cell remain unknown.

## Side boxes as a candidate

Close a separate 26 × 249 mm box within each side web envelope, joined by
the bottom wall. No shear credit is taken for the lid. The inner walls lie
at |Y| = 139 mm. In the nominal transverse projection the tower clears each
inner wall by 14 mm, the C4 guide envelope separately clears by 31 mm and
the mandrel clears by 3 mm. The lid must still come off before lifting the
mandrel. The 32 mm lips leave 8 mm to the C2 tower on each side at this cut.

These boxes increase ideal material area by 48% over the lip case and reach
only 1.91% of the continuous box GJ. Their spatial compatibility is limited
to those nominal envelopes. End attachment, tolerance, movement, closed-core
tooling, laminate integrity and actual fit remain unverified.

## C2 lower box as a candidate

A horizontal partition between Z = 294 and 297 mm closes the lower 100 mm
of the 330 mm wide tunnel. Both outer walls continue to Z = 446 mm. The
removable lid carries no shear in this case. The top of the partition sits
17 mm below the rod envelope and 43 mm below the tower envelope. The model
retains 18.85–18.88% of the uninterrupted reference GJ with 25% more ideal
material area than the lip case.

**The partition intersects both the C4 tube and the current tooling mandrel**
at X = 980 mm on Y = 0. The [C2 installation experiment](../lower/README.md)
replaces that mandrel with two sequential gauges. The [clearance variant](../lap/README.md)
explores free gaps along the joint. Neither establishes load transfer. The
partition is absent from the baseline CAD assembly and USD scene.

## How to check the numbers

[aperture.py](aperture.py) solves the warping and stress-potential problems on
the same linear triangle grid. The normalised stress potential vanishes on
the open perimeter. Each enclosed hole has its own constant and adds twice
its area to that unknown's load, following the
[variational treatment of holes](https://www.engineeringmechanics.cz/pdf/22_1_003.pdf).
The open cases use 0.25 mm spacing, the closed cases 0.5 mm. The intervals
represent numerical bounds for those idealisations in floating point.
No allowance for model uncertainty is included.

The [result](result.json) retains residual, net shear, work and energy-gap
checks, each limited to 10⁻⁸. One correction using element displacement
differences reduces cancellation in the open profiles. The closed box
reproduces the preceding calculation. A separate 36 × 3 mm strip brackets
the [rectangular series, equations 9–10](https://www.ijee.ie/articles/Vol28-1/20_ijee2530ns.pdf#page=3)
at 306.98328 mm⁴. Mesh refinement tightens both bounds for the bare U and
the lipped section. The side boxes also exceed the analytical trial bound
from two independent distance-to-wall stress fields.

Replay from this directory using NumPy and SciPy. The script reads only
the local inputs and writes JSON to standard output. To check the inputs,
use [display.py](../../display.py) with the retained USD and run
`python3 extract.py /path/to/data.json`. The buffer digest includes serialization
order. Compare the extracted dimensions separately if the order changes.
Run `python3 figure.py` to emit the SVG.

```sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
(ulimit -t 30 && python3 -I -B aperture.py)
```
