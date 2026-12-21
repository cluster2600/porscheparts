# 993 Turbo M64/60 | Engine bay packaging

**Reject the lowered donor drive in this mock-up.** It clears the split
shroud but intersects the assumed case. The horizontal cooler needs a
raised lid or a different location under the shared-height hypothesis.
All six [installation interfaces](../../../../twins/993-installed-cooling-f1/interface-contract.json)
lack measurements. The [engine register](../../../../twins/m64-engine-system/README.md)
also lacks an admitted crank datum and cylinder spacing. This trial can
reveal inconsistent assumptions. It cannot determine a production fit.

![Engine, split fan, cooler and transverse section](packaging.png)

## Geometry and interfaces

Use the [split shroud](../../flat-fan-shroud/README.md) bottom plane as
Z 0, X across the banks, Y along the crank and mm for construction. The
private [previous assembly](../../flat-fan-shroud/installation/README.md)
supplies the fan, shroud, 42 unsupported upper components and open drive
scan. Replace its six display cylinders with straight Ø46/40 tubes.
Keep the unsupported 101.44 mm gap and absent rotor web visible. A real
shaft, bearing carrier, belt and alternator must load measured case bosses.
The shell needs separate pressure and vibration supports, seals and
measured head lands. Cooler, ducts and wing loads need supported mounts
and flexible couplers. All fastener patterns, preload, seal compression,
drive ratio and allowable motions remain unknown.

[Editable PicoGK source](Program.cs) defines external obstructions only.
The following envelopes are explicit study assumptions, symmetric about
the centreline. Y positions follow the shroud trial. No bank stagger,
vehicle coordinates, internal bore or production fan ratio can be inferred.

| Envelope | Assumed shape in mm |
|---|---|
| Six barrels | Horizontal X, absolute X 112–202, Y −120/0/120, Z −66. R53 obstruction with nine R58 fins, pitch 10, thickness 4. |
| Six heads | Absolute X 202–298. Rounded 90 × 90 block, twelve 116 × 116 fins of 4 on 8 pitch. |
| Baffles | Eight 4 thick divider plates from Z −124 to 0 at Y ±60 and ±180. |
| Intake | Straight tubes at X ±215, Y 0 and ±118, Z −8 to 200. No manifold, flanges or charge plumbing. |
| Case and auxiliaries | Rounded case, sump and cam covers, twin collector and turbo obstructions, one off-axis alternator. Solid volumes only. |
| Bay and lid | Clear plan 1,100 × 700 with open underside and two rounded side windows. Lid underside at Z 510, twin slotted grilles, no measured wing surface or hinge travel. |

The barrel/core and separate head shapes are geometric sensitivity
examples. They are inappropriate for direct predictions of fin transfer.
Air can bypass their edges. Any equivalent CFD resistance or network
remains a separate approximation.

## Clearance findings

The actual [hot-weather study](../../../../twins/993-intercooler/750-hp/hot-weather/README.md)
five-body review geometry is centred in plan at Z 336–486. Its two
400 × 699.6 × 150 blocks stand in for the cores. The headers bring the
width to 1,070. If the earlier 300 mm cooler space starts at the shroud
base, the studs already exceed it by 13.25 mm and the core by **186 mm**.
The scene deliberately raises the lid to inspect this conflict. A real
vehicle may have a different datum. Even here only 15 mm per side and
0.2 mm at each longitudinal end remain, before connections and growth.
The available heights of 22.75 mm above studs and 24 mm above the core
exclude mounts and fan ducting. There is no demonstrated route separating
the engine feed from the cooler discharge. A raised lid alone is insufficient.

[Results](results.json) count 345,516 of 1,256,836 donor vertices more
than 1 mm inside the closed case hypothesis. The private longitudinal
section also shows the conflict. Restore measured case and shaft axes
before relocating the drive. Cutting the case to clear this mock-up would
be unjustified. The original trial put the turbo at Y −244, with 448 right
turbo vertices over 1 mm inside the collector. Moving both to −254 gives
nominal end contact. Right central tube and head also touch. The closest
sampled alternator vertex to the shell is 17.79 mm away. These are
directional signed vertex distances. A zero hit count neither excludes
triangle crossings nor verifies running clearances. Other pairs are unchecked.

## CPU replay

Use .NET 9.0.319 and the existing PicoGK 2.3.0 project in a fresh private
folder. Python 3.12 with trimesh 5.1.0, NumPy 2.2.6, libigl 2.6.3,
OpenUSD 25.11, Matplotlib 3.10.8 and Cython 3.3.2 was used on arm64 macOS.
Set DONOR to the prior private disconnected-split.glb beside clearance.json.
The script requires its pinned hash. Run from the repository root.

