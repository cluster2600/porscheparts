# 993 carrier: complete current-surface slicing

**All 1,034 part layers and 36,914,986 contour/hatch segments passed their
native and independent checks.** The complete file readback and global volume
assessment also passed. This closes the part-layer calculation for the current
float64 surface; support geometry and the machine-specific build job remain
separate work.

![Complete layer calendar and independent volume assessment](../media/carrier-current-am-full-20261107/full-calendar-assessment.png)

## What was actually calculated

The unchanged source contains **2,882,300 vertices and 5,764,688 triangles**.
It was imported directly from float64 arrays, with no STL conversion, vertex
merging or surface repair. Its SHA-256 is
`801e989e4e41d2c6cfc1da828e36726cded7584a9f7c1b321687d2ec538b50bd`.
The [source intake](carrier-current-am-intake-20261106.md) records the complete
coordinate readback, 45° Z rotation, 10 mm plate gap and 500 × 500 mm study plate.

The calendar uses a **0.06 mm layer height**, from Z = 0.03 to 62.01 mm.
The admitted PySLM profile, offsets, hatching parameters and numerical limits
were unchanged from the [nine-layer trial](carrier-current-am-batch-20261107.md).
One leading layer-517 reference call preceded the 1,034 indexed outputs;
its arrays and NPZ reproduced the retained reference byte for byte.

| Completed quantity | Result |
|---|---:|
| Indexed layers | **1,034** |
| Material sections / empty planes | **866 / 168** |
| Hatch segments | **9,289,182** |
| Contour segments | **27,625,804** |
| Segments outside the checked domains, duplicated or zero-length | **0** |
| Scientific files independently read back | **6,209** |
| Retained scientific bytes | **1,085,287,501** |
| Largest absolute native/independent section-area difference | **1.634708 × 10⁻⁷ mm²** |

Every layer retains native and independent domain checks, including holes,
source-edge correspondence and outward-rounded section-area bounds. The
near-vertex plane at layer 516 passed without changing its height or tolerance.
The final collector rehashed every scientific file and checked the complete
file set; the separately identified Finder metadata is not scientific output.

![Six actual current-surface sections and their hatch vectors](../media/carrier-current-am-full-20261107/full-calendar-sections.png)

These six views show actual retained arrays at a common scale. They illustrate
the complete calculation; they are not the denominator of its checks.

## Independent volume assessment

Integrating the native section areas gives **292,611.450288 mm³**. The independent
closed-surface volume enclosure, rounded outward here, is
**[292,791.447597, 292,791.451741] mm³**.
The enclosed residual is at most **180.001453 mm³**, approximately **0.0615%**
of the mesh volume, below the derived allowance of about **2,719.681691 mm³**.
Both the native and independent section-volume checks passed.

The allowance comes from the actual closed surface and layer spacing:
`(h/2 + delta) × S_z`, where `S_z` bounds variation of the section area and
`delta` bounds the published planes' displacement inside their calendar cells.
Here `S_z` is enclosed by **[90,656.0560964637, 90,656.05609646458] mm²**,
and `delta = 127 / 36028797018963968 mm`.
Outward arithmetic retains the surface, section, accumulation and native-to-true
section uncertainties. This is a direct tagged-partition bound; it does not
assume continuity at section jumps or fit a tolerance to the observed result.
The [full-precision summary](carrier-current-am-full-20261107/summary.json)
preserves every interval and verdict. Figure labels are rounded for display.

## Execution and reproducibility

The actual run returned **0** after **4,522.33 seconds**, with a sampled peak
aggregate RSS of **4,410,294,272 bytes**. It used one worker, at most two pending
layers and one numerical thread. The 7,200-second, 8-GiB RAM, 4-GiB scientific
output and 8-GiB free-storage limits were unchanged. All workers were reaped,
the exact owned process group was absent, and every prepared source pin still
matched at completion.

The runtime was the recorded Mac Python 3.11.18 profile with PySLM 0.6.1 and
its four pinned support patches, NumPy 1.26.4, Trimesh 5.1.1, Shapely 2.2.0,
pyclipr 0.1.8 and SciPy 1.17.1. Plotting used the separate runtime recorded in
the figure provenance; it did not change the calculation runtime.

Public receipts are the [scalar summary](carrier-current-am-full-20261107/summary.json),
[all-layer scalar table](carrier-current-am-full-20261107/layer-scalars.csv),
[complete independent readback](carrier-current-am-full-20261107/readback-proof.json),
[actual terminal](carrier-current-am-full-20261107/terminal.json),
[figure provenance](carrier-current-am-full-20261107/figure-provenance.json)
and [visual inspection](carrier-current-am-full-20261107/visual-inspection.json).
Raw meshes, scan vectors and source-edge arrays remain in private evidence.

