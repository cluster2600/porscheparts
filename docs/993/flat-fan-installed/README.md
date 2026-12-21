# Porsche 993 Turbo | 300 mm flat fan in the engine bay

**Redesign the inlet path and the drive before choosing a rotor or cutting
a shroud.** This CPU study uses a hypothetical air-cooled M64/60 with the
[300 mm stage](../flat-fan-study/README.md) and the
[split shroud](../flat-fan-shroud/README.md). The 270.492 mm stage remains
a separate comparison. The 935 scan supplies the conditional drive only.
No exact 993 mounting frame, numbered cylinder map or measured bay interior
was available. All six functional interfaces remain open.

[Revision 2](../flat-fan-revision/README.md) tests a new drive, side intercoolers,
axial intake and swept baffles against this baseline.

![Engine, shroud and cooler exploded assembly](geometry/packaging.png)

## Findings that change the design

1. **A vertical adjustment cannot seat the donor drive.** Over the whole
   145.02 mm lift range the scan intersects the assumed crankcase or the
   shell. The [assembly and lift sweep](geometry/README.md) also expose
   a disconnected joint and a missing rotor web. Keep the 935 shaft
   layout as a reference. Locate the 993 carrier from the real crankcase
   and driven-axis datums before defining the torque path.
2. **Give the fan a clear inlet.** The assumed cooler top is 186 mm
   above the provisional 300 mm space. Raising it further to improve
   airflow would increase the conflict. Test a separated fresh-air path
   with a radiused inlet and a different cooler location. Check the
   grille, intake, motion envelope and charge pipes together. The
   [under-core CFD](bay/README.md) compares widening the windows against
   opening the turn above the fan at fixed flow. Across all four meshes,
   the larger turning space has more effect. At 6 mm the deficit falls
   from 1,131 to 749 Pa with double the gap, or to 918 Pa with wider
   windows. Both changes together give 452 Pa. The 7.30% final grid
   difference for that case exceeds the 3% criterion.
3. **Measure the head and barrel passages.** The [fin study](air/README.md)
   exposes a mismatch between the six branch demands and the assumed
   open areas. None of the four pressure tests passes both grid and
   outlet checks. The [thermal and gearing comparison](thermal/README.md)
   uses independent assumptions. At 45 °C just 3.48 percentage points of
   extra leakage cancel the wider shroud's modelled temperature advantage.
   Neither layout has demonstrated useful cooling at the six cylinders.

![Inlet flow and pressure sensitivity](bay/inlet.png)

## Evidence and replay

The [90-object review](geometry/README.md) uses 12 new PicoGK prototypes,
the prior split assembly and the separate charge-air cooler. The private
GLB, USDC, USDZ packages, scan-derived sections, solver fields and raw
measurement template stay outside version control. All geometry here
represents design envelopes. Neither assembly is suitable for rotation.

The five linked studies document the inputs and CPU commands. Run geometry,
the baseline thermal network, window sectioning and the OpenMDAO sweep
in that order. Then run the two independent OpenFOAM studies. They test
whether the assumed losses and geometry are plausible. They do not close a
single rotating, heated vehicle model. The 40 saved CFD records comprise
18 fin cases, 19 inlet cases and three inlet continuations. Rejected results
remain visible. No surrogate was trained on these cases.

From the repository root run the following checks with assertions enabled.

```sh
python3 docs/993/flat-fan-study/check.py
python3 docs/993/flat-fan-shroud/check.py
python3 docs/993/flat-fan-installed/check.py
python3 docs/993/flat-fan-installed/validation/check.py
```

The [measurement plan and audit](validation/README.md) define how to separate
component tests from the installed comparison. Survey one exact vehicle,
map the six stations, establish inlet, fin and exit losses independently,
then compare the stock vertical fan with the flat fan at matched duty and
shaft power. Reserve separate sessions for calibration and validation.
There is no measured flow, calibrated temperature, speed approval, fatigue
assessment or manufacturing release.

For the five-page private [review booklet](brief.py), first render the
assembly and longitudinal section in the same private directory. The
second page contains scan-derived geometry. Keep the PDF private.

```sh
python3 docs/993/flat-fan-installed/brief.py "$O/final" "$O/993-flat-fan-review.pdf"
```
