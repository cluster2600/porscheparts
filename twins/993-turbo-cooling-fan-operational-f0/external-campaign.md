# 993 Turbo fan observations from an outside contributor

**Blocked on 2026-12-20.** For [#512](https://github.com/cluster2600/porscheparts/issues/512)
the repository has one [synthetic specimen](contract/slice.json), no verified
physical assembly, no contributed session and no independent approval. There
is no calibration or holdout result for [#513](https://github.com/cluster2600/porscheparts/issues/513).
The owner accepted this documented block and the verified session checks as
the scope of campaign preparation. A physical campaign still needs the
identity, review and approval below. No testing, purchase or commission is
authorised.

## Before any collection

Under [ADR 0019](../../docs/decisions/0019-accept-contributed-measurements.md)
the contributor retains the private mapping between an anonymous specimen ID
and one M64/60 installation. An independent reader must confirm the fitted
impeller, housing, pulleys, belt and measured interfaces for
[#454](https://github.com/cluster2600/porscheparts/issues/454). Bind the
configuration, cover and duct state, fan frame transform and uncertainty to
that ID. A change of installation requires a separate review and dataset.

Before collection, the responsible engineer must sign a dated plan for the
specific installation. It must define admissible stationary points, duration
and repeats, operating limits, instrumentation safety, explicit abort
thresholds and the person authorised to stop the session. No such points or
limits are approved. The software fixture supplies none. Stop on any approved
abort condition, loss of supervision, synchronisation, calibration or required
channel. Retain aborted sessions with the time, cause and missing intervals.

Freeze the plan and its digest before assigning observations to these groups.

- **Calibration** uses whole sessions with declared operating points and
  repeats. Freeze the model, fitted parameters, uncertainty budget, domain and
  acceptance thresholds before opening validation data.
- **Validation** uses separate, untouched sessions covering the declared
  domain. The independent reviewer holds the data until the model is frozen.
- **Update review** reserves further untouched sessions for comparing the
  frozen and proposed versions on identical inputs after correlation. Once
  inspected, a session cannot qualify a subsequent revision.

Record each session ID, role, UTC epoch, intervals and hashes. Reject overlaps,
reused observations and post-hoc splitting of one hold. Preserve failed runs
and deviations alongside the assigned group.

## Check the session split before opening holdouts

The independent reviewer keeps the signed plan, the complete session log
and a private JSON file with the following five fields. Freeze its
[canonical JSON digest](../../scripts/validate_operational_twin.py) before
collection and retain the digest separately with the dated review.

| Field | Frozen content |
|---|---|
| `slice_contract_sha256` | Canonical SHA-256 of the reviewed physical slice for this installation |
| `calibration_register_sha256` | Canonical SHA-256 of the approved instrument register |
| `calibration` | Nonempty list of observation set IDs for fitting |
| `validation` | Nonempty list of untouched observation set IDs for validation |
| `update_review` | Nonempty list of further untouched IDs for later comparisons |

Keep one private JSON bundle per session with the five keys from the
[observation contract](README.md). Each bundle contains `slice_contract`,
`model_card`, `parameter_set`, `calibration_register` and `observation_set`.
The last contains references to private channel data. At acquisition the
reviewer retains a separate JSON log mapping each observation set ID to
the canonical SHA-256 of its complete `observation_set`. Preserve that log
independently. Rebuilding it from a submission would hide swapped sessions.
After collection, the reviewer runs the [session check](../../scripts/check_993_fan_campaign.py)
from the repository root, keeping all inputs outside the checkout.

```sh
python3 -m scripts.check_993_fan_campaign "$PLAN" "$FROZEN_DIGEST" "$ACQUISITION_LOG" "$SESSIONS"/*.json
```

The check compares the plan digest, log and frozen records, runs the existing
document validator, and requires one measured header per planned ID. It
rejects synthetic specimen identity, absent channels, zero counts, repeated
channel digests, expired calibration and overlapping sessions, including a
shared endpoint. An aborted or missing session leaves the group incomplete.
Keep its failure record. Never silently replace it with a successful repeat.

The check reads no sample payload. It cannot prove the freeze date, actual
consent, independent custody, instrument accuracy or that the references
match the private bytes. Verify those separately before any comparison.
No physical campaign is currently admitted.

## Instrument and timing records

For each channel record instrument ID, units and sign, mounting datum and
position with uncertainty, range, resolution, response time, valid calibration
interval and private certificate hash. Document the uncertainty budget,
including shared errors. Replace the assumed station regions with reviewed
measurements. These timing values are the [replay contract](contract/slice.json)
limits to verify against the contributor's records.

| Channel | Required reference | Nominal period (s) | Maximum age (s) |
|---|---|---:|---:|
| `N_CRANK` | Crankshaft speed magnitude | 0.5 | 0.6 |
| `N_FAN` | Shaft speed projected onto the fan frame's positive Z axis | 0.5 | 0.6 |
| `T_IN` | Air at the inlet station | 1 | 1.2 |
| `T_OUT` | Air at the outlet station | 1 | 1.2 |
| `DP_FAN` | Outlet static tap minus inlet static tap, both positions recorded | 0.5 | 0.6 |
| `P_AMB` | Barometric pressure near the inlet | 2 | 4.5 |

Use a single monotonic timebase with sample and arrival times relative to the
same epoch. Require measured resolution at most 10 ms, skew at most 50 ms
and drift at most 100 ppm. The one-second evaluation excludes arrivals more
than one second late. Declare steady intervals before analysis, at least
10 s each, with crank speed within 5% of the window median. Keep flags and
missing samples. Never fill gaps with predictions.

## Review and intake

1. Register the explicit licence, consent reference and permitted uses through
   the [capture protocol](../../docs/CAPTURE_PROTOCOL.md). Keep identifiers,
   correspondence, certificates and raw data outside Git. Refuse intake
   without rights, specimen identity and independent review.
2. Bind a fresh measured contract, sourced parameters, model, timebase,
   calibration register and observations. Independently verify their scope
   and hashes, including each private `samples_ref` count and digest. Reject
   synthetic placeholders. Compare the as-recorded configuration, operating
   points and channel coverage to the frozen plan.
3. Use the [validator](../../scripts/validate_operational_twin.py) and
   [offline replay](../../scripts/replay_operational_twin.py) privately.
   Keep the full frame report private too. Check converted units, timing,
   calibration, rejected samples, steady windows and domain coverage. Publish
   only reviewed, non-identifying hashes, counts, gaps and verdicts.
4. The independent reviewer compares residuals, uncertainties, exclusions and
   coverage per output and operating point using the frozen thresholds.
   Compare both model versions on the same reserved update sessions. Record
   both hashes, the prior state, reviewer decision and rollback target.
   Missing coverage, rejected results or absent approval leave the prior
   version unchanged. No automatic parameter change or vehicle control follows.
