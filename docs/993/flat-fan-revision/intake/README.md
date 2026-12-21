# Central cooling-air intake

**Keep the centre clear for the fan.** At 1.99028 m³/s the 6 mm
[side feed](../../flat-fan-installed/bay/README.md) lost 1,131 Pa.
The 6 mm axial path loses 124 Pa. Both impose the same fresh flow.
The magnitude of the saving remains uncertain. The last two
Cartesian meshes differ by **15.74%**, exceeding the 3% limit.

## Geometry

[Program.cs](Program.cs) makes a 382 mm lid opening at Z 510–530,
flanked by two banks of sixteen rounded slots for the separate
intercoolers. A 4 mm annular wall follows a smooth cubic contraction
from R191 to R152 at Z 294. The hollow ellipsoidal nose starts at Z 290
with R89.3 and ends at Z 435. Its inner profile uses a field offset.
Wall thickness varies with slope. No spinner attachment, seals, screens
or debris protection are defined. The raised lid is a space claim.
It does not establish clearance under a 993 wing.

The 1 mm PicoGK fluid solid is a separate output. It reaches the
top of the 2 mm voxel lid, excludes the nose, and omits both cooler
circuits. The [audit](inlet.py) checks connectivity, openings by Euler
number, station areas and sampled fluid volume before solving.

## CPU results

Quarter symmetry, stationary walls, incompressible k–ω SST and
first-order upwind momentum. The window has zero gauge total pressure.
Uniform axial extraction at Z 200 sets the full flow after symmetry.
The extension uses R89.3–150 mm. Evaluate the flux-weighted total
pressure deficit at Z 294, upstream of this numerical extension, at
1.10950 kg/m³. The plane has a 6 mm layer immediately above it on
all grids to keep the previous pressure interpolation.

| Target step in mm | Quarter cells | Total loss at iteration 500 in Pa |
|---:|---:|---:|
| 8 | 12,088 | 146.54 |
| 6 | 28,152 | 124.24 |
| 5 | 48,623 | 111.71 |
| 4 | 95,719 | 96.52 |

[Receipts](results.json) retain the last three snapshots and field
hashes. All four cases passed checkMesh and the 0.1% mass screen.
An [independent sector](../wedge/README.md) follows the curved wall,
changes the downstream transition and tests a different momentum
scheme. Its finest results are 22.76 and 17.99 Pa. This disagreement
warrants a three-dimensional fitted mesh with matching annulus,
rotating stage, real grille, leakage, off-axis flow and pressure taps.
The imposed speeds are not a fan curve or an installed delivery rate.

## Replay

From the repository root use the [revision environment](../README.md).
Set O to a new private directory. The image ID must already exist locally.

```sh
D=docs/993/flat-fan-revision/intake
O=$(mktemp -d)
mkdir "$O/build"
cp docs/993/flat-fan-shroud/Shroud.csproj "$D/Program.cs" "$O/build/"
dotnet build "$O/build/Shroud.csproj" -c Release -p:NuGetAudit=false
dotnet "$O/build/bin/Release/net9.0/Shroud.dll" "$O/mesh"
python3 "$D/inlet.py" "$O" --build
for h in 8 6 5 4; do
  caseDir="$O/$h"
  docker run --rm --network none --memory=1600m --cpus=1 --entrypoint bash -v "$caseDir:/case" -w /case sha256:586639782387349737869b383c9f98ec03614221255a9609009c395279835e07 -c 'source /usr/lib/openfoam/openfoam2406/etc/bashrc; checkMesh >mesh.log 2>&1 && grep -q "Mesh OK" mesh.log && simpleFoam >run.log 2>&1' || exit 1
done
python3 "$D/inlet.py" "$O" > "$O/results.json"
diff -u "$D/results.json" "$O/results.json"
```
