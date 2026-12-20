#!/bin/bash
# Run only the staged synthetic controls. Never mount the repository.
set -eu
image=opencfd/openfoam-run@sha256:1db0df068a490178efda0e30831a34f8ebdfa9ba06c7413f4063a46dc0887532
test "$(docker image inspect --format '{{.Os}}/{{.Architecture}} {{.ID}}' "$image")" = "linux/arm64 ${image#*@}"
docker run --rm -i --platform linux/arm64 --pull=never --network=none \
    --user 65534:65534 --read-only --cap-drop ALL --security-opt no-new-privileges \
    --cpus 1 --memory 1g --pids-limit 128 --tmpfs /tmp:size=128m --workdir /tmp \
    -e HOME=/tmp -v "$PWD/work/synthetic:/controls:ro" \
    --entrypoint /usr/bin/timeout "$image" -k 2s 120s /bin/bash -s <<'PROBE'
set -e
sha256sum -c /controls/pins
base=/usr/lib/openfoam/openfoam2406
set +e
source "$base/etc/bashrc"
set -e
bin="$base/platforms/linuxARM64GccDPInt32Opt/bin"
test "$(command -v checkMesh)" = "$bin/checkMesh"
sha256sum "$bin/foamDictionary"
if command -v python3 >/dev/null; then
    python3 -IB -c 'import math, struct
arg = open("/controls/argument").read().strip()
x, = struct.unpack(">d", bytes.fromhex(arg[2:]))
print("LIBM", arg, "0x"+struct.pack(">d", math.cos(x)).hex())'
fi
failed=0
for file in /controls/*.dict; do
    echo "TOKEN ${file##*/}"
    rc=0
    "$bin/foamDictionary" -disableFunctionEntries -entry witness -value "$file" || rc=$?
    echo "EXIT $rc"
    case "$file" in
        */text-above-vgreat.dict|*/text-too-long.dict) test "$rc" -eq 1 || failed=1 ;;
        *) test "$rc" -eq 0 || failed=1 ;;
    esac
done
for mesh in /controls/RC* /controls/RB*; do
    echo "MESH ${mesh##*/}"
    rc=0
    "$bin/checkMesh" -case "$mesh" -constant || rc=$?
    echo "EXIT $rc"
    test "$rc" -eq 0 || failed=1
done
exit "$failed"
PROBE
