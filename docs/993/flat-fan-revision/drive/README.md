# 993 Turbo | Low jackshaft and vertical cartridge

**A smaller right-angle drive clears the provisional case and tunnel.**
The original donor [fails across its lift range](../../flat-fan-installed/geometry/README.md).
The replacement is a packaging hypothesis. The [interface contract](../../../../twins/993-installed-cooling-f1/interface-contract.json)
still lacks measured axes, mounts, ratio and stack. No hole pattern,
gear teeth, bearing specification or belt selection follows from this trial.

## Design and load path

Use the prior split shroud frame in mm. The case top at Z −2 and the
centre of the shroud tunnel near Z 36 leave a narrow corridor. A Ø14
jackshaft along Y at Z 17 runs through a Ø31 sleeve. Its carrier
combines a bevel chamber, a base pad, a second foot and a vertical
bearing tower. The two feet approach the assumed case with a 0.5 mm
display gap. Belt loads and bevel reactions belong on measured case
bosses. The shroud and its pressure seals carry no drive load.

1. Crank stub at Z −100, Y toward −265, then an open belt at Y −250.
   The two smooth effective radii are 37.5 and 40. The pitch path uses
   the unequal-radius common tangents. Its calculated length is 477.53 mm.
2. Driven pulley, jackshaft, input bearing stations at Y −213 and −40,
   then equal 45° bevel pitch envelopes intersecting at the shaft axes.
   Pitch flanks are inset for viewing. In the chosen signed convention,
   positive Y input gives positive Z output. Check actual crank and blade
   handedness before assigning a rotation.
3. Ø18 spindle, bearing stations at Z 52 and 214, lower shoulder,
   seven-spoke web and top retainer. The web outer land stops at R86,
   inside the rotating drum. Spindle top is Z 287.

[Editable PicoGK](Program.cs) creates 16 independent 0.5 mm voxel study
solids. Small offsets separate intended interfaces in the drawing.
The crank adaptor, tensioning, pulley retention, hub joints, bearing
seats, axial stops, seals, gear geometry, lubrication, split housing,
thread lock, service access, balancing and support fasteners remain open.
No torque can be transferred through the separated envelopes as drawn.

## Checks

[Mesh receipt](results.json) records readback, volume and hashes after
removing collapsed facets. FCL found no boundary crossings in 120 drive
pairs or 752 pairs with 47 retained meshes of the original USDC scene.
These exclude the old drive and unsupported upper joint. The [check](check.py)
also tests nesting between drive parts and drive points inside the case,
shell, rotor and stator. Closest static surface distances in mm are
3.445 to the review shroud, 0.500 to the case, 20.000 to the stator and
0.296 to the rotor drum. For any relative angle, the drum triangle
vertices projected along each face's radial centroid direction bound
the minimum radius of that whole face. Subtracting the largest web
vertex radius leaves at least 0.289 mm for all relative angles.
These distances describe unregistered meshes. No hot, flexible or
running clearances have been established.

[Power and reactions](loads.json) reuse the earlier [split thermal
network](../../flat-fan-installed/thermal/README.md) with its assumed bay,
fin and leakage terms. This isolates gearing from the new CFD. The
[screen](loads.py) tries five ratios across 15 duty and ambient points.
Reserve 5,947 W of crank power for the fan drive and 15 kW combined,
with illustrative 97% efficiency each for the belt and gearbox. At
0.96875 the drive requires up to 6,229 W. The fastest trial within
both budgets is 0.9375. It peaks at 5,306 W fan shaft and 5,640 W
crank input. Maximum combined demand is 14,280 W. The engine drive
would need at least 89.23% overall efficiency under those assumptions.

At 6,500 crank rpm and 20 °C, the trial gives 6,094 fan rpm and
8.32 N m at the wheel. A nominal 200 N mean belt tension and the torque
difference imply 307 and 93 N in the spans, ignoring centrifugal effects.
At a 12 mm mean pitch radius the ideal mesh tangential force is 693 N.
The assumed 20° pressure angle gives two separating components of 178 N
each. The lower spindle bearing and the pinion-side jackshaft bearing
locate thrust. The other two float. The solver checks force and bending
moment balance about the locating bearings and independently checks shaft
torques. Losses are lumped upstream of the ideal tooth contact. The
reactions omit fan thrust, mass, imbalance, shock and preload. They
cannot establish bearing life, shaft strength, fatigue or allowable rpm.

## CPU replay

From the repository root use the [geometry environment](../../flat-fan-installed/geometry/README.md)
with python-fcl 0.7.0.11. Set SCENE to the hash-checked original private
bay.usdc. Use a new private output directory and leave assertions on.

```sh
set -eu
D=docs/993/flat-fan-revision/drive
O=$(mktemp -d)
mkdir "$O/build"
cp "$D/Program.cs" docs/993/flat-fan-shroud/Shroud.csproj "$O/build/"
dotnet build "$O/build/Shroud.csproj" -c Release
dotnet "$O/build/bin/Release/net9.0/Shroud.dll" "$O/raw"
python3 "$D/check.py" "$O/raw" "$SCENE" "$O/final" > "$O/results.json"
diff -u "$D/results.json" "$O/results.json"
python3 "$D/loads.py" > "$O/loads.json"
diff -u "$D/loads.json" "$O/loads.json"
```
