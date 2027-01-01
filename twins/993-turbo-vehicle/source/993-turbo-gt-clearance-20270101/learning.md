# Hidden charge cooling · Which measurements matter first?

**Measure the installed heat transfer of the rear cooler, the flow through the lid and the temperature of air reaching the core.** These three quantities most affected predictive accuracy in the synthetic design space below. Instrument both banks separately with the original Turbo lid closed. Record inlet and outlet temperatures, pressures, mass flows and heat soak. Estimate conductance at multiple flow rates from those measurements. A bench figure alone cannot account for leakage and recirculation under the lid.

Results (`learning.json`) · Measurement priorities (`learning_importance.csv`) · Held-out designs (`learning_heldout.csv`) · [Solver and learning code](learning.py) · [Engine assumptions](performance.md)

## What the model learned

An ensemble of 96 extremely randomized regression trees learned to approximate the temperature rise of the charge above ambient. It trained on 120 hypothetical cooler designs, each evaluated at 54 operating conditions. The test withheld **all 54 conditions for each of 30 other designs**. No hardware observations or measured outcomes were available. The test checks interpolation on new synthetic designs at known operating conditions. It cannot establish real performance, extrapolation to novel weather, or durability.

| Test on 1,620 withheld cases | Absolute error in charge rise |
|---|---:|
| Constant training median, mean error | 16.29 K |
| Training median for matching operating conditions, mean error | 15.48 K |
| Tree ensemble, mean error | 1.78 K |
| Tree ensemble, 95th percentile | 3.85 K |
| Tree ensemble, worst error | 6.55 K |

Across eight permutations per input, disrupting effective core conductance increased mean error by 14.74 K. Disrupting the outside air feed added 4.95 K and preheating of that air added 4.53 K. Design inputs were permuted by whole group, while operating inputs were permuted by condition across groups. This ranking depends on the selected ranges, model and test sample. Low importance for loss or bypass does not justify omitting either measurement.

## High-rise cases

The existing [3.6 L calibration](../993-turbo-calibration-20261229/README.md) estimates 47.4 °C after the cooler at 20 °C ambient and 5,750 rpm. The study flags a temperature rise above twice that reference rise, or 54.8 K. This is an exploratory comparison. It does not establish a safe air temperature, knock threshold or calibration limit.

Of the 535 flagged physics cases, the model missed 30. It also flagged eight other cases. The strongest rise occurred in design 130 at 35 °C ambient with 16 K preheating, low conductance and little outside air. The equations gave 147.5 °C after cooling. The estimator underpredicted that value by 6.4 K. The high temperatures highlight combinations needing further investigation, including whether a real compressor could achieve the assumed flow at all. Case counts are not failure probabilities. Use the direct heat balance to review each case. No vehicle controls are connected.

## Physics and scenario bounds

- The [GT Sleeper brief](https://porschefanatics.com/projects/993-turbo-gt-sleeper/) keeps the Turbo lid and proposes shorter air-to-air packaging. Model both banks as a single aggregate 4.0 L, four-stroke system at an illustrative 6,500 rpm. Scale the old central flow of 0.306 kg/s by the ratio of 484.7 to 300 kW. That gives **0.494 kg/s** under equal brake efficiency, fuel energy and mixture assumptions. No K16 speed or boost map is transferred.
- Draw 150 independent combinations of effective conductance from 450 to 1,500 W/K, outside air feed from 0.5 to 2.0 kg/s, cooling-air bypass from zero to 25%, and charge-side pressure loss from 4 to 24 kPa. These uniform ranges are sensitivity assumptions, with no supplier fit or test evidence implied. Conductance and bypass can be correlated in a real installation.
- Cross 15, 25 and 35 °C ambient with 0, 8 and 16 K of outside-air preheating, compressor efficiencies of 0.62, 0.70 and 0.78, and volumetric efficiencies of 0.88 and 0.98. The earlier calibration constants (`../993-turbo-calibration-20261229/assumptions.json`) supply the air properties and reference pressure.
- Compute cylinder flow as swept volume × rpm × volumetric efficiency ÷ 120. The ideal-gas equation gives manifold pressure at the trial outlet temperature. Add the pressure loss and calculate compressor discharge temperature with the [NASA ideal-gas compressor relation](https://www.grc.nasa.gov/www/k-12/airplane/compth.html), treating duct kinetic effects as negligible. The compressor receives ambient air. Only the external cooling stream receives the preheating penalty.
- Use the [crossflow effectiveness approximation for two unmixed streams](https://www.mathworks.com/help/hydro/ref/entuheattransfer.html) with the smaller heat-capacity rate, capacity ratio and effective conductance. Transfer heat based on the difference between compressor discharge and preheated outside air. Iterate the calculated outlet temperature back into the density calculation until the largest update falls below 10⁻⁸ K. Check effectiveness bounds, temperature direction and heat-balance residual below 0.0001 W for all 8,100 cases.

This steady model omits turbine matching, transient metal heat storage, bank imbalance and measured fan or lid pressure curves. It addresses the rear charge cooler only. The front climate condenser uses a separate air circuit. Real thermocouple and flow measurements must be held back to test any future calibration independently.

Run `../../.venv-check/bin/python -B performance.py` followed by `uv run --no-project --offline --with scikit-learn python -B learning.py` in this folder. Seed 993 fixes the designs, tree ensemble and permutations. The JSON records the installed library versions. The script retrains locally and emits numeric files only.
