# R2e grid alignment, one trial for #452

20 December 2026. The owner authorised a single offline grid translation.
The [surface audit](audit-r2e.json) reproduced byte for byte before the
trial. Its 918,848 triangles form one closed outward body. The largest
model residual is 0.75 mm and no hard re-entrant edge remains under the
fixed rule. This admits the study surface for meshing only.

All 13 concave cells in [mesh 1](mesh-1.json) touch an inlet rim. Explicit
feature snapping was already on. The largest distance from a shared-edge
vertex to the nearer model circle was 2.299 mm. Test sensitivity to the
background plane position without the transitions introduced in mesh 2.

1. Start from the original [prepared case](preparation-r2e.json). Check
   all 15 input hashes and the eight closed feature loops. Replace only
   `system/blockMeshDict` with [the aligned dictionary](aligned-blockMeshDict).
   Shift all eight background vertices by −2 mm in Y, from bounds
   [−210, 320] to [−212, 318] mm. Plane 4 from index zero now lies at
   −212 + 4 × 5 = −192 mm, the inlet plane. Leave X, Z, cell counts
   (116 × 106 × 64), grading, surface, snapping, patch types and quality
   thresholds unchanged. Do not use the inlet refinement.
2. Follow the [original serial procedure](MESH.md) in a fresh directory,
   with the same pinned OpenCFD v2406 image, binaries and offline limits.
   Stop on a failed meshing command. Run both checks on the same output.
   Store the complete inputs, raw mesh and logs privately.
3. Require four normal completions, one region, the eight expected nonempty
   patches and `Mesh OK.` in both reports. A zero exit cannot override
   a failed check. Record cell and face defects, rim offsets and locations
   of any concave cells for comparison with mesh 1.
4. Keep the outcome and stop after this one trial. No sweep, solver,
   independence claim or physical qualification. The whole grid moves,
   so any change alone cannot prove the cause of a local defect.
