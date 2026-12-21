# Axial inlet | Independent body-fitted flow check

**The smooth inlet deserves a full three-dimensional test.** The finer
two grids differ by 2.93% with linear upwind momentum, just below 3%.
The losses vary non-monotonically. First-order upwind misses that check
and yields 27% more loss on the same finest grid. Retain both estimates
as sensitivity results. Do not credit the apparent spare pressure to the
installed cooling system.

## Mouth station

At 1.99028 m³/s imposed full-scale flow and 1.10950 kg/m³, these
[results](results.json) give total pressure deficit at Z 294 relative
to the zero gauge total pressure inlet at Z 530. Values in Pa at
SIMPLE iteration 500 use signed face flux weights.

| Momentum convection | 1,280 cells | 5,120 cells | 20,480 cells | Final grid change | Max 400–500 shift |
|---|---:|---:|---:|---:|---:|
| Upwind | 33.16 | 25.92 | 22.76 | 13.87% | 0.083% |
| Linear upwind | 18.44 | 17.46 | 17.99 | 2.93% | 0.197% |

The fine linear upwind static deficit is 993.12 Pa. Most of this is
kinetic head. All six cases passed checkMesh with maximum
non-orthogonality below 51°. Final 100-step net mass imbalance was
below 0.00008%. No reverse flow appeared at the mouth in any final
snapshot. The screen requires imbalance below 0.1%, pressure snapshot
change below 1% per grid and last grid change below 3%. No time-average
or near-wall convergence claim follows.

## Geometry and numerics

[Generator](sector.py) samples the inner bell wall and outer spinner
profile directly from the hash-checked [PicoGK design](../intake/Program.cs).
The bell rises from R152 at Z 294 to R191 at Z 510 by the cubic smoothstep
and continues straight to Z 530. The spinner follows the R89.3, height
145 ellipsoid centred at Z 290, with radius 89.266 mm at the station.
The fitted mesh uses straight chords between sampled points. A 2 mm
radius slip cylinder continues above the truncated tip to avoid
degenerate cells. The inlet area lost at the axis is 0.011%.

The two-degree wedge has one azimuthal layer. Radial grid count is
16, 32 or 64, with five times as many cells along the passage.
A straight annular continuation preserves the exact station radii to
Z 200. Uniform extraction there is 41.857 m/s. The separate Cartesian
inlet calculation uses R150 at extraction, so the discrepancy includes
a different transition as well as grid and momentum-scheme effects.
The smooth wedge omits blades, rotation, the cooler, vehicle wake,
deck opening details and off-axis flows.

OpenFOAM 2406 simpleFoam uses the [existing fields](../../flat-fan-study/foam_fields.py)
with incompressible k–ω SST, wall functions, kinematic viscosity
2.1 × 10⁻⁵ m²/s, inlet k = 8 m²/s² and ω = 400 s⁻¹. Both trials use
upwind turbulence convection. [Reduction](reduce_wedge.py) independently
finds all horizontal mouth faces, checks field and logged fluxes,
interpolates pressure and velocity using OpenFOAM axial cell centres,
then sums static pressure plus kinetic head with signed flux weights.
The full-annulus scale factor is 2π/sin(2°), accounting for the wedge
chords. Solver inputs were regenerated and the reduction repeated.

## CPU replay

From the repository root with Python 3.12 and NumPy 2.2.6, set O to a
fresh private folder. The local solver image is pinned by ID.

```sh
set -eu
D=docs/993/flat-fan-revision/wedge
O=$(mktemp -d)
export PYTHONPATH=docs/993/flat-fan-installed:docs/993/flat-fan-study
python3 "$D/sector.py" "$O"
for mode in first second; do
  for n in 16 32 64; do
    docker run --rm --network none --memory=1g --cpus=1 --entrypoint bash \
      -v "$O/$mode/$n:/case" -w /case \
      sha256:586639782387349737869b383c9f98ec03614221255a9609009c395279835e07 \
      -c 'source /usr/lib/openfoam/openfoam2406/etc/bashrc; checkMesh >mesh.log 2>&1 && grep -q "Mesh OK" mesh.log && simpleFoam >run.log 2>&1 && postProcess -func writeCellCentres -time 0 >centres.log 2>&1'
  done
done
python3 "$D/reduce_wedge.py" "$O" > "$O/results.json"
diff -u "$D/results.json" "$O/results.json"
```
