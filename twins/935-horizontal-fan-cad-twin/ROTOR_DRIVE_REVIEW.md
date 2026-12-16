# 935 specimen rotor and drive review · 16 December 2026

The specimen rotor now has two checked exports for inspection. Neither trial
direction seats the lobed end of the drive in this hub model. The
[interface contract](../935-horizontal-cooling-system-f0/interface-contract.json)
stays open. No fit, shaft role, physical clearance, CFD case, material,
gear ratio, speed, load capacity or manufacturing release follows.

## What changed

The previous refined export had six intersecting triangle pairs by the same
CGAL test. [Local tessellation](source/rotor_export.py) refines two conical
and two planar faces near a rear pad, using absolute chord and angle settings
of 0.00025 mm and 0.012 rad before meshing the full part. It checks that OCCT
reused triangulation. The source STEP remains byte-identical. This addresses
the export only. An earlier global OCCT interference analysis of the STEP
timed out. It has no passing result.

| Global settings in mm and rad | Triangles | Bodies | Boundary edges | Intersecting pairs |
|---|---:|---:|---:|---:|
| 0.020 and 0.10 | 328,920 | 1 | 0 | 0 |
| 0.005 and 0.05 | 1,135,870 | 1 | 0 | 0 |

[The mesh gate](source/check_rotor_mesh.py) uses the exact binary STL
coordinates. It also checks orientation, positive signed volume, duplicates,
degeneracy and manifold edges and vertices. The existing independent Warp
scorer rounds coordinates to six decimal places in mm for distance scoring
only. The fine mesh covers 70.66% of the scanned area within 0.5 mm and
90.53% within 1 mm. Conversely, 67.50% of its own area lies within 0.5 mm of
the scan. Both directions use area-weighted triangle-centre samples. The
filename accuracy is neither a calibration nor an acceptance limit.

[PicoGK](source/voxel_review/Program.cs) read the inspection mesh at three
pitches. The last two [integrals](source/voxel_convergence.py) changed by
0.1085% in native volume and 0.0249% in geometric polar moment. The latter
is the integral of squared radius over volume in mm⁵ about the model Z axis.
All 24 centreline samples were open at each pitch. These checks describe
the closed-section hypothesis H-HUB-INTERIOR. The true wall, bore profile,
mass and mass moment remain unknown. The earlier open rotor and its solver
receipts remain separate.

| Pitch (mm) | Native volume (mm³) | Surface integral Jz (mm⁵) |
|---:|---:|---:|
| 1 | 1,131,511 | 6,969,884,133 |
| 0.5 | 1,129,133 | 6,969,143,105 |
| 0.25 | 1,127,909 | 6,967,408,105 |

The [rear registration](BACK_PASS.md) improves two surface fits and worsens
the bore control. The [blade trial](BLADE_TRIAL.md) smooths the chord but
loses scan coverage. Both are retained outside the reference geometry.

## Which end could mate?

[Drive measurements](DRIVE_FIT.md) define a frame on the projecting lobed
end. The [opposite shaft study](source/opposite_end.py) finds a recessed band
at the far end. A visual 47° search direction is only a crop. A robust cylinder
fit to even vertices gives the axis. Its angle to the first flange normal is
89.883° and the shortest distance between fitted lines is 0.098 mm under
H-SCALE. The opposite band radius is 8.305 mm. Odd-vertex RMS is 0.693 mm
across the whole band and 0.100 mm outside the 45°–115° recess sector. There
is a 34.4° observation gap. A cylinder cannot describe that whole second
shaft. Neither datum identifies a gear or assigns input and output.

The [November partial surface](../../docs/research/935-horizontal-cooling/DRIVE_AXIS_CANDIDATE_20261104.md)
used a different provisional pose and a different surface. Its radius of 6.915
source units and 175.1° gap cannot be substituted for either fit here.
No earlier pose was transferred. The opposing end has no tested mate.

The [order check](source/bore_order.py) adds order 22 to radius, axial
slope and the first two angular orders. Alternate 2 mm axial bands provide
two train/test splits. On the drive (Z 1 to 19 mm), amplitude is
0.494–0.500 mm. On the bore (Z −21 to −3 mm), it is only 0.037–0.045 mm.
Bore test RMS falls by at most 0.0022 mm. Injecting a synthetic 0.5 mm term
after sampling recovers 0.517–0.523 mm. This checks the estimator only.
Acquisition smoothing and a possible fixture through the bore prevent a
conclusion about the real spline. A shared eightfold count also fails to
establish a shared circle. Mean post radius is 57.942 mm and mean front
head radius is 51.624 mm under the same scale assumption.

## Two deliberately conditional mating tests

[The test](source/compare_joint.py) places the rotor and drive axes together.
It places either rotor annulus at radius 13–15 mm on the drive shoulder,
using the raw rotor median Z of −26.205 or +0.067 mm. Flipping the front
uses a proper half-turn about X. Zero clock is arbitrary. No transform
is accepted. The figure projects all azimuths, so the 3D test decides
overlap in each trial.

