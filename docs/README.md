# Documentation index

Every document in `docs/`, grouped by what you are trying to do. Progress of the translation: [TRANSLATION.md](TRANSLATION.md).

```mermaid
flowchart LR
    A["Rules<br/><sub>charter · safety · gates</sub>"] --> B["Sources<br/><sub>policy · inventory · research</sub>"]
    B --> C["Design<br/><sub>993 dossiers · part pages</sub>"]
    C --> D["Digital twin<br/><sub>twin · stack · compute</sub>"]
    D --> E["Analysis<br/><sub>FEA · CFD · AM pipeline</sub>"]
    E --> F["Decisions & reports<br/><sub>ADRs · dated reports</sub>"]
```

## Start here

| document | what it answers |
|---|---|
| [../README.md](../README.md) | what the repository is, in plain language |
| [ENGINEERING_OVERVIEW.md](ENGINEERING_OVERVIEW.md) | the full technical overview: software chain, results, withdrawn claims, parts table |
| [PROJECT_CHARTER.md](PROJECT_CHARTER.md) | why the project exists and what it will not do |
| [SAFETY.md](SAFETY.md) | what may be built, what may not, and why |
| [QUALITY_GATES.md](QUALITY_GATES.md) | what a part must prove at each level |
| [WORKFLOW.md](WORKFLOW.md) | how a part goes from idea to record |
| [CONTRIBUTING.md](CONTRIBUTING.md) | how to contribute a part, a source or a fix |
| [TRANSLATION.md](TRANSLATION.md) | the French-to-English translation: scope, glossary, progress |
| [GALLERY.md](GALLERY.md) | every figure, render and print screen on one page |
| [../twins/README.md](../twins/README.md) | the digital twins, zone by zone |
| [FAN_DEVELOPMENT_PROGRAMMES.en.md](FAN_DEVELOPMENT_PROGRAMMES.en.md) | the two improved cooling programmes: vertical 993 and complete horizontal 935 architecture |

## Sources and measurement

