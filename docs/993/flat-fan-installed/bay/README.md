# 993 | Under-core fresh air path

**Prioritise the turn above the fan.** The current [packaging trial](../geometry/README.md)
places the cooler floor just 42 mm above the annular entry. Fresh air
has to turn sharply through this space. The estimated 78.48 Pa for all
bay losses in the [split thermal scenario](../thermal/README.md) is
difficult to reconcile with this sealed, sharp-edged route.

![Inlet velocity sections and pressure results](inlet.png)

## Window width versus turning space

Use a constant fresh flow for all four designs, regardless of whether
the fan could supply the required pressure. The extended duct puts
the extraction boundary at Z 200. Compare total pressure at the same
Z 294 mouth throughout. The vertical clearance above the inlet increases
from 42 to 84 mm in the raised trial. The wide trial changes the two
side cutouts from 332 × 136 to 660 × 136 mm, retaining R22 corners.

| Trial | 12 mm grid, Pa | 9 mm, Pa | 7 mm, Pa | 6 mm, Pa | Last grid change | Largest 400–500 shift |
|---|---:|---:|---:|---:|---:|---:|
| Base | 1,362 | 1,236 | 1,161 | 1,131 | 2.62% | 1.03% |
| Wide windows | 1,156 | 1,037 | 983 | 918 | 7.06% | 0.20% |
| Raised roof | 825 | 782 | 765 | 749 | 2.14% | 1.13% |
| Both changes | 550 | 503 | 485 | 452 | 7.30% | 0.25% |

The order repeats on all four grids. The 6 mm trial reduces the
deficit by 19% with wide windows, 34% with the raised roof and 60%
with both changes. The last result still exceeds the assumed 78 Pa
allowance by about 374 Pa. These are changes in pressure at fixed
flow. They cannot be interpreted as gains in air delivered to the heads.
The 6 mm cases have 150,054 cells with the original gap and 188,050
with the raised roof. All 19 final meshes passed checkMesh.

**No four-grid series clears every numerical check at iteration 500.**
Require under 0.1% imbalance, under 3% last grid change and under 1%
last pressure snapshot change on every mesh. The raised 7 mm case
exceeded the snapshot criterion, so the original 12, 9 and 7 mm cases
were continued from their saved fields to 1,000 steps. They then gave
825, 782 and 769 Pa with 1.74% grid change and up to 0.68% snapshot
change at the mouth. The artificial sink still differed by 3.03%
and the 6 mm check is at 500 steps only. A solver checkpoint is not
a time average.

In the vehicle, simply raising the cooler by 42 mm would exceed the
assumed shared height by 228 mm and put it through the trial grille.
The wide cutouts also leave only 20 mm per end. Neither variant
defines a feasible vehicle layout. Test a separate side feed and
a radiused entry within a measured package before adopting either.

## Extraction boundary check on the first three grids

[Results](results.json) show total pressure deficits in Pa at iteration
500. The direct trial imposes extraction at the fan mouth. Moving the
boundary 94 mm downstream into a straight annulus allows the flow at
the same mouth to turn and redistribute.

| Nominal cell mm | Direct cells | Direct Z 294 | Extended cells | Extended mouth Z 294 | Extended sink Z 200 |
|---:|---:|---:|---:|---:|---:|
| 12 | 18,460 | 3,448 | 19,034 | 1,362 | 2,455 |
| 9 | 40,678 | 3,737 | 41,974 | 1,236 | 2,385 |
| 7 | 87,342 | 3,184 | 90,410 | 1,161 | 2,399 |

**Reject both mouth estimates for sizing.** The 9 and 7 mm meshes differ
by 17.36% for direct extraction and 6.50% for the internal mouth, above
3%. The 0.56% agreement at the extended sink includes the artificial
duct. It cannot establish the inlet loss. Forcing uniform downflow
right at the bend also induces reverse flow at the windows reaching
2.14% of extraction in the fine case at iteration 500. The extended
runs have no window reversal at that checkpoint.

Across these six cases, the worst imbalance over the final
100 steps was 0.021% or less. Direct pressure shifted up to 4.28%
from steps 400 to 500, above 1%. Extended mouth shifts were below
0.45%. These sparse checkpoints cannot exclude oscillations. The
reconstructed side area differs by under 0.35% from the checked
PicoGK sections. The annular area differs by under 0.7% from nominal.
Stair-stepped edges, only a few cells through the roof gap, first-order
diffusion and unverified near-wall resolution warrant further refinement.
Measure pressures at the windows and mouth and resolve the actual
cooler duct and fan interaction before predicting a vehicle flow.