- With zero offset, the 512 outermost sampled lobed vertices and 487 ring
  vertices are checked separately at each whole degree. At least one
  shaft witness lies inside the rotor solid at every angle on both sides.
  The ring overlaps at all 360 rear angles and none of the front angles.
- A second test uses 72 less extreme witnesses, the 75th, 80th, 85th and
  90th radial percentiles by index in each of 18 one-mm shaft bands. It
  assumes a through-shaft must reach the far annulus. The 36.766 mm tip
  height less the 26.272 mm annulus span permits offsets of 0–10.495 mm.
  Each direction uses 22 offsets and 360 angles. Every one of the 15,840
  poses has an inside witness on both exports. The smallest worst sampled
  depths on the fine export are 1.182 mm rear and 0.828 mm front.
- libigl pseudonormal distances use the closed audited rotor. The drive
  remains an open scan. The report subtracts the maximum half-step motion
  from the least worst depth for a nominal sampling bound. It combines
  circumferential chord and axial half-step in quadrature. It excludes
  calibration, registration, reconstruction and measurement errors.
  Positive overlap is a reason to reject this trial. A negative sample
  cannot establish clearance. Relative clocking is not an operating sweep.

## Next evidence

Identify the exact donor and photograph the installed stack and disassembly
order, including both shaft ends, the underside of the fan and any coupling
and retention. Record the actual seating face, axial stack and torque path.
Check the empty bore without a fixture at several depths. Measure two
independent nonparallel dimensions per specimen with dated traceable
uncertainties. Check them with [the scale tool](../935-horizontal-cooling-system-f0/source/check_scan_calibration.py).
Obtain the split rear acquisition or common fiducials and establish the
actual wall section. Repeat the comparison before creating a functional
joint. Keep [all assumptions](hypotheses.json) explicit.

## Reproduce privately

Use a fresh private output tree, original OBJ files, the specimen STEP from
the [existing pipeline](README.md), and its independently recorded SHA-256.
The 16 December STEP hash was
`9a0ed6e5f067e0e00a8ef6a1de6d52a48aaa429298c9861efa90f460c7666978`.
STEP exports with different headers can differ in digest. Only supply a
hash after verifying the source and frame.

The Mac run used Python 3.12.13, NumPy 2.5.5, SciPy 1.18.1, build123d 0.11.1,
OCP 7.9.3.1, libigl 2.6.3 with CGAL, Matplotlib 3.11.2, VTK 9.7.2, Warp
1.19.0 on CPU, OpenUSD 26.11, .NET SDK 9.0.319 and PicoGK 2.3.0.
Set P to the CAD interpreter with libigl and OpenUSD available, W to the
Warp interpreter, and OUT to an unused absolute path. Run from the repo root.

```sh
set -eu
umask 077
S="$PWD/twins/935-horizontal-fan-cad-twin/source"
mkdir "$OUT"
mkdir "$OUT/rotor"
"$P" "$S/drive_datum_fit.py" "$DRIVE" "$OUT/drive"
D="$OUT/drive/drive-datum.json"
"$P" "$S/opposite_end.py" "$DRIVE" "$D" "$OUT/opposite"
"$P" "$S/bore_order.py" "$ROTOR" "$DRIVE" "$D" "$OUT/bore-order.json"
for grade in inspection fine
do
  M="$OUT/rotor/$grade"
  "$P" "$S/rotor_export.py" "$STEP" "$STEP_SHA256" "$M" --resolution "$grade"
  "$P" "$S/check_rotor_mesh.py" "$M"
  "$W" "$S/score_twin.py" "$ROTOR" "$S/../params/frame.json" "$M/rotor.stl" "$M/score.json" "specimen-$grade"
  "$P" "$S/compare_joint.py" "$ROTOR" "$DRIVE" "$D" "$M" "$OUT/joint-$grade"
done
M="$OUT/rotor/inspection"
"$P" "$S/inspection_scene.py" "$DRIVE" "$D" "$M" "$OUT/joint-inspection/joint.json" "$OUT/935-inspection.usdc"
usdchecker "$OUT/935-inspection.usdc"
cp -R "$S/voxel_review" "$OUT/review"
dotnet build "$OUT/review/RotorReview.csproj" -c Release
for pitch in 1 0.5 0.25
do
  dotnet "$OUT/review/bin/Release/net9.0/RotorReview.dll" "$M/rotor.stl" "$M/audit.json" "$pitch" "$OUT/rotor/pitch-$pitch"
done
"$P" "$S/voxel_convergence.py" "$OUT/rotor"
"$P" -m unittest discover -s tests -p 'test_935_rotor_drive_review.py' -v
```

The [OpenUSD scene](source/inspection_scene.py) uses metres and Z up.
Select `inspectionPose` on `/Inspection`. The default `exploded` translates the
blue rotor hypothesis by 120 mm for display. The ochre scan stays in its
own frame. Both `rear_trial` and `front_trial` deliberately show rejected
zero-offset hypotheses. No collision or physics schema is assigned.
Keep every scan-derived asset and detailed receipt private.
