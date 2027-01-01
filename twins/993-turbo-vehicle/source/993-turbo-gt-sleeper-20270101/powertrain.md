# GT-Sleeper · six-throttle induction

The [brief](https://porschefanatics.com/projects/993-turbo-gt-sleeper/) calls for compact electronic individual throttles under the original Turbo lid. In the upgraded vehicle, inspect **/Turbo/Engine/SleeperInduction**. Hide the body and overhead intercooler to see both banks.

The standard twin keeps the M64 reference cranktrain. The combined GT variant adds a [103 × 80 mm bore and stroke study](../993-turbo-gt-clearance-20270101/mechanism.py) with revised crank throws, webs, piston and liner geometry, rod and piston motion, a single-mass flywheel and a sprung clutch hub. Its six-cylinder swept volume is 3,999.5 cm³ by calculation. The induction-only check below uses the original M64 reference frame. The 650 hp target, response and mechanical compatibility remain unverified.

[Source](powertrain.py) · Geometry and checks (`powertrain.json`) · Contact list (`powertrain-checks.csv`)

## What changes

- The two charge matrices and original centre outlet remain in place. An open distributor at the underside of the centre outlet feeds two transverse branches and hollow, rounded low-profile plenums. Each plenum has a feed opening and three bottom openings for its throttle bodies.
- Six curved runners terminate on six existing head-port centres. The 45 mm butterfly class lies within the [Adapt Motorsport electronic throttle options](https://adaptmotorsport.com/products/individual-throttle-body-kit-electronic-for-classic-porsche) and the [AT Power 964/993 induction range](https://atpower.com/product/porsche-964-993-throttle-installation-efi-kits-with-ecu-engine-harnesses-and-base-map-package-model-years-1989-1998/). The chosen dimensions and combination are trial geometry. Neither listing establishes Turbo fit, boost capability or suitability at the proposed output.
- Separate barrel shells, flange collars, spindle and blade assemblies, link shafts and two drive volumes illustrate the space required. The blade pose is static. No control calibration, gear train, actuator redundancy or fault recovery has been established.
- The stock throttle, idle hardware, manifold, meter and associated selected fittings are disabled by the variant. A plain tube occupies the meter run. The sender and its seal move to a trial location on the left plenum. Speed-density operation still needs pressure and temperature sensing, a defined pressure reference, a validated calibration and a reworked loom.

## Scope and checks

Run `../../.venv-check/bin/python -B powertrain.py` in this folder. The test uses a temporary edit layer on the hash-checked metric source (`../993-turbo-winter-20270101/Base.usdc`). It verifies the 36 new render meshes for closed, positive and consistently wound geometry. It checks the six local reference centres against the existing head mesh. The [prior engine layout](../993-turbo-intake-20261230/systems.py) supplies the estimated 118 mm pitch and 59 mm bank stagger. No exact-variant mounting pattern is inferred.

The collision table compares the proposed induction meshes to nearby **inherited** mesh groups at frame zero, excluding the deleted A/C assembly. It retains near pairs and specific overhead and charge references. Each row gives the nearest model surface per inherited group. Triangles can detect surface crossings, not containment in a solid. This check does not test moving clearances, the new meshes against each other, port sealing, flow or the structural integrity of any connection.

| Model pair | Minimum indicated gap |
|---|---:|
| Distributor to matrix | 8.25 mm |
| Plenum to original charge clamps | 67.36 mm |
| Plenum to original risers | 78.51 mm |
| Induction to outer body mesh | 210.20 mm |
| Induction to rear grille mesh | 214.49 mm |

The outer body and grille are broad references. No surveyed lid underside, hinge sweep or engine-motion allowance supports a lid fit claim. Five contacting groups are intended interfaces at the head ports, charge outlet, sender and two meter-tube ends. **Twenty further inherited mesh groups intersect.** These are group-level flags. A single group can contain several branches, and a crossing can also flag the fittings on that branch.

## Assembled GT check

After each `twins.py` build, run `../../.venv-check/bin/python -B powertrain.py --combined`. This reads GTSleeper.usdc (`GTSleeper.usdc`) directly at frame zero. The GT report (`powertrain-combined.json`) records the file hash. The GT contact list (`powertrain-combined-checks.csv`) gives the nearest of the 36 induction meshes for each of the 734 other active meshes, including the revised mechanism and front climate assembly.

The same five intended interfaces and twenty unresolved groups appear in both checks. All five gaps above are unchanged. Among the revised mechanism parts, the closest pair at this pose is the left No. 1 runner and piston No. 1 crown at 38.32 mm. The meter bypass lies 78.79 mm from the single-mass flywheel and 152.52 mm from the sprung hub. These distances describe static model surfaces only. A full crank rotation and checks between the mechanism parts themselves remain outside this induction screen.

## Resolve shared causes first

| Common cause | Flagged groups | Next design check |
|---|---|---|
| Changed pressure and vacuum references · 7 | `VacuumCheck`, `ControlHoses`, `WastegateHoseL`, `WastegateHoseR`, `WastegateClamps`, `BypassPilots`, `VacuumLines` | Identify each [control-line endpoint](../993-turbo-intake-20261230/intake_routes.py) upstream or downstream of the six blades. Verify the pressure reference for the regulator and sender separately. Recheck the wastegate branches and clamps together. |
| Former throttle bleed connection · 5 | `BleedHoses`, `PET1088`, `PET1090`, `PET1091`, `PET1092` | Confirm the purge valve and new termination before moving the [tee, cap and clamps](../993-turbo-intake-20261230/intake_details.py) as a set. |
| Plenum space shared with cables · 4 | `IgnitionLeads`, `Actuation`, `Chargingwarning`, `EngineBoundary` | Trace the [actuator branches](../993-turbo-intake-20261230/wiring.py) and [body connector corridor](../993-turbo-intake-20261230/vehicle.py). Separate former idle and compressor loads from retained functions. Check lead separation, connector access and movement slack. |
| Changed runner walls · 2 | `InjectorBodies`, `FuelCrossover` | Measure the [injector and rail geometry](../993-turbo-intake-20261230/controls.py). Distinguish intended injector penetration from wall interference and check the crossover independently. |
| Former charge branches · 2 | `Recirculation`, `PET1131` | Confirm both recirculation valve endpoints and revised hose shapes before relocating the bypass clamps. |

Before engineering release, establish the exact head port and stud pattern, injector seats and rail support, cooler interface, bracket load paths and thermal movement. Resolve the listed contacts and qualify pressure containment, leak tightness, transient response and fail-safe throttle operation with appropriate measurements. The material colours are visual cues only.
