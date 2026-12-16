# 935 drive inspection at the lobed end

The drive and the rotor remain in **separate frames**. This study describes
the projecting end of the gearbox-side disk in the owner's candidate drive.
It does not establish the function of its posts or the identity, engagement,
clearance, timing or load path of any mating part.

## Input and scope

The [original scan audit](../../docs/research/935-horizontal-cooling/scan-summary.json)
records one open surface with 29,476 boundary edges. It supports local
surface inspection only. The [program](source/drive_datum_fit.py) rehashes
the original OBJ against `DRIVE_SCAN_SHA256` in [fan_common.py](source/fan_common.py),
without a cache. It checks the original 1,256,836 vertices and 2,484,656
triangles by count and keeps the original vertex ordering. All lengths
below use the owner's [H-SCALE](hypotheses.json) assumption of 1 mm per
source unit. Calibration and redistribution rights remain unresolved.

## Frame and test

Zero-based even vertices determined the selection windows and the fits.
Odd vertices provide a within-scan check. Their proximity to training
points limits independence. A second capture and specimen measurements
would be needed for metrology. The numerical screen requires at least 90%
of held-out points within 0.2 mm and no azimuth gap over 90°. These are
diagnostic settings only. The filename supplies no uncertainty or fit
tolerance.

- For this OBJ the search starts on the end with a projecting lobed band
  and a narrower tip. A robust plane fit to the wide annulus between radii
  50 and 54 defines +Z toward the tip. The origin uses the transverse
  centre of the lobed band and the median Z of the shoulder at radii 13–15.
  +X projects the source +Y onto the flange plane. The JSON matrix acts
  on homogeneous column vectors. Its determinant is +1.
- A line between independently fitted centres on the lobed band and
  tip differs from that normal by 0.395°. The lateral disagreement is
  0.143 mm. Treat the axis as a candidate frame only.
- The shaft fit searches angular orders 2–60 on the lower band and
  helical signals with phase `2πz/p − θ` at p from 0.50 to 3.00 mm in
  0.01 mm steps on the tip. SciPy soft-L1 least squares (scale 0.1 mm)
  refines the mean radius and axial slope, sine and cosine coefficients
  at the peak, and either a second harmonic or the pitch. A complex-power
  calculation evaluates radial residuals on held-out vertices.
- Eight sectors around the shaft isolate the projecting posts. Circles fit
  each observed side band independently between Z −30 and −17. Neither
  shared radius nor equal spacing is imposed. Their diameters describe
  the sampled envelope. The reported upper Z is the 99th percentile of
  held-out points in each sector between Z −18 and −10.

## Local results

| Observed patch | Radius window (mm) | Median Z (mm) | Odd vertices | Axial RMS (mm) |
|---|---:|---:|---:|---:|
| Shoulder | 13–15 | 0 | 220 | 0.055 |
| Ring | 26.8–29 | −3.961 | 254 | 0.011 |
| Flange, inner sample | 50–54 | −33.853 | 1,271 | 0.025 |
| Flange, outer sample | 61–63 | −33.849 | 719 | 0.027 |
| Tip end | 5.5–7.5 | 36.766 | 82 | 0.024 |

All 2,546 held-out points in these windows lie within 0.2 mm of their
planes. The five open STEP faces are trimmed to those inspection windows.
The trim radii do not locate physical edges. The build123d read-back
checked face type, area, two wires per face and zero solids. OCCT distances
from the held-out points agreed with absolute axial residuals to within
1e−11 mm. That agreement checks numerical consistency of the file.

| Band by Z (mm) | Signal | Mean Ø at reference Z (mm) | Held-out radial P05–P95 (mm) | Within 0.2 mm, signal / mean cylinder |
|---|---|---:|---:|---:|
| 1–19 | 22 cycles per turn | 23.319 | 11.038–12.147 | 86.7% / 23.0% |
| 26–35 | 1.504 mm helical period | 18.771 | 9.044–9.689 | 84.6% / 63.2% |

Both shaft descriptions **fail** the screen. The tip has a 57.1° gap in
azimuth. Neither signal identifies a standard spline or thread. Five of
eight post fits pass. The eight centres lie at radii 57.784–58.075 mm
with consecutive spacings 44.730–45.152°. Their fitted diameters span
5.139–5.592 mm. The STEP omits the shaft surfaces and posts. No solid,
assembly, solver boundary or manufacturing definition is supplied.

## Reproduction

Run at the repository root with the original OBJ and an unused private
destination outside the repository. The recorded run used Python 3.12.13,
NumPy 2.5.5, SciPy 1.18.1, build123d 0.11.1, OCP 7.9.3.1 and Matplotlib
3.11.2. The [synthetic tests](../../tests/test_935_drive_datum_fit.py)
use different periodicities and inject a held-out shoulder fault.

```sh
umask 077
P="$HOME/.local/share/porscheparts-tools/build123d-mcp-venv/bin/python"
"$P" -m unittest discover -s tests -p 'test_935_drive_datum_fit.py' -v
"$P" twins/935-horizontal-fan-cad-twin/source/drive_datum_fit.py "$DRIVE_OBJ" "$PRIVATE_OUTPUT"
```

Keep `drive-datum.json`, `drive-datum.step` and `drive-sections.png` private.
The JSON includes the transform, selections, held-out counts, residuals,
runtime versions and per-run hashes.
