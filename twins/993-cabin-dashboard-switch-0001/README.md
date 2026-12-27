# DT-01 dashboard switch blank

**Blocked, 20 December 2026.** The [twin](../../catalog/twins/twin-993-cabin-dashboard-switch-0001.json)
is at `F0_reference` with four missing interfaces. The [part record](../../catalog/parts/993-int-switch-blank-0001.json)
has two documentary size reports. [PET 903-05, position 8](../../catalog/sources/src-porsche-pet-993-centre-console-switch-903-05.json)
identifies a centre-console item. Dashboard applicability remains unknown.
No specimen, reviewed measurements, frozen predictions or independent trial
are available. This draft awaits independent review.

For [#508](../../docs/DIGITAL_TWIN.md#vehicle-registration-study-508), the
owner selected the passive blank and its local opening on a
1995 993 Carrera 2 coupé, left-hand drive, non-RS, M564 as the
**evidence search target only**.
The blank's identity, exact opening and vehicle transform remain unknown.
Resolve the signed local axes against the observed cabin side before assigning
a pose.

## [#506](https://github.com/cluster2600/porscheparts/issues/506) · Contribution record

Under [ADR 0019](../../docs/decisions/0019-accept-contributed-measurements.md)
only an outside contributor can supply this evidence. Record the licence and
permitted uses in a source record. Bind its ID to one anonymous part and host
pair, the exact dashboard opening, part reference, variant, equipment and model
year. Keep the identity mapping, raw photos and correspondence private. Use
hashes and anonymous IDs in the review record. Exclude VINs and personal data.

| Required inputs | Current value | Missing evidence |
|---|---|---|
| [D01–D07](../../parts/993-int-switch-blank-0001/evidence/measurement-plan.md) | `null` | Visible face and clip dimensions of the identified blank |
| [D08–D09](evidence/measurement-plan.md) | `null` | Insertion body width and height excluding clips |
| [H01–H03, H05](evidence/measurement-plan.md) | `null` | Independent opening width, height, panel thickness and free depth on the empty host |
| [D10 and H04](measurement-plan-addendum.md) | `null` | Smallest body and largest opening corner radii, with gauge contact photos at all eight corners |

Keep missing values in this ledger. The [measurement schema](../../catalog/schemas/measurement.schema.json)
requires actual readings. For all 15 dimensions the [capture record](../../catalog/templates/measurement-record.json)
needs at least three readings in mm, a mean, uncertainty and basis, method,
instrument model, resolution, zero reference and calibration record. Link
scaled front and back views and annotated axes and feature IDs. The reviewer
checks the pair, rights, photos, common sections and circular tangent corners
against the [capture protocol](../../docs/CAPTURE_PROTOCOL.md) and the
[interface contract](interface-contract.json). D04 describes the visible face.
Only D10 describes the body corner.

For the two depth comparisons, identify the mating seating planes on the
blank and empty panel independently. Measure along the common Z direction
from those planes to the tab tip (D05), the back of the panel at the clip
(H03) and the first rear obstruction (H05). H05 includes the panel thickness.
If the seating planes cannot be matched or only a depth from the back of
the panel is available, keep the comparison blocked.

After schema validation and independent input review, run from the repository
root with a fresh report path.

```sh
python3 scripts/validate_measurements.py "$RECORD" &&
python3 twins/993-cabin-dashboard-switch-0001/source/check_fit.py --measurements "$RECORD" --out "$REPORT"
```

The [checker](source/check_fit.py) consumes 11 of the 15 dimensions. Preserve
any failed report. A reviewer must decide each interface separately against
its sources before any move to `F2_interface`.

Every sample must lie inside the interval used to guarantee its margin.
If a repeat falls outside the stated bounds, retain it and review the
uncertainty budget. The checker hashes the exact bytes it read and refuses
duplicate JSON fields or an existing output path.

## [#507](https://github.com/cluster2600/porscheparts/issues/507) · Proposed comparison

Before seeing outcomes, an independent reviewer must confirm measured F2
interfaces and sign a dated version binding the same pair and location to the
measurement, photo manifest, contract, checker revision and report SHA-256
digests. Freeze each nominal prediction `p`, its uncertainty and worst case,
the observation method, datum, repeat count, uncertainty budget and allowed
absolute deviation `T` in mm. All seven limits are currently `null`. Each
needs a documented rationale including prediction uncertainty. The corner
report gives a lower bound only. No trial is authorised here.

| Prediction | Independent trial observable in the same frame |
|---|---|
| Horizontal and vertical clearance | Sum of opposed straight-side gaps on each axis |
| Horizontal and vertical overlap | Sum of opposed visible-face overhangs on each axis |
| Clip reach | Signed projection of the tab beyond the panel at the clip datum |
| Rear clearance | Signed remaining depth to the same rear limit used for H05 |
| Corner insertion clearance | Minimum all-round gap of the centred body at the agreed sections without tilt |

Keep observations separate from the prediction inputs. Stop for a missing
limit, changed specimen or setup, nonpositive predicted worst case, loss of
datum or calibration, interference or damage. Preserve every attempt and
deviation. An unobservable margin stays blocked. Never reconstruct it from
the original D/H readings.

For each repeat record observed `o`, bounding uncertainty `u`, signed residual
`o − p` and whether both `o − u > 0` and `|o − p| + u ≤ T` hold. A versioned
comparison must include setup, hashes of the frozen plan and independent
observations, failures and reviewer verdict. Only a complete accepted trial
and independent review can support [physical correlation](../../docs/DIGITAL_TWIN.md).
Clip force, durability, safety and manufacturing release remain outside scope.

### Replay a frozen comparison

The [comparison tool](source/compare_trial.py) checks the arithmetic only.
The [synthetic test](../../tests/test_dt01_trial.py) shows both input layouts
and exercises the seven comparisons. Use the following procedure only after
the independent F2 and protocol reviews above.

1. Before observing, store a private JSON plan with the six fields below.
   Each digest is lowercase SHA-256 of the exact file bytes. Have the
   reviewer sign and retain the plan digest separately before the trial.

   | Plan field | Bound evidence |
   |---|---|
   | `pair_sha256` | Anonymous specimen manifest with exact variant, blank, opening, location and photo references |
   | `setup_sha256` | Reviewed protocol with datum, method, uncertainty budget, limits rationale and stop rules |
   | `checker_sha256` | This revision of `source/check_fit.py` |
   | `contract_sha256` | `interface-contract.json` |
   | `prediction_sha256` | Passing JSON report from the checker, including the measurement digest |
   | `limits` | Object keyed by all seven report metric names. Each entry has a positive integer `repeats` and positive `tolerance_mm` |

2. For a separate attempt, record `plan_sha256`, `pair_sha256`, `setup_sha256`,
   boolean `stopped` and `observations_mm`. Use the same seven metric names,
   each mapping to an ordered list of `[observation, uncertainty]` pairs.
   Keep partial observations and the reason for a stop in the trial evidence.
   The contributor and reviewer must establish identity, independence,
   chronology and calibration. Matching hashes alone cannot do that.
3. Supply the digest from the independent review. The tool regenerates the
   prediction from the measurement file and verifies all bindings before
   comparing individual repeats. It checks the nominal values as published
   in the frozen JSON report.

   ```sh
   python3 twins/993-cabin-dashboard-switch-0001/source/compare_trial.py \
     --measurements "$RECORD" --plan "$PLAN" --plan-sha256 "$REVIEWED_DIGEST" \
     --observations "$TRIAL" --out "$NEW_REPORT"
   ```

Exit 1 blocks an invalid comparison. Exit 2 preserves a stopped or out-of-limit
result. Exit 0 means all repeats met the numerical limits. Every output leaves
`reviewer_verdict` null and `physical_fit_status` at `not_established`.
Retain the signed review and deviations separately. No real limits or results
have been entered.
