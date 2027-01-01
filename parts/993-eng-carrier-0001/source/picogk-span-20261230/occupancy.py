"""Compare perturbed cell-centre decisions before and after local surface repair."""

import argparse
import ctypes as ct
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

import h8


def compare(folder, library):
    lib = ct.CDLL(str(library.resolve()))
    parent = folder / "fine" / "retained.stl"
    fixed = folder / "local" / "retained.stl"
    patch = json.loads((folder / "local" / "patch.json").read_bytes())
    if not (
        h8.sha(parent) == patch["source_sha256"] == h8.FINE_SHA
        and h8.sha(fixed) == patch["target_sha256"]
        and patch["oriented_triangle_multiset_matches"]
    ):
        raise ValueError("Check patch identities")
    data = [np.memmap(p, dtype="u1", mode="r", offset=84) for p in (parent, fixed)]
    result = {
        "source_sha256": patch["source_sha256"],
        "target_sha256": patch["target_sha256"],
        "shift_mm": h8.SHIFT.tolist(),
        "levels": [],
    }
    for factor in (1, 2, 4):
        limit = np.ceil(np.array([410, 65, 50]) / h8.H).astype(int) * factor
        pitch = h8.H / factor
        (a, b), (c, d) = [h8.sample(lib, t, limit, pitch, h8.SHIFT) for t in data]
        result["levels"].append(
            dict(
                pitch_mm=pitch,
                changed=int(((a != c) | (b != d)).sum()),
                before_ties=int((a != b).sum()),
                after_ties=int((c != d).sum()),
                exclude_sha256=sha256(c & d).hexdigest(),
                include_sha256=sha256(c | d).hexdigest(),
                cells_excluding_ties=int((c & d).sum()),
                cells_including_ties=int((c | d).sum()),
            )
        )
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("workspace", type=Path)
    p.add_argument("library", type=Path)
    p.add_argument("output", type=Path)
    a = p.parse_args()
    result = compare(a.workspace, a.library)
    with a.output.open("x") as stream:
        json.dump(result, stream, indent=2)
        stream.write("\n")
