# Rebuild the 993 Turbo stock

[Illustrated engineering report](../../../../docs/reports/carrier-span-20261230.md) ·
[Inputs](../web-geometry-20261223/study-inputs.json) ·
[Assembly](../pet-redo/requirements.json)

**Scope.** One unmachined, safety-critical concept for 993 115 021 53. This
directory is independent of catalogue geometry. The end openings, bore sizes
and material stay undefined. Keep generated files outside the checkout.

## Quick start

The tested host was an Apple Silicon Mac with the .NET 9.0.321 SDK,
PicoGK 2.3.0 from NuGet, Clang, CGAL 6.2.1, Boost, GMP and MPFR. The quick
build uses Python 3.12 standard library only. Set `CGAL_PREFIX` if the include
and library directories are outside `/opt/homebrew`. The first NuGet restore
needs network access or an existing cache. For an offline restore with cached
packages set `NUGET_SOURCE` to an empty directory.

Run from the repository root, with a fresh output name for each command.

```bash
t=parts/993-eng-carrier-0001/source/picogk-span-20261230
bash "$t/build.sh" "$HOME/Carrier-quick" 0.5 nominal
bash "$t/build.sh" "$HOME/Carrier-fine" 0.25 nominal
```

Open `stock/retained.stl` in a mesh viewer in millimetres. `stock/stock.vdb`
holds the field. `stock/build.json` records timing and hashes. `surface.json`
describes the raw input and `reread.json` audits the retained STL.
The generator uses JSON property order under a pinned SHA-256.
Choose `nominal` or a corner from 0 through 255. Bit 7 selects the span,
bit 0 the bend onset. Set a bit for the upper endpoint. See
[domain.json](../../../../docs/reports/carrier-span-20261230/domain.json)
for the complete order. Changing reviewed evidence requires a new study.

## Repair the nominal fine surface

```bash
d="$HOME/Carrier-fine"
c++ -O3 -std=c++20 -DNDEBUG -ffp-contract=off -I/opt/homebrew/include -L/opt/homebrew/lib \
    "$t/remesh.cpp" -o "$d/remesh" -lmpfr -lgmp
mkdir "$d/local" &&
    "$d/remesh" "$d/stock/retained.stl" "$d/local/retained.stl" --local-only .007 > "$d/local/remesh.json" &&
    "$d/surface" "$d/local/retained.stl" > "$d/local/reread.json" &&
    python3 -B "$t/verify_patch.py" "$d/stock/retained.stl" "$d/local/retained.stl" .007 "$d/local/patch.json"
```

The replay check needs NumPy. Use the 0.007 mm limit only with this study.
The verifier expects isolated short edges, reproduces their binary32
midpoints, checks winding and refuses overlapping candidates. The unmodified
PicoGK surface stays available. The VDB represents that original surface.

## Full comparison

Use a Python 3.12 environment with NumPy 2.2.6, SciPy 1.17.1, Shapely 2.2.0,
VTK 9.7.1, Pillow 13.0.0 and Matplotlib 3.10.8. The solvers require Apple
Accelerate and libdispatch. The host had 64 GB of unified memory. Outputs
include several million-triangle meshes. Allow at least 8 GB of free storage
for a new run. The scripts use CPU only.

```bash
bash "$t/replay.sh" "$HOME/Carrier-analysis"
python3 -B -m unittest discover -s tests -p 'test_993_carrier*.py'
```

Open `Inspect-993.html` offline and drag to rotate. The 80,000-triangle
display copy comes from the coarse STL. Use the retained meshes for
analysis. `results/` contains the reports and figures. The scripts stop
on a failed audit. The H8 replay requires the recorded nominal STL hashes.
STL bytes matched across repeat builds here. VDB file hashes changed on
re-export, so each one identifies its own saved file.

| Step | Implementation | Evidence |
|---|---|---|
| Check design assumptions | `study.py` and `reactions.py` | Layout bounds and equilibrium for 256 corners |
| Build | [PicoGK](https://github.com/leap71/PicoGK) and `Program.cs` | Two nominal pitch levels and two boundary cases |
| Audit and compare | `surface.cpp`, `remesh.cpp`, `verify_patch.py`, `compare.py` | CGAL, exact determinants and VTK distance samples |
| Prepare layers | `inspect_stock.py`, `orientation.py`, `layers.py`, `tilt.py` | Section probes, 360 placements, Shapely contours |
| Solve | `h8.py`, `h8.cpp`, `cycle.py`, `cycle.cpp`, `rescan.py`, `direct.py` | Fully integrated eight-node bricks with direct and multigrid solvers |
| Verify repair | `occupancy.py` and `evidence.py` | Cell decisions, result provenance and compact records |
| Show results | `render.py`, `raster.cpp`, `figures.py`, `viewer.py` | Rasterized stock, sections, convergence plots and local WebGL viewer |

The renderer, topology audit, layer code and numerical kernels reuse methods
from the project's [16 December source](https://github.com/cluster2600/porscheparts/tree/4a9e1b41638dcb7a00bd0e37fc6eb52ec089fd15/parts/993-eng-carrier-0001/source/picogk-whole-20261216).
The implicit design, orientation study and fixture use the corrected inputs.
The isotropic trial follows the [CGAL remeshing example](https://github.com/CGAL/cgal/blob/main/PMP_Remeshing/examples/PMP_Remeshing/isotropic_remeshing_with_sizing_example.cpp).
The direct and multigrid solvers run locally. No cloud instance, trained
model, material card, process simulation or manufacturing release is implied.
