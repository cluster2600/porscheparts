#!/usr/bin/env bash
# Run the complete study on Apple Silicon. All output stays outside the checkout.
set -euo pipefail
umask 077
t=$(cd "$(dirname "$0")" && pwd)
root=${1:?Pass a fresh directory outside the repository}
base=$(cd "$t/../../../.." && pwd)
parent=$(cd "$(dirname "$root")" && pwd -P)
case "$parent/" in "$base/"*) echo "Choose a folder outside the checkout" >&2; exit 2;; esac
mkdir "$root"
root=$(cd "$root" && pwd)
q="$root/results"
mkdir "$q" "$root/hex"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
bash "$t/build.sh" "$root/first" 0.5 nominal --legacy-6
cp "$root/first/"{domain,reactions}.json "$q/"
mv "$root/first/stock" "$root/coarse"
surf="$root/first/surface"
prefix=${CGAL_PREFIX:-/opt/homebrew}
clang++ -O3 -std=c++20 -DNDEBUG -ffp-contract=off -I"$prefix/include" -L"$prefix/lib" \
    "$t/remesh.cpp" -o "$root/remesh" -lmpfr -lgmp
for f in h8 cycle; do
    clang++ -std=c++17 -O3 -dynamiclib "$t/$f.cpp" -framework Accelerate -o "$root/hex/$f.dylib"
done
generate_stock() {
    local d="$root/$1"
    dotnet "$root/first/build/bin/Carrier/release/Carrier.dll" \
        "$t/../web-geometry-20261223/study-inputs.json" "$d" "$2" "$3" "${@:4}"
    "$surf" "$d/raw.stl" "$d/retained.stl" > "$d/surface.json"
    "$surf" "$d/retained.stl" > "$d/reread.json"
}
remesh_stock() {
    local d="$root/$1" source="$root/$2/retained.stl"
    shift 2
    mkdir "$d"
    "$root/remesh" "$source" "$d/retained.stl" "$@" > "$d/remesh.json"
    "$surf" "$d/retained.stl" > "$d/reread.json"
    python3 -B "$t/compare.py" "$source" "$d/retained.stl" "$d/comparison.json"
}
generate_stock fine .25 nominal --legacy-6
generate_stock extreme .5 255 --legacy-6
generate_stock reverse .5 62 --legacy-6
remesh_stock local fine --local-only .007
python3 -B "$t/verify_patch.py" "$root/fine/retained.stl" "$root/local/retained.stl" .007 "$root/local/patch.json"
remesh_stock mesh coarse .6 3
remesh_stock refit fine .305 3
remesh_stock smooth fine .305 3 .002
for run in coarse fine extreme reverse smooth local; do
    d="$root/$run"
    case "$run" in extreme) c=255;; reverse) c=62;; *) c=nominal;; esac
    python3 -B "$t/inspect_stock.py" "$d" "$c"
    python3 -B "$t/orientation.py" "$d/retained.stl" "$d/reread.json" "$d/orientation.json" \
        --machine EP-M650 650 650 780 --machine BLT-S600 650 650 830
    python3 -B "$t/tilt.py" "$d" roll+180_tilt+75 "$d/inverted.json"
    if [[ "$run" != local && "$run" != smooth ]]; then
        python3 -B "$t/tilt.py" "$d" roll+0_tilt+75 "$d/upright.json"
    fi
    if [[ "$run" == coarse || "$run" == fine ]]; then
        python3 -B "$t/tilt.py" "$d" roll-135_tilt+0_yaw+45 "$d/rolled.json"
        python3 -B "$t/tilt.py" "$d" roll-45_tilt-60_yaw+45 "$d/steep.json"
    fi
done
for run in coarse fine mesh; do
    d="$root/$run"
    axes=(X)
    if [[ "$run" == coarse ]]; then axes+=(Y Z); fi
    for axis in "${axes[@]}"; do
        python3 -B "$t/layers.py" "$d/retained.stl" "$d/reread.json" "$d/layers-$axis.json" --axis "$axis" --height .06
    done
