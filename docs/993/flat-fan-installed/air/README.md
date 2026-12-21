# 993 Turbo | Head and barrel passages

**The thermal model demands more flow than this CFD sweep covers.**
Do not combine its six flow rates with these pressure estimates.
The imposed 30 and 60 m/s points probe an assumed sealed geometry.
Neither point is an operating limit. The assembly has no verified
seals, stagger, guide plates, exhaust openings or fin measurements.

![Air velocity sections and six-port area check](sections.png)

## Area check

In each [PicoGK bank](../geometry/README.md), a 116 mm channel leaves
two 5 mm gaps around the 106 mm barrel core and two 13 mm gaps around
the 90 mm head. Nine barrel pitches of 10 mm with 4 mm fins give
2 × 5 × 9 × 6 = 540 mm². Twelve head pitches of 8 mm with 4 mm fins give
2 × 13 × 12 × 4 = 1,248 mm². Their parallel sum is **1,788 mm²** per
station. The area check considers the central cut only. Fore and aft
bypass is excluded. Equal mean speed through both packs would pass
0.10728 m³/s at 60 m/s. It would require matching pressure drops in a
real parallel arrangement, which these cases do not demonstrate.

For the 45 °C, 6,500 rpm, 250 km/h [network example](../thermal/README.md)
at 10% bypass, divide each useful mass flow by its fan inlet density,
consistent with that model. The split layout requests 0.326–0.348 m³/s
per station, the wider layout 0.338–0.360. To send those rates through
the assumed openings would require mean speeds of **182–201 m/s**.
At 60 m/s the corresponding free areas would be 5,435–5,997 mm².
These are consistency checks. They do not prescribe removing fins or
predict airflow. Obtain real passage areas, leakage paths and individual
pressure curves. Revisit density changes before considering those higher
speeds.

## Pressure sensitivity

[Results](results.json) give the feed static pressure above zero outlet
static pressure, in Pa at 1 kg/m³, at iteration 500. Grid change uses the
two finer short cases. Outlet change compares the two medium cases with
the longer geometry as denominator. No curve passes both checks.

| Pack | Nominal m/s | Coarse | Medium | Fine | Grid change | Extended medium | Outlet change |
|---|---:|---:|---:|---:|---:|---:|---:|
| Barrel | 30 | 361 | 400 | 364 | 9.87% | 347 | 15.32% |
| Barrel | 60 | 1,422 | 1,810 | 1,361 | 32.96% | 1,454 | 24.45% |
| Head | 30 | 726 | 640 | 648 | 1.21% | 550 | 16.47% |
| Head | 60 | 2,772 | 2,440 | 2,483 | 1.71% | 2,360 | 3.41% |

All 18 meshes passed checkMesh. Worst flow imbalance was under 0.014%
over the final 100 iterations. Reverse flow at the short outlets was
15–48% of net discharge at iteration 500. Moving the exit down by 180 mm
reduced it to zero in three of four medium cases, but head pressure at
30 m/s still moved 10.21% between iterations 400 and 500. The longer
case also adds wall friction. No pressure coefficient is transferable.
The tests require less than 0.1% imbalance, less than 1% flow drift and
pressure snapshot change, and less than 3% change with grid or outlet.
These sparse samples do not prove stationarity.

## Method and replay

[Generator](passage.py) sections the hash-checked 1 mm PicoGK STL
halfway from a fin centreline to the next fin centreline, with symmetry
on both X cuts and at Y 0. The no-slip divider is at Y 58. The top is
at Z 12, the short bottom at −144 and the extended bottom at −324 mm.
Cartesian spacings of 1 × 2 × 2 mm are divided by 1, 2 or 3, with
5 mm divided by the same factor in the extension. The minimum raster
area differs from nominal by up to 20%, including 12.6% on the finest
barrel. The 24% gross geometry guard detects malformed cuts only.
The plot takes the last X cell layer nearest the gap centreline.
Dark grey indicates solid material.

OpenFOAM 2406 simpleFoam uses steady incompressible k–ω SST, upwind
convection, wall functions and ν = 2.1 × 10⁻⁵ m²/s. Prescribe uniform
downflow from nominal open area and slot speed with 5% inlet turbulence
intensity and 1 mm length scale. The pressure outlet permits reverse
flow. There is no fan, energy equation or calibrated wall treatment.
[Reduction](reduce.py) checks saved face fluxes against log histories
and weights adjacent-cell feed pressures by flux.

From the repository root use the geometry environment with VTK 9.7.1.
Set MESH to the private PicoGK mesh directory. The image ID identifies
the locally installed solver. Use a new private workspace.

```sh
set -eu
I=$PWD/docs/993/flat-fan-installed
export PYTHONPATH=$I:$I/../flat-fan-shroud/flow:$I/../flat-fan-study:$PWD/parts/993-eng-flat-fan-rotor-we43-f0-0001/source:$PWD/parts/993-eng-fan-stator-alsi10mg-f1-0001/source
O=$(mktemp -d)
mkdir "$O/air" "$O/long"
for part in Head Barrel; do
  for speed in 30 60; do
    for trial in air long; do
      set --
      if [ "$trial" = long ]; then set -- --extended; fi
      for level in 1 2 3; do
        case "$trial-$level-$speed" in long-3-*|long-1-60) continue;; esac
        case_dir="$O/$trial/$part-$level-$speed"
        python3 "$I/air/passage.py" "$MESH" "$case_dir" "$part" "$level" "$speed" "$@"
        docker run --rm --network none --memory=1600m --cpus=1 --entrypoint bash \
          -v "$case_dir:/case" -w /case \
          sha256:586639782387349737869b383c9f98ec03614221255a9609009c395279835e07 \
          -c 'source /usr/lib/openfoam/openfoam2406/etc/bashrc; checkMesh >mesh.log 2>&1 && grep -q "Mesh OK" mesh.log && simpleFoam >run.log 2>&1'
      done
    done
  done
done
python3 "$I/air/reduce.py" "$O" > "$O/results.json"
python3 "$I/air/draw.py" "$O" "$MESH" "$O/sections.png"
```
