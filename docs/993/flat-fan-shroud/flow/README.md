# 993 Turbo horizontal fan | Air distribution

**Retain the split sleeves as the reference for a sealed duct study.**
Wider outlets give about 6.0% more total air at the same modelled shaft
power. The flow directly over the six assumed cylinder footprints falls
7.3%. Neither calculation establishes flow through fins. A sealed duct
could redirect the extra air and change the ranking.

![Normal exit velocity and six provisional bank footprints](outlets.png)

## Equal power comparison

The [300 mm stage model](../../flat-fan-study/README.md) has seven blades
and 15 guide vanes. The shaft power budget is 5,947 W. Each row below is
a separate fine-grid CFD run using its own predicted profile of axial
velocity across the annulus. The last column integrates signed flux inside six projected
Ø104 mm circles. The symbols L and R identify the negative and positive
X banks. Positions 1–3 run from Y −120 to +120 mm. They have no verified
Porsche cylinder numbers.

| Layout | rpm | Total L/s | L1 | L2 | L3 | R1 | R2 | R3 | Inside circles L/s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Low round | 6,679 | 2,282 | 390 | 366 | 385 | 389 | 366 | 386 | 2,206 |
| Low oval | 6,697 | 2,313 | 385 | 394 | 378 | 384 | 393 | 379 | 2,189 |
| Split | 6,676 | 2,277 | 376 | 394 | 371 | 376 | 391 | 369 | 1,445 |
| Wider exits | 6,761 | 2,413 | 413 | 388 | 406 | 412 | 389 | 405 | 1,339 |

The original round and oval layouts conflict with the intake and drive.
The [two revised layouts](../installation/README.md) reserve six straight
tubes instead. They leave an unsupported drive and omit the intake bends
and plenum. Compare within each family. There is no calibrated M64/60
engine model behind these outlet planes.

| Projected flux in L/s at the final iteration | L1 | L2 | L3 | R1 | R2 | R3 |
|---|---:|---:|---:|---:|---:|---:|
| Split | 238 | 253 | 233 | 238 | 251 | 232 |
| Wider exits | 220 | 235 | 215 | 221 | 235 | 213 |

The bank envelopes stop 8 mm below the outlets. [Integration](compare.py)
projects their circular sections straight back to the exit plane, sampling
each square face on a 32 × 32 lattice at uniform face velocity. A 16 × 16
repeat changes each integral by less than 0.1% of its full port flux.
The gap, outlet lips, bank sealing, flow turning, fin resistance, leakage
and recirculation downstream are unknown. Flow outside a circle is **not**
a measured loss. The projection is a warning about widening the duct.
The next geometry needs measured bank stagger, head perimeter, intake
routes and seals before testing shaped collector skirts and internal guides.

## Controlled comparison at imposed flow

At 2,366.08 L/s the reference stage predicts 2,203 Pa available.
Required pressure includes the inlet kinetic head. Flow spread is the
difference between strongest and weakest outlet divided by the mean.
The first two change columns compare 8 mm against 6 mm. Window shift
is the worst across all three grids.

| Geometry | Required Pa | Spread | Max port change | Pressure change | Window shift | Screen |
|---|---:|---:|---:|---:|---:|---|
| Low round | 2,463 | 6.74% | 1.35% | 1.18% | 0.25% | Pass |
| Tall | 2,351 | 9.40% | 4.09% | 1.18% | 1.38% | Reject |
| Low oval | 2,365 | 5.14% | 2.14% | 1.30% | 0.24% | Pass |
| Split | 2,480 | 6.82% | 1.14% | 0.97% | 0.72% | Pass |
| Wider exits | 2,041 | 7.06% | 2.60% | 1.88% | 0.21% | Pass |

The older ideal box favoured both middle outlets. Including the actual
modelled centrebody and transition reverses that pattern on the low
round shell. The oval ports increase the middle flows at the expense
of the end ports. The new sleeves then change the distribution again.

### Disturbances and added load

The following sensitivity runs use the same imposed inlet flow, one
disturbance at a time. All are single-grid trials on the 6 mm mesh.

| Layout | +5° residual swirl, spread | +250 Pa on L only, spread | Worst shift, swirl / L load |
|---|---:|---:|---:|
| Oval | 7.22% | 9.67% | 0.10% / 0.05% |
| Split | 6.72% | 11.31% | 0.82% / 0.62% |
| Wider exits | Inconclusive | Inconclusive | 1.26% / 1.12% |

Both disturbed wide runs exceed the 1% stability limit. Their raw
outputs are retained. The left-bank test fixes a pressure offset at
three outlets. A separate **analytical** sensitivity adds a uniform
quadratic resistance to all six, specified here at the reference flow.
The fixed stage predicts stall in at least one section for each dash.

