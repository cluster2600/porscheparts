# Replaying the 993 Turbo carrier study

The [engineering report](../../../../docs/reports/carrier-h11-recovery-20261216.md) includes the results, decision rule, geometry checks and plots. The public files support numerical controls and figure regeneration. The full replay also needs the private H9/H10 archives, the H11 checkpoint and a fresh working directory. Keep the solver output outside Git.

## Public controls

Run from the repository root. The recorded host used macOS arm64, Apple clang 21, Accelerate, Eigen 5.0.1, CGAL, GMP and MPFR. The sparse solve is specific to Accelerate. The Python-only numerical controls do not require that library.

```sh
set -eu
S=parts/993-eng-carrier-0001/source/h11-recovery-20261216
R=docs/reports/carrier-h11-recovery-20261216
W=$(mktemp -d)
uv venv --python 3.12 "$W/venv"
uv pip install --python "$W/venv/bin/python" numpy==2.2.6 scipy==1.17.1 orjson==3.13.0 psutil==7.2.2 matplotlib==3.11.2 shapely==2.2.0
export PATH="$W/venv/bin:$PATH"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 MKL_NUM_THREADS=1
export PYTHONPATH="$PWD/scripts"
python -B -m unittest discover -s tests -p 'test_carrier_h11*.py'
python -B "$R/plot.py"
python -B "$R/render_energy.py" "$R" "$W/map.png"
clang++ -std=c++20 -O3 -fno-fast-math -ffp-contract=off -I/opt/homebrew/include/eigen3 \
  -framework Accelerate "$S/elastic.cpp" -o "$W/elastic"
python -B "$S/controls.py" "$W"
cp "$S/jumps.cpp" "$S/jumps.py" "$W/"
clang++ -std=c++17 -O3 -ffp-contract=off -dynamiclib "$W/jumps.cpp" -o "$W/jumps.dylib"
python -B "$W/jumps.py" tests
```

## Rebuild the mesh and solve

Set `D` to the private archive root containing `geometry-h10-selection-004`, `geometry-h11-selection-004/checkpoints/selection-000020.json`, `h10-print17-joint-marking-001`, the `scientific-*` XZ archives and `packet019-build`. The packet supplies the pinned mesh reader, group and material definitions and serialized loads. The H10 intake and H11 selection script verify hashes before use. Use an empty output path for every stage. The original host had 64 GiB RAM and local scratch storage. Reserve at least 100 GiB free for a full replay including temporary factors, arrays and retained fields.

```sh
G="$D/geometry-h10-selection-004"
guard() {
  python -B "$S/guard.py" "$W/$1" "$2" "$3" "${@:4}"
}
clang++ -std=c++20 -O3 -fno-fast-math -ffp-contract=off \
  -I/opt/homebrew/include -L/opt/homebrew/lib \
  "$S/../design-20261016/convergence-20261022/check_oriented_tet_complex.cpp" \
  -o "$W/check" -lgmp -lmpfr
guard bound 600 11 python -Bu "$S/domain_bound.py" "$D" "$W/domain.json"
guard search 800 10 python -Bu "$S/repack.py" "$D" "$W/selection"
cp "$W/selection/plan.npz" "$W/"
guard verify1 600 10 python -Bu "$S/verify_plan.py" "$G" "$W/plan.npz" "$W/ver1"
guard assembly1 700 13 python -Bu "$S/assemble.py" "$D" "$W/plan.npz" \
  "$W/ver1/verification.json" "$W/check" "$W/geo1"
python -B "$S/loads.py" "$D" "$W/geo1"
python -B "$S/coarse.py" "$G" "$W/geo1" "$W/coarse"
python -B - "$G" "$W" <<'PY'
import hashlib, json, sys
from pathlib import Path
import numpy as np
g, w = map(Path, sys.argv[1:])
p = json.loads((g / 'population-verified.json').read_text())
np.save(w / 'protected.npy', np.asarray(p['cells_at_or_above_1e6'], dtype=np.int64))
assert hashlib.sha256((w / 'protected.npy').read_bytes()).hexdigest() == 'd3124abd523110e4f8246df47291a45d3be5e56ca9125dbd04536490f29b98c3'
PY
guard restricted 900 7 python -Bu "$S/local_increment.py" "$D" "$W/plan.npz" "$W/restricted.json"
VECLIB_MAXIMUM_THREADS=6 guard solve1 2400 42 "$W/elastic" 5469004 22308062 "$W/geo1" metis "$W/solve1"
guard fullcheck1 1000 9 python -Bu "$S/full_compare.py" "$D" "$W/plan.npz" "$W/geo1" "$W/solve1" "$W/compare1" --retain-h10
VECLIB_MAXIMUM_THREADS=5 guard solve10 2400 42 "$W/elastic" 5039930 20083501 "$W/coarse" metis "$W/solve10"
guard runtime1 1500 11 python -Bu "$S/full_compare.py" "$D" "$W/plan.npz" "$W/geo1" "$W/solve1" "$W/runtime1" --coarse-run "$W/solve10"
guard map 600 5 python -Bu "$S/energy_map.py" "$W" "$W/energy-map"
```

