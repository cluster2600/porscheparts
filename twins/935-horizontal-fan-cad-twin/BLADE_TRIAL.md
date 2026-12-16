# Chord fairing and blade root trial

**Keep the existing master.** The trial reduced visible-section curvature
variation at all 18 radial stations. It also reduced the share of the scanned
blade area within 0.5 mm of the CAD by 0.52 percentage points.

## Reproduce locally

Use the original rotor OBJ and a new private output directory outside the
repository. The script verifies the OBJ against the pinned hash in
`source/fan_common.py` before reading the scan, without a cache.

```sh
python twins/935-horizontal-fan-cad-twin/source/blade_trial.py "$OBJ" "$PRIVATE_OUT"
python -m unittest discover -s tests -p 'test_935_blade_trial.py'
```

The 2026-12-16 run used Python 3.12.13, NumPy 2.5.5, SciPy 1.18.1,
build123d 0.11.1, VTK 9.7.2 and Matplotlib 3.11.2. The private outputs are
`sections.png`, `score.json` and a compatible candidate `blade.json`. The
score records input and output hashes, tool versions and per-station results.
The original scan had 26 zero-area facets. They carry zero area weight.

## Profile comparison

The candidate preserves the first and last four offset knots, including
the two anchors used to round the ends. Each side uses a common linear
least-squares map on the radial polynomial coefficients. It penalises
changes in the second divided differences along the nonuniform chord
grid, allowing a quadratic camber line to survive. The weight of 0.5 was
selected during exploration on this scan. The original section observations
remain unchanged in the private candidate.

Ripple is the RMS first difference of discrete curvature over 10–90% of
the chord. Curvature here is the change in heading divided by the mean
length of the adjacent segments of the unwrapped CAD input polygon.
The 18-station mean gives each station equal weight.

| Metric | Master | Trial |
|---|---:|---:|
| Mean ripple (1/mm) | 0.009109 | 0.005860 |
| Ripple at r = 134.446 mm (1/mm) | 0.016668 | 0.007157 |
| Area within 0.5 mm | 65.97% | 65.45% |
| Area within 1 mm | 92.81% | 92.62% |
| Median distance (mm) | 0.3363 | 0.3419 |
| 95th percentile (mm) | 1.1087 | 1.1144 |

Surface distances use all 406,948 original facet centroids at 93 ≤ r < 134 mm
(60,737.844 mm²), weighted by facet area. VTK queries the tessellated single
blade replicated at nine specimen angles. Each single blade passed the
OCCT validity check. Both fits used this same scan. These paired diagnostics
use unfused blades with the same tessellation settings, so compare the two
columns here separately from the full-rotor scorecard. Small differences
can depend on tessellation. The private score also reports the tip zone
and 18 individual bands within 0.35 mm of each station.

## Root evidence

Use the r = 93 mm section to project vertices into the central 47.5–52.5%
of the chord. On each side of each blade, measure the outward offset from
that section and fit a local drum line and blade flank. Compare their sharp
intersection with a tangent circular arc of radius bounded by 0–8 mm.
Even-index OBJ vertices fit the lines and arc. Odd-index vertices check
their distances. The shared frame and blade placement still use the whole
scan. Each of four samples (drum, flank, arc fit and arc check) needs at
least 12 points, with at least 2 mm radial coverage on the blade flank.

All 17 evaluable windows had lower check RMS with an arc. Blade 1 (zero-based)
had only one upper drum point in the fit. The 2D trial radii spanned
4.57–6.99 mm on the upper side and 3.03–5.10 mm on the lower side.
This supports a rounded transition near mid-chord. The 3D radius remains
unknown. Extending the fit requires coverage along the chord, normal and
tangency checks, and resolution of the back-pass registration. No blend
was added to the CAD. Scale remains owner-declared and no functional,
strength or manufacturing qualification follows.
