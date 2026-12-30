# 993 Turbo · private workstation preparation

Prepared on 25 December 2026 from porscheparts `d49f1f597193ab2a93ee166bebcf4adedaca753c`. The Mac holds the working files. **If even routine system records are unacceptable, keep the job on project-owned hardware.**

## 993 Turbo 3D exterior · 25 December 2026

Open the 3D replay (`body/993-Turbo-3D.html`) · [Body evidence and limits](body/README.md) · [PorscheFanatics checks](../993-turbo-20261226/body/pf.md) · [PDF review](../993-turbo-20261226/body/pdf/README.md) · Combined private archive (`993-Turbo-3D-private.zip`)

The replay now uses a photographic estimate of the exterior and the original GPU results. The right side is mirrored and the underside is inferred. Physical accuracy, installed fit and airflow remain unverified.

## 993 Turbo reference twin · 25 December 2026

Offline replay (`gpu993/993-Turbo.html`) · Engineering report (`gpu993/results.pdf`) · OpenUSD drive (`gpu993/vehicle.usda`) · [Model and verification](../993-turbo-20261226/gpu993/README.md) · Private archive (`993-Turbo-reference.zip`)

The RTX 4080 run (`gpu993/receipt.txt`) evaluated 6,561 scenarios in Docker. The nominal six-gear simulation reached 255 km/h from 39.83 km/h in 29.21 s. The Mac verified the results independently. The workstation's temporary job resources were removed. A measured, individual vehicle remains outstanding.

## Earlier workstation checks · 25 December 2026

**Both checks passed.** The workstation receipt (`reference/workstation.txt`) records Docker Engine 29.10.1 on WSL 2, NVIDIA driver 621.47, the image ID, UTC times, exact results and cleanup. The user requested this single test. The run left the workstation settings unchanged.

