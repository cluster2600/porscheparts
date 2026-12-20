# One R2e mesh trial for #452

Fixed on 20 December 2026 after the [surface audit](audit-r2e.json).
The owner authorised one offline 5 mm volume mesh and both quality checks.
No setting sweep, flow solver, paid compute or physical work.

1. Copy the unchanged [prepared case](preparation-r2e.json) to a new
   directory. Verify the complete file list and SHA-256 values, the R2e
   surface digest and the eight rim loops before starting. Keep all
   inputs, mesh files and logs outside Git.
2. Use cached Linux arm64 OpenCFD v2406 (2406.0-1),
   `opencfd/openfoam-run@sha256:1db0df068a490178efda0e30831a34f8ebdfa9ba06c7413f4063a46dc0887532`.
   Run serially, offline, with two CPUs, 5 GiB memory, no swap and
   a 900 s timeout for the whole trial. Use the 116 × 106 × 64 grid,
   explicit rim features, no layers and no dictionary edits.
3. Run `blockMesh`, then `snappyHexMesh -overwrite`. Stop if either fails.
   Run both `checkMesh -constant` and
   `checkMesh -constant -allGeometry -allTopology` on that same mesh.
   Record the exit codes and verdicts even if one check fails.
4. Require normal completion of all four commands, a single region,
   eight nonempty expected patches and **Mesh OK** in both check logs.
   Reject any failed check, including with exit code zero. Keep a
   rejection. No adjustment or second trial. A pass would qualify this
   mesh alone. The [experiment plan](../../../experiment-plan.json)
   requires at least three resolutions and pressure and flow comparisons.
