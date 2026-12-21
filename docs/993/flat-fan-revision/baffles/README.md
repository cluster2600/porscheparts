# 993 Turbo | Central sleeve baffles

**The new guides balance the exits but consume some pressure.** At
the same modelled 5,947 W, the six-port spread falls from 6.45% to
2.37%. The weakest port gains just 1.26 L/s (0.34%), smaller than the
grid sensitivity. Total flow falls 0.84%. Keep the plain
[split shell](../../flat-fan-shroud/flow/README.md) as a control.
No gain in engine cooling has been demonstrated.

![Guide section and six-port comparison](guides.png)

## Geometry and installation

The six [interfaces](../../../../twins/993-installed-cooling-f1/interface-contract.json)
lack measurements. The 300 mm split duct has 30 mm radius dry sleeve
obstructions and carries too much of the trial flow to its middle exits.
[Program.cs](Program.cs) creates paired tapered noses beside the two
central sleeves with PicoGK 2.3.0 at 0.5 mm. A 20 mm reach parameter,
14.5 mm initial half-width and a 7 mm nose offset towards negative Y
define the swept example. A 2 mm rounding allowance is included.
Each guide spans Z 6–54 mm above the exit and lies between absolute X
163 and 189.02 mm. The fan, transmission tunnel, six runner reservations,
outlet areas and deck are unchanged.

Assume a bonded segment on the inner side of each middle sleeve.
Pressure and vibration loads would pass into the sleeve and shroud,
then the shell mounts. The 0.5 mm nominal bond allowance is unresolved
in CFD. Actual bonding, retention, access, materials, creep, vibration
and loads require a measured assembly and design review before use.
No adhesive or attachments are included. Each solid envelope is 24.01 cm³.
The [geometry audit](fit.json) removes 176 collapsed triangles per
guide and reopens the remaining 55,980 triangles as one closed solid.
Only the shell in the earlier 90-object study overlaps either bounding
box. Signed vertex gaps to its review mesh reach minima of 0.451 and
0.485 mm. Projecting all guide triangles to XY gives at least 30.497 mm
to the respective runner axis. These checks do not exclude crossings
on the full resolution shell or establish real fit.

## Fixed inlet comparison

Reuse the hash-checked 1 mm split air volume and remove fluid cells whose
centres fall inside either PicoGK guide. All port areas and the inlet
profile match the original on each grid. The guide displacement errors
are +4.14%, +3.59% and +1.97% at 10, 8 and 6 mm. The narrow nose remains
coarsely resolved. A sub-cell bond gap cannot be studied on these grids.

[Results](results.json) use OpenFOAM v2406 simpleFoam, steady incompressible
k–ω SST, upwind convection, wall functions and zero gauge static pressure
at each outlet. Demand includes the inlet kinetic head. Average the final
100 of 500 iterations and check the final face fluxes separately.
L and R identify X signs, 1–3 correspond to Y −120, 0 and 120 mm.
These are unregistered positions. No bay, fin loss or rotor motion is
included. Air entering the terminal ducts is imposed at 2,366.08 L/s.

| Grid mm | Cells | Plain minimum L/s | Guided minimum L/s | Guided spread | Plain Pa | Guided Pa |
|---:|---:|---:|---:|---:|---:|---:|
| 10 | 21,568 | 378.59 | 385.27 | 3.92% | 2,555 | 2,622 |
| 8 | 41,224 | 380.74 | 389.88 | 2.75% | 2,456 | 2,541 |
| 6 | 97,495 | 383.01 | 389.35 | 2.11% | 2,480 | 2,545 |

Both meshes at 8 and 6 mm agree within 1.32% for outlet rates and
0.15% for demand, under 3%. Across all three swept cases imbalance
stays below 0.005%, half-window changes below 0.70%, and the
400–500 pressure change below 0.61%. The 6 mm spread improves from
6.82% at the cost of 64 Pa. The stage supplies only 2,203 Pa here.

Two straight trial noses at 8 mm gave 385.0 and 382.8 L/s minima.
The short insert lost 38% of its volume in rasterisation and the
medium one split into three voxel groups at 10 mm. A longer
trial split into three groups at 8 mm and was rejected before solving.
The swept noses preserve one connected raster each. Reversing their
sweep also passed three grids, with a 6 mm minimum of 389.40 L/s
and 2,548 Pa. The selected direction has slightly lower pressure demand
on all three grids. It cannot be distinguished reliably from its mirror
by these results.

## Fixed shaft budget

Run the 6 mm duct again with the stage intersection estimated from the
preceding demand. At 6,665 model rpm the swept case requests 2,308 Pa,
0.40% below stage pressure. Its flow shift is 0.75%, pressure shift
0.72% and imbalance 0.007% or less.

| 6 mm run | Total L/s | L1 | L2 | L3 | R1 | R2 | R3 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Plain, imposed | 2,366.1 | 390.7 | 409.9 | 385.1 | 390.1 | 407.3 | 383.0 |
| Swept, imposed | 2,366.1 | 396.8 | 397.7 | 391.2 | 396.1 | 394.9 | 389.3 |
| Plain, budget | 2,276.8 | 376.3 | 393.6 | 371.0 | 375.5 | 391.2 | 369.1 |
| Swept, budget | 2,257.6 | 379.2 | 377.0 | 370.4 | 379.3 | 378.2 | 373.6 |

