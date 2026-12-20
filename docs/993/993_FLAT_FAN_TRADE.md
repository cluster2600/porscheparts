# 993 horizontal fan | First blade and packaging screen

Start with two seven-blade candidates, 270.492 mm for mass and 300 mm for
flow. Keep the nine-blade [F0](993_FLAT_FAN_ROTOR_F0.md) as control. The
330 mm row gains only 0.009 m³/s over 300 mm and doubles the blade volume.
Its abrupt chord change warrants inspection before any loft.

![Section and resistance comparison](../../parts/993-eng-flat-fan-rotor-we43-f0-0001/evidence/flat-fan-trade.png)

## What the model predicts

Assume the M64/60 Turbo programme pending vehicle identification. Reserve
9,053 W of the 15 kW [hot-weather budget](../../twins/993-intercooler/750-hp/hot-weather/README.md)
for the separate intercooler fan. Use the remaining 5,947 W at the engine
fan shaft. Only the budget transfers. F0 uses 80 °C air, a bellmouth, a
2 mm gap, an idealised generic stator with losses, and an inferred engine
resistance of 2,155 Pa at 2.34 m³/s. No transmission loss or leakage to
the bay is charged. Each point allows its own speed, as a design comparison.

| Rotor | rpm at nominal load | Flow at 80 / 100 / 120% resistance (m³/s) | Blade volume (cm³) |
|---|---:|---:|---:|
| F0 control | 5717 | 2.479 / 2.318 / 2.189 | 75.2 |
| 270.492 mm | 6960 | 2.484 / 2.321 / 2.192 | 42.6 |
| 300 mm | 6729 | 2.538 / 2.365 / 2.229 | 82.4 |
| 330 mm | 7142 | 2.546 / 2.374 / 2.238 | 173.6 |

The 300 mm model exceeds the control by 2.0% at nominal resistance. This
difference could disappear with realistic stator loss or duct leakage.
Removing the stator reduces the compact candidate to 2.131 m³/s. Neither
larger finalist returned an admissible nominal point without it. Prioritise
stator design and the six individual cylinder flows before further ranking.

## Mass sensitivity

Estimated grams for all seven blades using integrated section areas at
constant shape. Each density is a scenario. The blade roots, hub, inserts,
finish and fasteners require separate geometry. A change of material changes
the required thickness, so this table cannot select a material.

| Candidate | Assumed kg/m³ | Compact (g) | 300 mm (g) |
|---|---:|---:|---:|
| Aramid/epoxy (Kevlar family) | 1380 | 59 | 114 |
| Carbon/aramid epoxy | 1480 | 63 | 122 |
| Carbon/epoxy | 1580 | 67 | 130 |
| WE43 magnesium | 1840 | 78 | 152 |
| AlSi10Mg | 2670 | 114 | 220 |
| Ti-6Al-4V | 4430 | 189 | 365 |

Treat a composite blade and metallic hub as a separate joint design.
Compare laminate orientations, resin temperature limits, impact damage,
insert pull-out and isolation against process-specific metal fatigue data.
Measure inertia and balance on the complete assembly. A 43% blade volume
saving on the compact design would remove about 60 g in WE43, around 6%
of the original 1.028 kg CAD rotor if everything else stayed unchanged.

## Installation and validation

The [935 joint](../../twins/935-horizontal-fan-cad-twin/COMPONENT_REVIEW.md)
remains unseated in the trial. The inherited dogs and bosses do not establish
shaft compatibility. Capture crank axis, pulley planes, case bosses and
fasteners, belt tensioner, alternator relocation, deck lid, intake and
intercooler, outlet seals on both banks and engine movement in one frame.
Trace torque through pulley, belt, shaft, flex coupling, angle drive and
hub. Return rotor thrust and belt loads via bearings and carrier to case.
Measure each seat, retention and running clearance before modelling mounts.

If the [300 mm space assumption](../../twins/993-intercooler/750-hp/architecture/assumptions.json)
is shared vertically with the 150 mm cooler and 78.43 mm F0 rotor,
only 71.57 mm remains for everything else. This is a stack sensitivity.
The cooler space may be separate. The new rotors have no verified axial
envelope. Minimum throat diameters at the assumed gap are 274.492, 304
and 334 mm, before wall or motion allowance.

Next, loft and inspect the shortlisted sections in PicoGK, check root blends,
pitch clearance and the new stator, then compare six-port delivery and
shaft torque by CFD and instrumented bench. Include a fixed drive ratio,
hot deflection, modes and fatigue before a reviewed spin test.

## Replay

From the repository root with NumPy and Matplotlib installed, run

```sh
part=parts/993-eng-flat-fan-rotor-we43-f0-0001
python3 "$part/source/flat_fan_trade.py"
python3 "$part/source/plot_flat_trade.py"
python3 -m unittest discover -s tests -p 'test_993_flat_fan*.py'
```

The script checks the F0 CAD receipt and regenerates the 11 reference
sections before sampling 4,860 parameter combinations. It varies diameter,
blade count (7, 9, 11, 13, 15), design speed, flow factor, vortex exponent
and initial chord limit. It rejects 1,080 design speeds, 645 design-flow
cases, 889 final axial projections and 755 operating cases. The control
itself reaches 51.08 mm of projected chord after angle adjustment, above
the 50 mm screen. The screen checks station chords only.

The remaining 1,491 cases meet the model checks at three resistances.
For each, solve the pressure balance, scale speed by the cube root of the
power ratio and re-evaluate pressure and power. Reject stall, collapsed
stations and tip speeds above the study ceiling of 128 m/s. The
[results](../../parts/993-eng-flat-fan-rotor-we43-f0-0001/evidence/flat-fan-trade.json)
retain 25 trade-offs between minimum flow and blade volume plus the best
minimum-flow design at each diameter. These are numerical hypotheses.