The restricted calculation builds the displacement cache next to the output folder. Keep that parent directory fixed. The solver handles both loads using the same factor. The guard samples memory for the entire process group, monitors free storage and terminates the group on a limit. It records wall time, peak sampled memory and return code beside the log.

## Mark and refine H11

```sh
guard extract 1500 7 python -Bu "$S/native_h10.py" "$D" "$W/native1"
guard checkjump 950 7 python -Bu "$W/jumps.py" h10 --comparison "$W/native1" --geometry "$D" --output "$W/jumps-h10-1"
guard mark11 950 7 python -Bu "$W/jumps.py" h11 --comparison "$W/compare1" --geometry "$W/geo1" \
  --verification "$W/jumps-h10-1/result.json" --output "$W/jumps-h11-1"
J="$W/jumps-h11-1"
guard grid 1200 12 python -Bu "$S/h12all.py" "$J" "$W/allgrid1" --geometry "$W/geo1"
guard witness 1200 12 python -Bu "$S/h12witness.py" "$J" "$W/allgrid1" "$W/witness1" --geometry "$W/geo1"
guard select2 1200 10 python -Bu "$S/h12select.py" "$W/witness1" "$W/select2" --geometry "$W/geo1" \
  --marking "$J" --focus 2200000 --rounds 4 --trials 1
guard verify12b 1200 13 python -Bu "$S/validate12.py" "$W" "$W/select2/plan.npz" "$W/ver12b"
guard assemble12 1350 18 python -Bu "$S/assemble.py" "$D" "$W/select2/plan.npz" \
  "$W/ver12b/verification.json" "$W/check" "$W/geo12" "$W/geo1"
VECLIB_MAXIMUM_THREADS=4 guard solve12 3200 46 "$W/elastic" 6567243 27496678 "$W/geo12" metis "$W/solve12"
guard compare12 1500 11 python -Bu "$S/compare12.py" "$D" "$W" "$W/select2/plan.npz" "$W/geo12" "$W/solve12" "$W/compare12"
```

The exploratory limited search used `h12probe.py` with `--seeds 1200000 --save-inventory` and `h12bound.py` with `--focus 200000`. The complete scan superseded this subset. The 50% target governs selection. The full comparison separately evaluates the 1% increment threshold for each load.

## Screen the solutions and the next mesh

A replay checks published reference hashes and the corresponding numerical fields. Wall times, peak RSS, script digests and links through those run-specific records can change. The comparison checks local receipt links against the actual files. A different mesh, load vector, numerical field or indicator invalidates an exact reproduction. A different solver build can produce a valid new study without reproducing these field hashes. Keep that output separate.

The H12 screening run used the commands below. The executable and library are built in the public controls above. Use one large factorization at a time. The elevated capacities in the published solver allow H13. Its sparse graph, memory and disk checks still run before factorization.

