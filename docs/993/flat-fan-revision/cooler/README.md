# Two side intercoolers for the air-cooled 993 Turbo study

**Keep the central fan opening, reject this core pair for the assumed
750 PS hot duty.** At 45 °C and 9.053 kW cooler shaft power the lowest
calculated charge outlet among 189 fin designs is **71.31 °C**. The
target is 59 °C. Lower duct losses alone do not close this gap.

## Geometry and missing interfaces

The [independent contract](../../../../twins/993-installed-cooling-f1/interface-contract.json)
still has no measured wing, service envelope or charge connections.
The assumed pressure forces and hose reactions need supported tanks.
Core mass and vibration loads need surveyed engine or body attachment
points and flexible couplers across moving interfaces. Their locations,
fasteners, allowable motion and rated loads remain unknown. This is an
installation study. No functional attachments have been created.

[Program.cs](Program.cs) replaces the five previous centre-mounted bodies
with 11 PicoGK solids. All coordinates are in mm in the
[split assembly frame](../../flat-fan-installed/geometry/README.md).

* Each core is a 317.4 × 470 × 180 porous-envelope placeholder at
  X ±372, Y 0, Z 400. The analytical model resolves channels separately.
  The pair provides 0.2984 m² of frontal area versus 0.5597 m² previously.
  The cores extend to Z 490, **190 mm over** the original shared-height
  hypothesis. The collars reach Z 508, leaving 2 mm to the trial lid.
* Cooling air enters the two lid grilles. Short collars surround each
  core's upper face. Underneath, hollow ramped pans drop below the
  intake-runner height only outboard of the shroud. Their passages
  reach X ±548 at Z 232 on the two original side apertures. These
  openings now exhaust cooler air. The engine fan gets a separate
  central feed. The two 2 mm end gaps require seals. No leakage, blower
  housing, installation travel or exhaust re-ingestion has been modelled.
* The hot path starts at two 80 mm bore stubs pointing down at
  X ±372, Y −282, Z 236. Each tank feeds its bank along +Y. Two tanks at
  Y +282 turn downward to a hollow collector with 55 mm bend radii
  and a shared 113.14 mm bore at X 0, Y +282, Z 150. The collector
  comes within 7.45 mm of the trial rear wall. Turbo and throttle hoses,
  joint details, ribs, top and bottom seals and their losses still need
  design. The nominal tank faces at Y ±235 are about 0.09 mm away from
  the core on the 2 mm grid. No pressure boundary is established.

[Readback](inspect_pack.py) removes collapsed faces and reopens the
output meshes. Each is a closed, positive-volume, single body. Cross
sections confirm both inlet and outlet stubs, the collector outlet
and two discharge apertures within 2% of their respective nominal
areas. [Geometry results](geometry.json) check the new solids against
the 41 retained objects in the prior private assembly. Bounding boxes
separate the bodies. The ramp uses two face sets to distinguish the
deep outer drop from the high inner floor. Only the narrow central
collector outlet overlaps the pan range in Y and lies between the
pans in X. These checks omit the new drive and lid, which belong to
the assembly review. Voxel pitch equals the smallest reserved gaps.

## Thermal test

[thermal.py](thermal.py) verifies the input hashes from the
[hot-weather study](../../../../twins/993-intercooler/750-hp/hot-weather/README.md)
and reproduces its original 45 °C point before comparing layouts.
The upstream model has no measured fan map or calibration. It assumes
0.62 kg/s charge, pressure ratio 3, 65% compressor efficiency, a 5 K
inlet rise and zero recirculation. The 45 °C compressor discharge is
233.32 °C. The initial charge target requires 109.16 kW of heat rejection.

Each bank has 33 tubes with 3 and 6 mm gaps, 0.4 mm walls, 0.15 mm
offset fins and 10 mm strips. Parallel banks use the historical mixed
crossflow estimate. The aggregate doubles the cold channels counted
per core. The historical area calculation counts one additional cold
fin per gap at the shared seam. Both physical cores remain separate.

The nominal 32 grille slots (300 × 25, R4) give 0.23956 m². A check of
the revised lid mesh at Z 520.1 gives 0.23940 m². The two discharge
sections at |X| 541.1 give 0.08590 m² combined. The baseline loss
coefficient of 3 is apportioned as 1 at the lid and 2 at the exits.
The equivalent area satisfies 3/A² = 1/A_lid² + 2/A_exit². This retains
the old ambient-density reference. It does not resolve the hot exhaust
density, bends or the pressure on the vehicle sides. The inlet CFD is
a separate circuit. This cooler calculation uses correlations only.