### Complete public-recipe replay passed

The [public full-calendar v4 recipe](../../parts/993-eng-carrier-0001/source/process-float64-full-20261107-v4/README.md)
has now reproduced the complete calculation through the existing repository
workflow runner. Its first full attempt returned zero in **4,466.06 seconds**,
with **4,437,770,240 bytes** peak sampled RSS. The outer launcher also returned
zero, reaped its runner and verified that all owned groups were absent.

Independent readback checked all **6,209 scientific files**, then compared all
**3,102 compressed NPZ files byte for byte** with the original run. All **13,442
arrays**, including dtype, shape and signed-zero representations, are identical:
**1,162,797,672 array bytes per run, zero numerical differences**. The complete
scalar CSV and all layer/volume arithmetic bounds are also identical.

Provenance metadata, source/contract identities and execution timings differ
between the two runs and are checked separately. The replay retains
1,086,889,644 scientific bytes; this includes its different metadata. Each run's
single Finder `.DS_Store` is explicitly identified outside the scientific set.
An initial readback assertion confused the canonical context identity with the
pretty-printed context file hash. That refusal was retained; the corrected
checker applies the existing storage schema to both runs, without changing
scientific outputs, tolerances or the public recipe.

The [public replay receipt](carrier-current-am-full-20261107/public-replay.json)
binds the complete comparison, actual workflow `verify`, source/runtime pins,
terminals and retained first readback refusal. This closes reproducibility from
the public recipe **on the recorded Mac runtime with the explicit private
inputs**. This complete replay used the original package paths. The
[preparation record](../../parts/993-eng-carrier-0001/source/process-float64-full-20261107-v4/validation.json)
predates the replay and preserves the reasons why versions 1–3 stopped.

### Same-Mac package relocation: bounded checkpoint

A separate private copy now preserves **10,198 package files and 407,473,634
bytes** with identical paths relative to the package root, hashes, sizes and
permissions. The interpreter and software versions are unchanged. The initial
copy refused differing Finder metadata; that refusal remains intact. A separate
readback accounts for the exact metadata paths and verifies every software file,
with all copied bytes counted against the original 512 MiB limit.

After 24 preparatory identity/path checks passed, the existing bounded controls
passed using the relocated package tree in **79.638 seconds**, with
**4,453,384,192 bytes** peak sampled group RSS. They include 17 storage refusals,
10 arithmetic refusals, three native-image refusals and an actual
interrupted-stage cleanup control. The one spawned layer-517 calculation
reproduced the original NPZ
byte for byte: all **seven arrays, 1,932,808 bytes**, are identical. Its 23
boundaries, 13,813 hatch segments and 70,340 contour segments passed the unchanged
native and independent domain audits. The numerical child was reaped and all
owned processes were absent at independent readback.

The parent actually checked imported module origins and loaded native-image
identities against the relocated tree, rejecting the old package prefix.
The unchanged spawned worker inherits that admitted import path and returned
the identical arrays, but does not emit its own module-path roster. A late
read-only process inspection found it already absent; no direct worker-path
telemetry is claimed.

The [relocation checkpoint receipt](carrier-current-am-full-20261107/runtime-relocation.json)
binds the copy, source identities, terminal and independent array readback.
This establishes a bounded **package-copy relocation on the same Mac**. A fresh
dependency installation, another platform, interpreter relocation and a complete
1,034-layer replay from the relocated tree remain untested. No original recipe,
source geometry, numerical parameter or previous receipt was changed.

```mermaid
flowchart TB
    SOURCE["Current float64 surface and fixed pose: checked"] --> LAYERS["All 1,034 part layers and vectors: checked"]
    LAYERS --> READBACK["All 6,209 scientific files: reread and hashed"]
    READBACK --> VOLUME["Independent global volume bound: passed"]
    VOLUME --> REPLAY["Public v4 replay: all 3,102 NPZ files and 13,442 arrays identical"]
    REPLAY --> NEXT["Next: current supports, contacts and machine job"]
```

The [software coverage ledger](carrier-toolchain-coverage-20261106.md) keeps
this completed part-layer stage distinct from support/contact admission,
thermal process modelling and machine export. No support surface, exposure
power/speed profile or production-machine file was generated by this run.
