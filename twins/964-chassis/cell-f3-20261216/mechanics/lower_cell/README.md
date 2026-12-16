# F3 lower cell under twist

**Resolve the load transfer through the walls and the sill ends first.**
Adding an ideal partition under the shifter raises the calculated response
by 14.45% when the ends can warp axially and 0.066% when the grips block
axial movement. The partition adds 7.21% to the shell area here. The
[isolated tunnel](../finite/README.md) gave 52.4% and 2.2% under different
grip conditions. Applying those gains directly to the floor would be misleading.

![Rotation at four stations on the tunnel crown](transfer.svg)

The upper web edges act as two displacement gauges, 327 mm apart. At a
given X, take UZ at positive Y minus UZ at negative Y, divide by 327 mm
and then divide by imposed rotation. The chart shows four samples joined by
straight lines. Its two percentages are rear minus front. Both ends of the
tunnel can rotate together even if the tunnel barely twists. The bottom
gauges use the same definition. These values measure local chord rotation
and cannot tell us how much torque any one panel carries.

## 21 offline CalculiX runs

Each entry is rear reaction torque × 1.369 m / imposed rotation in N·m².
Only compare like fixtures. The lower cell has a continuous floor, two
box sills and a central tunnel. Both walls flex unless omitted.

| Walls and lid | Grid limit (mm) | Axial grips | Without divider | With divider | Gain |
|---|---:|---|---:|---:|---:|
| Ported, C2 opening | 30 | Free | 1,160,086 | 1,327,694 | 14.45% |
| Ported, C2 opening | 30 | Fixed | 8,191,914 | 8,197,328 | 0.066% |
| Ported, C2 opening | 38 | Free | 1,167,202 | 1,332,512 | 14.16% |
| Solid, C2 opening | 38 | Free | 1,167,604 | 1,334,670 | 14.31% |
| No walls, C2 opening | 38 | Free | 793,315 | 793,411 | 0.012% |
| Ported, no lid | 38 | Free | 793,051 | 1,097,934 | 38.44% |
| Ported, closed lid | 38 | Free | 2,282,023 | 2,298,088 | 0.70% |

The closed lid overlaps the shifter. The solid rear wall blocks the rod
and services. Both are numerical controls. Gains below the observed grid
sensitivity should be treated as unresolved. The free and fixed cases
illustrate fixture dependence and provide no bound on vehicle stiffness.
Read the [combined connection trials](../coupled/README.md) before deciding
which edge to characterise.

## Mapping the assumed C2 geometry

The [input audit and results](result.json) pin the [F3 assumptions](../../parameters.json),
STEP, interface record and [reference solver](../finite/solve.py). The audit
allows only integrated response comparisons on assumed surfaces. All panels
use 3 mm isotropic S8R shells, G = 23,133.28 MPa and ν = 0.30. Shared edges
use the same corner and midside nodes. No calibrated laminate, compliance
at a joint, failure law, contact or prestress is included in this baseline.

* X = 449–1818 mm. The floor is one plane at Z = 198.5, aligned to the
  ideal tunnel bottom, 1.5 mm above the CAD floor top. It spans Y ±632
  including the tunnel, with no second layer beneath it. Sills are uniform
  152 × 212 mm boxes on their midlines, extending to |Y| = 784. The raised
  ends, pillars, roof, footwells, seat supports and ramps are absent.
* The 327 × 264 mm tunnel has an optional lid and a 240 × 266 mm square-cornered
  opening starting at X = 860. The optional divider spans the full distance
  between web midlines at Z = 295.5. Its edges meet the webs and walls
  wherever material is present. This ideal connection is absent from the
  [clearance trial](../lap/README.md), whose floating panel gets no credit.
* Front and rear walls stand at X = 449 and 1818 up to Z = 735 and 760.
  A rear 72 × 81 mm rectangular slot at Y = 0 extends from Z = 295.5 to
  376.5, cutting 3.5 mm below and 5.5 mm above the round rod opening.
  A 76 × 36 mm slot centred at each Y = ±245 and Z = 252 combines two
  service holes. Sharp corners and merged holes preclude local stress claims.
* Both sill end contours, including shared wall edges below Z = 376.5,
  receive prescribed transverse translations. Front UY and UZ are zero.
  At the rear, UY = −θ(Z − 330.5), UZ = θY, θ = 0.001 rad.
  Free cases fix UX at (449, −784, 164.5) only. Fixed cases set UX = 0 on
  both grip contours. No rotations are prescribed. Upper wall edges are free.

## Checks and replay

The 52, 38 and 30 mm meshes preserve the panel areas. From 38 to 30 mm the
four principal responses change by at most 0.61%. This checks integrated
response only. Reversing and halving the prescribed twist reverses and
halves torque and quarters strain energy. Half the torque times the twist
matches total strain energy. End torques and resultant loads balance.
The largest relative residual is below 4.3 × 10⁻⁷, using a 784 mm force
normalisation arm. The [tests](../../../../../tests/test_964_f3_lower_cell.py)
regenerate all decks offline and check the junctions.

Use the [local CPU image](../finite/README.md#reproduction) and a fresh
output path. Raw solver results stay private. Replay checks the input
bytes, logs and numerical output. Compare the whole report including raw
file digests against the retained record separately.

```sh
B=twins/964-chassis/cell-f3-20261216/mechanics/lower_cell
R=work/964-f3-replay/cell
mkdir -p "$(dirname "$R")"
python3 -I -B "$B/cell.py" "$R" > "$R.json"
python3 -I -B "$B/cell.py" "$R" --replay | cmp - "$R.json"
python3 -I -B "$B/figure.py" | cmp - "$B/transfer.svg"
python3 -I -B -m unittest discover -s tests -p test_964_f3_lower_cell.py
```
