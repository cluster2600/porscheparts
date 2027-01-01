# 993 Turbo · Carrier, bracket and rear mounts

[Six-interface report and opening instructions](Inspection.md) · Portable private inspection package (`993-Turbo-Inspection.zip`) · Vehicle USDZ (`EngineInBody.usdz`) · Support USDZ (`SupportStudy.usdz`) · Support STEP (`CAD/SupportGroup_study.step`)

**Use this revision for visual inspection.** The engine placement is provisional. Each unresolved attachment is identified in the review (`InterfaceReview.csv`). Independent measurements remain blank in evidence.json (`evidence.json`) and the original measurement contract (`../../twins/993-engine-mount-system-f0/interface-contract.json`).

Gold carrier between the two support cups in the engine study (`Engine.png`)

## What changed

The editable layer (`Assembly.usda`) references the previous vehicle (`../993-turbo-intake-20261230/Vehicle.usdc`) in millimetres and deactivates the eight old Carrier0 meshes. It adds the 32-piece support (`SupportStudy.usdc`), six inspection records and four provisional body references. The engine origin remains (−2667.773, 0, 392.917) mm in the existing body frame. Both mount axes moved 13 mm outwards from Y = ±361 to ±374 mm by construction. The outer skin has no measured structural receivers.

The rear-facing view exposes four smaller carrier bolts, two larger openings, folded edges and the separate bracket. Four unassigned projecting details are distinct from the candidate shoulder and tab bores. Thread profiles, threaded receivers, the four unassigned item 20 nuts, the two small unlocated wing perforations, weld specifications, mount internals and loaded shapes remain unresolved. The displayed hardware and material colours are approximations. Do not derive drilling or production dimensions from the display files.

Isolated carrier, bracket and mounts from the USD export (`Support.png`)

Carrier (`CAD/Carrier17_study.step`) · Bracket (`CAD/Bracket18_study.step`) · M10 hardware (`CAD/Hardware19_study.step`) · Left mount (`CAD/Mount21_L_study.step`) · Right mount (`CAD/Mount21_R_study.step`) · Assumptions (`visual_parameters.json`)

## Evidence and validation

- [Porsche PDF review](pdf-evidence.md) and page references (`pdf-sources.csv`) include the Turbo PET selection, case-side possibilities, receiver leads and workshop dimensions. [Internet references](web-evidence.md) distinguish exact parts and service replacements.
- [Donor scan](scan_notes.md) compares the actual 964 underside with both pairs of estimated reference points. The alternative geometry supplies no verified 993 Turbo anchor.
- [STEP checks](step_notes.md) include 26 site records (`step_sites.csv`), 17 common seating patches (`step_seating.csv`), all pairs (`step_pairs.csv`) and hashes (`step_status.json`). All 32 solids are connected by geometric contact. No fastener preload or retention is implied.
- Initial geometry (`history/first-fit.json`) and first vehicle clashes (`clash-initial.csv`) are kept separately. Extending the straight region eliminated bracket interference. Revising the assumed blade bow, position and cup envelope cleared seven initial surface contacts. This fit was tuned against model proxies.
- [Original vehicle check](clash.md) and [exported vehicle check](clash-export.md) include the engine tin and liner. Only the old carrier and visual support markers are excluded. Eight axial probes (`axial_probes.csv`) start at the unmatched receiving sides. No surveyed receiver was added.
- Replay check (`motion.csv`) uses transformed bounding boxes at every integer frame plus every authored transform key. The minimum moving-pair box separation was 73.0 mm over 4,222,176 sampled pairs. It excludes static pieces like the nearby loom and cannot bound motion between sampled instants.
- USD validation (`usdchecker.log`) and round-trip checks (`verification.json`) cover all seven USD files, stage units, preserved samples, visibility, metric coordinates, resolved relationships and the separate frozen inspection scene. Section image (`Section.png`) uses a render-only rear cut. The engine view hides non-engine objects and the end tin. The USDZ files contain the respective USDC files verbatim.

## What would resolve the fit

1. Survey the original 993 115 103 52 bracket on an M64/60 pulley-end case in the crank frame. Capture mounting flats, bosses, thread seats, stud identification and projection, and the relationship to the timing covers. This determines how to replace the simplified case ends.
2. Measure both faces of the actual bracket and 993 115 021 53 carrier independently, including the pattern, slots, hole types, recesses, end sleeves and contacts of the two keyed studs. Verify retention and the identity of the position 20 joints.
3. In one registered 993 Turbo shell survey, capture both receiver faces and all four body holes with P16, P22 and axle datums. Record both 993 375 049 05 mount envelopes and installed heights with known loading. Check loom separation with real support movement.
4. Establish mass and inertia, mount force versus displacement and damping curves, allowable motion and the transmission support conditions before adding load-bearing constraints or validating a dynamic assembly.

## Private dependencies

After expanding the archive, set `TWIN_993_PET` to the English 993 PET file and `TWIN_993_BOM` to the local catalogue audit CSV. The audit needs the 109-00 entries on page 116, including the original BOM row IDs. Keep the workshop material under the expanded estimates stage. Use the [donor inputs](scan_notes.md) and original comparison and intake outputs. The [six interface notes](pdf-interfaces.csv) record engineering interpretations and unresolved evidence. The earlier studies retain their input hashes.

## Reproduce locally

From this directory, with the original private inputs present, use the existing project environment. The generators write only within this study. Keep the original evidence and the portable inspection archive private.

```sh
export PATH="$(cd ../../.venv-check/bin && pwd):$PATH"
export PYTHONDONTWRITEBYTECODE=1
umask 077
python3 basis.py
python3 scan_mounts.py
uv run --offline --no-project --with build123d==0.11.1 python -B display_cad.py
python3 step_check.py
python3 compose.py
python3 clash.py
python3 clash.py --export
python3 probe_axes.py
python3 validate.py
for mode in support engine section; do
  uv run --offline --no-project --python 3.11 --with bpy python -B render.py "$mode"
done
python3 package_study.py
```

The local study uses OpenUSD 25.11, OCCT via OCP 7.9.3.1, python-fcl 0.7.0.11 and Blender 4.5.3. The prior engine, shell, scan and PDF files remain untouched.
