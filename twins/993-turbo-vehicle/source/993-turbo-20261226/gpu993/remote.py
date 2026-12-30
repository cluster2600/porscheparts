"""One-off Windows runner for the 25 December offline test. Files live on the redirected Mac drive."""
import hashlib, json, math, struct
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

root = Path(__file__).parent
pipe = ["docker", "--host", "npipe:////./pipe/docker_engine"]
tag = "rtx4080-offline:261225b"
ids = {"sha256:9c47360a2a0355e2da18516d0b1c2126ec22c195d2185e97347c9d98398c5bef",
       "sha256:59bf1d95c965f12dfc14afaf5af778fc1dbe5b372bd5c281645fc34d4c75d4e7"}
probe_name = "rtx4080-drive-261225b"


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
    for name in (probe_name,):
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
    archive = read("python.tar", "f1013f95ad9de7c2084db643384c5b2b60a0bad62bf2cbaecafa4fde0f42fda8")
    probe = read("dispatch.py", "6d0fc6cce09dceaf60f25d87d826ce555878b7d5cbe0c39c87eff7bbffd60e03")
    before = inventory()
    if any(line.split()[0] in ids or line.endswith(" " + tag) for line in before):
        raise RuntimeError("Image already present")
    absent()
    device = run(["nvidia-smi","--query-gpu=name,memory.free,utilization.gpu","--format=csv,noheader,nounits"])
    gpu, free, load = device.split(", ")
    if gpu!="NVIDIA GeForce RTX 4080" or int(free)<2048 or int(load)>80:
        raise RuntimeError("GPU unavailable or busy")
    if (root / "returned.bin").exists(): raise FileExistsError("results already exist")
    log("Loading verified Python 3.12 slim " + now())
    try:
        docker("image", "load", "-q", data=archive)
        image = docker("image", "inspect", "--format", "{{.Id}}", tag)
        if image not in ids:
            raise RuntimeError("Unexpected runtime", image)
        log("Image " + image)
        log("GPU request --gpus all,driver=nvidia.runtime-hook")
        result = subprocess.run(pipe + ["run", "--rm", "-i", "--name", probe_name, "--pull=never",
                        "--platform", "linux/amd64", "--gpus", "all,driver=nvidia.runtime-hook", "--network", "none",
                        "--read-only", "--tmpfs", "/tmp:rw,nosuid,nodev,size=64m", "--user", "65534:65534",
                        "--cap-drop", "ALL", "--security-opt=no-new-privileges", "--cpus", "1",
                        "--memory", "512m", "--memory-swap", "512m", "--pids-limit", "64",
                        "-e", "HOME=/tmp", "-e", "NVIDIA_DRIVER_CAPABILITIES=compute,utility",
                        "--entrypoint", "timeout", image, "-k", "5s", "60s", "python3", "-IBS", "-"],input=probe,stdout=subprocess.PIPE,check=True,timeout=95).stdout
        header, raw = result.split(b"\n",1)
        meta=json.loads(header)
        if meta["device"]!="NVIDIA GeForce RTX 4080" or len(raw)!=3*7*6561*24+7*1024*80:
            raise RuntimeError("Invalid simulation dimensions")
        if hashlib.sha256(raw).hexdigest()!=meta["results"]:
            raise RuntimeError("Invalid result hash")
        for t,x,w in struct.iter_unpack("<3d",raw[:3*7*6561*24]):
            if not (0<t<120 and 0<x<5000 and 0<=w<t):
                raise RuntimeError("Invalid integration",t,x,w)
        log(header.decode())
        log("Returning results " + now())
        with (root / "returned.bin").open("xb") as f:
            f.write(raw)
        read("returned.bin",meta["results"])
        log("Verified SHA-256 on redirected Mac storage " + now())
    finally:
        absent()
        log("Simulation container absent")
        if any(line in {i + " " + tag for i in ids} for line in inventory()):
            docker("image", "rm", "--no-prune", tag)
        if inventory() != before:
            raise RuntimeError("Docker image inventory changed")
        log("Docker image IDs and tags match baseline " + now())
    log("PASS GPU return and cleanup")
