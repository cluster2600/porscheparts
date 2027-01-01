# Quarter-window aperture check

The intake variant cuts the exterior surface under the recessed panels. The source window outlines are the projected curves in [quarter.py](../993-turbo-intake-20261230/quarter.py). Their placement comes from the earlier [image study](../993-turbo-intake-20261230/intake.md). Dimensions below describe this digital model. The glass flange, seals, panel thickness and strength still need vehicle measurements.

The counts below describe the window-cut stage. The GT Flat Fan then receives [49 grille openings](grille_cut.md). The final shell has 170,885 points and 337,643 triangles. Verification replays the two operations in sequence.

## Where the geometry changes

The original GT body has 170,980 points and 341,956 triangles. The cut follows the rounded belt, B-pillar and roof contours at a 6 mm inward offset. The modelled rubber extends from −7 mm to +14 mm on the same projected scale. Each shared edge that crosses the outline gets one intersection, found by bisection on the donor triangle edge. The new points interpolate the donor normals and colours. The algorithm preserves winding, maps split faces back to their parent panel and drops unused points.

* 167,768 original points keep their positions, normals and colours. The 662 new rim points lie on original edges. The two simple closed loops have 333 and 329 edges. Edge midpoints have projected offsets from 6.00 to 7.27 mm, within the rubber surround.
* 335,198 original triangles remain intact after index compaction. The cut removes 6,096 triangles entirely and trims 662 intersected triangles into 1,000 smaller ones. The resulting shell has 168,430 points, 336,198 triangles, consistent winding and Euler characteristic zero. Its two apertures have no caps.
* All five original panel subsets retain their memberships after face reindexing. The roof, spoiler, rear quarters, front wings and bonnet retain 16,109, 12,522, 21,365, 24,313 and 18,522 faces respectively.
* Each beltline moulding ends at X −1,691 mm by interpolating its final seven-point ring along the original strip. The remaining coachlines contain 7,448 points and 14,728 triangles. Door shutlines retain their original geometry.

A frame-zero triangle check with the legacy intake geometry gives 7.90 mm minimum glass-to-shell distance, 1.58 mm bright trim-to-shell distance and 3.18 mm coachline-to-rubber distance. The rubber intersects the shell and quarter backings at the seating bands. Neither seal compression nor physical fit can be inferred from this overlap. Separate installation checks cover the bridge and modified ducts.

## Local replay

Run `../../.venv-check/bin/python -B quarter_cut.py GTFlatFan.usdc` from this folder. For an intact input the test cuts the stage in memory. For an already cut input it checks the stage directly. Both paths flatten and reopen an anonymous stage. No package is overwritten.

The verifier reconstructs both meshes from the intact GT Sleeper (`GTSleeper.usdc`) and checks the points, normals, colours, extents, face indices, triangle counts and panel subset indices element by element. A separate topology check counts edge uses and connected boundary loops, checks rim offsets and requires one closed loop per side. The reference GT and standard builds keep their original shell comparison.
