#!/usr/bin/env bash
# Replay the 935 CAD twin chain.
# Usage: run_twin.sh SCAN.obj PRIVATE_DIR PYTHON
#   PYTHON: interpreter with numpy, scipy, trimesh, libigl, scikit-image,
#           shapely, warp-lang, build123d, manifold3d and usd-core (see README).
#   SIM (optional, environment): directory holding the two NVIDIA tool venvs.
# Heavy steps run in memory-capped scopes so WSL is not exhausted; the
# decimation runs in the recon image and the thermal screen in cadsim.
set -euo pipefail
SCAN=$(realpath "$1"); PRIV=$(realpath "$2"); PY=$3
HERE=$(cd "$(dirname "$0")" && pwd); TWIN=$(dirname "$HERE"); PARAMS=$TWIN/params
cap() { systemd-run --user --scope -q -p MemoryMax="${MEM:-11G}" "$@"; }
STAMP=$(date +%Y%m%d-%H%M%S)   # new private directories for the steps that refuse an existing one

cap "$PY" -I "$HERE/fit_frame.py" "$SCAN" "$PRIV" "$PARAMS"
cap "$PY" -I "$HERE/occupancy.py" "$PRIV" "$PARAMS" 0.25
cap "$PY" -I "$HERE/surface_mesh.py" "$PRIV" "$PARAMS"
cap "$PY" -I "$HERE/score_twin.py" "$SCAN" "$PARAMS/frame.json" "$PRIV/t1-bare-head.stl" "$PARAMS/scorecard-t1.json" T1

# T1s: snap observed vertices onto the scan, then revert the few that fold (recon image).
cap "$PY" -I "$HERE/snap_surface.py" "$PRIV" "$PARAMS"
docker run --rm --memory=10g --user "$(id -u):$(id -g)" -v "$PRIV:/p" -v "$HERE:/src:ro" --entrypoint /opt/venv/bin/python \
  3dprinting993-recon:dev -I /src/unsnap_intersections.py /p/t1-bare-head.ply /p/t1s-bare-head.ply /p/t1s-clean.ply /p/unsnap.json
cap "$PY" -I "$HERE/assemble_records.py" t1s "$PRIV" "$PARAMS"
cap "$PY" -I "$HERE/score_twin.py" "$SCAN" "$PARAMS/frame.json" "$PRIV/t1s-clean.stl" "$PARAMS/scorecard-t1s.json" T1s

