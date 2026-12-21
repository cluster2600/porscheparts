# 993 flat fan | Rotor, fixed stator and six-port CFD

This is a conditional aerodynamic study for the 993 Turbo M64/60. Keep
the [nine-blade control and blade screen](../993_FLAT_FAN_TRADE.md) separate.
The output ports represent the three longitudinal positions on each bank.
L means negative local X and R means positive local X. Index 1, 2, 3 follows
local Y at 0, 120, 240 mm. No mapping to Porsche cylinder numbers is established.

The [300 mm shroud follow-up](../flat-fan-shroud/README.md) resolves the
transition, sleeves and drive recess and compares five layouts. Use it
for outlet distribution in place of the ideal boxes below.

![Exploded PicoGK rotor and guide vane assemblies](stages.png)

## Geometry and vane selection

The 270.492 and 300 mm designs both have seven rotating blades. The separate
guide rows have 13 and 15 vanes respectively. The [source](stage.py) uses the
existing F1 stator cascade and checks 12–31 vanes, six target diffusion factors
from 0.30 to 0.55, a 52 mm chord limit, coprimality and the blade-pass tone
screen. Of 120 combinations per rotor, 95 and 80 met the filters. Select the
highest minimum volume flow on the three F0 resistance curves at 5,947 W.
Break model ties by lower count. Count trades vane chord against pitch at
fixed solidity, so the 1D loss calculation alone cannot identify a uniquely
optimal count. Both selections target 0.45 diffusion.

| Diameter | Nominal rpm | Generic stator m³/s | Fixed stator m³/s | Change |
|---|---:|---:|---:|---:|
| 270.492 mm | 6962 | 2.32085 | 2.32405 | +0.14% |
| 300 mm | 6730 | 2.36460 | 2.36608 | +0.06% |

The gain is smaller than modelling uncertainty. The two rows were built
independently with PicoGK 2.3.0, kernel 26.2, at 0.5 mm. Each annular row
has a circular camber arc and a thickness distribution sampled from the
11 radial stations, with a provisional 0.8 mm trailing edge term.
The colour view lifts the rotor by 135 mm for visibility. The actual
coordinates have a 2 mm nominal radial gap and opposite section handedness
for the moving and fixed rows. All four STL readbacks showed a single
connected surface, positive volume, no free or nonmanifold edges and no
zero-area face. No voxel convergence, self-intersection, balance or stress
qualification. These annuli deliberately omit the unverified hub, bearing,
carrier, flex coupling, drive and case mounting. They cannot be spun.

## CFD scope and limitations

OpenFOAM v2406 simpleFoam, steady incompressible k–omega SST with wall
functions, first-order upwind convection, kinematic viscosity 2.1e-5 m²/s.
The 528 × 384 × 144 mm box uses the six port centres from
[installed cooling R2d](../../../twins/993-installed-cooling-f1/study-r2d.json)
with local Y shifted by −120 mm and the outlets at local Z zero. No R2d
surface mesh is reused. All six openings see the same zero gauge static
pressure. The inlet is a prescribed axisymmetric axial velocity distribution
from the rotor model after idealised swirl removal. CFD solves the distribution
only. It does not resolve the blades, wakes, duct to the engine, fins,
seals, temperature or unequal downstream resistance.

The direct trial uses the blade annulus and Ø84 mm openings. The expanded
trial assumes an ideal transition to an annulus of radii 60 and 180 mm,
mapped by fractional flow area, and six Ø108 mm openings. The two changes
are combined. The transition itself has no meshed geometry or loss budget.
No measured space or interface admits this enlargement yet.

Each case ran 500 SIMPLE iterations on Cartesian grids of 12, 8 and 6 mm
(16,896, 57,024 and 135,168 cells). Stair-stepped circular openings change
area slightly between grids. Check mesh quality, independent final face
flux sums, maximum imbalance below 0.1%, variation of adjacent 50-iteration
means below 1% and change in each mean between finer grids below 3%.
No wall-resolution or transient validation is claimed. An initial unsorted
owner/neighbour trial crashed on iteration one despite passing checkMesh.
The generator now orders internal faces by owner then neighbour.

