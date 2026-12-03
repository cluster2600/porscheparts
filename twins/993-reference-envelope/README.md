# 993 reference 3D envelope

This directory holds the twin's first 3D object: a parametric bounding and
reference-mark cage of the 993, in two profiles, USA and ROW. Each is built
from seven dimensions printed in the Porsche workshop manual, not from a scan
or a part.

The cage does not represent the body. It contains no curvature, no sourced
overhang, no wheel, no interface and no interior volume. The axles are centred
along the length only to visualise the wheelbase; that position is a graphical
assumption and not a Porsche dimension.

## Source and generation

The editable models are
[`source/reference_envelope.scad`](source/reference_envelope.scad) (USA) and
[`source/reference_envelope_row.scad`](source/reference_envelope_row.scad)
(ROW), with the same cage modules. The manifest and the mapping to the manual
pages are in [`reference-envelope.json`](reference-envelope.json).

Regenerate all three files from the measurement register (USA) and the
page-checked dimension record (ROW):

```bash
python3 scripts/generate_twin_envelope.py
```

If OpenSCAD is installed, produce a visualisation mesh:

```bash
mkdir -p twins/993-reference-envelope/derived
openscad -o twins/993-reference-envelope/derived/reference_envelope.stl \
  twins/993-reference-envelope/source/reference_envelope.scad
```

The STL is a visual derivative. It is neither body geometry nor evidence of fit.
The manifest therefore keeps `accuracy_mm: null` and `fitment_claim: false`.

```mermaid
flowchart LR
  R["measurement register<br/>7 manual dimensions (USA)"] --> G["generate_twin_envelope.py"]
  P["page-checked record<br/>7 Row-column dimensions (ROW)"] --> G
  G --> S["reference_envelope.scad"]
  G --> SR["reference_envelope_row.scad"]
  G --> J["reference-envelope.json"]
  S --> STL["STL<br/>visual derivative"]
  SR --> STL
  STL --> X["body geometry or<br/>evidence of fit: no<br/>fitment_claim: false"]
  classDef stop fill:#fde2e1,stroke:#c0392b,color:#1a1a1a;
  classDef ok fill:#e3f1e6,stroke:#2e7d32,color:#1a1a1a;
  class R,P,S,SR,J ok;
  class X stop;
```

## ROW profile (2026-12-03, issue #465)

The ROW profile is **built**: `variant_profiles.ROW` in
`reference-envelope.json`, cage in `source/reference_envelope_row.scad`. Its
seven values are the Row column of the dimension sheet, workshop manual PDF
p.19, printed page 0-6, "Dimensions (at DIN curb weight)", edition "Printed in
Germany - 16, 1996":

| parameter | ROW (Row column) | USA (root profile; width, wheelbase and tracks read as shared) |
|---|---|---|
| length | 4245 | 4260 |
| width | 1735 | 1735 |
| height | 1300 | 1315 |
| wheelbase (design) | 2272 | 2272 |
| front / rear track | 1405 / 1444 | 1405 / 1444 |
| ground clearance (at gross vehicle weight) | 110 | 120 |

Values in mm. The cells were read on the rendered page in two copies and are
recorded in
[`catalog/manual/page-checked/993-workshop-manual-group0-dimensions.json`](../../catalog/manual/page-checked/993-workshop-manual-group0-dimensions.json).
For ROW, every value is printed in the Row column itself. The USA column prints
only length, height and clearance; the USA profile reads its blank width,
wheelbase and track cells as shared with the Row column, which is an
interpretation of the sheet that applies to the USA profile only. No ROW value
is taken from the USA profile.

- The sheet does not say which markets or model years the Row column covers,
  so the profile names none. The Swiss approval CH 1P5075 recorded in
  [`docs/research/993-astra-variant-scope-20261107.md`](../../docs/research/993-astra-variant-scope-20261107.md)
  gives the same length, width, height, wheelbase and base tracks for one
  Carrera Coupe variant with blank clearance fields; it agrees with the Row
  column but does not define its scope.
- The sport-chassis rows of the Row column (height 1285, clearance 90) are
  kept as information in the manifest and are not envelope parameters.
- The ramp and overhang angles are listed in the page-checked record; no
  overhang length or axle position is derived from them.
- One of the two copies read is volume I of the public community archive. The
  owner accepted that copy on 2026-11-21 for issue #434; citing it here is an
  extension of that acceptance, which the owner may object to. The USA values
  already came from the same page of the same source record in the local copy.

## Body-shell plan (2026-11-05, issue #465)

Plan for a licensed body shell (shares the source search of issue #10):

1. Identify a licensable source: official workshop manual volume V body
   dimensions, a Celette or Car-O-Data 993 sheet, or a scan whose licence
   permits reuse (see `docs/research/public-3d-asset-licence-audit-2026-10-15.md`).
2. Record its licence and provenance in `catalog/sources/` before any geometry
   enters the repository; raw scans stay out of Git.
3. Register the shell to this cage through sourced datums (wheelbase, tracks)
   and keep `fitment_claim: false` until measured interfaces exist.

## Logical next steps

1. Done (2026-12-03): the ROW profile is built from the page-checked Row
   column of PDF p.19.
2. Acquire body-shell geometry under licence, or organise a scan campaign with
   scale, reference marks, uncertainty and reuse rights.
3. Progressively replace the cage with identified surfaces and subassemblies,
   linking each interface to a measurement or a source.
4. Tie the three interior drivers to physical measurements before integrating
   them as fitted geometry.
