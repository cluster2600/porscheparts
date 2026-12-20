# Horizontal 935 system twin — executable foundation

This stage builds the system registry, OpenUSD graph, six calculation groups
and measurement comparison chain. Both scans have their own PicoGK preparation.
Functional geometry assembly and calibrated twin await independent dimensions
and evidence.

The [registry](system-definition.json) contains 14 candidate physical functions
and three boundaries/locations to identify. [17 interfaces](interface-contract.json)
connect them. It admits no dimensioned part into the active catalogue. A function
does not establish exact part count; bearings still require detailed enumeration.

```mermaid
flowchart LR
    E[Crankshaft] --> B[Belt / pulleys]
    B --> I[Horizontal shaft]
    I --> G[90° transmission]
    G --> O[Vertical shaft / hub]
    O --> R[Horizontal rotor]
    I -. loads .-> S[Bearings / support / engine mounts]
    O -. loads .-> S
    L[Lubrication] -. identify supply / return .-> G
    R --> A[Housing / guides / engine passages]
    A --> T[Air distribution and thermal exchange]
```

Coupling and alternator remain in the registry with location/installation
unknown. The diagram identifies functions; it neither positions parts nor
infers internals from exterior scans.

## What programmes execute

[build_system_twin.py](source/build_system_twin.py) uses only Python standard
library. It reads a case, checks units, finite values, uncertainties and evidence
references, then produces report, HTML review and `system-logical.usda`.
Outputs stay private and are not overwritten.

For a `specimen_model`, use the same anonymous `specimen_id` on the case,
each referenced evidence record and every holdout row. Supply
`pressure_stations` as a list of two distinct, nonblank station names.
Each `sample_id` can cover several quantities, with one observation per
`quantity_path`. Comparison reports retain the model purpose so synthetic
checks and hypothesis screens remain identifiable.

The `hypothesis_screen` mode accepts exploratory `assumption` inputs with a
documented rejection test. The first
[27-case kinematic campaign](../../docs/research/935-horizontal-cooling/HYPOTHESES.md)
and [community questions](../../docs/research/935-horizontal-cooling/COMMUNITY_RESEARCH.md)
precede specimen qualification; assumptions never gain measured status.

| Model | Calculation when inputs are available | Limit |
|---|---|---|
| Speeds | `n_entree = n_moteur × r_courroie × (1 − glissement)`; `n_rotor = n_entree × r_engrenage` | Ratios are output/input speed ratios, not gear selection. |
| Rotor | `U = πDn/60`; blade passing `Z n/60` | Peripheral speed/frequency; no relative Mach, CFD field or noise prediction. |
| Inertia / imbalance | `E = Jω²/2`, `T_acc = Jα`, `F_balourd = U_balourd ω²`, `J_ramenee = J r_engrenage²` | Rotor inertia alone; other inertias/elastic responses remain to integrate. |
| Air network | Intersection of fan map with common quadratic losses and parallel branches | Confirm candidate topology; map at same speed/density, no extrapolation. |
| Steady transmission | Rotor power `QΔp/η`, input power, losses, torque and belt tension difference | Acceleration torque separate. Tension difference supplies neither pretension nor resultant radial force. Alternator excluded. |
| Thermal | Lumped solid capacities, single-pass air exchange, exponential response at fixed flow/load | No interzone conduction, radiation, oil/water network or qualified actual head temperature. |

