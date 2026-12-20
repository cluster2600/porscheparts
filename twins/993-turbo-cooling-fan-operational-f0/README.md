# 993 Turbo cooling fan: operational observation contract

**Status: contract, synthetic fixtures and offline replay only. No physical specimen, no
measurement, no physical correlation and no live twin.** Every observation in
this directory is synthetic and labelled as such. The highest status any
software pass here can reach is `digitally_checked`.

This directory answers issue #510 (one bounded operating slice of one 993
variant, with a versioned contract for specimen-linked, timestamped
observations and for the twin state they update) and issue #511 (one
deterministic offline replay of that contract with prediction residuals). It does not extend the
static fidelity levels of [the digital twin](../../docs/DIGITAL_TWIN.md); it
adds the observation side those levels lacked.

## Slice

| Item | Value |
|---|---|
| Variant | 993 Turbo, M64/60, model years 1995–1998 ([M64 programme](../m64-engine-system/program.json), zone `M64-Z-CL`, acquisition contract `M64-ACQ-0005`) |
| Specimen | `SPEC-993T-FAN-SYN-0001`, a synthetic placeholder for one fitted cooling-fan assembly; anonymous by policy |
| Component frame | `F_FAN`: origin at the impeller front face on the axis, Z toward the rear of the engine, mm (axis convention of [TWIN-993-ENGINE-COOLING-FAN-SYSTEM-F0](../../catalog/twins/twin-993-engine-cooling-fan-system-f0.json), whose results are not used) |
| Operating case | `OC-STATIONARY-HOLDS`: engine warm, vehicle stationary, declared steady holds |
| Inputs | crankshaft speed `N_CRANK`, inlet air temperature `T_IN`, ambient pressure `P_AMB` |
| Predicted and observed | fan speed `N_FAN` (about +Z of `F_FAN`), fan static pressure rise `DP_FAN`, fan-outlet air temperature `T_OUT` |
| Model | [`MDL-993T-FAN-QS0D` 1.0.0](contract/model-card.json): belt drive, fan affinity laws on one system curve, fan work heating the air |
| Parameters | [`PAR-993T-FAN-SYN-0001`](contract/parameters-synthetic-0001.json): synthetic placeholders, none a Porsche value |
| Excluded | whole car and whole engine, cylinder and oil temperatures, air distribution, transients, structure |

The contract itself is [contract/slice.json](contract/slice.json), validated
against [catalog/schemas/operational-twin.schema.json](../../catalog/schemas/operational-twin.schema.json).

## What the contract fixes

- **Units.** Each quantity has one canonical SI unit and a closed list of
  accepted units with explicit scale and offset. The validator compares every
  factor with the physical constant (rpm to rad/s is π/30); uncertainties
  convert by the scale only.
- **Frames and stations.** Sensor mounts carry a proper rotation and a
  translation into `F_FAN`. The validator transforms each mount and checks it
  lies in its station (inlet, outlet) or senses about the fan axis.
- **Timebase.** One monotonic acquisition clock per observation set, with
  resolution, inter-channel skew and drift bounded by the contract; every
  channel must name that clock.
- **Calibration and uncertainty.** Each channel cites an instrument and a
  calibration record in a register bound by hash; the record gives the unit,
  range, validity window and standard uncertainty (absolute and relative).
- **Cadence and staleness.** Each channel has a nominal period and a maximum
  sample age.
- **Sample flags.** `ok`, `missing`, `source_outlier`, `sensor_fault`; late,
  duplicate and out-of-order samples have declared handling.
- **Residual rules, declared before any replay.** `r = observed − predicted`,
  `z = r / u_r`; consistent if |z| ≤ 2, discrepant if |z| > 3, otherwise
  indeterminate, with minimum frame counts and fractions per output.
- **No-claim states.** Eleven named reasons (missing, stale, late, sensor
  fault, source outlier, out of range, calibration invalid, outside envelope,
  transient, not steady, input unavailable).
- **Offline replay against live synchronisation.** Only offline replay is
  specified; live synchronisation is `not_implemented` and an observation set
  that declares it is refused.
- **Bindings.** Observations bind the contract revision, specimen, model card,
  parameter set and calibration register; the last three by canonical-JSON
  sha256.
- **Privacy and rights.** Anonymous specimen IDs only; VIN-shaped tokens and
  identifying field names are refused anywhere. Measured samples may not be
  stored in Git: they are referenced by `samples_ref` (hash and count) and need
  a consent reference and measured calibration certificates.

