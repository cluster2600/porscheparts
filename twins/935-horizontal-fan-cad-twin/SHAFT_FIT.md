# 935 shaft | Angular holdouts and retention

16 December 2026. Geometric study of the [separate components](COMPONENT_REVIEW.md).
The acquired drive is open. One OBJ unit is taken as 1 mm. All reported
distances depend on this unverified assumption.

## What the scan supports

To supplement the [axial holdout](MOUNT_EVIDENCE.md), split the shaft into
24 angular sectors of 15° and fit on alternating sectors. Swap the training
and evaluation sets. Both models include a quadratic axial trend and the
first two angular orders. Compare single angular orders 8–60 on the spline.
For the tip use phase 2πZ/p − kθ, with k in {−2, −1, 0, 1, 2}. Search axial
periods 0.5–3 mm at 0.025 mm spacing and refine around each training winner
at 0.001 mm spacing. Rank using training RMS only. Score radial distances
at the withheld scan vertices without area weighting.

| Region | Vertices | Largest angular gap | Winning fits | Held-out RMS in mm |
|---|---:|---:|---|---|
| 1 ≤ Z < 19 | 12,226 | 7.99° | Order 22 both ways | 0.121 / 0.153 |
| 26 ≤ Z < 35 | 5,919 | 56.38° | k = +1, p = 1.499 / 1.494 mm | 0.095 / 0.088 |

Orders 21 and 23 gave at least 0.376 mm held-out RMS. A ring pattern gave
0.171 / 0.166 mm and the opposite single helix 0.173 / 0.168 mm. The preferred
helix advances in +Z as θ increases. This corresponds to a right-hand
helix in the OBJ frame, preserved by the proper rotation into the drive frame.
The sector split cannot detect upstream mirroring or recover missing sectors.
The 1st and 99th percentiles of twice the measured radius were 17.90
and 19.51 mm at the tip. Those percentiles and the pitch spread are neither
nominal thread dimensions nor an uncertainty interval. Thread class, usable
engagement, tooth flanks and fit remain unresolved.

## What prevents torque transfer and axial clamping

- Project every STL triangle of each retaining part into XY. Compare its
  minimum radius with the largest vertex radius of every acquired drive
  triangle touching the same Z interval. This gives a conservative radial
  separation at any coaxial angle. The washer clears by at least 0.515 mm.
  The plain nut bore clears by at least 0.342 mm. **The modelled nut cannot
  engage the scanned thread.** The highest acquired tip vertex is 0.559 mm
  above the nut. This does not measure effective engagement.
- Intersect coplanar triangle footprints at the two mating planes. Nominal
  overlap is 412.97 mm² between hub and washer and 334.51 mm² between washer
  and nut. These are geometric areas only. They establish no clamp force.
- Move the acquired drive relative to the unmodified hub. Test the two
  rotation directions independently at 0.025° steps using CGAL surface
  intersections. The last clear and first crossing samples are +0.650° /
  +0.675° and −0.875° / −0.900°. For axial advance toward the hub at zero
  relative angle and 0.005 mm steps they are +0.035 / +0.040 mm. Closing
  the entire 0.200 mm nominal shoulder gap produces 3,495 crossing triangle
  pairs. The step sizes are sampling increments. These transitions give
  neither backlash nor a seating tolerance. Contact, preload, deformation
  and unresolved surfaces are excluded.

Verify the same donor's tooth profile, shoulder runout, thread hand,
pitch, diameters, nut, washer and axial stack before load-bearing use.
The present envelope permits geometric studies only.

## Reproduction

Use the private component directory as `COMPONENTS` and the original drive
datum as `DATUM`. Use the component study's Python environment and a new
private result path.

```sh
S=twins/935-horizontal-fan-cad-twin/source/component_review
"$P" "$S/shaft_fit.py" "$COMPONENTS" "$DATUM" "$OUT/shaft_fit.json"
"$P" -m unittest discover -s tests -p 'test_935_shaft_fit.py' -v
```

Receipt SHA-256 for the private run
`15087ef41ee9700137d8f4af3003d6f303c10e620f04562097d6f23ec9b69f74`.