At this budget the final flux inside six projected Ø104 mm footprints
falls from 1,445 to 1,415 L/s. Verify the actual fin passages, seals
and usable pressure before selecting either variant.

### Independent matches by grid

[Grid check](grid.json) repeats the power match at each pitch, using
the corresponding fixed-flow pressure demand to set the next inlet
profile. Only the two 6 mm matches were already available.

| Step mm | Plain minimum L/s | Guided minimum L/s | Change | Plain spread | Guided spread |
|---|---:|---:|---:|---:|---:|
| 10 | 361.31 | 364.55 | +0.90% | 7.63% | 3.86% |
| 8 | 368.06 | 372.81 | +1.29% | 7.08% | 2.65% |
| 6 | 369.12 | 370.38 | +0.34% | 6.45% | 2.37% |

Every match has a pressure residual below 0.41%. The largest 8 to 6 mm
port change is 0.96% plain and 1.18% guided. The corresponding pressure
changes are 0.27% and 0.15%. The spread advantage survives refinement.
The magnitude of the weakest-port benefit is unresolved.

### Asymmetric loading

Two more 6 mm cases use the original 2,366 L/s inlet volume. With 5°
residual swirl, spread falls from 6.72% plain to 2.02% guided. With
250 Pa added at the three left outlets it falls from 11.31% to 6.65%.
The guided minima are 389.89 and 379.65 L/s respectively. Both cases
pass the iteration and mass checks. Required pressure rises to 2,588
and 2,692 Pa, above the 2,203 Pa stage point. The offsets test
sensitivity to imbalance. Actual bank resistance can vary with flow.

## Replay on CPU

Use the previous installation and split study environments from the
repository root, .NET 9.0.319, PicoGK 2.3.0, Python 3.12, VTK, NumPy,
SciPy, libigl, OpenUSD, trimesh and Matplotlib. Set AIR to the checked
split-1/air-checked.stl and ASSEMBLY to the previous private directory
containing bay.usdc. Set PLAIN to the absolute path of the previous
plain shroud flow run. Keep the workspace private. Use assertions.

```sh
set -eu
B=docs/993/flat-fan-revision/baffles
S=docs/993/flat-fan-shroud
export PYTHONPATH=$S/flow:docs/993/flat-fan-study:parts/993-eng-flat-fan-rotor-we43-f0-0001/source:parts/993-eng-fan-stator-alsi10mg-f1-0001/source
R=$(mktemp -d)
mkdir "$R/build" "$R/run"
cp "$B/Program.cs" "$S/Shroud.csproj" "$R/build/"
dotnet build "$R/build/Shroud.csproj" -c Release
dotnet "$R/build/bin/Release/net9.0/Shroud.dll" "$R/raw"
for layout in short medium reverse swept; do
  out="$R/run/$layout"
  mkdir "$out"
  for h in 8 10 6 matched; do
    set --
    trial=split$h
    case "$layout-$h" in
      short-8|medium-8) ;;
      short-*|medium-*|reverse-matched) continue ;;
      swept-matched) h=6; trial=split-matched6; set -- --matched ;;
    esac
    python3 "$B/duct.py" "$AIR" "$R/raw/$layout" "$out/$trial" "$h" "$@"
    docker run --rm --network none --memory=1400m --cpus=1 --entrypoint bash \
      -v "$out/$trial:/case" -w /case \
      sha256:586639782387349737869b383c9f98ec03614221255a9609009c395279835e07 \
      -c 'source /usr/lib/openfoam/openfoam2406/etc/bashrc; checkMesh >mesh.log 2>&1 && grep -q "Mesh OK" mesh.log && simpleFoam >run.log 2>&1'
  done
done
# PLAIN contains the previous split10, split8, split6 and split-matched6.
plain="$R/run/plain"
mkdir "$plain"
for run in split10 split8 split6 split-matched6; do
  ln -s "$PLAIN/$run" "$plain/$run"
done
for h in 10 8; do
  python3 "$S/flow/prepare.py" "$AIR" split "$h" "$plain/split-matched$h" --trial matched
  python3 "$B/duct.py" "$AIR" "$R/raw/swept" "$R/run/swept/split-matched$h" "$h" --matched
done
for mode in bank swirl; do
  python3 "$B/duct.py" "$AIR" "$R/raw/swept" "$R/run/swept/split-${mode}6" 6 "--$mode"
done
for run in plain/split-matched10 plain/split-matched8 swept/split-matched10 swept/split-matched8 swept/split-bank6 swept/split-swirl6; do
  caseDir="$R/run/$run"
  docker run --rm --network none --memory=1600m --cpus=1 --entrypoint bash -v "$caseDir:/case" -w /case sha256:586639782387349737869b383c9f98ec03614221255a9609009c395279835e07 -c 'source /usr/lib/openfoam/openfoam2406/etc/bashrc; checkMesh >mesh.log 2>&1 && grep -q "Mesh OK" mesh.log && simpleFoam >run.log 2>&1'
done
python3 "$B/grid.py" "$plain" "$R/run/swept" > "$R/grid.json"
diff -u "$B/grid.json" "$R/grid.json"
python3 "$B/evaluate.py" "$R/run" > "$R/results.json"
python3 "$B/fit.py" "$R" "$ASSEMBLY" > "$R/fit.json"
diff -u "$B/fit.json" "$R/fit.json"
diff -u "$B/results.json" "$R/results.json"
python3 "$B/draw.py" "$R/final/Guide_R.stl" "$R/guides.png"
```