```sh
N=12
scan_level() {
  J="$W/jumps-h$N-1"
  G0="$W/geo$N"
  guard "mark$N" 1350 12 python -Bu "$S/level.py" "$N" \
    --comparison "$W/compare$N" --geometry "$G0" --output "$J"
  guard "grid$N" 1500 16 python -Bu "$S/h12all.py" "$J" "$W/allgrid$N" --level "$N" --geometry "$G0"
  guard "witness$N" 1500 16 python -Bu "$S/h12witness.py" "$J" "$W/allgrid$N" "$W/witness$N" --level "$N" --geometry "$G0"
  guard "continuous$N" 1500 16 python -Bu "$S/h12continuous.py" "$J" "$W/allgrid$N" "$W/witness$N" \
    "$W/continuous$N" --level "$N" --geometry "$G0"
}
scan_level
guard dual12 800 9 python -Bu "$S/leveldual.py" "$J" "$W/continuous12" "$W/dual12" \
  --level 12 --gravity 1 --cutoff 1e-9 --iterations 250
guard audit12 800 9 python -Bu "$S/leveldual.py" "$J" "$W/continuous12" "$W/audit12" \
  --level 12 --gravity 1 --verify "$W/dual12/prices.npy"
guard map12 880 9 python -Bu "$S/energy_map.py" "$W" "$W/map12" --level 12
guard design12 880 9 python -Bu "$S/design_screen.py" "$W" "$W/design12" --level 12
```

The integer bound only covers the candidate domain supplied to it. Each accepted price vector is re-evaluated over the entire stored inventory. The optimizer's objective alone is insufficient.

## Add shared-face degrees of freedom

The edge-only search cannot reach the gravity target on H12. The next search considers cells outside even the relaxed edge set. It tries strictly interior rational positions on their shared faces. The seed sets overlap. Candidate counts must never be added together.

```sh
N=12
F=$((N + 1))
PACK="$W/altpack$F"
guard "alt${F}a" 900 11 python -Bu "$S/altface.py" "$W" "$W/alt${F}a" --level "$N" --seeds 1000000 --denominator 18
guard "alt${F}b" 900 11 python -Bu "$S/altface.py" "$W" "$W/alt${F}b" --level "$N" --seeds 400000 --denominator 32
guard "altpack$F" 1500 15 python -Bu "$S/altpack.py" "$W" "$PACK" "$W/alt${F}a" "$W/alt${F}b" --level "$N"
guard "altmake$F" 900 12 python -Bu "$S/altmake.py" "$W" "$PACK" --level "$N"
guard "altverify$F" 1350 14 python -Bu "$S/altverify.py" "$W" "$PACK" --level "$N"
guard "assemble$F" 1800 20 python -Bu "$S/assemble.py" "$D" "$PACK/plan.npz" "$PACK/verification.json" \
  "$W/check" "$W/geo$F" "$W/geo$N" "$F"
VECLIB_MAXIMUM_THREADS=4 guard solve13 3900 49 "$W/elastic" 7492756 31757659 "$W/geo13" metis "$W/solve13"
guard compare13 1650 14 python -Bu "$S/compare_mixed.py" "$D" "$W" "$PACK/plan.npz" \
  "$W/geo13" "$W/solve13" "$W/compare13" --level 13
```

An edge split produces two children per parent. A face split produces three per parent. The first child keeps the parent index. The remaining children appear in the order encoded by `appended_parents`. The assembly and comparison both check this map and the unchanged elements. The comparison verifies both sets of split positions and reconstructs the entire earlier solution before computing the increment.

To regenerate the published H12 figures from the report alone, use the following commands.

```sh
python -B "$R/render_energy.py" "$R/map12" "$W/h12-energy.png"
python -B "$R/render_design.py" "$R/design12" "$W/h12-design.png"
```

## Locate the H13 changes

The archived H13 comparison digest below pins the public energy reference. For a fresh run, compute the local comparison digest separately for the design diagnostic. The energy script checks the replay against the published geometry, plan and complete stress hashes even when timings differ.