# T3 thermal screen on marching-cubes surfaces of the occupancy at 1.0 and 0.75 mm
# (cadsim image). The decimated surface and fTetWild were tried first and are
# measured negative results: see README.
for lv in 4:mc100 3:mc075; do
  n=${lv#*:}
  cap "$PY" -I "$HERE/sim_surface_mc.py" "$PRIV" "$PRIV/t1-sim-$n.stl" "$PRIV/t1-sim-$n.json" "${lv%:*}"
  docker run --rm --memory=10g -v "$PRIV:/p" -v "$HERE:/src:ro" --entrypoint /opt/venv/bin/python \
    3dprinting993-cadsim:dev -I /src/sim_thermal.py "/p/t1-sim-$n.stl" "/p/thermal-$n" 3.0 "T1-$n-thermal"
  cap "$PY" -I "$HERE/check_thermal_balance.py" "$PRIV/thermal-$n" "$PRIV/balance-$n.json"
done
cp "$PRIV/t1-sim-mc075.json" "$PARAMS/sim-surface-mc075-summary.json"
"$PY" -I "$HERE/assemble_records.py" thermal "$PRIV" "$PARAMS" surface_1p0mm=mc100 surface_0p75mm=mc075

# T4 and T5 from T1s: a 600,000-triangle display surface for the stage, the full surface for the 3MF.
docker run --rm --memory=10g --user "$(id -u):$(id -g)" -v "$PRIV:/p" -v "$HERE:/src:ro" --entrypoint /opt/venv/bin/python \
  3dprinting993-recon:dev -I /src/decimate.py /p/t1s-clean.stl /p/t1s-display.stl 600000 /p/decimate-display.json
cap "$PY" -I "$HERE/export_print.py" "$PRIV/t1s-clean.stl" "$PRIV/935-bare-head-twin-study.3mf" "$PARAMS/print-summary.json"
cap "$PY" -I "$HERE/export_usd.py" "$PRIV" "$PARAMS" "$PRIV/t1s-display.stl" "$PRIV/935-head-twin.usdc"
# T2 (build_brep.py) is a measured negative result on this host; see README.

# v1 body stack: run d (fin faces, tilted tops), the port lofts checked against
# it, then run f with the lofts and the chamber dome cut in. Each run needs a
# new label; scores are taken on the outer shell.
cap "$PY" -I "$HERE/fit_fins.py" "$PRIV" "$PARAMS"
cap "$PY" -I "$HERE/fit_ports.py" "$PRIV" "$PARAMS"
cap "$PY" -I "$HERE/fin_stack.py" "$PRIV" "$PARAMS" d --tilt --workers 8
cap "$PY" -I "$HERE/port_loft.py" "$PRIV" "$PARAMS" d
cap "$PY" -I "$HERE/fin_stack.py" "$PRIV" "$PARAMS" f --tilt --ports --dome --split-thick --workers 12
for run in d f; do
  cap "$PY" -I "$HERE/score_twin.py" "$SCAN" "$PARAMS/frame.json" "$PRIV/v1-body-stack-$run-shell.stl" "$PARAMS/scorecard-v1-stack-$run-shell.json" "v1-stack-$run-shell"
done
cap "$PY" -I "$HERE/error_breakdown.py" "$PRIV" "$PRIV/v1-body-stack-f-shell.stl" "$PARAMS/error-breakdown-v1-stack-f-shell.json"

# v2 body: section loft closed with Manifold, at three section steps. Each run
# needs a label whose private directory does not exist yet. s025 is the
# reference CAD body.
for run in 1.00:s100 0.50:s050 0.25:s025; do
  label=${run#*:}
  MEM=7G cap "$PY" -I "$HERE/loft_stack.py" "$PRIV" "$PARAMS" "$label" --step "${run%:*}" --workers 8
  cap "$PY" -I "$HERE/score_twin.py" "$SCAN" "$PARAMS/frame.json" "$PRIV/v2-loft-$label.stl" "$PARAMS/scorecard-v2-loft-$label.json" "v2-loft-$label"
done
cap "$PY" -I "$HERE/error_breakdown.py" "$PRIV" "$PRIV/v2-loft-s025.stl" "$PARAMS/error-breakdown-v2-loft-s025.json"
cap "$PY" -I "$HERE/plot_scorecards.py" "$PARAMS" "$TWIN/media/scorecard-bodies.png"

# Tiers from the CAD body: occupancy, 1.0 mm surface (iso-level between two
# attainable block means of a binary grid), thermal screen, balance, comparison.
cap "$PY" -I "$HERE/loft_occupancy.py" "$PRIV" "$PRIV/v2-loft-s025.npz" "$PRIV/v2-loft-s025-occ" "$PARAMS/v2-loft-s025-occupancy.json"
cap "$PY" -I "$HERE/sim_surface_mc.py" "$PRIV/v2-loft-s025-occ" "$PRIV/v2-loft-sim-mc100.stl" "$PRIV/v2-loft-sim-mc100.json" 4 0.4921875
docker run --rm --memory=10g -v "$PRIV:/p" -v "$HERE:/src:ro" --entrypoint /opt/venv/bin/python \
  3dprinting993-cadsim:dev -I /src/sim_thermal.py /p/v2-loft-sim-mc100.stl /p/thermal-v2-loft-mc100 3.0 v2-loft-mc100-thermal
cap "$PY" -I "$HERE/check_thermal_balance.py" "$PRIV/thermal-v2-loft-mc100" "$PRIV/balance-v2-loft-mc100.json"
cap "$PY" -I "$HERE/thermal_summary.py" "$PRIV/thermal-v2-loft-mc100/result.json" "$PRIV/v2-loft-sim-mc100.json" \
  "$PRIV/balance-v2-loft-mc100.json" "$PARAMS/thermal-screen-cad.json" "$PARAMS/thermal-screen.json" surface_1p0mm
cap "$PY" -I "$HERE/export_usd.py" "$PRIV" "$PARAMS" "$PRIV/v2-loft-s025.npz" "$PRIV/935-head-twin-cad.usdc" \
  usd-cad-summary.json "v2 loft body, sections at most 0.25 mm apart"
cap "$PY" -I "$HERE/export_print.py" "$PRIV/v2-loft-s025.npz" "$PRIV/935-head-cad-twin-study.3mf" "$PARAMS/print-cad-summary.json"

# Alloy screens (cadsim image). Bare head: the deck of the CAD-body screen with each
# candidate conductivity. Assembly: valves, guides and plugs as hypothesis solids
# united with the body, then every variant of the case file (a variant may scale its
# gas-side coefficients to a published wall loading). Last, published strength beside
# the computed peaks, and the chart of the page.
docker run --rm --memory=10g --user "$(id -u):$(id -g)" -v "$PRIV:/p" -v "$HERE:/src:ro" -v "$PARAMS:/params:ro" \
  --entrypoint /opt/venv/bin/python 3dprinting993-cadsim:dev -I /src/alloy_thermal.py /p/thermal-v2-loft-mc100 \
  /params/alloy-candidates.json "/p/alloy-thermal-$STAMP" /p/alloy-thermal-summary.json
cp "$PRIV/alloy-thermal-summary.json" "$PARAMS/alloy-thermal.json"
MEM=8G cap "$PY" -I "$HERE/assembly_thermal.py" occupancy "$PRIV/v2-loft-s025-occ" "$PARAMS" "$PRIV/assembly-occ-$STAMP"
MEM=8G cap "$PY" -I "$HERE/sim_surface_mc.py" "$PRIV/assembly-occ-$STAMP" "$PRIV/assembly-sim-mc100.stl" "$PRIV/assembly-sim-mc100.json" 4 0.4921875
docker run --rm --memory=8g --user "$(id -u):$(id -g)" -v "$PRIV:/p" -v "$HERE:/src:ro" -v "$PARAMS:/params:ro" \
  --entrypoint /opt/venv/bin/python 3dprinting993-cadsim:dev -I /src/assembly_thermal.py solve /p/assembly-sim-mc100.stl \
  /params /p/v2-loft-s025-occ "/p/assembly-thermal-$STAMP" /p/assembly-thermal-summary.json
cp "$PRIV/assembly-thermal-summary.json" "$PARAMS/assembly-thermal.json"
# Heat paths (#701): a barrel under the deck, oil where it reaches, a conductance at each
# joint (split nodes tied by CalculiX contact pairs). The four variants, the sensitivity
# sweep and the perfect-contact witness on one mesh; then the reference configuration on
# a finer surface and on a second mesh of the same surface.
MEM=8G cap "$PY" -I "$HERE/assembly_heat_paths.py" occupancy "$PRIV/v2-loft-s025-occ" "$PARAMS" "$PRIV/assembly-hp-occ-$STAMP"
for k in 4 3; do
  MEM=10G cap "$PY" -I "$HERE/sim_surface_mc.py" "$PRIV/assembly-hp-occ-$STAMP" "$PRIV/assembly-hp-k$k.stl" "$PRIV/assembly-hp-k$k.json" $k 0.4921875
done
hp() { docker run --rm --memory=16g --memory-swap=16g --cpus=8 --user "$(id -u):$(id -g)" -v "$PRIV:/p" -v "$HERE:/src:ro" \
  -v "$PARAMS:/params:ro" --entrypoint /opt/venv/bin/python 3dprinting993-cadsim:dev -I /src/assembly_heat_paths.py "$@"; }
hp witness "/p/assembly-hp-witness-$STAMP" /p/assembly-hp-joint-witness.json
hp prepare /p/assembly-hp-k4.stl /params /p/v2-loft-s025-occ "/p/assembly-hp-$STAMP"
hp solve "/p/assembly-hp-$STAMP" /params /p/assembly-heat-paths-summary.json 4
hp prepare /p/assembly-hp-k3.stl /params /p/v2-loft-s025-occ "/p/assembly-hp-fine-$STAMP"
hp reference "/p/assembly-hp-fine-$STAMP" /params /p/assembly-heat-paths-summary.json /p/assembly-hp-fine.json
hp prepare /p/assembly-hp-k4.stl /params /p/v2-loft-s025-occ "/p/assembly-hp-again-$STAMP"
hp reference "/p/assembly-hp-again-$STAMP" /params /p/assembly-heat-paths-summary.json /p/assembly-hp-again.json
"$PY" -I "$HERE/assembly_heat_paths.py" record "$PRIV/assembly-heat-paths-summary.json" "$PRIV/assembly-hp-$STAMP" "$PRIV/assembly-hp-fine.json" \
  "$PRIV/assembly-hp-again.json" "$PRIV/assembly-hp-joint-witness.json" "$PARAMS/assembly-heat-paths.json"
"$PY" -I "$HERE/alloy_tradeoff.py" "$PARAMS" "$TWIN/media"
# Correlation with a published operating point (#702), by params/thermal-correlation-contract.json,
# committed before any solve: on the heat-path base mesh (the contract pins its hash), one solve at
# a time in a 5 GB container, each under the heavy-job lock and below the host's memory limit.
CW="$PRIV/thermal-correlation-$STAMP"; mkdir -p "$CW/work"
ln -s /base/prepared.npz "$CW/work/prepared.npz"; ln -s /base/prepared.json "$CW/work/prepared.json"
touch /tmp/porscheparts-heavy.lock
docker run --rm --memory=5g --memory-swap=5g --cpus=2 --user "$(id -u):$(id -g)" -v "$CW:/p" -v "$PRIV/assembly-hp-$STAMP:/base:ro" \
  -v "$HERE:/src:ro" -v "$PARAMS:/params:ro" -v /tmp/porscheparts-heavy.lock:/heavy.lock --entrypoint /opt/venv/bin/python \
  3dprinting993-cadsim:dev -I /src/thermal_correlation.py run /p/work /params /p/summary.json /heavy.lock
"$PY" -I "$HERE/thermal_correlation.py" record "$CW/summary.json" "$PARAMS" "$PARAMS/thermal-correlation.json"

# Mechanical and fatigue screen of the head, and the alloy pick (#703, #704, #705), under the rules
# committed before any stress: params/mechanical-load-case.json, head-alloy-properties.json,
# head-stress-convergence-rule.json and alloy-compromise-rule.json (H21 to H26). The heat-path field
# again at each candidate conductivity, the smoothed solid (cadsim), the solver witness, then three
# levels: L0 at 3.5 mm, the studied locations chosen on L0, L1 and L2 refining a sphere about each.
# Remeshing runs in the recon image (pymeshlab), tetrahedra and preparation in cadsim, the unit cases
# in the pinned DOLFINx image. The levels use conjugate gradients on algebraic multigrid: the MUMPS
# Cholesky of L0 already needs 19 to 22 GB in core (the two estimates below stop after the analysis,
# exit 3), above this host's 12 GB cap, and out of core it was disk-bound (stopped after 2.8 h; its
# summary, levels/ooc-stopped-L0-np2.json, is kept in the private evidence and not repeated here).
# GAMG is admitted by its witness on 1 and 4 processes, against MUMPS on the witness mesh, and against
# MUMPS in core on the head's coarse T6 mesh. One heavy container at a time.
HS="$PRIV/head-stress-$STAMP"; mkdir -p "$HS/levels" "$HS/witness" "$HS/ooc" "$HS/cache" "$HS/geometry" "$HS/crosscheck"
DX=dolfinx/dolfinx@sha256:58b27e84a2f26b98ce2d9ccc537b0ee6a59e2fcfdf386626d5ed9ddf43425ece
hs_run() { local img=$1 mem=$2 cpus=$3; shift 3
  flock /tmp/porscheparts-heavy.lock docker run --rm -w /work --memory="$mem" --memory-swap="$mem" --cpus="$cpus" \
    --user "$(id -u):$(id -g)" -e HOME=/work/cache -e OMP_NUM_THREADS=1 -e OPENBLAS_NUM_THREADS=1 \
    -e MUMPS_OOC_TMPDIR=/work/ooc -v "$PRIV:/p:ro" -v "$HS:/work" -v "$HERE:/src:ro" -v "$PARAMS:/params:ro" "$img" "$@"; }
hs_run 3dprinting993-cadsim:dev 10g 4 python3 /src/head_stress.py thermal "/p/assembly-hp-$STAMP" /params /work/thermal 95 132 150 155 160
hs_run 3dprinting993-cadsim:dev 10g 4 python3 /src/head_stress.py solid /p/v2-loft-s025-occ /params /work/geometry
for n in 1 4; do
  hs_run "$DX" 12g $n mpirun -n $n python3 /src/head_stress.py witness "/work/witness/witness-h1-n$n.json" 1.0 mumps
  hs_run "$DX" 8g $n mpirun -n $n python3 /src/head_stress.py witness "/work/witness/witness-gamg-h1-n$n.json" 1.0 gamg
done
hs_run "$DX" 6g 1 mpirun -n 1 python3 /src/head_stress.py witness /work/witness/witness-h2-n1.json 2.0 mumps
for n in 1 2; do hs_run "$DX" 6g $n mpirun -n $n python3 /src/head_stress.py witness "/work/witness/witness-ooc-h2-n$n.json" 2.0 mumps-ooc; done
hs_mesh() { local dir=$1 name=$2 size=$3 dist=$4 tet=$5 zones=${6:-}
  hs_run 3dprinting993-recon:dev 10g 4 /opt/venv/bin/python /src/head_stress.py remesh /work/geometry/reference.stl \
    "/work/$dir/$name.stl" "/work/$dir/remesh-$name.json" "$size" "$dist" ${zones:+/work/levels/$zones}
  hs_run 3dprinting993-cadsim:dev 10g 4 python3 /src/head_stress.py tetmesh "/work/$dir/$name.stl" "/work/$dir/$name-tets.npz" \
    "/work/$dir/tets-$name.json" "$tet"
  hs_run 3dprinting993-cadsim:dev 10g 4 python3 /src/head_stress.py prepare "/work/$dir/$name-tets.npz" \
    /params "/p/assembly-hp-$STAMP" /work/thermal "/work/$dir/level-$name.npz" "/work/$dir/prepare-$name.json"; }
hs_solve() { local level=$1 out=$2 report=$3 solver=$4 n=$5
  hs_run "$DX" 12g "$n" mpirun -n "$n" python3 /src/head_stress.py solve "$level" /params "$out" "$report" "$solver" 11; }
# the head's own geometry: GAMG against MUMPS in core on the coarse T6 mesh (306,090 dofs)
hs_mesh crosscheck T6 6.0 0.4 8.0
for s in mumps gamg; do
  hs_solve /work/crosscheck/level-T6.npz "/work/crosscheck/unit-T6-$s.npz" "/work/crosscheck/solve-T6-$s.json" "$s" 4
done
hs_mesh levels L0 3.5 0.2 5.0
for n in 1 4; do   # the direct solver's estimate for L0; a budget of 1 MB stops each after the analysis
  hs_run "$DX" 12g $n mpirun -n $n python3 /src/head_stress.py solve /work/levels/level-L0.npz /params \
    /work/levels/est-unit-L0.npz "/work/levels/estimate-L0-np$n.json" mumps 0.001 || test $? -eq 3
done
hs_solve /work/levels/level-L0.npz /work/levels/unit-L0.npz /work/levels/solve-L0.json gamg 4
hs_run 3dprinting993-cadsim:dev 8g 4 python3 /src/head_stress.py screen /params /work/levels /work/levels /work/thermal
for name in L1 L2; do
  hs_mesh levels "$name" 3.5 0.2 5.0 "zones-$name.json"
  hs_solve "/work/levels/level-$name.npz" "/work/levels/unit-$name.npz" "/work/levels/solve-$name.json" gamg 4
done
hs_run 3dprinting993-cadsim:dev 8g 4 python3 /src/head_stress.py record /params /work/levels /work/witness /work/thermal \
  /work/head-stress-screen.json /work/crosscheck
cp "$HS/head-stress-screen.json" "$PARAMS/head-stress-screen.json"
GALLIUM_DRIVER=llvmpipe LIBGL_ALWAYS_SOFTWARE=1 PYOPENGL_PLATFORM=egl bwrap --dev-bind / / --dev /dev --proc /proc \
  xvfb-run -a "$PY" -I "$HERE/head_stress.py" render "$PARAMS" "$HS/levels" "$PARAMS/head-stress-screen.json" "$TWIN/media"

# Valves, seats and guides from published values (H16), the port domain under the declared
# rule H17, the inferred area by region, then the audit. Gate 2 fails on both domains, so no
# solver runs (params/port-cfd.json).
MEM=5G cap "$PY" -I "$HERE/valve_seat_guide.py" "$PARAMS" "$PRIV/valve-seat-guide-$STAMP"
MEM=5G cap "$PY" -I "$HERE/port_domain.py" "$PRIV" "$PARAMS" "$TWIN/hypotheses.json" "$PRIV/port-domain-$STAMP"
MEM=5G cap "$PY" -I "$HERE/inferred_share.py" "$PRIV" "$PARAMS"
"$PY" -I "$HERE/audit_port_domain.py" "$PARAMS" "$TWIN/hypotheses.json" "$PARAMS/port-cfd-audit.json"

# AM screen (Adamantine runs in rombur/adamantine:1.1, capped at 4 GiB).
MEM=4G cap "$PY" -I "$HERE/am_supports.py" "$PRIV" "$PARAMS"
"$PY" -I "$HERE/am_cooldown.py" all "$PRIV" "$PARAMS"

# Print body (a study object derived from the CAD body), its orientation screen, and the
# deposition witness of the build simulation. The witness directory must be new.
MEM=8G cap "$PY" -I "$HERE/print_body.py" "$PRIV/v2-loft-s025-occ" "$PARAMS" "$PRIV/print-occ-$STAMP"
MEM=8G cap "$PY" -I "$HERE/sim_surface_mc.py" "$PRIV/print-occ-$STAMP" "$PRIV/print-body-mc050.stl" "$PRIV/print-body-mc050.json" 2 0.4375
MEM=6G cap "$PY" -I "$HERE/print_body.py" check "$PRIV/print-body-mc050.stl" "$PRIV/print-occ-$STAMP/print-body-occupancy.json" "$PARAMS/print-body.json"
mkdir "$PRIV/print-supports-$STAMP" && cp "$PARAMS/frame.json" "$PRIV/print-supports-$STAMP/"
MEM=4G cap "$PY" -I "$HERE/am_supports.py" "$PRIV/print-occ-$STAMP" "$PRIV/print-supports-$STAMP"
cp "$PRIV/print-supports-$STAMP/am-supports.json" "$PARAMS/print-body-supports.json"
"$PY" -I "$HERE/am_build.py" witness "$PRIV/am-build-witness-$STAMP" "$PARAMS/am-build-witness.json"

# Thin walls of the print body on the occupancy grid (beside the layer screen's thickness probe).
MEM=10G cap "$PY" -I "$HERE/wall_check.py" "$PRIV/print-occ-$STAMP" "$PARAMS/print-body-wall-check.json"
# Layer screen in bounded memory (cadsim image; PYLIB holds shapely, rtree and networkx). The
# committed record params/print-body-layer-screen.json is assembled from its output folder:
#   docker run --rm --memory=14g --memory-swap=14g -e PYTHONPATH=/pylib -v "$REPO:/repo" -v "$PYLIB:/pylib:ro" -w /repo \
#     --entrypoint python3 3dprinting993-cadsim:dev twins/935-cylinder-head-cad-twin/source/layer_screen.py \
#     --slice-chunk 64 --thickness-batch 25 --part-id 935-HEAD-PRINT-BODY-F0 --master ... --surface ... --output ...

# Support layout of the print body by declared rules (params/support-design-case.json): witnesses,
# then the layout on the 0.25 mm occupancy, checked against the orientation screen above.
SD="$PRIV/support-design-$STAMP"
"$PY" -I "$HERE/support_design.py" witness "$PARAMS/support-design-case.json" "$PARAMS/support-design-witness.json"
MEM=10G cap "$PY" -I "$HERE/support_design.py" layout "$PRIV/print-occ-$STAMP" "$PARAMS/support-design-case.json" \
  "$PARAMS/print-body-supports.json" "$SD" "$PARAMS/support-design.json"
MEM=10G cap "$PY" -I "$HERE/support_design.py" orientations "$PRIV/print-occ-$STAMP" "$PARAMS/support-design-case.json" \
  "$PARAMS/print-body-supports.json" "$PARAMS/support-design-orientations.json"

# Witness of a drawing tool on a known solid (build123d projection, DXF read back with ezdxf).
"$PY" -I "$HERE/drawing_witness.py" "$PRIV/drawing-witness-$STAMP" "$PARAMS/drawing-witness.json"
# #708: the reference sheet of the confirmed features, drawn with the witnessed tool. The work directory
# must be new; the sheet's DXF stays there, its image goes to media/ with its hash in media/provenance.json.
"$PY" -I "$HERE/reference_sheet.py" "$PARAMS" "$PRIV/reference-sheet-$STAMP" "$PARAMS/reference-sheet.json" "$TWIN/media/reference-sheet.png"

# Build screen in CalculiX (cadsim image, one thread): witnesses, then each level of
# params/build-sim-case.json. A level's thermal run comes before its mechanical run; the mechanics of the
# 2 and 1.5 mm levels and of the fixed-solid levels (c4s*) run in DOLFINx below. The level with "supports": "designed" takes the envelope of the layout
# above ($SD). Solver time on this host: about 7.5 h of thermal runs for the 4 and 3 mm levels, then
# 3.7, 1.6, 4.4 and 6.5 h for c2-l8, c2-l12, c2-l4 and c1.5-l12, 2.4, 16.7 and 8.9 h for the fixed-solid
# levels c4s2-l12, c4s3-l12 and c4s2-l4, and some 24 h of mechanics by the
# solver's own count (7.5 h for the level with 3 mm cells and 3 mm lumps), one thread each; they can
# run side by side.
BS="$PRIV/build-sim-$STAMP"; mkdir "$BS"
"$PY" -I "$HERE/build_sim.py" witness "$BS/witness" "$PARAMS/build-sim-witness.json"
for level in c4-l8 c4-l4 c4-l12 c3-l9 c3-l12 c3-l3 c2-l8 c2-l12 c2-l4 c1.5-l12 c4s2-l12 c4s3-l12 c4s2-l4 c4-l8-2-lasers c4-l8-4-lasers c4-l8-laid-supports; do
  MEM=8G cap "$PY" -I "$HERE/build_sim.py" prepare "$PRIV/print-occ-$STAMP" "$PARAMS/build-sim-case.json" "$level" "$BS/$level" "$SD"
  "$PY" -I "$HERE/build_sim.py" thermal "$BS/$level"
done
"$PY" -I "$HERE/build_sim.py" mechanics "$BS/c4-l8" --variant stress-free-673K
"$PY" -I "$HERE/build_sim.py" mechanics "$BS/c4-l8" --variant yield-stress-relieved
"$PY" -I "$HERE/build_sim.py" mechanics "$BS/c4-l8"
"$PY" -I "$HERE/build_sim.py" mechanics "$BS/c4-l4"
"$PY" -I "$HERE/build_sim.py" mechanics "$BS/c4-l12"
"$PY" -I "$HERE/build_sim.py" mechanics "$BS/c3-l9"
"$PY" -I "$HERE/build_sim.py" mechanics "$BS/c3-l12"
"$PY" -I "$HERE/build_sim.py" mechanics "$BS/c3-l3"
"$PY" -I "$HERE/build_sim.py" mechanics "$BS/c4-l8-2-lasers"
"$PY" -I "$HERE/build_sim.py" mechanics "$BS/c4-l8-4-lasers"
"$PY" -I "$HERE/build_sim.py" mechanics "$BS/c4-l8-laid-supports"
"$PY" -I "$HERE/build_sim.py" summarize "$BS" "$PARAMS/build-sim-case.json" "$PARAMS/build-sim-witness.json" "$PARAMS/build-sim.json"

# The same mechanics in DOLFINx (build_sim_dolfinx.py), on the run folders above: the bar
# witnesses for each linear solver, the 4 mm level with each linear solver compared with
# CalculiX against the limits written before the first run, then the 2 and 1.5 mm levels. Wall time
# on this host: 21 min (mumps, 8 processes), 64 min (gamg, 8), 8 min (blr, 4) for c4-l8; 4.0 h for
# c2-l8 (blr, 4 processes) under an 18 GiB cap. c2-l12, c2-l4 and c1.5-l12 ran side by side on a
# rented 44-core Xeon E5-2699 v4 (2.7, 5.3 and 6.5 h; largest resident memory 17, 20 and 54 GiB),
# beyond this host's memory; record reads where.json beside such a run, written from that
# machine's receipts, and the witness run there. compare and record need NumPy only.
DFX_IMAGE=dolfinx/dolfinx@sha256:58b27e84a2f26b98ce2d9ccc537b0ee6a59e2fcfdf386626d5ed9ddf43425ece
DX="$PRIV/build-sim-dolfinx-$STAMP"; mkdir -p "$DX/witness"
dfx() {   # processes, memory cap, then the script's arguments; $BS is /bs and $DX is /work inside
  local n=$1 mem=$2; shift 2
  docker run --rm --memory "$mem" --memory-swap "$mem" --cpus "$n" --user "$(id -u):$(id -g)" \
    -e HOME=/work/cache -e XDG_CACHE_HOME=/work/cache -e OMP_NUM_THREADS=1 \
    -v "$HERE:/src:ro" -v "$BS:/bs:ro" -v "$DX:/work" -w /work \
    --entrypoint mpirun "$DFX_IMAGE" -n "$n" python3 /src/build_sim_dolfinx.py "$@"
}
dfx 4 3g witness /work/witness/witness.json
dfx 8 12g mechanics /bs/c4-l8 /work/c4-l8-mumps-8p --solver mumps
dfx 8 12g mechanics /bs/c4-l8 /work/c4-l8-gamg-8p --solver gamg
dfx 4 12g mechanics /bs/c4-l8 /work/c4-l8-blr-4p --solver blr
dfx 4 18g mechanics /bs/c2-l8 /work/c2-l8-blr-4p --solver blr
dfx 4 15g mechanics /bs/c4s2-l12 /work/c4s2-l12-blr-4p --solver blr     # fixed solid, 2.3 h (#706)
# c2-l12, c2-l4 and c1.5-l12 need 17, 20 and 54 GiB and do not fit this host: they run on a rented machine
# from the same image, script and run folders, with rented/run_remote.sh (the bar witness first, then
# "run c2-l12 8", "run c2-l4 12" and "run c1.5-l12 16"). RENTED_DX names the copy of that machine's /root/dx;
# rented/where_from_receipts.py turns it into run folders with where.json. The replay stops without it.
"$PY" -I "$HERE/rented/where_from_receipts.py" "${RENTED_DX:?copy of /root/dx from the rented machine}" "$DX" "$DFX_IMAGE" \
  c2-l12-blr-8p c2-l4-blr-12p c1.5-l12-blr-16p
# The fixed-solid levels c4s2-l4 (12 processes) and c4s3-l12 (20) ran side by side on a second rented machine of
# the same kind (2026-12-02, rented/run_remote.sh, "run c4s3-l12 20" and "run c4s2-l4 12"); RENTED_DX_2 names the
# copy of its /root/dx. c4s3-l12 failed at release there. The rule asks for an unchanged rerun: it ran on the same
# machine (chain2, 2026-12-02/03) and failed at release again; RENTED_DX_3 names the copy of that /root/dx. Beside it
# ran the script that makes a failed compressed factorisation again without compression (commit 610c4f62);
# RENTED_FX_3 names the copy of its /root/fx. --failed reports a failure (log, receipts, no run folder); the other
# run goes to beside-the-rule/, which record reports next to its row and never reads as a level.
"$PY" -I "$HERE/rented/where_from_receipts.py" "${RENTED_DX_2:?copy of /root/dx from the second rented machine}" "$DX" "$DFX_IMAGE" \
  --witness=witness-vast-20261202 c4s2-l4-blr-12p
"$PY" -I "$HERE/rented/where_from_receipts.py" "$RENTED_DX_2" "$DX" "$DFX_IMAGE" --witness=witness-vast-20261202 --failed c4s3-l12-blr-20p
"$PY" -I "$HERE/rented/where_from_receipts.py" "${RENTED_DX_3:?copy of /root/dx of the rerun chain}" "$DX" "$DFX_IMAGE" \
  --witness=witness-vast-20261202b --failed c4s3-l12-blr-20p
"$PY" -I "$HERE/rented/where_from_receipts.py" "${RENTED_FX_3:?copy of /root/fx of the rerun chain}" "$DX/beside-the-rule" "$DFX_IMAGE" \
  --witness=witness-vast-20261202-fallback c4s3-l12-blr-20p
for run in c4-l8-mumps-8p c4-l8-gamg-8p c4-l8-blr-4p; do
  "$PY" -I "$HERE/build_sim_dolfinx.py" compare "$BS/c4-l8" "$DX/$run" "$PARAMS/build-sim-dolfinx-acceptance.json" "$DX/compare-${run%-*}.json"
done
"$PY" -I "$HERE/build_sim_dolfinx.py" record "$DX" "$PARAMS/build-sim.json" "$PARAMS/build-sim-dolfinx-acceptance.json" \
  "$PARAMS/build-sim-dolfinx.json" "$BS"
# Software OpenGL in a sandbox without /dev/dxg, on purpose: with GALLIUM_DRIVER=d3d12 this render
# took the WSL VM down twice (docs/LOCAL_HOST_SETUP.md, section 3).
GALLIUM_DRIVER=llvmpipe LIBGL_ALWAYS_SOFTWARE=1 bwrap --dev-bind / / --dev /dev --proc /proc \
  xvfb-run -a "$PY" -I "$HERE/render_build_sim.py" "$BS/c4-l8" "$TWIN/media"
GALLIUM_DRIVER=llvmpipe LIBGL_ALWAYS_SOFTWARE=1 bwrap --dev-bind / / --dev /dev --proc /proc \
  xvfb-run -a "$PY" -I "$HERE/render_support_design.py" "$PRIV/print-occ-$STAMP" "$SD" "$TWIN/media"

# Revolved machined features, with the assigned fitting tool and its own environment
# (docs/LOCAL_HOST_SETUP.md, "Tool environments under work/"), then CloudCompare on the
# held-out half of each window and on the v2 body. FIT and CC_IMAGE are optional:
#   FIT=work/scan-primitive-fitting-venv/bin/python  CC_IMAGE=free-tools-cloudcompare:local
# check_features.py refuses an existing --work directory: name a new one for each run.
REPO=$(cd "$TWIN/../.." && pwd)
if [ -n "${FIT:-}" ] && [ -n "${CC_IMAGE:-}" ]; then
  MEM=4G cap "$FIT" -I "$HERE/fit_features.py" --bare-scan "$PRIV/bare-scan-twin.npz" --rois "$PARAMS/feature-rois.json" \
    --tool "$REPO/benchmarks/scan-primitive-fitting/primitive_fit.py" --frame "$PARAMS/frame.json" \
    --private-out "$PRIV/feature-split.npz" --out "$PARAMS/feature-fits.json"
  "$PY" -I "$HERE/check_features.py" --bare-scan "$PRIV/bare-scan-twin.npz" --image "$CC_IMAGE" \
    --work "$PRIV/feature-check-$STAMP" --fits "$PARAMS/feature-fits.json" --split "$PRIV/feature-split.npz" \
    --out "$PARAMS/feature-check.json"
  # #696: the declared re-fit of the features the first check left unconfirmed, then the same check on
  # its held-out half. feature-refit-declaration.json is an input written before that check, not an output.
  MEM=4G cap "$PY" -I "$HERE/refit_features.py" --bare-scan "$PRIV/bare-scan-twin.npz" --rois "$PARAMS/feature-rois.json" \
    --fits "$PARAMS/feature-fits.json" --check "$PARAMS/feature-check.json" \
    --declaration "$PARAMS/feature-refit-declaration.json" --private-out "$PRIV/feature-refit-split.npz" \
    --out "$PARAMS/feature-refits.json"
  "$PY" -I "$HERE/check_features.py" --bare-scan "$PRIV/bare-scan-twin.npz" --image "$CC_IMAGE" \
    --work "$PRIV/feature-check-refit-$STAMP" --fits "$PARAMS/feature-refits.json" --split "$PRIV/feature-refit-split.npz" \
    --out "$PARAMS/feature-check-refit.json"
  "$PY" -I "$HERE/feature_confirmation.py" --first-check "$PARAMS/feature-check.json" --refits "$PARAMS/feature-refits.json" \
    --refit-check "$PARAMS/feature-check-refit.json" --declaration "$PARAMS/feature-refit-declaration.json" \
    --out "$PARAMS/feature-confirmation.json"
  "$PY" -I "$HERE/check_features.py" --bare-scan "$PRIV/bare-scan-twin.npz" --image "$CC_IMAGE" \
    --work "$PRIV/body-cloudcompare-$STAMP" --body "$PRIV/v2-loft-s025.npz" \
    --scorecard "$PARAMS/scorecard-v2-loft-s025.json" --out "$PARAMS/cloudcompare-v2-body.json"
fi

# The CAD-body stage packaged with a collider and a display material. The output
# directory must be new. The NVIDIA validation of both forms follows below when SIM is set.
"$PY" -I "$HERE/export_simready.py" "$PRIV/935-head-twin-cad.usdc" "$PRIV/v2-loft-sim-mc100.stl" \
  "$PRIV/simready-asset-$STAMP" "$PARAMS/simready-asset.json"

# NVIDIA tools live in two environments of their own, never in $PY:
#   uv venv --python 3.12 "$SIM/convert";  uv pip install --python "$SIM/convert/bin/python" \
#     --extra-index-url https://pypi.nvidia.com "usd-convert-cad==0.2.0"
#   uv venv --python 3.12 "$SIM/validate"; uv pip install --python "$SIM/validate/bin/python" \
#     "usd-validation-nvidia==1.21.0" "usd-core==26.8" "numpy>=1.24,<3"
# Exit status 3 means the validator reported findings; the summary is still written.
if [ -n "${SIM:-}" ]; then
  MEM=4G cap "$SIM/validate/bin/python" -I "$HERE/simready_convert.py" --converter "$SIM/convert/bin/usd-convert-cad" \
    --out-dir "$PRIV/simready" --summary "$PARAMS/simready-deck-plate.json" \
    --existing-stage "$PRIV/935-head-twin.usdc" --existing-stage-summary "$PARAMS/simready-validate-t4-stage.json" \
    "$PRIV/v1-deck-plate.step"
  MEM=4G cap "$SIM/validate/bin/python" -I "$HERE/simready_convert.py" --converter "$SIM/convert/bin/usd-convert-cad" \
    --out-dir "$PRIV/simready" --summary "$PARAMS/simready-ports.json" \
    "$PRIV/simready/step/v1-port_y_minus.step" "$PRIV/simready/step/v1-port_y_plus.step"
  MEM=4G cap "$SIM/validate/bin/python" -I "$HERE/simready_convert.py" --converter "$SIM/convert/bin/usd-convert-cad" \
    --out-dir "$PRIV/simready" --existing-stage "$PRIV/935-head-twin-cad.usdc" \
    --existing-stage-summary "$PARAMS/simready-validate-cad-stage.json" || [ $? -eq 3 ]
  for form in usda usdz; do
    MEM=4G cap "$SIM/validate/bin/python" -I "$HERE/simready_convert.py" --out-dir "$PRIV/simready-asset-$STAMP" \
      --existing-stage "$PRIV/simready-asset-$STAMP/part.$form" \
      --existing-stage-summary "$PARAMS/simready-validate-asset-$form.json" || [ $? -eq 3 ]
  done
  for part in v1-deck-plate:v1_deck_plate:simready-deck-plate simready/step/v1-port_y_minus:v1_port_y_minus:simready-ports \
              simready/step/v1-port_y_plus:v1_port_y_plus:simready-ports; do
    IFS=: read -r step stage summary <<<"$part"
    cap "$PY" -I "$HERE/simready_check.py" "$PRIV/$step.step" "$PRIV/simready/$stage.usdc" "$PARAMS/$summary.json"
  done
fi