done
h="$root/hex/h8.dylib"
cycle="$root/hex/cycle.dylib"
python3 -B "$t/h8.py" "$root/coarse" "$h" "$q/h8.json" --fine "$root/fine"
python3 -B "$t/cycle.py" "$root/coarse" "$h" "$cycle" "$q/cycle.json"
python3 -B "$t/rescan.py" "$root/coarse" "$h" "$cycle" "$q/h8.json" "$q/rescan.json"
python3 -B "$t/occupancy.py" "$root" "$h" "$q/occupancy.json"
python3 -B "$t/direct.py" "$root" "$h" "$cycle" "$q/direct.json"
python3 -B "$t/evidence.py" "$root" "$q/surfaces.json"
# Preserve the historical comparison, then regenerate the selected stock.
mkdir "$root/flat"
generate_stock flat/coarse .5 nominal
generate_stock flat/fine .25 nominal
d="$root/flat/local"
mkdir "$d"
"$root/remesh" "$root/flat/fine/retained.stl" "$d/retained.stl" --local-only .007 > "$d/remesh.json"
"$surf" "$d/retained.stl" > "$d/reread.json"
python3 -B "$t/verify_patch.py" "$root/flat/fine/retained.stl" "$d/retained.stl" .007 "$d/patch.json"
python3 -B "$t/face_check.py" "$root/local/retained.stl" "$d/retained.stl" "$q/faces.json"
python3 -B "$t/inspect_stock.py" "$d" nominal
python3 -B "$t/orientation.py" "$d/retained.stl" "$d/reread.json" "$d/orientation.json" \
    --machine EP-M650 650 650 780 --machine BLT-S600 650 650 830
python3 -B "$t/tilt.py" "$d" roll+180_tilt+75 "$d/inverted.json"
python3 -B "$t/flat_stock.py" "$root/flat" "$q/flat.json"
python3 -B "$t/footprint.py" "$d" "$q/footprint.json" "$q/footprint.png"
for roll in 179 177 174 170; do
    python3 -B "$t/roll.py" "$d" "$q/r$roll.json" "$roll"
done
python3 -B "$t/support_map.py" "$d" "$q/r177.json" "$q/support.json" "$q/support.png"
python3 -B "$t/diagonal.py" "$d" "$q/diagonal.json"
for angle in 46 49; do
    python3 -B "$t/diagonal.py" "$d" "$q/d$angle.json" --tilt "$angle"
done
for angle in 60 71 72; do
    python3 -B "$t/diagonal.py" "$d" "$q/i$angle.json" --tilt "$angle" --inverted
done
python3 -B "$t/direct.py" "$root/flat" "$h" "$cycle" "$q/flat-regular.json" --flat
python3 -B "$t/fitted.py" "$root" "$h" "$cycle" "$q/fitted-nested.json" nested --fields "$root/flat/fields"
python3 -B "$t/localise.py" "$root/flat/fields" "$q/fitted-nested.json" "$q/localisation.json" "$q/localisation.png"
python3 -B "$t/clamp.py" "$root/flat/fields" "$q/fitted-nested.json" "$h" "$q/clamp.json"
python3 -B "$t/coupled.py" "$root" "$h" "$cycle" "$q/fitted-nested.json" "$q/coupled.json" --fields "$root/flat/coupled"
python3 -B "$t/rim.py" "$root" "$h" "$cycle" "$q/fitted-nested.json" "$q/coupled.json" "$root/flat/coupled" "$q/rim.json" --fields "$root/flat/rim"
python3 -B "$t/rim.py" "$root" "$h" "$cycle" "$q/fitted-nested.json" "$q/rim.json" "$root/flat/rim" "$q/edge.json" --fields "$root/flat/edge" --level 3
python3 -B "$t/refinement_plot.py" "$q" "$root/flat/edge"
python3 -B "$t/coupled.py" "$root" "$h" "$cycle" "$q/fitted-nested.json" "$q/arms.json" --arms --fields "$root/flat/arms"
python3 -B "$t/coupled.py" "$root" "$h" "$cycle" "$q/fitted-nested.json" "$q/adaptive.json" --adaptive --fields "$root/flat/adaptive"
python3 -B "$t/regions.py" "$q" "$root/flat/fields" "$root/flat/coupled" "$root/flat/arms" "$root/flat/adaptive"
python3 -B "$t/fitted.py" "$root" "$h" "$cycle" "$q/fitted-direct.json" direct
python3 -B "$t/render.py" "$root/flat/fine/retained.stl" "$q/studio.png"
python3 -B "$t/figures.py" "$d" "$q"
python3 -B "$t/viewer.py" "$root/flat/coarse" "$q/studio.png" "$root/Inspect-993.html"
echo "Completed the concept study. See $q and $root/Inspect-993.html"