Network requires **total-to-total pressure** and common stations for fan and
network maps. Resistance units are `Pa·s²/m⁶`; flow is actual volumetric at
declared density. Static maps require documented conversion. Each branch is an
explicitly identified cooled passage or leak. Constant coefficients do not
describe stall, recirculation or arbitrary topology.
[DOE/AMCA system approach](https://www.energy.gov/sites/prod/files/2014/05/f16/fan_sourcebook.pdf)
is general methodology, not 935 performance data.

Thermal model uses `H = ṁ cp (1 − exp(−UA/(ṁ cp)))`, then
`C dT/dt = P_source − H(T − T_air_entree)`. `solid_heat_load` is injected solid
power; actual air transfer is computed separately during the transient. Inlet
temperature belongs to the passage, not automatically ambient. Model and UA/C
parameters need comparison to real variant measurements. Imbalance supplies
excitation force; [response depends on shafts/bearings](https://evolution.skf.com/damping-in-a-rolling-bearing-arrangement/).

## Inputs and numerical status

[operating-case.template.json](operating-case.template.json) retains 19 unknown
parameters as `null` and unknown branches as an empty list. Physical data need
specimen identity, SI value, standard uncertainty, ID and SHA- 256 of measurement
or qualified result. Map uncertainties correspond to three columns per row.
Metadata checks verify neither content nor metrological authenticity. Predictions
remain conditional; uncertainty propagation is not implemented.

[synthetic-case.json](synthetic-case.json) is a two-branch arithmetic control.
Expected flow is `√5 − 1 m³/s` from independent equation
`50Q² + 100Q − 200 = 0`. Values are neither measurements nor 935 design proposals.
Synthetic evidence is rejected for physical cases. The 17 tests cover this
solution, conservation, ratio convention, thermal limits and invalid inputs.

The current physical case builds a logical system but all six calculation groups
lack values. The synthetic control executes all six. Results never change
manufacturing authorisation or twin validation state.

## OpenUSD and geometry

USD has `Scope` and component relations; no Mesh, Xform, position, mass, material
or rigid body schema is added. This avoids giving unregistered scans a common
pose. `metersPerUnit = 1` defines future registry convention without scaling OBJ.
[OpenUSD Scope](https://openusd.org/release/api/class_usd_geom_scope.html)
organises objects without its own transform.

Both generated stages opened with OpenUSD 25.11: 37 prims, 17 resolved relations
and native compliance passed. Format verification qualifies neither geometry nor
mechanical interfaces. CAD conversion, properties and SimReady preparation must
use measured sources/interfaces; they are not executed here.

## Acquisition, solvers and test comparison

[Measurement contract](measurement-contract.json) defines 15 channel families:
three shaft speeds, torques, total pressures, actual flow/distribution,
temperatures, vibration and lubrication. Each sensor needs frame, position,
calibration, sampling, synchronisation and uncertainty. Technical owner must
define speed bounds and criteria. This document neither launches nor authorises
physical testing.

[Solver dossier](solver-handoff.json) organises geometry/manufacture, CFD,
structure, rotor dynamics, bearings/gears and lubrication inputs. Six domains
remain blocked on inputs; reduced model replaces no strength, life or fatigue
calculation. Volume-based mass/inertia needs closed geometry, qualified scale,
material and density, absent from an open scan.

[compare_holdout.py](source/compare_holdout.py) compares predictions to independent
CSV with same cases/units, frozen evidence and predefined tolerances. It rejects
calibration as validation, measurements already used as inputs and missing
predictions. Empty CSV stays `blocked_no_holdout`. Entered standard uncertainties
are recorded without statistical testing or automatic qualification. Even a
successful numerical comparison needs review of evidence, uncertainties, model
relevance and criteria to establish physical correlation.

## External campaign status on 20 December 2026

**Blocked before preregistration** for [#534](https://github.com/cluster2600/porscheparts/issues/534).
At `fc1453a6` the physical template has no specimen and all 19 parameter
values are null. Replaying it gives zero predictions across the six groups
and `blocked_no_holdout` for the [empty CSV](holdout-observations.template.csv).
The [December drive review](../935-horizontal-fan-cad-twin/ROTOR_DRIVE_REVIEW.md)
leaves the shaft roles open. The [interface contract](interface-contract.json)
still has no donor variant, measured datum or verified interface out of 17.
The declared scan scale does not establish the station frames.

The [bench protocol](../../docs/research/935-horizontal-cooling/BENCH_PROTOCOL.md)
covers the measurement methods. All 15 [channel families](measurement-contract.json)
lack sensor ID, measured position and frame, calibration reference, sampling
rate and uncertainty. These are the additional decisions needed to compare
readings from one identified installation.

| Channels | Units | Station or comparison still to settle |
|---|---|---|
| `engine_speed`, `input_speed`, `rotor_speed` | rpm | Bind crank, input shaft and rotor axes and signs. Engine speed drives the case. Reserve independent input and rotor readings for the two speed predictions. |
| `fan_shaft_torque`, `crank_accessory_torque` | N*m | Identify the rotor shaft and crank accessory boundary. Compare steady rotor torque separately. The drive model reports input-shaft torque and excludes the alternator, so crank torque has no direct match. |
| `fan_inlet_total_pressure`, `fan_outlet_total_pressure` | Pa | Match the two map stations. Compare outlet minus inlet with `airflow.total_pressure_rise_pa` and retain the uncertainty of the difference. |
| `actual_volume_flow` | m3/s | Identify the flow section and actual density at the map speed. Exclude standardised flow. |
| `branch_mass_flow` | kg/s | Bind each cooled passage and leak to its branch ID and model index. The model gives volumetric flow per branch. Conversion needs a justified density and its uncertainty. |
| `branch_inlet_air_temperature`, `branch_outlet_air_temperature`, `metal_temperature` | degC | Match both air stations and the metal location to one cooled zone and time step. Check the model's shared inlet assumption before comparing outlet or solid temperature. |
| `support_acceleration` | m/s2 | Identify the support and axis. A predicted imbalance force cannot serve as an acceleration prediction. |
| `oil_feed_pressure`, `oil_temperature` | Pa, degC | Identify the feed circuit, pressure reference and thermal station. Both channels lack a reduced-model prediction. |

Before collection an independent engineer must review the exact configuration,
speed and load envelope, stop limits and authority, clock alignment and drift,
filtering, uncertainty budgets and per-channel acceptance or exclusion rules.
None is approved. `physical_tests_authorised` remains false.

Freeze whole session IDs, points, repeats, roles and tolerances before collection.
Only calibration sessions may set ratios, maps, losses and thermal parameters.
An independent custodian keeps separate holdout sessions sealed until the case,
parameters, conversion rules and tolerances are frozen. Reject overlapping
windows, reused evidence and missing required channels. Preserve rejected
sessions and reasons.

Apply [ADR 0019](../../docs/decisions/0019-accept-contributed-measurements.md)
and the [capture protocol](../../docs/CAPTURE_PROTOCOL.md) to voluntary contributions.
Keep the identity key, raw logs and certificates private. Verify the licence,
anonymous specimen, channel coverage, timebase and SHA-256 of each source,
case and tolerance record independently before using the comparator.
Publish only sanitised hashes, gaps and review decisions. No acquisition
or model calibration is authorised here.

## Reproducible execution

```sh
python3 twins/935-horizontal-cooling-system-f0/source/build_system_twin.py \
  --case twins/935-horizontal-cooling-system-f0/operating-case.template.json \
  --output work/NEW/reference
python3 twins/935-horizontal-cooling-system-f0/source/build_system_twin.py \
  --case twins/935-horizontal-cooling-system-f0/synthetic-case.json \
  --output work/NEW/synthetic
python3 twins/935-horizontal-cooling-system-f0/source/compare_holdout.py \
  --predictions work/NEW/reference/readiness-and-predictions.json \
  --observations twins/935-horizontal-cooling-system-f0/holdout-observations.template.csv \
  --output work/NEW/holdout
python3 -m unittest discover -s tests -p test_935_system_twin.py -v
```

Keep completed specimen cases and measurements private. Assign supplier replies
to dimensions/interfaces and retain contradictions/uncertainties. See
[structured questions](SUPPLIER_QUESTIONS.en.md). The 993 programme is separate;
its old geometry/calculations are not imported into this 935 twin.
