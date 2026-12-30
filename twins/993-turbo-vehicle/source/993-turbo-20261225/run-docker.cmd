@echo off
setlocal EnableExtensions DisableDelayedExpansion
set "engine=npipe:////./pipe/docker_engine"
set "image="
if not exist "%~dp0993-turbo.pyz" exit /b 2
set "platform="
for /f "delims=" %%A in ('docker --host %engine% version --format "{{.Server.Os}}/{{.Server.Arch}}"') do set "platform=%%A"
if not "%platform%"=="linux/amd64" (
    echo A local Linux x86-64 Docker engine is required.
    exit /b 3
)
for /f "tokens=1,2" %%A in ('docker --host %engine% image inspect --format "{{.Os}}/{{.Architecture}} {{.Id}}" python:3.12-slim') do if "%%A"=="linux/amd64" set "image=%%B"
if not defined image (
    echo The approved local python:3.12-slim image is unavailable. No pull attempted.
    exit /b 4
)
echo Using %image%
docker --host %engine% run --name porsche-993t-pilot --platform linux/amd64 --pull=never -i --rm --network none --read-only --tmpfs /tmp:rw,noexec,nosuid,nodev,size=64m --user 65534:65534 --cpus 1 --memory 512m --memory-swap 512m --pids-limit 32 --cap-drop ALL --security-opt=no-new-privileges --entrypoint timeout %image% -k 10s 300s sh -ec "cd /tmp && cat > 993-turbo.pyz && echo '8a047f586c53dc16a88f33f2cc01496c3a4646637433730abce043eb8e9de80f  993-turbo.pyz' | sha256sum --check --status - && exec python3 -I -B -S 993-turbo.pyz" < "%~dp0993-turbo.pyz"
set "result=%errorlevel%"
echo Job exit %result%. Confirm no rows below the header before closing.
docker --host %engine% container ls --all --filter "name=^/porsche-993t-pilot$" --format "table {{.Names}}\t{{.Status}}"
if errorlevel 1 exit /b 5
exit /b %result%