```sh
set -eu
D=docs/993/flat-fan-installed/geometry
O=$(mktemp -d)
mkdir "$O/build"
cp "$D/Program.cs" docs/993/flat-fan-shroud/Shroud.csproj "$O/build/"
dotnet build "$O/build/Shroud.csproj" -c Release
dotnet "$O/build/bin/Release/net9.0/Shroud.dll" "$O/mesh"
python3 "$D/install.py" "$O/mesh" "$DONOR" "$O/final"
diff -u "$D/results.json" "$O/final/results.json"
python3 -m cython -3 "$D/depth993.pyx" -o "$O/depth993.c"
clang -shared -undefined dynamic_lookup -O3 -I"$(python3 -c 'import sysconfig;print(sysconfig.get_path("include"))')" "$O/depth993.c" -o "$O/depth993.so"
PYTHONPATH="$O" python3 "$D/draw.py" "$O/final"
```

The twelve new prototypes use 1 mm voxels for the bank, 2 for the
accessories and 4 for the enclosure. STL readback welds vertices, removes
collapsed faces and checks winding, closure, connectivity and positive
volume. A line probe through each fin family recovers its count. The
private outputs are bay.glb (Y up) and bay.usdc (Z up), both in metres.
The script reopens both, checks GLB names and bounds and compares each
USD vertex and face list. These are static review scenes with 90 objects.
Only packaging.png excludes the donor scan and all upper joint components.
Keep private-drive.png, the 3D scenes and meshes outside Git.

## Can the openings feed the two circuits?

**Check the side windows first.** At the [split track point](../thermal/README.md)
(45 °C, 250 km/h, 6,500 rpm), the entire 78.48 Pa bay allowance covers a
window loss coefficient of only 0.286. If K = 1 and the windows consume
that full allowance, the combined fresh feed would be limited to 1.064 m³/s.
Passing 1.990 m³/s under the same assumptions requires at least 0.1673 m²
of free area, 87% more than drawn. Measure inlet recovery and the other
bay losses before resizing the openings.

| Opening | Free m² | m³/s | Mean m/s | Dynamic Pa | Remaining Pa, ideal K = 0 | K = 1 | K = 2 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Side pair | 0.08944 | 1.990 | 22.25 | 274.68 | 78.48 | −196.19 | −470.87 |
| Raised lid | 0.33516 | 4.399 | 13.12 | 95.54 | 262.84 | 167.30 | 71.75 |

[Calculation](inlet.py) and [receipt](inlet.json) use ambient density
1.1095 kg/m³. Assume equal side feeds, with recirculation and cooler
carryover joining downstream. The lid takes the full cooler air mass.
Dynamic pressure is ρV²/2. Only K times that head is charged as a loss.
K values are illustrative. Remaining pressure uses the existing bay term
or cooler fan pressure less core loss, with no additional road recovery.
Negative values flag an inconsistent fixed-flow assumption. Actual flow,
turning and pressure recovery need the installed network and inlet tests.

The script sections the checked STL prototypes at −3.7, −1.5, +0.07,
+1.5 and +3.7 mm from their midplanes. It sums enclosed hole areas by
polygon integration and uses the minimum. Side lip rounding adds 1.88%
at the outer samples. The central three agree within 0.1%. Independent
rounded-rectangle calculations for two mirrored 332 × 136 mm windows
and 42 corner-trimmed 400 × 20 mm slots agree within 0.5%. After replay
above, use the same private folder and the checked thermal file.

```sh
python3 "$D/inlet.py" "$O/mesh" > "$O/inlet.json"
diff -u "$D/inlet.json" "$O/inlet.json"
```

## Can a vertical adjustment solve the collision?

**No axial shift clears the trial case and split shell simultaneously.**
The [lift sweep](lift.py) moves the observed drive from the lowered
position up 145.018 mm until the shoulder datums agree. The fan, X, Y
and yaw remain fixed. At each of 74 heights, at least one sampled drive
vertex penetrates a closed obstruction. The [record](lift.json) retains
signed depths, positive inside, using every 500th vertex in the private
USD assembly and the original full-resolution checked shell. At the
top, a witness is 2.14 mm inside the shell.

Any intermediate placement differs from its nearest sample by at most
0.994 mm. A point cannot reach the exterior by moving less than its
distance to the surface. Subtracting this half-step from the smallest
observed penetration still leaves 1.14 mm. This bound applies to the
digital obstacles only. It excludes no alternative orientation, case
geometry or redesigned transmission. Check a new case-mounted carrier
against surveyed shaft and crank datums before fixing the shroud tunnel.

Set SHELL to the checked split-1/shroud-checked.stl. Use the private
assembly from the replay above. A re-export can change the private USD
file hash. Verify the per-mesh coordinates before comparing results.

```sh
python3 "$D/lift.py" "$O/final" "$SHELL" > "$O/lift.json"
```

## Private 3D review on a Mac

After installation, [package.py](package.py) makes two USDZ files using
OpenUSD. It reopens each package and checks units, transforms, vertices
and triangle indices. See the 90-object assembly in installed.usdz.
For an unobstructed view use exploded.usdz. This 37-object view hides
the drive, unsupported joint, enclosure and five cooler bodies, lifts
the shroud and stator by 175 mm and the rotor by 320 mm. The transforms
are for inspection only.

```sh
python3 "$D/package.py" "$O/final" "$O/usdz"
```
