# Stack build contexts and image dependencies

For [#406](https://github.com/cluster2600/porscheparts/issues/406), this index
joins the 44 [originals](inventory.json) to the 38 [replacement recipes](build-results.json)
at `54522c3ec`. The manifests give paths and SHA-256 values. Recipe names below
omit `.Dockerfile` or the final `/Dockerfile`. There are 34 direct replacements
and four companions. A dash means no corresponding recipe in that generation.

## Build contexts

Build instructions specify the repository root for 34 originals.

* Fifteen use `context: .` in [.github/workflows](../../.github/workflows).
  Each uses `<recipe>-image.yml` except `physicsnemo-cae-cu12`, which uses
  `physicsnemo-cae-image.yml:47–48`. These cover all four `917-` recipes,
  `air-oil-cycle-f34b`, `boundary-review-f23`, `cad-author-f28`, `engine-cycle-f33`,
  `gas-path-f38`, `gmsh-mesh-f35`, `obj-metrology-f15`, `openfoam-engine-f35`,
  `physicsnemo-cae-cu12`, `scan-mesh-f17` and `topology-context-f26`.
* Twelve more use the [Makefile](../../Makefile) at lines 517, 915, 933, 936 and
  1467–1495. The three `cae-` recipes and `ov-libraries-cpu` read no host inputs beyond the recipe.
  The others are `fluidx3d-aircooled-f34`, `recon`, `cadsim`, `mesh-cfd`, `physicsml`,
  `simready`, `simready-workflow` and `simready-local-ai`.
* Seven have documented root commands for [both CAD Recode recipes](../../deploy/vast/cad-recode/README.md)
  (63–65), [both free-tools recipes](../../docs/architecture/free-tools/IMPLEMENTATION_TEST_PLAN.md)
  (167, 172), [picogk-m64](../m64-leap71/README.vast.md) (11–12),
  [picogk-station](../../deploy/vast/station/README.md) (126–127) and
  [picogk-station-kit](../picogk-station-kit/README.md) (22–23).

The original `COPY templates` source is absent at the root for `cadsim:90`,
`mesh-cfd:76`, `physicsml:120` and `recon:173`. The three available replacements
copy `catalog/templates` instead. The ten other original contexts follow.

| Original | Context and evidence |
|---|---|
| picogk-station-hotfix, simready-m64-runtime | Root layout inferred from `COPY` at lines 4–6 and 6, 21–23 respectively. |
| warp-geometry | Four files staged with root-relative paths by [warp-geometry-build.sh](../warp-geometry-build.sh) lines 6–15. |
| m64-leap71, m64-leap71.native | `containers/m64-leap71` for both [build commands](../../docs/reports/M64_LEAP71_STACK.md) at 47 and 122–123. |
| usd-brep | `containers` in Makefile line 1500. The inventory's `.` alone is ambiguous. |
| air-oil-cycle-f34b-en-20261106 | The [English workflow](../../.github/workflows/air-oil-cycle-f34b-english-image.yml) generates a separate directory at line 45 and selects it at 97. |
| analysis-cgal, analysis-cgal-toolchain | Under `twins/962-cylinder-head-f0/source/analysis-cgal/`, `Dockerfile:4` requires an untracked `cgal-envelope` at context root. `toolchain.Dockerfile` requires no host input. Historical directories unknown. |
| airflow-native-binary-20261012 | The [manifest](../../twins/bionic-turbo-f1/evidence/airflow-native-binary-20261012/file-manifest.json) at 652–654 matches the staged `build-context/Dockerfile` hash. No host input. |

All 38 replacements use a prepared, allowlisted root with repository-relative
paths ([runner](build-one-v2.sh) lines 2, 6, 16–26, 37–43). Only `cae-aircooled-f34`
reads no host inputs beyond the recipe. Ten recipes need 13 additional bind mounts outside Git.

| Required path | Replacement and Dockerfile line |
|---|---|
| `debhouse/cad-author`, `wheelhouse/cad-author` | cad-author-f28:13,28 |
| `debhouse/gmsh` | gmsh-mesh-f35:11 |
| `debhouse/common` | ov-libraries-cpu:4, scan-mesh-f17:19 |
| `wheelhouse/ov`, `wheelhouse/scan` | ov-libraries-cpu:6, scan-mesh-f17:22 respectively |
| `wheelhouse/engine-wave`, `wheelhouse/usd-brep` | 917-engine-wave-f39:16, usd-brep:5 respectively |
| `wheelhouse/warp` | topology-context-f26:19, warp-geometry:19 |
| `downloads/blender-5.2.3-linux-x64.tar.xz` | mesh-cfd:55, recon:154 |

Remote `ADD` sources in original `simready-local-ai:55,125–137` and replacement
`jax-fem:14,17` and `prusa-slicer:16` are downloads, separate from the context.

## Parent images and stages

Read each column in `FROM` order after expanding `ARG` defaults. Each entry is
one stage unless repeated by ×. Exact tags and digests are in the Dockerfiles
listed by the manifests. `local/` abbreviates `porscheparts/<name>:stack-20261105`,
`GH/` abbreviates `ghcr.io/cluster2600/3dprinting993-` and `stage/` reuses an
earlier stage. A dagger marks an unpinned upstream tag. Original Python
slim Bookworm (P) is 3.12.14. Replacement P12 and P15 are 3.12.16 and 3.15.2,
also slim Bookworm. U means Ubuntu 24.04.

| Recipe | Original | Replacement |
|---|---|---|
| 917-engine-wave-f39, air-oil-cycle-f34b, engine-cycle-f33 | P ×2 | P12 ×2 |
| air-oil-cycle-f34b-en-20261106 | P ×2 | — |
| cad-author-f28 | P ×3 | P12 ×3 |
| gmsh-mesh-f35 | P ×3 | P15 ×3 |
| boundary-review-f23, gas-path-f38, obj-metrology-f15, topology-context-f26, warp-geometry | P | P15 |
| scan-mesh-f17 | P | P12 |
| ov-libraries-cpu | python:3.12-slim | P12 |
| usd-brep | python:3.12-slim-bookworm | P12 |
| 917-engine-wave-f40-vast | GH/wave-action-f39 | — |
| 917-component-factory-f41-vast | GH/cad-author-f28 | — |
| 917-f47-cfd-cae | P, U, stage/openfoam-base ×2 | — |
| openfoam-engine-f35 | U, stage/openfoam-base ×2 | U, stage/openfoam-base ×2 |
| cae-reference-f31 | U | U ×2 |
| cae-integrated-f33 | U | local/cae-reference-f31, local/openfoam-engine-f35 |
| cae-aircooled-f34 | U | local/cae-integrated-f33 |
| fluidx3d-aircooled-f34 | U | U |
| cadsim | U† | local/cae-reference-f31, U |
| mesh-cfd, simready | U† | U |
| simready-workflow | GH/simready | local/simready |
| simready-local-ai | GH/simready-workflow | — |
| simready-m64-runtime | GH/simready-local-ai | — |
| cad-recode | Python 3.11.15, PyTorch 2.7.1 | — |
| cad-recode-openclaw | Node 24.16.0 | Node 26.13.0 |
| free-tools-cloudcompare | Python 3.12.14 slim Trixie | Python 3.15.2 slim Trixie |
| free-tools-salome | simvia/salome:9.16.0 | simvia/salome:9.16.0 |
| m64-leap71, m64-leap71.native (replacement m64-leap71-native) | .NET SDK 9 | .NET SDK 10 |
| picogk-m64 | .NET SDK 9, stage/native | local/m64-leap71-native |
| picogk-station-kit | ghcr.io/cluster2600/qwen38-flash-next-vast | U ×2 |
| picogk-station | Same Qwen, Node 22.19.0, GH/picogk-m64 (7c70484), same Qwen, stage/station-core, stage/kit-build, stage/station-demo | — |
| picogk-station-hotfix | GH/picogk-m64 (540d9d4) | — |
| physicsml | CUDA 12.8.1 devel† | — |
| physicsnemo-cae-cu12 | CUDA 12.8.1 cuDNN runtime | CUDA 12.8.1 cuDNN runtime |
| recon | CUDA 12.8.1 devel†, runtime† | CUDA 13.4.3 devel, runtime |
| analysis-cgal-toolchain | bionic-openfoam2406-diagnostic-build | U |
| analysis-cgal | 962-cgal-envelope-toolchain:20261016-001 (local tag) | local/analysis-cgal-toolchain |
| airflow-native-binary-20261012 (replacement bionic-airflow-toolchain) | opencfd/openfoam-run | opencfd/openfoam-run:2606 |
| cad-recode-cad, jax-fem | — | U |
| prusa-slicer | — | U ×2 |
| vllm-runtime | — | vllm/vllm-openai:v0.33.0 |

The 66 original stages comprise 51 digest pins, six upstream tags, one
local tag and eight stage references. The 53 replacement stages comprise
44 digest pins, seven local tags and two stage references. The only extra
image dependencies from `COPY --from` are **local/cadsim and local/cae-reference-f31**
in [cad-recode-cad](cad-recode-cad.Dockerfile) lines 8–9. All other copies
between stages use aliases defined in the same file.

This map describes declared defaults. Actual overrides and complete
historical contexts cannot be recovered from the 69 attempt summaries.
For example, [NATIVE_IMAGE](../m64-leap71/README.vast.md) line 23 can replace
`native`, [KIT_IMAGE](../picogk-station.Dockerfile) lines 5 and 119 can replace
`kit-build`, and the runner can supply `STACK_PYTHON_BASE`. The five
`*-native-validation.json` files record selected source hashes. The newer
runner's parent checks do not apply retroactively.

One later [935 Dockerfile](../../deploy/vast/935-twin-openclaw/Dockerfile.cae)
falls outside both manifests. Its [Compose file](../../deploy/vast/935-twin-openclaw/docker-compose.yml)
lines 47–49 and 63–65 uses that directory for both targets with no host
copies. Lines 35–39 and 223 of the recipe pin CUDA 12.8.1 devel for `cae`
and GH/mesh-cfd for `openfoam`. This inventory establishes no new build,
publication or GPU result.
