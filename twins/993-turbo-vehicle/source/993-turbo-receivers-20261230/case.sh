#!/bin/sh
set -eu
cd "$(dirname "$0")"
umask 077
mkdir -p gauges
docker --host "unix://${TWIN_DOCKER_SOCKET:?Set a local Docker socket path}" run --rm --platform linux/amd64 --pull never \
    --network none --read-only --cap-drop=ALL --security-opt=no-new-privileges \
    --tmpfs /tmp:rw,exec,size=512m --user "$(id -u):$(id -g)" --cpus 2 --memory 4g --pids-limit 192 \
    -e HOME=/tmp -e DOTNET_CLI_HOME=/tmp -e DOTNET_CLI_TELEMETRY_OPTOUT=1 -e DOTNET_EnableWriteXorExecute=0 \
    -v "$PWD/Study.cs:/src/study/Study.cs:ro" -v "$PWD/Study.csproj:/src/study/Study.csproj:ro" \
    -v "$PWD/gauges:/out" --entrypoint /bin/sh \
    sha256:7c7048431256c455d1396c2e71e38be15b6d0d5d035f41fdde03de47a9025ccd \
    -ec 'cd /tmp; cp /src/study/Study.* .; dotnet build -c Release -o /tmp/bin -p:NuGetAudit=false; dotnet /tmp/bin/Study.dll /out'
