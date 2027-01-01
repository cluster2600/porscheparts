#!/usr/bin/env bash
# Build one concept stock directly from the reviewed study. Never overwrite a run.
set -euo pipefail
umask 077
here=$(cd "$(dirname "$0")" && pwd)
out=${1:?Use build.sh NEW_WORKSPACE [PITCH_MM] [nominal or 0 to 255]}
mkdir "$out"
out=$(cd "$out" && pwd)
python3 -B "$here/study.py" "$out/domain.json"
python3 -B "$here/reactions.py" "$out/reactions.json"
prefix=${CGAL_PREFIX:-/opt/homebrew}
c++ -O3 -std=c++20 -DNDEBUG -ffp-contract=off -I"$prefix/include" -L"$prefix/lib" \
  "$here/surface.cpp" -o "$out/surface" -lmpfr -lgmp
source_args=()
if [[ -n "${NUGET_SOURCE:-}" ]]; then source_args+=(--source "$NUGET_SOURCE"); fi
dotnet build "$here/Carrier.csproj" -c Release --artifacts-path "$out/build" \
  --disable-build-servers --nologo ${source_args[@]+"${source_args[@]}"}
r="$out/stock"
dotnet "$out/build/bin/Carrier/release/Carrier.dll" \
  "$here/../web-geometry-20261223/study-inputs.json" "$r" "${2:-0.5}" "${3:-nominal}" "${@:4}"
"$out/surface" "$r/raw.stl" "$r/retained.stl" > "$r/surface.json"
"$out/surface" "$r/retained.stl" > "$r/reread.json"
echo "Unmachined concept for inspection only. See $r/reread.json"
