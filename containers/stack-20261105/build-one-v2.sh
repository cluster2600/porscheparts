#!/usr/bin/env bash
# Run from the allowlisted build-context root on the native Linux builder.
set -euo pipefail
name=${1:?image name required}
case "$name" in
  obj-metrology-f15|boundary-review-f23|warp-geometry|usd-brep|ov-libraries-cpu|scan-mesh-f17|cadsim|topology-context-f26|cad-author-f28|engine-cycle-f33|simready|recon|openfoam-engine-f35|mesh-cfd|gas-path-f38|air-oil-cycle-f34b|cae-reference-f31|simready-workflow|free-tools-cloudcompare|free-tools-salome|prusa-slicer|cae-integrated-f33|cae-aircooled-f34|917-engine-wave-f39|gmsh-mesh-f35|physicsnemo-cae-cu12|analysis-cgal-toolchain|analysis-cgal|m64-leap71|m64-leap71-native|fluidx3d-aircooled-f34|picogk-station-kit|picogk-m64|cad-recode-openclaw|cad-recode-cad|bionic-airflow-toolchain|vllm-runtime|jax-fem) ;;
  *) echo "Image not admitted to this build batch: $name" >&2; exit 2 ;;
esac
recipe="containers/stack-20261105/$name.Dockerfile"
tag="porscheparts/$name:stack-20261105"
receipts=${STACK_RECEIPTS:?absolute receipt directory required}
mkdir -p "$receipts"
run=$(mktemp -d "$receipts/$name.XXXXXX")
printf '%s\n' "$tag" > "$run/tag.txt"
sha256sum "$recipe" > "$run/recipe.sha256"
# Wheels use their recipe locks. Record the selected Debian packages separately.
find . -type f ! -path './wheelhouse/*' ! -path './debhouse/*' -print0 \
  | sort -z | xargs -0 sha256sum > "$run/context.sha256"
while read -r parent; do
  docker image inspect --format '{{.Id}} {{json .RepoDigests}}' "$parent"
done < <(awk '
  $1 == "FROM" && $2 ~ /^porscheparts\// {print $2}
  $1 == "COPY" && $2 ~ /^--from=porscheparts\// {sub(/^--from=/, "", $2); print $2}
' "$recipe" | sort -u) \
  > "$run/local-parent-images.txt"
date -u +%FT%TZ > "$run/started.txt"
# The recipes consume every *.deb, including files absent from sha256sum -c.
case "$name" in
  cad-author-f28) debs=cad-author ;;
  gmsh-mesh-f35) debs=gmsh ;;
  ov-libraries-cpu|scan-mesh-f17) debs=common ;;
  *) debs= ;;
esac
if [ -n "$debs" ]; then
  (
    export LC_ALL=C
    unset CDPATH GLOBIGNORE
    shopt -u dotglob nullglob nocaseglob
    [[ -d "debhouse/$debs" && ! -L debhouse && ! -L "debhouse/$debs" ]] || {
      echo "Missing or linked debhouse/$debs" >&2
      exit 1
    }
    cd "debhouse/$debs"
    packages=(*.deb)
    for package in "${packages[@]}"; do
      [[ -f "$package" && ! -L "$package" ]] || {
        echo "Missing or nonregular debhouse/$debs/$package" >&2
        exit 1
      }
    done
    sha256sum -- "${packages[@]}"
  ) > "$run/debian-packages.sha256"
  if [ "$debs" != common ]; then
    lock="containers/stack-20261105/$debs-system-packages.sha256"
    if [[ ! -f "$lock" || -L "$lock" ]] ||
       ! LC_ALL=C sort -k2 "$lock" | cmp -s - "$run/debian-packages.sha256"; then
      echo "Debian package set or hashes differ from $lock" >&2
      exit 1
    fi
  fi
fi
build_args=()
if [ "$name" = picogk-station-kit ]; then
  test "${NVIDIA_EULA_ACCEPTED:-no}" = yes || {
    echo 'Kit requires the owner-authorized NVIDIA_EULA_ACCEPTED=yes' >&2
    exit 2
  }
  build_args+=(--build-arg NVIDIA_EULA_ACCEPTED=yes)
  printf '%s\n' 'Owner explicitly accepted NVIDIA terms on 2026-11-05.' > "$run/license-acceptance.txt"
fi
if [ -n "${STACK_PYTHON_BASE:-}" ]; then
  docker image inspect --format '{{.Id}} {{.Os}}/{{.Architecture}}' "$STACK_PYTHON_BASE" > "$run/base-image.txt"
  build_args+=(--build-arg "PYTHON_BASE_IMAGE=$STACK_PYTHON_BASE")
