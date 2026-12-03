# K33 turbocharger: a voxel reconstruction of the scan, and what its figures mean

> **Status: reviewed study records.** Nothing here is a CAD model, a print file,
> a measurement or an inspected part. The scan and every mesh stay private: this
> directory holds only summaries, fits and digests.

The owner scanned a turbocharger they name K33 BorgWarner (Einstar Vega; scan
SHA-256 `6b6a1684…3907a1c1`, full hash in
[provenance/scan-provenance.json](provenance/scan-provenance.json)). No vehicle
application is claimed. On 2026-11-19 a parametric study model was rebuilt from
that scan and compared with it: see the K33 figure at the top of the
[repository README](../../README.md) and
[its provenance](../media/k33-scan-twin-20261119/provenance.json).

On 2026-11-24 an agent ran a second, separate chain on the same scan, issues
[#744](https://github.com/cluster2600/porscheparts/issues/744) to
[#750](https://github.com/cluster2600/porscheparts/issues/750): pose
normalization, a datum frame, an inside/outside field on a 0.25 mm grid, a
surface extracted from that field ("T1"), a "CAD body" and a scorecard. It
closed the issues as complete without committing anything. This directory and
[scripts/k33-twin/](../../scripts/k33-twin/) hold those records and scripts,
committed on 2026-12-03 after a review. The review found defects that change how
the figures read. The records are kept as produced, and the defects are listed
under [Review findings](#review-findings).

## Two figures for one scan

| | 2026-11-19 study model ([PR #731](https://github.com/cluster2600/porscheparts/pull/731)) | 2026-11-24 T1 surface (this directory) |
|---|---|---|
| what the model is | revolved centre housing, scrolls and ducts lofted from sections fitted to the scan, united in manifold3d; 3.02 L | marching-cubes surface of a signed-distance field computed from the scan itself on a 0.25 mm grid, extracted at 0.5 mm; 3.17 L, 8.4 million triangles, genus 12,977 |
| scan area counted | the 96 % of the scan judged exterior | all of it, 247,806 mm² |
| distance | unsigned, 1.5 million area-weighted samples | from every scan facet centroid; signed, but only 0.012 % of the scan lies inside T1, the only place where signed and unsigned differ |
| scan within 0.5 mm of the model | 42.6 % | 89.6 % |
| scan within 1 mm of the model | 59.0 % | 98.9 % |
| model surface within 1 mm of the scan | not reported | 36.2 % (review; the scorecard's "36.3 % within 0.2 mm" is something else, finding 3) |

The two figures do not contradict each other: they compare different models
over different areas. T1 is extracted from the scan's own distance field, so
wherever there is scan, T1 runs alongside it. A model made of a few dozen fitted
sections cannot follow every bump. Neither figure measures the turbocharger.
Each compares a model with the scan it was built from, so it says how closely
the reconstruction follows its own input, and nothing about how close either
model, or the scan, is to the physical part. The scanner's 0.25 mm is its point
spacing, not its accuracy; no reference length was scanned, and the scale is
unverified.

The T1 figure also says less than it seems:

- T1 sits inside the scan almost everywhere, 0.14 to 0.51 mm deep (5th to 95th
  percentile), because of how it was extracted (finding 2). "89.6 % within
  0.5 mm" mostly records that this offset stays under 0.5 mm.
- T1 has three times the scan's area, and 58.7 % of its area lies more than
  2 mm from any scanned surface (finding 3). A distance taken from the scan's
  side cannot see that extra surface.

## Review findings

Reviewed on 2026-12-03 from the scripts and records here, and re-measured with
[scripts/k33-twin/review_distances.py](../../scripts/k33-twin/review_distances.py),
whose output is [review/review-distances-20261203.json](review/review-distances-20261203.json).
That re-measurement compares T1 with the same scan again: it checks the
reconstruction, not the part.

1. **The frame was fitted in one pose and applied in another.** Step 1 fits
   [frames/frame.json](frames/frame.json) on the pose-normalized scan. Steps
   1b, 3 and 4 apply it to the raw scan. Everything after Step 1 (grid, T1, CAD
   body, scorecard) therefore lives in a rigid transform of the raw scan whose
   origin and axes are not the fitted features. Measured: frame.json puts the
   scan between z = −106.4 and 132.3 mm; the raw scan in the same frame spans
   −121.8 to 123.2 mm. As a result, the features named in frame.json locate
   nothing in the later records; the scorecard's "deck", "mid" and "cam" zones
   are arbitrary z slabs that together cover 63 % of the scan's area; and
   hypothesis H03 ("scanner did not capture data" from z = 118.75 to 132.26 mm)
   mixes the two poses, since its top is frame.json's bound while in the working
   frame the scan reaches 123.2 mm. The names themselves (deck, cam face,
   flanges, M8 studs) come from the cylinder-head template the issues were
   written from. On this turbocharger the "deck" is 16.5 mm² of facets with a
   2.45 mm RMS residual, not a datum plane. Step 2's optional snap, which never
   completed, would have snapped T1 onto the raw scan without applying any
   frame.
2. **T1 lies inside the scan.** Step 1b stores minus the signed distance, in
   millimetres. Step 2 extracts the surface at level 0.5, the level #747
   prescribed for a winding number between 0 and 1. On a distance field that
   level is a surface 0.5 mm inside the scan; the 2× max-pooling before marching
   cubes then moves it partly back out. Measured: 0.012 % of the scan's area
   lies inside T1, and the scan stands 0.14 mm (5th percentile), 0.32 mm
   (median) and 0.51 mm (95th percentile) outside it.
3. **The twin-to-scan shares are sign counts.** Step 4 takes signed distances to
   the scan, which is open (28,529 boundary edges), and counts every negative
   value as "within" a threshold, however far away it is. Its shares within
   0.05 mm and within 0.2 mm are therefore the same, 36.26 % and 36.28 %.
   Measured unsigned, 5.3 % of T1's area lies within 0.2 mm of the scan, 31.0 %
   within 0.5 mm (Step 3's figure), 36.2 % within 1 mm and 41.3 % within 2 mm;
   the median is 4.0 mm. The rest is surface the field produced where there is
   no scan: closures across openings, and pockets where the inside test guessed
   wrong. That test is Open3D's signed distance, which counts ray crossings and,
   by its own documentation, assumes a watertight mesh. T1 even reaches 2.2 mm
   beyond the scan's bounding box, where points were classified as inside.
   Issue #746 prescribed generalized winding numbers (libigl), which tolerate
   holes; the run used Open3D instead.
4. **Step 3 is not a CAD body.** It re-exports T1 (the same triangles, per the
   review) and splits its faces by unsigned distance to the scan: 31.0 % within
   0.5 mm ("observed"), 69.0 % beyond ("inferred"). There is no primitive fit,
   section or union, all of which #748 prescribed, and no STEP file. "Inferred"
   here does not mean geometry inferred behind an occlusion: most of it is the
   extra surface of finding 3.
5. **The "ambiguous band" is a shell, not an occluded region.** Step 1b counts
   the voxels within 0.5 mm of the scan on either side: 250,090 mm³, close to
   the scan's area times 1 mm (247,806 mm³). It surrounds what the scanner did
   see. Hypothesis H01 calls it "transition band / occluded", and Step 3 writes
   its volume as a constant instead of reading Step 1b's record.
6. **The oracle check passed only a relaxed tolerance.** #749 asked the
   closest-point oracle to agree within 0.001 mm. The script set 0.05 mm and
   recorded 0.014 mm, which fails the issue's criterion. Open3D replaced NVIDIA
   Warp, and the CloudCompare comparison #749 prescribed was not run.
7. **Step 2's summary was not written by its script.** The run was killed, out
   of memory, in the optional snap phase, before the script wrote its summary.
   [reference-surface/t1-surface-summary.json](reference-surface/t1-surface-summary.json)
   was written afterwards by the agent, with area, bounds and run time left
   null. It was not valid JSON; on commit its `method` string was joined into
   one line and nothing else changed. T1's area, 739,488 mm², is in the CAD-body
   summary and the review record.
8. **The short scan hash in the issue comments is wrong.** They abbreviate it as
   `6b6a1684…c766486`; the hash ends `…3907a1c1`. The records carry the full
   hash, and every script checks it.

## What the records support, and what they do not

They support:

- the scan file's identity, by SHA-256, unchanged through the chain, and a rigid
  pose normalization that round-trips within 7.2 × 10⁻¹⁴ (source units);
- a watertight surface, T1, of 3.17 L, that follows the scan within 1 mm over
  98.9 % of the scan's area, offset inward by a few tenths of a millimetre, and
  of which 58.7 % lies more than 2 mm from any scanned surface.

They do not support:

- any dimension, accuracy, calibration or scale of the part or of the scan;
- a CAD model, a print file, a fit, a release or a vehicle application;
- the agreement of T1's volume with the field's inside volume (3.17 L against
  3.23 L, 1.7 %) as a check: both come from the same field;
- the ring diameters in frame.json (Ø99.2 and Ø80.3 mm, 0.28 to 0.29 mm radial
  RMS) as dimensions: they are fits on an unscaled scan, in a pose no later
  record uses.

## Files

| file | step, issue | what it holds |
|---|---|---|
| [provenance/scan-provenance.json](provenance/scan-provenance.json) | 0, #744 | scan identity, instrument, licence; point spacing is not accuracy |
| [provenance/intake-record.json](provenance/intake-record.json) | 0, #744 | pose normalization: counts, round-trip error, digest of the private normalized scan |
| [frames/frame.json](frames/frame.json) | 1, #745 | plane, ring and rod fits with residuals, on the pose-normalized scan (finding 1) |
| [occupancy/occupancy-grid.json](occupancy/occupancy-grid.json) | 1b, #746 | grid origin, pitch, shape and method |
| [occupancy/occupancy-summary.json](occupancy/occupancy-summary.json) | 1b, #746 | inside and "ambiguous" voxel counts (finding 5) |
| [reference-surface/t1-surface-summary.json](reference-surface/t1-surface-summary.json) | 2, #747 | T1 triangles, volume, genus; not written by the script (finding 7) |
| [cad-body/cad-body-summary.json](cad-body/cad-body-summary.json) | 3, #748 | T1 re-exported, faces split at 0.5 mm (finding 4) |
| [cad-body/hypotheses.json](cad-body/hypotheses.json) | 3, #748 | H01 and H03 (findings 1 and 5) |
| [scorecard/scorecard-k33.json](scorecard/scorecard-k33.json) | 4, #749 | distances both ways, by zone, oracle and area balance (findings 2, 3, 6) |
| [review/review-distances-20261203.json](review/review-distances-20261203.json) | review | unsigned re-measurement, frame poses, boundary edges |
| [register.json](register.json) | 5, #750 | SHA-256 of every record above, what each says and does not say, and the digests of the private outputs |

The private outputs are the pose-normalized scan, the PCA transform record, the
scan in the frame, the 3.5 GB grid, the T1 surface and the CAD-body files, all
under the git-ignored `work/k33-twin/`. The transform record is not published:
its producer marks it `unconfirmed_private_only`.

## Rerunning

Nothing has been rerun since 2026-11-24 apart from the review. Rerunning these
scripts should reproduce the records, defects included: they are kept so that
every number above can be traced, not as a method to reuse.

The inputs are private: the raw scan (for example in the git-ignored
`original_scans/`) and the outputs under `work/k33-twin/`. Each script takes the
scan from `--scan` or the `K33_SCAN` variable and stops with a message when an
input is missing. They need numpy, scipy, trimesh, scikit-image and open3d, and
run on CPU. Step 1b took 4.7 hours and writes a 3.5 GB grid. Step 2 was killed
in its optional `--snap` phase, so it is left out below.

```bash
export K33_SCAN=original_scans/point25mmK33borgwarner.obj
W=work/k33-twin; D=docs/k33-digital-twin; S=scripts/k33-twin
python3 $S/step0_intake.py --out-dir $W/private --params-dir $W/params --provenance-dir $D/provenance
python3 $S/step1_frame.py --normalized $W/private/pose-normalized-open-scan.obj \
    --intake-record $W/params/intake-record.json --params-dir $W/params \
    --out-dir $W/private --frames-dir $D/frames
python3 $S/step1b_occupancy.py --frame $W/params/frame.json \
    --intake-record $W/params/intake-record.json --twin-xyz $W/private/scan-twin-xyz.npy \
    --params-dir $W/params --out-dir $W/private --occupancy-dir $D/occupancy --pitch 0.25
python3 $S/step2_surface.py --occupancy $W/private/occupancy-grid.npy \
    --grid-json $W/params/occupancy-grid.json --intake-record $W/params/intake-record.json \
    --params-dir $W/params --out-dir $W/private --surface-dir $D/reference-surface
python3 $S/step3_cad_body.py --t1-surface $W/private/t1-reference-surface.ply \
    --occupancy $W/private/occupancy-grid.npy --grid-json $W/params/occupancy-grid.json \
    --intake-record $W/params/intake-record.json --frame $W/params/frame.json \
    --params-dir $W/params --out-dir $W/private --cad-dir $D/cad-body \
    --decimate-target 0 --observed-dist 0.5
python3 $S/step4_scorecard.py --frame $W/params/frame.json \
    --intake-record $W/params/intake-record.json \
    --twin-surface $W/private/t1-reference-surface.ply --cad-body $W/private/cad-body.stl \
    --params-dir $W/params --scorecard-dir $D/scorecard
python3 $S/step5_docs.py            # --check verifies register.json
K33_WORK=$W/private python3 $S/review_distances.py --out $D/review/review-distances-20261203.json
```

## Changes made on commit (2026-12-03)

- Absolute host paths in the provenance and intake records were replaced by
  repository-relative ones. The scripts now record repository-relative paths,
  no longer name a host virtual environment, take the scan from `--scan` or
  `K33_SCAN`, and stop with a message when an input is missing. Step 0 also
  writes the committed copy of the intake record, which the run had placed
  there outside the script, and Step 3 reads the frame bounds from `--frame`
  rather than a fixed path. Their algorithms are unchanged.
- `reference-surface/t1-surface-summary.json` was made valid JSON (finding 7).
- `provenance/transform-and-cleanup.json` was left out: its producer marks it
  `unconfirmed_private_only`, and #744 keeps it in `work/`.
- The generated `evidence/claims-and-limits.md` and `evidence/rerun-manifest.md`
  are replaced, corrected, by this README, and `evidence/evidence-register.json`
  by [register.json](register.json), which Step 5 now writes and checks. The
  replacements are not under an `evidence/` directory, because this repository
  pins every file there and these will change when the chain is rerun.
- The review script and its record were added.

## Open decisions

- Issues #744 to #750 were closed as complete, but findings 1 to 6 show that
  several of their definitions of done are not met. Reopen them, or record them
  as superseded?
- Fix and rerun the chain (winding numbers as #746 asks; the surface at the
  zero level of a distance field, or at 0.5 of a winding number; the frame
  applied to the pose it was fitted in; unsigned distances in Step 4; a real CAD
  step as #748 asks), or keep the 2026-11-19 study model as the K33 reference
  and retire this chain?
- The K33 scan has no record in `catalog/scans/`. Add one?
