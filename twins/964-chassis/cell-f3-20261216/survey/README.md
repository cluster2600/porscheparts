# Private six-contact survey check

**Blocked on observations.** The [964 C2 review](../interfaces.md) has no
qualified donor contact centres. Year, gearbox and applicability of the
1992 Mi sheet remain open. The tracked files are blank forms. Keep filled
copies and supporting records private, outside version control.

## Freeze the plan before measuring

Use Python 3 with NumPy. From the repository root, prepare private copies.

```sh
S=twins/964-chassis/cell-f3-20261216/survey
R=work/964-f3/next/survey
mkdir -p "$R"
cp -n "$S/plan.json" "$S/observations.json" "$R/"
```

1. Complete [plan.json](plan.json) with a verified model year, gearbox code,
   specimen condition and modification record digest, calibration digest,
   and a review digest covering source applicability, units, physical sides,
   probe construction, uncertainties and limits. The [Mi reference](../../body-contact-alternatives-20261106/README.md)
   is pinned. Resolve any year or assembly differences before using it.
2. Fit only the four mounted B/H head centres. B identifies the fore outer
   fixed suspension support bolt and H the transmission carrier bolt.
   Exclude bare seats, cover fixings and manual P12 holes. Reserve two
   **different stations** for `off_plane` and `unused_check`. Use A or J
   (lower bumper mounting head) or I (rear motor mount flange bolt), each
   suffixed `_right` or `_left`. Record physical identities independently
   of nominal distances. Source X increases rearward from F, Y to vehicle
   right and Z upward. This convention assigns no sides to existing scans.
3. Specify an independent calibrated length in mm. Use positive absolute
   uncertainty bounds in mm. The control limit must cover its uncertainty
   plus the absolute length error. The point limit must cover the source
   and survey uncertainties plus each 3D residual. Freeze and retain the
   plan, then record its exact byte digest with `shasum -a 256 "$R/plan.json"`.

## Run the comparison

In [observations.json](observations.json), enter the plan digest, matching
specimen and calibration digests, observed control length and the digest of
an independent review of the capture. Use `964_Carrera_2_Coupe`,
`mounted_bolt_head_centres` and `right_handed_mm` for variant, assembly and
frame. Each contact needs its ID, three measured coordinates in the same
right-handed frame and its own evidence record digest. The first four IDs
match their row keys. The final two match the frozen plan. Use lowercase
SHA-256 throughout. The tool checks format and linkage. An independent
reviewer must verify record contents, chronology and independence.

```sh
python3 -I -B "$S/check.py" "$R/plan.json" "$R/observations.json"
python3 -B -m unittest discover -s tests -p test_964_f3_survey.py
```

The fit fixes scale at one and enforces a proper rotation. Retain the
residuals and signed heights even on failure. Exit 2 means invalid input
or a failed scale control, 1 means geometric disagreement, and 0 means
numerical consistency only. A [synthetic mirror test](../../../../tests/test_964_f3_survey.py)
fits B/H exactly but misses I by 804.070 mm. No code path exports a pose,
updates CAD, qualifies an interface or releases geometry.