## What the solver sees

[Generator](duct.py) uses one symmetric quadrant of the 1100 × 700 mm
plan. X and Y midplanes reflect the two side windows and six closed
runner ends, radii 23, at X ±215, Y 0 and ±118. Window centrelines are
at Z 232, with 332 × 136 openings and R22 corners in the X ±550 walls.
A deliberately sealed floor at Z 164 isolates the upper path. A flat
roof at Z 336 replaces the entire cooler underside and any separation
duct. No side spill, cooler discharge, engine heat, drive, inlet lip
detail, rotor motion, lower shroud contours, exterior car aerodynamics,
leaks, engine intake suction or unsteady flow enter the model.

The R157 housing ends at Z 294. The imposed uniform downward velocity
over radii 89.3–150 demands only the fresh 1.99028 m³/s from the
[45 °C window estimate](../geometry/inlet.json), assuming mixing
downstream. The two inlets see zero gauge total pressure with normal
inflow and possible return. Density 1.1095 kg/m³ scales the pressure.
The thermal road pressure is already accounted for separately.
OpenFOAM 2406 simpleFoam uses steady incompressible SST, upwind schemes,
no-slip walls with wall functions, kinematic viscosity 2.1 × 10⁻⁵ m²/s,
inlet k = 8 m²/s² and ω = 400 s⁻¹. No fitted inlet coefficient enters.

[Reduction](reduce.py) reads saved face fluxes and uses flux-weighted
static pressure plus mean kinetic head at extraction. Positive deficits
are relative to the inlet total pressure datum. At the internal mouth,
linear interpolation between adjacent cell centres estimates velocity
and static pressure. Signed flux weights include return flow. No
turbulent kinetic energy correction is applied. Net mouth flow is
checked independently. The initial extended 12 and 9 mm trials leaked
across a sub-cell housing wall and were discarded. The corrected
generator enforces at least one solid cell around the duct and rejects
cross-wall face adjacency. The 7 mm case was unchanged.

## CPU replay

From the repository root, use the shroud study's Python environment with
VTK, NumPy and SciPy. Keep the private cases outside Git.

```sh
set -eu
I=$PWD/docs/993/flat-fan-installed
O=$(mktemp -d)
mkdir "$O/deep" "$O/wide" "$O/raised" "$O/both" "$O/settle"
export PYTHONPATH=$I:$I/../flat-fan-shroud/flow:$I/../flat-fan-study:$PWD/parts/993-eng-flat-fan-rotor-we43-f0-0001/source:$PWD/parts/993-eng-fan-stator-alsi10mg-f1-0001/source
python3 "$I/bay/duct.py" "$O"
python3 "$I/bay/duct.py" "$O/deep" --extended
for option in wide raised both; do
  python3 "$I/bay/duct.py" "$O/$option" "--$option"
done
for base in "$O" "$O/deep" "$O/wide" "$O/raised" "$O/both" "$O/settle"; do
  for mesh in coarse medium fine refined; do
    if [ "$base" = "$O/settle" ] && [ "$mesh" != refined ]; then
      mkdir "$base/$mesh"
      for item in 0 500 constant system input.json; do
        cp -R "$O/raised/$mesh/$item" "$base/$mesh/"
      done
      sed 's/endTime 500;/endTime 1000;/' "$base/$mesh/system/controlDict" > "$O/controlDict"
      mv "$O/controlDict" "$base/$mesh/system/controlDict"
    fi
    if [ "$mesh" = refined ] && { [ "$base" = "$O" ] || [ "$base" = "$O/settle" ]; }; then continue; fi
    docker run --rm --network none --memory=1500m --cpus=1 --entrypoint bash \
      -v "$base/$mesh:/case" -w /case \
      sha256:586639782387349737869b383c9f98ec03614221255a9609009c395279835e07 \
      -c 'source /usr/lib/openfoam/openfoam2406/etc/bashrc; checkMesh >mesh.log 2>&1 && grep -q "Mesh OK" mesh.log && simpleFoam >run.log 2>&1'
  done
done
python3 "$I/bay/reduce.py" "$O" > "$O/results.json"
python3 "$I/bay/draw.py" "$O" "$O/inlet.png"
```
