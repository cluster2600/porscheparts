# F3 C2 lower divider experiment

[Cell with divider](cad/cell-lower-c2.step) · [Two sequential trial gauges](cad/gauges.step) · [Checks and hashes](cad/result.json)

The 21st solid spans X 449–1818, Y ±139, Z 294–297 mm in the assumed F3 design frame. From the floor top at Z 197 to the divider top is 100 mm. The free height under the divider is **97 mm**. The four nominal end faces meet the web and bulkhead envelopes. The plate clears the assumed C2 rod by 17 mm and the service envelopes by at least 81.70 mm at rest. Drivetrain motion and access to install the linkage remain unresolved. This alternate cell applies only to C2.

## Sequence under test

Leave the roof rails, headers, cover, drivetrain and services out. Keep the platen, cheeks and open cell fixed. The gauge file shows both positions together for reference. Use one at a time.

1. Lift the lower gauge (Z 200–291) before introducing the divider. The original single gauge would occupy 1,108,944 mm³ of the divider. The lower gauge would also hit the divider if lifted late.
2. Lower the divider vertically. Four faces slide against the cell at **zero nominal gap**. A 0.25 mm shift in Y produces 1,026.75 mm³ of interference. A tolerance scheme and joint design with installation and adhesive allowance are unresolved.
3. With the divider in place, insert and remove the upper gauge (Z 300–443) before closing the cover. The cover would block removal through its service aperture.

Both trial blocks span X 454–1813 and Y ±136 mm. Each has a 3 mm minimum gap along a straight 1,300 mm lift. Each swept volume is the exact union of the translated axis-aligned box, including both endpoints. The lowest lifted base clears the tallest fixed object by 740 mm. The calculation uses reimported STEP components, solid intersections and closest distances. The gauges test access only. Neither touches the proposed laminate. No moulding, cure, bond, joint load transfer, structural performance or production fit is established.

## Replay

Use build123d 0.11.1 and a fresh output folder. Run from the repository
root with the six files from the [baseline replay](../../README.md#reproduce)
in `work/964-f3-replay/cad`.

```sh
F=twins/964-chassis/cell-f3-20261216
R=work/964-f3-replay
python3 -I -B "$F/mechanics/lower/lower.py" "$R/cad" "$R/lower"
python3 -I -B -m unittest discover -s tests -p 'test_964_f3_lower.py'
```

The [regression](../../../../../tests/test_964_f3_lower.py) checks the
retained files. Compare the new result and STEP digests separately.
