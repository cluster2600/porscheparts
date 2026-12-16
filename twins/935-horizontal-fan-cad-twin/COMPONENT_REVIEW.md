# 935 horizontal fan | Separate components and insertion study

16 December 2026 · Conditional geometry in the drive frame · No accepted joint

This trial implements the [mounting hypothesis](MOUNT_EVIDENCE.md) for the
horizontal 935. The measured drive stays open. The two OBJs are treated
as 1 mm per unit. Neither independent calibration nor a common donor has
been established. The original rotor CAD and both acquisitions remain intact.
Only the core of the fine nine-blade trial wheel is cut for this study.

## What the parts represent

| Objects | Evidence and assumptions |
|---|---|
| Drive | Acquired surfaces in the vertical shaft frame, shoulder at Z zero. The scan includes both moving and fixed surfaces. |
| Hub | A polar envelope of the shaft plus relief, at one index. The new lead-in, relieved land, arms A/C and blind holes are hypotheses. |
| Bearing, Carrier, Retainer, Screw1–4 | A single annular bearing envelope with unknown races. The B/D arms and detachable lower retainer are a proposed configuration. |
| Wheel, ClampRing, Bolt1–8, Lock1–8 | The eight rotor features set the phase and nominal radius of the replacement pattern. Head forms, through holes and counterbores are inferred. These fasteners do not join the eight drive posts. |
| Washer, Nut | Envelope for a possible axial restraint. No thread surfaces, preload or lock specified. A nominal 0.20 mm lift clears the acquired shoulder. This leaves the hub unseated. |
| Coupling, StudA–D, SleeveA–D, StrapBD, StrapAC, CapA–D | Proposed four-bush flex disc and crossing strips. No elasticity or thread engagement. Their shapes and functions remain provisional. |

The proposed torque path is shaft → hub → A/C → flexible element → B/D →
carrier → wheel. The proposed radial path goes from the wheel through the
carrier and bearing to the hub and shaft. A clamped axial path would need
a verified shoulder, bearing stops, nut, washer and locking method. Clearance
solids alone transmit no load. The phase and spacing were derived from the
prior trial. The visible pattern does not prove which fastener belongs to which part.

## Corrections and controls

1. Clip the shaft triangles at Z = 1 mm. Bound their swept radial projection
   in 1,408 angular cells and offset the outline by 0.125 mm. Keep the 22
   measured lobes and transition to a circular entry. This is an intentionally
   non-periodic clearance profile. It uses the same data for construction and
   comparison. It cannot establish a production spline or backlash.
2. Mesh each field separately in PicoGK. Subtract the central tool from the
   existing checked wheel with Manifold. Weld exact binary32 coordinates,
   then check connectedness, orientation, boundaries, degeneracy, duplicates
   and self-intersection. The two earlier fine simplification trials were
   rejected. Use 0.001 mm, except 0.0001 for Carrier and 0.008 for WheelTool.
3. The unrelieved hub cleared the carrier at rest but crossed both arms on
   descent. Raising it 12 mm produced **3,524.869 mm³** of common volume.
   Removing two sectors around B/D gave **0 mm³** at the same height.
   This removes material from the upper land. Check the remaining bearing
   support and stress before accepting any design.
4. Independent meshing left ten positive-volume conflicts at nominal seats.
   Project wrong-side vertices locally onto their mating planes. Maximum
   projection was 0.008077 mm. Audit every changed mesh again. No union
   of mating components was used to hide an intersection.
5. On the **43** corrected closed solids, check bounding boxes and exact
   mesh booleans where necessary. **0 of 903** pairs exceeded 1e-8 mm³.
   Against the acquired drive, CGAL found no crossing triangle pairs and
   the tested drive samples were outside the parts. Unknown surfaces and
   containment within the open scan cannot be assessed.
6. Place the carrier first. Lower the wheel and clamp, insert bolts from
   underneath and locks from above. Lower the hub, then install bearing,
   retainer and screws from below. Bring the drive up relative to this group.
   Add washer, nut, studs, sleeves, coupling, low strip, raised strip and caps.
   At a 0.25 mm axial step, 5,732 offsets including separated starts gave
   14,311 FCL surface queries with no detected blockage. The seated endpoint
   is checked separately. This omits inter-sample motion, tools, tightening,
   gravity, deformation and helical motion.
7. For a rigid turn about Z, compare the highest acquired drive triangles
   and lowest assembly triangles over every azimuth in common radial cells.
   At 0.05 mm radial spacing the wheel alone has at least 18.3437 mm axial
   separation. For the whole stack from radius 13.10 mm outwards the bound
   falls to **0.0170 mm** at the hub. The shaft core is excluded from this
   rotation comparison. The small positive bound is below scan uncertainty.
   There is no evidence for a safe running clearance.

