# F3 C2 clearance variant

[Three new solids](cad/lap-c2.step) · [Geometry checks and file hashes](cad/result.json)

Overlay the STEP at the origin of the [original C2 cell](../../../../../parts/964-central-cell-f3/derived/cell.step) in millimetres. Omit the separate flush divider from the [zero-gap trial](../lower/README.md). All three additions run from X 450 to 1817. A 276 × 3 mm divider spans Y ±138 at Z 294–297. Two 16 × 12 mm rectangular rail envelopes sit beneath it at |Y| 122–138 and Z 281–293. The 1 mm gaps and rail dimensions are arbitrary sensitivity inputs. All three parts float. No adhesive, fixing, restraint or load path has been modelled. The geometry leaves the lower channel open along the edges.

## What fits in the nominal model

Start with the open cell, platen and cheeks. Omit the cover, headers, roof rails, drive and services. Remove the lower gauge before inserting either rail. Insert left rail, right rail, then panel. Insert and remove the upper gauge before fitting the cover. Both trial gauges occupy X 454–1813 and |Y| ≤136, with Z 200–291 for the lower and 300–443 for the upper.

| Minimum separation during vertical stroke, mm | Nominal | Independent ±0.25 mm shifts |
|---|---:|---:|
| Lower gauge | 3 | 3 |
| Each rail | 1 | 0.75 |
| Panel | 1 | 0.50 |
| Upper gauge | 3 | 2.75 |

Each swept box covers a continuous 1,300 mm stroke. The sensitivity case expands the reimported boxes by 0.25 mm in each direction. This covers independent X, Y and Z translations of the three added parts. Gauges, fixtures and cell stay fixed. The case excludes rotation, dimensional error, sag, access for tooling and retention during assembly.

The rail-to-panel projection per rail measures 21,872 mm² nominally and at least 21,180.75 mm² under the assumed translations. The rail-to-web projection remains 16,404 mm². The calculation intersects projected planar faces. Worst-case relative shifts reduce the panel overlap by 0.5 mm in each in-plane direction for each rail considered separately. These projected areas provide no evidence of joint strength.

The static check includes the completed C2 cell, drive and service envelopes. The panel clears the rod by 17 mm nominally and 16.75 mm under the position variation. A +2 mm Y shift produces 4,101 mm³ of web interference. A −2 mm Z shift intersects each rail by 21,872 mm³. The original single gauge conflicts with the new panel. Leaving the lower gauge in place blocks the rails. Installing the cover early blocks both panel insertion and upper gauge removal.

## Replay

Use build123d 0.11.1 and a fresh output folder. Run from the repository
root after the [baseline replay](../../README.md#reproduce).

```sh
F=twins/964-chassis/cell-f3-20261216
R=work/964-f3-replay
python3 -I -B "$F/mechanics/lap/lap.py" "$R/cad" "$R/lap"
python3 -I -B -m unittest discover -s tests -p 'test_964_f3_lap.py'
```

The [regression](../../../../../tests/test_964_f3_lap.py) checks retained
files and projected areas. Compare new outputs separately.
