"""One offline reproducibility test. Run only in an approved disposable guest."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

if sys.version_info < (3, 10):
    raise SystemExit("Requires Python 3.10 or later")

engine = "twins/omniverse-engine-assembly"
expected = {
    "993-turbo.usda": "7b71a904291c76891ce66348acb474924d2046a2c1e7865a47ae041b37baf2b0",
    engine + "/usd/993-engine-assembly-v1.usda": "70db5e30c3a039b5fd4a00115c04268c59db7d39846da3e1e467c429b38cc5ae",
    "policy.json": "0049fd8c39d4b1952ad96be7290c6b853da265aa0ee8cadaf07b31d5d5f8f54c",
}

with TemporaryDirectory() as scratch:
    with ZipFile(sys.argv[0]) as archive:
        archive.extractall(scratch)

    def run(*args):
        return subprocess.check_output([sys.executable, "-EBS", *args], cwd=scratch, timeout=60)

    run("vehicle.py")
    run(engine + "/source/build_engine_scene.py")
    checks = json.loads(run(engine + "/source/validate_engine_scene.py", "--report", "engine.json"))
    contract = json.loads(run("scripts/validate_operational_twin.py", "--json"))
    if len(checks["checks"]) != 9 or len(contract["fixtures"]) != 25:
        raise SystemExit("Unexpected validation coverage")
    run("scripts/replay_operational_twin.py", "--check")
    run("-m", "scripts.replay_operational_updates", "policy.json")
    for name, digest in expected.items():
        if hashlib.sha256((Path(scratch) / name).read_bytes()).hexdigest() != digest:
            raise SystemExit(f"Different result for {name}")

print("PASS 993T-CH-1PF316-18 | 9 layout checks | 25 negative fixtures | synthetic replay only")
for name, digest in expected.items():
    print(digest, name)
