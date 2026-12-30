# 993 Turbo · Suspension and driveline motion

Swiss 1PF316 · 18-inch wheels · 29 December 2026 · private Mac build

Open interactive twin (`index.html`) · 20-second 3D replay (`993-Travel.usdz`) · USD stage (`993-Travel.usdc`) · Selected poses (`checkpoints.csv`) · All corner records (`corners.csv`) · Inputs and extrema (`motion.json`)

**The current geometry fails the clearance check even at rest.** The schematic rear damper crosses the shaft. The front spring seat also intersects the simplified rim barrel by about 1 mm. These are conflicts in the model. The physical car, operating limits and fit remain unverified. The solver continues through conflicts so that the remaining poses can be inspected.

This revision adds motion to the previous twin (`../993-turbo-estimates-20261229/index.html`). The previous measurements, estimates, drawings and driving replay are unchanged. Open the local HTML for live inspection. Select an axle, then use **Closest lip** or **Peak outer CV**. Heave moves both wheels together, Opposite reverses right travel and Independent allows different heights. Whole car retains the other axle's settings. The rack always controls the front axle. Drag or use arrow keys to rotate.

Interactive suspension study (`Preview.png`)

### What moved

The model prescribes −80 mm droop through +80 mm bump in 2 mm wheel-centre increments. It samples the rack at 2 mm increments between estimated stops of −60 and +60 mm. Front left and right each have 81 × 61 states. The unsteered rear has 81 per side. Symmetry gives 5,022 solved poses and 10,044 corner records. The wheels share a chassis-fixed frame. Independent poses can be combined for split travel because there is no anti-roll, force or bushing coupling.

| Quantity | Front | Rear |
| --- | ---: | ---: |
| Straight camber at −80 / 0 / +80 mm | +3.34° / −0.33° / −3.10° | −0.88° / −1.17° / −1.59° |
| Straight toe-in per wheel at −80 / 0 / +80 mm | −1.00° / +0.04° / −1.09° | −0.46° / +0.17° / +0.74° |
| Camber across all positions | −4.09° to +7.87° | −1.59° to −0.88° |
| Toe-in change at fixed rack from that rack's zero-travel pose | −3.81° to +1.08° | −0.62° to +0.57° |
| Highest inner / outer CV angle | 11.44° / 26.64° | 10.20° / 10.78° |
| CV centre distance | 445.1–481.4 mm | 503.8–513.8 mm |
| Change from neutral distance | −22.6 to +13.7 mm | −8.6 to +1.4 mm |
| Total required span change | 36.3 mm | 10.0 mm |
| Damper compression relative to neutral | −71.3 to +89.5 mm | −69.6 to +74.6 mm |

The inside front wheel at full model lock and −80 mm droop gives the peak outer CV angle. The same side at +80 mm bump gives the peak inner angle. Both rear peaks occur at droop. At zero travel the inner and outer front wheel headings at lock have magnitudes 27.34° and 23.86°, including static toe. At lock, the outside-wheel path constrains the model. The inside tyre can scrub. Turning diameter alone cannot identify both wheel angles.

Positive X is forward, positive Y left and positive Z up. Positive rack commands a left turn. Positive wheel heading turns left. Toe-in is positive toward the centreline. The CSV provides per-wheel toe and equal-travel axle totals with the rack centred. At lock it gives heading and the toe change at that fixed rack, so steering does not masquerade as misalignment. Camber is positive with the top outboard. Service bands apply only to the DIN static reference. Alignment at zero is imposed by construction. No physical alignment result follows from this check.

### Clearance findings

All gaps are approximate millimetres. A negative value means overlap of the specified envelopes. A positive value leaves unmodelled surfaces and tolerances unresolved.

| Minimum signed gap | Front | Rear |
| --- | ---: | ---: |
| Tyre to nominal outer arch lip | −8.8 | −9.7 |
| Tyre to lip for 15 mm inward / outward depth shifts | −22.0 / +4.2 | −22.8 / +3.1 |
| Tyre to strut and spring envelope | +4.3 | +58.5 |
| Tyre to suspension arms including front tie rod | +86.5 | +108.3 |
| Rim barrel to suspension | −0.9 | +57.2 |
| Shaft to arm | +39.2 | +31.4 |
| Shaft to damper | +24.6 | −29.3 |
| CV housing to arm | +17.0 | +1.6 |
| CV housing to damper | +0.8 | +4.7 |
| Drive assembly to coil or spring seats | +108.0 | −22.0 |

