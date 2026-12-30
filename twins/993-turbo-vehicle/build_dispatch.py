"""Recreate the historical CUDA launcher locally. Never execute or upload it here."""
import base64
import hashlib
import sys
import zlib
from pathlib import Path


def build(folder):
    def argument(name):
        packed = base64.b64encode(zlib.compress((folder / name).read_bytes(), 9)).decode("ascii")
        return f"zlib.decompress(base64.b64decode('{packed}'))"

    call = f"\nimport base64,zlib\ncompute({argument('pull.ptx')},{argument('inputs.bin')})\n"
    data = (folder / "gpu.py").read_bytes() + call.encode("ascii")
    # Preserve the offline runner's exact input pin.
    if hashlib.sha256(data).hexdigest() != "6d0fc6cce09dceaf60f25d87d826ce555878b7d5cbe0c39c87eff7bbffd60e03":
        raise ValueError("Compiled kernel, inputs or compression differ from the original run")
    with (folder / "dispatch.py").open("xb") as output:
        output.write(data)


if __name__ == "__main__":
    build(Path(sys.argv[1]))
