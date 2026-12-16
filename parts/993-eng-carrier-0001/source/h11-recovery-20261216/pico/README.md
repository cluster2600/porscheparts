# Interior points from PicoGK for the 993 Turbo carrier

The [native trial](../../../../../docs/reports/carrier-h11-recovery-20261216/pico/result.json) used PicoGK 2.3.0 with native ABI 26.2 on macOS arm64. It tested two local volumes in the existing H14 study. The same two points also fit the independently reconstructed H11 neighborhoods.

![Sections through the two selected PicoGK grid points](../../../../../docs/reports/carrier-h11-recovery-20261216/pico/sections.png)

The dark outline traces the original H14 triangles. The fill shows sampled occupancy on each section. Its color encodes the 3D distance to the nearest empty grid sample. The red dot lies at the deepest occupied sample in the entire local grid. The distance ranks grid samples. Continuous surface clearance remains unknown.

## Why use only the points?

The [source neighborhoods](../../../../../docs/reports/carrier-h11-recovery-20261216/h15-cavities.json) have 70 and 54 tetrahedra. Before voxelization, the reader verifies the assembly, node and connectivity digests, compares the original and solver coordinates locally and checks the oriented boundary against the rebuilt patches. Both local boundaries are closed. The global study geometry, engine attachment and loads remain unchanged.

[Program.cs](Program.cs) uses the indexed triangles directly. A local translation keeps the largest observed coordinate change during conversion to binary32 below 0.000000014 mm. No input triangle reverses its normal. The program builds a native voxel field, measures its volume, extracts a mesh and queries occupancy. We compare the extracted triangles with the original coordinates even when their corner order differs.

| H14 zone | Pitch (mm) | Volume difference | Extracted triangles | Original triangles retained |
|---|---:|---:|---:|---:|
| 1 | 1/64 | +3.0965% | 7,924 | 0 / 56 |
| 1 | 1/128 | +0.7994% | 34,132 | 0 / 56 |
| 2 | 1/64 | −3.4332% | 7,448 | 0 / 42 |
| 2 | 1/128 | −1.5878% | 31,952 | 0 / 42 |

The original finite element boundary stays in place. Replacing it with the extracted surface would break the connection to surrounding tetrahedra. These local volume differences describe the discarded reconstructions. They have no bearing on part mass.

## Why three original cells require a different repair

A point strictly inside a tetrahedron has four positive barycentric weights summing to one. Joining it to all four faces creates four children. Each child keeps one base and has a height equal to its weight times the original height over that base.

The [integer height bound](../lattice_bound.py) derives the minimum weight from that fixed base and the relaxed normalized condition limit of 1,000,010. The probe evaluates all four bases, rounds each lower bound down by subtracting one unit from its ceiling at scale 10¹⁰, then adds the integer numerators. A sum above one excludes every possible position for that single split, including points between grid samples.

| Original H14 cell (zero-based) | Sum of necessary lower bounds | Decision |
|---|---:|---|
| 18,698,912 | 1.1138989623 | Excluded |
| 18,698,913 | 1.3597308423 | Excluded |
| 20,083,511 | 0.0000201375 | This test leaves the cell open |
| 20,083,512 | 1.3665776199 | Excluded |

The [local patch reconstruction](../rebuild.py) changes the interior connectivity first. The probe then checks the two fine-grid samples on each replacement. It verifies exactly one containing cell, positive signed integer volumes, their exact sum, unchanged oriented faces, 20-character decimal readback and both condition limits. The [restart](../restart.py) performs the insertions and runs its own checks.

| Patch | Zero-based cell indices | Smallest barycentric weights | Largest normalized condition among eight children |
|---|---|---|---:|
| H11 | 32 and 59 | 0.022029 and 0.008093 | 630.902 |
| H14 | 52 and 135 | 0.062909 and 0.137957 | 114.309 |

These values cover the eight new children in each patch. Whole-mesh compatibility, equilibrium and energy convergence require the independent carrier checks.

## Replay

Use the Python environment and private mesh archives from the [carrier guide](../README.md). The verified patch plans from `rebuild.py` must be present as `$W/direct/final.npz` for H14 and `$W/direct/h11/final.npz` for H11. If produced under `direct/verified14` and `direct/verified11`, link each verified `final.npz` at the corresponding path in a fresh replay directory. The script checks the byte hashes. Use a fresh output directory. The recorded run used .NET SDK 9.0.321 and the [PicoGK 2.3.0 package](https://www.nuget.org/packages/PicoGK/2.3.0).

```sh
# S, R and W are defined in the carrier guide. Run from the repository root.
P="$W/pico"
mkdir -p "$P"
DOTNET=$(command -v dotnet)
"$DOTNET" build "$S/pico/Probe.csproj" --configuration Release \
  --artifacts-path "$PWD/$P/build" --disable-build-servers --nologo
python -B "$S/guard.py" "$P/native" 120 3.5 python -Bu "$S/pico/probe.py" \
  "$W" "$R/h15-cavities.json" "$DOTNET" "$P/build/bin/Probe/release/Probe.dll" "$P/final"
python -B "$S/pico/render.py" "$P/final" "$P/sections.png"
python -B -m unittest discover -s tests -p test_carrier_h11_pico.py
```

An offline build can pass `--source` with an empty directory if the required packages already exist in the NuGet cache. The first probe and repeat produced identical occupancy, extraction and point hashes for all four trials on this host. The repeat took 13.14 s with a sampled peak of 2.06 GB. Keep the raw grids, local coordinates and extracted triangles outside Git.