fi
set +e
timeout 7200 docker build --network "${STACK_BUILD_NETWORK:-none}" "${build_args[@]}" --platform linux/amd64 --progress plain \
  --iidfile "$run/image-id.txt" -f "$recipe" -t "$tag" . > "$run/build.log" 2>&1
status=$?
set -e
printf '%s\n' "$status" > "$run/build-exit-code.txt"
if [ "$status" -eq 0 ]; then
  image_id=""
  if [ -f "$run/image-id.txt" ]; then
    image_id=$(<"$run/image-id.txt")
  fi
  if ! docker image inspect --format '{{.Id}} {{.Os}}/{{.Architecture}} {{.Size}}' "$tag" > "$run/image.txt" ||
     [[ ! "$image_id" =~ ^sha256:[0-9a-f]{64}$ ||
        ! $(<"$run/image.txt") =~ ^$image_id\ linux/amd64\ [1-9][0-9]*$ ]]; then
    echo 'Cannot verify image ID, linux/amd64 platform and positive size. Skipping smoke.' >&2
    status=1
  fi
fi
if [ "$status" -eq 0 ]; then
  # The tag can move after inspection. Only run the verified local image.
  smoke=(timeout 300 docker run --rm --pull=never --network none --cpus 2 --memory 4g)
  set +e
  case "$name" in
    cad-recode-openclaw)
      "${smoke[@]}" --entrypoint /bin/sh "$image_id" -ec 'openclaw --version; openclaw config validate' > "$run/smoke.log" 2>&1 ;;
    picogk-m64)
      "${smoke[@]}" "$image_id" /usr/local/bin/smoke-test.sh picogk-m64 > "$run/smoke.log" 2>&1 ;;
    cae-integrated-f33|cae-aircooled-f34)
      "${smoke[@]}" --entrypoint /bin/bash "$image_id" -ec 'python /opt/stack/gmsh-volume-smoke.py; python /opt/stack/ccx-smoke.py /tmp/ccx-runtime-smoke; cat /tmp/ccx-runtime-smoke/checks.json; openfoam-engine-f35-smoke' > "$run/smoke.log" 2>&1 ;;
    free-tools-cloudcompare)
      "${smoke[@]}" "$image_id" controls --output /tmp/control > "$run/smoke.log" 2>&1 ;;
    free-tools-salome)
      "${smoke[@]}" "$image_id" controls --units mm --output /tmp/control > "$run/smoke.log" 2>&1 ;;
    mesh-cfd)
      "${smoke[@]}" --entrypoint /bin/bash "$image_id" -ec 'python /opt/stack/mesh-cfd-smoke.py; blender --background --factory-startup --python-exit-code 1 --python-expr "import bpy; assert bpy.app.version[:3] == (5, 2, 3)"' > "$run/smoke.log" 2>&1 ;;
    recon)
      "${smoke[@]}" --entrypoint /bin/bash "$image_id" -ec 'colmap -h >/dev/null; glomap -h >/dev/null; blender --background --factory-startup --python-exit-code 1 --python-expr "import bpy; assert bpy.app.version[:3] == (5, 2, 3)"; python -c "import open3d, pymeshlab, cv2, trimesh, manifold3d, meshio"' > "$run/smoke.log" 2>&1 ;;
    simready|simready-workflow)
      "${smoke[@]}" --entrypoint /usr/local/bin/simready-smoke "$image_id" > "$run/smoke.log" 2>&1 ;;
    cadsim)
      "${smoke[@]}" --entrypoint /bin/bash "$image_id" -ec 'python /opt/stack/cadsim-smoke.py; python /opt/stack/ccx-smoke.py /tmp/ccx-runtime-smoke; cat /tmp/ccx-runtime-smoke/checks.json' > "$run/smoke.log" 2>&1 ;;
    warp-geometry)
      "${smoke[@]}" "$image_id" --device cpu --output /tmp/report.json --samples 256 --repeats 2 > "$run/smoke.log" 2>&1 ;;
    usd-brep)
      "${smoke[@]}" "$image_id" /opt/usd_brep_smoke.py --output /tmp/usd-brep > "$run/smoke.log" 2>&1 ;;
    *) "${smoke[@]}" "$image_id" > "$run/smoke.log" 2>&1 ;;
  esac
  status=$?
  set -e
  printf '%s\n' "$status" > "$run/smoke-exit-code.txt"
fi
date -u +%FT%TZ > "$run/finished.txt"
printf '%s\n' "$run"
exit "$status"
