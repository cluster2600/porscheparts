# R2e local corner study for #452

20 December 2026, fixed before generation. The owner chose a larger
blend at the two rear alternator corners only. This is a numerical
layout hypothesis. The alternator envelope has no measured fit. No
settings sweep, volume mesh, solver or physical work is part of this run.

## One candidate and one control

Use the [R2d card](../study-r2d.json) as control and change only
`local_corner_blend_mm` in the [R2e geometry](../study-r2e.json).
The two centres in mm are (±√(70² − 45²), −5, 225), where the 70 mm
cylinder about Z = 180 meets the plenum top and rear plane. Let D be
distance to the nearer centre. Keep the 1.5 mm voxel, the rear plane,
the 12 mm cylinder union and the branch cones fixed.

Use the R2d shared-plane and side mean at 12 mm for D ≥ 36 mm. Use
the same mean at 18 mm for D ≤ 12 mm. The single 50% increase adds four
voxel pitches to each half-width. Between the two distances, interpolate
the two scalar values with weight t²(3 − 2t) on the wider mean, where
t = (36 − D)/24. Keep all 24 midpoint samples. No radius selection from
the output. The [generator](generate.py) derives its build inputs from
the pinned R2d sources in a disposable project.

## Execution and decision

1. Run the frozen R2d generator first. Use the cached linux/amd64
   PicoGK image `sha256:7c7048431256c455d1396c2e71e38be15b6d0d5d035f41fdde03de47a9025ccd`
   offline, with software rendering, at most four CPUs, 8 GiB of memory,
   no swap and a 15 minute timeout per generation. Run one job at a time.
   The installed SDK is 9.0.317. The [November run](../results/cfd/r2d-admission-20261118/runtime.json)
   used 9.0.318 and different binaries. Record the hashes.
2. Require the [original STL digest](../results/cfd/r2d-admission-20261118/generation-r2d.json)
   or independently reproduce the original 918,704 triangles and
   [R2d audit](../results/cfd/r2d-admission-20261118/audit-r2d.json)
   with both counted edges at the same corners within one voxel, the
   same classifications, and the same rejection. Otherwise stop before R2e.
3. Generate R2e once using the same runtime. Use the unchanged
   [5 mm preparer](../source/prepare_duct_cfd_r2.py) at the original test
   flow 2.285161488875746 and the independent R2e surface audit. Cap each
   preparation and audit at 8 GiB and 15 minutes. Keep attempts and large
   outputs outside Git. A setup failure may be corrected and retried in
   a fresh directory without changing these terms.
4. Keep the original 30° sharp-edge rule, 3 mm classification tolerance
   and one-voxel surface distance check. Require port rims unchanged
   within 0.000001 mm, no re-entrant length at any hard junction and no
   unexplained sharp edges. Report thin triangles separately. Even a pass
   admits only a future mesh trial. #452 still requires an admissible
   mesh and evidence of mesh independence.
