# 993 Turbo · independent acceleration checks

26 December 2026 · 17 comparisons (`intervals.csv`) · [Reproduce](compare.py) · Original 445 samples (`../../gpu993/drive.csv`)

**The nominal model takes 5.90 s from 60 to 100 mph.** Three newly checked period reports span 5.4–6.0 s. The overall agreement hides a problem near the last shift. Against MotorTrend, the model takes 0.65 s longer to go from 60 to 130 mph, then makes up 0.73 s in the next 10 mph. Check the 5th-to-6th shift and high-speed power delivery before interpreting total elapsed time.

## Period evidence

| Test | Market and date | 60–100 mph | Model minus test |
|---|---|---:|---:|
| CD95 · Car and Driver | US · July 1995 | 5.7 s | +0.20 s |
| RT95 · Road & Track | US · July 1995 | 6.0 s | −0.10 s |
| CC96 · Complete Car | Rest of world · April 1996 | 5.4 s | +0.50 s |
| MT95 · MotorTrend | US · June 1995 | 5.4 s | +0.50 s |

The first three intervals derive from the [Weissach.net 993 Turbo summary](https://www.weissach.net/964-993_RoadTestSummary.html). They are secondary transcriptions. The [Car and Driver archive](https://www.caranddriver.com/reviews/comparison-test/a15141693/1995-acura-nsx-t-vs-dodge-viper-rt-10-ferrari-f355-lotus-esprit-s4s-porsche-911-turbo-archived-comparison-test/) confirms the 400 hp six-speed, 3,362 lb, 0–60 mph and quarter-mile entries. Its visible table omits 0–100 mph. The [MotorTrend test](https://www.motortrend.com/reviews/1996-porsche-911-turbo) supplies the fourth interval and every 10 mph split from 30 to 140 mph. Its 1995 test is separate from Weissach.net’s 1997 annual entry. We excluded the [Elaborare comparison](https://static.elaborare.com/pdf/porsche_996-993.pdf#page=1) because its 993 had modified turbos, exhaust, ECU and spoiler despite the stock specification box.

The [Swiss 1PF316 reference](../../job/profile.json) uses the stock 300 kW M64/60. The nominal simulation assumes 1,670 kg, 18-inch summer tyres, a 6,250 rpm change point and 0.25 s torque interruptions. The period vehicles differ by market and possibly load, gearing, tyres, weather corrections and shift strategy. A published kerb weight cannot establish the running mass of the test car. All comparisons use the frozen trace without changing the model.

## Which part of the run needs attention?

| MotorTrend interval | Test | Model | Model minus test | Residual bounds* |
|---|---:|---:|---:|---:|
| 60–130 mph | 12.5 s | 13.15 s | +0.65 s | +0.39 to +0.77 s |
| 130–140 mph | 4.8 s | 4.07 s | −0.73 s | −0.84 to −0.19 s |
| 60–140 mph | 17.3 s | 17.22 s | −0.08 s | −0.19 to +0.32 s |

The simulated final shift begins at 134.89 mph. The source does not establish the actual change point. Boost recovery, gearing and road load remain competing explanations. The 110–120 mph interval also shows a +0.22 s difference within fifth gear. Record speed, engine rpm, gear and boost against a common clock to distinguish these effects.

\* Linux or Mac with Python 3.9+ can run `python3 compare.py` from this folder. The script verifies the original SHA-256, regenerates the CSV and prints the speed checks below. It subtracts cumulative times within each test, assuming a common timing origin. This excludes the launch time and still includes shifts. For each threshold it interpolates linearly between the first rising pair of model samples, converting 1 mph to 1.609344 km/h. The bounds allow ±0.05 s rounding at each published event and any crossing between the bracketing samples. They exclude timing bias, transcription errors, differences in test conditions and uncertainty in the model parameters. They cannot quantify physical accuracy. Overlapping intervals share measurements.

## Secondary check using the published quarter-mile speed

Use the primary Car and Driver times to start the clock at 60 mph. Their quarter-mile finish arrives 8.6 s later at a reported 114 mph. At that elapsed time, the model reaches **111.90 mph**. Allowing for the same timing rounding and the pair of model samples bracketing 60 mph gives 111.37–112.37 mph using linear interpolation. An alternative speed averaged over the final 66 ft of that simulated interval gives 111.00 mph, following the [NHRA speed-trap definition](https://www.nhra.com/nhra-101/nhra-glossary). The article does not specify this convention. MotorTrend gives 113.1 mph at +8.4 s versus 111.00 mph model point speed and 110.07 mph over 66 ft.

This checks speed at an aligned elapsed time. Distance before 60 mph and the test protocol remain unknown, so it cannot predict a standing quarter-mile time or establish the actual exit speed of a Swiss car.

## Where the energy goes

Energy balance by phase (`balance.csv`) · [Recompute with Python](energy.py) · Scenario inputs (`../../gpu993/inputs.json`)

From 39.83 to 255 km/h, the wheels deliver **6,706.78 kJ** in the simulation. The 6th gear portion accounts for 65.5% of all aerodynamic work. The small overall numerical discrepancy only checks consistency with the assumed forces and inertia.

| Destination of wheel work | kJ | Share |
|---|---:|---:|
| Gain in kinetic energy including equivalent rotation | 4,332.53 | 64.60% |
| Air resistance | 2,029.13 | 30.25% |
| Rolling resistance | 345.07 | 5.15% |

Run `python3 energy.py` here. The script checks the original files against their manifest (`../../gpu993/SHA256SUMS`), reads case 3280 and integrates the forces over each of the 444 distance increments by trapezoidal quadrature. Each G row covers engaged drive in one gear. Each S row covers a full open-clutch interval, including the steps into and out of the zero-gear samples. Tractive work is zero throughout each interruption. The five shifts span 1.25 s and 47.16 m, with a combined 52.00 kJ decrease in effective kinetic energy. These road loads are already in the totals.

The mapped work is the potential crankshaft work along the simulated distance under the full torque curve, computed with the overall gear ratio and rolling circumference. It is cross-checked by integrating torque times engine angular speed over time. At fixed 85% efficiency the delivered crank-equivalent work is wheel work divided by 0.85. Its difference from wheel work is the implied 1,183.55 kJ drivetrain loss. The remaining 27.57 kJ of the 7,917.90 kJ mapped potential is unused because the modeled grip limit binds throughout first gear. This margin represents foregone work. Neither tyre slip heat, clutch heating, engine work while disconnected nor fuel consumption can be recovered from the trace.

For an independent endpoint check, use half the effective mass times the change in squared speed. The effective mass is 1,670 × 1.06 = 1,770.2 kg. Wheel work less drag, rolling resistance and this kinetic gain leaves **+48.83 J** (0.00113% of the gain). A second integration of net power over time recalculates the road loads from speed and yields **−9.70 J** relative to the same gain. Both residuals reflect sampling and numerical integration. Every CSV energy column uses kJ except `residual_J`, which uses joules.

## Can the final shift explain the 130–140 mph discrepancy?

**None of the nine simulated 5th-to-6th shifts closes the gap.** The slowest 130–140 mph result is 4.429 s at 6,250 rpm with a 0.45 s interruption. That still leaves a 0.371 s shortfall relative to [MotorTrend’s 4.8 s interval](https://www.motortrend.com/reviews/1996-porsche-911-turbo), larger than the ±0.10 s allowance for rounding of the two published times. This conclusion applies to the tested combinations and the original model. Actual shift duration, boost recovery and test conditions remain unknown.

| Change point | Entry speed | 120–130 mph, seconds | 130–140 mph, seconds |
|---|---:|---:|---:|
| 5,750 rpm | 124.09 mph | 3.297–3.782 | 3.813 |
| 6,000 rpm | 129.49 mph | 2.936–3.445 | 3.813 |
| 6,250 rpm | 134.89 mph | 2.651 | 3.888–4.429 |
| Published interval | Unknown | 2.8 | 4.8 |

Run [shift.py](shift.py) with `python3 shift.py` to reproduce shifts.csv (`shifts.csv`). The script tests 0.15, 0.25 and 0.45 s torque interruptions at each change point. The delta columns subtract the published interval from each simulation. It holds case 3280 and all earlier shifts fixed. Every case is already in fifth at 120 mph, so the calculation can start at that crossing. At the two lower change points, sixth gear engages below 130 mph. The pause therefore affects only the first interval.

The calculation uses the first upward crossing of each speed. It integrates effective mass divided by net force over speed, using the analytic inverse hyperbolic tangent on each linear torque segment with quadratic drag and constant rolling resistance. During the interruption it solves the same coast equation with zero tractive force. The grip limit never binds in these gears. All engaged speeds stay within the archived torque map. At the nominal 6,250 rpm and 0.25 s, the two intervals differ from interpolation of the original drive by 0.004 ms and 0.041 ms respectively. An independent numerical midpoint check reproduced both intervals within 0.001 ms in each case. No coefficients were fitted.