- **Rear damper.** The shaft overlaps by 26.6 mm at rest and 24.6–29.3 mm over travel. The workshop illustration, item D (`../993-turbo-estimates-20261229/review/workshop-II.pdf#page=233`) identifies the fixing without its XYZ. A sensitivity run (`rear-damper.csv`) moves only the assumed lower eye in X, keeping the top fixed. At −90 mm relative to hub X the shaft clears the damper but the spring envelope still overlaps the drive by 3.3 mm. At −120 mm those two checks both clear. Neither station is a proposed relocation or a measurement. The twin retains the original +5 mm assumption.
- **Front spring seat.** The lower perch overlaps the simplified barrel throughout the sweep. Denser sampling gives about 1.1 mm overlap. The nearby outer CV housing also has less than 1 mm nominal margin to the damper. The real rim profile, seat and boot are essential to resolve this.
- **Arches.** Nominal static gaps are +20.6 mm front and +10.9 mm rear. The first sampled front conflict occurs at +46 mm at inside lock. The worst is +80 mm at that lock. Straight front travel stays clear of this lip. Rear overlap starts at +20 mm and peaks near +70 mm. Moving the inferred lip 15 mm outward removes both warnings. This depth change is a sensitivity case, without statistical confidence bounds.
- **Measurement priority.** Locate the rear damper eyes and CV centres in one frame, then survey the front lower perch, inner rim and CV boot. Record real bump and droop stops, rack stops, arch returns and liner depths. Check plunge capacity at both ends and joint articulation limits against part-specific data before any fit decision.

### Evidence and assumptions

**Reference data.** The handbook data (`../993-turbo-20261226/body/pdf/verified-data.json`) give 2,272 mm wheelbase and 11,740 mm turning diameter. The static evidence (`../993-turbo-estimates-20261229/evidence.json`) supplies the 1,411 / 1,504 mm tracks, 225/40 and 285/30 ZR18 tyres and static targets. See workshop 44-4 and 44-5 (`../993-turbo-estimates-20261229/review/workshop-II.pdf#page=263`), alignment card (`../993-turbo-estimates-20261229/review/workshop-II.pdf#page=266`) and Turbo comparison (`../993-turbo-estimates-20261229/review/front.html`). The front uses −20′ camber and +5′ total toe, divided equally. Rear uses −70′ and +10′ per wheel. Static reference tolerances checked are ±10′ front and ±15′ rear camber, ±5′ front and ±10′ rear total toe. The special rear arm 2 / arm 5 alignment gauge is a different quantity from wheel toe.

**Estimates.** The [964 donor and 993 drawing work](../993-turbo-estimates-20261229/README.md) supplies the body references (`../993-turbo-estimates-20261229/estimated-mounts.csv`) and shaft endpoints (`../993-turbo-estimates-20261229/estimated-shafts.csv`). The body holes locate assumed brackets with offsets. The other mounting and jacking points remain in the static layer. Parts of the old layout were schematic. Straight travel comparison (`linkage-comparison.csv`) preserves the raw tie and rear arm assumptions alongside the fitted version. At full bump, the unadjusted rear gives +4.27° camber and −4.10° toe per wheel, so using those drawing coordinates directly is highly misleading. All adjusted bracket positions belong only to this motion layer.