```sh
H13REF=fbfa7da27e39f99419868548b64f15d94226134d0ac4cd7803a0630a56ef6d94
H13RUN=$(shasum -a 256 "$W/compare13/result.json" | cut -d ' ' -f 1)
guard map13 880 9 python -Bu "$S/energy_map.py" "$W" "$W/map13" --level 13 \
  --plan "$W/altpack13/plan.npz" --comparison-sha256 "$H13REF"
guard design13 880 9 python -Bu "$S/design_screen.py" "$W" "$W/design13" \
  --level 13 --comparison-sha256 "$H13RUN"
guard overlap13 900 10 python -Bu "$S/design_overlap.py" "$W" "$W/altpack13/plan.npz" \
  "$W/overlap13" --level 13 --comparison-sha256 "$H13RUN"
python -B "$R/render_energy.py" "$R/map13" "$W/h13-energy.png"
python -B "$R/render_design.py" "$R/design13" "$W/h13-design.png"
N=13
scan_level
```

The overlap calculation uses re-integrated cell volumes and the verified parent map. It compares both normalized load fields with each mesh's own cutoffs. A common percentage in the two charts alone would be insufficient to establish spatial persistence.

## Search for a disjoint H14 mesh

After `scan_level` with `N=13`, check the edge-only ceiling, then use the face candidates. The first two sets enumerate small denominators. The next four use an integer lattice for the two independent barycentric coordinates of a face. The lattice search uses a Hermite normal form and a reduced basis to find representable points in both coordinate frames. The point count limits the search effort per face. Unvisited points remain unknown. Each candidate still needs the exact coordinate and element checks.

```sh
N=13
J="$W/jumps-h13-1"
guard dual13 800 9 python -Bu "$S/leveldual.py" "$J" "$W/continuous13" "$W/dual13" \
  --level 13 --gravity 1 --cutoff 1e-9 --iterations 120
guard audit13 800 9 python -Bu "$S/leveldual.py" "$J" "$W/continuous13" "$W/audit13" \
  --level 13 --gravity 1 --verify "$W/dual13/prices.npy"
guard fbound13 900 10 python -Bu "$S/facebound.py" "$W" "$W/fbound13" --level 13
guard extrabound13 900 10 python -Bu "$S/facebound.py" "$W" "$W/extrabound13" \
  --level 13 --seeds 850000 --cap 64 --depth 1
guard probea14 900 11 python -Bu "$S/altface.py" "$W" "$W/a14" --level 13 --seeds 1000000 --denominator 18
guard probeb14 900 11 python -Bu "$S/altface.py" "$W" "$W/b14" --level 13 --seeds 400000 --denominator 32
guard extra1 600 8 python -Bu "$S/lattice.py" "$W" "$W/fbound13" "$W/extra1" \
  "$W/a14" "$W/b14" --level 13 --points 700
guard extra2 600 8 python -Bu "$S/lattice.py" "$W" "$W/fbound13" "$W/extra2" \
  "$W/a14" "$W/b14" --level 13 --points 120000 --retry "$W/extra1" --stop 2500
guard extra3 600 8 python -Bu "$S/lattice.py" "$W" "$W/fbound13" "$W/extra3" \
  "$W/a14" "$W/b14" --level 13 --points 10000 --retry "$W/extra1" --start 2500
guard extra4 600 8 python -Bu "$S/lattice.py" "$W" "$W/extrabound13" "$W/extra4" \
  "$W/a14" "$W/b14" "$W/extra1" "$W/extra2" "$W/extra3" --level 13 --points 190
PACK="$W/pack14d"
guard pack14d 1500 15 python -Bu "$S/altpack.py" "$W" "$PACK" \
  "$W/a14" "$W/b14" "$W/extra1" "$W/extra2" "$W/extra3" "$W/extra4" \
  --level 13 --price 1e-9 --focus 13200000 --rounds 5 --gravity 1
guard altmake14 900 16 python -Bu "$S/altmake.py" "$W" "$PACK" --level 13
guard altverify14 1350 19 python -Bu "$S/altverify.py" "$W" "$PACK" --level 13
```