```mermaid
classDiagram
    class SliceContract {
        contract_id, contract_revision
        specimen_id
        frames, stations, channels
        residual_rules, no_claim_states
        claim_limits
    }
    class ModelCard {
        model_id, model_revision
        inputs, outputs, equations
    }
    class ParameterSet {
        parameter_set_id
        data_class
    }
    class CalibrationRegister {
        register_id
        instruments
    }
    class ObservationSet {
        observation_set_id
        specimen_id, timebase
        operating_case, channels
    }
    class TwinStateFrame {
        t_s, steady_window
        channels, outputs
    }
    SliceContract "1" --> "1" ModelCard : names
    ModelCard "1" --> "1..*" ParameterSet : parameterised by
    ObservationSet "0..*" --> "1" SliceContract : bound to revision
    ObservationSet "0..*" --> "1" ModelCard : sha256 binding
    ObservationSet "0..*" --> "1" ParameterSet : sha256 binding
    ObservationSet "0..*" --> "1" CalibrationRegister : sha256 binding
    ObservationSet "1" --> "0..*" TwinStateFrame : replayed into
```

## Fixtures

- [fixtures/observations-synthetic-0001.json](fixtures/observations-synthetic-0001.json):
  170 s with holds at 800, 3000 and 4500 rpm, generated by
  [source/make_synthetic_observations.py](source/make_synthetic_observations.py)
  (seed 51011). It carries a missing value, a source outlier, a three-sample
  sensor fault, a four-second outlet-temperature gap, two late arrivals, an
  exact duplicate, an out-of-order arrival and an injected belt-slip change
  after 115 s that the model does not know.
- [fixtures/calibration-register-synthetic-0001.json](fixtures/calibration-register-synthetic-0001.json):
  six synthetic instruments with declared uncertainties and no certificate.
- [fixtures/invalid/](fixtures/invalid/): 25 negative fixtures. Each is a JSON
  patch of the valid bundle with the exact set of error codes it must produce.

```bash
python3 scripts/validate_operational_twin.py
python3 twins/993-turbo-cooling-fan-operational-f0/source/make_synthetic_observations.py --check
python3 -m unittest tests.test_993_operational_twin_contract
```

## Offline replay and residuals

Issue #511 adds the single replay path,
[scripts/replay_operational_twin.py](../../scripts/replay_operational_twin.py),
with its run binding [replay/run-synthetic-0001.json](replay/run-synthetic-0001.json)
and the committed report
[derived/replay-report-synthetic-0001.json](derived/replay-report-synthetic-0001.json)
([schema](../../catalog/schemas/operational-replay.schema.json)).

The run binds the slice contract, model card, parameter set, calibration
register and observation set by canonical-JSON sha256 and by ID and revision,
plus the specimen, timebase, operating case and a hash of the contract frames
and stations. The report records those bindings and the sha256 of the two
implementation files. Any mismatch stops the run with a named code and no
report: `SPECIMEN_MISMATCH`, `TIMEBASE_MISMATCH`, `CALIBRATION_HASH_MISMATCH`,
`MODEL_HASH_MISMATCH`, `PARAMETER_HASH_MISMATCH`, `OBSERVATION_HASH_MISMATCH`,
`GEOMETRY_MISMATCH`, `INPUT_ID_MISMATCH`, or `CONTRACT_INVALID` carrying the
validator codes.

Ingest converts every channel explicitly (rpm to rad/s, degC to K, hPa and kPa
to Pa, with the `N_FAN` sign taken from the tachometer axis transformed into
`F_FAN`), applies the instrument range, plausible range and calibration
window, drops exact duplicates (earliest arrival kept), reorders out-of-order
arrivals by sample time, and excludes samples later than the 1 s latency
budget. Contradictory duplicates, a sequence that runs against time, a sample
outside the session or an arrival before its sample time reject the run.

The twin state is evaluated every second. Each channel contributes its latest
received sample with the declared skew tolerance, and an old, flagged or
out-of-range sample gives a no-claim reason rather than falling back to an
older value. Predictions carry first-order uncertainty from inputs and
parameters (checked against finite differences in the tests). Residuals are
judged only inside steady windows, by the contract thresholds.

```mermaid
stateDiagram-v2
    [*] --> Bound: run hashes, IDs, specimen, timebase, case, frames match
    [*] --> Rejected: any binding or contract check fails
    Bound --> Ingested: conversions, ranges, calibration, duplicates, late samples
    Bound --> Rejected: contradictory duplicate, sequence against time, outside session
    Ingested --> NoClaim: input or observation unusable, transient, not steady, outside envelope
    Ingested --> Judged: inputs and observation usable inside a steady window
    Judged --> Consistent: abs z at most 2
    Judged --> Indeterminate: abs z above 2 and at most 3
    Judged --> Discrepant: abs z above 3
```