| Initial stage intersection, L/s | +0 Pa | +250 Pa | +500 Pa | +1,000 Pa |
|---|---:|---:|---:|---:|
| Low round | 2,282 | 2,210 | — | — |
| Low oval | 2,313 | 2,237 | — | — |
| Split | 2,277 | 2,205 | — | — |
| Wider exits | 2,424 | 2,337 | 2,259 | — |

The wider exits deserve a second look if measured downstream resistance
is high. These added loads are hypothetical. No shaft speed is approved.

## Method and limits

[Mesh generation](prepare.py) verifies the capped air STL hash and topology,
then samples its interior on a Cartesian grid. The 4 mm floor has one
dedicated layer. Cell widths are 10, 8 and 6 mm in XY. The remaining Z
pitch fits the duct height. Each case has one fluid region, one annular
feed and six outlets. Maximum absolute volume error was 1.21%. The solver sees
stair-stepped walls, including the tunnel and sleeves. Effective patch
areas vary with resolution. The inlet interpolates the axial profile of
the fixed stage and normalises to its flow. Nominal swirl is zero after
the ideal stator. The sensitivity adds positive tangential velocity about Z.

OpenFOAM v2406 simpleFoam uses steady k–ω SST, first-order upwind transport,
wall functions, kinematic viscosity 2.1 × 10⁻⁵ m²/s and density 0.99954
kg/m³. All 26 meshes passed checkMesh. Port means use iterations 405–500,
sampled every five. Each run independently sums final face fluxes. Require
mass imbalance below 0.1% (maximum 0.01054%), adjacent 50-step mean shift
below 1% and less than 1% pressure change between steps 400 and 500.
At nominal flow require each port and inlet pressure to change less than
3% between the finer grids. The projected flux is an additional diagnostic.
Its worst per-port grid changes for split and wider exits are 2.84% and
1.48%. The oval projection changes 3.66%. No wall-resolution, transient,
rotating blade, temperature or installed performance validation follows.

Pressure demand uses the flux-weighted adjacent cell static pressure at
step 500 plus the actual flux-weighted kinetic head at the inlet. All
outlet pressures are zero gauge except in the bank test. An initial
quadratic system fit uses that demand and the [fixed cascade](../../flat-fan-study/match.py)
at equal power. A new CFD run checks each inferred point. The wider
layout first missed the 1% pressure agreement target by returning a
+1.515% residual. Updating the quadratic coefficient from that run
and solving again gave −0.228%. Split returned −0.245%, round +0.557%
and oval +0.494%. These checks use a fixed inlet, with no two-way
rotor coupling. The additional runs have no independent grid sweep.

## Replay

Use Python 3.12, NumPy 2.2.6, SciPy 1.17.1, VTK 9.7.1 and Matplotlib
3.10.8 with assertions enabled. Set SHROUDS to the private output from
[the geometry replay](../README.md). Source OpenFOAM v2406 first.
The local ARM64 solver image was
`sha256:586639782387349737869b383c9f98ec03614221255a9609009c395279835e07`.
From the repository root run

```bash
set -eu
F=docs/993/flat-fan-shroud/flow
export PYTHONPATH=docs/993/flat-fan-study:parts/993-eng-flat-fan-rotor-we43-f0-0001/source:parts/993-eng-fan-stator-alsi10mg-f1-0001/source
O=$(mktemp -d)
run_shroud_case() {
  layout=$1
  h=$2
  name=$layout${3:+-$3}$h
  shift 2
  if [ "$#" -eq 1 ]; then set -- --trial "$1"; fi
  python3 "$F/prepare.py" "$SHROUDS/$layout-1/air-checked.stl" "$layout" "$h" "$O/$name" "$@"
  (cd "$O/$name" && checkMesh >mesh.log && grep -q 'Mesh OK' mesh.log && simpleFoam >run.log)
}
for layout in low tall oval split tuned; do
  for h in 10 8 6; do run_shroud_case "$layout" "$h"; done
done
for layout in low oval split tuned; do run_shroud_case "$layout" 6 matched; done
for layout in oval split tuned; do
  for trial in swirl bank; do run_shroud_case "$layout" 6 "$trial"; done
done
run_shroud_case tuned 6 corrected
python3 "$F/compare.py" "$O" > "$O/results.json"
python3 "$F/draw.py" "$O"
```

The replay writes `results.json` and `outlets.png` into the new private directory.
The [saved results](results.json) include mesh counts, inlet energy,
areas, reverse flux, pressure, convergence, trial conditions, geometry
and final flux hashes. The complete cases stay in private storage.