[Trial settings](../../../../docs/reports/carrier-h11-recovery-20261216/h14-trials.json) record the earlier rejected proposals. The gravity weight controls search order only. The final check recomputes all three sums independently from the marked parents, without scaling or rounding.

## Compare the correction and the jump indicator

For H13, use the published comparison and marking digests. The classification code checks the plan, mesh, groups, earlier and later stress fields and complete jump vectors. The two shares in each row use different denominators. To regenerate the chart alone, run the last command from the public checkout.

```sh
J13REF=7c4ce01da2b76c3b2155ba0fb71a17a2f070303314f39aaa990e2e357d65557b
guard localcheck13 600 5 python -Bu "$S/localize.py" "$D" "$W" "$W/altpack13/plan.npz" \
  "$W/localize13.json" --level 13 --comparison-sha256 "$H13REF" --marking-sha256 "$J13REF"
python -B "$R/render_location.py" 13 "$W/h13-location.png"
```

## Assemble and solve H14

Continue from `PACK="$W/pack14d"` only if verification passed. The complete mesh must decode back to the verified arrays. The recorded run used the original and serialized forms, both load decks and the H13 fixed-node list. Keep at least 150 GiB of scratch space available for the full series and temporary factors.

```sh
guard assemble14 1800 20 python -Bu "$S/assemble.py" "$D" "$PACK/plan.npz" "$PACK/verification.json" \
  "$W/check" "$W/geo14" "$W/geo13" 14
VECLIB_MAXIMUM_THREADS=4 guard solve14 3900 49 "$W/elastic" 10597100 46352595 "$W/geo14" metis "$W/solve14"
guard compare14 1650 14 python -Bu "$S/compare_mixed.py" "$D" "$W" "$PACK/plan.npz" \
  "$W/geo14" "$W/solve14" "$W/compare14" --level 14
```

## H14 fields and H15 search

The same plot and overlap commands apply to H14. The comparison and marking reference digests bind the published files. The design and overlap scripts use the local comparison digest. A local rerun can have different elapsed times in its metadata.

```sh
H14REF=f71138f7b6bcff44d863d46c28ef0f9de6431d508c09ff1d4b4bb7829612af38
J14REF=09c1ee85bde696a6eaad31678a1bc3c57b71b2713438bd9b8c7fa5d7f06dbd50
H14RUN=$(shasum -a 256 "$W/compare14/result.json" | cut -d' ' -f1)
N=14
scan_level
guard design14 880 9 python -Bu "$S/design_screen.py" "$W" "$W/design14" \
  --level 14 --comparison-sha256 "$H14RUN"
guard map14 880 9 python -Bu "$S/energy_map.py" "$W" "$W/map14" --level 14 \
  --plan "$W/pack14d/plan.npz" --comparison-sha256 "$H14REF"
guard overlap14 900 10 python -Bu "$S/design_overlap.py" "$W" "$W/pack14d/plan.npz" \
  "$W/overlap14" --level 14 --comparison-sha256 "$H14RUN"
guard localcheck14 900 6 python -Bu "$S/localize.py" "$D" "$W" "$W/pack14d/plan.npz" \
  "$W/localize14.json" --level 14 --comparison-sha256 "$H14REF" --marking-sha256 "$J14REF"
python -B "$R/render_energy.py" "$R/map14" "$W/h14-energy.png"
python -B "$R/render_design.py" "$R/design14" "$W/h14-design.png"
python -B "$R/render_location.py" 14 "$W/h14-location.png"
```

### Check the two ranking methods against the completed solves

For each accepted subdivision, keep the old displacements fixed and solve the new node's three-component problem. Rank the inserted nodes independently for each load. Group each node's children in the full solution and measure the fraction of the actual correction in the highest-ranking groups. The two rankings use the same number of nodes per comparison.

