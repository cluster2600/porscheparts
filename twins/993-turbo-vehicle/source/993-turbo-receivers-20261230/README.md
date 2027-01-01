# 993 Turbo · Private receiver study

[Inspection report](Inspection.md) · Local package (`993-Rear-Structure.zip`) · Vehicle USDZ (`EngineInBody.usdz`) · CAD assembly (`SupportAndRearStructure.step`)

[Body sources](body-sources.md) · [Case references](case-sources.md) · [Independent access map](layout-notes.md) · [Original engine and support study](../993-turbo-mounts-20261230/README.md) · [964 underside review](../993-turbo-mounts-20261230/scan_notes.md)

The source assembly is immutable. The load path to check is the M64/60 crankcase, 993 115 103 52 bracket, 993 115 021 53 carrier, two 993 375 049 05 mounts and the left and right body receivers. Interface contract (`../../twins/993-engine-mount-system-f0/interface-contract.json`) still has zero measured interfaces. No catalogue geometry or release status was changed.

## Files and checks

The current rear structure (`RearStructure.step`) uses the recipe in [shelves.py](shelves.py) and the verified NOCA receipt (`NOCA.json`). The local name in active.txt (`active.txt`) identifies the successful session. The earlier straight-sided trial is superseded. Staged geometry, source imagery, logs and session databases remain local. The package excludes raw sources and the NOCA database.

The CAD checks found six contacts within the five body solids and two with the existing support group. Seating (`seating.csv`) records designed concentricity and coincident face areas. The four clearance passages remain unthreaded. Pre-trim mesh screen (`screen.csv`) includes the rejected probes and the previous shadow screen. Final vehicle check (`vehicle.csv`) covers the new solid meshes against the exported scene. A gap under 0.001 mm is counted as coincident in this readback. The replay test (`motion.csv`) records minimum bounding-box separation for the 183 moving primitives only. The rigid mounting outside the replay, static wiring, hidden containment and actual body deformation need separate validation.

The trial records (`projected.csv`) reflect assumed case-relative sites and represent a failed geometry check. Axial bounds (`axial_limits.csv`) also evaluate the best case at the furthest rear plane of each shell. A zero at the right lower site means only that the probe would barely touch that hypothetical plane with no engagement. The actual assumed placement misses the bracket. Do not insert spacers to force the assembly to close.

## Local reproduction

Use the original engine and support outputs, the local Docker cache and the project's Python environment. Set `TWIN_DOCKER_SOCKET` to the absolute path of the local Docker Unix socket and `TWIN_FONT_DIR` to a directory containing Arial.ttf and Arial Bold.ttf. Supply the pinned images locally. The NOCA terminal receives only the modeling script and the project's fixed controller job. The verifier uses stock F28 in a separate offline container. The [PicoGK job](case.sh) receives just the C# files. Each runner has network access disabled.

```sh
export PATH="$(cd ../../.venv-check/bin && pwd):$PATH"
export PYTHONDONTWRITEBYTECODE=1
umask 077
python3 run_noca.py
uv run --offline --no-project --with build123d==0.11.1 python -B read_step.py
sh case.sh
python3 boss_test.py
python3 check_mesh.py
python3 layout-check.py
python3 assemble.py
python3 verify.py
for view in assembly section trial; do
    uv run --offline --no-project --python 3.11 --with bpy python -B render.py "$view"
done
python3 package.py
shasum -a 256 -c SHA256SUMS
```

The C# trial used .NET SDK 9.0.317 and PicoGK in the pinned M64 image. The offline .NET build emitted a workload verification warning, compiled without errors and reopened each generated STL. Build receipt (`pico.log`) · USD checks (`usdcheck.log`) · Validation (`validation.json`)