- **GPU.** The first attempt (`reference/gpu-default.txt`) stopped at Docker startup. The console reported a missing `DisplayDriverExt.dll` in the WSL driver path for `--gpus all`. Use `--gpus all,driver=nvidia.runtime-hook` for a GPU container on this configuration. The [probe](local/probe.py) passed twice. It identified the RTX 4080, ran one CUDA thread and read back 42 from 19 + 23. The default path remains unresolved. See [Docker’s driver selection](https://github.com/moby/moby/pull/50228).
- **Launcher.** On the first CUDA pass (`reference/gpu-hook-first.txt`), the original Windows launcher exited with code 3 before starting the CPU job. Windows `findstr /x` returned 1 on the Docker output. An exact `for /f` comparison returned `linux/amd64`. The corrected launcher and the rebuilt ISO retain the same platform requirement and application digest.
- **CPU.** The corrected launcher returned 0. The four output lines matched the Mac reference (`reference/expected.txt`) byte for byte after line ending normalization. The test covers the vehicle frame, an independent engine layer and synthetic fan logic. It gives no evidence of installed fit, airflow or GPU throughput.
- **Storage.** The workstation had no cached Python image. The [one-time runner](local/workstation.py) read a verified offline copy of the Mac’s x86-64 runtime via the existing redirected folder. It used the two files from the Docker kit directly. Neither container mounted a host folder. Each attempt ended with both test names absent and Docker image IDs and tags back at baseline. The temporary staging directory was removed. System and security records remain subject to normal retention.

## What is ready

- Brief and drawing (`993-Turbo.pdf`) and [source checks](../993-turbo-20261226/sources.md). [Profile](../993-turbo-20261226/job/profile.json) is the Swiss road Turbo 1PF316 with 18-inch summer wheels. It is a reference configuration pending identification of an actual car.
- Vehicle stage (`reference/993-turbo.usda`) has a bounding frame and ground projections. M64 stage (`reference/M64-layout.usda`) is an independent engine-local research layout flattened for viewing. No registration between stages is known. Never combine them at an identity transform.
- 25 part candidates (`reference/part-candidates.csv`) filter on the literal 993_Turbo tag, including multi-variant concepts. 33 interface rows (`reference/interface-review.csv`) cover all nine 993 records, including exclusions. A missing transform remains null. Only three records have the literal tag, with 13 missing interfaces. The failed fan clearance belongs to a separate, unconfirmed-variant study.
- The earlier CPU test payload is 993-turbo.pyz (`993-turbo.pyz`), a private Python zip application. The 58-file list (`reference/inputs.sha256`) covers derived facts, local code, documentary proxies, the licence, contracts and synthetic cases. No source PDF, scan, vehicle identifier of a real person, corporate file, trained weights, credentials or repository history. Keep this folder, the brief, raw sources and review outputs on the Mac.

## Repeating the CPU test with a cached runtime

The ISO includes only the launcher and application. A repeat with this method needs an approved local Python 3.12 slim image. The temporary runtime from the workstation test was removed.

1. Keep the Mac as the project store. Put only 993-turbo-docker.iso (`993-turbo-docker.iso`) on approved external media. Verify its SHA-256 (`993-turbo-docker.iso.sha256`) against the Mac before mounting it read-only. It contains [run-docker.cmd](run-docker.cmd) and the unchanged 145 KiB application. No repository checkout, source documents or shared folders are required.
2. From **Command Prompt** on the workstation, check that the local [Windows named pipe](https://docs.docker.com/reference/cli/docker/) reports `linux/amd64`. Confirm the image ID matches a trusted, approved local Python 3.12 slim image with no declared volumes. No image is downloaded or built. If the engine, image or isolation is unavailable, stop and use the Mac or the VM fallback. Do not switch engine modes or interrupt existing workloads.

```bat
docker --host npipe:////./pipe/docker_engine version --format "{{.Server.Os}}/{{.Server.Arch}}"
docker --host npipe:////./pipe/docker_engine image inspect python:3.12-slim --format "{{.Os}}/{{.Architecture}} {{.Id}}"
```

3. Run `E:\run-docker.cmd` from that prompt, replacing `E:` with the mounted drive. The launcher resolves the local image ID again, prints it and passes that ID to Docker. It streams the binary from the mounted media into the container via standard input. It checks the application digest before running it as an unprivileged user. The root is read-only. Scratch is a 64 MiB tmpfs. The container has one CPU, a 512 MiB memory limit, no extra swap allowance, no external network, no GPU, no host directory mounts and a five-minute timeout.
4. Require `Job exit 0`, the PASS line and all three matching hashes in expected.txt (`reference/expected.txt`). The vehicle stage, referenced engine layer and fan policy already exist on the Mac. Only the result lines need to be compared. Keep the receipt on the Mac.
5. Confirm **no rows below the final table header** and no Docker errors. [Docker removes the container on exit](https://docs.docker.com/reference/cli/docker/container/run/#rm). On interruption, failure or disconnection, repeat the exact lookup below when the daemon is reachable. A matching container or failed query leaves cleanup unverified. Ask the operator to reconcile that specific job before retrying. Never remove an existing container on a name match alone.

```bat
docker --host npipe:////./pipe/docker_engine container ls --all --filter "name=^/porsche-993t-pilot$" --format "table {{.Names}}\t{{.Status}}"
```

Eject and return the media. Record the authorization, UTC times, approved image ID, job exit, result comparison and container lookup. No image removal, volume cleanup, pruning or system setting changes are needed. Normal security, audit and Docker event records remain in place. Docker warns that [tmpfs can reach swap](https://docs.docker.com/engine/storage/tmpfs/). The [container memory limit](https://docs.docker.com/engine/containers/resource_constraints/) does not establish what Windows or the host VM retains. If the requirement is zero host traces, keep this job on project-owned hardware.

**Verification scope.** Both files were read back byte-for-byte from the Docker ISO. The launcher’s Linux container command was exercised on the Mac using the cached x86-64 image below and the local Mac Docker socket. The intact package reproduced the four expected lines. A one-byte truncation failed before Python ran. Both post-run container queries were empty. The corrected batch file and named pipe were subsequently verified on Windows using the same two files. Mounting the ISO on Windows was not tested.

## Disposable VM fallback

Use this path only if the operator selects a separate guest. The following instructions apply to that guest alone.

### Before an operator starts

1. Obtain the workstation owner's authorization for this separate project and confirm rights to process the package there. Confirm a quiet time and an operator responsible for disposal. The 18 December record describes Windows 11 Pro, 64 GiB and an RTX 4080. No live capacity or disposable GPU guest has been verified. Leave active jobs and host configuration unchanged.
2. Use a fresh, approved, offline Linux VM with native ext4 scratch and CPython 3.10–3.12. Suggested first allocation is 2 vCPUs, 2 GiB RAM, 1 GiB free scratch and five minutes. One CPU job, no GPU, installation, network, login to a project service, host folders, clipboard, corporate queue, sync or indexing connection. Do not reuse a persistent WSL environment. If isolation is unavailable, use the Mac.
3. Have the operator record the guest ID, private disposable storage, any attached media and the retention policy before transfer. All temporary files, the guest user profile, state, swap and caches must stay within the approved disposable environment. If backups or snapshots would preserve job content outside that boundary, stop before staging and agree on a solution with the owner. Keep normal security controls and audit records in force.
4. Attach 993-turbo.iso (`993-turbo.iso`) directly to the guest from approved removable storage. The ISO contains just the application. Match the ISO SHA-256 (`993-turbo.iso.sha256`) against the Mac record before attachment. Do not save it to the Windows desktop, existing shares or shared project disks. Use the trusted digest kept on the Mac, independent of the media.

### Inside the guest

Assume the input volume is mounted at `/media/input`. These are read-only checks and an offline rehearsal. Run as an ordinary guest user.

```sh
cd /media/input &&
printf '%s  %s\n' 8a047f586c53dc16a88f33f2cc01496c3a4646637433730abce043eb8e9de80f 993-turbo.pyz | sha256sum -c - &&
timeout 300s python3 -I -B -S 993-turbo.pyz
```

Require exit zero and all four lines of the Mac result (`reference/expected.txt`). The application rebuilds the vehicle and referenced engine scenes, checks nine structural conditions, rejects 25 deliberately invalid fixtures, replays the synthetic fan and compares three output hashes. It uses a fresh temporary directory, released on ordinary success or Python exception. It does not manage the VM. A forced termination can leave guest files. Record the status and hashes on the Mac from the console. No output share is needed. The engine digest is for the regenerated referenced layer, distinct from the flattened review file.

### Close the VM job on every exit

- **Success** — compare all three results on the Mac before disposal. The actual matching output files already exist locally. For any future job with unique results, first export only reviewed results to authorized project storage and verify their hashes and readability. If export fails, quarantine the guest under the owner's retention policy and mark cleanup pending.
- **Failure, cancellation or lost connection** — notify the operator, ensure the guest job has stopped and record the failure. Do not launch a duplicate. Treat unverified disposal as open, even if a subsequent run passes.
- **Owner disposal** — detach and return input media. The operator retires the specific guest and any job-owned temporary disks, state, staging copies and checkpoints via the approved lifecycle. Confirm against the original resource list that no job-owned resources or project files remain in use on the workstation. With [Hyper-V](https://learn.microsoft.com/en-us/powershell/module/hyper-v/remove-vm?view=windowsserver2025-ps), removing the VM definition alone leaves virtual hard disks. Never remove shared bases, unrelated volumes or other projects. Leave host logs, monitoring, security history and backups intact.
- **Receipt on Mac** — record approval reference, guest ID, UTC start/end, package hash, result hashes or failure, media returned, guest and storage disposition, any retained copies under policy, verification time and operator. Until confirmed, label the run open. No assertion of forensic erasure.

## Local verification and next work

The prepared archive passed on macOS with Python 3.10.11 and 3.12.13. A one-millimetre front-overhang fault stopped both runs. The designated temporary directory was empty afterwards on success and the handled failure. The private scene checker rejected separate missing-citation and missing-reference mutations. A readback of the ISO's sole file reproduced its digest. The same application then ran in local offline, unprivileged Linux containers with a read-only root, one CPU, 512 MiB RAM and 64 MiB temporary storage. Both returned exactly the expected console output. Only the test input remained in their scratch folders before normal container disposal.

| Local Linux rehearsal | Runtime | Locally cached image ID |
|---|---|---|
| ARM64 (`reference/linux-stdout.txt`) | CPython 3.12.16 | `sha256:4840d514c583a4d3d8cad3940e68dee6f0f6f3635c12fcd0a3d74c21a5b93a54` |
| x86-64 under emulation (`reference/linux-amd64-stdout.txt`) | CPython 3.12.14 | `sha256:9c47360a2a0355e2da18516d0b1c2126ec22c195d2185e97347c9d98398c5bef` |

The 46 operational tests, twin validators and six-reference dyno check passed. Apple USD Tools and Python OpenUSD 0.25.11 opened the stages. See readback (`reference/openusd-check.json`), engine (`reference/engine-check.json`), contract (`reference/fan-contract.json`) and synthetic policy (`reference/fan-policy.json`).

Only the private copy of the M64 generator and checker was corrected. Authored attributes belong inside prim bodies, reference metadata stays in parentheses, and display colour uses interpolation. The checker now reads item bodies. Absolute user path prefixes were removed from two copied source citations. The repository originals remain unchanged. The [source comparison](reference/engine-portability.patch) captures the two code changes.

Follow ADR 0004 and ADR 0019 in the checkout. Secure a licensed same-variant shell with scale controls, independent survey points, uncertainty and repeatability. Freeze residual thresholds before alignment. Register the body to the vehicle frame, then both axle systems, then the rear mount chain. Check the crank axis, flywheel plane and an independent clocking feature before locating M64. The existing interface worksheet (`../../twins/m64-engine-system/metrology/interface-request.csv`) and campaign requirements (`../../twins/993-turbo-cooling-fan-operational-f0/external-campaign.md`) are the intake routes. The project does not commission physical tests.

Existing STEP masters stay authoritative. Use PicoGK for new implicit geometry only after interface admission. Qwen can suggest features locally but cannot validate them. Only after verified surfaces, materials, loads, independent numerical checks and held-out observations should solver or surrogate work advance. No calibrated CFD, live connection, physical fit or manufacturing claim follows from this rehearsal.