```sh
for N in 13 14; do
  PACK="$W/altpack13"
  if [ "$N" = 14 ]; then PACK="$W/pack14d"; fi
  guard "gainrun$N" 500 4 python -Bu "$S/mixed_gain.py" "$W" "$PACK/plan.npz" "$W/gain$N" \
    --level "$N" --comparison-sha256 "$(shasum -a 256 "$W/compare$N/result.json" | cut -d' ' -f1)" \
    --verification-sha256 "$(shasum -a 256 "$PACK/verification.json" | cut -d' ' -f1)"
done
```

### Check actual coordinate representability

After the face screen, a separate pass counts candidate positions on the integer lattice in both frames. On small grids it tests every point for exact binary64 representation. With `--altitude`, it also tests whether any candidate lies in the portion of the face left by necessary minimum child heights. Both checks retain every unresolved or unsampled cell.

```sh
guard fbound14 1000 13 python -Bu "$S/facebound.py" "$W" "$W/fbound14" \
  --level 14 --seeds 400000 --cap 128 --depth 4
for N in 13 14; do
  guard "lbound$N" 950 3 python -Bu "$S/lattice_bound.py" "$W" "$W/fbound$N" "$W/lbound$N" \
    --level "$N" --cap 4096
  guard "lbound${N}x" 950 3 python -Bu "$S/lattice_bound.py" "$W" "$W/fbound$N" "$W/lbound${N}x" \
    --level "$N" --cap 4096 --altitude
done
```

### Bound the H15 search before constructing another mesh

Use H14 as the source. The two edge-only bounds ignore all face insertions. The face probes are explicit points. The last three steps credit every position that could not be ruled out. The `--seeds 6000000` request covers all 5,718,670 remaining unprotected parents in this run.

```sh
guard price14 800 13 python -Bu "$S/leveldual.py" "$W/jumps-h14-1" "$W/continuous14" "$W/price14" \
  --level 14 --iterations 120 --cutoff 1e-9
guard probea15 900 12 python -Bu "$S/altface.py" "$W" "$W/a15" --level 14 --seeds 1500000 --denominator 18
guard probeb15 900 12 python -Bu "$S/altface.py" "$W" "$W/b15" --level 14 --seeds 500000 --denominator 32
guard lattice15a 600 10 python -Bu "$S/lattice.py" "$W" "$W/fbound14" "$W/ex15a" \
  "$W/a15" "$W/b15" --level 14 --points 800
guard lattice15b 600 10 python -Bu "$S/lattice.py" "$W" "$W/fbound14" "$W/ex15b" \
  "$W/a15" "$W/b15" --level 14 --points 150000 --retry "$W/ex15a" --stop 3200
set -- "$W/a15" "$W/b15" "$W/ex15a" "$W/ex15b"
guard unionrun15b 300 6 python -Bu "$S/union_bound.py" "$W" "$W/union15b" "$@" --level 14
guard deep14 900 13 python -Bu "$S/facebound.py" "$W" "$W/deep14" \
  --level 14 --seeds 5000 --depth 12 --cap 512 --gravity 1
guard deep14x 900 3 python -Bu "$S/lattice_bound.py" "$W" "$W/deep14" "$W/deep14x" \
  --level 14 --cap 4096 --altitude
guard total15 1600 16 python -Bu "$S/facebound.py" "$W" "$W/total15" \
  --level 14 --seeds 6000000 --depth 4 --cap 128 --workers 6
guard total15l 1800 7 python -Bu "$S/lattice_bound.py" "$W" "$W/total15" "$W/total15l" \
  --level 14 --cap 4096 --altitude
guard cb15 800 2 python -Bu "$S/condition_bound.py" "$W" "$W/total15" "$W/total15l" "$W/cb15" \
  --level 14 --seeds 2000 --depth 14 --tiles 1024 --witness "$@"
```

The first union check exceeded its 3 GiB process limit. The successful run above used a 6 GiB guard. The old partial screen and the exhaustive screen have different populations. Never add the reductions from overlapping samples.

### Check conflicts without undercounting the possible faces