| 45 °C, high charge flow | Prior | Side packs | Side packs |
|---|---:|---:|---:|
| Hot / cold pitch, mm | 1.5 / 3 | 1.5 / 3 | 1.5 / 2.5 |
| Core-only analytical mass, kg | 33.27 | 21.50 | 22.46 |
| Shaft power reserved for cooler, kW | 9.053 | 9.053 | 9.053 |
| Cooling air, kg/s | 4.880 | 2.649 | 2.560 |
| Total required cooling pressure, Pa | 1,154 | 2,033 | 2,096 |
| Charge loss, kPa | 4.53 | 7.06 | 7.04 |
| Heat rejected, kW | 109.16 | 100.92 | 101.22 |
| Charge outlet, °C | 59.00 | 72.16 | 71.67 |

In the last column the lid, core and discharge consume 51, 1,244
and 800 Pa respectively. Halving both duct coefficients gives 69.56 °C.
Forcing 59 °C at baseline losses would require about 55 kW in the model,
well beyond the hypothetical speed limit. Do not size a blower from
that extrapolation. At 35 °C the same pitch gives 60.36 °C at the power
allocation. Under half losses at 35 °C it reaches 58.33 °C.

[24 thermal cases](thermal.json) compare fixed shaft, fixed speed and
target temperature under two ambient conditions and four pitch/loss
settings. Combined shaft figures in those records retain the historical
engine fan assumption. Use only the separate cooler demand for a revised
power balance. The comparison uses the dedicated hot-weather screens.
It does not satisfy the older 500 Pa core benchmark.

### Changing pitch or charge duty

[pitch.py](pitch.py) sweeps hot pitch 1.4–2.2 and cold pitch 1.8–3.8 mm
in 0.1 mm steps inside the same pack. At the fixed shaft allowance it
also solves for the charge mass flow at 59 °C, keeping compressor ratio
and efficiency unchanged. All [189 trials](pitch.json) pass the inherited
correlation, charge loss and hypothetical speed screens at both points.
The best high-load outlet uses 1.4 / 2.4 mm pitches, yielding 71.31 °C
and 101.45 kW rejection. At 59 °C the tested duty range is 57.29–64.05 kW.
The upper end occurs at 1.4 / 3.4 mm and 0.364 kg/s charge, versus
0.620 kg/s requested. These are model roots, with no direct conversion to
allowable engine power. Recover core area or relocate cooling capacity
outside this constricted side volume before revisiting pitches.

### How much area could recover the 59 °C target?

[Separate sizing calculation](resize.py) at 45 °C, 0.62 kg/s charge and
9.053 kW cooler power varies only the number of tubes per bank, retaining
the 470 mm hot length, 180 mm depth and 1.5 / 2.5 mm pitches. With
downstream suction and zero recirculation, target mass flow is independent
of duct losses. Deduct the core drop from shaft power times efficiency
divided by hot exhaust volume flow. Spend the remainder on inlet and exit
losses at K = 1 and 2 respectively. Every [trial](resize.json) uses the
same correlation and charge-loss checks. The model rechecks shaft power,
temperature and speed at the resulting equivalent area.

The current 33 rows need 29.69 kW even with no duct loss. Of 33–72 rows,
58 is the first with positive duct allowance. That span of 562.4 mm cannot
fit even diagonally across the 325 × 272 mm side space at fixed Y orientation
(424 mm diagonal before duct and core depth). No trial works with the
0.08590 m² side exit. For an independently mounted package with equal inlet
and outlet areas capped at 0.35 m² each, 65 rows first meet the target.
This means **0.593 m² total active face, 44.40 kg of core pair and at least
0.3364 m² each** for inlet and exit. Keeping the current 0.23956 m² grille
and a maximum 0.35 m² exit needs 68 rows, 0.621 m² face, 46.46 kg and
0.3436 m² exit. Both are unplaced sizing examples. Support, headers, routing,
blower and losses still need verification. No layout or mounting change is
implied by these mathematical thresholds.

## Private CPU replay

Use .NET 9.0.319 with PicoGK 2.3.0, Python 3.12, NumPy 2.2.6,
trimesh 5.1.0, OpenUSD 25.11 and SciPy 1.17.1, from the repository
root. Set BAY to the original private bay.usdc. Leave assertions on.

```sh
set -eu
D=docs/993/flat-fan-revision/cooler
O=$(mktemp -d)
mkdir "$O/build"
cp "$D/Program.cs" docs/993/flat-fan-shroud/Shroud.csproj "$O/build/"
dotnet build "$O/build/Shroud.csproj" -c Release
dotnet "$O/build/bin/Release/net9.0/Shroud.dll" "$O/raw"
python3 "$D/inspect_pack.py" "$O/raw" "$BAY" "$O/final" > "$O/geometry.json"
python3 "$D/thermal.py" > "$O/thermal.json"
python3 "$D/pitch.py" > "$O/pitch.json"
python3 "$D/resize.py" > "$O/resize.json"
for name in geometry thermal pitch resize; do diff -u "$D/$name.json" "$O/$name.json"; done
```

All four receipts reproduced byte for byte on the study host. Keep
the mesh outputs in private storage.