[Machine-readable evidence](results.json) includes geometry hashes, section
angles, pressure and six fluxes, solver output hashes and numerical checks.
The pressure comparison adds inlet kinetic head to flux-weighted feed
static pressure at the final iteration, at the F0 density. The quadratic
load extrapolation in [match.py](match.py) rejects stalled stations.
An admissible intersection only screens an ideal uninstalled box. Neither
a measured engine curve nor a physical fan operating point is available.

## Six-port results

Mean volumetric flow in litres per second over iterations 405–500 at the
prescribed inlet. These are CFD outputs at the duct mouths. Rounding may
change the sum. A direct trial is a rejected operating condition.

| Rotor / layout | L1 | L2 | L3 | R1 | R2 | R3 | Pressure required / available (Pa) |
|---|---:|---:|---:|---:|---:|---:|---:|
| 270.5 direct | 365.5 | 432.6 | 364.0 | 365.7 | 432.7 | 363.6 | 7410 / 2126 |
| 300 direct | 381.2 | 420.6 | 381.2 | 381.2 | 420.6 | 381.2 | 5806 / 2203 |
| 270.5 expanded | 379.3 | 403.5 | 379.3 | 379.3 | 403.5 | 379.3 | 1857 / 2126 |
| 300 expanded | 386.3 | 410.5 | 386.3 | 386.3 | 410.5 | 386.3 | 1916 / 2203 |

The direct trials demand 17.22 and 13.74 kW of air power respectively,
more than the entire 5.95 kW shaft budget. The coupled 1D check predicts
stall. Reject their flow values for sizing. The expanded 300 mm trial adds
7 L/s to each of the four least-fed openings at the model inputs. Its
central openings still receive 6.3% more than the ends. Its 287 Pa margin
must cover all omitted losses to sustain that point. The ideal quadratic
extrapolations of 2.422 and 2.473 m³/s exclude these losses and have not
been rerun through CFD. Do not use them as installed performance.

Worst change between the finer grids was 0.86% for port flow, maximum
imbalance 0.00027% and maximum iteration-window shift 0.175%. All twelve
grids passed the outlet checks. These checks say nothing about whether the
inlet conditions occur on an engine.

## Making the calculation representative of an engine

1. Register an actual M64/60 to the crank and case datums. Measure the
   throat, cooler underside, bank sealing surfaces, port footprints and
   available diffuser length. Identify each actual cylinder position.
2. Replace the wide inlet boundary with a meshed transition and centrebody
   around the drive. Measure or resolve each fin pack's pressure loss and
   bypass leakage. Fit a fixed pulley ratio to the measured engine duty.
3. Compare rotating MRF calculations with measured fan curves, then check
   rotor/stator wakes in a transient calculation. Record shaft torque,
   fin-pack flows and all six head temperatures on the same specimen.

## Replay

Use a fresh private output directory. Tested with .NET 9.0.319 on arm64
macOS, Python 3.12, NumPy 2.2.6, VTK 9.7.1 and trimesh 5.1.0. Run the
OpenFOAM commands with v2406 sourced on Linux or in the local ARM64 image
`sha256:586639782387349737869b383c9f98ec03614221255a9609009c395279835e07`.
Keep the large meshes and case directories outside Git.

```bash
set -eu
D=docs/993/flat-fan-study
W=$(mktemp -d)
export PYTHONPATH=parts/993-eng-flat-fan-rotor-we43-f0-0001/source:parts/993-eng-fan-stator-alsi10mg-f1-0001/source
python3 "$D/stage.py" "$W"
dotnet build "$D/Stage.csproj" -c Release -o "$W/bin"
for n in 270 300; do
  dotnet "$W/bin/Stage.dll" "$W/$n.json" .5 "$W/$n"
  for h in 12 8 6; do
    python3 "$D/plenum.py" "$W/$n.json" "$W/c$n-$h" "$h"
    python3 "$D/plenum.py" "$W/$n.json" "$W/w$n-$h" "$h" wide
    for case in "$W/c$n-$h" "$W/w$n-$h"; do
      (cd "$case" && checkMesh >mesh.log && grep -q 'Mesh OK' mesh.log && simpleFoam >run.log)
    done
  done
done
python3 "$D/inspect_stage.py" "$W"
python3 "$D/view.py" "$W"
python3 "$D/report.py" "$W"
python3 "$D/match.py" "$W"
```

Check the retained results with `python3 docs/993/flat-fan-study/check.py`.