| document | what it answers |
|---|---|
| [SOURCE_POLICY.md](SOURCE_POLICY.md) | which sources are admissible, and how rights are recorded |
| [PHASE1_SOURCE_INVENTORY.md](PHASE1_SOURCE_INVENTORY.md) | the phase 1 source inventory |
| [MEASUREMENT_CAMPAIGN.md](MEASUREMENT_CAMPAIGN.md) | the phase 2 measurement campaign |
| [CAPTURE_PROTOCOL.md](CAPTURE_PROTOCOL.md) | how a measurement, a scan or a declared value becomes checkable evidence |
| [architecture/scan-repair-workflow.md](architecture/scan-repair-workflow.md) | private scan repair, closed reconstruction and independent export verification |
| [research/935-scan-repair-20261029.md](research/935-scan-repair-20261029.md) | the completed 935 head repair trials, deviations and private evidence location |
| [research/935-scan-engineering-20261029.md](research/935-scan-engineering-20261029.md) | source-supported partial CAD, open section curves and guarded engineering inputs |
| [research/935-hypothesis-study-20261029.md](research/935-hypothesis-study-20261029.md) | conditional 3MF preparation, actual mechanics/thermal/air/cooldown cases, hypotheses and independent numerical limits |
| [research/935-paper-feature-study-20261029.md](research/935-paper-feature-study-20261029.md) | paper-guided surface-label experiments, cavity controls and independent source checks |
| [k33-digital-twin/README.md](k33-digital-twin/README.md) | a voxel reconstruction of the K33 turbocharger scan (issues #744 to #750), its review findings, and how its figures compare with the study model |
| [research/935-horizontal-cooling/README.md](research/935-horizontal-cooling/README.en.md) | research and reconstruction for a lighter, improved horizontal 935 cooling system |
| [PORSCHEFANATICS_993_TURBO_AUDIT.md](PORSCHEFANATICS_993_TURBO_AUDIT.md) | local audit of a 993 Turbo source |
| [research/public-3d-asset-licence-audit-2026-10-15.md](research/public-3d-asset-licence-audit-2026-10-15.md) | which public 3D models and scans of the 993 exist, their licence as read on the original page, and their scale anomalies |
| [research/](research/) | source research by topic (German-language sources, carbon panels, M64 reviews, scans) |

## Parts and design

| document | what it answers |
|---|---|
| [parts/](parts/) | one generated page per part record: status, material, sources, evidence |
| [993/](993/) | the design dossiers of the 993 parts (`*_F0`, `*_F1`) |
| [TITANIUM.md](TITANIUM.md) | when titanium is justified, and when it is not |
| [COMPONENT_INVENTORY.md](COMPONENT_INVENTORY.md) | the twin's physical components |
| [AM_VALIDATION_PIPELINE.md](AM_VALIDATION_PIPELINE.md) | the mandatory metal printing and Omniverse pipeline |

## 964/993 monocoque

| document | what it answers |
|---|---|
| [MONOCOQUE_964_993_PROGRAMME.md](MONOCOQUE_964_993_PROGRAMME.md) | the carbon monocoque program and what it must establish |
| [MONOCOQUE_964_993_ARCHITECTURE.md](MONOCOQUE_964_993_ARCHITECTURE.md) | architecture concept and layup strategy |
| [MONOCOQUE_964_993_COMPUTATION_CHAIN.md](MONOCOQUE_964_993_COMPUTATION_CHAIN.md) | the analysis chain: who does what, and where something else is needed |

## Digital twin and compute

Start with the [M64 architecture](architecture/README.md), its
[workflow](architecture/engineering-workflow.md) and
[migration/verification plan](architecture/migration-verification.md).
The [local Qwen pilot](../training/m64-qwen/README.md) implements the first AI increment.

| document | what it answers |
|---|---|
| [DIGITAL_TWIN.md](DIGITAL_TWIN.md) | the 993 digital twin, its zones and levels |
| [SOFTWARE_STACK.md](SOFTWARE_STACK.md) | the twin's software stack |
| [WARP_GEOMETRY_VAST_PILOT.md](WARP_GEOMETRY_VAST_PILOT.md) | isolated Warp geometry image, synthetic CPU/CUDA checks and preparation for a bounded Vast test |
| [AI_DIGITAL_TWIN_STACK.md](AI_DIGITAL_TWIN_STACK.md) | the open-source suite for building the twin |
| [QWEN_TRAINING.md](QWEN_TRAINING.md) | how Qwen was trained, the actual datasets and results, and the next experiments for the 993 project |
| [TOOLCHAIN.md](TOOLCHAIN.md) | the local CAD and analysis toolchain |
| [COMPUTE_ENVIRONMENT.md](COMPUTE_ENVIRONMENT.md) | compute environment and images |
| [CONTAINER_INDEX.md](CONTAINER_INDEX.md) | generated index of every container recipe, lock and workflow |
| [AGENT_TOOL_GUIDE.md](AGENT_TOOL_GUIDE.md) | for agents: task → tool, how to run it, where, what it can claim, known pitfalls |
| [LOCAL_HOST_SETUP.md](LOCAL_HOST_SETUP.md) | workstation setup: native file system, CI-equivalent checks, skip budgets, heavy jobs on WSL, native PicoGK |
| [GITHUB_OPENBAO_WRAPPER.md](GITHUB_OPENBAO_WRAPPER.md) | the GitHub wrapper bounded by OpenBao |

## 993 Turbo and forced induction

| document | what it answers |
|---|---|
| [TURBO_DIGITAL_TWIN_PLAN.md](TURBO_DIGITAL_TWIN_PLAN.md) | data plan for the 993 Turbo twin |
| [TURBO_AIRFLOW_SIMULATION_DATA.md](TURBO_AIRFLOW_SIMULATION_DATA.md) | airflow simulation data |
| [research/993-turbo-20261002/README.md](research/993-turbo-20261002/README.md) | sourced M64/60 engine research, K16 hybrid/map leads and training-data package |
| [research/mezger-turbo-materials-20261003/README.md](research/mezger-turbo-materials-20261003/README.md) | turbo and racing engine variants, scoped alloy/process/thickness evidence and separate training increment |
| [research/mezger-german-sources-20261003/README.md](research/mezger-german-sources-20261003/README.md) | German primary sources: RR350/2618A grade data, magnesium-case manufacture, hybrid-wheel declarations and racing comparisons |
| [research/m64-measurements-20261024/README.md](research/m64-measurements-20261024/README.md) | additional M64/60 bearing interfaces, piston/ring/pin dimensions and turbo measurements with explicit datums, tolerances and exclusions |
| [research/m64-dimensions-deep-20261024/README.md](research/m64-dimensions-deep-20261024/README.md) | MAHLE standard-replacement piston/cylinder datums, exact valve cross-references, restricted checking procedures and historical comparisons |
| [research/m64-world-measurements-20261025/README.md](research/m64-world-measurements-20261025/README.md) | multilingual wheel and actuator drawings, replacement-rod geometry, cam timing cards and separately scoped Japanese and Group C comparisons |
| [research/m64-precision-20261025/README.md](research/m64-precision-20261025/README.md) | valve-guide dimensions, rod mass matching, oil interfaces and machining-reference discrepancies with exact datums and conditions |
| [OPENFOAM_POISEUILLE_VERIFICATION_F25.md](OPENFOAM_POISEUILLE_VERIFICATION_F25.md) | OpenFOAM verification against Poiseuille flow |

## Decisions and reports

| document | what it answers |
|---|---|
| [decisions/](decisions/) | numbered architecture decisions (ADR 0001–0011) |
| [reports/](reports/README.md) | dated execution and audit reports, indexed by day |
| [media/](media/) | diagrams and video projects |