```sh
guard screen15 1550 15 python -Bu "$S/conflict_bound.py" "$W" "$W/screen15" --level 14 --cutoff 1e-8
guard screen15l 1200 7 python -Bu "$S/restrict_faces.py" "$W" "$W/screen15" "$W/screen15l" \
  --level 14 --cutoff 1e-7
for suffix in '' l; do
  guard "ceil15$suffix" 980 12 python -Bu "$S/mixed_ceiling.py" "$W" "$W/total15" "$W/cb15" \
    "$W/screen15$suffix" "$W/ceil15$suffix" --level 14
  guard "confirm15$suffix" 400 10 python -Bu "$S/mixed_ceiling.py" "$W" "$W/total15" "$W/cb15" \
    "$W/screen15$suffix" "$W/confirm15$suffix" --level 14 --verify "$W/ceil15$suffix/prices.npy"
done
```

The second pass reads the proposed prices and recomputes all shortfalls without calling the optimizer. Compare the `certificate` and `gravity` objects in each pair. Keep zero-weight incidences in the graph. A parent outside the restricted group can still prevent two edge stars from being selected together.

### Inspect alternative connectivity

```sh
guard swaps15 450 3 python -Bu "$S/cavity_probe.py" "$W" "$W/total15" "$W/cb15" "$W/swaps.json" --level 14
python -B "$R/render_selection.py"
```

The swap probe evaluates three exact signs for each two-tetrahedron cavity. The figure uses only published selection records and can be regenerated without private data.

### Reconnect the two neighborhoods using the same vertices

```sh
guard zone15 400 6 python -Bu "$S/cavity_boundary.py" "$W" "$W/swaps.json" "$W/zone15-result.json" \
  --swaps-sha256 "$(shasum -a 256 "$R/h15-swaps.json" | cut -d' ' -f1)"
```

Each of the two trials starts from the union of all tetrahedra touching the three specified interior nodes. The output lists zero-based vertex and cell numbers. Every exterior face of the neighborhood must appear with the original orientation. For each internal face, at least one candidate with opposite orientation must remain. This is a necessary condition for a conforming tetrahedralization. The private mesh is read only.

## Restart with new interior vertices

