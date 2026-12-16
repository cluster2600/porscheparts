"""Validate replayed carrier receipts against byte-pinned published results.

The reference is immutable. Only run telemetry and implementation digests may
vary. Each cross-receipt link is replaced in the expected data by the hash of
the corresponding *validated local file*. Numerical values, data digests,
gate outcomes and every other field must match, including their JSON types.
"""

import hashlib
import json
import math
from pathlib import Path
import re

REPORT = (
    Path(__file__).resolve().parents[4] / "docs/reports/carrier-h11-recovery-20261216"
)
PINS = {
    "native-h10": "b4a2a4592af93fc2ac6623f9fee20f069a47dbbb47c8bb1c413ca2d09a578451",
    "jumps-h10": "121377785077567a2324962331c3406d6499120e013475fc9ad50c3623061a11",
    "plan": "0d36642b3f54171594e48a052ed84de3a675ac11282b2eccff82510a1d35c769",
    "assembly": "53921bd69d71fbf5326b1a0b723e68dd811a8e1ff455c969acc2e24d71ed4924",
    "results": "7d3dd6f418e96a8d5b3c2c78a4b1114da2aa3d014daf1de383a6903691ff07ef",
    "jumps-h11": "4db5031e03ebe383140d86287e97961e6b6f7d684a08e4888698251d9ae3b39b",
    "h12-witnesses": "2656703cf10d24837c11ed2a7c81f9d2d159539fce6605c03e3a9b5775dbf081",
    "h12-verification": "b1cce1efd6a0a2403c070460d31b7e4a0b94eefa847ddedad609c11c07d81600",
    "h12-assembly": "45f7ab96e20eaa218ca7f8568e5955272a9cb52e260914a4acce3f6fbf99671d",
    "h12-results": "0ec19ed24adf8f9ea34bff2edbbf0553dd16be1f744f07cc0947fd3fa5df05dc",
    "jumps-h12": "9210a7fdd8b0bb446bd3ce3896bd705049160584eeaad819b6621c263a91be39",
}
TOOLS = {
    "script_sha256",
    "verifier_sha256",
    "assembler_sha256",
    "checker_sha256",
    "level_script_sha256",
}
METRICS = {"elapsed_seconds", "peak_rss_macos_bytes", "macOS_peak_rss_bytes"}


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def reference(name):
    raw = (REPORT / (name + ".json")).read_bytes()
    if hashlib.sha256(raw).hexdigest() != PINS[name]:
        raise ValueError("Published reference changed: " + name)
    return json.loads(raw)


def equivalent(name, actual, **links):
    """Adjust just named receipt links and non-scientific run metadata."""
    expected = reference(name)
    for key, pin in links.items():
        where = expected
        for part in key.split(".")[:-1]:
            where = where[part]
        leaf = key.split(".")[-1]
        if leaf not in where or not leaf.endswith("_sha256"):
            raise ValueError("Unknown receipt link: " + key)
        where[leaf] = pin

    def telemetry(ref, run, key):
        value = run.get(key)
        if type(value) not in (int, float) or not math.isfinite(value) or value < 0:
            raise ValueError("Invalid telemetry: " + key)
        ref[key] = value

    def tool(ref, run, key):
        value = run.get(key)
        if not isinstance(value, str) or not re.fullmatch("[0-9a-f]{64}", value):
            raise ValueError("Invalid tool identity: " + key)
        ref[key] = value

    for key in METRICS & expected.keys():
        telemetry(expected, actual, key)
    for key in TOOLS & expected.keys():
        tool(expected, actual, key)
    for key in ("sources", "source_sha256"):
        if key in expected:
            for tool_name in expected[key]:
                tool(expected[key], actual[key], tool_name)
    if name in ("results", "h12-results"):
        for case in ("gravity", "combined"):
            telemetry(expected["cases"][case], actual["cases"][case], "seconds")
    if name == "h12-results":
        for field in (
            "verify_plan_sha256",
            "connectivity_checker_sha256",
            "full_compare_sha256",
        ):
            tool(expected["source"], actual["source"], field)
    if json.dumps(expected, sort_keys=True, allow_nan=False) != json.dumps(
        actual, sort_keys=True, allow_nan=False
    ):
        raise ValueError("Computational payload or link changed: " + name)


def replay(name, path, **links):
    raw = path.read_bytes()
    data = json.loads(raw)
    equivalent(name, data, **links)
    return data, hashlib.sha256(raw).hexdigest()