**Front model.** Two fixed-length legs from brackets linked to P3 and P5 locate the lower ball joint. A sliding strut axis passes through a top proxy using P4 width and height. The assumed steering-axis caster of 5°20′ sets its X. A fixed-length tie rod connects the upright to a translating rack. The [reported rebuilt 993 rack stroke](https://forums.pelicanparts.com/home/forum/porsche-forums/porsche-964-993-technical-forum/663211-random-notes-on-964-993-suspension/page7) provides the 120 mm proxy. Installed Turbo stops are unknown. Four fit conditions set outer tie X and Y, rack Z and the rack command for the 20° alignment check.

1. Use 20° inside and 18°15′ outside rotation from straight. The applicable wheel convention is assumed and the 1°45′ difference is a RoW Sport / S / 4S proxy.
2. At centre, impose zero first-order bump steer using ±1 mm. This is a modelling choice.
3. At assumed full lock, set the outside hub's longitudinal distance from the rear axle divided by the sine of absolute heading, plus half tyre width, equal to 5,870 mm. This approximates a kerb turning circle.

The left outer tie point becomes (−135.4, 546.9, 266) mm. Rack centre height is 225.6 mm. The benchmark occurs at 46.0 mm rack travel. The high predicted camber and toe excursions depend strongly on this assumed geometry.

**Rear model.** Five fixed-length links follow workshop 44-13 (`../993-turbo-estimates-20261229/review/workshop-II.pdf#page=273`) with brackets relative to P13 and P14. P15 serves as a provisional upper damper position. A [generic 993 rear axle graph, Fig. 5](https://forums.pelicanparts.com/7310702-post152.html) ([image](https://lh5.googleusercontent.com/-RkrDGWnxULo/T9-7Nez0Z0I/AAAAAAAAAM0/sziquZmnc9k/s800/fig5%25266.jpg)) provides approximate relative toe and camber trends at 20 mm intervals. The graph has different static settings and uncertain variant applicability. Digitisation is approximate to around 2′. Only changes from its own zero were used. The ±80 mm interval is an analysis window within that plot.

The least-squares fit penalises angular discrepancies in arcminutes and each inboard coordinate change divided by 15 mm. It allows five vertical and two grouped lateral shifts, bounded at ±65 mm. In arm order 1, 5, 2, 3, 4, the Z shifts are +24.2, +17.7, +23.0, −39.6 and −26.4 mm. Lateral shifts are +6.2 mm for the first three and −4.2 mm for the last two. Maximum discrepancy at the nine fitted stations is about 1′. This is a fit to the graph. Other geometries could match it too.

**Driveline.** At each prescribed wheel height a nonlinear solve determines X and Y translation and three upright rotations. Each outer joint moves with the upright. The inner joint stays fixed with its axis lateral. Inner articulation is the angle to the shaft line, outer articulation is the angle of the wheel axis to that line. Required plunge is the difference in centre span from static, positive for lengthening. Actual allocation between joints is unknown. The fixed centre coupling span of 1,413.2 mm has zero suspension-induced change by assumption. Centre-joint angles, tunnel clearance, torque reaction and powertrain motion remain unknown.

Moving only the inner lateral station to span bounds from the previous estimates gives peak outer angles of 26.1° and 27.1° front, 11.9° and 9.8° rear. The low and high cases in the CSV vary that one coordinate. The model has no joint rating, available stroke or boot geometry against which to certify these demands.

**Clearance method.** The [1997 Turbo photo reconstruction](../993-turbo-20261226/body/README.md) includes artificial wheel recesses. The calculation back-projects the 13 observed lip picks per axle through the fitted camera onto the estimated width surface before those cuts. It samples the resulting polyline at ≤2 mm and mirrors it to the opposite side. The tyre follows the unloaded [display section](../993-turbo-estimates-20261229/layout.py) with grooves filled. The rim barrel is an annulus of radii 218–228.6 mm. Arms use 18 mm rear, 23 mm front and 13 mm tie radii. Shaft, CV sphere and damper proxy radii are 16, 51 and 29 mm. A 68 mm coil envelope sits between 76 mm radius seats. Seat centres are fixed 37% of neutral shock length above the foot and 7% below the top respectively. Proxies use sampled surface distances and capsule or cylinder separations. Overlap magnitude is a screening metric. No inner tub, brake hose, spoke, loaded tyre, chassis flex, elastokinematics, hard-stop contact, dynamic forces or complete collision model is included.

### Reproduction and checks

[Solver](sweep.py) · [Numerical checks](verify.py) · Results (`verification.txt`) · [USD export](motion_usd.py) · [Viewer source](viewer.in) · Checksums (`SHA256SUMS`)

Keep the two source directories alongside this one. Rebuild in a new private sibling using the scripts and viewer template to preserve this snapshot. Use Python with NumPy, SciPy and usd-core, plus the Mac USD tools for export. Run `python -B sweep.py`, `python -B verify.py`, `python -B motion_usd.py` and `usdchecker 993-Travel.usdz` in that order.

Link closure, symmetry, zero-travel targets, duplicate-free grid coverage, cold starts and independently computed CV angles are checked. Local 1 mm resampling around selected extrema changed nominal arch minima by under 0.03 mm and the front rim result by 0.18 mm. Source uncertainty dominates numerical precision. Both 3D files were reopened and checked at key poses and every 37 frames. The offline viewer was exercised in Chromium and WebKit, including a narrow viewport.

The 30 fps replay starts neutral. Frames 30–190 show left lock with opposing wheel travel, 250–410 do the same at right lock, 440 returns to straight, 480 is full model bump, 560 full droop and 600 neutral. Playback timing is illustrative. The solve is quasi-static and does not simulate driving speed or tyre forces.