Result on the synthetic fixture (software behaviour only):

| Output | Evaluated frames | Consistent | Indeterminate | Discrepant | Output verdict |
|---|---:|---:|---:|---:|---|
| `N_FAN` | 135 | 89 | 2 | 44 | `model_rejected`, all discrepancies in the 4500 rpm hold where the slip was injected |
| `DP_FAN` | 136 | 135 | 1 | 0 | `consistent` |
| `T_OUT` | 133 | 132 | 1 | 0 | `consistent` |

The run status is `digitally_checked`: the declared rules executed and the
report is versioned. `physical_correlation` and `live_twin` are fixed at
`not_claimed` by the report schema.

```bash
python3 scripts/replay_operational_twin.py --check          # byte-identical to the committed report
python3 -m unittest tests.test_993_operational_twin_replay  # includes a fresh-copy replay under two hash seeds
```

Measured samples, when a contributor provides them, stay outside the
repository: the observation set holds `samples_ref` (sha256 and count) and the
replay reads `<sha256>.json` from `--external-samples`, refusing a folder inside
the repository.

**Operational cadence still unproven.** The replay fixes an evaluation period
(1 s), a latency budget (1 s), channel periods and maximum ages, but these are
declared values exercised on synthetic data. Nothing here shows that a real
acquisition chain on a 993 delivers samples at that cadence, within that
latency or with that skew; that needs blockers 1, 5, 7 and 9 below.

## State updates and rollback on synthetic observations

[Issue #514](https://github.com/cluster2600/porscheparts/issues/514) is blocked
on physical correlation and independent review. The [offline policy](../../scripts/replay_operational_updates.py)
exercises the synthetic case only. Reproduce its receipt from the repository
root, using a fresh output path each time.

```sh
mkdir -p work
python3 -m scripts.replay_operational_updates work/fan-updates-0001.json
python3 -m unittest discover -s tests -p 'test_993_operational*.py'
```

The policy pins the run document, replays its five inputs and checks the
result against the committed report before writing anything. The receipt
binds the policy and report by SHA-256. Each `state_frame` indexes the
unchanged report from zero, retaining that frame's six channels, three
predictions, uncertainties and residuals. A null index means no prior state.
Only an advance supplies a current observation. Retained states are historical.

| Decision | Rule at each one-second evaluation | Frames |
|---|---|---:|
| Advance | All three outputs are consistent in a declared steady window. | 82 |
| Hold | An output is indeterminate or unavailable, including stale data, invalid calibration and sensor faults. Keep the previous index. | 43 |
| Roll back | At the first discrepant output, restore the state from before the current window. Preserve earlier events. | 1 |
| Quarantine | Freeze the index for the rest of this run, even if a later frame looks consistent. | 45 |

The flagged tachometer samples cause holds at 90 and 91 s. At 125 s the
fan-speed residual triggers rollback to frame 110. In that final window the
mean residual is −15.57 rad/s and 44 of 46 comparisons are discrepant. The
fixture injected slip. With an unknown cause, the residual alone cannot
distinguish sensor bias, belt behaviour and model drift.

All parameter changes are forbidden in this policy. There is no actuation
or live connection. A new model requires separate versioned inputs, a
[held-out comparison and independent decision](external-campaign.md#review-and-intake).
No physical sequence or approval exists.

## What still blocks physical synchronisation

The [external campaign plan and blocked intake](external-campaign.md) cover
issue #512. The points below remain prerequisites.

Under the [project charter](../../docs/PROJECT_CHARTER.md) nothing is measured
in-house, so each of these needs an outside contributor or a sourced document.
They are recorded as `open_blockers` in the contract.

1. A lawful observation set from an instrumented 993 Turbo, with recorded
   consent and rights.
2. The documented identity of the fitted impeller, fan housing and pulleys,
   held privately behind the anonymous specimen ID.
3. The sourced drive ratio and belt slip (`M64-ACQ-0005`).
4. A sourced fan pressure-rise characteristic and efficiency.
5. Traceable calibration certificates covering the session.
6. Measured sensor positions in `F_FAN`, and the `F_FAN` to engine-frame
   transform.
7. A measured skew and drift of the acquisition clock.
8. Independent human engineering review of the contract, thresholds and
   envelope. The checks in this directory are a software self-review, not that
   review.
9. A designed and measured live acquisition and latency path, before any live
   synchronisation claim.
