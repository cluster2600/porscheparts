# 300 mm fan installation on the 993 Turbo M64/60

**Reject these original placements.** The first three [shells](../README.md) intersect the
available intake model and the donor drive under the assumptions below.
Changing the two centre outlets leaves both conflicts in place. This check
cannot establish dimensions on a production engine.

## What interferes

Coordinates use mm, X across banks, Y along the crank, Z up and the centre of
the shell base at the origin. All six measured interface fields in the
[contract](../../../../twins/993-installed-cooling-f1/interface-contract.json)
remain null. The following are separate hypotheses in this common frame.

* **Intake.** Turn the [PET 107-20 concept](../../../../parts/993-ca-turbo-intake-manifold-pet-0001/source/picogk.json)
  90° about Z. Assume its head mating face coincides with the shell base.
  The runner centres at X ±215 and Y 0, ±118 miss the dry wells at X ±292
  and Y 0, ±120 by 77.0 mm at centre and 77.03 mm at the ends. A bare Ø46
  tube has only 3 mm of radial freedom inside a Ø52 well. Its axis falls
  inside the **cooling outlet**. Moving each well inward would obstruct the
  outlet. Recover the real port positions and inclinations first, then route
  the air around the induction hardware.
* **Drive.** Keep the conditional 935 scan scale and its original vertical
  axis. Yaw −137.54° aims the mean of vertices beyond 320 mm radius toward
  −Y. This selects a repeatable end reference without claiming a pulley
  centre. At wheel height the 935 clamp midpoint (10.8 mm above the
  shoulder) coincides with the new drum midpoint (92 mm above the seat).
  At tunnel height the same distal reference lies at Z 0. It sits 120.18 mm
  below the donor shoulder. The two placements cannot coincide.
* **Hub and bearings.** The 42 donor joint solids exclude the old wheel.
  Their maximum reach of 57.55 mm leaves 28.75 mm to the new rotor drum's
  inner radius. A centred straight insertion through the circular base
  opening would also need 1.55 mm more radius. Neither number describes a
  running clearance. A new rotating web, drive ratio, coupling, retention,
  bearing seats, preload and lubrication require shaft and load data.
  Route belt and wheel loads through a case-mounted carrier. Reserve separate
  case bosses for shell pressure and vibration. Hole coordinates, thread
  sizes, axial stack, carrier reactions and service access are unresolved.
* **Seals.** Shift the six [F1 study](../../../../twins/993-installed-cooling-f1/study-r2d.json)
  bank envelopes by (0, −120, −20). Their tops end 8 mm below the base.
  The nominal Ø104 envelopes are 2 mm inside a round outlet radially and
  6 mm inside each oval at its long axis. There is no sealing land on those
  placeholders. Obtain bank stagger, actual fin and head outlines, tinware,
  perimeter sealing lines and relative motion before defining skirts and
  compression. The generic engine scaffold supplies no registered head datum.

## Obstruction tests

| Shell | Shoulder Z at wheel | End above tunnel | Intake hits | Drive at wheel | Drive at tunnel |
|---|---:|---:|---:|---:|---:|
| Low | 255.2 | 135.02 | 833 | 240 | 376 |
| Tall | 303.2 | 183.02 | 721 | 248 | 373 |
| Low with oval centres | 255.2 | 135.02 | 801 | 240 | 376 |

[Results](results.json) count vertices inside the full checked 1 mm shell
by both VTK enclosed-point classification and signed distance below −1 mm.
Intake uses all 44,956 vertices of the published PicoGK mesh. Drive uses
every 50th observed vertex, 25,137 per placement. Counts reject the specific
placements. They cannot measure interference volume, rank the shells or
exclude other collisions. No measured installation, hot sweep or load test
has passed.

## Private replay

From the repository root, set COMPONENTS to the private 935 PicoGK
component study with input, corrected and checks directories. SHROUDS holds
low-1, tall-1 and oval-1 with checked STL files and the low review GLB.
Use Python with NumPy 2.2.6, VTK 9.7.1, trimesh 5.1.0, SciPy 1.17.1 and
Matplotlib 3.10.8. Keep the 53-object GLB and the two cut views private.
The scene shows the low wheel-height trial in metres. The plots separate
intake and drive for legibility, cutting 0.2 mm away from symmetry planes.

```sh
set -eu
D=docs/993/flat-fan-shroud/installation
RUN="$(mktemp -d)/review"
python3 "$D/fit.py" "$COMPONENTS" "$SHROUDS" "$RUN"
python3 "$D/sections.py" "$RUN"
diff -u "$D/results.json" "$RUN/installation.json"
```

## Split and tuned outlet revisions

The [new test](clearance.py) lowers the drive 10 mm from the tunnel trial,
leaves the 42 upper parts at wheel height and substitutes six straight Ø46
reservations at X ±215 and Y −118, 0, 118 for the incompatible intake.
**The transmission remains disconnected.** The shoulder datums differ by
145.02 mm. Between the highest scan point and the lowest upper hardware
there is 101.44 mm of empty axial space. Neither value specifies a shaft
length. The rotor still needs a web, the carrier needs support and the
actual induction layout remains unresolved.

[Clearance results](clearance.json) use libigl 2.6.3 signed pseudonormal
distances from all 1,256,836 observed drive vertices and 578,083 upper
vertices to each checked shell. A conservative bound for each drive
triangle subtracts its longest edge from the largest of its three signed
vertex distances. This assumes a consistently oriented closed shell.
The six radial gaps use distances to all shell triangles projected onto
the XY plane, so the straight reservations cover the full height.
Scan gaps, calibration, component tolerances, thermal growth, shaft
motion and engine integration remain outside this static comparison.

Both revisions give the same minimum drive vertex gaps of 1.897 mm
at 1 mm pitch and 1.903 mm at 1.5 mm pitch. The respective whole-triangle
bounds are 0.594 and 0.610 mm. All six tubes have at least 2.97 mm
radial clearance across these four static shells.

Run with the same environment as above plus libigl. SHROUDS must also
contain split-1, split-1.5, tuned-1 and tuned-1.5 with their readback
receipts and the split-1 display GLB. Only split-1 appears in the private
52-object GLB and sections. The tubes there are cropped for display.

```sh
python3 "$D/clearance.py" "$COMPONENTS" "$SHROUDS" "$RUN/disconnected"
diff -u "$D/clearance.json" "$RUN/disconnected/clearance.json"
```
