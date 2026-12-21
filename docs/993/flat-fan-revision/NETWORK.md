# Sealed 993 cooling circuit

At 45 °C and 6,500 engine rpm, the 120 Pa inlet assumption gives **2.072 m³/s** at the fan and **0.341 kg/s** through the weakest assumed fin path. The plain split control gives 2.085 m³/s and 0.337 kg/s respectively. The guide improves the weakest branch by about 1% in this model, less than the largest port change between the finer CFD grids. The installed gain remains unresolved.

## How the calculations connect

- The [intake CFD](intake/results.json) imposes **1.99028 m³/s fresh air** at 1.1095 kg/m³. Mouth losses at 8, 6, 5 and 4 mm are 146.54, 124.24, 111.71 and 96.52 Pa. The last change of 15.74% exceeds 3%. Use 80, 120 and 160 Pa at that reference point as sensitivities. None is a calibrated coefficient.
- The [guided shroud CFD](baffles/README.md) independently imposes **2.36608 m³/s**. Its 6 mm port flows and 2,544.86 Pa pressure demand including inlet kinetic head feed the [existing branch model](../flat-fan-installed/thermal/README.md) with 25% outlet kinetic pressure recovery. It retains 10% bypass, 250 Pa nominal fin loss at one sixth of the shroud test flow, and the previous road and thermal assumptions. Equal heat allocation at track duty splits 110.325 kW six ways. The port labels identify locations only.
- The network solves for its own operating point. With the lid sealed, cooler carryover and hot return both set to zero, the full fan flow crosses the inlet at ambient density. Replace the prior bay term with `p_ref × (rho / 1.1095) × (Q / 1.99028)²`. The existing window input adds only the difference in resistance coefficients. The code checks that sum against the replacement loss for every root.
- The [drive](drive/README.md) turns the fan at 0.9375 times engine speed. Divide shaft power by 0.97² for belt and bevel losses. Reserving 9,053.04 W of 15 kW for the independent cooler circuit leaves 5,946.96 W for this drive. Adding that reserve is budget accounting only.

## Track sensitivity at 45 °C

At 250 km/h, the fan turns at 6,093.75 rpm. Inlet loss varies with the solved flow. The six rates below are **conditional post-bypass mass flows** in kg/s.

| Reference Pa | Solved Pa | Fan m³/s | Shaft W | Drive W | L1 | L2 | L3 | R1 | R2 | R3 |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 80 | 87.59 | 2.08255 | 5013 | 5328 | .34906 | .34903 | .34407 | .34838 | .34661 | .34238 |
| 120 | 130.00 | 2.07158 | 5032 | 5348 | .34722 | .34719 | .34225 | .34655 | .34479 | .34058 |
| 160 | 171.53 | 2.06076 | 5050 | 5367 | .34540 | .34538 | .34047 | .34473 | .34299 | .33880 |

All 45 nominal pressure balances have roots. **33 pass** the stage and drive checks. Idle and traffic at 120 and 160 Pa fall outside the stage envelope at all three temperatures, accounting for 12 rejected roots. Peak nominal drive demand is 5,825 W. [network.json](network.json) gives rpm, flags, diagnostic roots and each passing branch result. Rejected cases have null branch rates and head temperatures.

At 45 °C track duty, applying the previous 6 mm bay losses of 452.31 and 1,130.85 Pa as inlet stresses gives roots of 1.985 and 1.837 m³/s outside the usable stage range. With the new 120 Pa reference, removing fin resistance hypothetically gives 2.116 m³/s. Raising it to 500 or 1,000 Pa rejects both roots. No fin modification is established.

**The cooler misses its target.** In [trial order](cooler/thermal.json), predicted charge temperatures at 45 °C ambient and the reserved cooler power are 72.16, 71.67, 69.56 and 73.45 °C against 59 °C. Input SHA-256 is `51eb02f6b870add7c0270bc1f72dcd1aa4f37a7811f998db84ccb6abd8e27141`. Fin pressure, leakage, heat transfer, transmission efficiency and the sealed routing still need physical characterization. Neither circuit is validated on an engine.

## Replay

Use the earlier matrix Python environment from the repository root. The first command checks the saved split track case before and after evaluation. The second comparison independently checks the entire original matrix.

```sh
out=$(mktemp -d)
python3 docs/993/flat-fan-revision/network.py > "$out/network.json"
cmp "$out/network.json" docs/993/flat-fan-revision/network.json
python3 docs/993/flat-fan-installed/thermal/matrix.py > "$out/baseline.json"
cmp "$out/baseline.json" docs/993/flat-fan-installed/thermal/results.json
```
