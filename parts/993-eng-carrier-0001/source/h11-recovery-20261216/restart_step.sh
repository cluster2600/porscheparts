#!/usr/bin/env bash
# Advance one complete, independently checked step in the R series.
# W is the previous study workspace. D is the pinned private archive root.
set -eu
umask 077
: "${W:?Set W to the H11 study workspace}" "${D:?Set D to the private archive}"
S=$(cd "$(dirname "$0")" && pwd)
export PYTHONPATH="$S/../../../../scripts"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
r="$W/r"
solver="${ELASTIC:-$W/elastic}"
step=${1:?Use 0 for the repaired baseline or a positive integer for the next refinement}
[[ "$step" =~ ^(0|[1-9][0-9]?)$ ]] || exit 2

stage() {
    local tag=$1 seconds=$2 gb=$3 program=$4
    shift 4
    python -B "$S/guard.py" "$r/$tag" "$seconds" "$gb" python -Bu "$S/$program.py" "$@"
}

if [[ "$step" == 0 ]]; then
    mkdir "$r"
    stage rebuild11 1200 10 rebuild "$W" "$r/rebuilt" --level 11
    stage admit0 1400 17 restart "$D" "$W" "$r/rebuilt/final.npz" "$r/geo0" --level 11
else
    prev=$((step - 1))
    key=$((100 + prev))
    geometry="$r/geo$key"
    marking="$r/jumps-h$key-1"
    pack="$r/pack$step"
    python - "$r" "$prev" <<'PY'
from pathlib import Path
import json,sys
folder,n=Path(sys.argv[1]),sys.argv[2]
run=json.loads((folder/f"fields{n}.json").read_text())
result=json.loads((folder/f"compare{n}/result.json").read_text())
if run["returncode"] or run["reason"] or not all(c["packet_global_checks_passed"] for c in result["cases"].values()):
    raise SystemExit("Preceding step incomplete")
if result["two_successive_increments_below_one_percent"]:
    raise SystemExit("Convergence criterion already met")
PY
    stage "grid$prev" 1200 12 h12all "$marking" "$r/allgrid$key" --level "$key" --geometry "$geometry"
    stage "wit$prev" 1200 12 h12witness "$marking" "$r/allgrid$key" "$r/witness$key" --level "$key" --geometry "$geometry"
    stage "cont$prev" 1400 14 h12continuous "$marking" "$r/allgrid$key" "$r/witness$key" "$r/continuous$key" --level "$key" --geometry "$geometry"
    stage "faces$prev" 900 11 altface "$r" "$r/faces$prev" --level "$key" --seeds 1000000 --denominator 18
    stage "pack$step" 1300 14 altpack "$r" "$pack" "$r/faces$prev" --level "$key" --price 3.8e-9 --focus 6200000 --rounds 5 --gravity 0.9
    stage "make$step" 900 14 altmake "$r" "$pack" --level "$key"
    stage "verify$step" 1350 18 altverify "$r" "$pack" --level "$key"
    stage "admit$step" 1800 19 assemble "$D" "$pack/plan.npz" "$pack/verification.json" "$W/check" "$r/geo$step" "$geometry" "$((key+1))"
fi
counts=$(python - "$r/geo$step/assembly.json" <<'PY'
import json,sys
data=json.load(open(sys.argv[1]))
if data["status"]!="both_frames_and_complete_deck_verified":
    raise SystemExit("Assembly did not pass")
print(data["contract"]["vertex_count"],data["contract"]["element_count"])
PY
)
read -r vertices cells <<< "$counts"
VECLIB_MAXIMUM_THREADS=5 python -B "$S/guard.py" "$r/solve$step" 3800 47 \
    "$solver" "$vertices" "$cells" "$r/geo$step" metis "$r/solve$step"
stage "fields$step" 1600 16 restart_fields "$D" "$W" "$r" --step "$step"