[The R series](../../../../docs/reports/carrier-h11-recovery-20261216.md#restarting-with-new-interior-points) starts from a private copy of the original H11 workspace. Keep `D` set to the archive root. Set `W` to the workspace copy with the verified H10 and H11 records (`native1`, `ver1`, `geo1`, `compare1`, `jumps-h10-1`, `jumps-h11-1`), `protected.npy`, the jump sources and library, and the original `check` executable. The `r` directory must be absent before step 0. Keep the Python environment and `PYTHONPATH` from the public controls.

The [rebuild](rebuild.py) checks the exact [H11 assembly digest](../../../../docs/reports/carrier-h11-recovery-20261216/restart/rebuild11.json). The assembly links to a timed verification record, so a new H11 run can produce the same mesh and a different digest. The [assembly step](restart.py) also checks the original checker binary. Keep these inputs together when copying the checkpoint.

### Replay the interior point selection separately

The [PicoGK probe](pico/README.md) uses the H14 geometry and checks the same two samples in the H11 patches. To repeat this investigation, include the original `geo14` checkpoint and use a fresh `direct` directory. The commands create both patch files where the probe expects them.

```sh
guard patch14 1200 10 python -Bu "$S/rebuild.py" "$W" "$W/direct" --level 14
guard patch11 1200 10 python -Bu "$S/rebuild.py" "$W" "$W/direct/h11" --level 11
```

Follow the probe instructions with `--artifacts-path "$P/build"` if `W` is absolute. Compare the selected points to `PICKS` in [restart.py](restart.py). The full restart reuses those coordinates and checks containment, positive child volumes and boundary preservation directly. It needs neither the H14 mesh nor the .NET runtime.

### Assemble, solve and compare

Run [one step at a time](restart_step.sh) from the repository root. Use the solver built from [elastic.cpp](elastic.cpp) in the public controls. The recorded workstation kept this build at `$W/mixed/elastic`. Set `ELASTIC` to that path when replaying from the same checkpoint.

```sh
set -eu
export W D
export ELASTIC="${ELASTIC:-$W/elastic}"
bash "$S/restart_step.sh" 0
bash "$S/restart_step.sh" 1
bash "$S/restart_step.sh" 2
```

Step 0 rebuilds H11 in `$W/r/rebuilt`, inserts the two PicoGK samples and establishes an independent R0 baseline. Each later step screens edges and faces, selects disjoint splits, verifies coverage for both loads and their joint indicator, and rereads the assembled deck before solving. [The field checks](restart_fields.py) reconstruct both load cases, compare parent and child stresses and build the next ranking. The aliases `geo100` through `geo102` refer to `geo0` through `geo2` inside `$W/r`. The numbers 100–102 are internal indices.

For step `n`, inspect `$W/r/fields<n>.json`, `$W/r/compare<n>/result.json` and `$W/r/jumps-h<100+n>-1/result.json`. A successful stage has zero return code and a null stop reason. Check both `packet_global_checks_passed` flags and the top-level `two_successive_increments_below_one_percent` separately. The driver refuses to advance a failed or converged series. Preserve the earlier records, arrays and logs for the next step.

[The replay of R0](../../../../docs/reports/carrier-h11-recovery-20261216/restart/r0-replay.json) initializes the cross-frame comparison variable before visiting either frame. The original builder at commit `7e0e8f98` assigned it while visiting the first frame. Only the builder hash changed. The checker pins both receipts, requires the same baseline throughout a series and compares the complete records in the unit tests.

### Diagnose the R3 selection

The third step stops in the packing stage. Keep its failure record. The following independent probes read the completed R2 fields and the inventories produced before the stop. They give upper bounds for specific sets of possible splits. Run each in a fresh destination.

```bash
r="$W/r"
export PYTHONPATH="$PWD/scripts"
probe() {
  local tag=$1 seconds=$2 gb=$3 code=$4
  shift 4
  python -B "$S/guard.py" "$r/$tag" "$seconds" "$gb" python -Bu "$S/$code.py" "$r" "$@" --level 102
}
probe faces2b 980 12 altface "$r/faces2b" --seeds 400000 --denominator 32
probe union2 1100 13 union_bound "$r/union2" "$r/faces2" "$r/faces2b"
probe bound2 1600 16 facebound "$r/bound2" --seeds 8000000 --depth 4 --cap 128 --workers 6
probe lattice2 1800 8 lattice_bound "$r/bound2" "$r/lattice2" --cap 4096 --altitude
probe cond2 900 4 condition_bound "$r/bound2" "$r/lattice2" "$r/cond2" \
  --seeds 2000 --depth 14 --tiles 1024 --witness "$r/faces2" "$r/faces2b"
probe screen2 1550 15 conflict_bound "$r/screen2" --cutoff 1e-8
probe screen2l 1200 7 restrict_faces "$r/screen2" "$r/screen2l" --cutoff 1e-7
for key in 2 2l
do
  probe "ceil$key" 980 12 mixed_ceiling "$r/bound2" "$r/cond2" "$r/screen$key" "$r/ceil$key"
  probe "confirm$key" 490 11 mixed_ceiling "$r/bound2" "$r/cond2" "$r/screen$key" "$r/confirm$key" \
    --verify "$r/ceil$key/prices.npy"
done
probe cond2deep 920 5 condition_bound "$r/bound2" "$r/lattice2" "$r/cond2deep" \
  --seeds 20000 --depth 16 --tiles 2048 --witness "$r/faces2" "$r/faces2b"
probe confirm2deep 490 11 mixed_ceiling "$r/bound2" "$r/cond2deep" "$r/screen2l" "$r/confirm2deep" \
  --verify "$r/ceil2l/prices.npy"
```

The first five stages after step 2 are run by `bash "$S/restart_step.sh" 3`. The step exits with a nonzero status when coverage is insufficient. Run the diagnostic commands above after this expected stop. Do not count a failed selection as an energy comparison.
