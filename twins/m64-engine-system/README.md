# 993 Turbo M64/60 engine validation

**F6 is blocked before preregistration** for [#531](https://github.com/cluster2600/porscheparts/issues/531)
as of 20 December 2026. No outside campaign, signed plan, identified specimen
or physical holdout is recorded. The [programme](program.json) covers model
years 1995–98. All eight zones remain `F0_reference` at `fc1453a6`.

## Evidence missing by zone

The [twin register](../../catalog/twins/twin-993-m64-engine-system-0001.json)
marks all five interfaces `missing_data`. The crank axis and flywheel plane
are provisional. No zone can progress beyond F1 until the common engine
frame is measured ([#526](https://github.com/cluster2600/porscheparts/issues/526)).
The [common-frame measurement request](metrology/common-frame.md) links the
five interfaces to the mount, intercooler bracket and piston gallery studies.
Each claimed zone needs its own admitted F2 interfaces and independently
reviewed F4 numerical case before an F6 comparison.

| Zone | Missing basis for a comparison on the same specimen |
|---|---|
| `M64-Z-HD` head | `IF_HEAD_BASE_LEFT`, head and gasket datums, and temperatures at identified locations. The 935 proxy and four-valve study cannot establish the production head. |
| `M64-Z-VT` valvetrain | Cam lift and phase, moving masses, spring curves and hot clearances for the observed cycle. |
| `M64-Z-CC` crankcase | `IF_CYL_BASE_SEAL`, cylinder spacing and deck height, plus pressure histories tied to crank angle. |
| `M64-Z-TR` turbocharging | `IF_TURBO_EXHAUST_LEFT` and `IF_TURBO_EXHAUST_RIGHT`, matched K16 maps and bank-specific airflows, pressures, speeds and charge temperatures. |
| `M64-Z-CL` cooling | `IF_FAN_SHROUD_CLEARANCE`, belt and fan configuration, actual air delivery, bypass and temperature rise. The [fan campaign](../993-turbo-cooling-fan-operational-f0/external-campaign.md) covers a single slice. |
| `M64-Z-OL` oil | Pump and relief characteristics, oil flows, pressure references and inlet and outlet temperatures. |
| `M64-Z-EX` exhaust | Manifold and wastegate interfaces, bank-specific backpressure, temperature and flow. |
| `M64-Z-ASM` assembly | [Measured assembly](https://github.com/cluster2600/porscheparts/issues/556), mount load paths, accessory state and synchronised shaft torque, speed, power and fuel flow. |

The [virtual bench](../../models/simulation/m64-virtual-bench/README.md)
fits public anchors by construction. Its [input gaps](../../models/simulation/m64-virtual-bench/inputs-gap.md)
remain relevant, but its historical fan flow and ratio cannot be used as
Turbo observations. See [CTR-0007](../../catalog/registers/contradictions.json).

## What must be frozen before any external campaign

1. Bind one anonymous specimen, configuration and component revisions to
   measured station frames, transform uncertainties and evidence hashes.
   Separate stock and modified cases. Record a lawful contributor and
   explicit licence under [ADR 0019](../../docs/decisions/0019-accept-contributed-measurements.md).
   The project neither conducts nor commissions the test.
2. Require a professional review of sourced loads, operating envelope,
   safety plan, abort limits and stop authority. Freeze channel IDs, units,
   calibration validity, sampling, synchronisation and uncertainty, including
   shared errors. No operating point or limit is approved.
3. Assign complete runs to calibration or sealed holdout before collection.
   Record case IDs, windows, repeats, required channels, exclusion rules and
   acceptance limits for residuals and conservation. Freeze model and fitted
   parameter hashes before independent release of holdouts.
4. On lawful receipt, verify hashes against private originals, calibration,
   timestamps and case separation. Compare predictions minus observations
   by zone and operating point. Check mass and energy balances, distinguish
   measured from derived power and report measurement, model and numerical
   uncertainty separately. Preserve aborts, missing channels and failed limits
   with their causes. Publish only sanitised evidence links and signed verdicts.

Only independently accepted zones and conditions can receive F6. No vehicle,
safety or manufacturing approval follows.
