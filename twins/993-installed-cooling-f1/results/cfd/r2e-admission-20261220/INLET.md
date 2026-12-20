# R2e volume mesh and one inlet refinement for #452

20 December 2026. The upstream [surface audit](audit-r2e.json) passed.
[Trial 1](mesh-1.json) followed the [5 mm plan](MESH.md) at `84e354ad`.
[Standard](mesh-1-standard.txt) passed. [Extended](mesh-1-extended.txt)
failed on 13 concave cells out of 255,137, despite exit code 0. It also
reported 32 concave-angle faces and 10 warped faces. **Mesh rejected.**

## Where it failed

The 13 cells are at the inlet, far from the modified corners. Ten have
both inlet and wall faces. Three have wall faces only. Their vertex
means lie between Y = −189.26 and −188.93 mm. No cell reaches within
184 mm of either corner centre. These locations motivate a local mesh
test. They do not prove what caused the concavity.

To reproduce the locations, use the ASCII readers in
[the original auditor](../../../source/audit_mesh_admission.py). For each
label in `sets/concaveCells`, collect every face with that owner or neighbour.
Match boundary face indices to the patch ranges in `boundary`. Average
the distinct point coordinates in mm, once per point index. This is
a location marker, not a volume centroid. For the lower bound, clamp
each corner centre to the cell's axis-aligned vertex bounding box,
take the smaller Euclidean distance from centre to clamped point
and round down to 0.01 mm.

## Trial 2 fixed before execution

The owner authorised one offline refinement at the inlet. Reuse the
[original plan](MESH.md), including the same limits, commands, stopping
rules and both acceptance checks. Copy the original prepared case again
and verify all 15 input hashes. Replace only `system/snappyHexMeshDict`
with [this dictionary](inlet-snappyHexMeshDict).

Add one `searchableBox` around the inlet plane Y = −192 mm and both
annulus rims. Use X ±140 mm, Y −205 to −180 mm, Z 40 to 320 mm.
This spans the 126 mm outer radius about Z = 180 mm with at least
two background cells of margin. Use `mode inside` at level 1 (nominal
2.5 mm) within the box. The existing three-cell transition remains.
Keep all snap settings, mesh limits, the 5 mm grid, surface, features,
ports and quality thresholds unchanged. Confirm refinement in the log.
Preserve the result regardless of verdict and stop. No solver or
further attempt. This local change cannot establish mesh independence.
