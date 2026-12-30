"""One-off Windows runner for the 25 December offline test. Files live on the redirected Mac drive."""
import hashlib
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

root = Path(__file__).parent
pipe = ["docker", "--host", "npipe:////./pipe/docker_engine"]
tag = "python:3.12-slim"
ids = {"sha256:9c47360a2a0355e2da18516d0b1c2126ec22c195d2185e97347c9d98398c5bef",
       "sha256:59bf1d95c965f12dfc14afaf5af778fc1dbe5b372bd5c281645fc34d4c75d4e7"}
probe_name = "rtx4080-compute-261225a"
pilot_name = "porsche-993t-pilot"


def read(name, expected):
    data = (root / name).read_bytes()
    if hashlib.sha256(data).hexdigest() != expected:
        raise RuntimeError("Input mismatch", name)
    return data


def run(command, data=None):
    return subprocess.run(command, input=data, stdout=subprocess.PIPE, check=True,
                          timeout=360).stdout.decode("utf8").replace("\r\n", "\n").strip()


def docker(*args, data=None):
    return run(pipe + list(args), data)


def inventory():
    images = docker("image", "ls", "-a", "--no-trunc", "--format", "{{.ID}} {{.Repository}}:{{.Tag}}")
    return sorted(images.splitlines())


def absent():
    for name in (probe_name, pilot_name):
        if docker("container", "ls", "-aq", "--filter", f"name=^/{name}$"):
            raise RuntimeError("Container present", name)


def log(line):
    print(line, flush=True)
    print(line, file=receipt, flush=True)


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


if sys.platform != "win32":
    raise SystemExit("Windows only")
with (root / "receipt.txt").open("x", encoding="utf8", newline="\n") as receipt:
    log("Start " + now())
    version = docker("version", "--format", "{{.Server.Os}}/{{.Server.Arch}} {{.Server.Version}}")
    log("Docker " + version)
    if not version.startswith("linux/amd64 "):
        raise RuntimeError("Wrong platform")
    log(run(["nvidia-smi", "--query-gpu=name,driver_version,memory.free,utilization.gpu", "--format=csv"]))
    log(docker("info", "--format", "{{.OperatingSystem}} {{.KernelVersion}} runtimes {{range $k,$v := .Runtimes}}{{$k}} {{end}}running {{.ContainersRunning}}"))
    log("Reading offline runtime from Mac")
    archive = read("python.tar", "df5d5485c3b485c4089f478a8b57361dd9516cfecd9616060d0568f980d362c6")
    probe = read("probe.py", "5cf2762d48cb5ba5f3e91329c6c4622617376cde56a352501d182023bb91c64e")
    before = inventory()
    if any(line.split()[0] in ids or line.endswith(" " + tag) for line in before):
        raise RuntimeError("Image already present")
    absent()
    log("Loading verified Python 3.12 slim " + now())
    try:
        docker("image", "load", "-q", data=archive)
        image = docker("image", "inspect", "--format", "{{.Id}}", tag)
        if image not in ids:
            raise RuntimeError("Unexpected runtime", image)
        log("Image " + image)
        log("GPU request --gpus all,driver=nvidia.runtime-hook")
        result = docker("run", "--rm", "-i", "--name", probe_name, "--pull=never",
                        "--platform", "linux/amd64", "--gpus", "all,driver=nvidia.runtime-hook", "--network", "none",
                        "--read-only", "--tmpfs", "/tmp:rw,nosuid,nodev,size=64m", "--user", "65534:65534",
                        "--cap-drop", "ALL", "--security-opt=no-new-privileges", "--cpus", "1",
                        "--memory", "512m", "--memory-swap", "512m", "--pids-limit", "64",
                        "-e", "HOME=/tmp", "-e", "NVIDIA_DRIVER_CAPABILITIES=compute,utility",
                        "--entrypoint", "timeout", image, "-k", "5s", "60s", "python3", "-IBS", "-", data=probe)
        log(result)
        if not result.endswith("PASS CUDA 19 + 23 = 42"):
            raise RuntimeError("CUDA result missing")
        absent()
        log("GPU container removed. Starting CPU pilot " + now())
        read("run-docker.cmd", "5789b16002cf3c33b523fb072e405d7622af323f1dc62df41748869c94d8de99")
        read("993-turbo.pyz", "8a047f586c53dc16a88f33f2cc01496c3a4646637433730abce043eb8e9de80f")
        expected = read("expected.txt", "415b692d0dcd9d5d6ca39e7aa31a71877532e698d0521bbb5837fee1edd7bf16")
        try:
            output = run(["cmd.exe", "/d", "/c", str(root / "run-docker.cmd")])
        except subprocess.CalledProcessError as error:
            log(error.stdout.decode("utf8", "replace").strip())
            raise
        log(output)
        if not output.startswith("Using " + image + "\n" + expected.decode() + "Job exit 0."):
            raise RuntimeError("Pilot differs from Mac reference")
        log("PASS exact reference match")
    finally:
        absent()
        log("No probe or pilot containers remain")
        if any(line in {i + " " + tag for i in ids} for line in inventory()):
            docker("image", "rm", "--no-prune", tag)
        if inventory() != before:
            raise RuntimeError("Docker image inventory changed")
        log("Docker image IDs and tags match baseline " + now())
    log("PASS both tests and cleanup")