def h10(work):
    _, native = replay("native-h10", work / "native1/extraction.json")
    return replay(
        "jumps-h10", work / "jumps-h10-1/result.json", comparison_sha256=native
    )


def h11(work, marking=None):
    _, verification = replay("plan", work / "ver1/verification.json")
    assembly, a = replay(
        "assembly", work / "geo1/assembly.json", verification_sha256=verification
    )
    comparison, c = replay(
        "results", work / "compare1/result.json", **{"source.assembly_sha256": a}
    )
    kernel, k = h10(work)
    ranking, r = replay(
        "jumps-h11",
        (marking or work / "jumps-h11-1") / "result.json",
        comparison_sha256=c,
        verification_sha256=k,
    )
    if kernel["sources"] != ranking["sources"]:
        raise ValueError("Different jump kernel")
    return (
        assembly,
        comparison,
        ranking,
        {
            "H11_assembly_sha256": a,
            "H11_comparison_sha256": c,
            "H11_marking_sha256": r,
        },
    )


def h12_geometry(geometry, verification, previous):
    ver, v = replay(
        "h12-verification",
        verification,
        source_assembly_sha256=previous["H11_assembly_sha256"],
        marking_sha256=previous["H11_marking_sha256"],
    )
    new, a = replay("h12-assembly", geometry / "assembly.json", verification_sha256=v)
    return new, ver, a


def completed_solve(run, ver):
    guard, log = (
        run.with_suffix(".json").read_bytes(),
        run.with_suffix(".log").read_bytes(),
    )
    done = json.loads(guard)
    if done["returncode"] != 0 or done["reason"] is not None:
        raise ValueError("Incomplete H12 solve")
    graph = ver["graph"]
    lines = log.decode().splitlines()
    expected = [
        f"free nodes {graph['free_nodes']} lower blocks {graph['lower_blocks']} input double bytes {graph['lower_block_bytes']}",
        f"assembled {ver['cells']} tetrahedra",
        "factorization status 0",
    ]
    for message in expected:
        prefix = message.split()[0] + " "
        if [line for line in lines if line.startswith(prefix)] != [message]:
            raise ValueError("H12 solve graph, assembly or factorization mismatch")
    works = {}
    for name in ("gravity", "combined"):
        (value,) = [
            float(line.split()[-1])
            for line in lines
            if line.startswith(name + " work ")
        ]
        if not math.isfinite(value) or value <= 0:
            raise ValueError("Invalid solver work")
        works[name] = value
    return dict(
        guard_sha256=hashlib.sha256(guard).hexdigest(),
        log_sha256=hashlib.sha256(log).hexdigest(),
        work_Nmm=works,
    )


def h12_comparison(data, previous, assembly, verification, run):
    solver = completed_solve(run, reference("h12-verification"))
    if data["source"]["solver"] != solver:
        raise ValueError("Solver log or work mismatch")
    links = {
        **previous,
        "assembly_sha256": assembly,
        "verification_sha256": verification,
        "solver.guard_sha256": solver["guard_sha256"],
        "solver.log_sha256": solver["log_sha256"],
    }
    equivalent("h12-results", data, **{"source." + k: v for k, v in links.items()})


def h12(work, comparison=None, geometry=None):
    _, _, _, previous = h11(work)
    new, _, a = h12_geometry(
        geometry or work / "geo12", work / "ver12b/verification.json", previous
    )
    raw = ((comparison or work / "compare12") / "result.json").read_bytes()
    data = json.loads(raw)
    h12_comparison(data, previous, a, new["verification_sha256"], work / "solve12")
    return data, hashlib.sha256(raw).hexdigest()


def ranking(marking, level):
    work = marking.parent
    if level == 11:
        _, _, data, pins = h11(work, marking)
        return data, pins["H11_marking_sha256"], pins["H11_assembly_sha256"]
    if level != 12:
        raise ValueError("No published ranking for this level")
    comparison, c = h12(work)
    assembly = comparison["source"]["assembly_sha256"]
    kernel, k = h10(work)
    data, pin = replay(
        "jumps-h12",
        marking / "result.json",
        verification_sha256=k,
        comparison_sha256=c,
        source_assembly_sha256=assembly,
    )
    if data["sources"] != kernel["sources"]:
        raise ValueError("Different jump kernel")
    return data, pin, assembly
