"""Offline OVRTX permissions check for the assembled PicoGK station."""
import os
from pathlib import Path
import tempfile


def check_worker(ovrtx_bin):
    if os.geteuid() != 10002:
        raise PermissionError("Run as station-worker (uid 10002)")
    for path in (ovrtx_bin / "mdl", ovrtx_bin / "library"):
        if not path.is_dir() or path.owner() != "root" or os.access(path, os.W_OK):
            raise PermissionError(f"Expected a root-owned directory protected from worker writes: {path}")
    for path in (ovrtx_bin / "cache", ovrtx_bin / "mdl/omniverse_exts"):
        with tempfile.NamedTemporaryFile(dir=path) as probe:
            probe.write(b"station worker smoke\n")


if __name__ == "__main__":
    check_worker(Path("/opt/ovrtx-runtime/lib/python3.12/site-packages/ovrtx/bin"))
    print("STATION_WORKER_OVRTX_PERMISSIONS_PASS")
