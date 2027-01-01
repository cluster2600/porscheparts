# 993 Turbo · 240 A drive interface

**The model's original V-belts line up. The replacement serpentine drive remains open.** Changing the generator rating alone cannot determine the replacement pulley, tensioner or speed at idle. The 240 A option uses the old alternator housing as a space reference. No measured shaft, shims or mounting coordinates were assigned to the new unit.

Measured display values (`drive.json`) · Belt clearances (`drive-clearances.csv`) · Alignment sensitivity (`drive-sensitivity.csv`) · Speed cases (`drive-rpm.csv`) · USD guides (`drive.usda`) · [Reproduce](drive.py)

## Existing geometry

With guide display enabled, **/Turbo/Drive240** marks the old fan plane in blue, alternator plane in amber and shaft axes in green. Coordinates below use the vehicle frame in millimetres, X forward, Y left and Z up. More negative X is farther aft.

| Reference | Belt centre X | Crank outside face X | Driven outside face X | Face offset |
|---|---:|---:|---:|---:|
| Cooling fan | −2969.773 | −2976.773 | −2976.773 | <0.001 mm |
| Alternator | −2987.773 | −2994.773 | −2994.773 | <0.001 mm |

The two 18 mm-separated belt planes serve independent grooves. Both crank and driven pulley faces line up within each plane. The lower shaft is at Y 0, Z 392.917 and the upper at Y 0, Z 621.917. Both axes run parallel to X over a modelled spacing of 229 mm. The near-zero differences reflect how the [display geometry](../993-turbo-intake-20261230/accessories.md) was constructed. They carry no physical precision.

The check reads the original vehicle mesh (`../993-turbo-hvac-20261230/Base.usdc`) in world space, splits its connected components, fits the shaft directions from the centres of the two end rings, then compares the negative-X flange faces and inner-face midpoints to the belt edges' midpoint. It checks no transforms in these groups vary over the replay. The maximum midpoint discrepancy is 0.000015 mm. A triangle-distance screen against the frame-zero vehicle excludes the two loops themselves and their own pulley group. All pairs within 40 mm by box distance are recorded. The closest is the recovery pump at 8.30 mm. These reference gaps do not clear any replacement belt, idler, cable, guard or moving tensioner.

A hypothetical 1 mm step over the modelled 229 mm centres corresponds to 0.250° of lateral slope. Independently, 0.25° of tilt projects to 1.00 mm over that distance. These are geometric sensitivities only. No permissible tracking error, shim thickness or loaded deflection is inferred.

## Evidence and load path

- The Turbo handbook, PDF p. 124 (P993-Manuel de Bord.pdf) lists 9.5 × 760 La for the fan, 9.5 × 753 La for the original alternator, 115 A / 1,610 W and a 6,720 rpm engine limit. La is the outer length. The display solver approximates it as a pitch length. PET, pp. 78–79 (pet-993-en.pdf) includes M64.60 housing 993 106 667 50 and both alternator belt versions. [Porsche bulletin 7/97a](https://members.rennlist.com/geolab/Pulley%20update%201997-06.pdf#page=1) specifies the revised Turbo 757 mm belt with pulley halves 993 106 268 01 and retains 2.68 to 1. The installed revision is unknown.
- [Classic Retrofit](https://www.classicretrofit.com/products/porsche-964-993-240a-high-output-alternator) describes its 240 A casing for 964 and 993 fan housings, recommends a tensioned serpentine conversion and quotes idle output above 100 A. It directs standard twin-pulley and RS drives to the 175 A option. The 240 A rating has no published hot curve at a confirmed 993 Turbo pulley ratio in the sources checked.
- [Clewett's 993 conversion](https://www.clewett.com/index.php?main_page=product_info&products_id=134) uses a common belt and spring tensioner. It flags lower alternator speed and conditional spacer 1001-68 for straight-bladed Turbo fans. The actual fan type and compatibility with the 240 A rotor need confirmation. Its installation sheet (clewett-964-993-serpentine.pdf) replaces the fan hub and belt sensor, requires a tensioner seat change, and checks alignment from the crank outer face with pulley shims. It supplies no common dimensional datum for this combination. Keep the original warning function until an alternative belt-loss detector is validated.
- The proposed torque path is crank hub through the belt to the replacement fan pulley, fan and generator rotor. Belt reaction passes through the idler pivot and bracket into the engine. Rotor loads return through the alternator bearings, housing and strap. Check the pulley shoulder offsets and groove profile, shaft engagement, fan depth, tensioner pivot and swept arc against the carrier and recovery pump, belt wrap and pretension, bearing load and fan/rotor speed limits. Verify the exact fan housing and mounting pads, B+ terminal clearance and return path before release.

## Charging sensitivity

At the [1997 Turbo idle reference](https://charm.li/Porsche/1997/911%20Turbo%20AWD%20F6-3600cc%203.6L%20SOHC%20Twin%20Turbo/Repair%20and%20Diagnosis/Powertrain%20Management/Tune-up%20and%20Engine%20Performance%20Checks/Idle%20Speed/Specifications/) of 800 ±40 rpm, the original 2.68 ratio would turn 2,144 rpm at the midpoint. A common drive hypothetically retaining the twin's illustrative 1.80 fan ratio would turn only 1,440 rpm there, 33% slower. At 880 rpm the two speeds are 2,358 and 1,584 rpm. The 880 ±20 rpm A/C request is a separate case. No DME idle-up is assumed from the electric controller. The two ratios cannot both hold with a rigid common hub.

With the VA15 allowance, 139 and 164 A at 14 V require 1.95 and 2.30 kW of electrical output. At 800 rpm this implies at least 23.2 and 27.4 N·m at the crank, or 35.7 and 42.2 N·m at an illustrative 65% net efficiency, before driving the cooling fan. The estimate assumes that current can be generated. No belt tension or hot-idle pass follows from it. Measure speed, voltage, loaded current and temperature together, including compressor start and fan operation. Repeat with the actual belt manufacturer’s tracking and tension limits.

Run `python3 -B drive.py` in this directory to verify the three PDF hashes and source USD, recover both planes and regenerate the reference outputs. The diagnostic layer also passed OpenUSD 26.11 validators and an isolated trial-to-factory variant switch. No physical hardware test was run.
