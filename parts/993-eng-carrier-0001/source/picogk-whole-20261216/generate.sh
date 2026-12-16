#!/usr/bin/env bash
# One full-scale implicit body. Keep raw meshes and fields outside the checkout.
set -euo pipefail
umask 077
if (( $# < 1 || $# > 3 )); then
    echo "Usage: bash generate.sh NEW_DIRECTORY [PITCH_MM] [reference|taper|ramp]" >&2
    exit 2
fi
source_dir=$(cd "$(dirname "$0")" && pwd)
out=$1
pitch=${2:-0.25}
variant=${3:-reference}
if [[ -e "$out" || -L "$out" ]]; then
    echo "Refusing to replace an existing output." >&2
    exit 2
fi
sdk="${DOTNET_ROOT:+$DOTNET_ROOT/}dotnet"
python="${PYTHON:-python3}"
compiler="${CXX:-c++}"
"$python" -c 'import numpy'
"$sdk" --version
scratch=$(mktemp -d)
trap 'rm -rf "$scratch"' EXIT
set -- build "$source_dir/Carrier.csproj" --configuration Release \
    --artifacts-path "$scratch/build" --disable-build-servers --nologo
if [[ -n "${NUGET_SOURCE:-}" ]]; then
    set -- "$@" --source "$NUGET_SOURCE"
fi
"$sdk" "$@"
prefix=${HOMEBREW_PREFIX:-/opt/homebrew}
"$compiler" -O3 -std=c++20 -DNDEBUG -ffp-contract=off -I"$prefix/include" \
    -L"$prefix/lib" "$source_dir/surface.cpp" -o "$scratch/surface" -lmpfr -lgmp
"$sdk" "$scratch/build/bin/Carrier/release/Carrier.dll" \
    "$source_dir/../design-20261016/bounded-webs.json" "$out" "$pitch" "$variant"
mv "$out/carrier.stl" "$out/raw.stl"
"$scratch/surface" "$out/raw.stl" "$out/retained.stl" > "$out/surface.json"
"$python" -B "$source_dir/measure.py" "$out/retained.stl" "$out/measure.json"
echo "Checked mesh at $out/retained.stl. See surface.json, measure.json and build.json."
