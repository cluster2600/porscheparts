# 935 horizontal fan | What holds the wheel on the shaft?

16 December 2026 · Reconstruction study · No accepted joint

The best-supported working model has **three separate functions**. The
vertical shaft drives a female splined centre. A washer and nut probably
retain that centre axially. A flexible element appears to transmit torque
between two opposed pairs of fasteners, from the centre to the fan wheel.
A bearing allows the parts to be supported separately. Which fasteners
belong to which part, the race seats, the clamp stack and the purpose of
the crossed straps still need a section or teardown of the same specimen.

This study concerns the historical horizontal 935 only. One OBJ unit is
assumed to be one mm. The scans are separate products from
[Wolfe Classics, fan](https://www.wolfeclassics.com/shop/p/porsche-935-fan-3d-scan)
and [drive](https://www.wolfeclassics.com/shop/p/porsche-935-fan-drive-3d-scan).
Common donor and independent scale checks remain outstanding. All numbers
below are conditional. No matching dimensioned Porsche assembly drawing was
found in this review.

## Evidence and limits

- The [Freisinger listing](https://www.freisinger-motorsport.de/en/part/693)
  spans 934, 935 and 962 IMSA. Its [loose parts](https://www.freisinger-motorsport.de/storage/app/uploads/public/66a/be6/361/66abe636106d5784985654.jpeg)
  distinguish a nine-blade wheel with eight perimeter holes, a carrier with
  two raised crescents, bearing, rings, a four-bush coupling and crossed
  strips. See also the [shaft](https://www.freisinger-motorsport.de/storage/app/uploads/public/66a/be6/362/66abe6362eed2889303810.jpeg)
  and [guide](https://www.freisinger-motorsport.de/storage/app/uploads/public/66a/be6/365/66abe6365e234573502108.jpeg).
  The eight drive posts at mean radius 57.94 and eight rotor heads at
  51.62 do not coincide. A guide attachment is plausible.
- The [used assembly](https://forums.pelicanparts.com/porsche-911-used-parts-sale-wanted/953787-sale-factory-used-934-935-962-flat-fan-assembly-mag.html)
  includes a 934 wheel. Its [shaft, washer and nut](https://forums.pelicanparts.com/uploads26/41492581522.JPG)
  support retention. Two underside images show a female centre and inner
  and outer hardware circles. [2017 view, pe06](https://forums.pelicanparts.com/uploads26/91492581522.JPG)
  and [2021 view, pe14](https://forums.pelicanparts.com/uploads26/Fan_pic_2_1_1631150276.jpg)
  are family-level evidence. Two images do not establish two independent cars.
- The [Racecarsdirect set](https://racecarsdirect.com/Advert/Details/134936/porsche-935-flat-fan-fiberglass-airguide-fan)
  shows [four exposed studs, d01](https://racecarsdirect.com/content/UserImages/134936/767698.jpg?v=4)
  and a [side view](https://racecarsdirect.com/content/UserImages/134936/767696.jpg?v=4).
  A [rebuilt engine, e03](https://retro-sport.com/complete-935-engine)
  shows crossed straps secured at four corners. The photographs can represent
  different variants or assembly states.
- [Bahn Stormer, p. 5](https://rsp.pca.org/BahnStormer/Bahn_2009_12web.pdf#page=5)
  describes a right-angle drive and rubber cushioning. An owner discusses
  [the OE arrangement](https://forums.pelicanparts.com/porsche-911-technical-forum/779938-d-zug-flat-fan-installation-3.html)
  and [nut access before the coupling](https://forums.pelicanparts.com/porsche-911-technical-forum/779938-d-zug-flat-fan-installation-4.html)
  in a retrofit thread. The [EB flexible coupling](https://eb-motorsport.com/shop/flat-fan-guibo/)
  is a reproduction. No tool size, torque or part number is adopted from these sources.

## What discriminates the mounting hypotheses?

**Orientation.** In the [previous comparison](ROTOR_DRIVE_REVIEW.md) the
drive ring interfered at all 360 sampled angles with the rotor rear toward
the gearbox. The better trial places the open lip toward the drive and the
raised pads up. In drive coordinates apply Rx(180°), translate +0.06653 in
Z, then Rz(+4.17268° modulo 360°/22). Invert in reverse order with opposite
signs. The shoulder defines zero. This is only a test pose.

For both baseline exports, the lowest rotor and highest acquired drive
triangle supports were bounded for every intersected radial bin of width
0.25, 0.10 and 0.05 mm. All relative angles are covered. The lower bound
on axial separation is +3.031 mm from radius 17.5 to 140 and +4.937 mm from
53 to 62. At 13–17.5 it is −0.187 / −0.163 mm, inconclusive at the seat.
The drive is open. Missing surfaces, fasteners, the guide, deflections and
temperatures are outside this check.

**Spline count.** On each underside photo, 720 rays with radii 22–38 px
sampled the first intensity crossing. Ellipse correction, Fourier orders
5–60 and a separate peak counter give 22 at every threshold from 90 through
140 in steps of 10. At 150 a missing crossing invalidates the 2017 contour.
The images supply no dimensions.

The weak full-bore result in the previous review still applies. Restricting
the test to the longest sector populated in every 10° × 1 mm cell between
Z −15 and −3 gives 1,291 samples from −140° to +20°. Fit a quadratic axial
trend plus orders 1–4, add one order from 8–60 and swap alternating axial
bands for evaluation. Mean held-out bore RMS falls from 0.1478 to 0.1274 mm
at order 22, ahead of 21 and 23. The shaft independently favours 22. Across
22 indexed positions the median raw radius difference (bore minus shaft)
is negative at every position, ranging from −0.295 to −0.175 mm. A match
in count does not establish conjugate tooth profiles.

**Solid trials.** The shaft's two-harmonic radial fit was used as a cutter
on copies of the model. The same coefficients at orders 21, 22 and 23
gave best RMS 0.507, 0.152 and 0.480 mm on 6,115 odd shaft vertices over
180 phases per pitch. At 22 with half-pitch error RMS reached 0.751 mm.
This phase search uses the evaluation points. The cut is derived from the
shaft and cannot independently validate the female form.

| Fine export, zero lift | Shaft points inside | Deeper than 0.2 mm | Worst depth, mm |
|---|---:|---:|---:|
| Original smooth CAD | 8,501 | 7,021 | 1.360 |
| 22-cycle cut | 4,913 | 496 | 0.687 |
| Same cut +0.30 mm radially | 477 | 157 | 0.462 |

The denominator is 12,226 acquired shaft vertices at 1 ≤ Z < 19. The 0.2
threshold is a diagnostic bin. These are sampled signed distances, with
neither area weighting nor an uncertainty correction. The coarser export
gave 7,036 / 494 / 157. Lifting by 0.25 or 0.50 mm still leaves conflicts
and can lose shoulder contact. No cut or offset is acceptable for manufacture.

Two failed STL discretizations had 8 and 6 intersecting triangle pairs.
Preserve their failed audits. The two retained grids use the same continuous
wave with vertex and midpoint sampling respectively. Both cuts on both grids
pass the mesh audit. PicoGK 2.3.0 independently classified the same points
at 0.5 / 0.25 / 0.125 mm. Any-depth inside counts were 5,689 / 5,263 / 4,868
and 1,266 / 631 / 518 for the enlarged cut. All centreline probes were
open. The point counts remain sensitive to discretization.

**Retention.** On 5,919 tip vertices at 26 ≤ Z < 35, compare waves
`2πz/p − kθ` with k = +1, −1, 0, +2, −2 and periods 0.50–3.00 by 0.01 mm.
Choose p on training bands only. The +1 wave at 1.49–1.50 mm gives
0.092–0.093 mm held-out RMS, against 0.167–0.174 for rings and 0.177–0.185
for the opposite helix. Four other axial windows give the same preference.
This is evidence of a thread-like surface. Nominal diameter, thread class,
hand on the physical part and usable engagement require direct checks.

Annulus span is 26.272 mm and exposed tip 10.495 mm. Above Z 28 the
centred radial envelope is 18.145 mm in the CAD, 18.392 in the visible
scan. A centred rotating hexagon of 27 / 30 / 32 mm across flats would
leave +2.56 / +0.82 / −0.33 mm against the smaller bound. A negative
reserve fails this conservative screen only. The window omits the seat,
washer, engagement, locking and tool access. No nut size is specified.

**Coupling.** Local fits 1.7 mm above the rear pad plane pick up four
protrusions, with gaps 54.27°, 127.60°, 52.52°, 125.61° and opposed
spans 54.95 and 54.97 mm. The old CAD's two holes are unconfirmed.
An affine correction using the outer eight positions gives 54–57° and
124–125° on d01, versus 88–92° on e03. Perspective and parallax remain.
A rigid square fitted to the scan gives 8.64 mm RMS. Allow one opposed
pair to rotate by 36.61° and the residual falls to 0.35 mm. This extra
degree of freedom tests a possible assembly state. It establishes neither
movement nor a permissible twist of the rubber.

**Decision.** Obtain two independent dimensions per scan, a matched pair of
tooth sections, a view of the hub with coupling removed, and an axial section
resolving washer, nut, shoulder, bearing races and the two stud carriers.
Check the real engagement and retention before assigning a joint. No rotation
under power, stress calculation, CFD release or physical validation follows.

## Private replay

Use the original paths, STEP receipts and two checked export folders from
[the preceding run](ROTOR_DRIVE_REVIEW.md). Set BASE to its output and OUT
to a new path. P needs NumPy 2.2.6, SciPy 1.17.1, Pillow, manifold3d 3.5.4,
libigl 2.6.3 with CGAL and OpenUSD 25.11. The Mac used .NET SDK 9.0.319.
For the optional image step, use the four original JPEGs named as above
with lowercase .jpg and the private landmarks.json. Keep images and all
geometric outputs outside Git.

```sh
set -eu
umask 077
S="$PWD/twins/935-horizontal-fan-cad-twin/source"
D="$BASE/drive/drive-datum.json"
mkdir "$OUT"
for grade in inspection fine
do
  M="$BASE/rotor/$grade"
  "$P" "$S/mount_screen.py" "$ROTOR" "$DRIVE" "$D" "$M" "$OUT/mount-$grade.json"
  "$P" "$S/mount_trial.py" "$DRIVE" "$D" "$M" "$OUT/mount-$grade.json" "$OUT/$grade"
done
"$P" "$S/retention_test.py" "$DRIVE" "$D" "$OUT/mount-fine.json" "$OUT/retention.json"
"$P" "$S/mount_scene.py" "$DRIVE" "$D" "$OUT/mount-fine.json" "$OUT/fine" "$OUT/scene"
usdchecker "$OUT/scene/935-mount.usdc"
if [ -n "${PHOTOS:-}" ]
then
  "$P" "$S/photo_mount.py" "$PHOTOS" "$OUT/photo.json"
fi
cp -R "$S/shaft_review" "$OUT/shaft_review"
dotnet build "$OUT/shaft_review/ShaftReview.csproj" -c Release
for pitch in 0.5 0.25 0.125
do
  dotnet "$OUT/shaft_review/bin/Release/net9.0/ShaftReview.dll" "$OUT/fine" "$pitch" "$OUT/vox-$pitch.json"
done
"$P" -m unittest discover -s tests -p 'test_935_mount_screen.py' -v
```

Select `inspectionPose` on `/Inspection` in the private stage (metres, Z up).
Blue is the trial cut and ochre the acquired drive. In `trial`, hide Rotor
to see the red conflict points. The green lines at an artificial height
depict the square and crossed straps only. The `exploded` variant separates
the two parts by 115 mm for display. No physics or material is assigned.
