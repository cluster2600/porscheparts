# 993 Turbo M64/60 | Installed cooling evidence plan

**No specimen, measured bay, signed test plan or holdout is available.**
This supplements the [outside contributor protocol](../../../../twins/993-turbo-cooling-fan-operational-f0/external-campaign.md).
It covers the air-cooled baseline. The [separate experimental liquid-head design](../../../../twins/m64-engine-system/program.json)
would require coolant stations and its own energy balance. No testing, commission,
speed limit, purchase or manufacturing release is authorised here.

## Geometry to establish first

The [M64 register](../../../../catalog/twins/twin-993-m64-engine-system-0001.json)
has no vehicle transform. The [body cage](../../../../twins/993-reference-envelope/README.md)
does not define the bay interior. The [exterior scan](../../../../catalog/sources/src-wolfe-classics-993-turbo-scan.json)
and [modified-car photogrammetry](../../../../catalog/sources/src-celeritech-kalmar-993-photogrammetry.json)
supply no admitted Turbo bay interior here. All six
[cooling interfaces](../../../../twins/993-installed-cooling-f1/interface-contract.json)
lack measured geometry. Treat the following as a request specification for
lawfully contributed records under [ADR 0019](../../../decisions/0019-accept-contributed-measurements.md).

| Priority | Contributor evidence from one anonymous specimen | Independent checks |
|---|---|---|
| 1. Register frames | Crank axis, flywheel mating plane and clocking feature. Three or more distributed, non-collinear shared case and bay targets. Body reference with loaded attitude. | Fit rigid transforms in mm, check handedness, scale from two separate known spans, residuals on withheld landmarks and repeat scatter. Preserve transform uncertainties. |
| 2. Map six flow paths | Both banks' true pitch, stagger, deck height, ports, individual fin gaps, depth, thickness, obstructions, seals, tinware, discharge edges and shroud mounting faces. | Check occluded passages with independent section measurements. Map L1–R3 to real cylinder IDs only with a reviewed orientation record. |
| 3. Close mechanical gaps | Shaft axis and seats, pulleys, ratio, hub, bearing carrier, case bosses, alternator mounts, drive motion, runners, flanges, core faces and charge pipes. | Separate the bearing load path into the case from the shell pressure and vibration mounts. Resolve the [disconnected donor joint](../../flat-fan-shroud/installation/README.md) before any rotation proposal. |
| 4. Close the bay | Wing grille free area, lid sweep and underside, duct and intercooler bypass, perimeter seals, exhaust shields, hot-side openings, underbody exits and return paths. | Check closed and moving envelopes against independent gaps, mount travel and thermal allowances. A shared 300 mm height remains an assumption. |

The M64 register uses axial X. The shroud uses lateral X, longitudinal Y
and upward Z. Measure their transform explicitly. Keep originals private,
record the licence and hashes, instrument calibration, uncertainty, repeats
and independent review under the [capture protocol](../../../CAPTURE_PROTOCOL.md).
Leave unresolved interfaces open.

## Independent thermal and flow comparison

1. **Before evidence collection**, freeze the specimen configuration, model scope,
   station map, synchronisation, repeat count, event flags, steady-state criteria,
   operating envelope, limits, exclusion rules and acceptance tolerances with an
   independent reviewer. Any physical work belongs to a separately approved
   professional campaign with its own containment, stop authority and abort rules.
   The numerical scenario matrix sets no test instructions.
2. **Separate components from installation.** Obtain independent fan pressure,
   flow, torque and speed curves, cooler pressure and heat-transfer curves and
   bank resistance versus mass flow. Record sensor disturbance and pressure
   recovery. Fin geometry and inlet shape materially affect resistance
   ([NACA TN 621](https://ntrs.nasa.gov/citations/19930081410)). Keep the
   vertical stock system and each flat-fan configuration in separate records.
3. **Installed stations.** Couple crank and fan speed, shaft torque, ambient
   pressure, temperature, humidity, road speed, wind, engine load, oil temperature,
   vibration and cover state to one clock. Record static pressure and air
   temperature at grille, both cooler faces, fan inlet and discharge, each
   fin pack and underbody exit. Record static rise separately from total
   pressure. Measure inlet and outlet pressure coefficients at speed, or
   pressure differences while stationary. Vehicle speed and fan state both
   matter ([SAE 2010-01-0287](https://doi.org/10.4271/2010-01-0287)).
4. **Resolve useful flow.** Use section-integrated signed normal mass flux
   with measured local density. Define non-overlapping cuts through all
   head and barrel passages per station, counting serial paths once. Record
   all bypass paths independently of fan and fin totals. Preserve reversals
   and uncertainty in each traverse. Pair mass-weighted air temperatures
   across each cut with head metal readings at surveyed points. Assess
   hot-air return separately with a validated tracer or independent return
   flux measurement. Temperature alone confounds core heating and return flow.
5. **Hold out complete sessions.** Assign calibration, sealed validation and
   future update sessions before collection. Fit only to calibration data.
   Freeze code, fit, numerical uncertainty, domain and thresholds before
   releasing untouched holdouts. Review prediction minus observation per
   port and duty point, hottest head, left/right spread, pressure losses,
   torque, bypass and recirculation. Include common sensor covariance and
   separate numerical from measurement uncertainty. Audit heat-soak histories
   as transients with stored energy and fan coastdown, outside the steady audit.
   Missing coverage, exclusions, aborted runs and failures remain visible.

## Private window audit

The existing [operational contract](../../../../twins/993-turbo-cooling-fan-operational-f0/contract/slice.json)
covers a synthetic stationary slice only. Its fan axis differs from this
layout. Use an independently reviewed measured contract for timing and
channel quality before reducing any data. The following CPU tool checks
summary arithmetic **after** review and replay. It never opens a sealed
holdout for fitting and cannot confer physical validation.

From the repository root with Python 3.11 or later, choose a fresh private
directory outside Git for PRIVATE. Use one completed copy of the template
per matched pair of steady windows. The last command is for independently
released evidence only.

```sh
V=docs/993/flat-fan-installed/validation
python3 "$V/check.py"
python3 "$V/audit.py" --template > "$PRIVATE/window-template.json"
python3 "$V/audit.py" "$PRIVATE/pair.json" "$PRIVATE/calibration.raw" "$PRIVATE/holdout.raw"
```

Use anonymous `SPEC-` and `RUN-` IDs followed by twelve lowercase hexadecimal
digits. All times are seconds on one UTC epoch, mapped from the same acquisition
clock, including the intersection of channel calibration intervals. Use one
distinct raw file per session. The script checks raw SHA-256 digests,
non-overlap, the existing ten-second minimum, calibration dates, six positive
forward flows and finite readings. The two absolute residual limits and the
constant air heat capacity come from the approved plan, with no defaults.

For each steady window it compares fan flow minus six branch flows and
independently metered bypass, and discharge minus inlet static pressure
against an independent differential channel. Both pressure readings use
the same reference. Shaft power is torque times fan angular speed. Branch
sensible heat is mass flow times heat capacity times the air temperature
change. These products of window means require negligible covariance.
A complete energy check also needs independent heat input, other heat
paths and storage. Static pressure alone cannot establish fan efficiency.

A nonzero exit flags invalid input or a failed balance. A zero exit checks
arithmetic only. The reviewer still verifies private certificates, model,
configuration and plan hashes, rights, independence, channel calibration,
timebase, station position and the reduction from raw samples.