| Shaft band, 12,226 samples | Inside the model |
|---|---:|
| Earlier harmonic profile at zero offset | 4,913 |
| Earlier profile with 0.30 mm additional radius | 477 |
| New profile at the selected index | 0 |
| New profile at +1° / −1° relative shaft angle | 15 / 17 |
| New profile one tooth pitch away | 282 |

The selected index has a minimum sampled signed distance of 0.114 mm and
median 0.259 mm on this band only. The next measurements should identify
the tooth form, shoulder-to-seat stack, shaft thread and retention method,
bearing reference and both race stops on the same assembly. Establish the
disc section and bushing geometry before evaluating torque and compliance.

## Replay

Use the fine results in [the earlier study](MOUNT_EVIDENCE.md). Here
`BASE` contains its drive datum, `MOUNT` is its output, `OUT` is a new private
directory, `P` is a Python 3.12 executable and `ROTOR` and `DRIVE` are the two
private OBJs. This run used .NET SDK 9.0.319, PicoGK 2.3.0, NumPy 2.2.6,
SciPy 1.17.1, Shapely 2.2.0, manifold3d 3.5.4, libigl 2.6.3 with CGAL,
python-fcl 0.7.0.11 and usd-core 25.11. Use absolute paths.

```sh
set -eu
umask 077
S="$PWD/twins/935-horizontal-fan-cad-twin/source/component_review"
F="$MOUNT/fine"
mkdir "$OUT"
"$P" "$S/prepare.py" "$ROTOR" "$DRIVE" "$BASE/drive/drive-datum.json" \
  "$MOUNT/mount-fine.json" "$F" "$OUT/input"
I="$OUT/input/inputs.json"
mkdir "$OUT/build"
cp "$S/Components.csproj" "$S/Program.cs" "$S/global.json" "$OUT/build/"
(cd "$OUT/build" && dotnet build -c Release)
for pitch in 0.4 0.2 0.1 0.05
do
  dotnet "$OUT/build/bin/Release/net9.0/Components.dll" "$I" "$pitch" "$OUT/s${pitch#0.}"
done
"$P" "$S/assemble.py" "$I" "$F/order22_plus_0.0" "$OUT/s1" "$OUT/production"
"$P" "$S/seats.py" "$I" "$OUT/production" "$OUT/corrected"
A="$OUT/corrected"
"$P" "$S/check.py" "$OUT/input" "$A" "$OUT/checks"
K="$OUT/checks/checks.json"
"$P" "$S/insertion.py" "$OUT/input" "$A" "$K" "$OUT/route.json"
"$P" "$S/sweep.py" "$OUT/input" "$A" "$K" "$OUT/sweep.json"
"$P" "$S/scene.py" "$OUT/input" "$A" "$K" "$OUT/route.json" "$OUT/scene"
usdchecker "$OUT/scene/935-components.usdc"
(cd "$OUT/scene" && usdzip 935-PicoGK.usdz 935-components.usdc && usdchecker 935-PicoGK.usdz)
"$P" -m unittest discover -s tests -p 'test_935_components.py' -v
```

To reproduce the ten initial contacts, run `check.py` on `production` with a
new output directory. It writes its receipt before exiting nonzero.
The 0.05 mm pass samples only the four caps. Their maximum relative change
in native volume fell from 1.23% (0.2 to 0.1) to 0.64% or less (0.1 to 0.05).
From 0.2 to 0.1 mm the changes were 0.104% for Hub, 0.020% for Carrier,
0.308% for Coupling and 0.390% for Nut, using the finer reference.
All inspection meshes use the 0.1 mm pass. These are volume
checks on the fields, not inertia or strength convergence.

Private outputs include individual STL files in nominal mm and the Z-up
OpenUSD stage in metres. On `/Fan935`, select `inspectionPose` to switch
between `assembled`, `detail` (wheel and drive hidden) and `exploded`.
The display offsets do not encode a motion sequence. There are no physics
joints or material assignments. This study authorizes no manufacture.

| Private receipt | SHA-256 |
|---|---|
| corrected/assembly.json | `a53b1d153d0af1e69f5da1e8ee40ccf4f4bf28d034c45f1ff778bd40724d5160` |
| checks/checks.json | `af086a8fae2cf79f79c73607217664e80f6af5524a392ab6e77f624d521a376f` |
| route.json | `127cd7bb634885a58813e7959317378a6bd0b1c68a4faef5ab165f07fb45d571` |
| sweep.json | `8a00215b4f813491ece50afe6ba19346473480abb7ced4e24567e3085a33daf1` |
| scene/935-components.usdc | `63e40b58775bbed824e7155a0dafc739f4c2205ba7fc452436b72d58b0b82602` |
