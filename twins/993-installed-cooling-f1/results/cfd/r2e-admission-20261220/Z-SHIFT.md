# R2e trial 4 for #452, half-cell change in Z

29 December 2026. The owner authorised a single offline trial with the
port settings from #803 and a −2.5 mm translation of the [aligned grid](ALIGNMENT.md)
in Z. No sweep, solver or further attempt.

In [trial 3](mesh-3.json) the vertex means of the two rejected wall cells
were near Z = 77.3 mm and the rejected inlet cell was near 132.35 mm.
[Fixed-coordinate checks](https://github.com/cluster2600/porscheparts/issues/452)
found a nearly edge-on inlet face. Combining the wall groups in the
calculation gave two negative tetrahedron qualities on internal faces.
The new planes at 77.5 and 132.5 mm test a different alignment at both
sites. This is a hypothesis. Changing the port roles in the same trial
precludes attributing any difference to grid position alone.

## Fixed inputs

The upstream [surface audit](audit-r2e.json) reproduced byte for byte
before this plan. It admits only the unmeasured study surface for meshing.
Verify the native and prepared surface hashes, all 15 [prepared inputs](preparation-r2e.json)
and eight closed rim loops. In a fresh directory substitute exactly these files.

| System dictionary | SHA-256 |
|---|---|
| [blockMeshDict](shifted-z-blockMeshDict) | `8ae80a46e3314323040831ed6ba994cd034d95d72650f988fcc802dc3efb6f50` |
| [snappyHexMeshDict](../../../source-r2e/ports/snappyHexMeshDict) | `a50a0615a01d9f51250cc088c9da929e847abe9d08e2d6ddadad3ec97a9ec3c4` |
| [controlDict](../../../source-r2e/ports/controlDict) | `72469415337453b10f09d95567bd34d5249d88be7f1f5c1f693c8e5045eab286` |

Z bounds change from 5 and 325 to 2.5 and 322.5 mm. Keep the inlet at
Y = −192 mm, the 116 × 106 × 64 cells, 5 mm spacing, original surface,
explicit features, snapping and rejection thresholds. No local refinement.
The port overrides use type `patch` at level zero. Preserve the seven flow
monitors and inlet pressure monitor without evaluating any flow fields.

## Execution and acceptance

Follow the [original serial procedure](MESH.md) in the same pinned
linux/arm64 OpenCFD v2406 image. Verify the three executable hashes
against trial 3. Disable networking and pulling. Limit the run to two
CPUs, 5 GiB memory, no swap and 900 seconds. Run `blockMesh` and
`snappyHexMesh -overwrite` once. Stop on either failure. Otherwise
run both `checkMesh -constant` and `checkMesh -constant -allGeometry -allTopology`
on the same mesh even if the first check fails.

Require four normal exits, one region, eight nonempty patches, a passing
[boundary role check](../../../source/audit_port_roles_r2e.py) and
`Mesh OK.` in both complete logs. Independently read the saved mesh,
check the directed face comparisons against any rejected cells and report
rim offsets. Preserve failures. Retain full files privately and publish
only settings, hashes, check excerpts and findings. Stop after this trial
even on success. Independence, physical validity and flow remain untested.
