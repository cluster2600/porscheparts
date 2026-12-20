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
sha256sum "$bin/foamFormatConvert"
cp -R /controls/RB-rotated-block-2x2x2 /tmp/block
cd /tmp/block
mkdir 0
for i in 0 1 2 3; do
    {
        echo "FoamFile { version 2.0; format ascii; class volScalarField; object test$i; }"
        echo "dimensions [0 0 0 0 0 0 0];"
        echo "internalField nonuniform List<scalar> 8 ("
        awk -v i="$i" 'NR>8*i && NR<=8*(i+1) { print $1 }' /controls/values
        echo ");"
        echo "boundaryField { outside { type calculated; value uniform 0; } }"
    } > "0/test$i"
done
for stage in S2 S3 S4; do
    format=binary
    if test "$stage" = S3; then format=ascii; fi
    sed -i "s/^writeFormat .*/writeFormat $format;/" system/controlDict
    "$bin/foamFormatConvert" -time 0
    for i in 0 1 2 3; do
        echo "FIELD $stage $i $(base64 -w0 0/test$i)"
    done
done
PROBE
