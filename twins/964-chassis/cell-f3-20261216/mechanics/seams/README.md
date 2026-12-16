# How much does edge flexibility change the F3 tunnel response?

**Prioritise the lid connection when measuring the two load paths.**
In the [ideal tunnel with the C2 opening](../finite/README.md), softening
the lid edges alone has the larger effect under both end conditions.
The divider edges still matter. With axial warping free, the combined loss
exceeds the sum of the two separate losses by 19.7 percentage points.
Treating the two effects independently would understate that loss.

## Integrated response

The table reports reaction torque × length / rotation in N·m² on the
15 mm grid. Each percentage compares with the first row under the same
restraint. Each ratio multiplies both E and G of the specified edge strips.

| Lid ratio | Divider ratio | Free axial warping | Axially locked ends |
|---:|---:|---:|---:|
| 1 | 1 | 571,754 | 912,084 |
| 0.01 | 1 | 341,254 (−40.31%) | 681,200 (−25.31%) |
| 1 | 0.01 | 401,515 (−29.77%) | 897,573 (−1.59%) |
| 0.01 | 0.01 | 58,307 (−89.80%) | 638,496 (−30.00%) |

Even with both edges softened, both sheets remain attached to the end
contours. Axial locking can conceal the sensitivity to the divider.
Prefer measuring relative displacements across each connection and axial
displacements at the ends alongside torque and twist. Torque alone leaves
the source of compliance ambiguous.

## Assumptions and limits

The mesh retains all [finite study](../finite/README.md) nodes and S8R
connectivity for a given pitch. The 1,369 mm long tunnel has a 240 × 266 mm
lid opening and a full-width divider. For each sheet, two bands span
133 ≤ |Y| ≤ 163.5 mm along its entire length. Each band width of 30.5 mm
follows the aperture edge to the web midsurface. The lid is at Z = 462.5 mm
and the divider at Z = 295.5 mm. The 3 mm isotropic parent shell uses
G = 23,133.28 MPa and ν = 0.30. Scaling E at fixed ν also changes bending
and membrane stiffness. These arbitrary positive ratios probe sensitivity
to edge compliance. They supply no adhesive law, measured joint stiffness,
gap, fastener slip, debonding or detached limit.

Both end profiles retain their transverse shape. Twist the rear by
0.001 rad relative to the front. Either fix axial movement at one front
corner only or fix it at all nodes on both ends. The two fixtures do not
bound the response of a real bulkhead. The [CAD clearance trial](../lap/README.md)
uses a narrower floating panel and separate rails. None of these values
apply to that assembly. The divider also conflicts with the C4 reservation.
No fit, strength, manufacturing or vehicle stiffness conclusion follows.

## Numerical checks

[Results](result.json) cover 23 offline CalculiX 2.21 solves. Both restraints
use four combinations at 24 and 15 mm maximum pitch, with two and three
elements across each band respectively. The largest absolute change in
integrated response was 1.12%, for soft divider bands with free warping.
The six additional 24 mm cases at a ratio of 0.1 all fall between the
corresponding soft and stiff responses. The uniform 24 mm cases recover
the original finite study values. Local stress convergence was not assessed.

One separate free-warping control closes the opening and omits the divider.
With the two lid bands at 0.1 modulus, thin-wall shear compliance gives
4(327 × 264)² × 3G / (1182 − 61 + 61/0.1) in N·mm². This predicts
1,195,156 N·m² against 1,195,389 from the solver (+0.0195%).
The maximum relative residual for work, torque balance or resultant force
was 3.188 × 10⁻⁷ across all solves, below the 10⁻⁵ limit.

## Reproduce from the repository root

Use the pinned local ARM64 image and [solver settings](../finite/README.md#reproduction).
Choose a fresh scratch directory. The replay reads the raw input and DAT
files, verifies the decks and recomputes the report without Docker.
The [offline tests](../../../../../tests/test_964_f3_seams.py) require
only Python and the checked-in files.

```sh
F=twins/964-chassis/cell-f3-20261216/mechanics/seams
R=work/964-f3-replay/seams
mkdir -p "$(dirname "$R")"
python3 -I -B "$F/solve.py" "$R" > "$R.json"
python3 -I -B "$F/solve.py" "$R" --replay | cmp - "$R.json"
python3 -I -B -m unittest discover -s tests -p 'test_964_f3_seams.py'
```
