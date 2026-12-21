# Porsche 993 Turbo | 300 mm flat fan, revision 2

**Test the central intake and keep the plain shroud as a control. Reject the
current side intercoolers for the assumed 750 PS hot duty.** The drive now
clears the provisional case, but the layout exceeds the height allowance.
This is a study for the air-cooled M64/60. The [previous installation](../flat-fan-installed/README.md)
supplies its modelled engine, bay, rotor, stator and split shell. No
measurements of vehicle fit or cooling performance have been added.

![Two exploded views, drive and installed section from the new PicoGK assembly](assembly.png)

## Five work packages

| Change | Evidence | Decision |
|---|---|---|
| [Right-angle drive](drive/README.md) | 16 solids. A low jackshaft replaces the interfering donor. The model gives 6,094 fan rpm at 6,500 crank rpm. | Keep for packaging. The 0.5 mm case gap and separated pitch surfaces are for display. The assembly cannot carry torque as drawn. |
| [Two side intercoolers](cooler/README.md) | 11 solids. The cores rise 190 mm above the assumed limit. At 45 °C ambient the best of 189 pitch pairs gives 71.31 °C against 59 °C at 0.62 kg/s. | Reject this allocation. A separate sizing test needs 0.593 m² of active face with equal openings capped at 0.35 m². Even tilting the cores does not recover enough space. |
| [Axial inlet](intake/README.md) | A separate bell, spinner and lid. Four stepped grids and [six fitted sector runs](wedge/README.md) at 1.99028 m³/s give 96.52 and 17.99 Pa in their respective finest stepped and linear upwind cases. | Test the full inlet with identical end sections. The stepped grids miss the loss convergence criterion. |
| [Cooling baffles](baffles/README.md) | Two swept guides. 15 new shroud cases. At equal fan-shaft power, six-port spread falls from 6.45% to 2.37%. The weakest port gains 0.34% and total flow falls 0.84%. | Keep both options. The gain is smaller than the grid sensitivity. |
| [CPU flow and power balance](NETWORK.md) | 25 new OpenFOAM v2406 cases in total. A separate network evaluates 45 operating points and eight controls or stresses. 33 nominal cases pass the model screens. | At 45 °C and 6,500 crank rpm the assumed 120 Pa inlet and 250 Pa fins give 2.072 m³/s and 5.35 kW crank demand. Increasing fin loss to 500 Pa takes this point outside the model. |

The baffle comparison fixes **5.947 kW at the fan**. For the installation
screen the same amount is available **at the crank**, leaving 5.595 kW
after assumed belt and gear losses. The remaining 9.053 kW of the 15 kW
budget is reserved for the independent cooler circuit. The cooler study
uses heat transfer and pressure correlations. The CFD covers the intake
and shroud separately with imposed flow. The [six branch rates](NETWORK.md)
depend on the assumed bypass, pressure losses and stage model. The engine
fin passages, moving rotor and cooler are outside these CFD domains.

## Assembly checks

[Assembly receipt](assembly.json) records 41 retained and 32 new objects.
The [builder](assemble.py) checks the source scene, mesh hashes, connected
volumes and 1,808 pairs involving a new part. Seven triangle contacts
occur at the intended lid, cooler and collector seams. Their vertical
bounding intervals touch with zero overlap. This static surface test can
miss containment. It does not prove running clearance or a seal. The
exploded view hides five walls and lid elements and offsets the parts
for inspection. Reopened USDZ packages preserve mesh points, triangles
and transforms. The two USDC files and GLB reproduced byte for byte.
Archive timestamps may change USDZ hashes.

Before committing to hardware, survey the crank, bosses, runner and
wing coordinates. Measure fin pressure loss and bypass on both banks,
then compare plain and guided shells at the same measured crank power.
Use the [instrumentation and holdout plan](../flat-fan-installed/validation/README.md).
The [six functional interfaces](../../../twins/993-installed-cooling-f1/interface-contract.json)
remain unresolved. No build or speed rating follows from this work.

## CPU replay

Run from the repository root, with Python assertions enabled.
The offline check needs only Python. Rebuilding uses Python 3.12,
NumPy, SciPy, trimesh, VTK 9.7.1, python-fcl 0.7.0.11, OpenUSD,
Cython, Matplotlib, .NET 9 and the [PicoGK 2.3.0 project](../flat-fan-shroud/Shroud.csproj).
Use the pinned OpenFOAM image shown in each CFD study. No GPU is required.

```sh
REV=docs/993/flat-fan-revision
INST=docs/993/flat-fan-installed
export PYTHONPATH="$REV:$INST:docs/993/flat-fan-shroud/flow:docs/993/flat-fan-study:parts/993-eng-flat-fan-rotor-we43-f0-0001/source:parts/993-eng-fan-stator-alsi10mg-f1-0001/source"
python3 "$REV/check.py"
python3 "$REV/network.py" | diff -u "$REV/network.json" -
```

For private replay, set PRIOR to the previous [geometry run](../flat-fan-installed/geometry/README.md)
containing final/bay.usdc and the compiled depth993 extension. Follow
the linked component recipes, retaining the four output roots in
DRIVE, COOLER, INTAKE and BAFFLES. Each contains a final directory.
The fitted sector is an independent calculation. Keep all meshes,
solver fields and packages outside the repository.

```sh
OUT=$(mktemp -d)
ln -s "$DRIVE" "$OUT/drive"
ln -s "$COOLER" "$OUT/cooler"
ln -s "$INTAKE" "$OUT/intake"
ln -s "$BAFFLES" "$OUT/baffles"
python3 "$REV/assemble.py" "$PRIOR/final/bay.usdc" "$OUT" "$OUT/review"
PYTHONPATH="$PRIOR:$PYTHONPATH" python3 "$REV/draw.py" "$OUT/review"
```
